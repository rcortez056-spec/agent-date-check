# agent-date-check

[![CI](https://github.com/rcortez056-spec/agent-date-check/actions/workflows/ci.yml/badge.svg)](https://github.com/rcortez056-spec/agent-date-check/actions/workflows/ci.yml)

Your AI agent tells a customer "Tuesday, December 24". In 2026 that day is a Thursday. Or it books the 23rd and says the 24th. This tool reads the agent's logs and points at both.

## Try it

```bash
python -m datecheck examples/bad_booking.json
```

```
examples/bad_booking.json: step 2, message: wrong-weekday: "Tuesday, December 24": 2026-12-24 is a Thursday, not a Tuesday
examples/bad_booking.json: step 2, message: said-vs-called: agent said 2026-12-24 but its tool calls used 2026-12-23
2 problem(s) in 1 file(s)
```

Python 3.9+, standard library only, no API key.

## What it checks

| Kind | Meaning |
|---|---|
| `wrong-weekday` | The weekday does not match the date |
| `no-such-date` | The day does not exist, such as February 30 |
| `said-vs-called` | The first dated message after a tool call shares no date with what the agent sent its tools |

The first two run on the agent's messages and on its tool arguments.

## Options

```bash
python -m datecheck logs/*.json --today 2026-12-21   # date of the conversation
python -m datecheck log.json --tool create_booking   # compare against this tool only
python -m datecheck log.json --json
```

Logs are OpenAI or Anthropic style messages: a JSON list, `{"messages": [...]}` or JSONL.

A date written without a year is read as the year closest to the conversation date. That date comes from `--today`, else a `date` or `timestamp` in the log, else the day you run it. Pass `--today` for old logs.

Exit code: 0 clean, 1 problems found, 2 a file could not be read.

## Honest limits

- English only.
- It does not read relative dates such as "tomorrow" or "next Friday".
- Numbers such as `12/24` are read only next to a weekday, as month/day.
- It does not convert time zones.
- `said-vs-called` can raise a false alarm, for example when the message is about a different day than the call. Use `--tool` to narrow it.
- `said-vs-called` passes when any one date matches, so a message with one right date and one wrong date gets through.
- It is tested on written examples, not on production logs.

## Tests

```bash
python -m unittest discover -s tests
python scripts/mutation_check.py   # breaks the code on purpose; the tests must notice
```
