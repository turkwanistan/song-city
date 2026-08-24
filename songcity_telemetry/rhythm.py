"""Deterministic beat tracking and inferred bar construction."""

from __future__ import annotations

import math
from typing import Any

from .config import DEFAULT_CONFIG
from .dsp import dominant_chroma, percentile, robust_normalize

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


def estimate_bpm(frames: dict[str, Any], config: dict | None = None) -> tuple[float | None, float]:
    cfg = DEFAULT_CONFIG if config is None else config
    onset = [float(x) for x in frames["onset_strength"]]
    events = [i for i, x in enumerate(frames["onset_event"]) if int(x)]
    hz = float(cfg["sample_rate"]) / float(cfg["hop_length"])
    min_bpm = float(cfg["tempo_min_bpm"])
    max_bpm = float(cfg["tempo_max_bpm"])
    if not onset or max(onset, default=0.0) <= EPS or len(events) < 2:
        return None, 0.0

    # Consecutive-event interval evidence is highly reliable on deterministic clicks.
    intervals = []
    for a, b in zip(events, events[1:]):
        seconds = (b - a) / hz
        bpm = 60.0 / seconds if seconds > 0 else 0.0
        if min_bpm <= bpm <= max_bpm:
            intervals.append(seconds)
    interval_bpm = None
    if intervals:
        interval_bpm = 60.0 / percentile(intervals, 50.0)

    # Normalized onset autocorrelation provides a music-tolerant periodicity fallback.
    floor = percentile(onset, 50.0)
    x = [max(0.0, value - floor) for value in onset]
    lag_min = max(1, int(math.floor(60.0 * hz / max_bpm)))
    lag_max = min(len(x) - 1, int(math.ceil(60.0 * hz / min_bpm)))
    best_bpm = None
    best_score = -1.0
    if lag_max >= lag_min:
        for lag in range(lag_min, lag_max + 1):
            a = x[lag:]
            b = x[:-lag]
            dot = sum(u * v for u, v in zip(a, b))
            na = math.sqrt(sum(u * u for u in a))
            nb = math.sqrt(sum(v * v for v in b))
            corr = dot / max(EPS, na * nb)
            bpm = 60.0 * hz / lag
            # A broad log-tempo prior only breaks harmonic ties; it cannot invent periodicity.
            prior = math.exp(-0.5 * (math.log2(max(EPS, bpm) / 120.0) / 0.9) ** 2)
            score = corr * (0.85 + 0.15 * prior)
            if score > best_score:
                best_score = score
                best_bpm = bpm

    if interval_bpm is None:
        # Autocorrelation alone is not enough: a stationary tone can create
        # periodic window/leakage modulation. Require at least one plausible
        # transient-to-transient interval before declaring musical tempo.
        return None, max(0.0, min(1.0, best_score))
    if best_bpm is not None:
        # Prefer interval evidence when it agrees with autocorrelation or its octave.
        ratios = [interval_bpm / best_bpm, interval_bpm / (best_bpm * 2.0), interval_bpm / (best_bpm * 0.5)]
        if min(abs(math.log2(max(EPS, r))) for r in ratios) < 0.09:
            bpm = interval_bpm
        elif best_score >= 0.25:
            bpm = best_bpm
        else:
            bpm = interval_bpm
    else:
        bpm = interval_bpm
    if bpm is None or not (min_bpm <= bpm <= max_bpm):
        return None, max(0.0, best_score)
    return round(float(bpm), 6), max(0.0, min(1.0, best_score))


def _best_grid_phase(onset: list[float], period_frames: float) -> float:
    if not onset or period_frames <= 0:
        return 0.0
    period_int = max(1, round(period_frames))
    best_phase = 0
    best_score = -1.0
    for phase in range(period_int):
        score = 0.0
        count = 0
        idx = phase
        while idx < len(onset):
            score += onset[idx]
            count += 1
            idx += period_int
        score = score / max(1, count)
        if score > best_score:
            best_score = score
            best_phase = phase
    return float(best_phase)


