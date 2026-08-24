# Gravitational Ballet visual acceptance

## Deterministic preview matrix

Use the managed visualizer service with these representative states:

- sparse: `?song=silence&t=1.0&paused=1&quality=accept&ui=0`
- dense/high-frequency: `?song=sine_8khz&t=1.0&paused=1&quality=accept&ui=0&grayscale=1`
- bass morphology: `?song=sine_60hz&t=1.0&paused=1&quality=accept&ui=0&grayscale=1`
- buildup: `?song=gradual_buildup&t=7.2&paused=1&quality=accept&ui=0`
- anticipation: `?song=hard_transition&t=3.65&paused=1&quality=accept&ui=0`
- release: `?song=hard_transition&t=4.15&paused=1&quality=accept&ui=0`
- recurring section: `?song=abab&t=8.1&paused=1&quality=accept&ui=0`
- stereo-only: `?song=stereo_motion&t=5.0&paused=1&quality=accept&ui=0`
- final sculpture: `?song=abab&t=16.0&paused=1&quality=accept&ui=0`

Playwright acceptance has exercised this matrix at 1440x900. Browser boot, fixture loading, timeline state, playback-to-end, section navigation UI, and Director→Follow mode operate without console errors after the Stage 2 fixes.

## Current visual grammar

The renderer is deterministic and analytical:

- dark primary masses establish silhouette and eclipse scale;
- orbital inscriptions and cathedral ribs establish gravitational architecture;
- analytically reconstructed trails provide history without stateful simulation;
- bass-heavy motifs favor monoliths and few massive bodies;
- high-frequency motifs favor filigree, more bodies, and more rings;
- pressure compresses orbit radius and aligns planes during buildups;
- future section novelty creates pre-boundary alignment/camera anticipation;
- transition release expands the next system and emits structural wave geometry;
- returning labels reuse exactly the same motif family;
- stereo pan moves the actual gravity center while stereo width changes spread;
- the final camera reveals accumulated section-history curves as an orbital sculpture.

## Renderer-stack deviation

The approved plan preferred Vite + TypeScript + Three.js. Mediated `package_fetch` successfully fetched exact npm packages on the host, but the isolated project sandbox's read-only `/opt/mcp-cache/npm` mount did not expose the newly fetched package entries, so `npm install --offline` could not resolve them.

The implementation therefore uses a dependency-free browser Canvas 2D projected-3D renderer as a deliberate fallback rather than bypassing MCP network isolation or requesting premature host intervention. The scene-plan/compiler architecture is renderer-independent, so a future Three.js frontend can consume the same contract without telemetry or compiler changes.
