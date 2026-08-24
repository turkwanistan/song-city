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


## Continuous reactive persistent-system refinement

After human review, the persistent-system concept was retained but its motion/reactivity model was replaced. The rejected behavior was bar-snapped orbital parameters, telemetry-driven camera targeting, and event alignment that visibly repositioned planets.

Current rules:

- Director camera is independent of music telemetry: fixed target at the system origin, fixed distance through normal playback, and an extremely slow observational azimuth drift.
- Planet phase is driven by a deterministic integrated motion clock built from smoothed music energy/percussion, so speed can evolve without phase jumps or catch-up motion.
- Dense telemetry is smoothed into short/medium/long windows before visible geometry uses it.
- Section/motif identity remains deterministic but only biases orbital geometry slowly over roughly 8–14 seconds; it no longer dominates the visual state.
- energy continuously compresses/relaxes orbits and strengthens system glow;
- bass continuously strengthens the gravity well and swells/warms the central star;
- brightness and spectral openness shift the palette toward cooler luminous tones and increase orbital/planet light;
- stereo width opens the orbital planes and spatial breathing;
- percussion changes orbit articulation/speed gently and beat/onset events produce only coherent star-centered pulses;
- major structural events build tension by gradually compressing/aliging orbital planes and release through smooth expansion/corona/shock geometry, never planet teleportation.

Browser evidence on Bob Moses:

- transition continuity at `166.35s -> 166.45s`: Director camera distance `83.52 -> 83.52`; planet-1 `[-10.449,0.107,-4.584] -> [-10.473,0.137,-4.549]` (~0.05 world-unit movement); composite orbit scale `0.899 -> 0.900`.
- continuous musical contrast away from transitions: at `20s`, smoothed energy/bass/width drive a tight warm state (`color_drive ~0.081`, orbit scale `~0.835`); at `160s`, lower bass and wider stereo produce a more open/cool state (`color_drive ~0.588`, orbit scale `~0.922`).

The acceptance goal is perceptual: the viewer should be able to watch an ordinary 20–30 second passage and see the music continuously affecting the same understandable solar system even when no major structural event occurs.

## Multi-channel reactivity pass

Human review of the first persistent-system pass found that bass/star pulsing was the only clearly legible music response and the remaining planets read as a boring orbital screensaver. The current renderer therefore robust-normalizes each song's smoothed signals against its own p05/p95 range before visual mapping. Raw telemetry remains unchanged. This is especially important for dimensions such as brightness and spectral motion whose raw values are commonly far below bass/energy.

Current continuous visual roles are intentionally distinct:

- energy: system-wide orbital tightening, luminosity, motion rate;
- bass: secondary gravity/star-mass bias rather than the dominant pulse;
- brightness: color temperature, orbit eccentricity, atmospheres, magnetic/coronal arcs;
- stereo width: physical 3D orbital-plane spread and belt thickness;
- harmonicity: planet-to-planet resonance links and long coherent trails;
- spectral motion: orbital warp plus activated debris/comet streaks;
- percussiveness/onsets: debris activity and outward rhythm waves;
- pan: only a slow small system-plane bias, never camera shake.

The core continuity invariant remains: planet identities and orbital phase are persistent/integrated; music may deform the field but must not teleport bodies. Director camera remains independent of telemetry.
