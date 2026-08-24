from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from songcity_telemetry.__main__ import inspect_output
from songcity_telemetry.config import FRAME_ARRAYS
from songcity_telemetry.decode import capabilities
from songcity_telemetry.npzio import inspect_npz
from songcity_telemetry.pipeline import analyze_song
from songcity_telemetry.validation import validate_telemetry
from tests.fixture_factory import make_fixture


def test_end_to_end_output_contract_and_npz(tmp_path: Path) -> None:
    source = tmp_path / "source" / "sine_60hz.wav"
    record = make_fixture("sine_60hz", source)
    out = analyze_song(source, tmp_path / "output")
    assert out.name == "sine_60hz"
    telemetry_path = out / "telemetry.json"
    frames_path = out / "frames.npz"
    report_path = out / "report.json"
    assert telemetry_path.is_file() and frames_path.is_file() and report_path.is_file()
    telemetry = json.loads(telemetry_path.read_text())
    report = json.loads(report_path.read_text())
    validate_telemetry(telemetry, telemetry["dense"]["frame_count"])
    assert telemetry["schema_version"] == "0.1"
    assert telemetry["source"]["sha256"] == record["sha256"]
    assert telemetry["analysis"]["config"]["sample_rate"] == 22050
    assert telemetry["dense"]["arrays"] == FRAME_ARRAYS
    shapes = inspect_npz(frames_path)
    n = telemetry["dense"]["frame_count"]
    assert shapes["timestamps"]["shape"] == (n,)
    assert shapes["mel"]["shape"] == (n, 64)
    assert shapes["chroma"]["shape"] == (n, 12)
    assert shapes["bands"]["shape"] == (n, 6)
    assert report["files"]["telemetry.json"]["sha256"] == hashlib.sha256(telemetry_path.read_bytes()).hexdigest()
    assert report["files"]["frames.npz"]["sha256"] == hashlib.sha256(frames_path.read_bytes()).hexdigest()


def test_duplicate_run_determinism_for_payloads(tmp_path: Path) -> None:
    source = tmp_path / "sine.wav"
    make_fixture("sine_8khz", source)
    a = analyze_song(source, tmp_path / "out_a")
    b = analyze_song(source, tmp_path / "out_b")
    assert (a / "telemetry.json").read_bytes() == (b / "telemetry.json").read_bytes()
    assert (a / "frames.npz").read_bytes() == (b / "frames.npz").read_bytes()
    ra = json.loads((a / "report.json").read_text())
    rb = json.loads((b / "report.json").read_text())
    assert ra["files"]["telemetry.json"]["sha256"] == rb["files"]["telemetry.json"]["sha256"]
    assert ra["files"]["frames.npz"]["sha256"] == rb["files"]["frames.npz"]["sha256"]


def test_abab_pipeline_and_inspect_are_human_readable(tmp_path: Path) -> None:
    source = tmp_path / "abab.wav"
    make_fixture("abab", source)
    out = analyze_song(source, tmp_path / "output")
    telemetry = json.loads((out / "telemetry.json").read_text())
    assert [s["label"] for s in telemetry["sections"]] == ["A", "B", "A", "B"]
    text = inspect_output(out)
    assert "schema 0.1" in text
    assert "pattern=A-B-A-B" in text
    assert "energy" in text and "bass" in text and "brightness" in text
    assert "runtime=" in text and "payload=" in text


def test_wav_mp3_equivalence_when_ffmpeg_exists(tmp_path: Path) -> None:
    caps = capabilities()
    if not (caps["ffmpeg"] and caps["ffprobe"]):
        pytest.skip("ffmpeg/ffprobe unavailable")
    wav = tmp_path / "click.wav"
    mp3 = tmp_path / "click.mp3"
    make_fixture("click_120", wav)
    result = subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(wav), "-codec:a", "libmp3lame", "-q:a", "2", str(mp3)],
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        pytest.skip("ffmpeg lacks MP3 encoder")
    wav_out = analyze_song(wav, tmp_path / "wav_out")
    mp3_out = analyze_song(mp3, tmp_path / "mp3_out")
    wa = json.loads((wav_out / "telemetry.json").read_text())
    ma = json.loads((mp3_out / "telemetry.json").read_text())
    assert ma["analysis"]["backends"]["decode"] == "ffmpeg"
    assert ma["analysis"]["backends"]["loudness"] == "ffmpeg-ebur128"
    assert ma["global"]["integrated_lufs"] is not None
    assert abs(wa["global"]["integrated_lufs"] - ma["global"]["integrated_lufs"]) < 1.0
    assert abs(wa["global"]["bpm"] - ma["global"]["bpm"]) <= 3.0
    for key in ("bass", "mid", "treble"):
        if key == "treble":
            w = wa["global"]["mean_band_fraction"]["treble"] + wa["global"]["mean_band_fraction"]["air"]
            m = ma["global"]["mean_band_fraction"]["treble"] + ma["global"]["mean_band_fraction"]["air"]
        else:
            w = wa["global"]["mean_band_fraction"][key]
            m = ma["global"]["mean_band_fraction"][key]
        assert abs(w - m) < 0.12
