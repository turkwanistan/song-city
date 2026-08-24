# AI Context and Memory Protocol

Purpose: keep future Song City AI sessions accurate, compact, and resistant to stale chat memory.

## Research basis

Applied from current OpenAI guidance reviewed on 2026-08-24:

- ChatGPT Memory is useful for durable preferences and continuity, but chat history does not retain every detail.
- Exact or always-needed information should not depend on incidental conversational recall.
- ChatGPT Projects keep related files, chats, and project instructions together.
- Project-only memory can isolate a long-running project from unrelated memories/chats.
- Project instructions are the appropriate place for explicit project-specific behavioral guidance.

This repo therefore treats ChatGPT memory as a convenience layer and repository files as the durable project record.

## Four-layer context model

### 1. Project instructions — behavior, not project database

Keep instructions short and stable. They should say **how** the AI should work, not duplicate the schema or current status.

Recommended ChatGPT Project instructions:

> You are working on Song City. Treat repository state, tests, Git history, STATUS.md, schema docs, handoff docs, hashes, and retained artifacts as authoritative over chat history or remembered details. Start with START_HERE.md and follow its read order. Verify exact fields/metrics from source files instead of recalling them. Keep accepted decisions in repository docs. Prefer concise, coherent, evidence-backed design. During the visualization phase, do not modify frozen telemetry schema 0.1 unless a demonstrated visualization requirement cannot be met by the current contract.

If using a dedicated ChatGPT Project for Song City, prefer **project-only memory** when available so unrelated personal/project context does not leak into design decisions.

### 2. Durable memory — small set of stable truths

Appropriate durable context:

- Project: Song City.
- Goal: turn deterministic musical telemetry into a procedural city visualization/game concept.
- Telemetry schema `0.1` is accepted/frozen during the visualization-design phase.
- Bars are the intended primary visual structural unit.
- Sections are abstract recurring identities, not semantic verse/chorus labels.
- Desired visual quality: legible music causality, hierarchy, coherence, determinism where practical, impressive output understandable to non-specialists.
- Repository sources of truth override remembered conversation details.

Do not expand this list merely because information is interesting.

### 3. Authoritative working state — always files

These facts are too exact, volatile, or important to entrust to memory:

- current phase and next step
- exact schema fields, shapes, units, and normalization
- commit hashes and Git cleanliness
- test counts and acceptance gates
- backend/tool availability
- benchmark results
- fixture hashes and payload hashes
- known limitations
- accepted/rejected implementation decisions
- sample outputs

Read them from `STATUS.md`, `TELEMETRY_SCHEMA.md`, `DESIGN.md`, artifacts, tests, and Git.

### 4. Ephemeral exploration — chats/working notes

Brainstorms, candidate mappings, experiments, and rejected ideas may stay in conversation while being explored. They must not silently become project truth.

Promote an idea into durable project context only after it is accepted. Record accepted visualization decisions in repository docs before a new session depends on them.

## Fresh-session protocol

A new AI session should:

1. Read `START_HERE.md`.
2. Read only the canonical files it points to for the current phase.
3. Inspect Git status/log if implementation state matters.
4. Inspect retained artifacts when making evidence-dependent claims.
5. State or resolve contradictions from files before proceeding.
6. Do not repeatedly reread large evidence artifacts after their relevant facts have been captured in `STATUS.md` or the active handoff.
7. At the end of material work, update the appropriate canonical doc and commit it.

This minimizes context use without sacrificing correctness.

## Conflict resolution

If two sources disagree, use this order:

1. current executable/tested repository behavior
2. current tests and generated artifacts
3. Git history/current commit
4. `STATUS.md`
5. contract/design docs
6. handoff summary
7. ChatGPT project/chat memory
8. free-form recollection from prior conversations

A stale canonical document should be fixed when discovered rather than worked around in chat.

## Anti-patterns

Avoid:

- copying the entire schema into project instructions or saved memory
- storing changing benchmark numbers as durable memory
- assuming a prior chat's environment failure is still true
- treating an AI summary as stronger evidence than current tests/artifacts
- maintaining multiple competing `STATUS` documents
- accumulating speculative ideas into permanent context
- rereading every historical chat before each session
- changing telemetry semantics because a design brainstorm would be easier with a different interpretation

## Visualization-phase writeback rule

During design, new accepted decisions should be recorded by category:

- current phase / next action -> `STATUS.md`
- visualization concept and mapping decisions -> future visualization design document(s)
- telemetry semantics -> `TELEMETRY_SCHEMA.md` only if an explicit schema revision is approved
- architecture/backend rationale -> `DESIGN.md`
- reproducible measurements -> retained artifacts

This keeps memory small while making the repository sufficient to restart the project from a fresh AI session.
