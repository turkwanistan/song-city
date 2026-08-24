# Gravitational Ballet Implementation Plan

## Purpose

Build **Gravitational Ballet** as a deterministic, visually striking, interactive music-world generator powered by the existing Song City telemetry pipeline.

The experience should feel like this:

> A song composes an entire miniature gravitational universe in advance. During playback, the viewer travels through that universe as orbital systems assemble, compress, split, align, collide, and return. By the end, the complete song exists as an explorable orbital sculpture.

This is not a generic audio-reactive particle visualizer. The music must shape the **form, behavior, spatial organization, transitions, recurrence, pacing, and final artifact** of the universe.

The implementation should be optimized for near-one-shot autonomous development through OptiPlex MCP. Human intervention should be limited to tasks that genuinely require human judgment or access: installing a dependency only if MCP cannot obtain it safely, providing local music files, viewing the result on the user's desktop browser, and giving aesthetic feedback.

---

## Source of truth and repository rules

Before implementation, read the canonical project files in this order:

1. `START_HERE.md`
2. `VISUALIZATION_HANDOFF.md`
3. `STATUS.md`
4. `TELEMETRY_SCHEMA.md`
5. `DESIGN.md`
6. `AI_CONTEXT_PROTOCOL.md`

Then inspect representative telemetry outputs, tests, retained acceptance evidence, current Git state, and current OptiPlex MCP preflight state as needed.

Repository state, tests, artifacts, Git history, and canonical docs override this plan if they conflict.

### Frozen telemetry contract

Schema `0.1` is frozen during visualization implementation.

Do **not** modify feature meanings, normalization, structural extraction, rhythm handling, or schema fields merely to make rendering easier.

If a visual requirement appears unsupported:

1. attempt to derive it from existing telemetry;
2. document the exact missing visual requirement;
3. demonstrate that the existing data cannot support it;
4. only then propose a schema revision separately.

The default expectation is that schema `0.1` is already sufficient.

---

# 1. Product definition

## Core metaphor

The whole song becomes a **precomposed gravitational choreography** rather than a live N-body simulation.

The universe knows the future of the song.

That permits:

- orbital planes aligning before major transitions;
- systems tightening across buildups;
- drops releasing stored visual tension;
- repeated sections returning as recognizable celestial arrangements;
- stereo motion pulling systems physically through space;
- sparse sections becoming huge, slow, deliberate compositions rather than empty scenes;
- camera choreography that anticipates upcoming events;
- a final pullback revealing the song as one coherent orbital sculpture.

The central rule is:

> **Musical structure determines gravitational structure. Musical evolution determines gravitational behavior.**

## Anti-definition

Do not build:

- planets that simply pulse with loudness;
- one particle per onset;
- a spectrum analyzer in space;
- a random solar-system generator with beat flashes;
- a literal unstable astrophysics sandbox;
- rainbow chroma visualizations;
- a generic star field with post-processing masking weak composition;
- bespoke per-song animation scripts;
- an asset-heavy 3D content pipeline.

---

# 2. Major architecture decision: directed orbital choreography

Do **not** use a general-purpose rigid-body or N-body physics engine for the core musical composition.

Instead, precompute deterministic analytical motion and transitions.

Possible derived parameters include:

- attractor position;
- orbital radius;
- orbital phase;
- eccentricity;
- inclination;
- precession;
- angular velocity;
- satellite count;
- ring morphology;
- orbital-plane alignment;
- perturbation envelopes;
- transition curves;
- pulse propagation;
- system split/merge states;
- anticipation state;
- camera cues.

The renderer may create the *appearance* of gravity while retaining direct artistic control.

### Why

This yields:

- deterministic results;
- instant seeking;
- stable screenshots;
- reproducible automated tests;
- no simulation divergence;
- full-song foreknowledge;
- easier recurrence;
- easier debugging;
- more dramatic directed transitions;
- much simpler vibecoded implementation.

Use visual plausibility rather than strict astrophysical correctness.

---

# 3. Repository shape

Keep the MVP in the existing `song-city-telemetry` repository unless implementation evidence later justifies a split.

