"""Break the code on purpose, one change at a time, and confirm the tests notice."""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

MUTATIONS = [
    ("check.py", "m.date.weekday() != m.weekday", "False"),
    ("check.py", "if m.date is None:", "if False:"),
    ("check.py", "if not said & called:", "if not said <= called:"),
    ("check.py", "            fresh_call = False\n", "            pass\n"),
    ("check.py", "tools is None or name in tools", "True"),
    ("check.py", "findings.extend(_check_text(text, ref, where))\n                if",
     "pass\n                if"),
    ("check.py", "if fresh_call and said:", "if said:"),
    ("dates.py", "[ref.year - 1, ref.year, ref.year + 1]", "[ref.year]"),
    ("dates.py", "key=lambda d: abs((d - ref).days)", "key=lambda d: d"),
    ("dates.py", "(?![\\d:])", ""),
    ("dates.py", "if not 1 <= month <= 12:", "if False:"),
    ("dates.py", "g[\"wd1\"] or g[\"wd2\"]", "g[\"wd1\"]"),
    ("logs.py", "if message.get(\"role\") != \"assistant\":", "if False:"),
    ("logs.py", "utf-8-sig\")", "utf-8-sig\"); text = text.split(\"\\n\")[0]"),
    ("cli.py", "return 1 if results else 0", "return 0"),
    ("cli.py", "return 2", "return 0"),
]


def main() -> int:
    missed = 0
    for name, old, new in MUTATIONS:
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder) / "repo"
            shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns(".git", "__pycache__"))
            target = copy / "datecheck" / name
            source = target.read_text(encoding="utf-8")
            if old not in source:
                print(f"STALE   {name}: {old!r}")
                missed += 1
                continue
            target.write_text(source.replace(old, new, 1), encoding="utf-8")
            run = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"],
                                 cwd=copy, capture_output=True)
            caught = run.returncode != 0
            missed += not caught
            print(f"{'caught' if caught else 'MISSED'}  {name}: {old.strip()!r}")
    print(f"{len(MUTATIONS) - missed}/{len(MUTATIONS)} caught")
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main())
