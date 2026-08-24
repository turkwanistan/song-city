"""Centralized schema and invariant validation."""

from __future__ import annotations

import math
from typing import Any

from .config import FRAME_ARRAYS, SCHEMA_VERSION


class ValidationError(ValueError):
    """Raised when telemetry violates a frozen invariant."""


def _finite(value: Any, path: str) -> None:
    if isinstance(value, bool) or value is None or isinstance(value, str):
        return
    if isinstance(value, (int, float)):
        if not math.isfinite(float(value)):
            raise ValidationError(f"non-finite value at {path}: {value!r}")
        return
    if isinstance(value, dict):
        for key, child in value.items():
            _finite(child, f"{path}.{key}")
        return
    if isinstance(value, (list, tuple)):
        for idx, child in enumerate(value):
            _finite(child, f"{path}[{idx}]")


def _ordered_ranges(items: list[dict[str, Any]], name: str, duration: float) -> None:
    previous = -1.0
    for idx, item in enumerate(items):
        start = float(item["start"])
        end = float(item["end"])
        if start < -1e-9 or end < start or end > duration + 1e-6:
            raise ValidationError(f"invalid {name}[{idx}] range {start}..{end}")
        if start + 1e-9 < previous:
            raise ValidationError(f"unordered {name} at index {idx}")
        previous = start


def validate_frames(frames: dict[str, Any], duration: float) -> int:
    missing = [name for name in FRAME_ARRAYS if name not in frames]
    if missing:
        raise ValidationError(f"missing frame arrays: {missing}")
    timestamps = frames["timestamps"]
    n = len(timestamps)
    if n == 0 and duration > 0:
        raise ValidationError("non-empty audio produced no frames")
    previous = -1.0
    for idx, value in enumerate(timestamps):
        value = float(value)
        if value < previous - 1e-12:
            raise ValidationError(f"timestamps not monotonic at {idx}")
        if value < -1e-9 or value > duration + 1e-6:
            raise ValidationError(f"timestamp outside duration at {idx}: {value}")
        previous = value
    for name in FRAME_ARRAYS:
        arr = frames[name]
        if len(arr) != n:
            raise ValidationError(f"frame count mismatch for {name}: {len(arr)} != {n}")
    for idx, value in enumerate(frames["energy_norm"]):
        if not 0.0 <= float(value) <= 1.0:
            raise ValidationError(f"energy_norm outside [0,1] at {idx}")
    for idx, row in enumerate(frames["bands"]):
        if len(row) != 6:
            raise ValidationError(f"bands row {idx} must contain 6 values")
        if any(not 0.0 <= float(x) <= 1.0 for x in row):
            raise ValidationError(f"bands row {idx} outside [0,1]")
    for idx, row in enumerate(frames["chroma"]):
        if len(row) != 12:
            raise ValidationError(f"chroma row {idx} must contain 12 values")
        if any(not 0.0 <= float(x) <= 1.0 for x in row):
            raise ValidationError(f"chroma row {idx} outside [0,1]")
    for idx, row in enumerate(frames["mel"]):
        if len(row) != 64:
            raise ValidationError(f"mel row {idx} must contain 64 values")
        if any(float(x) < 0.0 for x in row):
            raise ValidationError(f"mel row {idx} contains negative value")
    for name in ("harmonic_ratio", "percussive_ratio", "stereo_width"):
        for idx, value in enumerate(frames[name]):
            if not 0.0 <= float(value) <= 1.0 + 1e-6:
                raise ValidationError(f"{name} outside [0,1] at {idx}")
    for idx, value in enumerate(frames["pan"]):
        if not -1.0 - 1e-6 <= float(value) <= 1.0 + 1e-6:
            raise ValidationError(f"pan outside [-1,1] at {idx}")
    _finite(frames, "frames")
    return n


def validate_telemetry(telemetry: dict[str, Any], frame_count: int | None = None) -> None:
    if telemetry.get("schema_version") != SCHEMA_VERSION:
        raise ValidationError("schema version missing or unexpected")
    source = telemetry.get("source", {})
    sha = source.get("sha256", "")
    if not isinstance(sha, str) or len(sha) != 64:
        raise ValidationError("source SHA-256 missing or malformed")
    config = telemetry.get("analysis", {}).get("config")
    if not isinstance(config, dict):
        raise ValidationError("analysis config missing")
    duration = float(source.get("duration_seconds", -1.0))
    if duration < 0:
        raise ValidationError("invalid duration")
    dense = telemetry.get("dense", {})
    if frame_count is not None and int(dense.get("frame_count", -1)) != frame_count:
        raise ValidationError("JSON/NPZ frame count mismatch")
    beats = telemetry.get("beats", [])
    previous = -1.0
    for idx, beat in enumerate(beats):
        time = float(beat["time"])
        if time < previous - 1e-9 or time < 0 or time > duration + 1e-6:
            raise ValidationError(f"invalid beat timestamp at {idx}")
        previous = time
        if idx > 0 and float(beat.get("interval", 0.0)) <= 0:
            raise ValidationError(f"invalid beat interval at {idx}")
    bars = telemetry.get("bars", [])
    sections = telemetry.get("sections", [])
    _ordered_ranges(bars, "bars", duration)
    _ordered_ranges(sections, "sections", duration)
    for idx, bar in enumerate(bars):
        beat_indices = bar.get("beat_indices", [])
        if any(not isinstance(i, int) or i < 0 or i >= len(beats) for i in beat_indices):
            raise ValidationError(f"bar {idx} references invalid beat")
    for idx, section in enumerate(sections):
        bar_indices = section.get("bar_indices", [])
        if any(not isinstance(i, int) or i < 0 or i >= len(bars) for i in bar_indices):
            raise ValidationError(f"section {idx} references invalid bar")
    _finite(telemetry, "telemetry")


def validate_all(telemetry: dict[str, Any], frames: dict[str, Any]) -> int:
    duration = float(telemetry["source"]["duration_seconds"])
    count = validate_frames(frames, duration)
    validate_telemetry(telemetry, count)
    return count
