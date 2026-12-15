"""Searches per provider and calendar month, kept to stay in a free allowance.

Pure functions on the `searches` mapping of the settings; the month is the
local calendar month (Google counts by its own billing month, so this is a
guide, not Google's number).
"""

import datetime


def month(today: datetime.date | None = None) -> str:
    return (today or datetime.date.today()).strftime("%Y-%m")


def count(searches: dict[str, dict], provider_id: str, today: datetime.date | None = None) -> int:
    entry = searches.get(provider_id) or {}
    if entry.get("month") != month(today):
        return 0
    return int(entry.get("count", 0))


def add(
    searches: dict[str, dict], provider_id: str, today: datetime.date | None = None
) -> tuple[dict[str, dict], int]:
    """A copy with one more search of the provider, and the new total."""
    total = count(searches, provider_id, today) + 1
    updated = dict(searches)
    updated[provider_id] = {"month": month(today), "count": total}
    return updated, total


def allowance_left(used: int, free: int | None) -> int | None:
    """Searches left in the free allowance; None when the provider has none."""
    if free is None:
        return None
    return max(free - used, 0)
