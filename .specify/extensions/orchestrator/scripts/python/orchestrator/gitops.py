"""Git operations: branch switch, clean check, fingerprints and the single final commit."""

import hashlib
import subprocess
from pathlib import Path


class GitError(Exception):
    """A git command failed."""


def _run(project, *args, check=True):
    proc = subprocess.run(
        ["git", *args], cwd=str(project), capture_output=True, text=True,
    )
    if check and proc.returncode != 0:
        raise GitError(f"git {' '.join(args)} failed: {proc.stderr.strip() or proc.stdout.strip()}")
    return proc


def is_git_repo(project):
    try:
        proc = _run(project, "rev-parse", "--git-dir", check=False)
    except OSError:
        return False
    return proc.returncode == 0


def head_commit(project):
    proc = _run(project, "rev-parse", "--verify", "-q", "HEAD", check=False)
    if proc.returncode != 0:
        return None
    return proc.stdout.strip() or None


def current_branch(project):
    proc = _run(project, "branch", "--show-current", check=False)
    return proc.stdout.strip() or None


def is_clean(project):
    return _run(project, "status", "--porcelain").stdout.strip() == ""


def info(project):
    """The ``git`` record stored in ``state.json``."""
    if not is_git_repo(project):
        return {"enabled": False, "base_commit": None, "branch": None, "commit": None,
                "skipped_reason": "not a git repository"}
    return {"enabled": True, "base_commit": head_commit(project), "branch": current_branch(project),
            "commit": None, "skipped_reason": None}


def switch_branch(project, name):
    """Check out ``name``, creating it if needed. Returns the branch, or None without Git."""
    if not is_git_repo(project):
        return None
    if current_branch(project) == name:
        return name
    exists = _run(project, "rev-parse", "--verify", "-q", f"refs/heads/{name}", check=False).returncode == 0
    _run(project, "checkout", *([name] if exists else ["-b", name]))
    return name


def commit_all(project, message):
    """Stage everything and make one commit. Returns the short hash, or None if nothing changed."""
    if not is_git_repo(project):
        return None
    _run(project, "add", "-A")
    if _run(project, "status", "--porcelain").stdout.strip() == "":
        return None
    _run(project, "commit", "-q", "-m", message)
    return _run(project, "rev-parse", "--short", "HEAD").stdout.strip()


def fingerprint(project):
    """Hash of the working tree changes (tracked and untracked), or None without Git."""
    if not is_git_repo(project):
        return None
    status = _run(project, "status", "--porcelain=v1", "-uall", "-z").stdout
    digest = hashlib.sha256(status.encode("utf-8", "surrogateescape"))
    for rel in sorted(_changed_paths(status)):
        path = Path(project) / rel
        digest.update(b"\0" + rel.encode("utf-8", "surrogateescape") + b"\0")
        try:
            if path.is_file():
                digest.update(hashlib.sha256(path.read_bytes()).digest())
        except OSError:
            digest.update(b"unreadable")  # a change we cannot read still differs from "no file"
    return digest.hexdigest()


def _changed_paths(status):
    """Paths from ``status --porcelain=v1 -z``; a rename or copy is followed by its origin path."""
    tokens = [t for t in status.split("\0") if t]
    paths, i = [], 0
    while i < len(tokens):
        code, rel = tokens[i][:2], tokens[i][3:]
        i += 1
        if "R" in code or "C" in code:
            i += 1  # origin path: it has no status prefix and is already part of the status hash
        paths.append(rel)
    return paths
