from __future__ import annotations

from pathlib import Path

from songcity_telemetry.decode import load_audio
from songcity_telemetry.dsp import analyze_frames
from songcity_telemetry.rhythm import analyze_rhythm
from songcity_telemetry.structure import analyze_structure
from tests.fixture_factory import make_fixture


def _analyze(name: str, tmp_path: Path):
    path = tmp_path / f"{name}.wav"
    make_fixture(name, path)
    audio = load_audio(path)
    frames, _, _ = analyze_frames(audio)
    _, _, bars, _ = analyze_rhythm(frames, audio.duration_seconds)
    sections, diag = analyze_structure(bars, audio.duration_seconds)
    return audio, bars, sections, diag


def test_abab_boundaries_and_recurring_identity(tmp_path: Path) -> None:
    _, bars, sections, diag = _analyze("abab", tmp_path)
    assert len(bars) == 8
    assert [s["label"] for s in sections] == ["A", "B", "A", "B"]
    assert diag["pattern"] == "A-B-A-B"
    starts = [s["start"] for s in sections[1:]]
    for observed, expected in zip(starts, [4.0, 8.0, 12.0]):
        assert abs(observed - expected) < 0.08
    repeated = [s for s in sections if s["similarity_to_first_same_label"] is not None]
    assert len(repeated) == 2
    assert all(s["similarity_to_first_same_label"] > 0.98 for s in repeated)
    assert diag["boundary_bar_indices"] == [2, 4, 6]


def test_hard_transition_finds_major_boundary(tmp_path: Path) -> None:
    _, _, sections, diag = _analyze("hard_transition", tmp_path)
    assert len(sections) >= 2
    boundary_times = [s["start"] for s in sections[1:]]
    assert min(abs(t - 4.0) for t in boundary_times) < 0.10
    assert max(s["novelty"] for s in sections[1:]) > 0.5
    assert diag["backend"] == "bar-novelty-recurrence"


def test_section_ranges_cover_song_and_reference_valid_bars(tmp_path: Path) -> None:
    audio, bars, sections, _ = _analyze("abab", tmp_path)
    assert sections[0]["start"] == 0.0
    assert sections[-1]["end"] == audio.duration_seconds
    assert all(s["end"] >= s["start"] for s in sections)
    referenced = [i for section in sections for i in section["bar_indices"]]
    assert referenced == list(range(len(bars)))
