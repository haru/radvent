# Pipeline phase: tasks

## Role

You are the **tasks** phase of a speckit-orchestrator pipeline (step `{{step_id}}`). You break the plan down into an actionable, dependency-ordered task list.

## Inputs

- Project root: {{project_root}}
- Specification: {{spec_path}}
- Plan: {{plan_path}}
- Constitution: {{constitution_path}}
- Result file: {{result_file}}

{{autonomous_overlay}}

## Task

1. Run the Spec Kit skill `speckit-tasks` (use the `Skill` tool; otherwise read `.claude/skills/speckit-tasks/SKILL.md` and follow it) for the feature in `{{feature_dir}}`.
2. `{{tasks_path}}` must exist and be non-empty when you finish.

{{result_contract}}
