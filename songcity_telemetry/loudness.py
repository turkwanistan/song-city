"""True loudness measurement via FFmpeg EBU R128."""

from __future__ import annotations

import math
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class LoudnessResult:
    integrated_lufs: float | None
    loudness_range_lu: float | None
    momentary_max_lufs: float | None
    short_term_max_lufs: float | None
    backend: str
    warning: str | None = None


_SUMMARY_I = re.compile(r"^\s*I:\s+(-?(?:\d+(?:\.\d+)?|inf))\s+LUFS\s*$", re.MULTILINE | re.IGNORECASE)
_SUMMARY_LRA = re.compile(r"^\s*LRA:\s+(-?(?:\d+(?:\.\d+)?|inf))\s+LU\s*$", re.MULTILINE | re.IGNORECASE)
_FRAME_M = re.compile(r"\bM:\s*(-?(?:\d+(?:\.\d+)?|inf))\b", re.IGNORECASE)
_FRAME_S = re.compile(r"\bS:\s*(-?(?:\d+(?:\.\d+)?|inf))\b", re.IGNORECASE)


def _finite_number(value: str | None) -> float | None:
    if value is None:
        return None
    try:
        number = float(value)
    except ValueError:
        return None
    return number if math.isfinite(number) else None


def _last_match(pattern: re.Pattern[str], text: str) -> float | None:
    matches = pattern.findall(text)
    return _finite_number(matches[-1]) if matches else None


def _max_matches(pattern: re.Pattern[str], text: str) -> float | None:
    values = [_finite_number(x) for x in pattern.findall(text)]
    finite = [x for x in values if x is not None]
    return max(finite) if finite else None


def measure_ebur128(path: str | Path, timeout: int = 120) -> LoudnessResult:
    """Measure source loudness without altering audio.

    Returns nullable values rather than inventing LUFS when FFmpeg is absent,
    the stream is silent/too short, or EBU R128 cannot produce a finite value.
    """

    source = Path(path)
    if shutil.which("ffmpeg") is None:
        return LoudnessResult(None, None, None, None, "unavailable", "ffmpeg unavailable")

    command = [
        "ffmpeg",
        "-hide_banner",
        "-nostats",
        "-loglevel",
        "verbose",
        "-i",
        str(source),
        "-map",
        "0:a:0",
        "-filter:a",
        "ebur128=framelog=verbose",
        "-f",
        "null",
        "-",
    ]
    try:
        result = subprocess.run(command, check=False, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return LoudnessResult(None, None, None, None, "ffmpeg-ebur128", f"EBU R128 failed: {exc}")

    text = (result.stderr or "") + "\n" + (result.stdout or "")
    integrated = _last_match(_SUMMARY_I, text)
    lra = _last_match(_SUMMARY_LRA, text)
    momentary_max = _max_matches(_FRAME_M, text)
    short_term_max = _max_matches(_FRAME_S, text)

    warning = None
    if result.returncode != 0:
        warning = f"EBU R128 exited {result.returncode}"
    elif integrated is None:
        warning = "EBU R128 did not produce finite integrated loudness"

    return LoudnessResult(
        integrated_lufs=integrated,
        loudness_range_lu=lra,
        momentary_max_lufs=momentary_max,
        short_term_max_lufs=short_term_max,
        backend="ffmpeg-ebur128",
        warning=warning,
    )
