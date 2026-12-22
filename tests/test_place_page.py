"""The place page: its facts, missing fields, the score while hidden, and the two buttons."""

from dataclasses import replace
from unittest import mock

import pytest

gi = pytest.importorskip("gi")
try:
    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
except ValueError:
    pytest.skip("GTK or libadwaita typelibs missing", allow_module_level=True)

from gi.repository import Adw  # noqa: E402

from taberna.places import Place, Position  # noqa: E402
from taberna.rating import filters  # noqa: E402
from taberna.rating.filters import RankedPlace  # noqa: E402
from taberna.ui import place_page  # noqa: E402
from taberna.ui.place_page import PlacePage, fact_rows, score_note  # noqa: E402

FULL = Place(
    "f1",
    "Café Rosa",
    Position(48.137154, 11.576124),
    4.62,
    1234,
    "cafe",
    "Marienplatz 1, 80331 München",
    "Sample data",
    "https://example.org/place/f1",
)
BARE = Place("b1", "Nameless Corner", Position(48.1, 11.5), None, 0, "", "  ", "Sample data", "")


@pytest.fixture(autouse=True)
def adw():
    Adw.init()


def _titles(page):
    return [row.get_title() for row in page.rows]


def test_a_full_place_shows_every_fact_and_both_buttons():
    page = PlacePage(RankedPlace(FULL, 4.4, 350.0), "Invented sample data, not real places")
    assert fact_rows(RankedPlace(FULL, 4.4, 350.0)) == [
        ("Rating", "★ 4.6 of 5"),
        ("Ratings", "1,234"),
        ("Category", "Café"),
        ("Address", "Marienplatz 1, 80331 München"),
        ("Distance", "350 m"),
    ]
    assert _titles(page) == ["Rating", "Ratings", "Category", "Address", "Distance"]
    assert page.facts.get_description() == "Invented sample data, not real places"
    assert page.link_button.get_child().get_label() == "Open at Sample data"
    assert page.directions_uri == "geo:48.137154,11.576124"


def test_missing_fields_are_left_out_not_shown_empty():
    page = PlacePage(RankedPlace(BARE, None, None), "Invented sample data, not real places")
    assert fact_rows(RankedPlace(BARE, None, None)) == []
    assert page.rows == []
    assert page.link_button is None
    assert page.directions_button.get_label() == "Directions"
    assert page.facts.get_description() == "Invented sample data, not real places"


def test_no_score_while_it_is_hidden(monkeypatch):
    monkeypatch.setattr(filters, "SCORE_SHOWN", False)
    page = PlacePage(RankedPlace(FULL, 4.4, None), "A")
    assert page.score_badge is None
    assert score_note(RankedPlace(FULL, 4.4, None)) is None


def test_once_shown_the_score_has_a_badge_and_a_sentence(monkeypatch):
    monkeypatch.setattr(filters, "SCORE_SHOWN", True)
    page = PlacePage(RankedPlace(FULL, 4.4, None), "A")
    assert page.score_badge.get_label() == "4.4"
    assert score_note(RankedPlace(FULL, 4.4, None)) == (
        "Score corrected for the number of ratings; Sample data gives no star distribution"
    )
    with_histogram = RankedPlace(replace(FULL, histogram=(10, 20, 100, 400, 704)), 4.4, None)
    assert score_note(with_histogram) == "Score corrected for the number of ratings"


def test_directions_hand_the_geo_uri_to_the_system():
    page = PlacePage(RankedPlace(FULL, None, None), "A")
    with mock.patch.object(place_page.Gtk, "UriLauncher") as launcher:
        page.directions_button.emit("clicked")
        launcher.assert_called_once_with(uri="geo:48.137154,11.576124")
        page.link_button.emit("clicked")
        launcher.assert_called_with(uri="https://example.org/place/f1")
