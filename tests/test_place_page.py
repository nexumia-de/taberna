"""The place page: its facts, missing fields, the score while hidden, and the two buttons."""

from dataclasses import replace
from datetime import datetime, timedelta
from unittest import mock

import pytest

gi = pytest.importorskip("gi")
try:
    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
except ValueError:
    pytest.skip("GTK or libadwaita typelibs missing", allow_module_level=True)

from gi.repository import Adw, Gio, GLib, Gtk  # noqa: E402

from taberna.places import Place, Position  # noqa: E402
from taberna.rating import filters  # noqa: E402
from taberna.rating.filters import RankedPlace  # noqa: E402
from taberna.rating.hints import Hint  # noqa: E402
from taberna.ui import place_page  # noqa: E402
from taberna.ui.hints import hint_text  # noqa: E402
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


def test_opening_state_and_price_have_the_rows_texts():
    place = replace(FULL, open_now=True, price=2, opening_hours="Monday: 08:00–18:00")
    rows = fact_rows(RankedPlace(place, None, None))
    assert [title for title, _value in rows] == [
        "Rating", "Ratings", "Category", "Price", "Address", "Status", "Opening Hours"
    ]
    assert dict(rows)["Price"] == "€€" and dict(rows)["Status"] == "Open now"
    assert dict(fact_rows(RankedPlace(replace(place, open_now=False), None, None)))["Status"] == "Closed now"
    # Unknown for this place: left out, like every other fact.
    only_price = dict(fact_rows(RankedPlace(replace(FULL, price=4), None, None)))
    assert only_price["Price"] == "€€€€" and "Status" not in only_price
    assert "Price" not in dict(fact_rows(RankedPlace(replace(FULL, open_now=False), None, None)))


def test_an_answer_older_than_15_minutes_says_when_it_was_fetched():
    ranked = RankedPlace(replace(FULL, open_now=True, price=1), None, None)
    now = [datetime(2026, 12, 22, 14, 5)]
    page = PlacePage(ranked, "A", fetched=now[0], clock=lambda: now[0])
    assert page.status_row.get_subtitle() == "Open now"
    # The page stays open: no longer "now" after 15 minutes.
    now[0] += timedelta(minutes=14, seconds=59)
    assert page.refresh_hours() is True
    assert page.status_row.get_subtitle() == "Open now"
    now[0] += timedelta(seconds=1)
    page.refresh_hours()
    assert page.status_row.get_subtitle() == "Open as of 14:05"
    # Opened when the answer is already old.
    late = PlacePage(ranked, "A", fetched=datetime(2026, 12, 22, 14, 5), clock=lambda: now[0])
    assert late.status_row.get_subtitle() == "Open as of 14:05"
    # A time alone would read as today's: from the next day on with the date.
    now[0] = datetime(2026, 12, 23, 0, 0)
    page.refresh_hours()
    assert page.status_row.get_subtitle() == "Open as of 22 Dec, 14:05"


def test_the_minute_timer_runs_only_while_the_page_is_on_screen():
    now = [datetime(2026, 12, 22, 14, 5)]
    ranked = RankedPlace(replace(FULL, open_now=False), None, None)
    page = PlacePage(ranked, "A", fetched=now[0], clock=lambda: now[0])
    unknown = PlacePage(RankedPlace(FULL, None, None), "A", fetched=now[0], clock=lambda: now[0])
    # Hiding the parent unmaps the page, like a page pushed over it.
    box = Gtk.Box()
    window = Gtk.Window(child=box)
    window.present()
    try:
        box.append(unknown)
        assert unknown.get_mapped() and not unknown.minute_check.running
        assert not page.minute_check.running
        box.append(page)
        assert page.get_mapped() and page.minute_check.running
        box.set_visible(False)
        assert not page.get_mapped() and not page.minute_check.running
        # Back on screen after the answer turned old: said at once.
        now[0] += timedelta(minutes=20)
        assert page.status_row.get_subtitle() == "Closed now"
        box.set_visible(True)
        assert page.status_row.get_subtitle() == "Closed as of 14:05" and page.minute_check.running
    finally:
        window.destroy()


