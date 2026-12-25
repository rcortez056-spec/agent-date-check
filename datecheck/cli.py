import argparse
import datetime as dt
import json
import sys
from dataclasses import asdict
from pathlib import Path

from .check import check
from .logs import LogError, load


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="datecheck", description="Catch wrong dates in AI agent logs.")
    parser.add_argument("logs", nargs="+", type=Path, help="JSON or JSONL log files")
    parser.add_argument("--today", type=dt.date.fromisoformat,
                        help="date of the conversation, YYYY-MM-DD")
    parser.add_argument("--tool", action="append",
                        help="compare messages only against this tool (repeatable)")
    parser.add_argument("--json", action="store_true", help="print JSON")
    args = parser.parse_args(argv)

    results, bad = [], False
    for path in args.logs:
        try:
            events, started = load(path)
        except LogError as exc:
            print(f"error: {exc}", file=sys.stderr)
            bad = True
            continue
        ref = args.today or started or dt.date.today()
        for f in check(events, ref, set(args.tool) if args.tool else None):
            results.append({"file": str(path), **asdict(f)})

    if args.json:
        print(json.dumps(results, indent=2))
    else:
        for r in results:
            print(f"{r['file']}: {r['where']}: {r['kind']}: {r['detail']}")
        print(f"{len(results)} problem(s) in {len(args.logs)} file(s)")
    if bad:
        return 2
    return 1 if results else 0
