# Gravitational Ballet

## Implementation contract

Gravitational Ballet is the visualization layer built on frozen Song City telemetry schema `0.1`.

Data flow:

`telemetry.json + frames.npz -> deterministic Python Ballet compiler -> scene-plan.json -> TypeScript/Vite/Three.js renderer`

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
