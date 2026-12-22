"""The combined rating over several providers: the worked example of
docs/rating.md ("Several providers") and its edges."""

from dataclasses import replace

import pytest

from taberna.places import Place, Position
from taberna.rating import (
    bayesian_score,
    bayesian_scores,
    combine,
    combined_scores,
)


def entry(provider="A", rating=4.0, count=50, histogram=None, id=None):
    id = id or f"{provider}-p"
    return Place(
        id=id,
        name="Café Rossi",
        position=Position(48.5, 9.0),
        rating=rating,
        count=count,
        category="cafe",
        address="Somewhere 1",
        provider=provider,
        url=f"https://example.org/{id}",
        histogram=histogram,
    )


def test_worked_example_of_the_doc():
    combined = combine([entry("A", 4.8, 40), entry("B", 4.2, 1200)])
    assert combined.count == 1240
    assert combined.rating == pytest.approx(4.22, abs=0.005)
    score = bayesian_score(combined.rating, combined.count, prior=4.1, weight=50)
    assert score == pytest.approx(4.21, abs=0.005)


def test_the_provider_with_many_more_ratings_dominates():
    combined = combine([entry("A", 5.0, 10), entry("B", 3.0, 990)])
    assert combined.rating == pytest.approx((10 * 5.0 + 990 * 3.0) / 1000)
    assert combined.rating < 3.05


def test_an_entry_without_rating_or_without_ratings_is_left_out():
    rated = entry("A", 4.4, 80)
    for unrated in (entry("B", None, 0), entry("B", None, 30), entry("B", 2.0, 0)):
        assert combine([rated, unrated]) == (4.4, 80, None)
        assert combine([unrated, rated]) == (4.4, 80, None)


def test_no_entry_with_a_rating_gives_no_rating():
    combined = combine([entry("A", None, 0), entry("B", 4.0, 0)])
    assert combined == (None, 0, None)


def test_one_provider_keeps_exactly_its_numbers():
    places = [
        entry("A", 4.7, 33, (1, 1, 2, 5, 24), id="a"),
        entry("A", None, 0, id="b"),
        entry("A", 4.5, 0, id="c"),
        entry("A", 3.9, 12345, id="d"),
    ]
    for place in places:
        assert combine([place]) == (place.rating, place.count, place.histogram)
    alone = bayesian_scores(places)
    assert combined_scores([[p] for p in places]) == [alone[p.id] for p in places]


def test_histograms_come_only_from_the_providers_that_give_one():
    with_histogram = entry("A", 4.0, 20, (2, 2, 2, 4, 10))
    without = entry("B", 4.5, 100)
    assert combine([with_histogram, without]).histogram == (2, 2, 2, 4, 10)
    other = entry("C", 3.0, 10, (1, 2, 4, 2, 1))
    assert combine([with_histogram, without, other]).histogram == (3, 4, 6, 6, 11)


def test_prior_and_weight_come_from_the_combined_values():
    # Twelve merged places, so the prior is their mean and not 3.8.
    merged = [[entry("A", 4.0, 10), entry("B", 5.0, 30)] for _ in range(11)]
    merged.append([entry("A", 3.0, 100)])
    scores = combined_scores(merged)
    prior = (11 * 4.75 + 3.0) / 12
    weight = 40  # the median of eleven 40s and one 100
    assert scores[0] == pytest.approx(bayesian_score(4.75, 40, prior, weight))
    assert scores[-1] == pytest.approx(bayesian_score(3.0, 100, prior, weight))


def test_the_trust_factor_scales_the_combined_weight():
    merged = [[entry("A", 4.0, 10), entry("B", 5.0, 30)] for _ in range(11)]
    merged.append([entry("A", 3.0, 100)])
    prior = (11 * 4.75 + 3.0) / 12
    scores = combined_scores(merged, factor=2.0)
    assert scores[0] == pytest.approx(bayesian_score(4.75, 40, prior, 80))


def test_an_empty_merged_place_is_an_error():
    with pytest.raises(ValueError):
        combine([])


def test_no_input_is_changed():
    entries = [entry("A", 4.0, 20, (2, 2, 2, 4, 10)), entry("B", 4.5, 100)]
    before = [replace(e) for e in entries]
    combine(entries)
    combined_scores([entries])
    assert entries == before
