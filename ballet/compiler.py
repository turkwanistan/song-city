from __future__ import annotations

import hashlib
import json
import math
import random
from pathlib import Path
from typing import Any, Mapping

try:
    import numpy as np
except ImportError:  # pragma: no cover - exercised only outside the project venv
    np = None

BALLET_PLAN_VERSION = "0.2"
CURVE_HZ = 10.0


def _clamp(value: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, float(value)))


def _r(value: float, digits: int = 6) -> float:
    return round(float(value), digits)


def _seed(source_sha256: str, seed: int) -> int:
    payload = f"gravitational-ballet:{BALLET_PLAN_VERSION}:{source_sha256}:{seed}".encode()
    return int(hashlib.sha256(payload).hexdigest()[:16], 16)


def _label_seed(master_seed: int, label: str) -> int:
    payload = f"{master_seed}:{label}".encode()
    return int(hashlib.sha256(payload).hexdigest()[:16], 16)


def _global_morphology(telemetry: Mapping[str, Any]) -> dict[str, float]:
    glob = telemetry.get("global", {})
    bands = glob.get("mean_band_fraction", {}) or {}
    bass = _clamp(float(bands.get("bass", 0.0)) + 0.45 * float(bands.get("low_mid", 0.0)))
    high = _clamp(
        0.2 * float(bands.get("upper_mid", 0.0))
        + 0.7 * float(bands.get("treble", 0.0))
        + 1.0 * float(bands.get("air", 0.0))
    )
    centroid = _clamp(float(glob.get("mean_centroid_hz", 0.0)) / 11025.0)
    brightness = _clamp(max(high, centroid))
    width = _clamp(float(glob.get("mean_stereo_width", 0.0)))
    lra = glob.get("loudness_range_lu")
    dynamic = _clamp((float(lra) if lra is not None else 5.0) / 15.0)
    return {
        "massiveness": _r(bass),
        "fragility": _r(brightness),
        "spatiality": _r(width),
        "dynamic_range": _r(dynamic),
    }


def _character_for_label(telemetry: Mapping[str, Any], label: str) -> Mapping[str, Any]:
    for section in telemetry.get("sections", []):
        if section.get("label") == label:
            return section.get("character", {}) or {}
    return {}



def _relative_label_characters(telemetry: Mapping[str, Any], labels: list[str]) -> dict[str, dict[str, float]]:
    keys = ("bass", "brightness", "percussiveness", "stereo_width")
    chars = {label: dict(_character_for_label(telemetry, label)) for label in labels}
    out = {label: {} for label in labels}
    for key in keys:
        values = [float(chars[label].get(key, 0.0)) for label in labels]
        lo, hi = min(values), max(values)
        span = hi - lo
        for label, value in zip(labels, values):
            out[label][key] = _clamp((value - lo) / span) if len(labels) > 1 and span > 0.015 else _clamp(value)
    return out

