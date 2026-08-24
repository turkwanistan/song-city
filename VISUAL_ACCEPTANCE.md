# Gravitational Ballet visual acceptance

## Current human-review target: persistent solar system

The first real-song review rejected the original renderer as visually incoherent: multiple motif systems, history curves, frequent camera movement, and many small reactions read as arbitrary glitching rather than a solar system shaped by music.

The active renderer therefore optimizes for **coherence and spectacle, not additional telemetry reactions**.

Core grammar:

- one deterministic star and a stable set of 4–6 planets persist for the entire song;
- body identity, radius hierarchy, base orbit, and phase are song-level properties and never respawn at section boundaries;
- section A/B/C labels are target configurations of the same system, not separate systems;
- returning labels return toward the same target configuration;
- configuration changes blend over several seconds instead of snapping;
- bar pressure only modestly compresses the existing orbital system;
- beats/onsets produce only subtle stellar pulse texture;
- major transitions are rare spectacle events: several seconds of orbital resonance/alignment followed by a controlled system-wide release, flare, and wave;
- Director camera uses a slow, nearly constant-distance orbit independent of section changes; only the final few percent of a song gets a restrained pullback;
- accumulated history spaghetti, per-section object replacement, and section-triggered zoom/camera cuts are removed.

## Deterministic preview matrix

Synthetic causal checks remain useful for regression, but they are no longer the aesthetic target:

- sparse: `?song=silence&t=1.0&paused=1&quality=accept&ui=0`
- buildup: `?song=gradual_buildup&t=7.2&paused=1&quality=accept&ui=0`
- anticipation: `?song=hard_transition&t=3.65&paused=1&quality=accept&ui=0`
- release: `?song=hard_transition&t=4.15&paused=1&quality=accept&ui=0`
- recurrence: `?song=abab&t=8.1&paused=1&quality=accept&ui=0`

The real-song review matrix is the primary aesthetic evidence. Five local tracks remain available through the local selector and Range-capable audio server.

## Persistent-system browser evidence

Playwright verified the new grammar on Bob Moses around the selected major transition at ~166.4 s:

- at 160.0 s: persistent IDs = `star, planet-1..planet-4`; Director camera distance ~79.22;
- at 167.5 s after the section/major transition: exactly the same persistent IDs; Director camera distance ~79.25;
- the transition changes orbital configuration and produces release state without replacing bodies or camera jumping;
- real MP3 playback continues to drive the visual clock after mid-song seeking.

The browser remains deterministic at an explicit song/time URL and exposes `window.__BALLET_STATE__` for acceptance/debugging.

## Automated gates retained

- full project test suite: PASS;
- Ballet synthetic causality: 7/7 PASS;
- five-track real-plan validation: PASS;
- visualizer build / JS syntax: PASS;
- telemetry schema `0.1`: unchanged.

These gates protect causal correctness. They do **not** substitute for human judgment of coherence, scale, spectacle, or music connection.

## Renderer-stack deviation

The approved plan preferred Vite + TypeScript + Three.js. Mediated npm package fetch succeeded, but the isolated project sandbox's read-only npm cache mount did not expose the new entries to offline installation. The implementation therefore remains a dependency-free Canvas 2D projected-3D renderer rather than bypassing MCP network isolation.

The scene-plan contract remains renderer-independent, so a future Three.js/WebGL renderer can replace Canvas without changing telemetry semantics.
