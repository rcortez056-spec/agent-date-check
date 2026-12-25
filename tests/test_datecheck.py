import contextlib
import datetime as dt
import io
import json
import tempfile
import unittest
from pathlib import Path

from datecheck.check import check
from datecheck.cli import main
from datecheck.dates import find
from datecheck.logs import LogError, load

REF = dt.date(2026, 12, 21)
ROOT = Path(__file__).resolve().parent.parent


def kinds(events, **kw):
    return [f.kind for f in check(events, REF, **kw)]


def say(text):
    return ("say", text)


def call(value, name="book"):
    return ("call", name, {"date": value})


class Finding(unittest.TestCase):
    def test_formats(self):
        for text in ["December 24, 2026", "Dec. 24th", "24 December",
                     "the 24th of December", "2026-12-24", "Thu 12/24"]:
            with self.subTest(text):
                self.assertEqual(find(text, REF)[0].date, dt.date(2026, 12, 24))

    def test_weekday_before_and_after(self):
        for text in ["Thursday, December 24", "Thu Dec 24",
                     "December 24 (Thursday)", "2026-12-24, Thursday"]:
            with self.subTest(text):
                self.assertEqual(find(text, REF)[0].weekday, 3)

    def test_year_is_closest_to_reference(self):
        self.assertEqual(find("January 5", REF)[0].date, dt.date(2027, 1, 5))
        self.assertEqual(find("December 1", dt.date(2027, 1, 3))[0].date,
                         dt.date(2026, 12, 1))

    def test_not_dates(self):
        for text in ["use 1/2 cup", "you may 2 times", "Marketing 12", "version 12.24",
                     "Sunday 14/30", "open Friday",
                     "December 2026", "call at 9:30", "Dec 9:30 shift"]:
            with self.subTest(text):
                self.assertEqual(find(text, REF), [])


class Checks(unittest.TestCase):
    def test_wrong_weekday(self):
        self.assertEqual(kinds([say("See you Tuesday, December 24.")]), ["wrong-weekday"])

    def test_right_weekday(self):
        self.assertEqual(kinds([say("See you Thursday, December 24.")]), [])

    def test_no_such_date(self):
        self.assertEqual(kinds([say("Due February 30.")]), ["no-such-date"])

    def test_leap_day_follows_the_year(self):
        self.assertEqual(kinds([say("February 29, 2028")]), [])
        self.assertEqual(kinds([say("February 29, 2027")]), ["no-such-date"])

    def test_tool_arguments_are_checked(self):
        self.assertEqual(kinds([call({"when": ["Monday, December 24"]})]), ["wrong-weekday"])

    def test_said_vs_called(self):
        self.assertEqual(kinds([call("2026-12-23"), say("Booked for December 24.")]),
                         ["said-vs-called"])

    def test_matching_date_passes(self):
        self.assertEqual(kinds([call("2026-12-24"), say("Booked for December 24.")]), [])

    def test_one_matching_date_is_enough(self):
        self.assertEqual(kinds([call("2026-12-24"),
                                say("Booked December 24. Cancel by December 22.")]), [])

    def test_message_before_call_is_not_compared(self):
        self.assertEqual(kinds([say("How about December 22?"), call("2026-12-24")]), [])

    def test_only_first_dated_message_is_compared(self):
        self.assertEqual(kinds([call("2026-12-24"), say("Booked December 24."),
                                say("We close December 31.")]), [])

    def test_message_without_date_waits(self):
        self.assertEqual(kinds([call("2026-12-23"), say("Done."),
                                say("See you December 24.")]), ["said-vs-called"])

    def test_tool_filter(self):
        events = [call("2026-12-23", "search"), say("December 24 is free.")]
        self.assertEqual(kinds(events, tools={"book"}), [])
        self.assertEqual(kinds(events), ["said-vs-called"])


    def test_iso_datetime_argument(self):
        self.assertEqual(kinds([call("2026-12-23T10:00:00"), say("December 24 at 10.")]),
                         ["said-vs-called"])


class Logs(unittest.TestCase):
    def write(self, text):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "log.json"
        path.write_text(text, encoding="utf-8")
        return path

    def test_anthropic_blocks(self):
        events, _ = load(self.write(json.dumps([{"role": "assistant", "content": [
            {"type": "text", "text": "hi"},
            {"type": "tool_use", "name": "book", "input": {"date": "2026-12-23"}}]}])))
        self.assertEqual([e[0] for e in events], ["say", "call"])

    def test_jsonl_and_timestamp(self):
        lines = [{"role": "user", "content": "x", "timestamp": "2026-12-21T09:00:00Z"},
                 {"role": "assistant", "content": "y"}]
        events, started = load(self.write("\n".join(map(json.dumps, lines))))
        self.assertEqual((events, started), ([("say", "y")], REF))

    def test_user_text_is_ignored(self):
        events, _ = load(self.write('[{"role": "user", "content": "Monday, December 24"}]'))
        self.assertEqual(events, [])

    def test_bad_input(self):
        for text in ["not json", "{}", '["a"]']:
            with self.subTest(text):
                with self.assertRaises(LogError):
                    load(self.write(text))


class Cli(unittest.TestCase):
    def run_cli(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = main(list(args))
        return code, out.getvalue()

    def test_bad_example(self):
        code, out = self.run_cli(str(ROOT / "examples/bad_booking.json"), "--json")
        self.assertEqual(code, 1)
        self.assertEqual([r["kind"] for r in json.loads(out)],
                         ["wrong-weekday", "said-vs-called"])

    def test_good_example(self):
        self.assertEqual(self.run_cli(str(ROOT / "examples/good_booking.json"))[0], 0)

    def test_missing_file(self):
        self.assertEqual(self.run_cli("nope.json")[0], 2)


if __name__ == "__main__":
    unittest.main()
