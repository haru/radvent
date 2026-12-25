"""Severity normalization and the fixed fix-eligibility rules (FR-009)."""

import re

REVIEW_SEVERITIES = ("critical", "high", "medium", "low", "info", "unknown")
# Constants on purpose: the threshold is not configurable.
REVIEW_FIX_ELIGIBLE = frozenset({"critical", "high", "medium", "unknown"})
ANALYZE_SEVERITIES = ("CRITICAL", "HIGH", "MEDIUM", "LOW")
ANALYZE_FIX_ELIGIBLE = frozenset({"CRITICAL"})


def normalize_review_severity(value):
    """Map any value to a review severity; unknown or missing becomes ``unknown``."""
    if isinstance(value, str):
        candidate = value.strip().lower()
        if candidate in REVIEW_SEVERITIES:
            return candidate
    return "unknown"


def is_fix_eligible(severity):
    return normalize_review_severity(severity) in REVIEW_FIX_ELIGIBLE


def review_fix_targets(findings):
    return [f for f in findings if is_fix_eligible(f.get("severity"))]


def analyze_fix_targets(findings):
    return [
        f for f in findings
        if isinstance(f.get("severity"), str) and f["severity"].strip().upper() in ANALYZE_FIX_ELIGIBLE
    ]


# --- review-<n>.json: validation, id carry-over and classification -----------------

def non_empty_str(value):
    return isinstance(value, str) and value.strip() != ""


def validate_review(data, iteration, earlier_reviews=()):
    """Validate a ``review-<n>.json`` document (contracts/findings.md).

    ``earlier_reviews`` are the already accepted documents of iterations 1..n-1, oldest
    first. Returns ``(normalized, errors)``; ``normalized`` has every severity mapped to
    a known value and is ``None`` when there are errors.
    """
    if not isinstance(data, dict):
        return None, ["Review file must be a JSON object."]
    errors = []
    if data.get("schema_version") != "1":
        errors.append("schema_version must be '1'.")
    if data.get("iteration") != iteration or isinstance(data.get("iteration"), bool):
        errors.append(f"iteration must be {iteration}.")
    if data.get("mode") not in ("extension", "builtin"):
        errors.append("mode must be 'extension' or 'builtin'.")
    raw_findings = data.get("findings")
    if not isinstance(raw_findings, list):
        return None, errors + ["'findings' must be a list."]

    findings, ids = [], set()
    for i, item in enumerate(raw_findings):
        where = f"findings[{i}]"
        if not isinstance(item, dict):
            errors.append(f"{where} must be an object.")
            continue
        fid = item.get("id")
        if not non_empty_str(fid):
            errors.append(f"{where}.id must be a non-empty string.")
            continue
        if fid in ids:
            errors.append(f"{where}.id {fid!r} is not unique.")
        ids.add(fid)
        for field in ("title", "description"):
            if not non_empty_str(item.get(field)):
                errors.append(f"{where}.{field} must be a non-empty string.")
        finding = dict(item)
        finding["severity"] = normalize_review_severity(item.get("severity"))
        findings.append(finding)

    previous = data.get("previous", [])
    if iteration > 1 and "previous" not in data:
        errors.append("'previous' is required from the second review on.")
    if not isinstance(previous, list):
        errors.append("'previous' must be a list.")
        previous = []
    states = {}
    for i, item in enumerate(previous):
        if not isinstance(item, dict) or not non_empty_str(item.get("id")) \
                or item.get("state") not in ("open", "resolved"):
            errors.append(f"previous[{i}] needs an 'id' and a 'state' of 'open' or 'resolved'.")
            continue
        states[item["id"]] = item["state"]

    if iteration > 1 and earlier_reviews:
        last = earlier_reviews[-1]
        expected = [f["id"] for f in review_fix_targets(last["findings"])]
        for fid in expected:
            if fid not in states:
                errors.append(f"'previous' must classify finding {fid} as open or resolved.")
        for fid, state in states.items():
            if state == "open" and fid not in ids:
                errors.append(f"Finding {fid} is marked open in 'previous' but missing from 'findings'.")
            if state == "resolved" and fid in ids:
                errors.append(f"Finding {fid} is marked resolved in 'previous' but still listed in 'findings'.")
        # Low/info findings are only reported, so an id may reappear for them.
        used = {f["id"] for review in earlier_reviews for f in review["findings"]
                if is_fix_eligible(f["severity"])}
        open_ids = {fid for fid, s in states.items() if s == "open"}
        for fid in ids:
            if fid in used and fid not in open_ids:
                errors.append(f"Finding id {fid} was used in an earlier review; new findings need unused ids.")

    if errors:
        return None, errors
    normalized = dict(data)
    normalized["findings"] = findings
    normalized["previous"] = [{"id": k, "state": v} for k, v in states.items()]
    return normalized, []


def classify_reviews(reviews):
    """Split findings of all reviews into ``unresolved``, ``fixed`` and ``reported`` lists.

    ``reviews`` are accepted review documents, oldest first. Only the last review decides
    what is still open.
    """
    if not reviews:
        return {"unresolved": [], "fixed": [], "reported": []}
    last = reviews[-1]
    last_ids = {f["id"] for f in last["findings"]}
    unresolved = review_fix_targets(last["findings"])
    fixed, reported, seen_fixed = [], {}, set()
    for review in reviews[:-1]:
        for f in review["findings"]:
            if is_fix_eligible(f["severity"]) and f["id"] not in last_ids and f["id"] not in seen_fixed:
                fixed.append(f)
                seen_fixed.add(f["id"])
    for review in reviews:
        for f in review["findings"]:
            if not is_fix_eligible(f["severity"]):
                reported[f["id"]] = f
    # A low/info id that was later reused for a fix-eligible finding belongs to that finding.
    taken = {f["id"] for f in unresolved} | seen_fixed
    return {"unresolved": unresolved, "fixed": fixed,
            "reported": [f for fid, f in reported.items() if fid not in taken]}


def next_finding_number(reviews):
    """One more than the highest number used by any finding id (``R-7`` -> 7) in ``reviews``."""
    highest = 0
    for review in reviews:
        for f in review.get("findings") or []:
            match = re.search(r"(\d+)$", str(f.get("id", "")))
            if match:
                highest = max(highest, int(match.group(1)))
    return highest + 1
