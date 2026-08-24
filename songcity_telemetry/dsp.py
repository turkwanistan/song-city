"""Deterministic dense frame DSP for the stdlib backend."""

from __future__ import annotations

import bisect
import math
from functools import lru_cache
from typing import Iterable

from .config import BANDS_HZ, DEFAULT_CONFIG
from .decode import AudioData

EPS = 1e-12
BAND_NAMES = tuple(BANDS_HZ)


def percentile(values: Iterable[float], p: float) -> float:
    xs = sorted(float(x) for x in values if math.isfinite(float(x)))
    if not xs:
        return 0.0
    if len(xs) == 1:
        return xs[0]
    pos = (len(xs) - 1) * (p / 100.0)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return xs[lo]
    frac = pos - lo
    return xs[lo] * (1.0 - frac) + xs[hi] * frac


def robust_normalize(
    values: Iterable[float],
    lower: float = 5.0,
    upper: float = 95.0,
    degenerate_relative_span: float = 0.10,
) -> tuple[list[float], dict]:
    xs = [float(x) for x in values]
    lo = percentile(xs, lower)
    hi = percentile(xs, upper)
    median = percentile(xs, 50.0)
    span = hi - lo
    reference = abs(median)
    relative_span = span / max(EPS, reference) if reference > EPS else (0.0 if span <= EPS else float("inf"))
    degenerate = span <= EPS or (reference > EPS and relative_span <= degenerate_relative_span)
    meta = {
        "p05": lo,
        "p95": hi,
        "relative_span": relative_span if math.isfinite(relative_span) else None,
        "degenerate_relative_span": degenerate_relative_span,
        "degenerate": degenerate,
    }
    if degenerate:
        return [0.0 for _ in xs], meta
    scale = 1.0 / span
    out = [max(0.0, min(1.0, (x - lo) * scale)) for x in xs]
    return out, meta


@lru_cache(maxsize=8)
def _hann(n: int) -> tuple[float, ...]:
    if n <= 1:
        return (1.0,) * n
    return tuple(0.5 - 0.5 * math.cos(2.0 * math.pi * i / (n - 1)) for i in range(n))


@lru_cache(maxsize=8)
def _bit_reverse(n: int) -> tuple[int, ...]:
    bits = int(math.log2(n))
    if 1 << bits != n:
        raise ValueError("FFT size must be a power of two")
    out = []
    for i in range(n):
        x = i
        r = 0
        for _ in range(bits):
            r = (r << 1) | (x & 1)
            x >>= 1
        out.append(r)
    return tuple(out)


