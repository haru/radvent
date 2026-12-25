---
title: "Test strategy and v1 scope"
type: decision
sources: [S001]
updated: 2026-12-18
---

# Test strategy and v1 scope

**Tests (S001, R12):** pytest unit tests of the helper (config parser/validation, every state-machine branch for FR-009–FR-014 and FR-019, severity classification, finding-ID carry-over, summary output, git ops in temp repos); contract tests validating the JSON artifacts in `contracts/` against fixtures; a Bash install smoke test (`specify init --here --integration claude --force --non-interactive`, `specify extension add <repo> --dev`, check `.claude/skills/speckit-orchestrator-*/SKILL.md` and `orchestrator.sh preflight --json`); end-to-end runs with real agents are manual per `quickstart.md`. pytest is dev-only; the shipped helper is stdlib-only.

**v1 scope (S001, R13):** Claude Code integration only (the helper refuses to start for other integrations, naming the one found); Bash scripts only (no `scripts.ps`, noted in the README); one feature per run, no parallel runs.

See [helper](./helper-state-machine.md).
