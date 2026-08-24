"""Authoritative Song City telemetry pipeline."""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import math
import re
import statistics
import time
from pathlib import Path
from typing import Any

from .config import DEFAULT_CONFIG, FRAME_ARRAYS, SCHEMA_VERSION
from .decode import capabilities, load_audio
from .dsp import BAND_NAMES, analyze_frames
from .loudness import measure_ebur128
from .npzio import write_npz
from .rhythm import analyze_rhythm
from .structure import analyze_structure
from .validation import validate_all


def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def _sha256_path(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _safe_stem(path: Path) -> str:
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", path.stem).strip("._")
    return stem or "song"


def _json_bytes(value: Any) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")


def _write_json(path: Path, value: Any) -> None:
    path.write_bytes(_json_bytes(value))


def _extreme(frames: dict[str, Any], key: str, mode: str = "max") -> dict[str, float]:
    values = [float(x) for x in frames[key]]
    if not values:
        return {"time": 0.0, "value": 0.0}
    idx = max(range(len(values)), key=values.__getitem__) if mode == "max" else min(range(len(values)), key=values.__getitem__)
    return {"time": round(float(frames["timestamps"][idx]), 6), "value": round(values[idx], 6)}


def _band_extreme(frames: dict[str, Any], band_index: int) -> dict[str, float]:
    values = [float(row[band_index]) for row in frames["bands"]]
    if not values:
        return {"time": 0.0, "value": 0.0}
    idx = max(range(len(values)), key=values.__getitem__)
    return {"time": round(float(frames["timestamps"][idx]), 6), "value": round(values[idx], 6)}


def _variation(frames: dict[str, Any]) -> dict[str, float]:
    def sd(values: list[float]) -> float:
        return statistics.pstdev(values) if len(values) > 1 else 0.0
    return {
        "energy_std": round(sd([float(x) for x in frames["energy_norm"]]), 6),
        "brightness_std": round(sd([float(x) for x in frames["centroid_hz"]]), 6),
        "bass_std": round(sd([float(row[0]) for row in frames["bands"]]), 6),
        "stereo_width_std": round(sd([float(x) for x in frames["stereo_width"]]), 6),
        "chroma_change_mean": round(_mean([float(x) for x in frames["chroma_change"]]), 6),
        "spectral_flux_mean": round(_mean([float(x) for x in frames["spectral_flux"]]), 6),
    }


def analyze_song(audio_path: str | Path, output_root: str | Path = "output", config: dict | None = None) -> Path:
    started = time.perf_counter()
    cfg = copy.deepcopy(DEFAULT_CONFIG if config is None else config)
    audio = load_audio(audio_path, int(cfg["sample_rate"]))
    frames, normalization, dsp_diagnostics = analyze_frames(audio, cfg)
    bpm, beats, bars, rhythm_diag = analyze_rhythm(frames, audio.duration_seconds, cfg)
    sections, structure_diag = analyze_structure(bars, audio.duration_seconds, cfg)
    loudness = measure_ebur128(audio.path)

    caps = capabilities()
    librosa_available = importlib.util.find_spec("librosa") is not None
    beat_this_available = importlib.util.find_spec("beat_this") is not None
    warnings: list[str] = []
    if not (caps["ffmpeg"] and caps["ffprobe"]):
        warnings.append("ffmpeg/ffprobe unavailable: compressed-codec equivalence and EBU R128 loudness not available")
    elif loudness.warning:
        warnings.append(loudness.warning)
    if not librosa_available:
        warnings.append("librosa not active in current runtime: deterministic schema 0.1 MIR backend used")
    if not beat_this_available:
        warnings.append("Beat This unavailable: optional checkpoint benchmark not run")

    telemetry = {
        "schema_version": SCHEMA_VERSION,
        "source": {
            "filename": audio.path.name,
            "sha256": audio.sha256,
            "source_sample_rate": audio.source_sample_rate,
            "canonical_sample_rate": audio.sample_rate,
            "channels": audio.channels,
            "duration_seconds": round(audio.duration_seconds, 9),
            "codec": audio.codec,
            "container": audio.container,
        },
        "analysis": {
            "config": cfg,
            "backends": {
                "decode": audio.backend,
                "frame_dsp": "stdlib-deterministic-fft",
                "hpss": "median-wiener-fallback",
                "beats": rhythm_diag["tempo_backend"],
                "bars": rhythm_diag["bar_backend"],
                "structure": structure_diag["backend"],
                "loudness": loudness.backend,
                "librosa_available": librosa_available,
                "beat_this_available": beat_this_available,
            },
        },
        "global": {
            "bpm": bpm,
            "integrated_lufs": None if loudness.integrated_lufs is None else round(loudness.integrated_lufs, 3),
            "loudness_range_lu": None if loudness.loudness_range_lu is None else round(loudness.loudness_range_lu, 3),
            "mean_rms": round(_mean([float(x) for x in frames["rms"]]), 9),
            "mean_db_rms": round(_mean([float(x) for x in frames["db_rms"]]), 6),
            "mean_centroid_hz": round(_mean([float(x) for x in frames["centroid_hz"]]), 6),
            "mean_stereo_width": round(_mean([float(x) for x in frames["stereo_width"]]), 6),
            "mean_band_fraction": {
                name: round(_mean([float(row[i]) for row in frames["bands"]]), 6)
                for i, name in enumerate(BAND_NAMES)
            },
        },
        "dense": {
            "frame_count": len(frames["timestamps"]),
            "timeline_hz": round(float(cfg["sample_rate"]) / float(cfg["hop_length"]), 9),
            "file": "frames.npz",
            "arrays": FRAME_ARRAYS,
        },
        "beats": beats,
        "bars": bars,
        "sections": sections,
        "normalization": {
            "global_rule": cfg["normalization"],
            "series": normalization,
        },
        "diagnostics": {
            "warnings": warnings,
            "dsp": dsp_diagnostics,
            "loudness": {
                "backend": loudness.backend,
                "momentary_max_lufs": None if loudness.momentary_max_lufs is None else round(loudness.momentary_max_lufs, 3),
                "short_term_max_lufs": None if loudness.short_term_max_lufs is None else round(loudness.short_term_max_lufs, 3),
            },
            "rhythm": rhythm_diag,
            "structure": structure_diag,
        },
    }
    validate_all(telemetry, frames)

    out_dir = Path(output_root) / _safe_stem(Path(audio_path))
    out_dir.mkdir(parents=True, exist_ok=True)
    telemetry_path = out_dir / "telemetry.json"
    frames_path = out_dir / "frames.npz"
    report_path = out_dir / "report.json"
    _write_json(telemetry_path, telemetry)
    shapes = write_npz(frames_path, frames)

    largest_transition = {"time": 0.0, "value": 0.0}
    if len(bars) > 1:
        bar = max(bars[1:], key=lambda item: float(item["novelty"]))
        largest_transition = {"time": float(bar["start"]), "value": float(bar["novelty"])}
    brightest = _extreme(frames, "centroid_hz", "max")
    widest = _extreme(frames, "stereo_width", "max")
    report = {
        "schema_version": SCHEMA_VERSION,
        "source_sha256": audio.sha256,
        "duration_seconds": round(audio.duration_seconds, 6),
        "bpm": bpm,
        "integrated_lufs": telemetry["global"]["integrated_lufs"],
        "loudness_range_lu": telemetry["global"]["loudness_range_lu"],
        "beat_count": len(beats),
        "bar_count": len(bars),
        "section_count": len(sections),
        "section_pattern": structure_diag["pattern"],
        "onset_count": sum(int(x) for x in frames["onset_event"]),
        "strongest_region": _extreme(frames, "energy_norm", "max"),
        "quietest_region": _extreme(frames, "energy_norm", "min"),
        "strongest_bass": _band_extreme(frames, 0),
        "brightest_region": {"time": brightest["time"], "centroid_hz": brightest["value"]},
        "widest_stereo": widest,
        "largest_transition": {"time": round(largest_transition["time"], 6), "novelty": round(largest_transition["value"], 6)},
        "variation": _variation(frames),
        "runtime_seconds": round(time.perf_counter() - started, 6),
        "real_time_factor": round((time.perf_counter() - started) / max(audio.duration_seconds, 1e-9), 6),
        "payload_size_bytes": telemetry_path.stat().st_size + frames_path.stat().st_size,
        "files": {
            "telemetry.json": {"bytes": telemetry_path.stat().st_size, "sha256": _sha256_path(telemetry_path)},
            "frames.npz": {"bytes": frames_path.stat().st_size, "sha256": _sha256_path(frames_path)},
        },
        "npz_shapes": {name: list(shape) for name, shape in shapes.items()},
        "warnings": warnings,
    }
    _write_json(report_path, report)
    return out_dir
