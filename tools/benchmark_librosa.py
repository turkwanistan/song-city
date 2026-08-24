"""Benchmark optional librosa MIR features against accepted deterministic fallback.

This is evidence only. It never changes the production backend.
"""

from __future__ import annotations

import hashlib
import json
import math
import statistics
import tempfile
import time
from pathlib import Path

import librosa
import numpy as np

from songcity_telemetry.config import DEFAULT_CONFIG
from songcity_telemetry.decode import load_audio
from songcity_telemetry.dsp import analyze_frames
from tests.fixture_factory import make_fixture

SR = int(DEFAULT_CONFIG["sample_rate"])
HOP = int(DEFAULT_CONFIG["hop_length"])
NFFT = int(DEFAULT_CONFIG["fft_size"])
MELS = int(DEFAULT_CONFIG["mel_bins"])


def _canonical(name: str, root: Path):
    path = root / f"{name}.wav"
    make_fixture(name, path)
    return load_audio(path, SR)


def _pad(y: np.ndarray) -> np.ndarray:
    nframes = int(math.ceil(len(y) / HOP)) if len(y) else 0
    target = 0 if nframes == 0 else (nframes - 1) * HOP + NFFT
    return np.pad(y, (0, max(0, target - len(y))))


def _librosa_bundle(audio) -> dict[str, np.ndarray]:
    y = _pad(np.asarray(audio.mono, dtype=np.float32))
    if y.size == 0:
        return {}
    D = librosa.stft(y, n_fft=NFFT, hop_length=HOP, win_length=NFFT, window="hann", center=False)
    mag = np.abs(D)
    power = mag**2
    H, P = librosa.decompose.hpss(D, power=2.0, margin=1.0)
    hp = np.sum(np.abs(H) ** 2, axis=0)
    pp = np.sum(np.abs(P) ** 2, axis=0)
    total = hp + pp
    hratio = np.divide(hp, total, out=np.zeros_like(hp), where=total > 1e-20)
    pratio = np.divide(pp, total, out=np.zeros_like(pp), where=total > 1e-20)
    return {
        "centroid": librosa.feature.spectral_centroid(S=mag, sr=SR)[0],
        "bandwidth": librosa.feature.spectral_bandwidth(S=mag, sr=SR)[0],
        "rolloff": librosa.feature.spectral_rolloff(S=mag, sr=SR, roll_percent=0.85)[0],
        "flatness": librosa.feature.spectral_flatness(S=mag)[0],
        "mel": librosa.feature.melspectrogram(S=power, sr=SR, n_mels=MELS, fmin=20.0, fmax=SR / 2.0),
        "chroma": librosa.feature.chroma_stft(S=power, sr=SR, n_fft=NFFT),
        "onset": librosa.onset.onset_strength(S=librosa.power_to_db(power + 1e-20), sr=SR, hop_length=HOP, center=False),
        "harmonic_ratio": hratio,
        "percussive_ratio": pratio,
    }


def _core_mean(values: np.ndarray, trim: int = 4) -> float:
    x = values[trim:-trim] if len(values) > 2 * trim else values
    return float(np.mean(x)) if len(x) else 0.0


def _nearest_window_max(values, time_s: float, radius: int = 2) -> float:
    idx = int(round(time_s * SR / HOP))
    lo = max(0, idx - radius)
    hi = min(len(values), idx + radius + 1)
    return max((float(x) for x in values[lo:hi]), default=0.0)


def _non_click_mean(values, duration: float, radius: int = 3) -> float:
    blocked: set[int] = set()
    t = 0.0
    while t < duration:
        idx = int(round(t * SR / HOP))
        blocked.update(range(max(0, idx - radius), min(len(values), idx + radius + 1)))
        t += 0.5
    keep = [float(v) for i, v in enumerate(values) if i not in blocked]
    return statistics.mean(keep) if keep else 0.0


def _array_digest(bundle: dict[str, np.ndarray]) -> str:
    h = hashlib.sha256()
    for key in sorted(bundle):
        h.update(key.encode())
        h.update(np.ascontiguousarray(bundle[key]).tobytes())
    return h.hexdigest()


