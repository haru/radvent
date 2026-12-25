"""The pipeline state machine: ``next`` decides, ``record`` verifies and stores results."""

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from . import artifacts as art
from . import findings as fd
from . import gitops
from . import prompts
from . import state as st

# Step statuses that count as finished.
DONE = ("succeeded", "skipped")
# The step that writes the commit message. Its failure does not fail the run: the helper
# then falls back to its own message.
COMMIT_STEP = "commit-message"


class MachineError(Exception):
    """The state of a run does not allow the requested operation."""


# --- small helpers ---------------------------------------------------------------

def _run_dir(project, state):
    return Path(project) / st.rel_run_dir(state["run_id"])


def _model_for(state, phase):
    return state["config"]["models"][phase]


def _is_done(state, step_id):
    entry = st.get_phase(state, step_id)
    return entry is not None and entry["status"] in DONE


def _feature_path(project, state, name):
    return Path(project) / state["feature_dir"] / name


def _questions(project, state):
    data = art.read_json_or_none(_run_dir(project, state) / "clarify-questions.json")
    return (data or {}).get("questions") or []


def _file_digest(path):
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:
        return None


def _review_doc(project, state, n):
    return art.read_json_or_none(_run_dir(project, state) / f"review-{n}.json")


def _review_accepted(state, n):
    """Review ``n`` counts only once its step (or the built-in fallback) has succeeded."""
    return _is_done(state, f"review-{n}") or _is_done(state, f"review-{n}-builtin")


def review_documents(project, state, upto=None):
    """Accepted review documents (iteration order), stopping at the first one that is not.

    A review file on disk is not enough: an invalid file of a failed step must never reach
    the summary or the classification of findings.
    """
    docs, n = [], 1
    while upto is None or n <= upto:
        doc = _review_doc(project, state, n) if _review_accepted(state, n) else None
        if doc is None:
            break
        docs.append(doc)
        n += 1
    return docs


# --- deciding what comes next -------------------------------------------------------

class _Step:
    def __init__(self, step_id, phase, step, iteration=None, model_key=None):
        self.step_id, self.phase, self.step = step_id, phase, step
        self.iteration = iteration
        self.model_key = model_key or phase


def _finalize(status):
    return ("finalize", status)


def _plan_next(project, state):
    """Return ``("step", _Step)`` or ``("finalize", status)``.

    May add ``skipped`` entries to the state (analyze-fix) but never starts a step.
    """
    def need(step_id, phase, step, **kw):
        return ("step", _Step(step_id, phase, step, **kw))

    if not _is_done(state, "specify"):
        return need("specify", "specify", "main")
    if not _is_done(state, "clarify-ask"):
        return need("clarify-ask", "clarify", "ask")
    if _questions(project, state) and not _is_done(state, "clarify-answer"):
        return need("clarify-answer", "clarify", "answer")
    if not _is_done(state, "clarify-record"):
        return need("clarify-record", "clarify", "record")
    if not _is_done(state, "plan"):
        return need("plan", "plan", "main")
    if not _is_done(state, "tasks"):
        return need("tasks", "tasks", "main")
    if not _is_done(state, "analyze"):
        return need("analyze", "analyze", "main")
    if not _is_done(state, "analyze-fix"):
        analysis = art.read_json_or_none(_run_dir(project, state) / "analysis.json") or {}
        if fd.analyze_fix_targets(analysis.get("findings") or []):
            return need("analyze-fix", "analyze-fix", "main")
        entry = st.get_phase(state, "analyze-fix") or st.add_phase(
            state, "analyze-fix", "analyze-fix", "main", model=_model_for(state, "analyze-fix"))
        st.set_phase_status(state, entry["id"], "skipped")
    if not _is_done(state, "implement"):
        return need("implement", "implement", "main")
    kind, value = _plan_review(project, state)
    if kind == "finalize" and state["git"]["enabled"]:
        entry = st.get_phase(state, COMMIT_STEP)
        if entry is None or entry["status"] not in DONE + ("failed",):
            return need(COMMIT_STEP, COMMIT_STEP, "main")
    return kind, value


