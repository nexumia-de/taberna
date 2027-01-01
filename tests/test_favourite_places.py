"""What the favourites show, fetching their details, and the Favourites page."""

import dataclasses
import time
from datetime import datetime

import pytest

gi = pytest.importorskip("gi")
try:
    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
except ValueError:
    pytest.skip("GTK or libadwaita typelibs missing", allow_module_level=True)

from gi.repository import Adw, GLib  # noqa: E402

from taberna.places import BoundingBox, FakeProvider, Place, Position  # noqa: E402
from taberna.places.provider import KeyRejected, NetworkError, ProviderError, QuotaExceeded  # noqa: E402
from taberna.rating import merged_place  # noqa: E402
from taberna.store.favourites import Favourites  # noqa: E402
from taberna.store.settings import Store  # noqa: E402
from taberna.ui import favourite_places as module  # noqa: E402
from taberna.ui.favourite_places import FavouritePlaces  # noqa: E402

WORLD = BoundingBox(-90, -180, 90, 180)


class Keyed(FakeProvider):
    """Like Google: a key, a free allowance and nothing kept but the id."""

    favourite_fields = ()
    free_details_per_month = 2

    def __init__(self, **kwargs):
        super().__init__(requires_key=True, **kwargs)
        self.id = "keyed"
        self.name = "Keyed"
        self.calls = []

    def details(self, place_id, cancellable=None):
        self.calls.append(place_id)
        return super().details(place_id, cancellable)


def _wait(condition, seconds=5):
    deadline = time.monotonic() + seconds
    while not condition() and time.monotonic() < deadline:
        GLib.MainContext.default().iteration(False)
        time.sleep(0.005)
    assert condition()


@pytest.fixture
def world(tmp_path, keys):
    sample, keyed = FakeProvider(), Keyed()
    store = Store(tmp_path / "settings.json")
    store.set_provider_enabled(sample.id, True)
    store.set_provider_enabled(keyed.id, True)
    favourites = Favourites(tmp_path / "favourites.json")
    changes = []
    places = FavouritePlaces(
        favourites, [sample, keyed], keys, store, lambda: store.load().providers, lambda: changes.append(1)
    )
    places_of = {p.id: p for p in sample.search(WORLD, None)}
    return places, favourites, sample, keyed, store, keys, places_of, changes


def _star(favourites, provider, place):
    favourites.add(place, provider.id, provider.favourite_fields)


def test_favourites_are_sorted_by_name_and_show_what_they_keep(world):
    places, favourites, sample, _keyed, _store, _keys, by_id, _ = world
    first, second = sorted(by_id.values(), key=lambda p: p.name)[:2]
    _star(favourites, sample, second)
    _star(favourites, sample, first)
    shown = places.shown()
    assert [s.title for s in shown] == [first.name, second.name]
    # Nothing fetched yet: the stored name and position, no rating.
    assert not shown[0].complete
    assert shown[0].place.position == first.position and shown[0].place.rating is None
    assert shown[0].note is None


def test_details_are_fetched_once_and_complete_the_favourite(world, keyring):
    places, favourites, _sample, keyed, store, keys, by_id, changes = world
    place = next(iter(by_id.values()))
    keys.set(keyed.id, "sample-key")
    _star(favourites, keyed, place)
    (shown,) = places.shown()
    # Only the id is kept: no name, no position, so no pin yet.
    assert shown.title == "Place from Keyed" and shown.place is None
    assert places.fetch_missing() == 1
    assert places.shown()[0].note == module.LOADING_TEXT
    _wait(lambda: places.shown()[0].complete)
    assert places.shown()[0].place == place
    assert places.pins() == [(keyed.id, place)]
    assert changes
    # Counted apart from the searches, once per call.
    assert store.searches_this_month(module.usage_id(keyed.id)) == 1
    assert places.fetch_missing() == 0
    assert keyed.calls == [place.id]


def test_a_search_answer_gives_the_details_without_a_call(world):
    places, favourites, _sample, keyed, _store, keys, by_id, _ = world
    place = next(iter(by_id.values()))
    keys.set(keyed.id, "sample-key")
    _star(favourites, keyed, place)
    places.remember(keyed.id, [place])
    assert places.shown()[0].complete
    assert places.fetch_missing() == 0 and keyed.calls == []


