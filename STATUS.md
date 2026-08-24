# STATUS

- current stage: 3 ingestion — PASS
- accepted commits: `a800a46` stage 1; `166ebcd` stage 2; stage 3 pending commit
- schema: `0.1` FROZEN; semantics documented in `TELEMETRY_SCHEMA.md`
- capabilities: Python 3.12.8; pytest 8.3.4; FFmpeg/ffprobe unavailable; scientific MIR stack unavailable in sandbox
- dependency note: requested librosa 1.0.0 is absent from approved registry; pinned target is librosa 0.11.0. Mediated cache currently provides CPython 3.10 binary wheels for numpy/scipy, incompatible with sandbox Python 3.12, so MVP uses deterministic stdlib fallback while optional MIR pins remain stable.
- passing gates: project/preflight; deterministic fixture generation + hashes; schema/normalization freeze; WAV PCM ingestion; source SHA-256; canonical 22,050 Hz conversion; stereo retention; clean no-FFmpeg compressed-codec failure
- known failures: compressed codecs and EBU R128 cannot run in current environment; optional librosa/Beat This unavailable
- frozen decisions: Python 3.12; schema 0.1; 22,050 Hz; 441-sample/~50 Hz hop; 1024 FFT; 64 log-mel bins; six bands; 5th/95th robust scaling; WAV stdlib fallback; FFmpeg preferred automatically when available for non-WAV; no fake LUFS
- canonical commands: `python -m songcity_telemetry analyze <audio>`; `python -m songcity_telemetry inspect <output-dir>`; `python -m pytest -q`
- latest tests: `project_check test` PASS (6 tests, 7.64 s)
- latest artifacts: `artifacts/fixture_manifest.json` (11 fixtures, generator v1, ground truth + SHA-256)
- benchmark: none yet
- exact next step: implement deterministic ~50 Hz frame DSP (energy, bands, 64-bin log-mel, spectral stats/flux, onset envelope, chroma/change, HPSS approximation, stereo signals) and acceptance tests
