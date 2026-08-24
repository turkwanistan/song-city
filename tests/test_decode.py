from __future__ import annotations

import hashlib
import math
import wave
from pathlib import Path

import pytest

from songcity_telemetry.decode import DecodeError, capabilities, load_audio
from tests.fixture_factory import make_fixture


def test_wav_ingestion_hash_metadata_and_stereo(tmp_path: Path) -> None:
    path = tmp_path / "stereo.wav"
    record = make_fixture("stereo_motion", path)
    audio = load_audio(path)
    assert audio.sha256 == record["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
    assert audio.sample_rate == 22050
    assert audio.source_sample_rate == 22050
    assert audio.channels == 2
    assert abs(audio.duration_seconds - 8.0) < 1e-6
    assert len(audio.mono) == len(audio.left) == len(audio.right) == 8 * 22050
    assert audio.backend == "stdlib-wave"


def test_linear_resampling_to_canonical_rate(tmp_path: Path) -> None:
    sr = 44100
    path = tmp_path / "44k.wav"
    raw = bytearray()
    for i in range(sr):
        value = int(round(0.5 * math.sin(2 * math.pi * 440 * i / sr) * 32767))
        raw.extend(value.to_bytes(2, "little", signed=True))
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(bytes(raw))
    audio = load_audio(path, 22050)
    assert audio.source_sample_rate == 44100
    assert audio.sample_rate == 22050
    assert len(audio.mono) == 22050
    assert abs(audio.duration_seconds - 1.0) < 1e-9
    assert max(abs(x) for x in audio.mono) > 0.45


def test_non_wav_fails_cleanly_without_ffmpeg(tmp_path: Path) -> None:
    if capabilities()["ffmpeg"] and capabilities()["ffprobe"]:
        pytest.skip("environment has ffmpeg; codec path covered by end-to-end codec test")
    path = tmp_path / "fake.mp3"
    path.write_bytes(b"not an mp3")
    with pytest.raises(DecodeError, match="requires ffmpeg"):
        load_audio(path)