def test_a_favourite_knows_when_its_details_were_fetched(world):
    places, favourites, sample, keyed, _store, keys, by_id, _ = world
    first, second = list(by_id.values())[:2]
    now = [datetime(2026, 12, 22, 14, 5)]
    places.clock = lambda: now[0]
    assert places.fetched(first) is None
    _star(favourites, sample, first)
    places.fetch_missing()
    _wait(lambda: places.shown()[0].complete)
    assert places.fetched(first) == datetime(2026, 12, 22, 14, 5)
    now[0] = datetime(2026, 12, 22, 15, 0)
    # A search without the place keeps the time; one that finds it is newer.
    places.remember(sample.id, [second])
    assert places.fetched(first) == datetime(2026, 12, 22, 14, 5)
    assert places.fetched(second) == now[0]
    places.remember(sample.id, [first])
    assert places.fetched(first) == now[0]
    # Of several providers' answers the oldest counts.
    now[0] = datetime(2026, 12, 22, 16, 0)
    other = dataclasses.replace(second, provider=keyed.name)
    places.remember(keyed.id, [other])
    assert places.fetched(other) == now[0]
    assert places.fetched(merged_place([first, other])) == datetime(2026, 12, 22, 15, 0)


def test_a_place_starred_from_the_last_search_is_complete_at_once(world):
    places, favourites, sample, _keyed, _store, _keys, by_id, _ = world
    place = next(iter(by_id.values()))
    places.remember(sample.id, [place])
    _star(favourites, sample, place)
    assert places.shown()[0].complete


def test_without_a_key_the_favourite_stays_and_says_so(world):
    places, favourites, _sample, keyed, _store, keys, by_id, _ = world
    _star(favourites, keyed, next(iter(by_id.values())))
    keys.clear(keyed.id)
    (shown,) = places.shown()
    assert shown.note == "Keyed key missing"
    assert places.fetch_missing() == 0


def test_a_switched_off_provider_is_not_asked(world):
    places, favourites, sample, _keyed, store, _keys, by_id, _ = world
    _star(favourites, sample, next(iter(by_id.values())))
    store.set_provider_enabled(sample.id, False)
    assert places.fetch_missing() == 0
    assert places.shown()[0].note == "Sample data is switched off"
    # What it keeps still puts it on the map.
    assert len(places.pins()) == 1


def test_without_a_connection_the_row_says_so_and_asks_again_later(world):
    places, favourites, sample, _keyed, _store, _keys, by_id, _ = world
    _star(favourites, sample, next(iter(by_id.values())))
    sample._error = NetworkError("offline")
    places.fetch_missing()
    _wait(lambda: places.shown()[0].note == module.OFFLINE_TEXT)
    assert not places.shown()[0].complete
    sample._error = None
    assert places.fetch_missing() == 1
    _wait(lambda: places.shown()[0].complete)


def test_a_place_the_provider_no_longer_knows_is_not_asked_again(world):
    places, favourites, sample, _keyed, _store, _keys, _by_id, _ = world
    ghost = Place("fake-gone", "Gone", Position(48, 9), None, 0, "cafe", "", sample.name, "")
    _star(favourites, sample, ghost)
    places.fetch_missing()
    _wait(lambda: places.shown()[0].note == "Sample data no longer knows this place")
    assert places.fetch_missing() == 0


def test_the_free_allowance_is_kept(world):
    places, favourites, _sample, keyed, store, keys, by_id, _ = world
    keys.set(keyed.id, "sample-key")
    for _ in range(keyed.free_details_per_month):
        store.count_search(module.usage_id(keyed.id))
    _star(favourites, keyed, next(iter(by_id.values())))
    assert places.fetch_missing() == 0
    assert keyed.calls == []
    assert places.shown()[0].note == "Free Keyed details of this month used up"


@pytest.fixture
def three(world):
    """Three favourites of the provider with a key and a free allowance."""
    places, favourites, _sample, keyed, _store, keys, by_id, _ = world
    keyed.free_details_per_month = 10
    keys.set(keyed.id, "sample-key")
    starred = list(by_id.values())[:3]
    for place in starred:
        _star(favourites, keyed, place)
    return starred