def test_a_place_without_hints_has_no_hint_group():
    assert PlacePage(RankedPlace(FULL, 4.4, None), "A").hints is None


def test_one_row_per_hint_describes_the_numbers():
    few = replace(FULL, rating=4.9, count=12, histogram=(0, 0, 0, 1, 11))
    page = PlacePage(RankedPlace(few, None, None, (Hint.FEW_RATINGS_VERY_HIGH, Hint.MANY_FIVE_STARS)), "A")
    assert [(row.get_title(), row.get_subtitle()) for row in page.hints.rows] == [
        ("Only 12 ratings", "A few more can change the average"),
        ("More 5★ ratings than usual here", "92% of 12 ratings are 5★"),
    ]
    assert hint_text(Hint.FEW_RATINGS_VERY_HIGH, replace(few, count=1))[0] == "Only 1 rating"
    polarised = replace(FULL, count=1540, histogram=(300, 50, 60, 80, 1050))
    page = PlacePage(RankedPlace(polarised, None, None, (Hint.POLARISED,)), "A")
    (row,) = page.hints.rows
    assert row.get_title() == "Mostly 1★ and 5★ ratings"
    assert row.get_subtitle() == "Of 1,540 ratings, 300 are 1★ and 1,050 are 5★"
    # Information, not a warning.
    for style in ("error", "warning", "destructive-action"):
        assert not row.has_css_class(style) and not page.hints.has_css_class(style)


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


GOOGLE_MAPS_URL = "https://www.google.com/maps/search/?api=1&query=Caf%C3%A9%20Rosa%2048.137154%2C11.576124"


def test_google_maps_is_in_the_header_menu_where_the_provider_link_is_in_the_bar(monkeypatch):
    page = PlacePage(RankedPlace(FULL, None, None), "A")
    assert page.google_maps_button is None
    (button,) = page.more_button.buttons
    assert button.get_child().get_label() == "Open in Google Maps"
    with mock.patch.object(place_page.Gtk, "UriLauncher") as launcher:
        button.emit("clicked")
        launcher.assert_called_once_with(uri=GOOGLE_MAPS_URL)
    shown = _toasts(page, monkeypatch)
    not_supported = GLib.Error.new_literal(Gio.io_error_quark(), "no handler", Gio.IOErrorEnum.NOT_SUPPORTED)
    _finish_launch(page, button, not_supported)
    assert shown == ["Could not open Google Maps"]


def test_google_maps_is_in_the_bar_where_no_provider_link_takes_the_room():
    for place in (replace(FULL, url=""), _merged()):
        page = PlacePage(RankedPlace(place, None, None), "A")
        assert page.link_button is None and page.more_button is None
        assert page.google_maps_button.get_child().get_label() == "Open in Google Maps"
        with mock.patch.object(place_page.Gtk, "UriLauncher") as launcher:
            page.google_maps_button.emit("clicked")
            launcher.assert_called_once_with(uri=GOOGLE_MAPS_URL)


def test_a_place_from_google_has_only_googles_own_link():
    place = replace(FULL, provider="Google", url="https://maps.google.com/?cid=1")
    page = PlacePage(RankedPlace(place, None, None), "A")
    assert page.link_button.get_child().get_label() == "Open in Google Maps"
    assert page.google_maps_button is None and page.more_button is None


def test_the_page_fits_a_phone():
    google = replace(FULL, provider="Google", url="https://maps.google.com/?cid=1")
    for place in (FULL, _merged(), google, BARE):
        page = PlacePage(RankedPlace(place, None, None), "A")
        assert page.get_child().measure(Gtk.Orientation.HORIZONTAL, -1).minimum <= 360


def _finish_launch(page, button, error):
    """Click the button and let its launcher finish with this error (None: success)."""
    with mock.patch.object(place_page.Gtk, "UriLauncher") as launcher:
        button.emit("clicked")
        finished = launcher.return_value.launch.call_args.args[2]
    done = mock.Mock()
    if error is not None:
        done.launch_finish.side_effect = error
    finished(done, None)


def _toasts(page, monkeypatch):
    shown = []
    monkeypatch.setattr(page.toasts, "add_toast", lambda toast: shown.append(toast.get_title()))
    return shown


