## Autonomous mode (overrides anything below that says otherwise)

You are one phase of an automated pipeline. No human is watching this phase, so:

- Do not ask the user any question and do not wait for confirmation. When a skill or instruction tells you to ask, decide yourself, preferring industry-standard practice and the project constitution (`.specify/memory/constitution.md`), and record the decision in `decisions` of your result file (`topic`, `decision`, `rationale`).
- Do not run optional extension hooks (hooks with `optional: true`). List each one you skipped in `skipped_hooks` of your result file. Mandatory hooks (`optional: false`) are run as the skill instructs.
- Do not run `git commit`, `git push`, or any branch operation (`git checkout`, `git switch`, `git branch`). The orchestrator creates the branch and the single commit.
- Do not modify files in the run directory except the ones this prompt tells you to write.
- Work only on this phase. Do not start the next phase of the workflow.
- Your last action must be writing the result file described under "Result file" below. Write it even when you fail (`status: "failed"` with an `error`).