def _notes(places):
    return [s.note for s in places.shown()]


@pytest.mark.parametrize(
    ("error", "note", "asked_again"),
    [
        (NetworkError("offline"), module.OFFLINE_TEXT, True),
        (KeyRejected("no"), "Keyed did not accept the key", False),
        (QuotaExceeded("limit"), module.FAILED_TEXT, False),
    ],
)
def test_a_provider_that_cannot_answer_is_asked_once_not_per_favourite(world, three, error, note, asked_again):
    places, _favourites, _sample, keyed, store, *_ = world
    keyed._error = error
    assert places.fetch_missing() == 3
    _wait(lambda: _notes(places) == [note] * 3)
    assert len(keyed.calls) == 1
    assert store.searches_this_month(module.usage_id(keyed.id)) == 1
    # The next search asks again only for lack of a connection.
    assert places.fetch_missing() == (3 if asked_again else 0)
    if asked_again:
        _wait(lambda: _notes(places) == [note] * 3)
    # A new key, or a tap of the user, asks for all of them.
    keyed._error = None
    places.forget_failures()
    assert places.fetch_missing() == 3
    _wait(lambda: all(s.complete for s in places.shown()))


def test_one_broken_place_does_not_keep_the_others_from_loading(world, three):
    places, _favourites, _sample, keyed, *_ = world
    answer = keyed.details

    def details(place_id, cancellable=None):
        if place_id == three[0].id:
            raise ProviderError("not a valid id")
        return answer(place_id, cancellable)

    keyed.details = details
    places.fetch_missing()
    _wait(lambda: sum(s.complete for s in places.shown()) == 2)
    assert sorted(_notes(places), key=str) == [module.FAILED_TEXT, None, None]
    assert places.fetch_missing() == 0


def test_the_allowance_ends_within_a_list_and_the_change_is_reported(world, three):
    places, _favourites, _sample, keyed, _store, _keys, _by_id, changes = world
    keyed.free_details_per_month = 2
    places.fetch_missing()
    _wait(lambda: sum(s.complete for s in places.shown()) == 2)
    assert len(keyed.calls) == 2
    assert "Free Keyed details of this month used up" in _notes(places)
    changes.clear()
    assert places.fetch_missing() == 0 and changes


def test_a_provider_switched_off_while_the_first_answer_is_on_its_way_is_not_asked_further(world, three):
    places, _favourites, _sample, keyed, store, *_ = world
    places.fetch_missing()
    store.set_provider_enabled(keyed.id, False)
    _wait(lambda: any(s.complete for s in places.shown()))
    assert len(keyed.calls) == 1
    assert _notes(places).count("Keyed is switched off") == 2


def test_a_place_a_search_finds_while_waiting_is_not_fetched(world, three):
    places, _favourites, _sample, keyed, *_ = world
    places.fetch_missing()
    places.remember(keyed.id, three[1:])
    _wait(lambda: all(s.complete for s in places.shown()) and not places._pending)
    assert keyed.calls == [three[0].id]


def test_the_attribution_names_only_providers_whose_data_is_shown(world):
    places, favourites, sample, keyed, *_ = world
    place = next(iter(world[6].values()))
    _star(favourites, keyed, place)
    _star(favourites, sample, place)
    assert places.attributions() == ""
    places.remember(sample.id, [place])
    assert places.attributions() == sample.attribution


def test_a_renewed_place_id_stays_the_favourites_id(world):
    places, favourites, _sample, keyed, _store, keys, by_id, _ = world
    keys.set(keyed.id, "sample-key")
    place = next(iter(by_id.values()))
    keyed.details = lambda place_id, cancellable=None: dataclasses.replace(place, id="renewed")
    _star(favourites, keyed, place)
    places.fetch_missing()
    _wait(lambda: places.shown()[0].complete)
    # Else its place page would show an empty star.
    assert places.shown()[0].place.id == place.id


def test_a_newer_search_wins_over_what_an_earlier_one_gave(world):
    places, favourites, sample, _keyed, _store, _keys, by_id, _ = world
    place = next(iter(by_id.values()))
    newer = dataclasses.replace(place, rating=1.0)
    _star(favourites, sample, place)
    places.remember(sample.id, [place])
    favourites.remove(sample.id, place.id)
    places.remember(sample.id, [newer])
    _star(favourites, sample, place)
    assert places.shown()[0].place == newer


