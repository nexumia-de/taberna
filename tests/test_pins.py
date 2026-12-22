"""The place pins: one per place, their stacking and the selection."""

import pytest

gi = pytest.importorskip("gi")
try:
    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
    gi.require_version("Shumate", "1.0")
except ValueError:
    pytest.skip("GTK, libadwaita or libshumate typelibs missing", allow_module_level=True)

from gi.repository import Adw, Gtk, Shumate  # noqa: E402

from taberna.places import BoundingBox, FakeProvider, Place, Position  # noqa: E402

WORLD = BoundingBox(-90, -180, 90, 180)


@pytest.fixture
def pins():
    from taberna.map.pins import PlacePins

    Adw.init()
    return PlacePins(Shumate.Viewport())


@pytest.fixture
def published(pins):
    """The selections the pins publish, as place ids."""
    ids = []
    pins.connect("selection-changed", lambda _, place: ids.append(place and place.id))
    return ids


def _place(id, rating=4.0, provider="A", count=10):
    return Place(id, f"Place {id}", Position(48.5, 9.0), rating, count, "cafe", "", provider, "")


def _stack(pins):
    """The pins on the map from the lowest to the topmost."""
    found, child = [], pins.get_first_child()
    while child is not None:
        found.append(child)
        child = child.get_next_sibling()
    return found


def _ids(pins):
    return [pin.place.id for pin in _stack(pins)]


def _tap(pins, id):
    next(pin for pin in _stack(pins) if pin.place.id == id).button.emit("clicked")


def _texts(pin):
    """The labels a pin shows."""
    label, texts = pin.button.get_child().get_first_child(), []
    while label is not None:
        if label.get_visible():
            texts.append(label.get_text())
        label = label.get_next_sibling()
    return texts


def test_one_pin_per_place_with_the_rating(pins):
    places = FakeProvider().search(WORLD, None)
    pins.show("fake", places)
    assert pins.count() == len(places)
    assert sorted(_ids(pins)) == sorted(p.id for p in places)
    for pin in _stack(pins):
        rating = pin.place.rating
        assert _texts(pin) == ["–" if rating is None else f"{rating:.1f}"]
        assert (pin.get_latitude(), pin.get_longitude()) == pytest.approx(pin.place.position)


def test_a_place_the_provider_names_twice_has_one_pin(pins):
    pins.show("a", [_place("x"), _place("x")])
    assert _ids(pins) == ["x"]


def test_a_pin_is_a_touch_target_of_44_px(pins):
    pins.show("a", [_place("x", None)])
    (pin,) = _stack(pins)
    for orientation in (Gtk.Orientation.HORIZONTAL, Gtk.Orientation.VERTICAL):
        assert pin.button.measure(orientation, -1)[0] >= 44


def test_the_better_rating_is_on_top(pins):
    pins.show("a", [_place("first", 4.5), _place("none", None), _place("best", 4.8), _place("tie", 4.5)])
    # At a tie the place the provider lists first is on top.
    assert _ids(pins) == ["none", "tie", "first", "best"]


def test_ratings_of_two_providers_are_not_ranked_against_each_other(pins):
    pins.show("a", [_place("a1", 4.9), _place("a2", 3.0)])
    pins.show("b", [_place("b1", 4.0, "B"), _place("b2", 5.0, "B")])
    assert _ids(pins) == ["a2", "a1", "b1", "b2"]


def test_a_tap_selects_and_a_second_tap_opens(pins, published):
    opened = []
    pins.on_activate = lambda place: opened.append(place.id)
    pins.show("a", [_place("low", 3.0), _place("high", 4.8)])
    _tap(pins, "low")
    assert (pins.selected.id, published, opened) == ("low", ["low"], [])
    # The selected pin is above better ones, coloured, and shows the name.
    top = _stack(pins)[-1]
    assert top.place.id == "low"
    assert top.button.has_css_class("selected")
    assert _texts(top) == ["3.0", "Place low"]
    _tap(pins, "low")
    assert (opened, published) == (["low"], ["low"])


def test_only_one_pin_is_selected_across_providers(pins, published):
    pins.show("a", [_place("x")])
    pins.show("b", [_place("x", provider="B"), _place("y", provider="B")])
    pins.select(_place("x", provider="B"))
    assert pins.selected.provider == "B"
    _tap(pins, "y")
    assert published == ["x", "y"]
    assert [p.place.id for p in _stack(pins) if p.button.has_css_class("selected")] == ["y"]
    # Unselected again, the first pin is back in its place and look.
    assert _ids(pins) == ["x", "x", "y"]
    assert all(len(_texts(p)) == 1 for p in _stack(pins)[:-1])


def test_a_new_search_replaces_the_pins_and_keeps_the_selection(pins, published):
    pins.show("a", [_place("x"), _place("y")])
    _tap(pins, "x")
    # What Window.run_search and the provider's answer do.
    pins.clear()
    assert (pins.count(), pins.selected) == (0, None)
    pins.show("a", [_place("x", 4.4), _place("z")])
    assert sorted(_ids(pins)) == ["x", "z"]
    assert pins.selected.rating == 4.4
    assert _stack(pins)[-1].button.has_css_class("selected")
    assert published == ["x", None, "x"]


