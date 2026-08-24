"""Deterministic synthetic audio fixture generators.

This module is test-only by design; production analysis never imports it.
"""

from __future__ import annotations

import hashlib
import json
import math
import wave
from pathlib import Path

SR = 22050
GENERATOR_VERSION = 1


def _clip(x: float) -> float:
    return max(-1.0, min(1.0, x))


def _write(path: Path, channels: list[list[float]], sr: int = SR) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    n = min(len(c) for c in channels)
    raw = bytearray()
    for i in range(n):
        for channel in channels:
            sample = int(round(_clip(channel[i]) * 32767.0))
            raw.extend(sample.to_bytes(2, "little", signed=True))
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(len(channels))
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(bytes(raw))
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _tone(freq: float, seconds: float, amp: float = 0.6, phase: float = 0.0) -> list[float]:
    return [amp * math.sin(2.0 * math.pi * freq * i / SR + phase) for i in range(round(seconds * SR))]


def _silence(seconds: float) -> list[float]:
    return [0.0] * round(seconds * SR)


def _add_clicks(signal: list[float], bpm: float, accent_every: int | None = None, start: float = 0.0) -> None:
    beat_period = 60.0 / bpm
    beat = 0
    t = start
    click_len = round(0.018 * SR)
    while t < len(signal) / SR:
        pos = round(t * SR)
        amp = 0.85 if accent_every and beat % accent_every == 0 else 0.48
        freq = 1700.0 if accent_every and beat % accent_every == 0 else 1100.0
        for j in range(click_len):
            idx = pos + j
            if idx >= len(signal):
                break
            env = math.exp(-7.0 * j / max(1, click_len))
            signal[idx] += amp * env * math.sin(2.0 * math.pi * freq * j / SR)
        beat += 1
        t = start + beat * beat_period


def make_fixture(name: str, path: Path) -> dict:
    if name == "silence":
        channels = [_silence(2.0)]
        truth = {"kind": "silence", "duration": 2.0}
    elif name == "sine_60hz":
        channels = [_tone(60.0, 2.0)]
        truth = {"kind": "tone", "frequency_hz": 60.0, "dominant_band": "bass"}
    elif name == "sine_8khz":
        channels = [_tone(8000.0, 2.0)]
        truth = {"kind": "tone", "frequency_hz": 8000.0, "dominant_band": "air"}
    elif name == "amplitude_ramp":
        n = round(4.0 * SR)
        channels = [[(i / max(1, n - 1)) * 0.75 * math.sin(2 * math.pi * 330 * i / SR) for i in range(n)]]
        truth = {"kind": "ramp", "duration": 4.0, "energy_direction": "increasing"}
    elif name == "click_120":
        x = _silence(10.0)
        _add_clicks(x, 120.0)
        channels = [x]
        truth = {"kind": "click", "bpm": 120.0, "beat_period": 0.5}
    elif name == "accented_4_4":
        x = _silence(12.0)
        _add_clicks(x, 120.0, accent_every=4)
        channels = [x]
        truth = {"kind": "meter", "bpm": 120.0, "beats_per_bar": 4, "downbeat_period": 2.0}
    elif name == "stereo_motion":
        seconds = 8.0
        n = round(seconds * SR)
        left: list[float] = []
        right: list[float] = []
        for i in range(n):
            t = i / SR
            base_l = 0.55 * math.sin(2 * math.pi * 330 * t)
            base_r = 0.55 * math.sin(2 * math.pi * 330 * t + math.pi / 2)
            if t < 2.0:      # left
                l, r = base_l, 0.0
            elif t < 4.0:    # centered mono
                l = r = base_l
            elif t < 6.0:    # right
                l, r = 0.0, base_l
            else:            # widening: side grows from 0 to quadrature
                mix = (t - 6.0) / 2.0
                l = base_l
                r = (1.0 - mix) * base_l + mix * base_r
            left.append(l)
            right.append(r)
        channels = [left, right]
        truth = {"kind": "stereo", "segments": {"left": [0, 2], "center": [2, 4], "right": [4, 6], "widening": [6, 8]}}
    elif name == "harmonic_impulses":
        n = round(6.0 * SR)
        x = [0.38 * math.sin(2 * math.pi * 220 * i / SR) + 0.2 * math.sin(2 * math.pi * 440 * i / SR) for i in range(n)]
        _add_clicks(x, 120.0)
        channels = [x]
        truth = {"kind": "hpss", "harmonic_hz": [220, 440], "impulse_bpm": 120.0}
    elif name == "abab":
        segment_seconds = 4.0
        segment_samples = round(segment_seconds * SR)
        x: list[float] = []
        for label in "ABAB":
            base = 220.0 if label == "A" else 659.255
            for i in range(segment_samples):
                t = i / SR
                value = 0.36 * math.sin(2 * math.pi * base * t)
                value += 0.14 * math.sin(2 * math.pi * base * 2 * t)
                x.append(value)
        _add_clicks(x, 120.0, accent_every=4)
        channels = [x]
        truth = {"kind": "structure", "bpm": 120.0, "pattern": "A-B-A-B", "boundaries": [4.0, 8.0, 12.0]}
    elif name == "gradual_buildup":
        n = round(8.0 * SR)
        x = []
        for i in range(n):
            p = i / max(1, n - 1)
            t = i / SR
            x.append((0.08 + 0.62 * p) * math.sin(2 * math.pi * 220 * t) + 0.18 * p * math.sin(2 * math.pi * 1760 * t))
        _add_clicks(x, 120.0)
        channels = [x]
        truth = {"kind": "buildup", "duration": 8.0, "energy_direction": "increasing"}
    elif name == "hard_transition":
        n = round(8.0 * SR)
        half = n // 2
        x = []
        for i in range(n):
            t = i / SR
            if i < half:
                x.append(0.42 * math.sin(2 * math.pi * 110 * t))
            else:
                x.append(0.42 * math.sin(2 * math.pi * 4200 * t))
        _add_clicks(x, 120.0)
        channels = [x]
        truth = {"kind": "transition", "boundary": 4.0, "from": "bass", "to": "treble"}
    else:
        raise KeyError(name)
    sha = _write(path, channels)
    return {"name": name, "sha256": sha, "sample_rate": SR, "channels": len(channels), "truth": truth}


FIXTURE_NAMES = [
    "silence",
    "sine_60hz",
    "sine_8khz",
    "amplitude_ramp",
    "click_120",
    "accented_4_4",
    "stereo_motion",
    "harmonic_impulses",
    "abab",
    "gradual_buildup",
    "hard_transition",
]


def generate_all(directory: Path) -> dict:
    records = [make_fixture(name, directory / f"{name}.wav") for name in FIXTURE_NAMES]
    return {"generator_version": GENERATOR_VERSION, "sample_rate": SR, "fixtures": records}


def write_manifest(directory: Path, manifest_path: Path) -> dict:
    manifest = generate_all(directory)
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return manifest