def _rfft_power(samples: list[float], n: int) -> list[float]:
    order = _bit_reverse(n)
    data = [complex(samples[order[i]], 0.0) for i in range(n)]
    size = 2
    while size <= n:
        angle = -2.0 * math.pi / size
        wm = complex(math.cos(angle), math.sin(angle))
        half = size // 2
        for base in range(0, n, size):
            w = 1.0 + 0.0j
            for j in range(half):
                u = data[base + j]
                v = w * data[base + j + half]
                data[base + j] = u + v
                data[base + j + half] = u - v
                w *= wm
        size *= 2
    scale = 1.0 / (n * n)
    return [(z.real * z.real + z.imag * z.imag) * scale for z in data[: n // 2 + 1]]


def _hz_to_mel(hz: float) -> float:
    return 2595.0 * math.log10(1.0 + hz / 700.0)


def _mel_to_hz(mel: float) -> float:
    return 700.0 * (10.0 ** (mel / 2595.0) - 1.0)


@lru_cache(maxsize=8)
def _mel_mapping(sample_rate: int, n_fft: int, bins: int) -> tuple[tuple[int, float, int, float], ...]:
    nyquist = sample_rate / 2.0
    lo_mel = _hz_to_mel(20.0)
    hi_mel = _hz_to_mel(nyquist)
    centers = [_mel_to_hz(lo_mel + (hi_mel - lo_mel) * i / (bins + 1)) for i in range(bins + 2)]
    mapping: list[tuple[int, float, int, float]] = []
    for k in range(n_fft // 2 + 1):
        hz = k * sample_rate / n_fft
        pos = bisect.bisect_right(centers, hz) - 1
        left_bin = -1
        left_w = 0.0
        right_bin = -1
        right_w = 0.0
        if 0 <= pos < bins + 1:
            denom = centers[pos + 1] - centers[pos]
            frac = 0.0 if denom <= 0 else (hz - centers[pos]) / denom
            if 1 <= pos <= bins:
                left_bin = pos - 1
                left_w = max(0.0, min(1.0, 1.0 - frac))
            if 0 <= pos < bins:
                right_bin = pos
                right_w = max(0.0, min(1.0, frac))
        mapping.append((left_bin, left_w, right_bin, right_w))
    return tuple(mapping)


def _mel(power: list[float], sample_rate: int, n_fft: int, bins: int) -> list[float]:
    energies = [0.0] * bins
    for value, (a, wa, b, wb) in zip(power, _mel_mapping(sample_rate, n_fft, bins)):
        if a >= 0:
            energies[a] += value * wa
        if b >= 0:
            energies[b] += value * wb
    return [math.log1p(max(0.0, x) * 1000.0) for x in energies]


def _chroma(power: list[float], sample_rate: int, n_fft: int) -> list[float]:
    out = [0.0] * 12
    for k in range(1, len(power)):
        hz = k * sample_rate / n_fft
        if hz < 55.0:
            continue
        midi = 69.0 + 12.0 * math.log2(hz / 440.0)
        pc = int(round(midi)) % 12
        out[pc] += power[k]
    total = sum(out)
    if total <= EPS:
        return [0.0] * 12
    return [x / total for x in out]


def _cosine_distance(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na <= EPS and nb <= EPS:
        return 0.0
    if na <= EPS or nb <= EPS:
        return 1.0
    return max(0.0, min(1.0, 1.0 - dot / (na * nb)))


def dominant_chroma(row: list[float], threshold: float = 0.18) -> int | None:
    if not row:
        return None
    idx = max(range(len(row)), key=row.__getitem__)
    return idx if row[idx] >= threshold else None


def _spectral_stats(power: list[float], sample_rate: int, n_fft: int, rolloff_fraction: float) -> tuple[list[float], float, float, float, float]:
    total = sum(power[1:])
    if total <= EPS:
        return [0.0] * 6, 0.0, 0.0, 0.0, 0.0
    freqs = [k * sample_rate / n_fft for k in range(len(power))]
    band_values = []
    for low, high in BANDS_HZ.values():
        value = sum(p for p, f in zip(power, freqs) if low <= f < high)
        band_values.append(max(0.0, min(1.0, value / total)))
    centroid = sum(f * p for f, p in zip(freqs[1:], power[1:])) / total
    bandwidth = math.sqrt(sum(((f - centroid) ** 2) * p for f, p in zip(freqs[1:], power[1:])) / total)
    target = total * rolloff_fraction
    cumulative = 0.0
    rolloff = 0.0
    for f, p in zip(freqs[1:], power[1:]):
        cumulative += p
        if cumulative >= target:
            rolloff = f
            break
    positive = power[1:]
    mean = total / max(1, len(positive))
    log_mean = sum(math.log(max(EPS, p)) for p in positive) / max(1, len(positive))
    flatness = max(0.0, min(1.0, math.exp(log_mean) / max(EPS, mean)))
    return band_values, centroid, bandwidth, rolloff, flatness


def _median(values: list[float]) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[len(ordered) // 2]


def _hpss(power_rows: list[list[float]], radius_t: int = 3, radius_f: int = 3) -> tuple[list[float], list[float], list[float], list[float]]:
    n = len(power_rows)
    if n == 0:
        return [], [], [], []
    bins = len(power_rows[0])
    harmonic: list[float] = []
    percussive: list[float] = []
    hratio: list[float] = []
    pratio: list[float] = []
    for t in range(n):
        h_energy = 0.0
        p_energy = 0.0
        row = power_rows[t]
        for k in range(bins):
            hmed = _median([power_rows[tt][k] for tt in range(max(0, t - radius_t), min(n, t + radius_t + 1))])
            pmed = _median(row[max(0, k - radius_f) : min(bins, k + radius_f + 1)])
            h2 = hmed * hmed
            p2 = pmed * pmed
            denom = h2 + p2
            mask_h = 0.5 if denom <= EPS else h2 / denom
            value = row[k]
            h_energy += value * mask_h
            p_energy += value * (1.0 - mask_h)
        total = h_energy + p_energy
        harmonic.append(h_energy)
        percussive.append(p_energy)
        if total <= EPS:
            hratio.append(0.0)
            pratio.append(0.0)
        else:
            hratio.append(h_energy / total)
            pratio.append(p_energy / total)
    return harmonic, percussive, hratio, pratio


def _pick_onsets(strength: list[float], timeline_hz: float, refractory_seconds: float) -> list[int]:
    if not strength:
        return []
    med = percentile(strength, 50.0)
    deviations = [abs(x - med) for x in strength]
    mad = percentile(deviations, 50.0)
    p85 = percentile(strength, 85.0)
    threshold = max(med + 2.5 * mad, p85 * 0.55, 1e-6)
    refractory = max(1, round(refractory_seconds * timeline_hz))
    out: list[int] = []
    last = -refractory
    for i, value in enumerate(strength):
        left = strength[i - 1] if i > 0 else -1.0
        right = strength[i + 1] if i + 1 < len(strength) else -1.0
        if value >= threshold and value >= left and value >= right and i - last >= refractory:
            out.append(i)
            last = i
    return out


def analyze_frames(audio: AudioData, config: dict | None = None) -> tuple[dict, dict, list[str]]:
    cfg = DEFAULT_CONFIG if config is None else config
    sr = int(cfg["sample_rate"])
    hop = int(cfg["hop_length"])
    n_fft = int(cfg["fft_size"])
    mel_bins = int(cfg["mel_bins"])
    timeline_hz = sr / hop
    window = _hann(n_fft)
    mono = audio.mono
    left = audio.left
    right = audio.right
    frame_count = 0 if not mono else (len(mono) + hop - 1) // hop

    timestamps: list[float] = []
    rms: list[float] = []
    db_rms: list[float] = []
    peak: list[float] = []
    energy_slope: list[float] = []
    bands: list[list[float]] = []
    mel: list[list[float]] = []
    chroma: list[list[float]] = []
    centroid: list[float] = []
    bandwidth: list[float] = []
    rolloff: list[float] = []
    flatness: list[float] = []
    spectral_flux: list[float] = []
    chroma_change: list[float] = []
    power_rows: list[list[float]] = []
    left_rms: list[float] = []
    right_rms: list[float] = []
    pan: list[float] = []
    mid_energy: list[float] = []
    side_energy: list[float] = []
    stereo_width: list[float] = []

    previous_spectrum: list[float] | None = None
    previous_chroma: list[float] | None = None
    previous_rms = 0.0

    for frame_idx in range(frame_count):
        start = frame_idx * hop
        raw = [float(x) for x in mono[start : start + n_fft]]
        actual = len(raw)
        if actual < n_fft:
            raw.extend([0.0] * (n_fft - actual))
        lraw = [float(x) for x in left[start : start + n_fft]]
        rraw = [float(x) for x in right[start : start + n_fft]]
        count_lr = min(len(lraw), len(rraw))
        timestamps.append(start / sr)
        current_rms = math.sqrt(sum(x * x for x in raw[:actual]) / max(1, actual)) if actual else 0.0
        rms.append(current_rms)
        db_rms.append(20.0 * math.log10(max(EPS, current_rms)))
        peak.append(max((abs(x) for x in raw[:actual]), default=0.0))
        energy_slope.append(current_rms - previous_rms if frame_idx else 0.0)
        previous_rms = current_rms

        windowed = [raw[i] * window[i] for i in range(n_fft)]
        power = _rfft_power(windowed, n_fft)
        power_rows.append(power)
        band_row, c, bw, ro, fl = _spectral_stats(power, sr, n_fft, float(cfg["rolloff_fraction"]))
        bands.append(band_row)
        centroid.append(c)
        bandwidth.append(bw)
        rolloff.append(ro)
        flatness.append(fl)
        mel.append(_mel(power, sr, n_fft, mel_bins))
        chroma_row = _chroma(power, sr, n_fft)
        chroma.append(chroma_row)
        chroma_change.append(0.0 if previous_chroma is None else _cosine_distance(previous_chroma, chroma_row))
        previous_chroma = chroma_row

        magnitude = [math.sqrt(max(0.0, p)) for p in power]
        mag_sum = sum(magnitude)
        spectrum = [x / mag_sum for x in magnitude] if mag_sum > EPS else [0.0] * len(magnitude)
        if previous_spectrum is None:
            flux = 0.0
        else:
            flux = math.sqrt(sum(max(0.0, x - y) ** 2 for x, y in zip(spectrum, previous_spectrum)))
        spectral_flux.append(flux)
        previous_spectrum = spectrum

        if count_lr:
            l2 = sum(x * x for x in lraw[:count_lr]) / count_lr
            r2 = sum(x * x for x in rraw[:count_lr]) / count_lr
            lrms = math.sqrt(l2)
            rrms = math.sqrt(r2)
            left_rms.append(lrms)
            right_rms.append(rrms)
            if audio.channels == 1:
                pan.append(0.0)
                mid_energy.append(l2)
                side_energy.append(0.0)
                stereo_width.append(0.0)
            else:
                pan.append(max(-1.0, min(1.0, (rrms - lrms) / max(EPS, rrms + lrms))))
                mids = [(a + b) * 0.5 for a, b in zip(lraw[:count_lr], rraw[:count_lr])]
                sides = [(a - b) * 0.5 for a, b in zip(lraw[:count_lr], rraw[:count_lr])]
                me = sum(x * x for x in mids) / count_lr
                se = sum(x * x for x in sides) / count_lr
                mid_energy.append(me)
                side_energy.append(se)
                mr = math.sqrt(me)
                srms = math.sqrt(se)
                stereo_width.append(max(0.0, min(1.0, srms / max(EPS, mr + srms))))
        else:
            left_rms.append(0.0)
            right_rms.append(0.0)
            pan.append(0.0)
            mid_energy.append(0.0)
            side_energy.append(0.0)
            stereo_width.append(0.0)

    norm_cfg = cfg["normalization"]
    energy_norm, energy_stats = robust_normalize(
        rms,
        float(norm_cfg["lower_percentile"]),
        float(norm_cfg["upper_percentile"]),
        float(norm_cfg["degenerate_relative_span"]),
    )
    onset_strength = [max(0.0, spectral_flux[i] + 2.0 * max(0.0, energy_slope[i])) for i in range(frame_count)]
    onset_indices = _pick_onsets(onset_strength, timeline_hz, float(cfg["onset_refractory_seconds"]))
    onset_event = [0] * frame_count
    for idx in onset_indices:
        onset_event[idx] = 1
    harmonic_energy, percussive_energy, harmonic_ratio, percussive_ratio = _hpss(power_rows)

    frames = {
        "timestamps": timestamps,
        "mel": mel,
        "chroma": chroma,
        "rms": rms,
        "db_rms": db_rms,
        "peak": peak,
        "energy_norm": energy_norm,
        "energy_slope": energy_slope,
        "bands": bands,
        "centroid_hz": centroid,
        "bandwidth_hz": bandwidth,
        "rolloff_hz": rolloff,
        "flatness": flatness,
        "spectral_flux": spectral_flux,
        "onset_strength": onset_strength,
        "onset_event": onset_event,
        "chroma_change": chroma_change,
        "harmonic_energy": harmonic_energy,
        "percussive_energy": percussive_energy,
        "harmonic_ratio": harmonic_ratio,
        "percussive_ratio": percussive_ratio,
        "left_rms": left_rms,
        "right_rms": right_rms,
        "pan": pan,
        "mid_energy": mid_energy,
        "side_energy": side_energy,
        "stereo_width": stereo_width,
    }
    normalization = {
        "energy_norm": {"method": "robust_percentile", "lower_percentile": 5.0, "upper_percentile": 95.0, **energy_stats}
    }
    diagnostics = ["dense DSP backend: stdlib deterministic FFT/mel/chroma/median-HPSS"]
    return frames, normalization, diagnostics
