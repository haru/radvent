---
title: "Git handling during a run"
type: decision
sources: [S001]
updated: 2026-12-18
---

# Git handling during a run

Rules for the helper's git subcommands (S001, R10):
- **Preflight:** in a Git repo, a new run requires a clean working tree (the orchestrator's own run dir is excluded as untracked-ignored). Resumed runs skip this check.
- **Branch:** after specify succeeds, read `.specify/feature.json` and switch to (or create) a branch named like the feature directory (e.g. `002-foo`). Uncommitted phase output carries over. Core `create-new-feature.sh` in v1.5 does not switch branches, so the orchestrator does (FR-018).
- **Commit:** one commit at the end when the run is `completed` or `incomplete`, via `git add -A`; message `feat(<feature-dir>): <spec title>` with run ID and outcome in the body. No push, no PR. `failed` or interrupted runs are not committed.
- **Non-git projects:** skip branching and commit, and note it in the summary.
- **Known risk:** project hooks that commit on their own (e.g. git extension `after_*` commit hooks) break the one-commit rule. Preflight detects mandatory hooks attached to pipeline phases and warns in the summary; it does not disable them, respecting FR-016.

See [run state and resume](./run-state-and-resume.md).