def _make_motif(
    label: str,
    character: Mapping[str, Any],
    global_morph: Mapping[str, float],
    master_seed: int,
    silence: bool,
    relative: Mapping[str, float] | None = None,
) -> dict[str, Any]:
    rng = random.Random(_label_seed(master_seed, label))
    bass = _clamp(float(character.get("bass", global_morph["massiveness"])))
    brightness = _clamp(float(character.get("brightness", global_morph["fragility"])))
    percussive = _clamp(float(character.get("percussiveness", 0.0)))
    width = _clamp(float(character.get("stereo_width", global_morph["spatiality"])))
    rel = relative or {}
    raw_mass = _clamp(0.82 * bass + 0.18 * global_morph["massiveness"])
    raw_fragility = _clamp(max(brightness, global_morph["fragility"] * 0.65))
    massiveness = _clamp(0.54 * raw_mass + 0.46 * float(rel.get("bass", raw_mass)))
    fragility = _clamp(0.50 * raw_fragility + 0.50 * float(rel.get("brightness", raw_fragility)))
    articulation = _clamp(0.58 * percussive + 0.42 * float(rel.get("percussiveness", percussive)))
    width = _clamp(0.62 * width + 0.38 * float(rel.get("stereo_width", width)))

    if silence:
        body_count = 1
    else:
        body_count = int(round(3 + 6.5 * fragility + 2.0 * articulation - 1.5 * massiveness))
        body_count = max(2, min(11, body_count))

    primary_radius = 2.8 + 8.5 * massiveness - 1.8 * fragility
    primary_radius = max(1.2, primary_radius)
    base_orbit = 8.0 + 10.0 * massiveness + 5.0 * width
    bodies: list[dict[str, Any]] = []
    for index in range(body_count):
        primary = index == 0
        layer = max(0, index - 1)
        if primary:
            radius = primary_radius
            orbit_radius = 0.0
            angular_rate = 0.0
            eccentricity = 0.0
            inclination = 0.0
            phase = 0.0
        else:
            delicate_scale = 0.32 - 0.16 * fragility
            radius = max(0.16, primary_radius * (delicate_scale / math.sqrt(index)) * rng.uniform(0.8, 1.2))
            orbit_radius = base_orbit + layer * (2.8 + 3.8 * fragility) + rng.uniform(-1.0, 1.0)
            angular_rate = (0.11 + 0.075 * index + 0.14 * articulation + 0.06 * fragility) * rng.choice([-1, 1])
            eccentricity = _clamp(0.04 + 0.28 * fragility + rng.uniform(-0.03, 0.08), 0.0, 0.6)
            inclination = rng.uniform(-0.75, 0.75) * (0.3 + 0.9 * fragility)
            phase = rng.uniform(0.0, math.tau)
        bodies.append(
            {
                "id": f"{label.lower()}-{index}",
                "primary": primary,
                "radius": _r(radius),
                "orbit_radius": _r(orbit_radius),
                "angular_rate": _r(angular_rate),
                "eccentricity": _r(eccentricity),
                "inclination": _r(inclination),
                "phase": _r(phase),
                "vertical_bias": _r((index % 3 - 1) * fragility * 2.0),
            }
        )

    architecture = "monolith" if massiveness > 0.68 else "filigree" if fragility > 0.53 else "balanced"
    return {
        "id": label,
        "architecture": architecture,
        "massiveness": _r(massiveness),
        "fragility": _r(fragility),
        "articulation": _r(articulation),
        "base_spread": _r(0.75 + 1.5 * width + 0.45 * fragility),
        "ring_count": 1 if silence else max(2, min(8, int(round(2 + 5 * fragility + 1.5 * articulation)))),
        "plane_tilt": _r(rng.uniform(-0.55, 0.55) * (0.35 + fragility)),
        "precession": _r(rng.uniform(-0.11, 0.11) * (0.4 + articulation)),
        "bodies": bodies,
    }


def _downsample_curves(frames: Mapping[str, Any], duration: float) -> dict[str, Any]:
    if np is None:
        raise RuntimeError("numpy is required to compile Ballet scene plans")
    ts = np.asarray(frames["timestamps"], dtype=float)
    if len(ts) == 0:
        return {"hz": CURVE_HZ, "samples": []}
    source_hz = len(ts) / max(duration, 1e-9)
    stride = max(1, int(round(source_hz / CURVE_HZ)))
    indices = np.arange(0, len(ts), stride, dtype=int)
    if indices[-1] != len(ts) - 1:
        indices = np.append(indices, len(ts) - 1)
    bands = np.asarray(frames["bands"], dtype=float)
    samples = []
    for i in indices:
        samples.append(
            {
                "t": _r(ts[i], 4),
                "energy": _r(_clamp(frames["energy_norm"][i])),
                "pan": _r(_clamp(frames["pan"][i], -1.0, 1.0)),
                "width": _r(_clamp(frames["stereo_width"][i])),
                "harmonicity": _r(_clamp(frames["harmonic_ratio"][i])),
                "percussiveness": _r(_clamp(frames["percussive_ratio"][i])),
                "spectral_motion": _r(_clamp(float(frames["spectral_flux"][i]) / (1.0 + float(frames["spectral_flux"][i])))),
                "onset": _r(_clamp(float(frames["onset_strength"][i]) / (1.0 + float(frames["onset_strength"][i])))),
                "bass": _r(_clamp(bands[i, 0])),
                "brightness": _r(_clamp(bands[i, 3] * 0.2 + bands[i, 4] * 0.7 + bands[i, 5])),
            }
        )
    return {"hz": CURVE_HZ, "samples": samples}


