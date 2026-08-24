# STATUS

- current stage: 6 structure — PASS
- accepted commits: `a800a46` stage 1; `166ebcd` stage 2; `59239e0` stage 3; `f8aae57` stage 4; `990c577` stage 5; stage 6 pending commit
- schema: `0.1` FROZEN; semantics documented in `TELEMETRY_SCHEMA.md`
- capabilities: Python 3.12.8; pytest 8.3.4; FFmpeg/ffprobe unavailable; scientific MIR stack unavailable in sandbox
- dependency note: requested librosa 1.0.0 is absent from approved registry; pinned target is librosa 0.11.0. Mediated cache currently provides CPython 3.10 binary wheels for numpy/scipy, incompatible with sandbox Python 3.12, so MVP uses deterministic stdlib fallback while optional MIR pins remain stable.
- passing gates: capability/preflight; fixtures+hashes; schema freeze; WAV ingestion/resampling/hash; dense DSP; beats + inferred bars; abstract bar-synchronized section boundaries; recurrence identity labels; section character summaries
- structure evidence: required A-B-A-B fixture yields exactly `A-B-A-B`; boundaries at ~4.046/~8.046/~12.046 s (all <80 ms from truth); repeated A and B sections each have >0.98 similarity to their first occurrence; hard transition is also recovered near 4 s with high novelty
- timing evidence: 120 BPM click resolves within 118–122 BPM, median interval within 25 ms of 0.5 s, mean beat-grid error <30 ms; accented 4/4 bars align within 60 ms; silence does not invent tempo
- regression retained: single hard-transition onset initially biased inferred bar phase; fixed by requiring a clear repeated-accent winner before shifting phase from deterministic default
- known failures: compressed codecs/EBU R128 unavailable; optional librosa/Beat This unavailable; bars are explicitly inferred; fallback HPSS is deterministic median-mask approximation
- frozen decisions: Python 3.12; schema 0.1; 22,050 Hz; 441-hop; 1024 FFT; 64 mel; six bands; robust 5/95 scaling; inferred 4/4; minimum two bars per section; recurrence cosine-distance threshold 0.18; no fake LUFS
- canonical commands: `python -m songcity_telemetry analyze <audio>`; `python -m songcity_telemetry inspect <output-dir>`; `python -m pytest -q`
- latest tests: rhythm+structure focused 7/7 PASS; full `project_check test` PASS (18 tests, 40.00 s)
- latest artifacts: `artifacts/fixture_manifest.json`
- benchmark: none yet
- exact next step: build unified pipeline/CLI, deterministic `telemetry.json` + `frames.npz` + `report.json`, compact inspect output, output validation, and duplicate-run artifact checks
