"""What the favourites show, fetching their details, and the Favourites page."""

import time

import pytest

gi = pytest.importorskip("gi")
try:
    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
except ValueError:
    pytest.skip("GTK or libadwaita typelibs missing", allow_module_level=True)

from gi.repository import Adw, GLib  # noqa: E402

from taberna.places import BoundingBox, FakeProvider, Place, Position  # noqa: E402
from taberna.places.provider import NetworkError  # noqa: E402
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
    assert page.group.get_description() == sample.attribution
    page.rows[0].emit("activated")
    assert opened == [(named[0], sample.id)]
    favourites.remove(sample.id, named[0].id)
    assert len(page.rows) == 1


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