Suggested structure:

```text
song-city-telemetry/
├── songcity_telemetry/          # existing telemetry implementation; preserve
├── tests/                       # existing tests; preserve
├── ballet/
│   ├── compiler.py
│   ├── mapping.py
│   ├── models.py
│   ├── anticipation.py
│   └── camera_plan.py
├── visualizer/
│   ├── package.json
│   ├── index.html
│   └── src/
│       ├── main.ts
│       ├── BalletScene.ts
│       ├── OrbitalSystem.ts
│       ├── BodyRenderer.ts
│       ├── Trails.ts
│       ├── GravityField.ts
│       ├── Atmosphere.ts
│       ├── CameraDirector.ts
│       ├── Interaction.ts
│       ├── AudioClock.ts
│       ├── DebugHud.ts
│       └── visual-config.ts
├── tools/
│   └── prepare_ballet.py
├── private_audio/               # gitignored local real songs
├── generated_ballet/            # selected derived artifacts
├── GRAVITATIONAL_BALLET.md
└── plan.md
```

Exact names can change if the existing repository layout suggests a cleaner integration.

---

# 4. Data-flow architecture

The browser should not perform music analysis and should not need to understand NPZ internals.

```text
Audio
  ↓
existing songcity_telemetry analyzer
  ↓
telemetry.json + frames.npz
  ↓
Python Ballet scene compiler
  ↓
scene-plan.json
  ↓
Three.js renderer + source audio
  ↓
Gravitational Ballet experience
```

This creates a clean separation:

- **telemetry layer:** what happened musically;
- **Ballet compiler:** what that music means visually;
- **renderer:** how the visual meaning is presented beautifully.

The scene-plan contract should be deterministic and independently testable.

---

# 5. Existing data sources and their roles

## `telemetry.json`

Primary structural input.

Use for:

- duration;
- BPM when reliable;
- global summaries;
- sections;
- recurring labels;
- section repeat similarity;
- bars;
- bar novelty;
- bar energy/trend;
- bar frequency balance;
- beats;
- beat strength and musical character.

## `frames.npz`

Primary smooth-animation input.

Use selectively for:

- energy curves;
- energy slope;
- stereo width;
- pan;
- harmonic/percussive balance;
- onset strength/events;
- spectral flux;
- chroma change;
- spectral movement;
- continuous interpolation between structural events.

Dense frame telemetry should normally be smoothed, gated, or converted to derived low-dimensional curves before rendering.

## `report.json`

Use primarily for:

- debugging;
- acceptance summaries;
- diagnostics;
- fixture comparisons;
- human-readable verification.

Do not make it a primary runtime rendering contract.

---

# 6. Hierarchical visual grammar

Use a small number of strong musical rules rather than mapping every telemetry field to a separate visual effect.

## Whole song → universe budget

Whole-song properties establish broad visual range and cinematographic allowance.

Potential uses:

- duration → overall choreography length and camera path budget;
- BPM, if reliable → baseline motion cadence;
- LRA → allowed dramatic visual range;
- mean frequency balance → broad morphological tendency;
- mean stereo width → broad spatial spread;
- integrated LUFS → mainly diagnostic, not a reward signal.

Do not make louder mastering produce a more spectacular universe.

## Section → gravitational system / orbital regime

Every recurring section identity creates a recurring visual system.

`A`, `B`, `C`, etc. become recognizable orbital families.

A system may define:

- attractor type;
- number and size of primary bodies;
- orbital-plane architecture;
- ring family;
- typical eccentricity;
- satellite morphology;
- body silhouette;
- gravity-field geometry;
- characteristic camera relationship.

When the same label returns, reuse the same base motif.

`similarity_to_first_same_label` controls how faithfully the returning section matches its first appearance.

Examples:

- similarity ~1.0 → unmistakable return, nearly identical architecture;
- moderate similarity → same family with altered radius, satellites, inclination, or deformation;
- never regenerate a completely unrelated scene for the same recurring identity.

## Bar → intra-system evolution

Bars are the primary unit of structural evolution inside a section.

