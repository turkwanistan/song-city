from __future__ import annotations

import statistics
from pathlib import Path

from songcity_telemetry.decode import load_audio
from songcity_telemetry.dsp import analyze_frames
from songcity_telemetry.rhythm import analyze_rhythm
from tests.fixture_factory import make_fixture


def _analyze(name: str, tmp_path: Path):
    path = tmp_path / f"{name}.wav"
    make_fixture(name, path)
    audio = load_audio(path)
    frames, _, _ = analyze_frames(audio)
    bpm, beats, bars, diag = analyze_rhythm(frames, audio.duration_seconds)
    return audio, frames, bpm, beats, bars, diag


def test_120_bpm_click_timing(tmp_path: Path) -> None:
    _, _, bpm, beats, bars, diag = _analyze("click_120", tmp_path)
    assert bpm is not None
    assert 118.0 <= bpm <= 122.0
    assert 18 <= len(beats) <= 22
    intervals = [b["interval"] for b in beats[1:]]
    assert abs(statistics.median(intervals) - 0.5) < 0.025
    errors = [abs(b["time"] - round(b["time"] / 0.5) * 0.5) for b in beats]
    assert statistics.mean(errors) < 0.03
    assert len(bars) >= 4
    assert all(bar["inferred"] is True and bar["meter"] == 4 for bar in bars)
    assert diag["bars_inferred"] is True


def test_accented_4_4_aligns_inferred_bar_phase(tmp_path: Path) -> None:
    _, _, bpm, beats, bars, _ = _analyze("accented_4_4", tmp_path)
    assert bpm is not None and 118.0 <= bpm <= 122.0
    assert len(bars) >= 5
    starts = [bar["start"] for bar in bars[:5]]
    errors = [abs(t - round(t / 2.0) * 2.0) for t in starts]
    assert max(errors) < 0.06
    assert all(len(bar["beat_indices"]) == 4 for bar in bars)


def test_bar_summaries_are_bounded_and_locally_useful(tmp_path: Path) -> None:
    _, _, _, _, bars, _ = _analyze("gradual_buildup", tmp_path)
    assert len(bars) >= 3
    assert bars[-1]["average_energy"] > bars[0]["average_energy"]
    assert any(bar["energy_trend"] > 0 for bar in bars)
    for bar in bars:
        for key in ("average_energy", "peak_energy", "bass", "mid", "treble", "brightness", "percussiveness", "stereo_width", "novelty"):
            assert 0.0 <= bar[key] <= 1.0
        assert bar["onset_density_hz"] >= 0.0


def test_steady_tone_has_no_invented_tempo(tmp_path: Path) -> None:
    _, _, bpm, beats, bars, _ = _analyze("sine_60hz", tmp_path)
    assert bpm is None
    assert beats == []
    assert bars == []


def test_silence_has_no_invented_tempo(tmp_path: Path) -> None:
    _, _, bpm, beats, bars, diag = _analyze("silence", tmp_path)
    assert bpm is None
    assert beats == []
    assert bars == []
    assert diag["tempo_confidence"] == 0.0
