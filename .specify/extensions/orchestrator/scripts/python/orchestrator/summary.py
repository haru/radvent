"""``run-summary.md``: a human readable record built only from run state and JSON files."""

import json
import re
from pathlib import Path

from . import artifacts as art
from . import findings as fd
from . import machine
from . import state as st

NONE = "None."
SUMMARY_NAME = "run-summary.md"


def _cell(value):
    text = "" if value is None else str(value)
    return " ".join(text.replace("|", "\\|").split()) or "-"


def _table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    lines += ["| " + " | ".join(_cell(c) for c in row) + " |" for row in rows]
    return "\n".join(lines)


def feature_title(project, state):
    """Title of the feature: the spec heading, else the first line of the description."""
    if state.get("feature_dir"):
        spec = Path(project) / state["feature_dir"] / "spec.md"
        try:
            for line in spec.read_text(encoding="utf-8").splitlines():
                match = re.match(r"^#\s+(.*\S)\s*$", line)
                if match:
                    title = re.sub(r"^(Feature Specification|Specification|Spec)\s*:\s*", "", match.group(1))
                    if title.strip():
                        return title.strip()
                    break
        except (OSError, ValueError):  # ValueError: not valid UTF-8
            pass
    first = state["description"].strip().splitlines()[0]
    return first if len(first) <= 80 else first[:77].rstrip() + "..."


def _review_mode_line(state):
    if state["review_mode"] == "builtin":
        return "built-in"
    fallbacks = [e for e in state["phases"]
                 if e["phase"] == "review" and e["step"] == "extension" and e["status"] == "failed"]
    if fallbacks:
        reason = (fallbacks[0].get("error") or "review extension failed").strip()
        return f"review extension (fallback to built-in: {reason})"
    return "review extension"


def _header(project, state, commit_text):
    git = state["git"]
    if git["enabled"]:
        branch = git.get("branch") or "-"
        commit = commit_text if commit_text is not None else (git.get("commit") or "not committed")
        vcs = f"{branch} / {commit}"
    else:
        vcs = f"Git skipped: {git.get('skipped_reason') or 'not a git repository'}"
    return [
        f"# Run Summary: {feature_title(project, state)}",
        "",
        f"- **Run ID**: {state['run_id']}",
        f"- **Status**: {state['status']}",
        f"- **Feature directory**: {state.get('feature_dir') or 'not determined'}",
        f"- **Branch / Commit**: {vcs}",
        f"- **Review mode**: {_review_mode_line(state)}",
    ]


def _phases(state):
    rows = []
    for e in state["phases"]:
        model = "developer" if e["step"] == "answer" else e["model"]
        result = e["status"]
        if e["status"] == "failed" and e.get("error"):
            result = f"failed: {e['error']}"
        rows.append([e["id"], e["phase"], model, result, ", ".join(e["artifacts"]) or "-"])
    return _table(["Step", "Phase", "Model", "Result", "Artifacts"], rows) if rows else NONE


def _clarifications(project, state):
    run = Path(project) / st.rel_run_dir(state["run_id"])
    questions = (art.read_json_or_none(run / "clarify-questions.json") or {}).get("questions") or []
    if not questions:
        return NONE
    answers = {a.get("id"): a for a in (art.read_json_or_none(run / "clarify-answers.json") or {}).get("answers") or []
               if isinstance(a, dict)}
    rows = []
    for q in questions:
        a = answers.get(q["id"])
        rows.append([q["id"], q["question"], q["recommended"],
                     a["answer"] if a else "(not answered)",
                     ("yes" if a.get("accepted_recommendation") else "no") if a else "-"])
    return _table(["ID", "Question", "Recommended", "Answer", "Accepted recommendation"], rows)


def _decisions(state):
    rows = [[e["id"], d["topic"], d["decision"], d["rationale"]]
            for e in state["phases"] for d in e.get("decisions") or []]
    return _table(["Step", "Topic", "Decision", "Rationale"], rows) if rows else NONE


