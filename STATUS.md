# STATUS

- current stage: 7 unified CLI/output — PASS
- accepted commits: `a800a46` stage 1; `166ebcd` stage 2; `59239e0` stage 3; `f8aae57` stage 4; `990c577` stage 5; `c3496f5` stage 6; stage 7 pending commit
- schema: `0.1` FROZEN; semantics documented in `TELEMETRY_SCHEMA.md`
- capabilities: Python 3.12.8; pytest 8.3.4; FFmpeg/ffprobe unavailable; scientific MIR stack unavailable in sandbox
- dependency note: requested librosa 1.0.0 is absent from the approved registry; pinned target is librosa 0.11.0. Mediated cache currently provides CPython 3.10 binary wheels for numpy/scipy, incompatible with sandbox Python 3.12, so MVP uses deterministic stdlib fallback while optional MIR pins remain stable.
- passing gates: capability/preflight; deterministic fixtures+hashes; schema freeze; WAV ingestion/resampling/hash; dense DSP; beats + inferred bars; recurring abstract sections; authoritative end-to-end pipeline; `telemetry.json`; deterministic NumPy-compatible `frames.npz`; `report.json`; analyze/inspect CLI; centralized output validation
- output evidence: schema/source/config/backend metadata recorded; NPZ contains all frozen arrays with matching frame count/shapes; duplicate runs produce byte-identical `telemetry.json` and `frames.npz`; report records deterministic payload hashes plus observational runtime/size; inspect prints compact statistics and ASCII signal summaries
- structure evidence: A-B-A-B fixture yields exactly `A-B-A-B`; boundaries ~4.046/~8.046/~12.046 s; repeat similarity >0.98
- timing evidence: 120 BPM click within 118–122 BPM; median interval within 25 ms; mean beat-grid error <30 ms; accented bars align within 60 ms; silence has no invented tempo
- known failures: FFmpeg/ffprobe absent, so MP3/WAV equivalence and EBU R128 LUFS/LRA are skipped; optional librosa/Beat This unavailable; bars are explicitly inferred; fallback HPSS is deterministic median-Wiener approximation
- frozen decisions: Python 3.12; schema 0.1; 22,050 Hz; 441-hop; 1024 FFT; 64 mel; six bands; 5/95 robust scaling; inferred 4/4; minimum two bars/section; repeat cosine-distance threshold 0.18; report runtime is not part of byte-determinism claim
- canonical commands: `python -m songcity_telemetry analyze <audio>`; `python -m songcity_telemetry inspect <output-dir>`; `python -m pytest -q`
- latest tests: pipeline focused 3 PASS / 1 codec SKIP; full `project_check test` PASS (21 passed, 1 skipped; 43.73 s)
- latest artifacts: `artifacts/fixture_manifest.json`
- benchmark: none yet
- exact next step: run acceptance/benchmark as retained managed experiments across representative/full synthetic fixtures, produce golden summaries and creative-usefulness evidence, then final preflight/check/diff/status/commit