def test_a_switched_off_provider_without_a_key_is_only_switched_off(world, page):
    page, _ = page
    _places, favourites, _sample, keyed, store, keys, by_id, _ = world
    keys.clear(keyed.id)
    store.set_provider_enabled(keyed.id, False)
    _star(favourites, keyed, next(iter(by_id.values())))
    assert page.rows[0].get_subtitle() == "Keyed is switched off"
    # The Preferences have no key entry for it.
    assert not page.banner.get_revealed()


def test_an_unknown_provider_keeps_its_favourite(world, tmp_path):
    places, favourites, *_ = world
    place = Place("x1", "Old Place", Position(48, 9), None, 0, "cafe", "", "Old", "")
    favourites.add(place, "old", ("name",))
    (shown,) = places.shown()
    assert shown.title == "Old Place" and shown.note == module.UNKNOWN_PROVIDER_TEXT
    assert places.fetch_missing() == 0


# The page


@pytest.fixture
def page(world):
    from taberna.ui.favourites_page import FavouritesPage

    Adw.init()
    places = world[0]
    opened = []
    page = FavouritesPage(places, lambda place, provider_id: opened.append((place, provider_id)))
    places.on_change = page.refresh
    world[1].connect(page.refresh)
    return page, opened


def test_the_page_without_favourites_says_how_to_add_one(page):
    from taberna.ui import favourites_page

    page, _ = page
    assert page.state == "empty"
    assert isinstance(page.empty, Adw.StatusPage)
    assert page.empty.get_description() == favourites_page.EMPTY_TEXT


def test_the_page_lists_the_favourites_by_name_and_a_row_opens_the_place(page, world):
    page, opened = page
    places, favourites, sample, *_rest = world
    by_id = world[6]
    named = sorted(by_id.values(), key=lambda p: p.name)
    _star(favourites, sample, named[1])
    _star(favourites, sample, named[0])
    assert page.state == "list"
    assert [row.get_title() for row in page.rows] == [GLib.markup_escape_text(named[0].name), GLib.markup_escape_text(named[1].name)]
    page.emit("showing")
    _wait(lambda: all(s.complete for s in places.shown()))
    assert page.rows[0].get_subtitle().startswith("★")
    # The provider's attribution where its data is shown.
    assert page.rows[0].get_subtitle().endswith(GLib.markup_escape_text("\n" + sample.attribution))
    page.rows[0].emit("activated")
    assert opened == [(named[0], sample.id)]
    favourites.remove(sample.id, named[0].id)
    assert len(page.rows) == 1


def test_rows_stay_while_details_arrive_and_link_to_the_providers_page(page, world):
    page, _ = page
    places, favourites, sample, *_ = world
    place = next(iter(world[6].values()))
    _star(favourites, sample, place)
    (row,) = page.rows
    assert row.link is None
    linked = dataclasses.replace(place, url="https://example.org/p")
    places.remember(sample.id, [linked])
    page.refresh()
    assert page.rows == [row]
    assert row.link.get_tooltip_text() == f"Open at {sample.name}"
    assert row.link.urls == [linked.url]
    link = row.link
    page.refresh()
    assert row.link is link


def test_a_row_without_a_position_can_be_removed_with_undo(page, world, monkeypatch):
    page, _ = page
    _places, favourites, sample, keyed, _store, keys, by_id, _ = world
    keys.clear(keyed.id)
    place = next(iter(by_id.values()))
    _star(favourites, sample, place)
    # It has a page with a star: no second way to remove it.
    assert not page.rows[0].remove_button.get_visible() and page.rows[0]._arrow.get_visible()
    favourites.remove(sample.id, place.id)
    _star(favourites, keyed, place)
    (row,) = page.rows
    assert row.remove_button.get_visible() and not row._arrow.get_visible()
    assert row.remove_button.get_size_request() == (44, 44)
    toasts = []
    monkeypatch.setattr(page, "toasts", type("T", (), {"add_toast": staticmethod(toasts.append)}))
    entry = favourites.get(keyed.id, place.id)
    row.remove_button.emit("clicked")
    assert page.state == "empty" and len(favourites) == 0
    toasts[0].emit("button-clicked")
    assert favourites.entries() == [entry]