def main() -> None:
    started = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="songcity-librosa-") as td:
        root = Path(td)
        tone60 = _canonical("sine_60hz", root)
        tone8k = _canonical("sine_8khz", root)
        clicks = _canonical("click_120", root)
        mixed = _canonical("harmonic_impulses", root)
        abab = _canonical("abab", root)

        fb60, _, _ = analyze_frames(tone60, DEFAULT_CONFIG)
        fb8k, _, _ = analyze_frames(tone8k, DEFAULT_CONFIG)
        fbclick, _, _ = analyze_frames(clicks, DEFAULT_CONFIG)
        fbmixed, _, _ = analyze_frames(mixed, DEFAULT_CONFIG)

        lb60 = _librosa_bundle(tone60)
        lb8k = _librosa_bundle(tone8k)
        lbclick = _librosa_bundle(clicks)
        lbmixed = _librosa_bundle(mixed)

        # Synthetic ground-truth accuracy.
        feature_accuracy = {
            "fallback_centroid_60_error_hz": abs(statistics.mean(fb60["centroid_hz"][4:-4]) - 60.0),
            "librosa_centroid_60_error_hz": abs(_core_mean(lb60["centroid"]) - 60.0),
            "fallback_centroid_8k_error_hz": abs(statistics.mean(fb8k["centroid_hz"][4:-4]) - 8000.0),
            "librosa_centroid_8k_error_hz": abs(_core_mean(lb8k["centroid"]) - 8000.0),
        }

        # HPSS quality: sustained tone should be harmonic, isolated clicks percussive,
        # and mixed signal should show a click-vs-background percussive contrast.
        beat_times = [i * 0.5 for i in range(20)]
        fb_click_peak = statistics.mean(_nearest_window_max(fbclick["percussive_ratio"], t) for t in beat_times)
        lb_click_peak = statistics.mean(_nearest_window_max(lbclick["percussive_ratio"], t) for t in beat_times)
        mixed_times = [i * 0.5 for i in range(12)]
        fb_mixed_click = statistics.mean(_nearest_window_max(fbmixed["percussive_ratio"], t) for t in mixed_times)
        lb_mixed_click = statistics.mean(_nearest_window_max(lbmixed["percussive_ratio"], t) for t in mixed_times)
        fb_mixed_bg = _non_click_mean(fbmixed["percussive_ratio"], mixed.duration_seconds)
        lb_mixed_bg = _non_click_mean(lbmixed["percussive_ratio"], mixed.duration_seconds)
        hpss = {
            "fallback_tone_harmonic_mean": statistics.mean(fb60["harmonic_ratio"][4:-4]),
            "librosa_tone_harmonic_mean": _core_mean(lb60["harmonic_ratio"]),
            "fallback_click_percussive_peak_mean": fb_click_peak,
            "librosa_click_percussive_peak_mean": lb_click_peak,
            "fallback_mixed_click_percussive_mean": fb_mixed_click,
            "librosa_mixed_click_percussive_mean": lb_mixed_click,
            "fallback_mixed_background_percussive_mean": fb_mixed_bg,
            "librosa_mixed_background_percussive_mean": lb_mixed_bg,
            "fallback_mixed_separation": fb_mixed_click - fb_mixed_bg,
            "librosa_mixed_separation": lb_mixed_click - lb_mixed_bg,
        }

        # Harmonic identity sanity: fixture is dominated by A (220/440 Hz -> pitch class 9).
        fb_chroma_mean = np.mean(np.asarray(fbmixed["chroma"], dtype=float), axis=0)
        lb_chroma_mean = np.mean(lbmixed["chroma"], axis=1)
        harmonic_identity = {
            "expected_pitch_class": 9,
            "fallback_dominant_pitch_class": int(np.argmax(fb_chroma_mean)),
            "librosa_dominant_pitch_class": int(np.argmax(lb_chroma_mean)),
            "fallback_expected_share": float(fb_chroma_mean[9]),
            "librosa_expected_share": float(lb_chroma_mean[9] / max(1e-20, np.sum(lb_chroma_mean))),
        }

        # Warm then benchmark representative 16 s fixture. Librosa bundle excludes
        # stereo and custom bands, so runtime is evidence, not an apples-to-apples replacement score.
        _librosa_bundle(abab)
        analyze_frames(abab, DEFAULT_CONFIG)
        fallback_times = []
        librosa_times = []
        for _ in range(3):
            t0 = time.perf_counter(); analyze_frames(abab, DEFAULT_CONFIG); fallback_times.append(time.perf_counter() - t0)
            t0 = time.perf_counter(); _librosa_bundle(abab); librosa_times.append(time.perf_counter() - t0)

        first = _librosa_bundle(abab)
        second = _librosa_bundle(abab)
        determinism = {
            "librosa_digest_a": _array_digest(first),
            "librosa_digest_b": _array_digest(second),
            "byte_identical_arrays": _array_digest(first) == _array_digest(second),
        }

        result = {
            "librosa_version": librosa.__version__,
            "numpy_version": np.__version__,
            "config": {"sample_rate": SR, "hop_length": HOP, "fft_size": NFFT, "mel_bins": MELS},
            "feature_accuracy": feature_accuracy,
            "hpss": hpss,
            "harmonic_identity": harmonic_identity,
            "runtime": {
                "fixture": "abab",
                "duration_seconds": abab.duration_seconds,
                "fallback_seconds_median": statistics.median(fallback_times),
                "librosa_bundle_seconds_median": statistics.median(librosa_times),
                "fallback_runs": fallback_times,
                "librosa_runs": librosa_times,
            },
            "determinism": determinism,
            "notes": [
                "Production robust beat gating is intentionally not replaced or benchmark-selected here.",
                "Runtime is directional: fallback includes custom bands/stereo while librosa bundle does not.",
                "Promotion requires measured semantic/quality benefit, not library availability alone.",
            ],
            "wall_seconds": time.perf_counter() - started,
        }

    out = Path("artifacts/backend_benchmark/librosa.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