Bar fields can control:

- orbit compression/expansion;
- angular velocity;
- eccentricity;
- plane alignment;
- active body count within a bounded motif;
- structural tension;
- ring density;
- orbit-path thickness;
- spatial spread;
- transition preparation.

## Beat → coherent impulse

Beats should actuate a consistent system rather than spawn arbitrary effects.

Examples:

- pulse travels around an orbit;
- ring briefly flexes;
- body receives a small angular kick;
- dust responds to a wavefront;
- trail intensity rises briefly.

A beat should reinforce existing form.

## Dense frame → continuous motion

Use dense telemetry to produce smooth movement and nuance.

Examples:

- stereo pan → active system center drifts laterally;
- stereo width → system spreads/contracts;
- energy → gravitational pressure;
- harmonic/percussive ratio → smooth vs articulated movement;
- flux/chroma change → local perturbation strength;
- onset envelope → transient pulse intensity.

---

# 7. Core morphology mappings

## Bass → mass

More low-frequency dominance should create:

- fewer but larger bodies;
- thicker orbital structures;
- heavier silhouettes;
- strong central attraction;
- broad slow apparent momentum;
- visually massive systems.

## Brightness / treble / air → fragility and fragmentation

More high-frequency dominance should create:

- smaller fragments;
- thinner structures;
- higher orbital layers;
- fine ring systems;
- intricate silhouettes;
- more delicate visual complexity.

The `sine_60hz` and `sine_8khz` fixtures should remain visibly different with color disabled.

## Harmonic ↔ percussive → continuous ↔ articulated

More harmonic:

- smooth ribbons;
- continuous orbital trails;
- graceful movement;
- long flowing surfaces.

More percussive:

- segmented paths;
- sharper angular changes;
- visible impulse propagation;
- jointed or articulated orbital grammar.

## Stereo width → physical spread

Narrow material should remain centrally coherent.

Wide stereo should separate bodies, orbital planes, or system components laterally.

## Pan → active gravity-center displacement

Pan should visibly pull the active composition left/right in world space rather than merely move the camera.

The `stereo_motion` fixture must remain compelling even with zero accepted beats, bars, and sections.

---

# 8. Energy as gravitational tension

Do not reduce energy to visual scale.

Treat it as **gravitational pressure**.

### Rising energy / positive trend

May cause:

- orbit radii to tighten;
- angular velocity to rise;
- orbital planes to align;
- attractors to approach;
- trails to concentrate;
- systems to compress;
- potential energy to visibly accumulate.

### Falling energy / negative trend

May cause:

- systems to relax;
- orbits to expand;
- bodies to separate;
- trails to lengthen;
- plane alignment to loosen.

The `gradual_buildup` fixture should preserve one recognizable system while progressively increasing visual tension.

---

# 9. Novelty as rare cosmic punctuation

Novelty controls the magnitude of structural transition.

### Low novelty

Subtle orbital evolution.

### Medium novelty

Possible events:

- plane rotation;
- satellite introduction;
- attractor migration;
- temporary split;
- ring reconfiguration.

### High novelty

Rare major events:

- gravitational slingshot;
- orbital inversion;
- collapse/release;
- giant eclipse;
- orbital-plane folding;
- major system split/merge;
- system passing through another system;
- dramatic ring opening.

The `hard_transition` fixture should trigger an unmistakable geometric/motion transition near its accepted boundary, not merely a lighting change.

---

# 10. Full-song foreknowledge and anticipation

One of the experience's signature advantages is offline knowledge of the entire track.

The compiler should derive visualization-specific forward-looking values such as:

- `next_major_transition_time`;
- `time_to_transition`;
- `future_energy_delta`;
- `future_width_delta`;
- `future_pressure`;
- `transition_direction`;
- `anticipation_strength`;
- `camera_transition_cue`.

These are derived Ballet-plan values, not telemetry-schema changes.

Example behavior for a large future transition:

- several bars before: orbital planes begin subtly converging;
- closer: paths tighten and bodies align;
- just before: camera moves into a revealing position;
- transition: stored motion releases dramatically.