def test_a_tap_on_a_row_without_a_position_asks_again(page, world, three):
    page, opened = page
    places, _favourites, _sample, keyed, *_ = world
    keyed._error = KeyRejected("no")
    places.fetch_missing()
    _wait(lambda: _notes(places) == ["Keyed did not accept the key"] * 3)
    keyed._error = None
    page.rows[0].emit("activated")
    _wait(lambda: all(s.complete for s in places.shown()))
    assert opened == []


def test_a_missing_key_shows_in_the_banner_and_the_row(page, world):
    page, opened = page
    _places, favourites, _sample, keyed, _store, keys, by_id, _ = world
    keys.clear(keyed.id)
    _star(favourites, keyed, next(iter(by_id.values())))
    assert page.banner.get_revealed()
    assert page.banner.get_title() == "Add your own Keyed key to see all details"
    assert page.rows[0].get_subtitle() == "Keyed key missing"
    # Without a position there is no place page to open.
    page.rows[0].emit("activated")
    assert opened == []


@pytest.fixture
def pair(tmp_path, keys):
    """Two sample providers that share places, and what the second one gives."""
    from taberna.places import SecondFakeProvider

    first, second = FakeProvider(), SecondFakeProvider()
    store = Store(tmp_path / "settings.json")
    for provider in (first, second):
        store.set_provider_enabled(provider.id, True)
    favourites = Favourites(tmp_path / "favourites.json")
    places = FavouritePlaces(
        favourites, [first, second], keys, store, lambda: store.load().providers, lambda: None
    )
    # The same restaurant at both, starred as one.
    favourites.add(first.details("fake-009"), first.id, first.favourite_fields, [(second.id, "second-001")])
    return places, favourites, first, second, store


def test_a_favourite_of_two_providers_shows_their_combined_rating(pair):
    places, _favourites, first, second, _store = pair
    assert places.fetch_missing() == 2
    _wait(lambda: not places._pending)
    (shown,) = places.shown()
    assert len(shown.place.sources) == 2 and shown.place.count == 3960
    assert shown.attributions == (first.attribution, second.attribution)
    assert places.attributions() == f"{first.attribution} · {second.attribution}"
    assert places.pins() == [(first.id, shown.place)]
    assert places.fetch_missing() == 0


def test_a_favourite_of_two_providers_needs_only_one_that_answers(pair):
    places, _favourites, first, second, store = pair
    store.set_provider_enabled(first.id, False)
    assert places.shown()[0].note is None
    assert places.fetch_missing() == 1
    _wait(lambda: places.shown()[0].complete)
    (shown,) = places.shown()
    # The place page gets the provider the place is from, not the favourite's first.
    assert (shown.provider_id, shown.place.id) == (second.id, "second-001")
    assert shown.attributions == (second.attribution,)


def test_both_failing_says_why_and_keeps_the_stored_place(pair):
    places, _favourites, first, second, _store = pair
    first._error = second._error = NetworkError("offline")
    places.fetch_missing()
    _wait(lambda: not places._pending)
    (shown,) = places.shown()
    assert shown.note == module.OFFLINE_TEXT and not shown.complete
    assert (shown.provider_id, shown.place.name) == (first.id, "Trattoria Bellavista")


def test_ratings_that_may_not_be_combined_stay_the_first_providers(pair):
    places, _favourites, first, second, _store = pair
    second.combinable = False
    places.fetch_missing()
    _wait(lambda: not places._pending)
    (shown,) = places.shown()
    assert shown.place == first.details("fake-009")
    assert shown.attributions == (first.attribution,)


def test_the_page_names_and_links_both_providers(pair):
    from taberna.ui.favourites_page import FavouritesPage

    Adw.init()
    places, *_ = pair
    page = FavouritesPage(places, lambda *_: None)
    places.fetch_missing()
    _wait(lambda: not places._pending)
    page.refresh()
    (row,) = page.rows
    assert row.get_subtitle().startswith("★ 4.3 · 3,960 ratings from 2 providers · Restaurant")
    assert row.link.urls == [s.url for s in row.shown.place.sources]