def _major_transitions(telemetry: Mapping[str, Any]) -> list[dict[str, Any]]:
    sections = list(telemetry.get("sections", []))
    candidates = sections[1:]
    if not candidates:
        return []
    values = sorted(_clamp(s.get("novelty", 0.0)) for s in candidates)
    if not any(values):
        return []

    def quantile(q: float) -> float:
        if len(values) == 1:
            return values[0]
        pos = q * (len(values) - 1)
        lo = int(math.floor(pos))
        hi = min(len(values) - 1, lo + 1)
        f = pos - lo
        return values[lo] * (1.0 - f) + values[hi] * f

    q75, q90 = quantile(0.75), quantile(0.90)
    threshold = min(0.35, max(0.035, q75 + 0.35 * (q90 - q75)))
    ranked = sorted(((_clamp(s.get("novelty", 0.0)), s) for s in candidates if _clamp(s.get("novelty", 0.0)) >= threshold), reverse=True, key=lambda x: x[0])
    duration = float(telemetry.get("source", {}).get("duration_seconds", candidates[-1].get("end", 0.0) or 0.0))
    max_events = max(1, min(12, int(round(duration / 40.0)) or 1))
    min_spacing = max(4.0, min(12.0, duration / 30.0 if duration else 4.0))

    # Preserve every unequivocally strong absolute boundary. Adaptive ranking is
    # only for real-song cases whose meaningful section novelty lives lower.
    absolute = [(novelty, section) for novelty, section in ranked if novelty >= 0.75]
    chosen: list[tuple[float, Mapping[str, Any]]] = list(absolute)
    for novelty, section in ranked:
        if novelty >= 0.75:
            continue
        t = float(section["start"])
        if any(abs(t - float(other[1]["start"])) < min_spacing for other in chosen):
            continue
        chosen.append((novelty, section))
        if len(chosen) >= max_events + len(absolute):
            break

    out = []
    for novelty, section in sorted(chosen, key=lambda x: float(x[1]["start"])):
        rank = sum(v <= novelty for v in values) / len(values)
        visual_novelty = max(novelty, 0.45 + 0.40 * rank)
        out.append({
            "time": _r(section["start"], 4),
            "source_novelty": _r(novelty),
            "relative_rank": _r(rank),
            "novelty": _r(_clamp(visual_novelty)),
            "to_motif": section.get("label", "A"),
            "kind": "collapse-release" if novelty >= 0.75 or rank >= 0.96 else "plane-fold",
        })
    return out


def _anticipation(curves: dict[str, Any], transitions: list[dict[str, Any]], duration: float) -> None:
    samples = curves["samples"]
    if not samples:
        return
    window = min(4.0, max(1.25, duration * 0.22))
    for sample in samples:
        t = sample["t"]
        future = [tr for tr in transitions if tr["time"] >= t]
        if not future:
            sample.update({"anticipation": 0.0, "next_transition": None, "time_to_transition": None})
            continue
        tr = future[0]
        delta = tr["time"] - t
        strength = tr["novelty"] * max(0.0, 1.0 - delta / window) ** 2
        sample.update(
            {
                "anticipation": _r(strength),
                "next_transition": tr["time"],
                "time_to_transition": _r(delta, 4),
            }
        )


