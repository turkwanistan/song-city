# STATUS

- current stage: 2 fixtures + schema — PASS
- accepted commit: `a800a46` (stage 1); stage 2 pending commit
- schema: `0.1` FROZEN; semantics documented in `TELEMETRY_SCHEMA.md`
- capabilities: Python 3.12.8; pytest 8.3.4; FFmpeg/ffprobe unavailable; scientific MIR stack unavailable in sandbox
- dependency note: requested librosa 1.0.0 is absent from the approved registry; pinned target is librosa 0.11.0. Mediated cache currently supplies CPython 3.10 binary wheels for numpy/scipy, incompatible with sandbox Python 3.12, so MVP uses deterministic stdlib backend while keeping optional MIR pins stable.
- passing gates: project/preflight; deterministic fixture generation; fixture hash repeatability; schema/normalization freeze; centralized invariant contract scaffold
- known failures: compressed-codec/EBU R128 backend unavailable; optional librosa/Beat This unavailable
- frozen decisions: Python 3.12; schema 0.1; 22,050 Hz; 441-sample/~50 Hz hop; 1024 FFT; 64 log-mel bins; six documented bands; 5th/95th percentile robust scaling; no external APIs/checkpoint downloads; RMS never labeled LUFS
- canonical commands: `python -m songcity_telemetry analyze <audio>`; `python -m songcity_telemetry inspect <output-dir>`; `python -m pytest -q`
- latest tests: `project_check test` PASS (3 tests, 6.30 s)
- latest artifacts: `artifacts/fixture_manifest.json` with generator v1, ground truth, and deterministic SHA-256 for all 11 required synthetic fixtures
- benchmark: none yet
- exact next step: implement canonical WAV ingestion/resampling/source hashing and ingestion-focused tests, with clean FFmpeg capability fallback
