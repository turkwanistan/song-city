"""Run retained synthetic acceptance/benchmark experiments.

This script intentionally uses only deterministic synthetic fixtures and the
same public pipeline used by the CLI/tests/future renderer.
"""

from __future__ import annotations

import hashlib
import json
import math
import resource
import shutil
import subprocess
import time
from pathlib import Path

from songcity_telemetry.pipeline import analyze_song
from tests.fixture_factory import FIXTURE_NAMES, make_fixture

ROOT = Path("artifacts/acceptance")
INPUTS = ROOT / "_inputs"
OUTPUTS = ROOT / "outputs"


def _load(path: Path):
    return json.loads(path.read_text())


def _mean(values):
    return sum(values) / len(values) if values else 0.0


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git_commit() -> str:
    result = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=False)
    return result.stdout.strip() if result.returncode == 0 else "unknown"


def main() -> None:
    if ROOT.exists():
        shutil.rmtree(ROOT)
    INPUTS.mkdir(parents=True)
    OUTPUTS.mkdir(parents=True)
    started = time.perf_counter()
    fixture_records = []
    summaries = {}

    for name in FIXTURE_NAMES:
        source = INPUTS / f"{name}.wav"
        fixture = make_fixture(name, source)
        out = analyze_song(source, OUTPUTS)
        telemetry = _load(out / "telemetry.json")
        report = _load(out / "report.json")
        bars = telemetry["bars"]
        sections = telemetry["sections"]
        summaries[name] = {
            "source_sha256": fixture["sha256"],
            "duration_seconds": report["duration_seconds"],
            "bpm": report["bpm"],
            "integrated_lufs": report.get("integrated_lufs"),
            "loudness_range_lu": report.get("loudness_range_lu"),
            "loudness_backend": telemetry["analysis"]["backends"]["loudness"],
            "beats": report["beat_count"],
            "bars": report["bar_count"],
            "sections": report["section_count"],
            "pattern": report["section_pattern"],
            "onsets": report["onset_count"],
            "mean_bands": telemetry["global"]["mean_band_fraction"],
            "mean_centroid_hz": telemetry["global"]["mean_centroid_hz"],
            "mean_stereo_width": telemetry["global"]["mean_stereo_width"],
            "mean_bar_percussiveness": round(_mean([float(b["percussiveness"]) for b in bars]), 6),
            "max_bar_novelty": round(max([float(b["novelty"]) for b in bars], default=0.0), 6),
            "energy_std": report["variation"]["energy_std"],
            "brightest_centroid_hz": report["brightest_region"]["centroid_hz"],
            "widest_stereo": report["widest_stereo"]["value"],
            "runtime_seconds": report["runtime_seconds"],
            "real_time_factor": report["real_time_factor"],
            "payload_size_bytes": report["payload_size_bytes"],
            "telemetry_sha256": report["files"]["telemetry.json"]["sha256"],
            "frames_sha256": report["files"]["frames.npz"]["sha256"],
            "section_starts": [section["start"] for section in sections],
            "repeat_similarities": [section["similarity_to_first_same_label"] for section in sections if section["similarity_to_first_same_label"] is not None],
            "warnings": report["warnings"],
        }
        fixture_records.append(fixture)

    # Independent duplicate-run byte determinism check on a representative fixture.
    repeat_root = ROOT / "_repeat"
    repeat_source = INPUTS / "sine_8khz.wav"
    repeated = analyze_song(repeat_source, repeat_root)
    original = OUTPUTS / "sine_8khz"
    deterministic = {
        "telemetry_byte_identical": (original / "telemetry.json").read_bytes() == (repeated / "telemetry.json").read_bytes(),
        "frames_byte_identical": (original / "frames.npz").read_bytes() == (repeated / "frames.npz").read_bytes(),
    }
    shutil.rmtree(repeat_root)

    low = summaries["sine_60hz"]
    high = summaries["sine_8khz"]
    click = summaries["click_120"]
    accent = summaries["accented_4_4"]
    stereo = summaries["stereo_motion"]
    buildup = summaries["gradual_buildup"]
    hard = summaries["hard_transition"]
    abab = summaries["abab"]

    abab_expected = [4.0, 8.0, 12.0]
    abab_observed = abab["section_starts"][1:]
    abab_boundary_errors = [abs(a - b) for a, b in zip(abab_observed, abab_expected)]
    creative_evidence = {
        "frequency_contrast": {
            "sine60_bass": low["mean_bands"]["bass"],
            "sine8k_air": high["mean_bands"]["air"],
            "centroid_gap_hz": round(high["mean_centroid_hz"] - low["mean_centroid_hz"], 3),
            "pass": low["mean_bands"]["bass"] > 0.80 and high["mean_bands"]["air"] > 0.75,
        },
        "stereo_contrast": {
            "stereo_motion_widest": stereo["widest_stereo"],
            "mono_sine_widest": low["widest_stereo"],
            "pass": stereo["widest_stereo"] > 0.25 and low["widest_stereo"] < 0.01,
        },
        "energy_shape_contrast": {
            "buildup_energy_std": buildup["energy_std"],
            "steady_sine_energy_std": low["energy_std"],
            "pass": buildup["energy_std"] > low["energy_std"] + 0.10,
        },
        "rhythm_contrast": {
            "click_bpm": click["bpm"],
            "steady_sine_bpm": low["bpm"],
            "click_bar_percussiveness": click["mean_bar_percussiveness"],
            "pass": click["bpm"] is not None and abs(click["bpm"] - 120.0) <= 2.0 and low["bpm"] is None,
        },
        "structural_contrast": {
            "abab_pattern": abab["pattern"],
            "abab_max_boundary_error_s": round(max(abab_boundary_errors, default=999.0), 6),
            "abab_repeat_similarity_min": round(min(abab["repeat_similarities"], default=0.0), 6),
            "hard_transition_max_novelty": hard["max_bar_novelty"],
            "pass": abab["pattern"] == "A-B-A-B" and max(abab_boundary_errors, default=999.0) < 0.08 and min(abab["repeat_similarities"], default=0.0) > 0.98 and hard["max_bar_novelty"] > 0.5,
        },
    }

    gates = {
        "A_DSP": all([
            creative_evidence["frequency_contrast"]["pass"],
            creative_evidence["stereo_contrast"]["pass"],
            creative_evidence["energy_shape_contrast"]["pass"],
        ]),
        "B_TIMING": click["bpm"] is not None and abs(click["bpm"] - 120.0) <= 2.0 and accent["bpm"] is not None and abs(accent["bpm"] - 120.0) <= 2.0,
        "C_STRUCTURE": creative_evidence["structural_contrast"]["pass"],
        "D_ENGINEERING": deterministic["telemetry_byte_identical"] and deterministic["frames_byte_identical"] and accent["integrated_lufs"] is not None and accent["loudness_backend"] == "ffmpeg-ebur128",
        "E_CREATIVE_USEFULNESS": all(item["pass"] for item in creative_evidence.values()),
    }

    runtimes = [float(s["runtime_seconds"]) for s in summaries.values()]
    rtfs = [float(s["real_time_factor"]) for s in summaries.values()]
    sizes = [int(s["payload_size_bytes"]) for s in summaries.values()]
    acceptance = {
        "commit": _git_commit(),
        "schema_version": "0.1",
        "fixture_generator_version": 1,
        "fixture_count": len(FIXTURE_NAMES),
        "fixture_records": fixture_records,
        "gates": gates,
        "determinism": deterministic,
        "creative_evidence": creative_evidence,
        "benchmark": {
            "wall_seconds_full_acceptance": round(time.perf_counter() - started, 6),
            "runtime_seconds_sum": round(sum(runtimes), 6),
            "mean_real_time_factor": round(_mean(rtfs), 6),
            "max_real_time_factor": round(max(rtfs, default=0.0), 6),
            "payload_bytes_sum": sum(sizes),
            "max_payload_bytes": max(sizes, default=0),
            "max_rss_kb": int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),
        },
        "golden_summaries": summaries,
        "environment_limitations": [
            "No user audio files existed in the new project before synthetic acceptance.",
            "Beat This remains unavailable and was not benchmarked.",
            "librosa 0.11.0 is available through the project-local Python 3.12 environment and is benchmarked separately; schema 0.1 retains the deterministic fallback DSP/HPSS semantics.",
        ],
    }
    (ROOT / "acceptance.json").write_text(json.dumps(acceptance, indent=2, sort_keys=True) + "\n")
    (ROOT / "golden_summaries.json").write_text(json.dumps(summaries, indent=2, sort_keys=True) + "\n")
    # Inputs are reproducible from committed generators+hashes; retain outputs/evidence, not duplicate WAV bytes.
    shutil.rmtree(INPUTS)
    print(json.dumps({"gates": gates, "benchmark": acceptance["benchmark"], "creative_evidence": creative_evidence}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