The visualizer should be capable of **foreshadowing**, not only reacting.

---

# 11. `scene-plan.json` contract

Create a deterministic visualization-specific scene plan.

Suggested conceptual structure:

```text
metadata
  source_sha256
  telemetry_schema_version
  ballet_plan_version
  duration
  seed

global
  morphology
  spatial_scale
  dynamic_range
  density_budget
  camera_intensity

motifs
  A
    bodies
    orbital_planes
    morphology
    recurrence_rules
  B
  C

sections
  index
  start
  end
  motif_id
  repeat_similarity
  transition_in
  transition_out

bars
  index
  start
  end
  pressure
  tension
  orbit_scale
  angular_velocity
  spatial_spread
  articulation

curves
  energy
  width
  pan
  harmonicity
  spectral_motion

events
  beats
  onsets
  major_novelty
  transition_events

camera
  shots
  targets
  anticipation_cues
  transitions
```

Same telemetry + same Ballet version + same seed must produce byte-stable or semantically deterministic scene-plan output where practical.

---

# 12. Rendering technology

Prefer:

- TypeScript;
- Vite;
- vanilla Three.js;
- browser WebGL;
- minimal dependency surface.

Do not introduce React unless a clear UI requirement justifies it.

Do not use Unity, Blender, or a heavyweight game engine for MVP.

The OptiPlex serves/builds the app; the user's desktop browser performs high-quality rendering.

Playwright acceptance should use a deterministic reduced-quality mode where needed.

Possible rendering layers:

1. celestial bodies;
2. orbital rings/arcs;
3. persistent luminous trails;
4. instanced dust/stars;
5. gravity-field membranes or ribbons;
6. lighting and controlled bloom;
7. transition geometry/effects;
8. procedural atmospheric background;
9. cinematic camera system.

---

# 13. Art direction: Cosmic Cathedral

Start from one opinionated visual language rather than many themes.

Target qualities:

- enormous dark celestial masses;
- razor-thin luminous orbital inscriptions;
- restrained color;
- partially transparent rings;
- particle fields primarily for depth and movement cues;
- dramatic silhouettes;
- huge differences in scale;
- impossible but coherent orbital geometry;
- darkness used intentionally;
- musical events providing much of the visible illumination.

The scene should remain interesting in grayscale.

Color is secondary to geometry, spatial composition, and motion.

Avoid the look of a conventional realistic solar system.

---

# 14. Final artifact: orbital sculpture

Playback history should create a persistent or partially persistent visual record.

At the end of the track:

1. active motion resolves;
2. the director camera retreats;
3. accumulated orbital trajectories reveal the entire song as a 3D object;
4. the UI offers an `Explore` mode;
5. the user can orbit/fly around the completed sculpture.

Every song should produce a recognizably different final artifact.

This final sculpture is important for:

- memorability;
- screenshots;
- comparison between tracks;
- sharing;
- making the experience feel like a generative object rather than a disposable visualizer.

---

# 15. Interaction model

Do not build conventional gameplay for MVP.

Implement three modes.

## Director

Default cinematic playback.

- authored camera path/cues;
- user may lightly look around if practical;
- camera anticipates important musical events;
- guarantees strong default presentation.

## Follow

User selects a celestial target.

Possible targets:

- primary body;
- current motif center;
- gravity pulse;
- wide orbital view.

## Explore

Manual viewing, especially after playback.

Allow:

- orbit/fly inspection;
- reset director;
- timeline scrubbing;
- section navigation;
- hide/show UI;
- optional quality control.

Provide a structural timeline where recurring section labels are visible and clickable.

---

# 16. Development/debug UI

The production UI should remain minimal.

The development build should expose enough state to make AI-guided visual iteration efficient.

Useful debug fields:

```text
song
time
section
motif_id
repeat_similarity
bar
energy
pressure
stereo_width
pan
harmonicity
orbit_radius
body_count
transition_type
anticipation_strength
camera_mode
```

Provide bounded live tuning controls for visual parameters such as:

- bloom;
- exposure;
- trail lifetime;
- trail width;
- dust density;
- body scale;
- camera distance;
- camera smoothing;
- transition intensity;
- orbital glow;
- depth cues.

Controls must have sane defaults and should map to a centralized visual configuration.

---

# 17. Autonomous visual-improvement loop

Visual quality is a core requirement, not a final polish task.

After basic correctness is achieved, every major visual phase should use this loop:

```text
build
  ↓
serve through managed MCP service
  ↓
open via Playwright
  ↓
seek deterministic timestamps
  ↓
capture screenshots
  ↓
critique visual composition
  ↓
identify weakest visual dimension
  ↓
change a small related set of rules/parameters
  ↓
rebuild/retest
  ↓
capture comparison screenshots
  ↓
repeat
```

Reference screenshots should cover:

- sparse state;
- dense state;
- buildup;
- major transition;
- recurring section;
- stereo movement;
- final orbital sculpture.

Do not stop visual iteration merely because rendering functions correctly.

---

# 18. Visual quality rubric

For every serious visual iteration, assess:

## Composition

Does the image look intentionally composed rather than randomly populated?

## Depth

Is the scene unmistakably three-dimensional?

## Scale

Does at least part of the scene feel enormous?

## Legibility

Can the viewer identify the dominant gravitational structure?

## Musical differentiation

Do different tracks/fixtures create materially different geometry and behavior?

## Originality

Does it look like a **gravitational universe composed by music** rather than particles orbiting a sphere?

## Restraint

Are particles, bloom, lighting, and color supporting structure rather than hiding weak geometry?

Any result resembling a generic space music visualizer should fail aesthetic acceptance.

---

# 19. Fixture-driven visual acceptance

Use the existing synthetic acceptance fixtures before asking for real music.

## `abab`

Expected:

- A → B → A → B is visibly recoverable;
- A's second appearance reuses recognizable A architecture;
- B's second appearance reuses recognizable B architecture;
- recurrence should be visible without reading the debug HUD.

## `gradual_buildup`

Expected:

- one stable motif identity;
- progressively tightening/accelerating/aligned system;
- clear accumulation of gravitational tension;
- no fake structural section changes.

## `hard_transition`

Expected:

- unmistakable structural transition at the accepted boundary;
- geometry and motion change significantly;
- lighting-only change is insufficient.

## `stereo_motion`

Expected:

- meaningful spatial motion/spread;
- remains visually valid with no accepted beats, bars, or sections;
- proves dense stereo telemetry can sustain the experience independently.

## `silence`

Expected:

- nearly still, sparse, quiet composition;
- no fabricated spectacle.

## `sine_60hz` vs `sine_8khz`

Expected:

- radically different morphology even in grayscale;
- low frequency feels massive/heavy;
- high frequency feels delicate/fragmented/elevated.

## `click_120`

Expected:

- coherent recurring impulse behavior;
- not one independent object spawn per click.

## `accented_4_4`

Expected:

- stronger rhythmic articulation while retaining coherent system identity.

---

# 20. Real-song validation

Synthetic fixtures validate causal mappings, but real music is required before deep final polish.

Create and gitignore a local directory such as:

```text
private_audio/
```

Human supplies approximately five legally available local audio files covering materially different musical shapes:

1. sparse / ambient;
2. bass-heavy rhythmic;
3. bright / dense / chaotic;
4. strong recurring pop/rock structure;
5. obvious buildup → payoff/drop.

The agent should analyze them through the existing telemetry pipeline and generate Ballet scene plans.

Inspect real-song failures first in the Ballet mapping layer.

Examples:

- all mastered tracks look similar;
- structure creates too many/few motifs;
- quiet music becomes visually empty;
- bass dominance overwhelms morphology;
- camera loses important events;
- recurrence is not recognizable.

Do not immediately alter telemetry extraction to fix visual-design problems.

---

# 21. Human intervention policy

The project should be built near one-shot.

Human intervention is appropriate only when needed.

## Dependency intervention

First use existing OptiPlex caches and mediated package-fetch capabilities.

