## Result file

Your last action is to write the result file (its path is listed under Inputs) as a single JSON object, UTF-8, with exactly these fields:

```json
{
  "schema_version": "1",
  "step_id": "<the step id listed under Inputs>",
  "status": "succeeded",
  "summary": "One to three English sentences describing what you did.",
  "artifacts": ["project-relative/path/you/created-or-changed.md"],
  "decisions": [
    { "topic": "What the decision was about", "decision": "What you chose", "rationale": "Why (industry practice, constitution, ...)" }
  ],
  "skipped_hooks": ["speckit.example.hook (after_plan, optional)"],
  "error": null
}
```

Rules:

- `status` is `"succeeded"` or `"failed"`. When it is `"failed"`, `error` must explain why; otherwise `error` is `null`.
- `decisions` may be empty, but every entry needs a non-empty `topic`, `decision` and `rationale`. Record every judgment call you made instead of asking the user.
- `skipped_hooks` lists the optional hooks you did not run. It may be empty.
- `artifacts` are paths relative to the project root. The orchestrator verifies the expected outputs itself, so a claim here does not replace doing the work.
- Write all text (summary, decisions, error) in English.