def _bars(telemetry: Mapping[str, Any], bpm: float | None) -> list[dict[str, Any]]:
    out = []
    tempo_factor = _clamp(((bpm or 90.0) - 60.0) / 120.0)
    for bar in telemetry.get("bars", []):
        energy = _clamp(bar.get("average_energy", 0.0))
        trend = float(bar.get("energy_trend", 0.0))
        percussion = _clamp(bar.get("percussiveness", 0.0))
        novelty = _clamp(bar.get("novelty", 0.0))
        pressure = _clamp(0.66 * energy + 0.22 * max(0.0, trend) + 0.12 * percussion)
        tension = _clamp(0.58 * pressure + 0.24 * max(0.0, trend) + 0.18 * novelty)
        out.append(
            {
                "index": bar["index"],
                "start": _r(bar["start"], 4),
                "end": _r(bar["end"], 4),
                "pressure": _r(pressure),
                "tension": _r(tension),
                "orbit_scale": _r(1.32 - 0.56 * pressure),
                "angular_velocity": _r(0.62 + 1.25 * pressure + 0.45 * tempo_factor),
                "spatial_spread": _r(0.72 + 1.45 * _clamp(bar.get("stereo_width", 0.0)) + 0.22 * (1.0 - pressure)),
                "articulation": _r(percussion),
                "novelty": _r(novelty),
                "bass": _r(_clamp(bar.get("bass", 0.0))),
                "brightness": _r(_clamp(bar.get("brightness", 0.0))),
            }
        )
    return out


