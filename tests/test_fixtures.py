from __future__ import annotations

import importlib.util
from pathlib import Path

from tests.fixture_factory import FIXTURE_NAMES, generate_all, make_fixture


def test_all_required_fixtures_generate_deterministically(tmp_path: Path) -> None:
    first = generate_all(tmp_path / "a")
    second = generate_all(tmp_path / "b")
    assert [x["name"] for x in first["fixtures"]] == FIXTURE_NAMES
    assert [x["sha256"] for x in first["fixtures"]] == [x["sha256"] for x in second["fixtures"]]
    assert all(len(x["sha256"]) == 64 for x in first["fixtures"])


def test_fixture_truth_contains_required_ground_truth(tmp_path: Path) -> None:
    click = make_fixture("click_120", tmp_path / "click.wav")
    abab = make_fixture("abab", tmp_path / "abab.wav")
    stereo = make_fixture("stereo_motion", tmp_path / "stereo.wav")
    assert click["truth"]["bpm"] == 120.0
    assert abab["truth"]["pattern"] == "A-B-A-B"
    assert abab["truth"]["boundaries"] == [4.0, 8.0, 12.0]
    assert stereo["channels"] == 2


def test_production_package_does_not_import_fixture_factory() -> None:
    assert importlib.util.find_spec("songcity_telemetry") is not None
    assert not (Path("songcity_telemetry") / "fixture_factory.py").exists()
