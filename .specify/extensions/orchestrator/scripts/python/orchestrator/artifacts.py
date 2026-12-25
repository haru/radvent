"""Artifact checks: existence, non-emptiness and the JSON contracts."""

import json
from pathlib import Path

from . import findings as fd

SCHEMA_VERSION = "1"


class ArtifactError(Exception):
    """An artifact is missing, unreadable or malformed."""


def is_non_empty(path):
    """True when ``path`` is a file with at least one non-whitespace byte."""
    path = Path(path)
    try:
        if not path.is_file():
            return False
        return bool(path.read_bytes().strip())
    except OSError:
        return False


def require_artifacts(project, rel_paths):
    """Return one error per artifact that is missing or empty."""
    errors = []
    for rel in rel_paths:
        if not is_non_empty(Path(project) / rel):
            errors.append(f"Expected artifact is missing or empty: {rel}")
    return errors


def read_json_or_none(path):
    """The parsed JSON file, or ``None`` when it is missing or unusable."""
    try:
        return read_json(path)
    except ArtifactError:
        return None


def read_json(path):
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise ArtifactError(f"File not found: {path.name}")
    except (OSError, UnicodeDecodeError) as exc:
        raise ArtifactError(f"Cannot read {path.name}: {exc}")
    try:
        return json.loads(text)
    except ValueError as exc:
        raise ArtifactError(f"{path.name} is not valid JSON: {exc}")


def validate_phase_result(data, step_id):
    """Validate a phase result file (contracts/phase-result.md). Returns error strings."""
    if not isinstance(data, dict):
        return ["Phase result must be a JSON object."]
    errors = []
    for field in ("schema_version", "step_id", "status", "summary", "artifacts",
                  "decisions", "skipped_hooks", "error"):
        if field not in data:
            errors.append(f"Phase result is missing required field '{field}'.")
    if errors:
        return errors
    if data["schema_version"] != SCHEMA_VERSION:
        errors.append(f"schema_version must be '{SCHEMA_VERSION}'.")
    if data["step_id"] != step_id:
        errors.append(f"step_id is {data['step_id']!r} but the step is {step_id!r}.")
    if data["status"] not in ("succeeded", "failed"):
        errors.append("status must be 'succeeded' or 'failed'.")
    if not fd.non_empty_str(data["summary"]):
        errors.append("summary must be a non-empty string.")
    if not isinstance(data["artifacts"], list) or not all(fd.non_empty_str(a) for a in data["artifacts"]):
        errors.append("artifacts must be a list of non-empty path strings.")
    if not isinstance(data["skipped_hooks"], list) or not all(isinstance(h, str) for h in data["skipped_hooks"]):
        errors.append("skipped_hooks must be a list of strings.")
    if not isinstance(data["decisions"], list):
        errors.append("decisions must be a list.")
    else:
        for i, item in enumerate(data["decisions"]):
            if not isinstance(item, dict):
                errors.append(f"decisions[{i}] must be an object.")
                continue
            for field in ("topic", "decision", "rationale"):
                if not fd.non_empty_str(item.get(field)):
                    errors.append(f"decisions[{i}].{field} must be a non-empty string.")
    if data["status"] == "failed" and not fd.non_empty_str(data["error"]):
        errors.append("error must be a non-empty string when status is 'failed'.")
    return errors


def load_phase_result(path, step_id):
    """Read and validate a phase result file. Raises :class:`ArtifactError`."""
    data = read_json(path)
    errors = validate_phase_result(data, step_id)
    if errors:
        raise ArtifactError("Invalid phase result: " + " ".join(errors))
    return data


# --- clarify, analyze and review JSON contracts (contracts/findings.md) ---------

MAX_QUESTIONS = 5


def _check_schema_version(data, errors):
    if data.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version must be '{SCHEMA_VERSION}'.")


