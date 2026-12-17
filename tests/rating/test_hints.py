"""Suspicion hints: each signal just above and just below its threshold
(docs/rating.md, "Suspicion hints")."""

from dataclasses import replace

import pytest

from taberna.places import Place, Position
from taberna.rating import Hint, median_share, place_hints, search_hints


def place(id="p", rating=4.0, count=50, histogram=None):
    return Place(
        id=id,
        name=id,
        position=Position(48.5, 9.0),
        rating=rating,
        count=count,
        category="cafe",
        address="Somewhere 1",
        provider="Test provider",
        url=f"https://example.org/{id}",
        histogram=histogram,
    )


def with_histogram(histogram, id="p"):
    n = sum(histogram)
    rating = sum(stars * k for stars, k in zip(range(1, 6), histogram)) / n
    return place(id, round(rating, 2), n, histogram)


@pytest.mark.parametrize(
    ("rating", "count", "hinted"),
    [
        (4.8, 19, True),
        (5.0, 1, True),
        (4.79, 19, False),
        (4.8, 20, False),
        (4.8, 0, False),
        (None, 5, False),
    ],
)
def test_few_ratings_very_high(rating, count, hinted):
    hints = place_hints(place(rating=rating, count=count), None)
    assert (Hint.FEW_RATINGS_VERY_HIGH in hints) is hinted


@pytest.mark.parametrize(
    ("histogram", "hinted"),
    [
        ((16, 2, 2, 11, 69), True),  # 85 % at the ends, 16 % 1★
        ((14, 1, 0, 14, 71), False),  # 1★ share 14 %
        ((20, 6, 5, 5, 64), False),  # 84 % at the ends
        ((6, 0, 0, 0, 23), False),  # only 29 ratings
        ((6, 0, 0, 0, 24), True),  # 30 ratings
    ],
)
def test_polarised(histogram, hinted):
    hints = place_hints(with_histogram(histogram), None)
    assert (Hint.POLARISED in hints) is hinted


@pytest.mark.parametrize(
    ("five_stars", "hinted"),
    [(76, True), (75, True), (74, False)],
)
def test_many_five_stars_against_the_median(five_stars, hinted):
    histogram = (0, 0, 0, 100 - five_stars, five_stars)
    hints = place_hints(with_histogram(histogram), five_star_median=0.5)
    assert (Hint.MANY_FIVE_STARS in hints) is hinted


def test_no_histogram_gives_only_the_count_signal():
    assert place_hints(place(rating=4.5, count=200), 0.5) == []
    assert place_hints(place(rating=4.9, count=5), 0.5) == [Hint.FEW_RATINGS_VERY_HIGH]


def test_a_place_with_several_hints():
    suspicious = with_histogram((3, 0, 0, 0, 16))  # 19 ratings, 4.37
    suspicious = replace(suspicious, rating=4.9)
    polarised = with_histogram((20, 0, 0, 0, 80))
    assert place_hints(suspicious, 0.5) == [Hint.FEW_RATINGS_VERY_HIGH, Hint.MANY_FIVE_STARS]
    assert place_hints(polarised, 0.5) == [Hint.POLARISED, Hint.MANY_FIVE_STARS]


def test_the_median_needs_ten_places_with_a_histogram():
    usual = [with_histogram((5, 5, 10, 30, 50), f"u{i}") for i in range(9)]
    unusual = with_histogram((0, 0, 0, 20, 80), "x")
    without = place("n", 4.5, 300)
    assert median_share([p.histogram for p in usual + [unusual, without]], 5) == 0.5
    few = search_hints(usual[:8] + [unusual, without])
    assert few["x"] == []
    enough = search_hints(usual + [unusual, without])
    assert enough["x"] == [Hint.MANY_FIVE_STARS]
    assert enough["n"] == []
    assert all(enough[p.id] == [] for p in usual)


def test_an_empty_histogram_has_no_share():
    assert place_hints(place(rating=None, count=0, histogram=(0, 0, 0, 0, 0)), 0.5) == []
