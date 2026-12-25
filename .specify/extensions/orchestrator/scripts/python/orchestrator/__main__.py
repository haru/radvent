"""Command line entry point: ``python3 -m orchestrator <subcommand>``.

Every subcommand prints exactly one JSON object on stdout. Exit codes:
0 success, 1 validation error or refusal (reason in the JSON), 2 internal error.
"""

import argparse
import json
import sys
import traceback
from pathlib import Path

from . import finalize, gitops, machine, preflight, prompts
from . import state as st

EXT_ROOT = Path(__file__).resolve().parents[3]


class CliError(Exception):
    """A refusal or validation failure that is reported as JSON with exit code 1."""

    def __init__(self, message, **extra):
        super().__init__(message)
        self.extra = extra


_KNOWN_ERRORS = (st.StateError, gitops.GitError, prompts.PromptError)


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise CliError(f"Invalid arguments: {message}")


def build_parser():
    parser = _Parser(prog="orchestrator", description="speckit-orchestrator helper")
    sub = parser.add_subparsers(dest="command", parser_class=_Parser)
    sub.required = True

    p = sub.add_parser("preflight", help="check the project before a run")
    p.add_argument("--resume", action="store_true", help="skip the clean working tree check")

    p = sub.add_parser("init-run", help="run preflight and create a run")
    p.add_argument("--description", required=True)

    p = sub.add_parser("next", help="decide the next action of a run")
    p.add_argument("--run", required=True)

    p = sub.add_parser("record", help="record the result of a step")
    p.add_argument("--run", required=True)
    p.add_argument("--step", required=True)

    p = sub.add_parser("finalize", help="write the summary and settle the run")
    p.add_argument("--run", required=True)

    p = sub.add_parser("resume", help="pick a run to resume")
    p.add_argument("--run")

    p = sub.add_parser("status", help="show a run (read only)")
    p.add_argument("--run")
    return parser


def _cmd_preflight(project, args):
    return preflight.run_preflight(project, EXT_ROOT, resume=args.resume)


def _cmd_init_run(project, args):
    return preflight.init_run(project, EXT_ROOT, args.description)


def _cmd_next(project, args):
    return machine.next_action(project, EXT_ROOT, args.run)


def _cmd_record(project, args):
    return machine.record_step(project, args.run, args.step)


def _cmd_finalize(project, args):
    try:
        return finalize.finalize_run(project, args.run)
    except finalize.FinalizeError as exc:
        raise CliError(str(exc))


def _cmd_resume(project, args):
    return machine.resume_run(project, args.run)


def _cmd_status(project, args):
    if args.run:
        return st.status_view(st.load_state(project, args.run))
    skipped = []
    runs = st.list_runs(project, skipped)
    if not runs:
        hint = f" (unreadable runs skipped: {', '.join(skipped)})" if skipped else ""
        raise CliError("No runs found." + hint)
    return st.status_view(runs[-1])


HANDLERS = {
    "preflight": _cmd_preflight,
    "init-run": _cmd_init_run,
    "next": _cmd_next,
    "record": _cmd_record,
    "finalize": _cmd_finalize,
    "resume": _cmd_resume,
    "status": _cmd_status,
}


def run(argv, project=None):
    """Execute one subcommand; return ``(payload, exit_code)``."""
    project = Path(project) if project else Path.cwd()
    try:
        args = build_parser().parse_args(argv)
        payload = HANDLERS[args.command](project, args)
        code = 0 if payload.get("ok", True) else 1
        return payload, code
    except _KNOWN_ERRORS as exc:
        payload = {"ok": False, "error": str(exc), "errors": [str(exc)]}
        return payload, 1
    except CliError as exc:
        payload = {"ok": False, "error": str(exc), "errors": [str(exc)]}
        payload.update(exc.extra)
        return payload, 1
    except Exception as exc:  # unexpected: report as JSON, exit 2
        sys.stderr.write(traceback.format_exc())
        return {"ok": False, "error": f"internal error: {exc}", "errors": [f"internal error: {exc}"]}, 2


def main(argv=None):
    payload, code = run(sys.argv[1:] if argv is None else argv)
    sys.stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")
    return code


if __name__ == "__main__":
    sys.exit(main())