def _analysis(project, state):
    run = Path(project) / st.rel_run_dir(state["run_id"])
    data = art.read_json_or_none(run / "analysis.json")
    findings = (data or {}).get("findings") or []
    if not findings:
        return NONE
    targets = {f["id"] for f in fd.analyze_fix_targets(findings)}
    fixed_step = st.get_phase(state, "analyze-fix")
    fixed = fixed_step is not None and fixed_step["status"] == "succeeded"
    fixed_list = [f for f in findings if f["id"] in targets] if fixed else []
    fixed_ids = {f["id"] for f in fixed_list}
    reported = [f for f in findings if f["id"] not in fixed_ids]

    def fmt(items):
        return "; ".join(f"{f['id']} [{f['severity'].upper()}] {f['title']}" for f in items) or "none"

    return "\n".join([
        f"- Critical findings fixed by analyze-fix: {fmt(fixed_list)}",
        f"- Reported only (not fixed): {fmt(reported)}",
    ])


def _finding_lines(items):
    if not items:
        return NONE
    lines = []
    for f in items:
        where = f" ({f['location']})" if f.get("location") else ""
        lines.append(f"- **{f['id']}** [{f['severity']}] {f['title']}{where}")
    return "\n".join(lines)


def _review_findings(project, state):
    classes = fd.classify_reviews(machine.review_documents(project, state))
    return "\n\n".join([
        "### Unresolved (fix-eligible, still open)\n\n" + _finding_lines(classes["unresolved"]),
        "### Fixed\n\n" + _finding_lines(classes["fixed"]),
        "### Reported only (low / info)\n\n" + _finding_lines(classes["reported"]),
    ])


def _warnings(state):
    lines = [f"- {w}" for w in state.get("warnings") or []]
    for e in state["phases"]:
        lines += [f"- Skipped hook in {e['id']}: {h}" for h in e.get("skipped_hooks") or []]
    return "\n".join(lines) if lines else NONE


def _failure(state):
    failure = state.get("failure")
    if state["status"] != "failed" or not failure:
        return NONE
    preserved = [a for e in state["phases"] if e["status"] == "succeeded" for a in e["artifacts"]]
    preserved.append(st.rel_run_dir(state["run_id"]) + "/")
    return "\n".join([
        f"- **Phase**: {failure['phase']}",
        f"- **Reason**: {failure['reason']}",
        f"- **Preserved artifacts**: {', '.join(preserved)}",
        f"- **Resume with**: `/speckit-orchestrator-resume {state['run_id']}`",
    ])


def render(project, state, commit_text=None):
    """Render the summary. ``commit_text`` overrides the commit shown in the header."""
    parts = [
        "\n".join(_header(project, state, commit_text)),
        "## Phases\n\n" + _phases(state),
        "## Clarifications\n\n" + _clarifications(project, state),
        "## Autonomous Decisions\n\n" + _decisions(state),
        "## Analysis\n\n" + _analysis(project, state),
        "## Review Findings\n\n" + _review_findings(project, state),
        "## Skipped Hooks and Warnings\n\n" + _warnings(state),
        "## Failure\n\n" + _failure(state),
    ]
    return "\n\n".join(parts) + "\n"


def write_summaries(project, state, commit_text=None, run_commit_text=None):
    """Write the summary into the feature directory (if known) and the run directory.

    The feature copy is committed, so it must not contain the hash of the commit that
    contains it; the run directory copy shows the real one. Returns the project-relative
    path of the primary summary.
    """
    project = Path(project)
    run_rel = f"{st.rel_run_dir(state['run_id'])}/{SUMMARY_NAME}"
    (project / run_rel).write_text(
        render(project, state, run_commit_text if run_commit_text is not None else commit_text),
        encoding="utf-8")
    if state.get("feature_dir"):
        feature_rel = f"{state['feature_dir']}/{SUMMARY_NAME}"
        target = project / feature_rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(render(project, state, commit_text), encoding="utf-8")
        return feature_rel
    return run_rel
