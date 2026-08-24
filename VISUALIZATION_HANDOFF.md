# Song City Visualization Design Handoff

## Mission

Design the visualization/gameplay-facing mapping for **Song City** using the already accepted musical telemetry pipeline.

Do **not** redesign the telemetry extractor as a first step. The data layer is intentionally frozen at schema `0.1` so the visualization can be designed against a stable contract.

The goal of this phase is to answer:

> How should a song become a coherent, legible, impressive procedural city whose visual changes feel causally tied to the music rather than like a generic audio visualizer?

This is a design handoff, not an instruction to immediately implement rendering.

## Source-of-truth rule

Do not rely on remembered chat details for exact project state.

For exact facts, use repository state in this priority order:

1. `STATUS.md` — current accepted state, capabilities, limitations, next step.
2. `TELEMETRY_SCHEMA.md` — exact schema `0.1` feature meanings, units, ranges, and structural objects.
3. `DESIGN.md` — architecture and frozen backend decisions.
4. `artifacts/acceptance/acceptance.json` — machine-readable acceptance evidence.
5. `artifacts/acceptance/golden_summaries.json` — representative output summaries.
6. `artifacts/backend_benchmark/librosa.json` — optional backend benchmark evidence.
7. Git history/diff — chronology and rationale checkpoints.

If chat history, memory, a summary, or this handoff conflicts with those sources, the repository wins.

## What is already solved

The accepted pipeline is:

`audio -> decode -> canonical PCM -> ~50 Hz frame features -> beats -> inferred bars -> recurring abstract sections -> telemetry`

Production capabilities include:

### Whole-song

- duration
- BPM when rhythm confidence is sufficient
- true FFmpeg EBU R128 integrated LUFS
- loudness range (LRA)
- mean RMS / dB RMS
- global spectral balance
- global stereo width
- source/codec/channel metadata and SHA-256

### Dense timeline (~50 Hz)

- RMS, dB RMS, peak amplitude
- normalized energy and energy slope
- six spectral bands: bass, low-mid, mid, upper-mid, treble, air
- 64-bin log-mel fingerprint
- spectral centroid, bandwidth, rolloff, flatness, spectral flux
- onset strength and onset events
- 12-bin chroma and chroma change
- harmonic energy / ratio
- percussive energy / ratio
- left/right RMS
- pan
- mid/side energy
- stereo width

### Beat objects

Each accepted beat can provide:

- timestamp and interval
- local strength
- energy
- bass
- percussiveness
- brightness
- dominant chroma when meaningful

### Bar objects

Bars are intended to be the primary visual structural unit. Each inferred 4-beat bar can provide:

- start/end and beat references
- average and peak energy
- dB RMS
- bass / mid / treble balance
- brightness
- percussiveness
- onset density
- dominant chroma
- stereo width
- energy trend
- novelty versus the previous bar

### Section objects

Sections are intentionally abstract rather than semantic verse/chorus claims. They provide:

- section boundaries
- recurring labels such as `A`, `B`, `A`, `B`
- novelty
- similarity to the first same-label section
- average energy, bass, brightness, percussiveness, stereo width, dominant chroma

## Evidence worth designing around

The telemetry is not hypothetical. Synthetic acceptance currently demonstrates:

- 60 Hz maps overwhelmingly to bass (`0.999984`)
- 8 kHz maps overwhelmingly to air (`0.999936`)
- steady tones do not invent BPM because of the robust beat-confidence gate
- a 120 BPM click fixture resolves to 120 BPM
- widening stereo is measurably distinct from mono
- gradual buildup produces strong energy variation while a steady tone remains visually stable
- a synthetic `A-B-A-B` song is recovered exactly as `A-B-A-B`
- section-boundary maximum error is ~46 ms on that fixture
- repeated-section similarity is ~0.9999
- true LUFS/LRA are available through FFmpeg

All A–E acceptance gates pass. See `STATUS.md` and acceptance artifacts for current exact metrics.

## Important design implications

These are promising mappings, not requirements:

