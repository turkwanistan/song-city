from __future__ import annotations

import json
from pathlib import Path

import pytest

from songcity_telemetry.decode import capabilities
from songcity_telemetry.loudness import measure_ebur128
from songcity_telemetry.pipeline import analyze_song
from tests.fixture_factory import make_fixture


def test_ffmpeg_ebur128_returns_true_loudness(tmp_path: Path) -> None:
    caps = capabilities()
    if not caps["ffmpeg"]:
        pytest.skip("ffmpeg unavailable")
    source = tmp_path / "accented.wav"
    make_fixture("accented_4_4", source)
    result = measure_ebur128(source)
    assert result.backend == "ffmpeg-ebur128"
    assert result.integrated_lufs is not None
    assert -60.0 < result.integrated_lufs < 0.0
    assert result.loudness_range_lu is not None
    assert 0.0 <= result.loudness_range_lu < 30.0
    assert result.momentary_max_lufs is not None


def test_pipeline_populates_lufs_without_relabeling_rms(tmp_path: Path) -> None:
    caps = capabilities()
    if not caps["ffmpeg"]:
        pytest.skip("ffmpeg unavailable")
    source = tmp_path / "accented.wav"
    make_fixture("accented_4_4", source)
    out = analyze_song(source, tmp_path / "output")
    telemetry = json.loads((out / "telemetry.json").read_text())
    assert telemetry["analysis"]["backends"]["loudness"] == "ffmpeg-ebur128"
    assert telemetry["global"]["integrated_lufs"] is not None
    assert telemetry["global"]["loudness_range_lu"] is not None
    assert telemetry["global"]["mean_db_rms"] != telemetry["global"]["integrated_lufs"]
    assert "loudness" in telemetry["diagnostics"]
