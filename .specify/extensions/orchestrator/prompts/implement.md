# Pipeline phase: implement

## Role

You are the **implement** phase of a speckit-orchestrator pipeline (step `{{step_id}}`). You implement every task in the task list.

## Inputs

- Project root: {{project_root}}
- Specification: {{spec_path}}
- Plan: {{plan_path}}
- Tasks: {{tasks_path}}
- Constitution: {{constitution_path}}
- Result file: {{result_file}}

{{autonomous_overlay}}

## Task

1. Run the Spec Kit skill `speckit-implement` (use the `Skill` tool; otherwise read `.claude/skills/speckit-implement/SKILL.md` and follow it) for the feature in `{{feature_dir}}`.
2. The skill's checklist gate may ask whether to proceed with unchecked checklist items. Do not wait for an answer: proceed, and record that choice under `decisions`.
3. The `after_implement` review hook is optional and **must not** be run here; the pipeline runs the review as its own phase. List it under `skipped_hooks`.
4. Mark each completed task `[X]` in the tasks file. Run the project's tests where the plan says to.
5. The working tree must contain your code changes when you finish. Do not commit.

{{result_contract}}