- **bar energy / energy trend** -> building scale, density, vertical growth, skyline momentum
- **bass vs brightness / upper spectrum** -> mass, foundation, elevation, materials, emissive detail
- **section identity / recurrence** -> districts, neighborhoods, repeated architectural language
- **bar novelty / spectral flux / chroma change** -> transitions, intersections, gates, topology shifts
- **percussiveness / onset density** -> traffic, particles, pulses, mechanical activity, event density
- **stereo width / pan** -> street width, lateral placement, skyline spread, camera/world asymmetry
- **LUFS / LRA** -> macro intensity and dramatic dynamic range rather than per-frame twitch
- **chroma** -> palette/material family if used carefully and consistently
- **mel spectrum** -> high-dimensional texture/material state when a lower-dimensional feature is insufficient

The design should favor hierarchical causality: whole-song -> section -> bar -> beat/frame. Avoid mapping every signal directly to an independent visual parameter, which risks noisy or unreadable output.

## Design constraints

1. **Music causality must be legible.** A viewer should be able to feel why the city changed.
2. **Use hierarchy.** Slow structural signals should govern large-scale form; fast signals should govern local motion/details.
3. **Avoid twitchiness.** Dense ~50 Hz telemetry exists for animation, but should usually be smoothed, gated, or subordinated to beats/bars.
4. **Preserve recurrence.** Repeated section labels should create recognizable recurring visual language, not wholly new random districts.
5. **Preserve determinism where practical.** The same song + visualization seed/config should reproduce the same city.
6. **Do not overclaim musical semantics.** Sections are `A/B/C`; bars are inferred 4/4 units. Do not silently rename them verse/chorus/downbeat without new evidence.
7. **Schema `0.1` is frozen.** If the visualization truly needs missing information, identify the requirement separately; do not casually redefine existing fields.
8. **No external API dependency should be required for the core visualizer.**
9. **Prefer a small visual grammar with strong interactions over one bespoke effect per telemetry field.**
10. **Design first, implementation second.** Produce and critique the mapping system before building the renderer.

## Questions the design phase should answer

- What is the player's/viewer's spatial metaphor: road through a city, fly-through, growing city, fixed camera, exploration, or something else?
- What does one bar physically correspond to?
- How do sections become districts while preserving repeated identities?
- Which signals control geometry, materials, lighting, motion, atmosphere, camera, and population/activity?
- Which mappings are absolute, relative-to-song, or normalized locally?
- How are calm songs kept visually interesting without fabricating events?
- How are dense/loud songs prevented from becoming visual noise?
- How do transitions create anticipation and payoff?
- What makes two songs create obviously different cities?
- What makes repeated listens to the same song recognizable and deterministic?
- Which 3–5 visual rules provide most of the perceived musical intelligence?
- What minimal prototype can falsify bad mappings quickly before committing to a game/graphics stack?

## Requested design-agent deliverable

Before implementation, produce:

1. **One recommended core visualization concept** in plain language.
2. **A hierarchical mapping table** from song/section/bar/beat/frame signals to city systems.
3. **A compact visual grammar**: geometry, materials, lighting, motion, atmosphere, camera.
4. **Rules for smoothing, normalization, recurrence, randomness, and determinism.**
5. **Three representative song archetypes** and how the same grammar behaves differently for each.
6. **Failure modes**: mappings likely to look generic, noisy, arbitrary, or misleading.
7. **A minimal prototype plan** designed to validate the visual grammar before building full gameplay.
8. **Only then**, recommendations for rendering/game technology if needed.

Prefer a coherent opinionated design over a catalog of unrelated ideas.

## Memory / context protocol for the design AI

ChatGPT memory should be treated as a convenience layer, not a database.

### Safe to carry as durable memory

- Project name: Song City.
- Core goal: deterministic musical telemetry drives a procedural city visualization/game concept.
- The telemetry layer is accepted and schema `0.1` is frozen during visualization design.
- Bars are the intended primary visual structural unit; sections are abstract recurring identities.
- Design preference: music-to-visual causality should be legible, hierarchical, coherent, and impressive to non-specialists.
- Repository state and handoff docs override remembered conversation details.

### Always re-read instead of relying on memory

- exact field names, units, shapes, ranges, normalization semantics
- commit hashes
- exact benchmark/test counts or measured values
- current backend availability
- accepted limitations
- current next step
- sample telemetry payloads
- any decision that may have changed since the previous session

### Do not promote to durable memory

- temporary implementation experiments
- rejected visualization ideas
- one-off benchmark timings unless they become an explicit project decision
- stale environment failures that have since been fixed
- speculative mappings that have not been accepted

When a material decision is accepted, write it into the appropriate repository document before depending on it in a later session.
