from __future__ import annotations

import statistics
from pathlib import Path

from songcity_telemetry.decode import load_audio
from songcity_telemetry.dsp import BAND_NAMES, analyze_frames
from songcity_telemetry.validation import validate_frames
from tests.fixture_factory import make_fixture


def _frames(name: str, tmp_path: Path):
    path = tmp_path / f"{name}.wav"
    make_fixture(name, path)
    audio = load_audio(path)
    frames, normalization, diagnostics = analyze_frames(audio)
    validate_frames(frames, audio.duration_seconds)
    return audio, frames, normalization, diagnostics


def _mean(values):
    return sum(values) / max(1, len(values))


def test_frequency_bands_and_centroid(tmp_path: Path) -> None:
    _, low, _, _ = _frames("sine_60hz", tmp_path)
    _, high, _, _ = _frames("sine_8khz", tmp_path)
    low_bands = [_mean([row[i] for row in low["bands"]]) for i in range(6)]
    high_bands = [_mean([row[i] for row in high["bands"]]) for i in range(6)]
    assert BAND_NAMES[low_bands.index(max(low_bands))] == "bass"
    assert low_bands[0] > 0.85
    # Near-constant raw RMS must not be expanded into fake full-range city motion.
    assert max(low["energy_norm"], default=0.0) == 0.0
    assert BAND_NAMES[high_bands.index(max(high_bands))] == "air"
    assert high_bands[-1] > 0.80
    assert 7800.0 < statistics.median(high["centroid_hz"]) < 8200.0


def test_amplitude_ramp_has_increasing_normalized_energy(tmp_path: Path) -> None:
    _, frames, norm, _ = _frames("amplitude_ramp", tmp_path)
    q = len(frames["energy_norm"]) // 4
    assert _mean(frames["energy_norm"][-q:]) > _mean(frames["energy_norm"][:q]) + 0.55
    assert norm["energy_norm"]["method"] == "robust_percentile"
    assert _mean(frames["energy_slope"][-q:]) > -1e-4


def test_stereo_pan_and_width_behave_as_expected(tmp_path: Path) -> None:
    _, frames, _, _ = _frames("stereo_motion", tmp_path)
    ts = frames["timestamps"]
    def region(key, start, end):
        return [v for t, v in zip(ts, frames[key]) if start + 0.2 <= t < end - 0.2]
    assert _mean(region("pan", 0, 2)) < -0.95
    assert abs(_mean(region("pan", 2, 4))) < 0.02
    assert _mean(region("pan", 4, 6)) > 0.95
    center_width = _mean(region("stereo_width", 2, 4))
    widening_tail = _mean(region("stereo_width", 7.4, 8.0))
    assert center_width < 0.01
    assert widening_tail > 0.25


def test_hpss_separates_sustained_and_impulsive_character(tmp_path: Path) -> None:
    _, mixed, _, _ = _frames("harmonic_impulses", tmp_path)
    onset_indices = [i for i, flag in enumerate(mixed["onset_event"]) if flag]
    assert len(onset_indices) >= 8
    onset_percussive = _mean([mixed["percussive_ratio"][i] for i in onset_indices])
    onset_set = set(onset_indices)
    non = [mixed["percussive_ratio"][i] for i in range(len(mixed["timestamps"])) if i not in onset_set]
    # A strong sustained bed dominates absolute energy, so require transient frames
    # to become materially more percussive rather than pretending they dominate it.
    assert onset_percussive > _mean(non) * 3.0
    assert statistics.median(mixed["harmonic_ratio"]) > 0.90

    _, clicks, _, _ = _frames("click_120", tmp_path)
    click_onsets = [clicks["percussive_ratio"][i] for i, flag in enumerate(clicks["onset_event"]) if flag]
    assert len(click_onsets) >= 15
    assert _mean(click_onsets) > 0.55


def test_silence_is_finite_and_degrades_cleanly(tmp_path: Path) -> None:
    audio, frames, _, _ = _frames("silence", tmp_path)
    assert all(x == 0.0 for x in frames["rms"])
    assert all(x == 0.0 for x in frames["energy_norm"])
    assert all(x == 0.0 for x in frames["stereo_width"])
    assert validate_frames(frames, audio.duration_seconds) == len(frames["timestamps"])
