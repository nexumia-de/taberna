"""Places several providers know, as one place with the combined values."""

from dataclasses import replace

import pytest

from taberna.places import BoundingBox, FakeProvider, Place, Position, SecondFakeProvider
from taberna.rating import FilterSettings, SortOrder, combined_scores, merge, merged_place, rank, rated_by

WORLD = BoundingBox(-90, -180, 90, 180)


def entry(provider="A", rating=4.0, count=50, id="1", name="Café Rosa", latitude=48.5, **more):
    return Place(id, name, Position(latitude, 9.0), rating, count, "cafe", "", provider, "", **more)


def test_hours_website_and_wheelchair_access_are_the_first_entrys_that_has_one():
    a = entry("A", 4.8, 40, opening_hours="Every day: 10:00–18:00", wheelchair="Accessible")
    b = entry("B", 4.2, 1200, "9", "Rosa", opening_hours="Open 24 hours", website="https://example.org")
    place = merged_place([a, b])
    assert (place.opening_hours, place.website, place.wheelchair) == (
        "Open 24 hours",
        "https://example.org",
        "Accessible",
    )


def test_a_merged_place_has_the_combined_values_and_keeps_the_entries():
    a, b = entry("A", 4.8, 40), entry("B", 4.2, 1200, "9", "Rosa", open_now=True, price=2)
    a = replace(a, address="Marktplatz 1")
    place = merged_place([a, b])
    assert place.rating == pytest.approx((192 + 5040) / 1240)
    assert place.count == 1240
    # The entry with the most ratings leads, whatever the order given.
    assert place.entries == (b, a) and merged_place([b, a]) == place
    assert (place.id, place.name, place.provider) == ("9", "Rosa", "B")
    assert (place.address, place.open_now, place.price) == ("Marktplatz 1", True, 2)
    assert place.keys == {("A", "1"), ("B", "9")}
    assert rated_by(place) == 2


def test_one_entry_stays_exactly_as_it_is():
    a = entry()
    assert merged_place([a]) is a
    assert a.sources == (a,) and rated_by(a) == 1
    assert rated_by(entry(rating=None, count=0)) == 0


def test_an_entry_without_rating_does_not_count_as_a_rating_provider():
    place = merged_place([entry("A", 4.4, 393), entry("B", None, 0, "9")])
    assert (place.rating, place.count) == (4.4, 393)
    assert rated_by(place) == 1 and len(place.sources) == 2


def test_one_answer_keeps_the_providers_order():
    places = [entry(id="1", rating=3.0), entry(id="2", rating=5.0, name="Post"), entry(id="3", rating=None, count=0)]
    assert merge([places]) == places
    assert merge([[], places]) == places
    assert merge([]) == []


def test_several_answers_list_the_best_combined_rating_first():
    a = [entry("A", 4.9, 10), entry("A", 4.0, 100, "2", "Zur Post", 48.6), entry("A", None, 0, "3", "Leer", 48.7)]
    b = [entry("B", 3.0, 990, "9"), entry("B", 4.0, 200, "8", "Kranich", 48.8)]
    places = merge([a, b])
    assert [p.name for p in places] == ["Kranich", "Zur Post", "Café Rosa", "Leer"]
    assert merge([b, a]) == places


@pytest.mark.parametrize("minimum", [3.2, 3.4, 3.6, 3.8, 4.0, 4.2, 4.4, 4.6, 4.8])
def test_a_place_both_rate_with_the_minimum_passes_the_filter(minimum):
    """The weighted mean of 3.2 and 3.2 must not end just below 3.2."""
    settings = FilterSettings(min_rating=minimum, min_count=None)
    for a in range(20, 60):
        for b in range(20, 60):
            place = merged_place([entry("A", minimum, a), entry("B", minimum, b, "9")])
            assert place.rating == minimum and rank([place], settings), (a, b)


def test_rank_filters_sorts_and_scores_by_the_combined_values():
    places = merge([FakeProvider().search(WORLD, None), SecondFakeProvider().search(WORLD, None)])
    settings = FilterSettings(min_rating=None, min_count=None, sort=SortOrder.COUNT)
    ranked = rank(places, settings)
    assert [r.place.count for r in ranked if r.place.rating] == sorted(
        (p.count for p in places if p.rating), reverse=True
    )
    # The same scores as the pure module computes from the entries.
    expected = combined_scores([p.sources for p in places])
    assert [r.score for r in rank(places, FilterSettings(None, None))] == pytest.approx(expected)
    vista = next(p for p in places if ("Sample data", "fake-009") in p.keys)
    assert len(vista.sources) == 2 and vista.rating == pytest.approx((3100 * 4.4 + 860 * 4.1) / 3960)


def test_the_sample_providers_share_twelve_places():
    places = merge([FakeProvider().search(WORLD, None), SecondFakeProvider().search(WORLD, None)])
    assert sum(len(p.sources) == 2 for p in places) == 12
    assert len(places) == 35 + 17 - 12
