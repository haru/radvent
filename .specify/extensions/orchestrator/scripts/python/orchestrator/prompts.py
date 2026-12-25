"""Fill the prompt templates in ``prompts/`` and write ``runs/<id>/prompts/<step>.md``."""

import re
from pathlib import Path

from . import artifacts as art
from . import findings as fd
from . import state as st

# Shared partials: placeholder name -> file in prompts/. Rendered with the step's values
# before they are inserted, so a partial may use placeholders itself.
PARTIALS = {
    "autonomous_overlay": "_autonomous-overlay.md",
    "result_contract": "_result-contract.md",
    "review_format": "_review-format.md",
}
PLACEHOLDER_RE = re.compile(r"\{\{\s*([A-Za-z0-9_]+)\s*\}\}")


class PromptError(Exception):
    """A template is missing or has placeholders without a value."""


def template_name(entry):
    phase, step = entry["phase"], entry["step"]
    if phase == "clarify":
        return "clarify-ask.md" if step == "ask" else "clarify-record.md"
    if phase == "review":
        return "review-builtin.md" if step == "builtin" else "review-extension.md"
    return f"{phase}.md"


def render_template(text, values):
    """Replace ``{{name}}`` placeholders in a single pass (values are never re-expanded)."""
    missing = []

    def sub(match):
        name = match.group(1)
        if name not in values:
            missing.append(name)
            return match.group(0)
        return str(values[name])

    out = PLACEHOLDER_RE.sub(sub, text)
    if missing:
        raise PromptError("Unresolved placeholders: " + ", ".join(sorted(set(missing))))
    return out


def build_values(project, state, entry):
    project = Path(project).resolve()
    run_dir = project / st.rel_run_dir(state["run_id"])
    feature_rel = state.get("feature_dir")
    feature = project / feature_rel if feature_rel else None

    def feature_path(name):
        return str(feature / name) if feature else "(not determined yet)"

    iteration = entry.get("iteration")
    values = {
        "project_root": str(project),
        "phase": entry["phase"],
        "step_id": entry["id"],
        "description": state["description"],
        "run_dir": str(run_dir),
        "result_file": str(project / entry["result_file"]),
        "feature_dir": str(feature) if feature else "(not determined yet)",
        "spec_path": feature_path("spec.md"),
        "plan_path": feature_path("plan.md"),
        "tasks_path": feature_path("tasks.md"),
        "constitution_path": str(project / ".specify" / "memory" / "constitution.md"),
        "questions_file": str(run_dir / "clarify-questions.json"),
        "answers_file": str(run_dir / "clarify-answers.json"),
        "analysis_file": str(run_dir / "analysis.json"),
        "iteration": "" if iteration is None else str(iteration),
        "review_file": str(run_dir / f"review-{iteration}.json") if iteration else "",
        "previous_review_file": "(none: this is the first review)",
        "fix_targets_file": str(run_dir / f"review-fix-{iteration}-targets.json") if iteration else "",
        "base_commit": state["git"].get("base_commit") or "(no base commit)",
        "commit_message_file": str(run_dir / art.COMMIT_MESSAGE_FILE),
    }
    if entry["phase"] == "review" and iteration and iteration > 1:
        values["previous_review_file"] = str(run_dir / f"review-{iteration - 1}.json")
    # Ids resolved in earlier iterations drop out of the previous review file, so the helper
    # (which sees every earlier review) says where new numbering starts.
    earlier = [art.read_json_or_none(run_dir / f"review-{n}.json") for n in range(1, (iteration or 1))]
    values["next_finding_id"] = f"R-{fd.next_finding_number([d for d in earlier if isinstance(d, dict)])}"
    return values


def write_prompt(project, ext_root, state, entry):
    """Render the prompt for ``entry`` and return its project-relative path."""
    ext_root = Path(ext_root)
    name = template_name(entry)
    def read(file_name):
        return (ext_root / "prompts" / file_name).read_text(encoding="utf-8")

    try:
        template = read(name)
        partials = {key: read(file_name).strip() for key, file_name in PARTIALS.items()}
    except OSError as exc:
        raise PromptError(f"Cannot read prompt template: {exc}")
    values = build_values(project, state, entry)
    for key, partial in partials.items():
        values[key] = render_template(partial, values)
    text = render_template(template, values)
    target = Path(project) / entry["prompt_file"]
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    return entry["prompt_file"]