def test_a_toast_says_when_no_app_takes_the_directions(monkeypatch):
    page = PlacePage(RankedPlace(FULL, None, None), "A")
    shown = _toasts(page, monkeypatch)
    _finish_launch(page, page.directions_button, None)
    assert shown == []
    not_supported = GLib.Error.new_literal(Gio.io_error_quark(), "no handler", Gio.IOErrorEnum.NOT_SUPPORTED)
    _finish_launch(page, page.directions_button, not_supported)
    assert shown == [place_page.DIRECTIONS_FAILED_TEXT]
    _finish_launch(page, page.link_button, not_supported)
    assert shown[-1] == "Could not open Sample data"


def test_no_toast_when_the_user_closes_the_app_chooser(monkeypatch):
    page = PlacePage(RankedPlace(FULL, None, None), "A")
    shown = _toasts(page, monkeypatch)
    dismissed = GLib.Error.new_literal(Gtk.DialogError.quark(), "dismissed", Gtk.DialogError.DISMISSED)
    cancelled = GLib.Error.new_literal(Gio.io_error_quark(), "cancelled", Gio.IOErrorEnum.CANCELLED)
    for error in (dismissed, cancelled):
        _finish_launch(page, page.directions_button, error)
    assert shown == []


def _starred_page(tmp_path, fields=("name", "position")):
    from taberna.store.favourites import Favourites

    store = Favourites(tmp_path / "favourites.json")
    page = PlacePage(RankedPlace(FULL, None, None), "Invented sample data, not real places", store, "fake", fields)
    return page, store


def test_the_star_adds_and_removes_with_undo_and_survives_a_restart(tmp_path):
    from taberna.store.favourites import Favourites
    from taberna.ui import favourite_button

    page, store = _starred_page(tmp_path)
    star = page.star
    assert star.get_parent() is page.link_button.get_parent()
    assert star.get_icon_name() == "non-starred-symbolic"
    assert star.get_tooltip_text() == "Add to Favourites"
    star.emit("clicked")
    assert star.get_icon_name() == "starred-symbolic"
    assert star.get_tooltip_text() == "Remove from Favourites"
    assert Favourites(tmp_path / "favourites.json").contains("fake", "f1")

    toasts = []
    star.show_toast = toasts.append
    star.emit("clicked")
    assert not Favourites(tmp_path / "favourites.json").contains("fake", "f1")
    assert star.get_icon_name() == "non-starred-symbolic"
    (toast,) = toasts
    assert toast.get_title() == favourite_button.REMOVED_TEXT and toast.get_button_label() == "Undo"
    assert store.entries() == []
    toast.emit("button-clicked")
    again = Favourites(tmp_path / "favourites.json")
    assert again.contains("fake", "f1") and again.entries()[0].name == "Café Rosa"
    assert star.get_icon_name() == "starred-symbolic"


def test_a_pending_undo_moves_on_when_the_page_closes(tmp_path):
    page, store = _starred_page(tmp_path)
    star = page.star
    star.emit("clicked")
    on_page, after = [], []
    star.show_toast = on_page.append
    star.emit("clicked")
    star.hand_over_undo(after.append)
    (toast,) = after
    assert toast is not on_page[0] and toast.get_button_label() == "Undo"
    toast.emit("button-clicked")
    assert store.contains("fake", "f1")
    # Nothing pending (Undo used): closing again offers nothing.
    toast.dismiss()
    star.hand_over_undo(after.append)
    assert len(after) == 1


def test_a_page_opens_starred_when_the_place_is_a_favourite(tmp_path):
    page, store = _starred_page(tmp_path)
    page.star.emit("clicked")
    again, _store = _starred_page(tmp_path)
    assert again.star.get_icon_name() == "starred-symbolic"


def test_a_star_that_cannot_save_says_so_and_stays_off(tmp_path):
    from taberna.ui import favourite_button

    page, store = _starred_page(tmp_path)
    toasts = []
    page.star.show_toast = toasts.append
    with mock.patch.object(store, "_write", side_effect=OSError(28, "No space left on device")):
        page.star.emit("clicked")
    assert [t.get_title() for t in toasts] == [favourite_button.SAVE_FAILED_TEXT]
    assert page.star.get_icon_name() == "non-starred-symbolic"