def test_the_selection_ends_when_the_place_is_gone(pins, published):
    pins.show("a", [_place("x"), _place("y")])
    _tap(pins, "x")
    pins.show("b", [_place("x", provider="B")])
    assert pins.selected.provider == "A"
    pins.show("a", [_place("y")])
    assert pins.selected is None
    # A later answer with the place does not select it again.
    pins.show("a", [_place("x")])
    assert pins.selected is None
    assert published == ["x", None]


def test_select_from_outside(pins, published):
    pins.show("a", [_place("x")])
    pins.select(_place("x"))
    pins.select(_place("x"))
    pins.select(_place("elsewhere"))
    assert pins.selected is None
    pins.select(_place("x"))
    pins.select(None)
    assert published == ["x", None, "x", None]


def _pin(pins, id):
    return next(pin for pin in _stack(pins) if pin.place.id == id)


def test_a_favourite_has_its_own_pin_with_a_star_and_no_rating_dash(pins):
    fav = _place("f", rating=None)
    pins.show_favourites({("A", "f")}, [("A", fav)])
    assert _ids(pins) == ["f"]
    pin = _pin(pins, "f")
    assert pin._star.get_visible() and not pin._rating.get_visible()
    assert pin.button.has_css_class("favourite")
    assert pins.count() == 0 and pins.favourite_places() == [fav]


def test_a_search_pin_of_a_favourite_shows_the_star_and_replaces_its_own_pin(pins):
    found = _place("f", rating=4.5)
    pins.show_favourites({("A", "f")}, [("A", _place("f", rating=None))])
    pins.show("A", [found, _place("other")])
    assert sorted(_ids(pins)) == ["f", "other"]
    assert _pin(pins, "f")._star.get_visible() and _pin(pins, "f")._rating.get_visible()
    assert not _pin(pins, "other")._star.get_visible()
    # The filters hide it from the search pins: its own pin comes back, on top.
    pins.show("A", [_place("other")])
    assert _ids(pins) == ["other", "f"]


def test_a_favourites_pin_selects_and_then_opens(pins, published):
    opened = []
    pins.on_activate = lambda place: opened.append(place.id)
    pins.show("A", [_place("x")])
    pins.show_favourites({("A", "f")}, [("A", _place("f"))])
    _tap(pins, "f")
    assert published == ["f"] and _stack(pins)[-1].place.id == "f"
    _tap(pins, "f")
    assert opened == ["f"]
    # No longer a favourite: its pin goes, and the selection with it.
    pins.show_favourites(set(), [])
    assert _ids(pins) == ["x"] and published[-1] is None


def test_an_unchanged_favourite_keeps_its_pin_while_others_arrive(pins):
    first = _place("f", rating=4.0)
    pins.show_favourites({("A", "f"), ("A", "g")}, [("A", first)])
    pin = _pin(pins, "f")
    pins.show_favourites({("A", "f"), ("A", "g")}, [("A", _place("f", rating=4.0)), ("A", _place("g"))])
    assert _pin(pins, "f") is pin and sorted(_ids(pins)) == ["f", "g"]
    pins.show_favourites({("A", "f")}, [("A", _place("f", rating=4.5))])
    assert _ids(pins) == ["f"] and _pin(pins, "f").place.rating == 4.5


def _merged(id="1", other="9"):
    from taberna.rating import merged_place

    return merged_place([_place(id, 4.8, "A", 40), _place(other, 4.2, "B", 1200)])


@pytest.fixture
def two(pins):
    """Two providers, "a" and "b", whose places share the group "a"."""
    pins.provider_ids = {"A": "a", "B": "b"}
    return pins


def test_a_place_two_providers_know_is_one_pin_with_the_combined_rating(two):
    two.show("a", [_merged(), _place("9", 3.0)])
    # The same id at another provider is another place.
    assert two.count() == 2
    assert _texts(_pin_of(two, "B")) == ["4.2"]


def _pin_of(pins, provider):
    return next(pin for pin in _stack(pins) if pin.place.provider == provider)


def test_the_selection_waits_for_every_provider_that_knew_the_place(two, published):
    two.show("a", [_merged()])
    two.select(_place("1"))
    assert two.selected == _merged()
    two.clear()
    # A no longer has it, B does.
    two.show("a", [_place("x")], ["a"])
    assert two.selected is None
    two.show("a", [_place("x"), _place("9", 4.2, "B")], ["b"])
    assert two.selected.id == "9"
    two.clear()
    # Neither has it: the selection ends, also for a later answer.
    two.show("a", [_place("x")], ["a", "b"])
    two.show("a", [_merged()], ["a"])
    assert two.selected is None
    assert published == ["9", None, "9", None]


def test_a_selected_place_stays_selected_when_the_second_provider_answers(two):
    two.show("a", [_place("1", 4.8)], ["a"])
    two.select(_place("1"))
    two.show("a", [_merged()], ["b"])
    assert two.selected == _merged()


def test_a_favourite_of_either_provider_stars_the_shared_pin(two):
    two.show_favourites({("a", "1")}, [("a", _place("1", None))])
    two.show("a", [_merged()])
    (pin,) = _stack(two)
    assert pin.place == _merged() and pin._star.get_visible()
    # Hidden by the filters: the favourite's own pin comes back.
    two.show("a", [])
    assert _ids(two) == ["1"]
