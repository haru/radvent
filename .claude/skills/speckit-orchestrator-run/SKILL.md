---
name: speckit-orchestrator-run
description: Run the full Spec-Driven Development pipeline (specify, clarify, plan,
  tasks, analyze, implement, review) from one feature description, one sub-agent per
  phase.
compatibility: Requires spec-kit project structure with .specify/ directory
metadata:
  author: Haruyuki Iida
  source: extension:orchestrator
  version: 0.1.0
user-invocable: true
disable-model-invocation: false
---

# Orchestrator Run Skill

# Orchestrator: run the full pipeline

**Feature description:** "$ARGUMENTS"

You are the **driver** of an automated pipeline. All decisions (what runs next, which model, whether an output is valid, whether review findings need fixing, when to stop) are made by a deterministic helper. Your job is to call the helper, launch one sub-agent per phase exactly as it says, ask the developer the clarification questions, and report. Do not do any phase work yourself.

In this document, `HELPER` means the command `.specify/extensions/orchestrator/scripts/bash/orchestrator.sh`. Run it from the project root with the Bash tool. Every subcommand prints exactly one JSON object on stdout. Pass text arguments safely quoted (a description may contain quotes).

## Rules

- Never read, summarize or judge the content of spec, plan, tasks, code or review files. Never decide a phase's outcome yourself; call `record` and follow `next`.
- Never edit project files and never run `git commit`, `git push` or branch commands. The helper owns the branch and the single final commit.
- One `Agent` call per `spawn` action, with the prompt file content passed unchanged. Do not add conversation history, hints or your own instructions to it.
- The only time you talk to the developer is an `ask` action (clarification questions) and the final report.
- **Helper errors stop the loop.** If a helper call exits with status 2 (internal error), or `next` or `finalize` returns `"ok": false`, or the output is not a single JSON object, print the `error` (or the raw output) verbatim and stop. Do not retry and do not continue the loop. Tell the developer that completed steps are kept and that `/speckit-orchestrator-resume <run_id>` continues the run once the cause is fixed. (A `record` result with `"ok": false` and a `step_id` is a normal step failure; see section 2.)

## 1. Start

1. If the feature description above is empty, stop and print: `Feature description is empty. Usage: /speckit-orchestrator-run "<what to build>"`.
2. Run `HELPER init-run --description "<the feature description>"`.
3. If the result has `"ok": false`, print every entry of `errors` as a bullet list, plus: "No phase was run and nothing was created." Then stop.
4. Remember `run_id`. Print any `warnings`. Tell the developer the run started and that only clarification questions will need their input.

## 2. Driver loop

Repeat until a `finalize` or `failed` action is returned:

1. Run `HELPER next --run <run_id>`. Apply the "Helper errors" rule above first, then read the action's `type`.
2. **`spawn`**
   1. Read the file `prompt_file` (a path relative to the project root).
   2. Call the `Agent` tool with: `description` = the action's `description`; `prompt` = the exact content of the prompt file; and `model` = the action's `model` **unless it is `null`, in which case omit the `model` parameter**. Use the general-purpose agent type.
   3. When the agent returns, whatever it said, run `HELPER record --run <run_id> --step <step_id>`.
   4. Print one progress line: `✓ <step_id> (<model or inherit>)` when `ok` is true, otherwise `✗ <step_id>: <error>`. If the record result has a `note` key, print it as well (for example, that the built-in review will run instead). Then continue the loop. Do not retry a failed step yourself; the helper decides.
3. **`ask`** (clarification questions for the developer)
   1. Read `questions_file` (JSON with `questions`).
   2. Ask the questions **one at a time, in order**. For each question:
      - If it has `options`, use `AskUserQuestion` with that single question. List the recommended option **first**, with `(Recommended)` appended to its label and its `description` extended with `Why: <rationale>`. Keep the other options after it. The developer may also choose "Other" and type a free-form answer.
      - If it has no `options` (free-form), ask in plain chat: show the question, the recommended answer and its rationale, and tell the developer they can reply `ok` to accept the recommendation or type their own answer. If `AskUserQuestion` is unavailable, ask every question this way.
      - Wait for the reply. Never answer for the developer and never assume the recommendation if they did not choose it.
      - If the reply is empty, ambiguous, or matches none of the options and is not a clear free-form answer, ask the same question again, saying what was unclear.
   3. `accepted_recommendation` is `true` only when the developer chose the recommended option (or replied `ok` to a free-form question); in that case `answer` is the recommended answer. Otherwise it is `false` and `answer` is what they chose or typed.
   4. When every question is answered, write `answers_file` as JSON: `{"schema_version": "1", "answers": [{"id": "Q1", "answer": "...", "accepted_recommendation": true}]}` with one entry per question.
   5. Run `HELPER record --run <run_id> --step <step_id>`. If it returns `"ok": false`, read `error`, fix the answers file accordingly (re-asking if needed) and record again.
4. **`finalize`**: go to section 3 with the action's `status`.
5. **`failed`**: go to section 4.

## 3. Finish (completed or incomplete)

1. Run `HELPER finalize --run <run_id>`. If it returns `"ok": false` (for example when the commit fails), print its `error`, say the run is **not** finished (the work is in the working tree, uncommitted), and offer to run `HELPER finalize --run <run_id>` again once the cause is fixed (for example a rejected commit hook or a missing Git identity). Stop. Do not report "Run completed."
2. Report to the developer, in English:
   - **completed**: "Run completed." plus the summary path (`summary_file`) and the commit hash (`commit`, or "no commit: Git is not used" when `null`). Mention that nothing was pushed.
   - **incomplete**: "Run finished as INCOMPLETE: `<unresolved_findings>` review finding(s) remain unresolved after the maximum number of fix passes." Point to the *Review Findings → Unresolved* section of the summary file, and give the commit hash. State clearly that the work is committed but not fully reviewed clean.
3. Do nothing else.

## 4. Failure

1. Run `HELPER finalize --run <run_id>` (it writes the summary and does **not** commit a failed run). If it returns `"ok": false`, print its `error` and still report the failure as below, without a summary path.
2. Report: the failed phase and reason from the `failed` action, that completed phases and their artifacts were kept, the summary path, and how to continue: `/speckit-orchestrator-resume <run_id>`.
3. Do nothing else.
