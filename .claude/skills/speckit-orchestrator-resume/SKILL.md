---
name: speckit-orchestrator-resume
description: Resume a failed or interrupted orchestrator run from the first step that
  has not succeeded.
compatibility: Requires spec-kit project structure with .specify/ directory
metadata:
  author: Haruyuki Iida
  source: extension:orchestrator
  version: 0.1.0
user-invocable: true
disable-model-invocation: false
---

# Orchestrator Resume Skill

# Orchestrator: resume a run

**Run id (optional):** "$ARGUMENTS"

In this document, `HELPER` means the command `.specify/extensions/orchestrator/scripts/bash/orchestrator.sh`, run from the project root with the Bash tool. It prints exactly one JSON object per call.

## Steps

1. Run `HELPER preflight --resume`. (This skips the clean working tree check, because an interrupted run leaves its work in the tree.) If `"ok"` is `false`, print every entry of `errors` and stop.
2. Run `HELPER resume` (add `--run <id>` when a run id is given above). If `"ok"` is `false`, print the `error` (for example `No resumable run found.`) and stop.
3. Remember `run_id` and tell the developer the run resumes from `resume_from`; steps that already succeeded are not repeated and the settings saved when the run started are used.
4. Continue exactly as the **run** command does from its section "2. Driver loop" onward, including the rules, the `ask` handling, "3. Finish" and "4. Failure". The instructions are in `.claude/skills/speckit-orchestrator-run/SKILL.md` (the skill name Spec Kit gives the run command for the Claude integration, the only integration v1 supports); read that file and follow those sections with this `run_id`. Skip its section "1. Start".
