"""Run state: the run directory, ``state.json`` and status transitions."""

import json
import os
import random
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path

SCHEMA_VERSION = "1"
STEP_KINDS = ("main", "ask", "answer", "record", "extension", "builtin")
REQUIRED_STATE_KEYS = ("schema_version", "run_id", "status", "description", "config", "review_mode",
                       "git", "feature_dir", "phases", "review_loop", "warnings", "failure")
RUN_STATUSES = ("running", "completed", "incomplete", "failed")
PHASE_STATUSES = ("pending", "running", "succeeded", "failed", "skipped")
TERMINAL_RUN_STATUSES = ("completed", "incomplete")
RUN_ID_RE = re.compile(r"^\d{8}-\d{6}-[0-9a-f]{4}$")

_RUN_TRANSITIONS = {
    "running": {"completed", "incomplete", "failed"},
    "failed": {"running"},
    "completed": set(),
    "incomplete": set(),
}
_PHASE_TRANSITIONS = {
    "pending": {"running", "skipped"},
    "running": {"succeeded", "failed", "pending"},
    "failed": {"pending"},
    "succeeded": set(),
    "skipped": set(),
}


class StateError(Exception):
    """Invalid run state or transition."""


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def new_run_id(now=None, rand=None):
    now = now or datetime.now(timezone.utc)
    rand = rand if rand is not None else "%04x" % random.randrange(0x10000)
    return f"{now.strftime('%Y%m%d-%H%M%S')}-{rand}"


def orchestrator_dir(project):
    return Path(project) / ".specify" / "orchestrator"


def runs_dir(project):
    return orchestrator_dir(project) / "runs"


def run_dir(project, run_id):
    return runs_dir(project) / run_id


def rel_run_dir(run_id):
    return f".specify/orchestrator/runs/{run_id}"


def ensure_orchestrator_gitignore(project):
    """Keep run state out of Git without touching the project's own .gitignore."""
    base = orchestrator_dir(project)
    base.mkdir(parents=True, exist_ok=True)
    ignore = base / ".gitignore"
    if not ignore.exists():
        ignore.write_text("*\n", encoding="utf-8")


def create_run(project, description, config, review_mode, git_info, warnings):
    description = (description or "").strip()
    if not description:
        raise StateError("Feature description is empty.")
    ensure_orchestrator_gitignore(project)
    run_id = new_run_id()
    while run_dir(project, run_id).exists():
        run_id = new_run_id()
    for sub in ("prompts", "results"):
        (run_dir(project, run_id) / sub).mkdir(parents=True, exist_ok=True)
    ts = now_iso()
    state = {
        "schema_version": SCHEMA_VERSION,
        "run_id": run_id,
        "status": "running",
        "description": description,
        "created_at": ts,
        "updated_at": ts,
        "config": config,
        "review_mode": review_mode,
        "git": git_info,
        "feature_dir": None,
        "phases": [],
        "review_loop": {
            "fix_passes_done": 0,
            "max_fix_iterations": config["review"]["max_fix_iterations"],
        },
        "warnings": list(warnings),
        "failure": None,
    }
    save_state(project, state)
    return state


def state_path(project, run_id):
    return run_dir(project, run_id) / "state.json"


def load_state(project, run_id):
    if not RUN_ID_RE.match(run_id or ""):
        raise StateError(f"Invalid run id: {run_id!r}")
    path = state_path(project, run_id)
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise StateError(f"Run {run_id} not found.")
    except (OSError, ValueError) as exc:
        raise StateError(f"Cannot read state of run {run_id}: {exc}")
    if not isinstance(state, dict):
        raise StateError(f"State of run {run_id} is not a JSON object.")
    missing = [key for key in REQUIRED_STATE_KEYS if key not in state]
    if missing:
        raise StateError(f"State of run {run_id} is incomplete (missing: {', '.join(missing)}).")
    if state["schema_version"] != SCHEMA_VERSION:
        raise StateError(f"Run {run_id} uses state schema {state['schema_version']!r}; "
                         f"this version supports {SCHEMA_VERSION!r}.")
    return state


def save_state(project, state):
    """Write ``state.json`` atomically (temp file + rename)."""
    state["updated_at"] = now_iso()
    target = state_path(project, state["run_id"])
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(target.parent), prefix=".state-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(state, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
        os.replace(tmp, target)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def get_phase(state, step_id):
    for entry in state["phases"]:
        if entry["id"] == step_id:
            return entry
    return None


