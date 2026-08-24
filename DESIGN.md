# Design

## Goal

One authoritative offline pipeline:

`audio -> decode -> canonical PCM -> frame features -> beats -> bars -> sections -> telemetry`

The MVP produces deterministic, validated musical telemetry for future procedural visualization. Rendering/gameplay are intentionally excluded.

## Runtime strategy

The canonical environment is Python 3.12. Optional MIR dependencies are pinned in `pyproject.toml`, but the deployed OptiPlex sandbox currently has no compatible Python 3.12 numpy/scipy wheel path and no FFmpeg. Therefore the MVP must remain fully functional with a deterministic standard-library backend. Optional backends are capability-detected and may replace internals only behind stable interfaces and after measured acceptance.

- Canonical sample rate: 22,050 Hz.
- Canonical dense timeline: hop 441 samples (~50 Hz).
- WAV is decoded directly in the fallback backend.
- FFmpeg/ffprobe, if present later, become the canonical metadata/decode backend for compressed codecs and EBU R128 loudness.
- RMS/dB RMS are never labeled LUFS.
- Beat This is optional, checkpoint-local only, and cannot block the MVP.

## DSP fallback

The fallback uses deterministic radix-2 FFT analysis, log-mel projection, spectral statistics, onset flux, chroma, robust normalization, and median-filter harmonic/percussive masks. Stereo features are computed from original channel samples before mono analysis.

## Structure

Bars are the primary structural unit. Section boundaries are inferred from adjacent bar-feature novelty; recurring section identities are assigned by feature-vector similarity. Labels are abstract (`A`, `B`, `C`), never semantic verse/chorus claims.

## Deferred heavyweight models

Demucs, transcription models, semantic structure classifiers, genre/emotion/lyrics systems, and external APIs are deferred because they increase runtime, model/checkpoint coupling, nondeterminism, and validation burden without being necessary to prove Song City telemetry usefulness.
