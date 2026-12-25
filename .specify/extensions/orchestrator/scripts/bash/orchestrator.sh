#!/usr/bin/env bash
# Thin wrapper: find python3 >= 3.9 and run the orchestrator helper.
# Usage: orchestrator.sh <subcommand> [options]   (run from the project root)

set -u

# Errors here must still follow the helper contract: one JSON object on stdout, exit 2.
die() {
  printf '{"ok": false, "error": "%s", "errors": ["%s"]}\n' "$1" "$1"
  exit 2
}

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)" || die "Cannot locate the orchestrator scripts directory."
py_dir="$(cd "$script_dir/../python" && pwd)" || die "The helper sources are missing: $script_dir/../python"

find_python() {
  local candidate
  for candidate in python3 python3.14 python3.13 python3.12 python3.11 python3.10 python3.9 python; do
    if command -v "$candidate" >/dev/null 2>&1 &&
       "$candidate" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' >/dev/null 2>&1; then
      echo "$candidate"
      return 0
    fi
  done
  return 1
}

if ! py="$(find_python)"; then
  msg="python3 >= 3.9 is required but was not found on PATH. Install Python 3.9 or newer and retry."
  printf '{"ok": false, "error": "%s", "errors": ["%s"]}\n' "$msg" "$msg"
  exit 1
fi

PYTHONPATH="$py_dir${PYTHONPATH:+:$PYTHONPATH}" PYTHONDONTWRITEBYTECODE=1 exec "$py" -m orchestrator "$@"