def add_phase(state, step_id, phase, step, iteration=None, model="inherit"):
    if get_phase(state, step_id) is not None:
        raise StateError(f"Step {step_id} already exists.")
    if step not in STEP_KINDS:
        raise StateError(f"Unknown step kind {step!r} (valid: {', '.join(STEP_KINDS)}).")
    base = rel_run_dir(state["run_id"])
    entry = {
        "id": step_id,
        "phase": phase,
        "step": step,
        "iteration": iteration,
        "model": model,
        "status": "pending",
        "started_at": None,
        "finished_at": None,
        "prompt_file": f"{base}/prompts/{step_id}.md",
        "result_file": f"{base}/results/{step_id}.json",
        "artifacts": [],
        "decisions": [],
        "skipped_hooks": [],
        "summary": None,
        "baseline": None,              # analyze-fix: digests of spec/plan/tasks when the step started
        "baseline_fingerprint": None,  # implement / review-fix: working tree fingerprint at start
        "error": None,
    }
    state["phases"].append(entry)
    return entry


def set_phase_status(state, step_id, status, error=None):
    entry = get_phase(state, step_id)
    if entry is None:
        raise StateError(f"Unknown step {step_id}.")
    if status not in PHASE_STATUSES:
        raise StateError(f"Unknown step status {status!r}.")
    if status not in _PHASE_TRANSITIONS[entry["status"]]:
        raise StateError(f"Step {step_id}: cannot go from {entry['status']} to {status}.")
    entry["status"] = status
    if status == "running":
        entry["started_at"] = now_iso()
        entry["finished_at"] = None
    elif status in ("succeeded", "failed", "skipped"):
        entry["finished_at"] = now_iso()
    elif status == "pending":
        entry["started_at"] = None
        entry["finished_at"] = None
    entry["error"] = error if status == "failed" else None
    return entry


def set_run_status(state, status, failure=None):
    if status not in RUN_STATUSES:
        raise StateError(f"Unknown run status {status!r}.")
    if status not in _RUN_TRANSITIONS[state["status"]]:
        raise StateError(f"Run {state['run_id']}: cannot go from {state['status']} to {status}.")
    if failure is not None and status != "failed":
        raise StateError("A failure can only be recorded with status 'failed'.")
    if status == "failed" and failure is None:
        raise StateError("Status 'failed' requires a failure record.")
    state["status"] = status
    state["failure"] = failure if status == "failed" else None


def list_runs(project, skipped=None):
    """All readable runs, oldest first (run ids sort chronologically).

    Ids of runs whose ``state.json`` cannot be used are appended to ``skipped`` when given.
    """
    base = runs_dir(project)
    if not base.is_dir():
        return []
    runs = []
    for child in sorted(base.iterdir()):
        if RUN_ID_RE.match(child.name) and (child / "state.json").is_file():
            try:
                runs.append(load_state(project, child.name))
            except StateError:
                if skipped is not None:
                    skipped.append(child.name)
    return runs


def select_resumable(project, run_id=None):
    """The run to resume: ``run_id`` or the newest ``failed``/``running`` run."""
    if run_id:
        state = load_state(project, run_id)  # keep its own error: not found, invalid id, corrupt
    else:
        skipped = []
        candidates = [s for s in list_runs(project, skipped) if s["status"] in ("failed", "running")]
        if not candidates:
            hint = f" (unreadable runs skipped: {', '.join(skipped)})" if skipped else ""
            raise StateError("No resumable run found." + hint)
        state = candidates[-1]
    if state["status"] in TERMINAL_RUN_STATUSES:
        raise StateError(f"Run {state['run_id']} already finished with status {state['status']}.")
    return state


def status_view(state):
    """Read-only summary of a run, for the ``status`` subcommand."""
    return {
        "ok": True,
        "run_id": state["run_id"],
        "status": state["status"],
        "feature_dir": state["feature_dir"],
        "review_mode": state["review_mode"],
        "review_loop": state["review_loop"],
        "failure": state["failure"],
        "steps": [{"id": e["id"], "phase": e["phase"], "model": e["model"],
                   "status": e["status"], "error": e["error"]} for e in state["phases"]],
    }
