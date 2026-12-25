---
title: "Deterministic helper and state machine"
type: component
sources: [S001]
updated: 2026-12-18
---

# Deterministic helper and state machine

All strictly-determined decisions live in one stdlib-only Python 3.9+ helper (`scripts/python/orchestrator`), called through a thin Bash wrapper `scripts/bash/orchestrator.sh` (S001, R3). It covers config validation, preflight, the phase state machine, artifact validation, severity classification, loop limits, run summary, branch operations and commit (S001).

The LLM driver only executes the action returned by the helper's `next` subcommand and reports back (S001). Subcommands: `preflight`, `init-run`, `next`, `record`, `finalize`, `resume`, `status` (S001, contracts/helper-cli.md).

Related: [driver decision](./driver-in-main-session.md), [run state and resume](./run-state-and-resume.md), [config and models](./config-and-model-selection.md).
