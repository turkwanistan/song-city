# STATUS

- current stage: 4 frame DSP — PASS
- accepted commits: `a800a46` stage 1; `166ebcd` stage 2; `59239e0` stage 3; stage 4 pending commit
- schema: `0.1` FROZEN; semantics documented in `TELEMETRY_SCHEMA.md`
- capabilities: Python 3.12.8; pytest 8.3.4; FFmpeg/ffprobe unavailable; scientific MIR stack unavailable in sandbox
- dependency note: requested librosa 1.0.0 is absent from approved registry; pinned target is librosa 0.11.0. Mediated cache currently provides CPython 3.10 binary wheels for numpy/scipy, incompatible with sandbox Python 3.12, so MVP uses deterministic stdlib fallback while optional MIR pins remain stable.
- passing gates: project/preflight; fixtures+hashes; schema freeze; WAV ingestion/resampling/hash; ~50 Hz frame DSP; six spectral bands; 64-bin log-mel; centroid/bandwidth/rolloff/flatness/flux; onset strength/events; 12-bin chroma/change; median-filter HPSS; stereo pan/mid-side/width; robust energy normalization; centralized frame invariants
- DSP evidence: 60 Hz fixture is bass-dominant (>0.85 band share); 8 kHz fixture is air-dominant (>0.80) with centroid 7.8–8.2 kHz; ramp increases normalized energy by >0.55 quartile-to-quartile; stereo pan reaches <-0.95 left and >0.95 right, center width <0.01; pure click onset frames average percussive ratio >0.55; mixed harmonic+impulse transient frames are >3x more percussive than non-transient frames
- known failures: compressed codecs/EBU R128 unavailable; optional librosa/Beat This unavailable; fallback HPSS is deterministic median-mask approximation rather than librosa implementation
- frozen decisions: Python 3.12; schema 0.1; 22,050 Hz; 441-hop; 1024 FFT; 64 mel; six bands; robust 5/95 scaling; squared median HPSS masks; no fake LUFS
- canonical commands: `python -m songcity_telemetry analyze <audio>`; `python -m songcity_telemetry inspect <output-dir>`; `python -m pytest -q`
- latest tests: focused DSP 5/5 PASS; full `project_check test` PASS (11 tests, 17.10 s)
- latest artifacts: `artifacts/fixture_manifest.json`
- benchmark: none yet
- exact next step: implement deterministic BPM/beat tracking and first-class inferred four-beat bars with local summaries; test 120 BPM click and accented 4/4 timing
