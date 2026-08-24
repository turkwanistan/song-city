from __future__ import annotations

import json
import sys
from pathlib import Path

# Reuse the project-local scientific environment while keeping project_check on its canonical pytest.
sys.path.insert(0, str((Path(".venv/lib/python3.12/site-packages")).resolve()))
import numpy as np

from ballet.compiler import compile_scene_plan, compile_scene_plan_files

ROOT = Path("artifacts/acceptance/outputs")


def load_fixture(name: str):
    folder = ROOT / name
    telemetry = json.loads((folder / "telemetry.json").read_text())
    with np.load(folder / "frames.npz") as z:
        frames = {key: z[key] for key in z.files}
    return telemetry, frames


def test_scene_plan_is_byte_deterministic(tmp_path):
    src = ROOT / "abab"
    a = tmp_path / "a.json"
    b = tmp_path / "b.json"
    compile_scene_plan_files(src, a)
    compile_scene_plan_files(src, b)
    assert a.read_bytes() == b.read_bytes()


def test_abab_reuses_motif_identity():
    telemetry, frames = load_fixture("abab")
    plan = compile_scene_plan(telemetry, frames)
    assert [s["motif_id"] for s in plan["sections"]] == ["A", "B", "A", "B"]
    assert list(plan["motifs"]) == ["A", "B"]
    assert plan["sections"][2]["repeat"] is True
    assert plan["sections"][2]["repeat_similarity"] > 0.999
    assert plan["sections"][2]["mutation"] < 0.001


def test_abab_preserves_all_strong_structural_boundaries():
    telemetry, frames = load_fixture("abab")
    plan = compile_scene_plan(telemetry, frames)
    assert [event["time"] for event in plan["events"]["transitions"]] == [4.0464, 8.0464, 12.0464]
    assert all(event["kind"] == "collapse-release" for event in plan["events"]["transitions"])


def test_dense_only_stereo_motion_compiles_and_moves():
    telemetry, frames = load_fixture("stereo_motion")
    plan = compile_scene_plan(telemetry, frames)
    assert plan["sections"] == []
    assert list(plan["motifs"]) == ["FREE"]
    pans = [s["pan"] for s in plan["curves"]["samples"]]
    widths = [s["width"] for s in plan["curves"]["samples"]]
    assert min(pans) < -0.8 and max(pans) > 0.8
    assert max(widths) > 0.45


def test_bass_and_air_create_different_geometry():
    low_t, low_f = load_fixture("sine_60hz")
    high_t, high_f = load_fixture("sine_8khz")
    low = compile_scene_plan(low_t, low_f)
    high = compile_scene_plan(high_t, high_f)
    lm = low["motifs"]["FREE"]
    hm = high["motifs"]["FREE"]
    assert lm["architecture"] == "monolith"
    assert hm["architecture"] == "filigree"
    assert lm["bodies"][0]["radius"] > hm["bodies"][0]["radius"] * 2
    assert len(hm["bodies"]) > len(lm["bodies"])


def test_gradual_buildup_pressure_increases():
    telemetry, frames = load_fixture("gradual_buildup")
    plan = compile_scene_plan(telemetry, frames)
    assert len(plan["motifs"]) == 1
    pressures = [bar["pressure"] for bar in plan["bars"]]
    assert pressures[-1] > pressures[0] + 0.4
    assert plan["bars"][-1]["orbit_scale"] < plan["bars"][0]["orbit_scale"]


def test_hard_transition_gets_structural_event_and_anticipation():
    telemetry, frames = load_fixture("hard_transition")
    plan = compile_scene_plan(telemetry, frames)
    transitions = plan["events"]["transitions"]
    assert len(transitions) == 1
    assert transitions[0]["novelty"] > 0.75
    assert transitions[0]["kind"] == "collapse-release"
    pre = [s for s in plan["curves"]["samples"] if 2.5 < s["t"] < transitions[0]["time"]]
    assert max(s["anticipation"] for s in pre) > 0.05


def test_silence_is_sparse():
    telemetry, frames = load_fixture("silence")
    plan = compile_scene_plan(telemetry, frames)
    assert plan["global"]["silence"] is True
    assert plan["global"]["density_budget"] <= 0.12
    assert len(plan["motifs"]["FREE"]["bodies"]) == 1