def _plan_review(project, state):
    loop = state["review_loop"]
    mode = state["review_mode"]
    n = 1
    while True:
        primary = st.get_phase(state, f"review-{n}")
        fallback = st.get_phase(state, f"review-{n}-builtin")
        primary_done = primary is not None and primary["status"] in DONE
        primary_failed = primary is not None and primary["status"] == "failed"
        if not primary_done:
            if primary_failed and mode == "extension":
                if fallback is None or fallback["status"] not in DONE:
                    return ("step", _Step(f"review-{n}-builtin", "review", "builtin", n))
            else:
                return ("step", _Step(f"review-{n}", "review", mode, n))
        doc = _review_doc(project, state, n)
        if doc is None:
            raise st.StateError(f"Review {n} was accepted but review-{n}.json is missing or unreadable.")
        if not fd.review_fix_targets(doc["findings"]):
            return _finalize("completed")
        if _is_done(state, f"review-fix-{n}"):
            n += 1
            continue
        if loop["fix_passes_done"] >= loop["max_fix_iterations"]:
            return _finalize("incomplete")
        return ("step", _Step(f"review-fix-{n}", "review-fix", "main", n))


def final_status(project, state):
    """``completed`` / ``incomplete`` when the pipeline is finished, else ``None``."""
    if state["status"] in st.TERMINAL_RUN_STATUSES:
        return state["status"]
    if state["status"] != "running":
        return None
    kind, value = _plan_next(project, state)
    return value if kind == "finalize" else None


def _action_for(project, state, entry):
    if entry["step"] == "answer":
        run = st.rel_run_dir(state["run_id"])
        return {"type": "ask", "step_id": entry["id"],
                "questions_file": f"{run}/clarify-questions.json",
                "answers_file": f"{run}/clarify-answers.json"}
    model = entry["model"]
    return {
        "type": "spawn",
        "step_id": entry["id"],
        "phase": entry["phase"],
        "model": None if model == "inherit" else model,
        "prompt_file": entry["prompt_file"],
        "result_file": entry["result_file"],
        "description": f"{entry['phase'].capitalize()} phase ({model})",
    }


def _clear_outputs(project, state, entry):
    """Remove files a previous attempt of this step left behind, so they cannot be mistaken
    for the output of the attempt that is about to start."""
    run = st.rel_run_dir(state["run_id"])
    names = [entry["result_file"]]
    if entry["phase"] == "review":
        names.append(f"{run}/review-{entry['iteration']}.json")
    elif entry["phase"] == "analyze":
        names.append(f"{run}/analysis.json")
    elif entry["phase"] == "clarify" and entry["step"] == "ask":
        names.append(f"{run}/clarify-questions.json")
    elif entry["phase"] == COMMIT_STEP:
        names.append(f"{run}/{art.COMMIT_MESSAGE_FILE}")
    for rel in names:
        try:
            (Path(project) / rel).unlink()
        except FileNotFoundError:
            pass


def _prepare(project, ext_root, state, entry):
    """Per-step preparation done when a step starts: old outputs, baselines, inputs, prompt."""
    _clear_outputs(project, state, entry)
    if entry["phase"] == "analyze-fix":
        entry["baseline"] = {name: _file_digest(_feature_path(project, state, name))
                             for name in ("spec.md", "plan.md", "tasks.md")}
    elif entry["phase"] in ("implement", "review-fix"):
        entry["baseline_fingerprint"] = gitops.fingerprint(project) if state["git"]["enabled"] else None
    if entry["phase"] == "review-fix":
        doc = _review_doc(project, state, entry["iteration"]) or {"findings": []}
        targets = {"schema_version": "1", "iteration": entry["iteration"],
                   "findings": fd.review_fix_targets(doc["findings"])}
        (_run_dir(project, state) / f"review-fix-{entry['iteration']}-targets.json").write_text(
            json.dumps(targets, indent=2) + "\n", encoding="utf-8")
    if entry["step"] != "answer":
        prompts.write_prompt(project, ext_root, state, entry)


