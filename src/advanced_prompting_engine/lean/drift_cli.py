"""ape-drift: measure how far writing has drifted from its brief, from the command line.

    ape-drift --brief-file brief.md --writing-file draft.md
    ape-drift --brief "..." --writing "..." --line
    echo '{"brief": "...", "writing": "..."}' | ape-drift --max-drift 0.2

The output is one JSON object (see read_drift), or with --line just the line.

Two named checks turn the reading into a pass or a fail, for a caller that has to decide:

    --min-fit F     the writing fits the brief: fit >= F (fit runs from -1 to 1)
    --max-drift D   the writing has not drifted: drift <= D (drift runs from 0 to 1)

With a check, the output carries "checks": {name: {"limit", "value", "pass"}}.
Exit 0 on a reading whose checks pass, 1 when a check fails, 2 on bad input,
3 when there is no reading (a text has no known words, so fit and drift are None).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from advanced_prompting_engine.lean.drift import read_drift

EXIT_PASS, EXIT_FAIL, EXIT_BAD_INPUT, EXIT_NO_READING = 0, 1, 2, 3


def _error(message: str) -> int:
    print(json.dumps({"status": "error", "message": message}))
    return EXIT_BAD_INPUT


def _text(inline: str | None, path: Path | None, name: str, request: dict) -> str | None:
    if inline is not None and path is not None:
        raise ValueError(f"give --{name} or --{name}-file, not both")
    if path is not None:
        return path.read_text(encoding="utf-8")
    if inline is not None:
        return inline
    value = request.get(name)
    return value if isinstance(value, str) else None


def checks_of(result: dict, min_fit: float | None, max_drift: float | None) -> dict:
    """The named checks asked for, each with its limit, the value read and whether it passed.

    A check on a text with no reading has value None and pass None: neither passed nor failed.
    """
    checks: dict = {}
    if min_fit is not None:
        fit = result["fit"]
        checks["fit"] = {"limit": min_fit, "value": fit, "pass": None if fit is None else fit >= min_fit}
    if max_drift is not None:
        drift = result["drift"]
        checks["drift"] = {"limit": max_drift, "value": drift, "pass": None if drift is None else drift <= max_drift}
    return checks


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="ape-drift", description="Measure how far writing has drifted from its brief.")
    ap.add_argument("--brief", help="the brief, inline")
    ap.add_argument("--brief-file", type=Path, help="file holding the brief")
    ap.add_argument("--writing", help="the writing, inline")
    ap.add_argument("--writing-file", type=Path, help="file holding the writing")
    ap.add_argument("--min-fit", type=float, help="check: fail when fit is below this")
    ap.add_argument("--max-drift", type=float, help="check: fail when drift is above this")
    ap.add_argument("--line", action="store_true", help="print only the one-line reading")
    args = ap.parse_args(argv)

    request: dict = {}
    from_args = any(v is not None for v in (args.brief, args.brief_file, args.writing, args.writing_file))
    if not from_args:
        try:
            request = json.loads(sys.stdin.read() or "{}")
        except json.JSONDecodeError as exc:
            return _error(f"stdin is not JSON: {exc.msg}")
        if not isinstance(request, dict):
            return _error("stdin must be a JSON object with 'brief' and 'writing'")

    try:
        brief = _text(args.brief, args.brief_file, "brief", request)
        writing = _text(args.writing, args.writing_file, "writing", request)
    except (OSError, ValueError) as exc:
        return _error(str(exc))
    if brief is None or writing is None:
        return _error("give both a brief and a writing (as options or as a JSON object on stdin)")

    min_fit = args.min_fit if args.min_fit is not None else request.get("min_fit")
    max_drift = args.max_drift if args.max_drift is not None else request.get("max_drift")
    for name, value in (("min_fit", min_fit), ("max_drift", max_drift)):
        if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float))):
            return _error(f"{name} must be a number")

    result = read_drift(brief, writing)
    checks = checks_of(result, min_fit, max_drift)
    if checks:
        result["checks"] = checks

    if args.line:
        line = result["line"]
        if checks:
            line += "; " + ", ".join(
                f"{name} check {'unread' if c['pass'] is None else 'passed' if c['pass'] else 'failed'}"
                for name, c in checks.items()
            )
        print(line)
    else:
        print(json.dumps(result))

    if result["fit"] is None:
        return EXIT_NO_READING
    if any(c["pass"] is False for c in checks.values()):
        return EXIT_FAIL
    return EXIT_PASS


if __name__ == "__main__":
    sys.exit(main())
