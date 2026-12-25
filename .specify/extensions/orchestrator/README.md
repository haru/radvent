# speckit-orchestrator

An extension for [GitHub Spec Kit](https://github.com/github/spec-kit) that runs the whole Spec-Driven Development workflow from one command:

```
specify → clarify → plan → tasks → analyze (→ fix) → implement → review (→ fix, re-review) → commit message
```

Give it a feature description; get back a spec, a plan, a task list, an implementation and a review that has already been acted on, committed once on a feature branch. You never run the phase commands by hand. The only time it talks to you is the clarify phase, where it asks each open question with a recommended answer and the reason for it.

## Features

- **One sub-agent per phase.** Every phase runs in its own sub-agent with a fresh context. Only artifacts (spec, plan, tasks, JSON results) are passed between phases, never conversation history.
- **Per-phase model selection.** Pick the model for each phase, for example a stronger one for `plan` and `review` and a cheaper one for `tasks`. Invalid settings are rejected before any phase runs.
- **Clarify with recommended answers.** Open questions are asked one at a time, each with a recommended option and its rationale. Your answers are recorded in the spec and in the run summary.
- **Review integration.** If the Spec Kit [review extension](https://github.com/ismaelJimenez/spec-kit-review) is installed, the review phase delegates to it; otherwise (or if it fails) a built-in review is used.
- **Auto-fix loop.** Review findings of severity critical, high, medium or unknown are fixed and re-reviewed, up to a configurable limit. Anything left over is reported as unresolved and the run ends as `incomplete`.
- **Failure recovery.** A failed phase stops the run, keeps all artifacts and tells you why. `/speckit-orchestrator-resume` continues from the failed phase without repeating finished ones.
- **Auditable.** Every run writes `run-summary.md` (phases, models, clarifications, autonomous decisions, analysis, review findings) next to the spec.

## Requirements

- [Spec Kit](https://github.com/github/spec-kit) `specify` CLI 1.5 or newer
- A Spec Kit project initialized for **Claude Code** (`specify init --here --integration claude`). Other integrations are not supported in v1.
- `python3` 3.9 or newer and `bash` (macOS or Linux; PowerShell is not supported in v1). The helper uses only the Python standard library.
- `git` is recommended. Without a Git repository the run works but skips the feature branch and the commit.

## Installation

Not yet published. Install a development build from a local checkout into a Spec Kit project:

```sh
cd /path/to/your-speckit-project
specify extension add /path/to/speckit-orchestrator --dev
```

Reinstall after changing the extension with `--force`. Check with `specify extension list`.

## Your first run

Start with a clean Git working tree (commit or stash your changes), then in Claude Code:

```
/speckit-orchestrator-run A CLI that converts CSV files to Markdown tables
```

What happens:

1. The helper checks the project (Spec Kit set up, integration, Python, configuration, clean tree) and refuses to start with a clear message if something is wrong. No phase has run at that point.
2. The phases run one after another, each in its own sub-agent. You see one progress line per step.
3. If the spec has open questions, you are asked each one, with a recommended answer. The pipeline waits for your answer; nothing is decided for you.
4. At the end you get the path of `run-summary.md`, the result and the commit hash. The work is committed once on a branch named after the feature directory (for example `001-csv-to-markdown`). Nothing is pushed. A last sub-agent writes the commit message following your project's conventions (its instruction files such as `CLAUDE.md` or `AGENTS.md`, `CONTRIBUTING.md`, or the style of recent commits); if it fails, the orchestrator uses `feat(<feature>): <spec title>`.

A first run, including installation, takes well under 15 minutes of your time; the phases themselves run unattended apart from the clarification questions.

### Results

| Status | Meaning |
| --- | --- |
| `completed` | The last review found nothing that needs fixing. Committed. |
| `incomplete` | Review findings remained after the maximum number of fix passes. They are listed under *Unresolved* in the summary. Committed. |
| `failed` | A phase failed. Nothing is committed; the work stays in your working tree. |

### Resuming

```
/speckit-orchestrator-resume            # the newest failed or interrupted run
/speckit-orchestrator-resume <run-id>   # a specific run
```

Finished phases are not repeated, the review loop counters are kept, and the settings saved when the run started are used. A run that already ended as `completed` or `incomplete` cannot be resumed.

## Configuration

Settings are optional. The installation creates `.specify/extensions/orchestrator/orchestrator-config.yml` from `config-template.yml`; edit that file and uncomment what you want to change. Anything you leave out uses the defaults bundled in `extension.yml`.

```yaml
# .specify/extensions/orchestrator/orchestrator-config.yml
models:
  plan: fable        # one line is enough to change one phase

review:
  max_fix_iterations: 3
```

| Setting | Values | Default |
| --- | --- | --- |
| `models.specify`, `models.clarify`, `models.plan`, `models.tasks`, `models.analyze`, `models.analyze-fix`, `models.implement`, `models.review`, `models.review-fix`, `models.commit-message` | `opus`, `sonnet`, `haiku`, `fable`, or `inherit` (use the model of the session that started the run) | `specify`, `plan` and `review`: `opus`; others: `sonnet` |
| `review.max_fix_iterations` | integer 0 to 10; `0` reviews once and never fixes | `2` |

`models.clarify` applies to both clarify sub-agents, and `models.review` to both the review-extension and the built-in review. The list of supported models lives in `extension.yml` (`defaults.supported_models`), not in code.

The file uses a small YAML subset (nested mappings, comments, quoted strings, integers, booleans and flow lists such as `[a, b]`; block lists with `- item` are rejected). All errors in the file are reported together before the run starts, for example:

```
Invalid config: models.plan = 'gpt-4': unsupported model (supported: opus, sonnet, haiku, fable, inherit)
Invalid config: models.planning: unknown phase (valid: specify, clarify, plan, tasks, analyze, analyze-fix, implement, review, review-fix, commit-message)
```

The severity threshold for fixes is fixed on purpose: `critical`, `high`, `medium` and `unknown` findings are fixed; `low` and `info` are only reported. Analysis findings are fixed only when `CRITICAL`, once, and analysis is not repeated.

## How it works

Two layers:

- **Driver**: the `/speckit-orchestrator-run` command prompt running in your Claude Code session. It asks the helper what to do next, launches one sub-agent per phase with the configured model, asks you the clarification questions, and reports.
- **Helper**: a deterministic Python program (`scripts/python/orchestrator/`, called through `scripts/bash/orchestrator.sh`) that owns configuration validation, the phase state machine, artifact verification, severity rules, loop limits, the summary, the feature branch and the single commit.

Each run keeps its state in `.specify/orchestrator/runs/<run-id>/` (ignored by Git). Phases exchange files only; a phase counts as succeeded only if its expected artifacts exist and are valid, whatever the agent claims.

Phase sub-agents run the installed Spec Kit skills (`speckit-specify`, `speckit-plan`, ...) in an "autonomous" mode: they do not ask questions, they decide using industry practice and your constitution, and every decision is recorded in the run summary. Optional hooks are not run during phases; mandatory hooks are. If your project has mandatory hooks on a pipeline phase, the run warns that they may add extra commits (the helper cannot tell whether a hook commits).

## Development

```sh
uv run --with pytest pytest tests/unit tests/contract   # unit and contract tests
uv run --python 3.9 --with pytest pytest tests/unit tests/contract   # the same on the oldest supported Python
bash tests/smoke/install.sh                             # installs into a scratch Spec Kit project
```

The end-to-end scenarios in `specs/001-pipeline-orchestrator/quickstart.md` need a live Claude Code session and are run by hand. This repository is itself a Spec Kit project (see `.specify/`).

All documentation, code comments, commit messages and user-facing strings are written in English.

## License

MIT. See [LICENSE](LICENSE).
