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
- FFmpeg/ffprobe are the canonical compressed-codec decode/metadata backend and provide true EBU R128 integrated loudness/LRA from the original source audio.
- RMS/dB RMS are never labeled LUFS.
- Beat This is optional, checkpoint-local only, and cannot block the MVP.

## DSP fallback

The fallback uses deterministic radix-2 FFT analysis, log-mel projection, spectral statistics, onset flux, chroma, robust normalization, and median-filter harmonic/percussive masks. Stereo features are computed from original channel samples before mono analysis.

## Structure

Bars are the primary structural unit. Section boundaries are inferred from adjacent bar-feature novelty; recurring section identities are assigned by feature-vector similarity. Labels are abstract (`A`, `B`, `C`), never semantic verse/chorus claims.

## Deferred heavyweight models

Demucs, transcription models, semantic structure classifiers, genre/emotion/lyrics systems, and external APIs are deferred because they increase runtime, model/checkpoint coupling, nondeterminism, and validation burden without being necessary to prove Song City telemetry usefulness.


## Librosa benchmark decision

- `librosa==0.11.0` is available in the project-local Python 3.12 environment and was benchmarked against schema 0.1 synthetic ground truth.
- Production beat selection remains the robust deterministic gate; raw librosa beat tracking can invent tempo on steady tones.
- Librosa HPSS slightly improved mixed transient separation (`0.07175` vs `0.06957`) and was faster as part of the benchmark bundle, but the improvement is too small to justify silently changing schema 0.1 HPSS semantics.
- Existing spectral centroid was more accurate on the 60 Hz / 8 kHz ground-truth tones, and existing chroma concentrated the expected pitch class more strongly. Therefore frame DSP/HPSS remain frozen for 0.1; the librosa benchmark is retained as evidence for a future schema/backend revision.
