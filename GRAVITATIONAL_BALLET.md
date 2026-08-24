# Gravitational Ballet

## Implementation contract

Gravitational Ballet is the visualization layer built on frozen Song City telemetry schema `0.1`.

Data flow:

`telemetry.json + frames.npz -> deterministic Python Ballet compiler -> scene-plan.json -> browser renderer`

The browser performs no DSP and never reads NPZ files. The Ballet compiler may derive visualization-only quantities such as gravitational pressure, anticipation, camera cues, motif mutations, and transition types without changing telemetry semantics.

## Mapping grammar

- whole-song spectral balance -> broad massiveness/fragility and spatial budget
- recurring section label -> reusable gravitational motif family
- repeat similarity -> mutation amount on returning motifs
- bar energy/trend -> gravitational pressure, orbit compression, angular velocity
- bar novelty -> structural transition magnitude
- bass -> fewer/larger/heavier bodies
- brightness/high-frequency content -> smaller/more fragmented/elevated bodies and rings
- harmonicity -> continuous orbital flow
- percussiveness -> articulated impulses
- stereo width -> physical system spread
- pan -> gravity-center displacement
- beats/onsets -> coherent impulses on existing structures, not spawned-object spam
- future high-novelty boundaries -> anticipation state and camera reveal cues

No-beat/no-section songs remain valid through a `FREE` motif driven by dense/global telemetry.

## Determinism

The effective scene identity is a hash of Ballet plan version + source SHA-256 + explicit seed. Motif pseudo-randomness is label-scoped so recurring labels regenerate the same family. Scene-plan JSON is written with deterministic ordering/formatting and is covered by a byte-stability test.

## Current renderer target

The visual language is **Cosmic Cathedral**: huge dark masses, razor-thin orbital inscriptions, dramatic scale hierarchy, restrained color, persistent trails/history, and structural cinematography. Geometry and silhouette must remain legible in grayscale; bloom/dust are supporting layers, not the composition.


## Real-song normalization (Ballet plan 0.2)

Synthetic fixtures provide absolute causal anchors, but mastered real songs often occupy a much narrower feature range. Ballet plan `0.2` therefore keeps the absolute telemetry values and adds visualization-only song-relative contrast across recurring section identities. Bass, brightness, percussiveness, and stereo width retain their raw influence while relative within-song rank expands motif morphology enough for repeated sections to remain recognizable and different motifs to remain visually distinct.

Major transition selection is likewise song-relative: section novelty remains untouched in telemetry, while the Ballet layer selects a bounded set of the strongest boundaries for that particular song, stores the original novelty as `source_novelty`, and derives a visual transition strength/rank. `collapse-release` is reserved for the strongest relative boundaries; lesser selected boundaries use `plane-fold`. This prevents real songs from receiving no structural punctuation merely because their absolute section-distance values are lower than synthetic hard-transition fixtures.

## Local real-audio workflow

`tools/prepare_real_ballet.py` compiles analyzed outputs under `output/real/` into gitignored real scene plans and creates gitignored local audio links for browser playback. `tools/serve_ballet.py` is the canonical development server because it supports HTTP byte ranges, allowing deterministic timeline/section seeks to resume the actual source audio from the same timestamp. The browser song selector merges synthetic fixtures and locally prepared real tracks when the real-plan index exists.
