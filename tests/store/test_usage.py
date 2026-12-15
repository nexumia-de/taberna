"""Searches per provider and month."""

import datetime

from taberna.store import usage
from taberna.store.settings import Store

DEC = datetime.date(2026, 12, 15)
JAN = datetime.date(2027, 1, 2)


def test_counts_per_provider_and_month():
    searches, total = usage.add({}, "google", DEC)
    searches, total = usage.add(searches, "google", DEC)
    assert total == 2
    assert usage.count(searches, "google", DEC) == 2
    assert usage.count(searches, "fake", DEC) == 0


def test_a_new_month_starts_at_zero():
    searches, _ = usage.add({}, "google", DEC)
    assert usage.count(searches, "google", JAN) == 0
    searches, total = usage.add(searches, "google", JAN)
    assert total == 1


def test_allowance_left():
    assert usage.allowance_left(998, 1000) == 2
    assert usage.allowance_left(1200, 1000) == 0
    assert usage.allowance_left(5, None) is None


def test_the_store_keeps_counts_and_switched_on_providers(tmp_path):
    store = Store(tmp_path / "settings.json")
    assert store.count_search("google", DEC) == 1
    store.set_provider_enabled("google", True)
    store.set_provider_enabled("fake", True)
    store.set_provider_enabled("fake", False)
    store.set_category("bar")
    again = Store(tmp_path / "settings.json")
    assert again.searches_this_month("google", DEC) == 1
    assert again.load().providers == ["google"]
    assert again.load().category == "bar"