def test_without_favourites_there_is_no_star():
    assert PlacePage(RankedPlace(FULL, None, None), "x").star is None


def _merged():
    from taberna.rating import merged_place

    second = replace(FULL, id="s9", rating=4.2, count=3000, provider="Second sample", url="https://example.org/second/s9")
    return merged_place([FULL, second])


ATTRIBUTIONS = {"Sample data": "Invented sample data", "Second sample": "More invented data"}


def test_a_place_two_providers_know_shows_both_ratings_below_the_combined_one(monkeypatch):
    ranked = RankedPlace(_merged(), 4.3, None)
    page = PlacePage(ranked, "More invented data", attributions=ATTRIBUTIONS)
    assert fact_rows(ranked)[:2] == [("Combined Rating", "★ 4.3 of 5"), ("Ratings", "4,234 from 2 providers")]
    assert [(r.get_title(), r.get_subtitle()) for r in page.provider_rows] == [
        ("Second sample", "★ 4.2 · 3,000 ratings\nMore invented data"),
        ("Sample data", "★ 4.6 · 1,234 ratings\nInvented sample data"),
    ]
    # The links are in the rows, not in the bottom bar as well.
    assert page.link_button is None
    with mock.patch.object(place_page.Gtk, "UriLauncher") as launcher:
        for row in page.provider_rows:
            assert row.get_activatable_widget() is row.link
            row.link.emit("clicked")
    assert [c.kwargs["uri"] for c in launcher.call_args_list] == [
        "https://example.org/second/s9",
        "https://example.org/place/f1",
    ]
    shown = _toasts(page, monkeypatch)
    failed = GLib.Error.new_literal(Gio.io_error_quark(), "no handler", Gio.IOErrorEnum.NOT_SUPPORTED)
    _finish_launch(page, page.provider_rows[1].link, failed)
    assert shown == ["Could not open Sample data"]


def test_the_score_of_a_combined_place_names_no_single_provider(monkeypatch):
    ranked = RankedPlace(_merged(), 4.3, None)
    assert PlacePage(ranked, "x").score_badge is None
    monkeypatch.setattr(filters, "SCORE_SHOWN", True)
    assert PlacePage(ranked, "x").score_badge.get_label() == "4.3"
    assert score_note(ranked) == "Score corrected for the number of ratings; no provider gives a star distribution"


def test_one_provider_has_no_provider_rows():
    assert PlacePage(RankedPlace(FULL, None, None), "x").provider_rows == []


def test_starring_a_combined_place_keeps_every_providers_id(tmp_path):
    from taberna.store.favourites import Favourites

    store = Favourites(tmp_path / "favourites.json")
    page = PlacePage(
        RankedPlace(_merged(), None, None), "x", store, "fake-two", ("name",), [("fake", "f1")], ATTRIBUTIONS
    )
    page.star.emit("clicked")
    (entry,) = Favourites(store.path).entries()
    assert entry.keys == (("fake-two", "s9"), ("fake", "f1"))
    # Found by one provider only, it is still starred.
    alone = PlacePage(RankedPlace(FULL, None, None), "x", store, "fake")
    assert alone.star.starred()
    alone.star.emit("clicked")
    assert store.entries() == [] and not alone.star.starred()
    alone.star.undo([entry])
    assert store.entries() == [entry]


def test_a_place_starred_at_both_providers_before_is_unstarred_as_a_whole(tmp_path):
    from taberna.store.favourites import Favourites

    store = Favourites(tmp_path / "favourites.json")
    first, second = reversed(_merged().entries)
    store.add(first, "fake", ())
    store.add(second, "fake-two", ())
    page = PlacePage(RankedPlace(_merged(), None, None), "x", store, "fake-two", (), [("fake", "f1")], ATTRIBUTIONS)
    toasts = []
    page.star.show_toast = toasts.append
    page.star.emit("clicked")
    assert store.entries() == [] and len(toasts) == 1
    toasts[0].emit("button-clicked")
    assert len(store) == 2