def validate_questions(data):
    """Validate ``clarify-questions.json``. Returns error strings."""
    if not isinstance(data, dict):
        return ["clarify-questions.json must be a JSON object."]
    errors = []
    _check_schema_version(data, errors)
    questions = data.get("questions")
    if not isinstance(questions, list):
        return errors + ["'questions' must be a list."]
    if len(questions) > MAX_QUESTIONS:
        errors.append(f"At most {MAX_QUESTIONS} questions are allowed (got {len(questions)}).")
    seen = set()
    for i, q in enumerate(questions):
        where = f"questions[{i}]"
        if not isinstance(q, dict):
            errors.append(f"{where} must be an object.")
            continue
        qid = q.get("id")
        if not fd.non_empty_str(qid):
            errors.append(f"{where}.id must be a non-empty string.")
        elif qid in seen:
            errors.append(f"{where}.id {qid!r} is not unique.")
        else:
            seen.add(qid)
        for field in ("question", "recommended", "rationale"):
            if not fd.non_empty_str(q.get(field)):
                errors.append(f"{where}.{field} must be a non-empty string.")
        options = q.get("options", [])
        if not isinstance(options, list) or len(options) == 1 or len(options) > 4:
            errors.append(f"{where}.options must be empty or have 2 to 4 entries.")
            continue
        labels = []
        for j, opt in enumerate(options):
            if not isinstance(opt, dict) or not fd.non_empty_str(opt.get("label")) \
                    or not isinstance(opt.get("description", ""), str):
                errors.append(f"{where}.options[{j}] needs a non-empty 'label' and a 'description'.")
            else:
                labels.append(opt["label"])
        if labels and fd.non_empty_str(q.get("recommended")) and q["recommended"] not in labels:
            errors.append(f"{where}.recommended must equal one of the option labels.")
    return errors


def validate_answers(data, questions):
    """Validate ``clarify-answers.json`` against the list of questions."""
    if not isinstance(data, dict):
        return ["clarify-answers.json must be a JSON object."]
    errors = []
    _check_schema_version(data, errors)
    answers = data.get("answers")
    if not isinstance(answers, list):
        return errors + ["'answers' must be a list."]
    by_id = {}
    for i, a in enumerate(answers):
        if not isinstance(a, dict) or not fd.non_empty_str(a.get("id")):
            errors.append(f"answers[{i}] needs an 'id'.")
            continue
        if not fd.non_empty_str(a.get("answer")):
            errors.append(f"answers[{i}] ({a['id']}) needs a non-empty 'answer'.")
        if not isinstance(a.get("accepted_recommendation"), bool):
            errors.append(f"answers[{i}] ({a['id']}) needs a boolean 'accepted_recommendation'.")
        by_id[a["id"]] = a
    for q in questions:
        if q["id"] not in by_id:
            errors.append(f"Missing answer for question {q['id']}.")
    return errors


def validate_analysis(data):
    """Validate ``analysis.json``."""
    if not isinstance(data, dict):
        return ["analysis.json must be a JSON object."]
    errors = []
    _check_schema_version(data, errors)
    findings = data.get("findings")
    if not isinstance(findings, list):
        return errors + ["'findings' must be a list."]
    seen = set()
    for i, f in enumerate(findings):
        where = f"findings[{i}]"
        if not isinstance(f, dict):
            errors.append(f"{where} must be an object.")
            continue
        fid = f.get("id")
        if not fd.non_empty_str(fid):
            errors.append(f"{where}.id must be a non-empty string.")
        elif fid in seen:
            errors.append(f"{where}.id {fid!r} is not unique.")
        else:
            seen.add(fid)
        sev = f.get("severity")
        if not isinstance(sev, str) or sev.strip().upper() not in fd.ANALYZE_SEVERITIES:
            errors.append(f"{where}.severity must be {', '.join(fd.ANALYZE_SEVERITIES)}.")
        for field in ("title", "description"):
            if not fd.non_empty_str(f.get(field)):
                errors.append(f"{where}.{field} must be a non-empty string.")
    return errors


COMMIT_MESSAGE_FILE = "commit-message.txt"


def read_commit_message(path):
    """Return ``(message, errors)`` for a commit message file written by a phase agent.

    The message is normalized (trailing whitespace removed, at most one blank line in a row).
    Its first line is the subject and must be non-blank and must not start with ``#``.
    """
    try:
        text = Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:
        return None, [f"File not found: {path}"]
    except (OSError, ValueError) as exc:  # ValueError: not valid UTF-8
        return None, [f"Cannot read {path}: {exc}"]
    lines, blank = [], False
    for line in text.replace("\r\n", "\n").strip().split("\n"):
        line = line.rstrip()
        if not line:
            if not blank and lines:
                lines.append("")
            blank = True
            continue
        lines.append(line)
        blank = False
    if not lines:
        return None, [f"{Path(path).name} is empty."]
    if lines[0].startswith("#"):
        return None, [f"{Path(path).name}: the subject line must not start with '#'."]
    return "\n".join(lines), []
