"""Deterministic audio ingestion and canonical PCM conversion."""

from __future__ import annotations

import hashlib
import json
import shutil
import struct
import subprocess
import wave
from array import array
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


class DecodeError(RuntimeError):
    pass


@dataclass(slots=True)
class AudioData:
    path: Path
    sha256: str
    source_sample_rate: int
    sample_rate: int
    channels: int
    duration_seconds: float
    mono: array
    left: array
    right: array
    backend: str
    codec: str | None = None
    container: str | None = None


def capabilities() -> dict[str, bool]:
    return {
        "ffmpeg": shutil.which("ffmpeg") is not None,
        "ffprobe": shutil.which("ffprobe") is not None,
    }


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _pcm_to_float(raw: bytes, width: int) -> list[float]:
    if width == 1:
        return [(b - 128) / 128.0 for b in raw]
    if width == 2:
        count = len(raw) // 2
        return [x / 32768.0 for x in struct.unpack(f"<{count}h", raw)]
    if width == 3:
        out = []
        for i in range(0, len(raw), 3):
            value = int.from_bytes(raw[i : i + 3], "little", signed=False)
            if value & 0x800000:
                value -= 1 << 24
            out.append(value / 8388608.0)
        return out
    if width == 4:
        count = len(raw) // 4
        return [x / 2147483648.0 for x in struct.unpack(f"<{count}i", raw)]
    raise DecodeError(f"unsupported PCM sample width: {width} bytes")


def _resample_linear(values: Iterable[float], source_rate: int, target_rate: int) -> array:
    src = values if isinstance(values, (list, array)) else list(values)
    if source_rate == target_rate:
        return array("f", src)
    if not src:
        return array("f")
    out_len = max(1, round(len(src) * target_rate / source_rate))
    if len(src) == 1:
        return array("f", [float(src[0])] * out_len)
    scale = source_rate / target_rate
    out = array("f")
    append = out.append
    last = len(src) - 1
    for i in range(out_len):
        pos = i * scale
        lo = min(last, int(pos))
        hi = min(last, lo + 1)
        frac = pos - lo
        append(float(src[lo] * (1.0 - frac) + src[hi] * frac))
    return out


def _decode_wav(path: Path, target_rate: int, digest: str) -> AudioData:
    try:
        with wave.open(str(path), "rb") as wf:
            channels = wf.getnchannels()
            source_rate = wf.getframerate()
            width = wf.getsampwidth()
            frame_count = wf.getnframes()
            comptype = wf.getcomptype()
            if comptype != "NONE":
                raise DecodeError(f"compressed WAV is unsupported by stdlib backend: {comptype}")
            raw = wf.readframes(frame_count)
    except wave.Error as exc:
        raise DecodeError(f"invalid WAV: {exc}") from exc
    if channels < 1:
        raise DecodeError("WAV contains no audio channels")
    values = _pcm_to_float(raw, width)
    frames = len(values) // channels
    if frames == 0:
        mono_src: list[float] = []
        left_src: list[float] = []
        right_src: list[float] = []
    else:
        mono_src = []
        left_src = []
        right_src = []
        for i in range(frames):
            base = i * channels
            row = values[base : base + channels]
            mono_src.append(sum(row) / channels)
            left_src.append(row[0])
            right_src.append(row[1] if channels > 1 else row[0])
    mono = _resample_linear(mono_src, source_rate, target_rate)
    left = _resample_linear(left_src, source_rate, target_rate)
    right = _resample_linear(right_src, source_rate, target_rate)
    duration = frames / source_rate if source_rate else 0.0
    return AudioData(
        path=path,
        sha256=digest,
        source_sample_rate=source_rate,
        sample_rate=target_rate,
        channels=channels,
        duration_seconds=duration,
        mono=mono,
        left=left,
        right=right,
        backend="stdlib-wave",
        codec=f"pcm_s{width * 8}le" if width > 1 else "pcm_u8",
        container="wav",
    )


def _ffprobe(path: Path) -> dict:
    command = [
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "a:0",
        "-show_entries",
        "stream=codec_name,channels,sample_rate:format=format_name,duration",
        "-of",
        "json",
        str(path),
    ]
    result = subprocess.run(command, check=False, capture_output=True, text=True, timeout=30)
    if result.returncode != 0:
        raise DecodeError(f"ffprobe failed: {result.stderr.strip()[:500]}")
    return json.loads(result.stdout)


def _decode_ffmpeg(path: Path, target_rate: int, digest: str) -> AudioData:
    metadata = _ffprobe(path)
    streams = metadata.get("streams") or []
    if not streams:
        raise DecodeError("ffprobe found no audio stream")
    stream = streams[0]
    channels = int(stream.get("channels") or 1)
    source_rate = int(stream.get("sample_rate") or target_rate)
    out_channels = 2 if channels > 1 else 1
    command = [
        "ffmpeg",
        "-v",
        "error",
        "-i",
        str(path),
        "-map",
        "0:a:0",
        "-f",
        "f32le",
        "-acodec",
        "pcm_f32le",
        "-ar",
        str(target_rate),
        "-ac",
        str(out_channels),
        "pipe:1",
    ]
    result = subprocess.run(command, check=False, capture_output=True, timeout=120)
    if result.returncode != 0:
        raise DecodeError(f"ffmpeg decode failed: {result.stderr.decode(errors='replace').strip()[:500]}")
    raw = result.stdout
    count = len(raw) // 4
    values = struct.unpack(f"<{count}f", raw[: count * 4]) if count else ()
    if out_channels == 1:
        mono = array("f", values)
        left = array("f", values)
        right = array("f", values)
    else:
        left = array("f", values[0::2])
        right = array("f", values[1::2])
        mono = array("f", ((l + r) * 0.5 for l, r in zip(left, right)))
    fmt = metadata.get("format") or {}
    duration = float(fmt.get("duration") or (len(mono) / target_rate if target_rate else 0.0))
    return AudioData(
        path=path,
        sha256=digest,
        source_sample_rate=source_rate,
        sample_rate=target_rate,
        channels=channels,
        duration_seconds=duration,
        mono=mono,
        left=left,
        right=right,
        backend="ffmpeg",
        codec=stream.get("codec_name"),
        container=fmt.get("format_name"),
    )


def load_audio(path: str | Path, target_rate: int = 22050) -> AudioData:
    source = Path(path)
    if not source.is_file():
        raise DecodeError(f"audio file not found: {source}")
    digest = sha256_file(source)
    if source.suffix.lower() in {".wav", ".wave"}:
        return _decode_wav(source, target_rate, digest)
    caps = capabilities()
    if caps["ffmpeg"] and caps["ffprobe"]:
        return _decode_ffmpeg(source, target_rate, digest)
    raise DecodeError(
        f"compressed/unknown codec requires ffmpeg+ffprobe, which are unavailable: {source.suffix or '<no extension>'}"
    )
