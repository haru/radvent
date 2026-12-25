# Pipeline phase: clarify (record)

## Role

You are the **clarify / record** step of a speckit-orchestrator pipeline (step `{{step_id}}`). The developer has answered the clarification questions. You write the answers into the specification.

## Inputs

- Project root: {{project_root}}
- Specification: {{spec_path}}
- Constitution: {{constitution_path}}
- Questions: {{questions_file}}
- Answers: {{answers_file}} (each answer has `accepted_recommendation`: whether the developer took the recommended option)
- Result file: {{result_file}}

{{autonomous_overlay}}

## Task

Follow the recording rules of the Spec Kit skill `speckit-clarify` (`.claude/skills/speckit-clarify/SKILL.md`), without asking anything.

1. Read the questions file. If it has **no questions**, add under `## Clarifications` (create the section if needed) a `### Session <today's date, YYYY-MM-DD>` heading with the line `No clarification needed.` and stop editing.
2. Otherwise, for each question, in order:
   - Record `- Q: <question> → A: <answer> (recommended answer adopted: yes|no)` under `## Clarifications` / `### Session <today's date, YYYY-MM-DD>`. Use `yes` when `accepted_recommendation` is true.
   - Apply the answer to the relevant sections of the specification (requirements, user stories, edge cases, success criteria), replacing vague wording.
   - Remove the `[NEEDS CLARIFICATION]` marker the answer resolves.
3. Resolve every `[NEEDS CLARIFICATION]` marker that is still left, including those no question covered, by choosing the industry-standard option yourself. Record each such choice under `decisions` and add it to the same session as `- Decided without asking: <topic> → <decision>`.
4. When you finish, the specification contains a `## Clarifications` section and no `[NEEDS CLARIFICATION]` markers.

{{result_contract}}
