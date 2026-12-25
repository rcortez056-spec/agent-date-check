"""The checks."""
import datetime as dt
from dataclasses import dataclass
from typing import Any, Iterator, List, Optional, Set

from .dates import WEEKDAYS, find


@dataclass(frozen=True)
class Finding:
    kind: str    # wrong-weekday, no-such-date, said-vs-called
    where: str
    detail: str


def _strings(value: Any) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from _strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from _strings(item)


def _day_name(number: int) -> str:
    return WEEKDAYS[number].capitalize()


def _check_text(text: str, ref: dt.date, where: str) -> List[Finding]:
    out = []
    for m in find(text, ref):
        if m.date is None:
            out.append(Finding("no-such-date", where, f'"{m.text}" is not a real date'))
        elif m.weekday is not None and m.date.weekday() != m.weekday:
            out.append(Finding(
                "wrong-weekday", where,
                f'"{m.text}": {m.date.isoformat()} is a {_day_name(m.date.weekday())}, '
                f"not a {_day_name(m.weekday)}"))
    return out


def check(events: List[tuple], ref: dt.date,
          tools: Optional[Set[str]] = None) -> List[Finding]:
    """Check what the agent said and what it sent to tools.

    tools limits the said-vs-called comparison to those tool names.
    """
    findings: List[Finding] = []
    called: Set[dt.date] = set()
    fresh_call = False
    for number, event in enumerate(events, 1):
        if event[0] == "call":
            _, name, arguments = event
            where = f"step {number}, tool {name}"
            for text in _strings(arguments):
                findings.extend(_check_text(text, ref, where))
                if tools is None or name in tools:
                    days = {m.date for m in find(text, ref) if m.date}
                    called |= days
                    fresh_call = fresh_call or bool(days)
            continue
        text = event[1]
        where = f"step {number}, message"
        findings.extend(_check_text(text, ref, where))
        said = {m.date for m in find(text, ref) if m.date}
        # Only the first dated message after a dated call is compared.
        if fresh_call and said:
            if not said & called:
                findings.append(Finding(
                    "said-vs-called", where,
                    f"agent said {', '.join(sorted(d.isoformat() for d in said))} "
                    f"but its tool calls used "
                    f"{', '.join(sorted(d.isoformat() for d in called))}"))
            fresh_call = False
    return findings
