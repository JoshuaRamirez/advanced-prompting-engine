"""ape-lean: read a prompt's lean from the command line.

    echo '{"prompt": "clear unblocked work", "context": ["..."]}' | ape-lean
    ape-lean --text "clear unblocked work" --mode raw
    ape-lean --text "..." --context-file context.jsonl --mode model --expander "my-llm --stdin"

Input on stdin (when --text is not given) is a JSON object:
    {"prompt": str, "context": [str | {"text", "source", "kind"}], "mode": "raw|retrieval|model",
     "hints": {...}, "expander": "command line", "max_context_chars": int}
Output is one JSON object on stdout (see read_lean), or with --line just the line.
Exit 0 on a reading, 2 on bad input.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from advanced_prompting_engine.lean.context import CommandExpander, JsonlContextProvider
from advanced_prompting_engine.lean.core import read_lean


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="ape-lean", description="Read which dimensions a prompt leans on.")
    ap.add_argument("--text", help="the prompt (otherwise a JSON request is read from stdin)")
    ap.add_argument("--mode", choices=["raw", "retrieval", "model"], help="expansion mode (default retrieval)")
    ap.add_argument("--context-file", type=Path, help="JSON Lines file of context items")
    ap.add_argument("--expander", help="command for model mode; reads stdin, writes the expansion")
    ap.add_argument("--expander-timeout", type=float, default=60.0)
    ap.add_argument("--line", action="store_true", help="print only the one-line reading")
    args = ap.parse_args(argv)

    if args.text is not None:
        request: dict = {"prompt": args.text}
    else:
        try:
            request = json.loads(sys.stdin.read() or "{}")
        except json.JSONDecodeError as exc:
            print(json.dumps({"status": "error", "message": f"stdin is not JSON: {exc.msg}"}))
            return 2
        if not isinstance(request, dict) or not isinstance(request.get("prompt"), str):
            print(json.dumps({"status": "error", "message": "request needs a string 'prompt'"}))
            return 2

    mode = args.mode or request.get("mode") or "retrieval"
    providers = [JsonlContextProvider(args.context_file)] if args.context_file else None
    expander_cmd = args.expander or request.get("expander")
    expander = CommandExpander(expander_cmd, timeout_s=args.expander_timeout) if expander_cmd else None

    try:
        result = read_lean(
            request["prompt"],
            context=request.get("context"),
            mode=mode,
            providers=providers,
            hints=request.get("hints"),
            expander=expander,
            max_context_chars=request.get("max_context_chars"),
        )
    except (ValueError, TypeError) as exc:
        print(json.dumps({"status": "error", "message": str(exc)}))
        return 2

    print(result["line"] if args.line else json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
