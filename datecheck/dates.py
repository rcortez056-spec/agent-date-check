"""Find written dates in text."""
import datetime as dt
import re
from dataclasses import dataclass
from typing import List, Optional

MONTHS = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
          "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12}
WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday",
            "saturday", "sunday"]

_WD = (r"(?:Mon(?:day)?|Tue(?:s(?:day)?)?|Wed(?:nesday)?|Thu(?:r(?:s(?:day)?)?)?"
       r"|Fri(?:day)?|Sat(?:urday)?|Sun(?:day)?)")
_MON = (r"(?:January|February|March|April|May|June|July|August|September|October"
        r"|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept|Sep|Oct|Nov|Dec)")
_DAY = r"(?:[0-3]?\d)(?:st|nd|rd|th)?"
_DATE = (
    rf"(?:(?P<m1>{_MON})\b\.?\s+(?P<d1>{_DAY})(?![\d:])(?:,?\s+(?P<y1>(?:19|20)\d\d))?"
    rf"|(?P<d2>{_DAY})\s+(?:of\s+)?(?P<m2>{_MON})\b\.?(?:,?\s+(?P<y2>(?:19|20)\d\d))?"
    r"|(?P<y3>(?:19|20)\d\d)-(?P<m3>\d\d)-(?P<d3>\d\d))"
)
PATTERN = re.compile(
    rf"(?:\b(?P<wd1>{_WD})\b\.?,?\s+(?:the\s+)?)?"
    rf"(?<![\w/-]){_DATE}(?!\d)"
    rf"(?:\s*[,(]\s*(?:a\s+)?(?P<wd2>{_WD})\b\.?\)?)?"
)
# US numbers such as 12/24 are only read next to a weekday, to avoid fractions.
NUMERIC = re.compile(
    rf"\b(?P<wd>{_WD})\b\.?,?\s+(?P<m>\d{{1,2}})/(?P<d>\d{{1,2}})"
    r"(?:/(?P<y>(?:19|20)\d\d))?(?![\d/])"
)


@dataclass(frozen=True)
class Mention:
    text: str
    date: Optional[dt.date]   # None when that day does not exist
    weekday: Optional[int]    # Monday is 0
    year_written: bool


def _weekday(word: Optional[str]) -> Optional[int]:
    if not word:
        return None
    return next(i for i, n in enumerate(WEEKDAYS) if n.startswith(word.lower()[:3]))


def _build(month: int, day: int, year: Optional[int], ref: dt.date) -> Optional[dt.date]:
    """Without a written year, pick the year that puts the date closest to ref."""
    choices = []
    for y in ([year] if year else [ref.year - 1, ref.year, ref.year + 1]):
        try:
            choices.append(dt.date(y, month, day))
        except ValueError:
            pass
    return min(choices, key=lambda d: abs((d - ref).days)) if choices else None


def find(text: str, ref: dt.date) -> List[Mention]:
    found = []
    for m in PATTERN.finditer(text):
        g = m.groupdict()
        month_word = g["m1"] or g["m2"]
        if month_word:
            month = MONTHS[month_word[:3].lower()]
            day = int(re.match(r"\d+", g["d1"] or g["d2"]).group())
            year = g["y1"] or g["y2"]
        else:
            month, day, year = int(g["m3"]), int(g["d3"]), g["y3"]
        year = int(year) if year else None
        found.append((m.start(), Mention(
            m.group().strip(), _build(month, day, year, ref),
            _weekday(g["wd1"] or g["wd2"]), year is not None)))
    for m in NUMERIC.finditer(text):
        month, day = int(m["m"]), int(m["d"])
        if not 1 <= month <= 12:
            continue
        year = int(m["y"]) if m["y"] else None
        found.append((m.start(), Mention(
            m.group(), _build(month, day, year, ref), _weekday(m["wd"]),
            year is not None)))
    return [mention for _, mention in sorted(found, key=lambda p: p[0])]
