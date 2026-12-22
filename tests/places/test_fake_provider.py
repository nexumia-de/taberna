"""The fake provider answers from the recorded data without network or key."""

import builtins
import socket
import traceback

import pytest

from taberna.places import (
    BoundingBox,
    FakeProvider,
    KeyRejected,
    NetworkError,
    NoKey,
    Provider,
    QuotaExceeded,
    SearchCancelled,
)
from taberna.rating import Hint, place_hints

WORLD = BoundingBox(south=-90, west=-180, north=90, east=180)


class Cancelled:
    def is_cancelled(self):
        return True


class Running:
    def is_cancelled(self):
        return False


@pytest.fixture
def provider():
    return FakeProvider()


@pytest.fixture
def places(provider):
    return provider.search(WORLD, None)


def test_is_a_provider(provider):
    typed: Provider = provider
    assert typed.name
    assert typed.attribution
    assert typed.categories


def test_a_few_dozen_places_around_one_town(places):
    assert 24 <= len(places) <= 60
    assert len({place.id for place in places}) == len(places)
    latitudes = [place.position.latitude for place in places]
    longitudes = [place.position.longitude for place in places]
    assert max(latitudes) - min(latitudes) < 0.1
    assert max(longitudes) - min(longitudes) < 0.1


def test_places_are_complete_and_point_to_the_provider(provider, places):
    for place in places:
        assert place.name and place.address
        assert place.category in provider.categories
        assert place.provider == provider.name
        assert place.url.startswith("https://example.org/")


def test_data_has_few_but_perfect_and_many_but_good_ratings(places):
    assert any(place.rating == 5.0 and place.count < 10 for place in places)
    assert any(place.rating >= 4.5 and place.count >= 1000 for place in places)


def test_data_has_unrated_places(places):
    assert any(place.rating is None and place.count == 0 for place in places)


def test_one_place_has_a_j_shaped_histogram_that_fits_its_rating(places):
    (polarised,) = (place for place in places if place.histogram is not None)
    assert polarised.id == "fake-028"
    assert sum(polarised.histogram) == polarised.count
    average = sum(stars * n for stars, n in enumerate(polarised.histogram, 1)) / polarised.count
    assert round(average, 1) == polarised.rating
    assert place_hints(polarised, None) == [Hint.POLARISED]


def test_only_places_inside_the_box(places):
    first = places[0]
    box = BoundingBox(
        south=first.position.latitude - 0.001,
        west=first.position.longitude - 0.001,
        north=first.position.latitude + 0.001,
        east=first.position.longitude + 0.001,
    )
    found = FakeProvider().search(box, None)
    assert first in found
    assert 0 < len(found) < len(places)
    assert all(box.contains(place.position) for place in found)


def test_box_away_from_the_town_is_empty(provider):
    assert provider.search(BoundingBox(0, 0, 1, 1), None) == []


def test_category_filter(provider, places):
    for category in provider.categories:
        found = provider.search(WORLD, category)
        assert found
        assert {place.category for place in found} == {category}
    assert sum(len(provider.search(WORLD, c)) for c in provider.categories) == len(
        places
    )


def test_unknown_category_finds_nothing(provider):
    assert provider.search(WORLD, "spaceport") == []


def test_cancelled_search_raises(provider):
    with pytest.raises(SearchCancelled):
        provider.search(WORLD, None, Cancelled())
    assert provider.search(WORLD, None, Running())


@pytest.mark.parametrize(
    "error", [NoKey(), KeyRejected(), QuotaExceeded(), NetworkError()]
)
def test_configured_error_is_raised(error):
    provider = FakeProvider(error=error)
    for _ in range(2):
        with pytest.raises(type(error)) as raised:
            provider.search(WORLD, None)
        assert len(list(traceback.walk_tb(raised.tb))) <= 2


def test_search_needs_no_network_and_writes_nothing(provider, monkeypatch):
    def refuse_network(*args, **kwargs):
        raise AssertionError("the fake provider must not use the network")

    real_open = builtins.open

    def read_only_open(file, mode="r", *args, **kwargs):
        assert not set(mode) & set("wax+"), f"the fake provider must not write ({file})"
        return real_open(file, mode, *args, **kwargs)

    monkeypatch.setattr(socket, "socket", refuse_network)
    monkeypatch.setattr(socket, "create_connection", refuse_network)
    monkeypatch.setattr(builtins, "open", read_only_open)
    assert provider.search(WORLD, None)


def test_search_leaves_the_working_directory_untouched(provider, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    provider.search(WORLD, None)
    assert list(tmp_path.iterdir()) == []


def test_keyed_fake_provider_accepts_only_the_sample_key():
    keyed = FakeProvider(requires_key=True)
    assert keyed.requires_key and keyed.id == "fake-key"
    keyed.check_key("sample-key")
    with pytest.raises(KeyRejected):
        keyed.check_key("other")


def test_plain_fake_provider_needs_no_key(provider):
    assert not provider.requires_key and provider.id == "fake"
    assert provider.key_help.url.startswith("https://")


def test_places_come_in_the_providers_best_first_order(places):
    # The default sort keeps this order (docs/decisions/score-hidden.md).
    rated = [place for place in places if place.rating is not None]
    assert places[: len(rated)] == rated
    keys = [(-place.rating, -place.count) for place in rated]
    assert keys == sorted(keys)


def test_data_has_open_closed_and_unknown_hours_and_every_price(provider, places):
    assert provider.offers_open_now and provider.offers_price
    assert {p.open_now for p in places} == {True, False, None}
    assert {p.price for p in places} == {1, 2, 3, 4, None}


def test_restaurants_the_default_filters_keep_include_closed_ones(provider):
    from taberna.rating import FilterSettings, rank

    shown = rank(provider.search(WORLD, "restaurant"), FilterSettings())
    assert {r.place.open_now for r in shown} == {True, False, None}
    assert None in {r.place.price for r in shown}


def test_details_give_one_place_by_id(provider, places):
    from taberna.places.provider import PlaceGone

    assert provider.details(places[0].id) == places[0]
    with pytest.raises(PlaceGone):
        provider.details("fake-unknown")