def next_action(project, ext_root, run_id):
    project = Path(project)
    state = st.load_state(project, run_id)
    if state["status"] == "failed":
        failure = state["failure"] or {}
        return {"type": "failed", "phase": failure.get("phase"), "reason": failure.get("reason")}
    if state["status"] in st.TERMINAL_RUN_STATUSES:
        return {"type": "finalize", "status": state["status"]}

    for entry in state["phases"]:
        if entry["status"] == "running":  # idempotent: same answer until recorded
            return _action_for(project, state, entry)

    try:
        kind, value = _plan_next(project, state)
        if kind == "finalize":
            st.save_state(project, state)
            return {"type": "finalize", "status": value}
        spec = value
        entry = st.get_phase(state, spec.step_id) or st.add_phase(
            state, spec.step_id, spec.phase, spec.step, iteration=spec.iteration,
            model=_model_for(state, spec.model_key))
        if entry["status"] == "failed":
            st.set_phase_status(state, entry["id"], "pending")
        _prepare(project, ext_root, state, entry)
        st.set_phase_status(state, entry["id"], "running")
    except (prompts.PromptError, st.StateError, gitops.GitError) as exc:
        return _fail_run(project, state, None, f"Cannot start step: {exc}")
    st.save_state(project, state)
    return _action_for(project, state, entry)


# --- recording results ------------------------------------------------------------------

def _mark_run_failed(project, state, phase, step_id, reason):
    st.set_run_status(state, "failed", failure={"phase": phase, "reason": reason, "step_id": step_id})
    st.save_state(project, state)


def _fail_run(project, state, entry, reason):
    """Fail the whole run; ``entry`` is the step that was running, if any."""
    if entry is not None and entry["status"] == "running":
        st.set_phase_status(state, entry["id"], "failed", error=reason)
    phase = entry["phase"] if entry else "orchestrator"
    _mark_run_failed(project, state, phase, entry["id"] if entry else None, reason)
    return {"type": "failed", "phase": phase, "reason": reason}


def _fail_step(project, state, entry, reason):
    """Mark ``entry`` failed. A failed review-extension step only triggers the built-in fallback."""
    st.set_phase_status(state, entry["id"], "failed", error=reason)
    result = {"ok": False, "step_id": entry["id"], "status": "failed", "error": reason}
    if entry["phase"] == "review" and entry["step"] == "extension":
        st.save_state(project, state)
        result["fallback"] = f"review-{entry['iteration']}-builtin"
        result["note"] = "The built-in review will run instead."
    elif entry["phase"] == COMMIT_STEP:
        st.save_state(project, state)
        result["fallback"] = "default-commit-message"
        result["note"] = "The orchestrator's default commit message will be used."
    else:
        _mark_run_failed(project, state, entry["phase"], entry["id"], reason)
    return result


def _feature_dir_from_json(project):
    """The feature directory as a normalized project-relative path, or ``None``."""
    data = art.read_json_or_none(Path(project) / ".specify" / "feature.json")
    value = (data or {}).get("feature_directory") if isinstance(data, dict) else None
    if not isinstance(value, str) or not value.strip():
        return None
    path = Path(value.strip())
    if path.is_absolute():
        try:
            path = path.resolve().relative_to(Path(project).resolve())
        except ValueError:
            return None
    normalized = os.path.normpath(str(path))
    if normalized == "." or normalized == ".." or normalized.startswith(".." + os.sep):
        return None  # the project itself, or somewhere outside it
    return normalized.replace(os.sep, "/")


