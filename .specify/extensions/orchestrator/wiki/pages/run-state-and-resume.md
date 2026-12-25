---
title: "Run state, resume and interruption"
type: component
sources: [S001]
updated: 2026-12-18
---

# Run state, resume and interruption

Each run has `.specify/orchestrator/runs/<run-id>/` with the authoritative `state.json` and per-phase input/output files; run-id is `YYYYMMDD-HHMMSS-<4 hex>` (S001, R11). The helper writes `.specify/orchestrator/.gitignore` containing `*` on first use, so run state is never committed and the project's own `.gitignore` is untouched. `run-summary.md` is written to both the feature directory (committed) and the run directory.

`speckit.orchestrator.resume [run-id]` picks the given run, else the latest `failed` run or one left `running` after interruption, and re-runs from the first phase that is not `succeeded`. Succeeded phases are not re-run (FR-014, SC-006) and review-loop counters persist, so resume does not reset the loop limit (S001).

An interrupted (Ctrl-C) phase stays in-progress and restarts from scratch; phases are idempotent per artifact because Spec Kit commands overwrite their outputs (S001).

See [helper](./helper-state-machine.md) and [git handling](./git-handling.md).