Ask the human to install something only if the required dependency genuinely cannot be obtained through the existing safe MCP environment.

Prefer eliminating the dependency over requiring manual installation when practical.

## Real audio

Ask the human to place local songs in the documented gitignored folder.

Do not download copyrighted tracks autonomously.

## Visual review

Autonomously reach a strong visual state before asking for subjective feedback.

When human review is needed, provide:

- one local URL;
- specific tracks/fixtures to watch;
- specific timestamps or sections if useful;
- a concise feedback rubric.

Useful feedback dimensions:

```text
WOW / 10
music connection / 10
scale / 10
camera / 10
transition quality / 10
favorite moment
weakest moment
freeform comment
```

## Feedback translation

Treat aesthetic feedback as a design symptom, not a literal parameter instruction.

Example:

"doesn't feel huge" should trigger investigation of:

- focal length;
- camera distance;
- relative scale hierarchy;
- foreground reference objects;
- motion parallax;
- trail scale;
- occlusion;
- eclipse framing.

Do not blindly multiply object scale.

---

# 22. Development stages

## Stage 0 — Establish implementation contract

Actions:

- read canonical repo docs once;
- run current `project_preflight`;
- inspect Git status;
- run existing project tests;
- document Gravitational Ballet architecture and mappings;
- confirm telemetry schema remains frozen;
- identify available MCP/package/browser capabilities;
- record any environment constraints.

Exit gate:

- clean understanding of current repo and environment;
- no telemetry behavior changed;
- existing tests pass before visual work begins.

## Stage 1 — Build deterministic scene-plan compiler

Implement Python conversion:

```text
telemetry.json + frames.npz → scene-plan.json
```

Responsibilities:

- deterministic seed;
- motif generation;
- recurring motif reuse;
- section transitions;
- bar pressure/tension;
- dense derived curves;
- beat/onset event schedule;
- anticipation calculations;
- camera cues;
- scene-plan validation/versioning.

Add focused tests.

Exit gate:

- same fixture produces deterministic plan;
- ABAB recurrence exists numerically;
- no-beat/no-section input still compiles;
- scene plan contains no browser-specific logic.

## Stage 2 — Graybox renderer

Build minimal Three.js/Vite TypeScript renderer.

Implement only enough to prove:

- scene-plan loading;
- celestial bodies;
- analytical orbits;
- time synchronization;
- camera;
- seek;
- pause/play;
- basic trails/rings;
- deterministic debug query parameters.

Exit gate:

- time → correct deterministic orbital state;
- seeking reconstructs the same scene;
- no console errors;
- Playwright can load and capture the scene.

## Stage 3 — Musical causality gate

Implement core mappings:

- section identity;
- repeat similarity;
- bar energy/trend;
- bass/brightness;
- harmonic/percussive;
- stereo width/pan;
- novelty;
- beats/onsets.

Run synthetic fixture matrix.

Exit gate:

- ABAB recurrence is visually recognizable;
- buildup accumulates tension;
- hard transition changes structure;
- stereo-motion works without structural rhythm objects;
- silence remains quiet;
- bass vs treble differ geometrically with color off.

If this gate fails, redesign mappings before adding expensive visual polish.

## Stage 4 — Structural cinematography

Use full-song scene-plan knowledge to implement camera direction.

Possible shot grammar:

- establishing;
- orbit follow;
- approach;
- anticipation alignment;
- close pass;
- transition reveal;
- pullback;
- repeat callback;
- final sculpture reveal.

Exit gate:

- major musical changes are framed clearly;
- camera does not twitch with frame telemetry;
- recurring motifs can be visually compared;
- seeking restores sensible camera state.

## Stage 5 — First serious beauty pass

Progressively add:

### Pass A

- improved body materials;
- lighting;
- exposure;
- orbital inscriptions;
- stars/background.

### Pass B

- high-quality trails;
- stronger depth cues;
- restrained bloom;
- eclipse silhouettes.

### Pass C

- dust/particulate depth;
- gravity-field visualization;
- stronger transition effects.

### Pass D

- impossible orbital architecture;
- stronger scale hierarchy;
- distinctive silhouettes;
- compositional refinement.