def _started_epoch(entry):
    try:
        return datetime.strptime(entry["started_at"], "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=timezone.utc).timestamp()
    except (TypeError, ValueError):
        return 0.0


def _verify(project, state, entry):
    """Check the outputs that the step must have produced. Returns error strings."""
    step_id, phase = entry["id"], entry["phase"]
    run = _run_dir(project, state)
    if phase == "specify":
        feature = _feature_dir_from_json(project)
        if not feature:
            return ["specify did not set 'feature_directory' in .specify/feature.json."]
        spec = Path(project) / feature / "spec.md"
        errors = art.require_artifacts(project, [f"{feature}/spec.md"])
        if not errors and spec.stat().st_mtime < _started_epoch(entry) - 2:
            errors.append(f"{feature}/spec.md was not written by this step (feature.json is stale).")
        return errors
    if phase == "clarify" and entry["step"] == "ask":
        try:
            data = art.read_json(run / "clarify-questions.json")
        except art.ArtifactError as exc:
            return [str(exc)]
        return art.validate_questions(data)
    if phase == "clarify" and entry["step"] == "record":
        errors = art.require_artifacts(project, [f"{state['feature_dir']}/spec.md"])
        if errors:
            return errors
        text = _feature_path(project, state, "spec.md").read_text(encoding="utf-8")
        if "## Clarifications" not in text:
            errors.append("spec.md has no '## Clarifications' section.")
        if "[NEEDS CLARIFICATION" in text:
            errors.append("spec.md still contains [NEEDS CLARIFICATION] markers.")
        return errors
    if phase in ("plan", "tasks"):
        return art.require_artifacts(project, [f"{state['feature_dir']}/{phase}.md"])
    if phase == "analyze":
        try:
            data = art.read_json(run / "analysis.json")
        except art.ArtifactError as exc:
            return [str(exc)]
        return art.validate_analysis(data)
    if phase == "analyze-fix":
        before = entry.get("baseline") or {}
        changed = any(_file_digest(_feature_path(project, state, name)) != digest
                      for name, digest in before.items())
        return [] if changed else ["analyze-fix did not change spec.md, plan.md or tasks.md."]
    if phase in ("implement", "review-fix"):
        base = entry.get("baseline_fingerprint")
        if base is None or not state["git"]["enabled"]:
            return []
        if gitops.fingerprint(project) == base:
            return [f"{step_id} produced no changes in the working tree."]
        return []
    if phase == "review":
        n = entry["iteration"]
        try:
            data = art.read_json(run / f"review-{n}.json")
        except art.ArtifactError as exc:
            return [str(exc)]
        earlier = review_documents(project, state, n - 1)
        if len(earlier) != n - 1:
            return [f"Review {n} cannot be checked: an earlier review file is missing."]
        normalized, errors = fd.validate_review(data, n, earlier)
        if errors:
            return errors
        (run / f"review-{n}.json").write_text(json.dumps(normalized, indent=2) + "\n", encoding="utf-8")
        return []
    if phase == COMMIT_STEP:
        return art.read_commit_message(run / art.COMMIT_MESSAGE_FILE)[1]
    return []


def _expected_artifacts(state, entry):
    """Outputs the helper itself knows this step produces (project-relative paths)."""
    feature, run = state.get("feature_dir"), st.rel_run_dir(state["run_id"])
    phase = entry["phase"]
    if phase in ("specify", "clarify") and entry["step"] != "ask" and feature:
        return [f"{feature}/spec.md"]
    if phase == "clarify" and entry["step"] == "ask":
        return [f"{run}/clarify-questions.json"]
    if phase in ("plan", "tasks") and feature:
        return [f"{feature}/{phase}.md"]
    if phase == "analyze":
        return [f"{run}/analysis.json"]
    if phase == "review":
        return [f"{run}/review-{entry['iteration']}.json"]
    if phase == COMMIT_STEP:
        return [f"{run}/{art.COMMIT_MESSAGE_FILE}"]
    return []


def _artifact_list(project, state, entry, claimed):
    """Verified outputs first, then the agent's claims that point at existing files."""
    out = list(_expected_artifacts(state, entry))
    root = Path(project).resolve()
    for claim in claimed:
        path = (root / claim).resolve()  # an absolute claim stays absolute here
        if path == root or root not in path.parents or not path.exists():
            continue
        rel = path.relative_to(root).as_posix()
        if rel not in out:
            out.append(rel)
    return out


def _switch_branch(project, state):
    name = Path(state["feature_dir"]).name
    if state["git"]["enabled"]:
        state["git"]["branch"] = gitops.switch_branch(project, name)


def record_step(project, run_id, step_id):
    project = Path(project)
    state = st.load_state(project, run_id)
    entry = st.get_phase(state, step_id)
    if entry is None:
        return {"ok": False, "step_id": step_id, "status": "unknown",
                "error": f"Unknown step '{step_id}'."}
    if entry["status"] in DONE:
        return {"ok": True, "step_id": step_id, "status": entry["status"], "artifacts": entry["artifacts"]}
    if entry["status"] != "running":
        return {"ok": False, "step_id": step_id, "status": entry["status"],
                "error": f"Step '{step_id}' is {entry['status']}; it was not started."}

    if entry["step"] == "answer":
        return _record_answers(project, state, entry)

    try:
        result = art.load_phase_result(project / entry["result_file"], step_id)
    except art.ArtifactError as exc:
        message = str(exc)
        if message.startswith("File not found"):
            message = f"The step did not write its result file ({entry['result_file']})."
        return _fail_step(project, state, entry, message)
    if result["status"] == "failed":
        return _fail_step(project, state, entry, result["error"].strip())
    try:
        errors = _verify(project, state, entry)
    except (gitops.GitError, OSError, ValueError) as exc:  # ValueError covers undecodable files
        return _fail_step(project, state, entry, f"Cannot verify {step_id}: {exc}")
    if errors:
        return _fail_step(project, state, entry, " ".join(errors))

    entry["decisions"] = list(result["decisions"])
    entry["skipped_hooks"] = list(result["skipped_hooks"])
    entry["summary"] = result["summary"]
    if entry["phase"] == "specify":
        state["feature_dir"] = _feature_dir_from_json(project)
        try:
            _switch_branch(project, state)
        except gitops.GitError as exc:
            return _fail_step(project, state, entry, f"Cannot switch to the feature branch: {exc}")
    elif entry["phase"] == "review-fix":
        state["review_loop"]["fix_passes_done"] += 1
    try:
        entry["artifacts"] = _artifact_list(project, state, entry, result["artifacts"])
    except OSError as exc:
        return _fail_step(project, state, entry, f"Cannot check the artifacts of {step_id}: {exc}")
    st.set_phase_status(state, step_id, "succeeded")
    st.save_state(project, state)
    return {"ok": True, "step_id": step_id, "status": "succeeded", "artifacts": entry["artifacts"]}


def _record_answers(project, state, entry):
    run = _run_dir(project, state)
    questions = _questions(project, state)
    try:
        data = art.read_json(run / "clarify-answers.json")
    except art.ArtifactError as exc:
        return {"ok": False, "step_id": entry["id"], "status": "running", "error": str(exc)}
    errors = art.validate_answers(data, questions)
    if errors:  # the driver can fix the answers and call record again
        return {"ok": False, "step_id": entry["id"], "status": "running", "error": " ".join(errors)}
    entry["artifacts"] = [f"{st.rel_run_dir(state['run_id'])}/clarify-answers.json"]
    st.set_phase_status(state, entry["id"], "succeeded")
    st.save_state(project, state)
    return {"ok": True, "step_id": entry["id"], "status": "succeeded", "artifacts": entry["artifacts"]}


# --- resuming ------------------------------------------------------------------------

def resume_run(project, run_id=None):
    """Prepare a failed or interrupted run to continue from its first unfinished step."""
    project = Path(project)
    state = st.select_resumable(project, run_id)
    failed_step = (state.get("failure") or {}).get("step_id")
    if state["status"] == "failed":
        st.set_run_status(state, "running")
    for entry in state["phases"]:
        if entry["status"] == "running" or (entry["status"] == "failed" and entry["id"] == failed_step):
            st.set_phase_status(state, entry["id"], "pending")
    pending = [e["id"] for e in state["phases"] if e["status"] == "pending"]
    if pending:
        resume_from = pending[0]
    else:
        kind, value = _plan_next(project, state)
        resume_from = value.step_id if kind == "step" else "finalize"
    st.save_state(project, state)
    return {"ok": True, "run_id": state["run_id"], "resume_from": resume_from}
