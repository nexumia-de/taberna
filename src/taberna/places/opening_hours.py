"""OpenStreetMap's `opening_hours` in words, for the place page.

Reads the simple forms most shops and restaurants use: rules separated
by ";", each with days (Mo-Su, PH) and times or "off"; a later rule
replaces an earlier one for its days, days no rule names are closed.
Everything else (months, weeks, school holidays, comments, sunset)
stays as it is written in OpenStreetMap: a wrong reading would be worse
than a raw one. Pure functions; nothing here knows the time.
"""

import re

DAYS = ("Mo", "Tu", "We", "Th", "Fr", "Sa", "Su")
DAY_NAMES = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
HOLIDAY = "PH"
CLOSED = "closed"
ALL_DAY = "open 24 hours"

_DAY = "(?:" + "|".join((*DAYS, HOLIDAY)) + ")"
_DAY_RANGE = rf"{_DAY}(?:\s*-\s*{_DAY})?"
_TIME = r"\d{1,2}:\d{2}\s*(?:-\s*\d{1,2}:\d{2}|\+)"
_RULE = re.compile(
    rf"(?:(?P<days>{_DAY_RANGE}(?:\s*,\s*{_DAY_RANGE})*)\s+)?"
    rf"(?P<times>off|closed|{_TIME}(?:\s*,\s*{_TIME})*)"
)


def in_words(value: str) -> str:
    """"Mon–Fri: 08:00–18:00", a line per group of days; `value` itself when
    it is not one of the simple forms."""
    raw = value.strip()
    if raw == "24/7":
        return ALL_DAY.capitalize()
    table: dict[str, str] = {}
    for rule in raw.split(";"):
        if not rule.strip():
            continue
        parsed = _rule(rule.strip())
        if parsed is None:
            return raw
        days, times = parsed
        table.update(dict.fromkeys(days, times))
    named = [day for day in DAYS if day in table]
    # "Sa,Su off" alone does not say that the other days are closed too.
    if len(named) < len(DAYS) and all(table[day] == CLOSED for day in named):
        return raw
    return "\n".join(_lines(table))


def _rule(rule: str) -> tuple[list[str], str] | None:
    found = _RULE.fullmatch(rule)
    if found is None:
        return None
    days = _days(found["days"]) if found["days"] else list(DAYS)
    times = _times(found["times"])
    return None if days is None or times is None else (days, times)


def _days(text: str) -> list[str] | None:
    days = []
    for part in text.split(","):
        first, _, last = (day.strip() for day in part.partition("-"))
        if not last:
            days.append(first)
        elif HOLIDAY in (first, last):
            return None
        else:
            # "Sa-Mo" goes over the end of the week.
            start, end = DAYS.index(first), DAYS.index(last)
            days += [DAYS[(start + k) % 7] for k in range((end - start) % 7 + 1)]
    return days


def _times(text: str) -> str | None:
    if text in ("off", "closed"):
        return CLOSED
    spans = []
    for part in text.split(","):
        opens, _, closes = (time.strip() for time in part.partition("-"))
        open_end = opens.endswith("+")
        start = _clock(opens.rstrip("+ "), 24)
        # "18:00-26:00" ends at 2 at night.
        end = None if open_end else _clock(closes, 48)
        if start is None or (end is None and not open_end):
            return None
        if not open_end and _minutes(closes) - _minutes(opens) > 24 * 60:
            return None
        if open_end:
            spans.append(f"from {start}")
        else:
            spans.append(ALL_DAY if (start, end) == ("00:00", "24:00") else f"{start}–{end}")
    return ", ".join(spans)


def _minutes(text: str) -> int:
    hour, minute = (int(part) for part in text.split(":"))
    return hour * 60 + minute


def _clock(text: str, last_hour: int) -> str | None:
    hour, minute = (int(part) for part in text.split(":"))
    if minute > 59 or hour * 60 + minute > last_hour * 60:
        return None
    if hour > 24 or (hour == 24 and minute):
        hour -= 24
    return f"{hour:02}:{minute:02}"


def _lines(table: dict[str, str]) -> list[str]:
    """Neighbouring days with the same times share a line."""
    groups: list[tuple[int, int, str]] = []
    for k, day in enumerate(DAYS):
        times = table.get(day, CLOSED)
        if groups and groups[-1][2] == times:
            groups[-1] = (groups[-1][0], k, times)
        else:
            groups.append((k, k, times))
    lines = []
    for first, last, times in groups:
        if (first, last) == (0, 6):
            name = "Every day"
        elif first == last:
            name = DAY_NAMES[first]
        else:
            name = f"{DAY_NAMES[first]}–{DAY_NAMES[last]}"
        lines.append(f"{name}: {times}")
    if HOLIDAY in table:
        lines.append(f"Public holidays: {table[HOLIDAY]}")
    return lines
