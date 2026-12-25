"""Pre-run checks: Spec Kit setup, integration, Python, config, Git and hooks."""

import re
import sys
from pathlib import Path

from . import artifacts as art
from . import config as cfg
from . import gitops
from . import state as st

PIPELINE_PHASES = ("specify", "clarify", "plan", "tasks", "analyze", "implement")
REQUIRED_TEMPLATES = ("spec-template.md", "plan-template.md", "tasks-template.md")
EMPTY_DESCRIPTION_MESSAGE = (
    'Feature description is empty. Usage: /speckit-orchestrator-run "<what to build>"'
)


def python_version():
    return tuple(sys.version_info[:3])


def _read_json(path, warnings=None):
    """Parsed JSON, or ``None``. A file that exists but cannot be used is reported in ``warnings``."""
    path = Path(path)
    try:
        return art.read_json(path)
    except art.ArtifactError as exc:
        if warnings is not None and path.exists():
            warnings.append(f"Ignoring {path.name}: {exc}")
        return None


def detect_integration(project):
    data = _read_json(Path(project) / ".specify" / "integration.json")
    if isinstance(data, dict):
        name = data.get("integration") or data.get("default_integration")
        if isinstance(name, str) and name:
            return name
    if (Path(project) / ".claude" / "skills").is_dir():
        return "claude"
    return None


def scan_mandatory_hooks(project):
    """Return ``[(event, command)]`` for enabled mandatory hooks on pipeline phases.

    ``.specify/extensions.yml`` uses block lists, which the restricted config parser
    does not read, so this is a small line scanner for just the fields needed.
    """
    path = Path(project) / ".specify" / "extensions.yml"
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    events = "|".join(PIPELINE_PHASES)
    event_re = re.compile(rf"^  ((?:before|after)_(?:{events})):\s*$")
    field_re = re.compile(r"^\s+(?:- )?([A-Za-z_]+):\s*(.*?)\s*(?:#.*)?$")
    in_hooks, event, item, items = False, None, None, []
    for raw in lines:
        if re.match(r"^\S", raw):
            in_hooks = raw.startswith("hooks:")
            event = None
            continue
        if not in_hooks:
            continue
        if re.match(r"^  \S", raw) and not raw.startswith("  -"):
            match = event_re.match(raw)
            event = match.group(1) if match else None
            item = None
            continue
        if event is None:
            continue
        if re.match(r"^\s*- ", raw):
            item = {"event": event}
            items.append(item)
        if item is not None:
            match = field_re.match(raw)
            if match:
                item[match.group(1)] = match.group(2).strip("'\"")
    found = []
    for it in items:
        if it.get("enabled", "true").lower() == "false":
            continue
        if it.get("optional", "true").lower() == "false" and it.get("command"):
            found.append((it["event"], it["command"]))
    return found


def run_preflight(project, ext_root, resume=False):
    project = Path(project)
    errors, warnings = [], []
    result = {
        "ok": False,
        "review_mode": "builtin",
        "git": {"enabled": False, "clean": True, "branch": None},
        "config": None,
        "warnings": warnings,
        "errors": errors,
    }

    if python_version() < (3, 9):
        errors.append("python3 >= 3.9 is required but found "
                      + ".".join(str(p) for p in python_version()) + ". Install a newer Python and retry.")

    specify = project / ".specify"
    if not specify.is_dir():
        errors.append(".specify/ not found. This is not a Spec Kit project. "
                      "Run 'specify init --here --integration claude' first.")
    else:
        for name in REQUIRED_TEMPLATES:
            if not (specify / "templates" / name).is_file():
                errors.append(f"Spec Kit template missing: .specify/templates/{name}. "
                              "Re-run 'specify init --here --integration claude'.")
        integration = detect_integration(project)
        if integration is None:
            errors.append("Could not determine the Spec Kit integration. "
                          "Run 'specify init --here --integration claude'.")
        elif integration != "claude":
            errors.append(f"Integration '{integration}' is not supported in v1 (Claude Code only).")

    try:
        config, config_errors = cfg.load_config(project, ext_root)
    except cfg.ConfigError as exc:
        config, config_errors = None, [str(exc)]
    for message in config_errors:
        errors.append(f"Invalid config: {message}")
    if not config_errors:
        result["config"] = config

    if gitops.is_git_repo(project):
        info = gitops.info(project)
        clean = gitops.is_clean(project)
        result["git"] = {"enabled": True, "clean": clean, "branch": info["branch"]}
        if not clean and not resume:
            errors.append("Working tree has uncommitted changes. Commit or stash them before starting a run.")

    result["review_mode"] = detect_review_mode(project, warnings)
    for event, command in scan_mandatory_hooks(project):
        warnings.append(f"Mandatory hook '{command}' on {event} may create extra commits.")

    result["ok"] = not errors
    return result


def detect_review_mode(project, warnings=None):
    """``extension`` when the review extension is installed, enabled and registered for Claude.

    An unusable extension registry means the built-in review is used; that is added to
    ``warnings`` (when given) so it does not happen silently.
    """
    registry = _read_json(Path(project) / ".specify" / "extensions" / ".registry", warnings)
    try:
        entry = registry["extensions"]["review"]
    except (TypeError, KeyError):
        return "builtin"
    if not isinstance(entry, dict) or entry.get("enabled") is not True:
        return "builtin"
    skill = Path(project) / ".claude" / "skills" / "speckit-review-run" / "SKILL.md"
    return "extension" if skill.is_file() else "builtin"


def init_run(project, ext_root, description):
    """Run preflight and, if it passes, create the run directory and ``state.json``."""
    if not (description or "").strip():
        return {"ok": False, "error": EMPTY_DESCRIPTION_MESSAGE, "errors": [EMPTY_DESCRIPTION_MESSAGE]}
    result = run_preflight(project, ext_root)
    if not result["ok"]:
        return {"ok": False, "error": result["errors"][0], "errors": result["errors"],
                "warnings": result["warnings"]}
    state = st.create_run(project, description, result["config"], result["review_mode"],
                          gitops.info(project), result["warnings"])
    return {"ok": True, "run_id": state["run_id"], "run_dir": st.rel_run_dir(state["run_id"]),
            "warnings": result["warnings"]}
