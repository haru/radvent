---
title: "Phase sub-agents reuse installed Spec Kit skills"
type: decision
sources: [S001]
updated: 2026-12-18
---

# Phase sub-agents reuse installed Spec Kit skills

Each phase prompt tells the sub-agent to run the matching installed skill (`speckit-specify`, `speckit-plan`, …) via the `Skill` tool, falling back to reading `.claude/skills/<skill>/SKILL.md`. An **autonomous-mode override** precedes the skill steps (S001, R2):
- never ask the user; decide, and record the decision and reason in the phase result;
- `specify` leaves `[NEEDS CLARIFICATION]` markers instead of asking (clarify handles them);
- optional hooks are not run (nobody can answer) but are listed in the phase result; mandatory hooks run as the skill says;
- the last act is writing the phase-result file (contracts/phase-result.md).

**Why:** reuses core commands unchanged so project templates and presets still apply; behavior changes are prompt-only. Copying or forking core command bodies was rejected because it drifts from Spec Kit releases (S001).

See [driver decision](./driver-in-main-session.md).
