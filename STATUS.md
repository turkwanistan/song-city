# STATUS

- current stage: 1 capability/preflight
- accepted commit: none yet
- schema: 0.1 (planned, not frozen)
- capabilities: Python 3.12.8; pytest 8.3.4; FFmpeg/ffprobe unavailable; scientific MIR stack unavailable in sandbox
- dependency note: requested librosa 1.0.0 does not exist in approved registry; pinned fallback target is librosa 0.11.0. Mediated package cache currently returns CPython 3.10 binary wheels for numpy/scipy, incompatible with sandbox Python 3.12.
- passing gates: project created; preflight PASS
- known failures: FFmpeg/ffprobe absent; numpy/scipy/librosa/soundfile/soxr/torch/beat_this not importable
- frozen decisions: Python 3.12; schema starts 0.1; no external APIs/checkpoint downloads; deterministic stdlib fallback is allowed when optional MIR backends are unavailable; LUFS is never inferred from RMS
- canonical commands: `python -m songcity_telemetry analyze <audio>`; `python -m songcity_telemetry inspect <output-dir>`; `pytest`
- latest tests/benchmark/artifacts: preflight only
- exact next step: create deterministic fixtures, schema contract, centralized validation, and freeze schema 0.1
