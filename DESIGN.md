# Design

## Goal

One authoritative offline pipeline:

`audio -> decode -> canonical PCM -> frame features -> beats -> bars -> sections -> telemetry`

The MVP produces deterministic, validated musical telemetry for future procedural visualization. Rendering/gameplay are intentionally excluded from the telemetry project.

## Runtime strategy

The canonical environment is Python 3.12. The deployed OptiPlex sandbox now includes FFmpeg/ffprobe and has a Python 3.12-compatible offline scientific-audio wheel path for numpy/scipy/soundfile/soxr/librosa.

Schema `0.1` nevertheless keeps its accepted deterministic frame-DSP/HPSS semantics. Optional scientific backends may replace internals only behind stable interfaces and after measured acceptance; library availability alone is not a reason to change semantics.

- Canonical sample rate: 22,050 Hz.
- Canonical dense timeline: hop 441 samples (~50 Hz).
- WAV is decoded directly by the deterministic WAV backend.
- FFmpeg/ffprobe are the canonical compressed-codec decode/metadata backend.
- FFmpeg EBU R128 provides true integrated LUFS and loudness range from original source audio.
- RMS/dB RMS are never labeled LUFS.
- `librosa==0.11.0` is available in the project-local Python 3.12 environment for benchmarking/future backend work, but is not the production schema-0.1 frame backend.
- Beat This is optional, checkpoint-local only, and cannot block the MVP.

## DSP fallback / accepted schema-0.1 backend

The accepted backend uses deterministic radix-2 FFT analysis, log-mel projection, spectral statistics, onset flux, chroma, robust normalization, and median-filter harmonic/percussive masks. Stereo features are computed from original channel samples before mono analysis.

This backend remains production for schema `0.1` because its semantics are already validated and frozen. A future performance backend may reproduce those semantics or require an explicit schema/backend revision.

## Rhythm

Production beat selection uses the robust deterministic confidence gate. Raw librosa beat tracking is not promoted because it can invent tempo on steady tones. Bars are deterministic inferred 4/4 groups and are explicitly labeled inferred rather than claimed as measured musical downbeats.

## Structure

Bars are the primary structural unit. Section boundaries are inferred from adjacent bar-feature novelty; recurring section identities are assigned by feature-vector similarity. Labels are abstract (`A`, `B`, `C`), never semantic verse/chorus claims.

## Librosa benchmark decision

- `librosa==0.11.0` is available in the project-local Python 3.12 environment and was benchmarked against schema `0.1` synthetic ground truth.
- Production beat selection remains the robust deterministic gate; raw librosa beat tracking can invent tempo on steady tones.
- Librosa HPSS slightly improved mixed transient separation (`0.07175` vs `0.06957`) and was faster as part of the benchmark bundle, but the improvement is too small to justify silently changing schema `0.1` HPSS semantics.
- Existing spectral centroid was more accurate on the 60 Hz / 8 kHz ground-truth tones, and existing chroma concentrated the expected pitch class more strongly.
- The representative librosa feature bundle was ~10.5x faster directionally than the current fallback frame analysis, but the benchmark is not apples-to-apples because the current backend also computes custom bands/stereo.
- Therefore frame DSP/HPSS remain frozen for `0.1`; the benchmark is retained at `artifacts/backend_benchmark/librosa.json` as evidence for a future performance/backend revision.

## Visualization handoff boundary

The accepted telemetry layer is now an input to visualization design rather than an open-ended DSP research project.

The visualization design phase should consume the current contract first. If a design concept exposes a genuinely missing signal, document the concrete visual requirement and test whether it can be derived from existing telemetry before proposing a telemetry/schema change.

See `VISUALIZATION_HANDOFF.md` for the current design mission and `AI_CONTEXT_PROTOCOL.md` for the fresh-session/memory protocol.

## Deferred heavyweight models

Demucs, transcription models, semantic structure classifiers, genre/emotion/lyrics systems, and external APIs remain deferred because they increase runtime, model/checkpoint coupling, nondeterminism, and validation burden without being necessary to prove Song City telemetry usefulness.


## Gravitational Ballet implementation architecture

The accepted visualization path is now:

`telemetry.json + frames.npz -> deterministic Python Ballet compiler -> scene-plan.json -> browser renderer`

The compiler owns visualization-only derivations such as motifs, gravitational pressure, anticipation, transition grammar, and camera cues. The browser remains DSP-free and does not read NPZ internals. Same source SHA-256 + Ballet version + explicit seed reconstructs the same scene plan and analytical visual state at any seek time.

The approved implementation preferred Vite + TypeScript + vanilla Three.js. During implementation, mediated npm fetches succeeded but the isolated sandbox's read-only npm cache mount did not expose those newly fetched package entries to offline installation. The current renderer therefore uses dependency-free Canvas 2D with explicit 3D projection and analytical motion. This is a frontend-only deviation: the scene-plan contract is renderer-independent and can be reused by a future Three.js frontend without changing telemetry schema `0.1` or Ballet semantics.
