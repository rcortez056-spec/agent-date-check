"""Read agent logs into a flat list of events."""
import datetime as dt
import json
from pathlib import Path
from typing import Any, List, Optional, Tuple


class LogError(ValueError):
    pass


def _parse_arguments(raw: Any) -> Any:
    if isinstance(raw, str):
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return raw
    return raw


def _events(message: dict) -> List[tuple]:
    """Return ("say", text) and ("call", name, arguments) for one agent message."""
    if message.get("role") != "assistant":
        return []
    out: List[tuple] = []
    content = message.get("content")
    if isinstance(content, str):
        out.append(("say", content))
    elif isinstance(content, list):
        for block in content:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "text":
                out.append(("say", str(block.get("text", ""))))
            elif block.get("type") == "tool_use":
                out.append(("call", block.get("name", "?"), block.get("input")))
    for call in message.get("tool_calls") or []:
        fn = call.get("function", {}) if isinstance(call, dict) else {}
        out.append(("call", fn.get("name", "?"), _parse_arguments(fn.get("arguments"))))
    return out


def _stamp(value: Any) -> Optional[dt.date]:
    if isinstance(value, str):
        try:
            return dt.date.fromisoformat(value[:10])
        except ValueError:
            return None
    return None


def load(path: Path) -> Tuple[List[tuple], Optional[dt.date]]:
    """Read OpenAI or Anthropic style messages: a list, {"messages": [...]}, or JSONL."""
    try:
        text = Path(path).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        raise LogError(f"cannot read {path}: {exc}")
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        try:
            data = [json.loads(line) for line in text.splitlines() if line.strip()]
        except json.JSONDecodeError as exc:
            raise LogError(f"{path} is not JSON or JSONL: {exc}")
    started = None
    if isinstance(data, dict):
        started = _stamp(data.get("date") or data.get("timestamp"))
        data = data.get("messages", [data])
    if not isinstance(data, list) or not all(isinstance(m, dict) for m in data):
        raise LogError(f"{path} does not hold a list of messages")
    if not any("role" in m for m in data):
        raise LogError(f"{path} has no messages with a role")
    events: List[tuple] = []
    for message in data:
        if started is None:
            started = _stamp(message.get("timestamp") or message.get("date"))
        events.extend(_events(message))
    return events, started