def _sections(telemetry: Mapping[str, Any]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    out = []
    for section in telemetry.get("sections", []):
        label = section.get("label", "A")
        repeat = label in seen
        similarity = section.get("similarity_to_first_same_label")
        mutation = 0.0 if not repeat else 1.0 - _clamp(1.0 if similarity is None else similarity)
        out.append(
            {
                "index": section["index"],
                "start": _r(section["start"], 4),
                "end": _r(section["end"], 4),
                "motif_id": label,
                "repeat": repeat,
                "repeat_similarity": None if similarity is None else _r(_clamp(similarity)),
                "mutation": _r(mutation),
                "transition_in": _r(_clamp(section.get("novelty", 0.0))),
            }
        )
        seen.add(label)
    return out


def _events(telemetry: Mapping[str, Any], frames: Mapping[str, Any], transitions: list[dict[str, Any]]) -> dict[str, Any]:
    beats = [
        {
            "time": _r(b["time"], 4),
            "strength": _r(_clamp(b.get("strength", 0.0))),
            "character": _r(_clamp(0.55 * b.get("percussive", 0.0) + 0.45 * b.get("bass", 0.0))),
        }
        for b in telemetry.get("beats", [])
    ]
    onset_indices = []
    if np is not None:
        onset_indices = np.flatnonzero(np.asarray(frames["onset_event"]) > 0).tolist()
    onsets = [
        {
            "time": _r(float(frames["timestamps"][i]), 4),
            "strength": _r(_clamp(float(frames["onset_strength"][i]) / (1.0 + float(frames["onset_strength"][i])))),
        }
        for i in onset_indices
    ]
    return {"beats": beats, "onsets": onsets, "transitions": transitions}


def _camera_plan(duration: float, sections: list[dict[str, Any]], transitions: list[dict[str, Any]]) -> dict[str, Any]:
    shots: list[dict[str, Any]] = []
    opening_end = min(duration, max(1.0, min(3.0, duration * 0.18)))
    shots.append({"start": 0.0, "end": _r(opening_end, 4), "type": "establishing", "target": "active"})
    for sec in sections:
        start = max(sec["start"], opening_end if sec["index"] == 0 else sec["start"])
        end = sec["end"]
        if end - start > 0.2:
            shots.append(
                {
                    "start": _r(start, 4),
                    "end": _r(end, 4),
                    "type": "repeat-callback" if sec["repeat"] else ("orbit-follow" if sec["index"] % 2 == 0 else "close-pass"),
                    "target": sec["motif_id"],
                }
            )
    for tr in transitions:
        lead = min(2.0, max(0.7, duration * 0.08))
        shots.append(
            {
                "start": _r(max(0.0, tr["time"] - lead), 4),
                "end": _r(min(duration, tr["time"] + 0.8), 4),
                "type": "anticipation-reveal",
                "target": tr["to_motif"],
                "priority": 2,
            }
        )
    final_start = max(0.0, duration - max(1.2, duration * 0.13))
    shots.append({"start": _r(final_start, 4), "end": _r(duration, 4), "type": "final-sculpture", "target": "all", "priority": 3})
    shots.sort(key=lambda x: (x["start"], x.get("priority", 0)))
    return {"shots": shots}


def compile_scene_plan(telemetry: Mapping[str, Any], frames: Mapping[str, Any], seed: int = 0) -> dict[str, Any]:
    if telemetry.get("schema_version") != "0.1":
        raise ValueError(f"expected telemetry schema 0.1, got {telemetry.get('schema_version')!r}")
    source = telemetry["source"]
    duration = float(source["duration_seconds"])
    source_sha = source["sha256"]
    master_seed = _seed(source_sha, seed)
    global_morph = _global_morphology(telemetry)
    silence = float(telemetry.get("global", {}).get("mean_rms", 0.0)) <= 1e-8

    labels = []
    for section in telemetry.get("sections", []):
        label = section.get("label", "A")
        if label not in labels:
            labels.append(label)
    if not labels:
        labels = ["FREE"]

    has_sections = bool(telemetry.get("sections", []))
    relative_characters = _relative_label_characters(telemetry, labels) if has_sections else {label: None for label in labels}
    motifs = {
        label: _make_motif(label, _character_for_label(telemetry, label), global_morph, master_seed, silence, relative_characters[label])
        for label in labels
    }
    sections = _sections(telemetry)
    transitions = _major_transitions(telemetry)
    curves = _downsample_curves(frames, duration)
    _anticipation(curves, transitions, duration)
    bpm = telemetry.get("global", {}).get("bpm")
    bars = _bars(telemetry, None if bpm is None else float(bpm))

    plan = {
        "metadata": {
            "ballet_plan_version": BALLET_PLAN_VERSION,
            "telemetry_schema_version": telemetry["schema_version"],
            "source_sha256": source_sha,
            "source_filename": source.get("filename"),
            "duration": _r(duration, 4),
            "seed": int(seed),
            "deterministic_seed": str(master_seed),
        },
        "global": {
            **global_morph,
            "bpm": bpm,
            "silence": silence,
            "spatial_scale": _r(70.0 + 65.0 * global_morph["massiveness"] + 25.0 * global_morph["spatiality"]),
            "density_budget": _r(0.12 if silence else _clamp(0.28 + 0.45 * global_morph["fragility"] + 0.2 * global_morph["dynamic_range"])),
            "camera_intensity": _r(0.22 if silence else _clamp(0.35 + 0.5 * global_morph["dynamic_range"])),
        },
        "motifs": motifs,
        "sections": sections,
        "bars": bars,
        "curves": curves,
        "events": _events(telemetry, frames, transitions),
        "camera": _camera_plan(duration, sections, transitions),
    }
    validate_scene_plan(plan)
    return plan


def validate_scene_plan(plan: Mapping[str, Any]) -> None:
    meta = plan.get("metadata", {})
    if meta.get("ballet_plan_version") != BALLET_PLAN_VERSION:
        raise ValueError("invalid Ballet plan version")
    duration = float(meta.get("duration", -1.0))
    if duration <= 0.0:
        raise ValueError("duration must be positive")
    motifs = plan.get("motifs", {})
    if not motifs:
        raise ValueError("at least one motif is required")
    for sec in plan.get("sections", []):
        if sec["motif_id"] not in motifs:
            raise ValueError("section references unknown motif")
        if not (0.0 <= sec["start"] <= sec["end"] <= duration + 1e-3):
            raise ValueError("invalid section interval")
    prev = -1.0
    for sample in plan.get("curves", {}).get("samples", []):
        if sample["t"] < prev:
            raise ValueError("curve samples must be ordered")
        prev = sample["t"]


def compile_scene_plan_files(input_dir: str | Path, output_path: str | Path, seed: int = 0) -> dict[str, Any]:
    if np is None:
        raise RuntimeError("numpy is required to compile Ballet scene plans")
    input_dir = Path(input_dir)
    telemetry = json.loads((input_dir / "telemetry.json").read_text())
    with np.load(input_dir / telemetry["dense"]["file"]) as loaded:
        frames = {name: loaded[name] for name in loaded.files}
        plan = compile_scene_plan(telemetry, frames, seed=seed)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(plan, sort_keys=True, indent=2, separators=(",", ": ")) + "\n"
    output_path.write_text(payload)
    return plan