def build_beats(frames: dict[str, Any], bpm: float | None, duration: float, config: dict | None = None) -> list[dict[str, Any]]:
    if bpm is None or bpm <= 0 or duration <= 0:
        return []
    cfg = DEFAULT_CONFIG if config is None else config
    hz = float(cfg["sample_rate"]) / float(cfg["hop_length"])
    period_seconds = 60.0 / bpm
    period_frames = hz * period_seconds
    onset = [float(x) for x in frames["onset_strength"]]
    phase_frame = _best_grid_phase(onset, period_frames)
    # The fallback STFT is left-aligned. Onset novelty rises when a transient
    # enters that window, so compensate by one analysis-window duration to
    # report an event time rather than a window-start time.
    phase_time = phase_frame / hz + float(cfg["fft_size"]) / float(cfg["sample_rate"])
    # Extend the chosen phase backwards to the earliest non-negative beat.
    while phase_time - period_seconds >= -1e-9:
        phase_time -= period_seconds
    beat_times = []
    t = phase_time
    while t <= duration + 1e-9:
        if t >= -1e-9:
            beat_times.append(max(0.0, t))
        t += period_seconds

    strengths_raw = []
    frame_indices = []
    for t in beat_times:
        idx = min(len(onset) - 1, max(0, round(t * hz))) if onset else 0
        frame_indices.append(idx)
        if onset:
            radius = 2
            strengths_raw.append(max(onset[max(0, idx - radius) : min(len(onset), idx + radius + 1)], default=0.0))
        else:
            strengths_raw.append(0.0)
    strengths, _ = robust_normalize(strengths_raw)
    if strengths_raw and max(strengths_raw) > EPS and max(strengths, default=0.0) == 0.0:
        peak = max(strengths_raw)
        strengths = [x / peak for x in strengths_raw]

    beats: list[dict[str, Any]] = []
    nyquist = float(cfg["sample_rate"]) / 2.0
    for i, (t, frame_idx) in enumerate(zip(beat_times, frame_indices)):
        if not frames["timestamps"]:
            break
        idx = min(frame_idx, len(frames["timestamps"]) - 1)
        beat = {
            "index": i,
            "time": round(t, 6),
            "interval": round(period_seconds if i == 0 else t - beat_times[i - 1], 6),
            "strength": round(strengths[i], 6),
            "energy": round(float(frames["energy_norm"][idx]), 6),
            "bass": round(float(frames["bands"][idx][0]), 6),
            "percussive": round(float(frames["percussive_ratio"][idx]), 6),
            "brightness": round(max(0.0, min(1.0, float(frames["centroid_hz"][idx]) / nyquist)), 6),
            "dominant_chroma": dominant_chroma(list(frames["chroma"][idx])),
        }
        beats.append(beat)
    return beats


def _bar_phase(beats: list[dict[str, Any]], beats_per_bar: int) -> int:
    if len(beats) < beats_per_bar:
        return 0
    scores = []
    for phase in range(beats_per_bar):
        vals = [float(beats[i]["strength"]) for i in range(phase, len(beats), beats_per_bar)]
        scores.append(_mean(vals))
    best = max(range(beats_per_bar), key=scores.__getitem__)
    ranked = sorted(scores, reverse=True)
    # Only shift the default phase when a repeated accent pattern clearly wins.
    # This prevents a single structural transition from impersonating a downbeat.
    if len(ranked) > 1 and ranked[0] > ranked[1] * 1.25 + 1e-9:
        return best
    return 0


def _frame_slice(frames: dict[str, Any], start: float, end: float) -> list[int]:
    return [i for i, t in enumerate(frames["timestamps"]) if start <= float(t) < end]