Do not add all visual systems simultaneously.

After every pass, use deterministic screenshot review.

## Stage 6 — Automated aesthetic iteration

Create deterministic URL/query controls similar to:

```text
?song=abab&t=3.9&paused=1&debug=1
?song=abab&t=8.1&paused=1&debug=1
?song=buildup&t=7.2&paused=1
?song=transition&t=4.05&paused=1
?song=stereo&t=5.0&paused=1
```

Exact API can differ.

Use Playwright to capture a stable screenshot matrix.

For each cycle:

1. inspect screenshots;
2. score visual rubric;
3. identify the weakest dimension;
4. modify a small group of related parameters or grammar rules;
5. rerun tests/build;
6. recapture screenshots;
7. compare;
8. keep improvements and revert regressions;
9. repeat until major obvious defects are exhausted.

Do not ask the user for feedback yet unless visual judgment cannot progress autonomously.

## Stage 7 — Real music

Ask human for local songs only after fixture-driven behavior and first beauty pass are solid.

Then:

- analyze tracks;
- compile plans;
- expose them in a local song browser;
- inspect telemetry summaries;
- inspect deterministic screenshots;
- identify cross-song mapping failures;
- tune Ballet mappings;
- rerun fixture acceptance to ensure synthetic guarantees remain intact.

## Stage 8 — Human visual review

Provide one local preview URL.

Ask user to evaluate several representative tracks.

Focus feedback on:

- wow factor;
- music causality;
- sense of scale;
- camera quality;
- transition impact;
- strongest/weakest moments.

Avoid requiring the user to diagnose implementation details.

## Stage 9 — Feedback-driven autonomous iteration

Translate feedback into visual hypotheses.

Iterate through MCP browser screenshots and browser testing again.

Re-request human review only after meaningful improvements.

## Stage 10 — Interaction pass

Add/refine:

- Director mode;
- Follow mode;
- Explore mode;
- body selection;
- structural timeline;
- section seek;
- reset director;
- UI hiding;
- quality options.

Do not allow interaction features to compromise the default cinematic experience.

## Stage 11 — Performance/fallback modes

Support at least:

### Acceptance mode

- deterministic;
- reduced-cost rendering;
- suitable for Playwright/MCP.

### Desktop High

- normal intended experience.

### Optional Ultra

- higher trail, particle, post-processing, and resolution budgets for a powerful desktop GPU.

The OptiPlex itself does not need to render Ultra; it only needs to build/serve the project.

---

# 23. Objective acceptance criteria

## Repository / engineering

- telemetry schema `0.1` unchanged;
- existing telemetry tests pass;
- new Ballet tests pass;
- scene-plan compiler deterministic;
- browser builds successfully;
- browser runs without console errors;
- source audio and visual clock stay synchronized;
- seek/pause/resume work;
- no-beat/no-section inputs remain valid;
- package/dependency footprint stays small and justified.

## Musical causality

### ABAB

- recurring A/B motifs are visibly recognizable;
- repeat similarity affects mutation but preserves family identity.

### Buildup

- one motif becomes progressively more tense without fake section changes.

### Hard transition

- structural event produces a large structural visual change at the accepted boundary.

### Stereo

- stereo-motion creates meaningful spatial trajectory/spread even without beats/bars/sections.

### Bass vs treble

- morphology differs with color disabled.

### Silence

- minimal motion and activity.

### Rhythm

- click/accent fixtures actuate coherent orbital mechanisms.

## Visual quality

- at least one scene convincingly communicates enormous scale;
- at least one transition feels spectacular;
- screenshots from different fixtures differ materially in structure, not only palette/intensity;
- the dominant system remains visually legible;
- the experience should not resemble a generic particles-around-a-sphere demo;
- final orbital sculptures should differ between songs;
- visual quality should survive restrained/grayscale styling.

## Interaction

- user can play/pause/seek;
- user can navigate sections;
- user can select/follow a body or system target;
- user can explore the final artifact;
- director mode remains a strong no-input experience.

---

