"""Lightweight bar-synchronized abstract structure inference."""

from __future__ import annotations

import math
from typing import Any

from .config import DEFAULT_CONFIG
from .dsp import percentile

EPS = 1e-12


def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def _cosine_distance(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na <= EPS and nb <= EPS:
        return 0.0
    if na <= EPS or nb <= EPS:
        return 1.0
    return max(0.0, min(1.0, 1.0 - dot / (na * nb)))


def _bar_vector(bar: dict[str, Any]) -> list[float]:
    vector = [
        float(bar["average_energy"]),
        float(bar["bass"]),
        float(bar["mid"]),
        float(bar["treble"]),
        float(bar["brightness"]),
        float(bar["percussiveness"]),
        float(bar["stereo_width"]),
    ]
    chroma = [0.0] * 12
    pc = bar.get("dominant_chroma")
    if isinstance(pc, int) and 0 <= pc < 12:
        chroma[pc] = 1.0
    return vector + chroma


def _mean_vector(vectors: list[list[float]]) -> list[float]:
    if not vectors:
        return []
    return [_mean([row[i] for row in vectors]) for i in range(len(vectors[0]))]


def _boundary_indices(bars: list[dict[str, Any]], minimum_bars: int, mad_multiplier: float) -> tuple[list[int], float]:
    if len(bars) < minimum_bars * 2:
        return [], 1.0
    novelty = [float(bar["novelty"]) for bar in bars[1:]]
    med = percentile(novelty, 50.0)
    mad = percentile([abs(x - med) for x in novelty], 50.0)
    p75 = percentile(novelty, 75.0)
    threshold = max(med + mad_multiplier * mad, p75 * 0.5, 0.02)
    raw = [i for i in range(1, len(bars)) if float(bars[i]["novelty"]) >= threshold]
    selected: list[int] = []
    last = 0
    for idx in raw:
        if idx - last < minimum_bars:
            continue
        if len(bars) - idx < minimum_bars:
            continue
        selected.append(idx)
        last = idx
    return selected, threshold


def _label_name(index: int) -> str:
    # A..Z, AA..AZ, BA.. for deterministic extension beyond typical song counts.
    value = index
    chars = []
    while True:
        chars.append(chr(ord("A") + value % 26))
        value = value // 26 - 1
        if value < 0:
            break
    return "".join(reversed(chars))


def _dominant_bar_chroma(segment: list[dict[str, Any]]) -> int | None:
    counts: dict[int, int] = {}
    for bar in segment:
        pc = bar.get("dominant_chroma")
        if isinstance(pc, int):
            counts[pc] = counts.get(pc, 0) + 1
    if not counts:
        return None
    pc = max(sorted(counts), key=lambda key: counts[key])
    return pc if counts[pc] >= max(1, len(segment) // 2) else None


def analyze_structure(
    bars: list[dict[str, Any]],
    duration: float,
    config: dict | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    cfg = DEFAULT_CONFIG if config is None else config
    section_cfg = cfg["sectioning"]
    minimum_bars = int(section_cfg["minimum_bars"])
    boundaries, threshold = _boundary_indices(
        bars,
        minimum_bars,
        float(section_cfg["boundary_mad_multiplier"]),
    )
    if not bars:
        return [], {
            "backend": "bar-novelty-recurrence",
            "boundary_threshold": round(threshold, 6),
            "boundary_bar_indices": [],
            "pattern": "",
        }

    starts = [0] + boundaries
    ends = boundaries + [len(bars)]
    prototypes: list[list[float]] = []
    prototype_labels: list[str] = []
    first_section_by_label: dict[str, list[float]] = {}
    sections: list[dict[str, Any]] = []
    repeat_threshold = float(section_cfg["repeat_cosine_distance"])

    for section_index, (bar_start, bar_end) in enumerate(zip(starts, ends)):
        segment = bars[bar_start:bar_end]
        vector = _mean_vector([_bar_vector(bar) for bar in segment])
        best_idx = None
        best_distance = 1.0
        for idx, prototype in enumerate(prototypes):
            distance = _cosine_distance(vector, prototype)
            if distance < best_distance:
                best_distance = distance
                best_idx = idx
        if best_idx is not None and best_distance <= repeat_threshold:
            label = prototype_labels[best_idx]
        else:
            label = _label_name(len(prototypes))
            prototypes.append(vector)
            prototype_labels.append(label)
            best_distance = 0.0

        first_same = first_section_by_label.get(label)
        similarity = None if first_same is None else max(0.0, min(1.0, 1.0 - _cosine_distance(vector, first_same)))
        if first_same is None:
            first_section_by_label[label] = vector

        start_time = 0.0 if section_index == 0 else float(segment[0]["start"])
        end_time = duration if section_index == len(starts) - 1 else float(segment[-1]["end"])
        character = {
            "energy": round(_mean([float(x["average_energy"]) for x in segment]), 6),
            "bass": round(_mean([float(x["bass"]) for x in segment]), 6),
            "brightness": round(_mean([float(x["brightness"]) for x in segment]), 6),
            "percussiveness": round(_mean([float(x["percussiveness"]) for x in segment]), 6),
            "stereo_width": round(_mean([float(x["stereo_width"]) for x in segment]), 6),
            "dominant_chroma": _dominant_bar_chroma(segment),
        }
        sections.append(
            {
                "index": section_index,
                "label": label,
                "start": round(start_time, 6),
                "end": round(min(duration, end_time), 6),
                "bar_indices": list(range(bar_start, bar_end)),
                "novelty": round(0.0 if section_index == 0 else float(segment[0]["novelty"]), 6),
                "character": character,
                "similarity_to_first_same_label": None if similarity is None else round(similarity, 6),
            }
        )

    return sections, {
        "backend": "bar-novelty-recurrence",
        "boundary_threshold": round(threshold, 6),
        "boundary_bar_indices": boundaries,
        "repeat_cosine_distance": repeat_threshold,
        "pattern": "-".join(section["label"] for section in sections),
    }