def build_bars(frames: dict[str, Any], beats: list[dict[str, Any]], duration: float, config: dict | None = None) -> list[dict[str, Any]]:
    cfg = DEFAULT_CONFIG if config is None else config
    meter = int(cfg["beats_per_bar"])
    if len(beats) < meter:
        return []
    phase = _bar_phase(beats, meter)
    groups: list[list[int]] = []
    start = phase
    while start + meter <= len(beats):
        groups.append(list(range(start, start + meter)))
        start += meter
    if not groups and len(beats) >= meter:
        groups.append(list(range(0, meter)))

    bars: list[dict[str, Any]] = []
    previous_vector: list[float] | None = None
    for bar_index, indices in enumerate(groups):
        start_time = float(beats[indices[0]]["time"])
        next_index = indices[-1] + 1
        if next_index < len(beats):
            end_time = float(beats[next_index]["time"])
        else:
            end_time = min(duration, float(beats[indices[-1]]["time"]) + float(beats[indices[-1]]["interval"]))
        end_time = max(start_time, min(duration, end_time))
        frame_idx = _frame_slice(frames, start_time, end_time)
        if not frame_idx:
            continue
        energies = [float(frames["energy_norm"][i]) for i in frame_idx]
        bass = _mean([float(frames["bands"][i][0]) for i in frame_idx])
        mid = _mean([float(frames["bands"][i][2]) for i in frame_idx])
        treble = _mean([min(1.0, float(frames["bands"][i][4]) + float(frames["bands"][i][5])) for i in frame_idx])
        brightness = _mean([float(frames["centroid_hz"][i]) / (float(cfg["sample_rate"]) / 2.0) for i in frame_idx])
        percussiveness = _mean([float(frames["percussive_ratio"][i]) for i in frame_idx])
        width = _mean([float(frames["stereo_width"][i]) for i in frame_idx])
        chroma_mean = [_mean([float(frames["chroma"][i][pc]) for i in frame_idx]) for pc in range(12)]
        duration_bar = max(EPS, end_time - start_time)
        onset_density = sum(int(frames["onset_event"][i]) for i in frame_idx) / duration_bar
        vector = [_mean(energies), bass, mid, treble, brightness, percussiveness, width] + chroma_mean
        novelty = 0.0 if previous_vector is None else _cosine_distance(previous_vector, vector)
        previous_vector = vector
        bar = {
            "index": bar_index,
            "start": round(start_time, 6),
            "end": round(end_time, 6),
            "beat_indices": indices,
            "inferred": True,
            "meter": meter,
            "average_energy": round(_mean(energies), 6),
            "peak_energy": round(max(energies, default=0.0), 6),
            "loudness_db_rms": round(_mean([float(frames["db_rms"][i]) for i in frame_idx]), 6),
            "bass": round(bass, 6),
            "mid": round(mid, 6),
            "treble": round(treble, 6),
            "brightness": round(max(0.0, min(1.0, brightness)), 6),
            "percussiveness": round(percussiveness, 6),
            "onset_density_hz": round(onset_density, 6),
            "dominant_chroma": dominant_chroma(chroma_mean),
            "stereo_width": round(width, 6),
            "energy_trend": round(energies[-1] - energies[0] if len(energies) > 1 else 0.0, 6),
            "novelty": round(novelty, 6),
        }
        bars.append(bar)
    return bars


def analyze_rhythm(frames: dict[str, Any], duration: float, config: dict | None = None) -> tuple[float | None, list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    cfg = DEFAULT_CONFIG if config is None else config
    bpm, confidence = estimate_bpm(frames, cfg)
    beats = build_beats(frames, bpm, duration, cfg)
    bars = build_bars(frames, beats, duration, cfg)
    diagnostics = {
        "tempo_backend": "deterministic-onset-autocorrelation",
        "tempo_confidence": round(confidence, 6),
        "bar_backend": "inferred-4-beat-groups",
        "bars_inferred": True,
    }
    return bpm, beats, bars, diagnostics
