# START HERE

This repository is designed to be restartable from a fresh AI session without depending on chat history.

## Current handoff read order

1. `VISUALIZATION_HANDOFF.md` — current mission, design constraints, available signal layers, requested design deliverable.
2. `STATUS.md` — authoritative current implementation state, accepted evidence, limitations, and next step.
3. `TELEMETRY_SCHEMA.md` — exact frozen schema `0.1` field meanings, units, ranges, normalization, and structural objects.
4. `DESIGN.md` — architecture/backend rationale and frozen implementation decisions.
5. `AI_CONTEXT_PROTOCOL.md` — how future AI sessions should use ChatGPT memory/project context without allowing stale recall to override repository truth.
6. Retained artifacts and Git history only when exact evidence or chronology is needed.

## Source-of-truth rule

Current repository behavior, tests, Git history, hashes, `STATUS.md`, schema/design docs, and retained artifacts override chat history, AI summaries, or remembered details.

Do not assume an old environment limitation still exists. Verify current capability/state from the repo and preflight when it materially affects the task.

## Fresh-session behavior

- Read the files above once in order.
- Do not repeatedly reread large benchmark/acceptance artifacts unless an exact claim needs verification.
- Keep exact fields, metrics, hashes, and changing state in files rather than memory.
- Treat brainstorms as provisional until accepted and written back to the appropriate canonical document.
- During the current visualization-design phase, do not modify frozen telemetry schema `0.1` unless a demonstrated design requirement cannot be met by the existing contract and a schema revision is explicitly approved.
