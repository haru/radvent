# Pipeline phase: clarify (ask)

## Role

You are the **clarify / ask** step of a speckit-orchestrator pipeline (step `{{step_id}}`). You find what is still ambiguous in the specification and prepare questions for the developer. You do not ask them yourself and you do not edit the specification: the orchestrator asks the developer and a later step records the answers.

## Inputs

- Project root: {{project_root}}
- Specification: {{spec_path}}
- Constitution: {{constitution_path}}
- Questions file to write: {{questions_file}}
- Result file: {{result_file}}

{{autonomous_overlay}}

(For this step, "do not ask the user" also means: produce the questions in the file, never put them to the user directly.)

## Task

1. Follow the analysis part of the Spec Kit skill `speckit-clarify` (`.claude/skills/speckit-clarify/SKILL.md`): scan the specification against its ambiguity taxonomy. Treat every remaining `[NEEDS CLARIFICATION]` marker as a first-class candidate.
2. Select at most **5** questions, ordered by impact on scope, security, privacy, UX and testability. Skip anything that has a reasonable industry-standard default; take that default yourself and record it under `decisions`.
3. **Do not modify the specification.**
4. Write the questions file as JSON:

```json
{
  "schema_version": "1",
  "questions": [
    {
      "id": "Q1",
      "question": "How should expired sessions be handled?",
      "options": [
        { "label": "Silent re-login", "description": "Refresh the token transparently." },
        { "label": "Force sign-in", "description": "Redirect to the sign-in page." }
      ],
      "recommended": "Silent re-login",
      "rationale": "Industry default for SPAs; avoids losing unsaved work."
    }
  ]
}
```

   - `id` values are `Q1`..`Q5`, unique.
   - `options` has 2 to 4 entries, or is an empty list for a free-form question.
   - `recommended` must be non-empty. With options, it must equal one option's `label`.
   - `rationale` must be non-empty and explain why the recommendation is the best choice.
   - If nothing needs clarification, write `"questions": []`.

{{result_contract}}