# 24. Visual iteration stop condition

Do not stop merely because:

- tests pass;
- renderer loads;
- animations respond to music;
- screenshots are technically correct.

Visual iteration may stop when:

1. fixture screenshots pass the composition/depth/scale/legibility/originality rubric;
2. different fixture classes look structurally distinct;
3. at least one buildup and one transition have a strong visual payoff;
4. the camera consistently frames important moments;
5. no obvious generic-audio-visualizer failure dominates the scene;
6. automated iteration reaches diminishing returns;
7. further progress requires subjective human preference rather than obvious defect correction.

At that point ask for human aesthetic review.

---

# 25. OptiPlex MCP implementation strategy

Use existing mediated capabilities intentionally.

## Before work

Use `project_preflight` and Git status to verify:

- repository access;
- ownership;
- Git tracking;
- package/tool availability;
- managed services;
- Playwright connection;
- free disk;
- network policy.

## Testing

Prefer `project_check` for normal test/build/lint/typecheck paths where supported.

Use bounded `run_command` only when the project-native tool surface does not cover the task.

## Dependencies

Prefer:

1. existing local/offline cache;
2. mediated package-fetch capability if available;
3. minimal manual user install only as last resort.

Avoid dependency sprawl.

## Long-running work

Use managed jobs for bounded longer tasks such as:

- batch song analysis;
- scene-plan generation;
- screenshot batch preparation;
- noninteractive validation.

## Preview server

Use a managed service for Vite/preview hosting.

Do not leave unmanaged background processes running.

## Browser validation

Use Playwright browser tools for:

- navigation;
- snapshots;
- deterministic query-state loading;
- clicks;
- seek/control verification;
- viewport testing;
- screenshots;
- visual acceptance loops.

## Git

Create meaningful recovery checkpoints during autonomous development.

Suggested commit sequence:

1. `plan gravitational ballet implementation`
2. `add deterministic ballet scene-plan compiler`
3. `add graybox orbital renderer`
4. `implement musical mapping acceptance`
5. `add structural cinematic camera`
6. `add visual foundation and screenshot harness`
7. `refine ballet visual language`
8. `validate real-song workflow`
9. `add interaction and final polish`

Exact messages can differ.

Do not ask for user permission between ordinary safe checkpoints.

Do not push unless appropriate under the current user instruction / orchestration context.

---

# 26. One-shot autonomy policy

The implementation agent should follow this operating loop:

```text
PLAN
  ↓
IMPLEMENT
  ↓
TEST
  ↓
BROWSER ACCEPTANCE
  ↓
VISUAL CRITIQUE
  ↓
IMPROVE
  ↓
RETEST
  ↓
NEXT STAGE
```

Prefer:

- reuse over new abstractions;
- deletion/simplification over accumulating dead experiments;
- small dependencies;
- deterministic derived artifacts;
- clear state written into repo docs;
- objective tests before subjective polish;
- autonomous resolution of ordinary implementation issues.

Do not stop for minor uncertainty if repository evidence can resolve it.

Do not ask the user questions already answered by repository state.

Only stop for human input when:

- copyrighted/local music files are needed;
- a host-level dependency is genuinely inaccessible through MCP;
- visual improvements have reached the point where subjective preference is the real blocker;
- an action would exceed the MCP safety model or require credentials/approval unavailable to the agent.

---

# 27. Definition of MVP success

Version 1 is successful if a user can open a local browser, choose several materially different songs, and observe that:

- one becomes a massive slow orbital system;
- another becomes a delicate fragmented system;
- recurring sections return as recognizable celestial arrangements;
- buildups visibly wind gravitational tension tighter;
- major musical changes produce dramatic structural release/reorganization;
- stereo movement physically redistributes the composition through space;
- seeking reconstructs the exact universe immediately;
- the user can follow a body and later explore the completed object;
- the camera appears to know important moments are approaching;
- every track leaves behind a distinct final orbital sculpture.

At this point Gravitational Ballet should feel less like a visualizer and more like a **deterministic procedural music-world generator** whose compiler frontend is the existing Song City telemetry system.
