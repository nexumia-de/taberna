"""The Bayesian score: the worked examples of docs/rating.md and its edges."""

import pytest

from taberna.places import Place, Position
from taberna.rating import (
    Trust,
    bayesian_score,
    bayesian_scores,
    confidence_weight,
    prior_mean,
)


def place(id="p", rating=4.0, count=50):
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
    )


def results(n, rating=4.0, count=50):
    return [place(f"p{i}", rating, count) for i in range(n)]


def test_few_ratings_at_the_top_score_below_many_good_ones():
    few = bayesian_score(5.0, 12, prior=4.1, weight=50)
    many = bayesian_score(4.6, 2000, prior=4.1, weight=50)
    assert few == pytest.approx(4.27, abs=0.005)
    assert many == pytest.approx(4.59, abs=0.005)
    assert many > few


def test_formula():
    assert bayesian_score(5.0, 10, prior=3.0, weight=10) == pytest.approx(4.0)


def test_no_rating_or_no_count_gets_no_score():
    assert bayesian_score(None, 30, prior=4.0, weight=50) is None
    assert bayesian_score(4.5, 0, prior=4.0, weight=50) is None
    assert bayesian_score(0.0, 0, prior=4.0, weight=50) is None


def test_a_real_zero_rating_is_scored():
    assert bayesian_score(0.0, 50, prior=4.0, weight=50) == pytest.approx(2.0)


def test_prior_is_the_mean_rating():
    ratings = [3.0, 4.0, 5.0, 4.0, 4.0, 3.0, 5.0, 4.0, 4.0, 5.0]
    places = [place(f"p{i}", r) for i, r in enumerate(ratings)]
    assert prior_mean(places) == pytest.approx(4.1)


@pytest.mark.parametrize("n", [0, 1, 9])
def test_prior_falls_back_below_ten_results(n):
    assert prior_mean(results(n, rating=4.9)) == 3.8


def test_prior_counts_only_places_that_can_be_scored():
    unscored = [place(f"u{i}", None, 0) for i in range(5)] + [place("z", 4.9, 0)]
    assert prior_mean(results(9, rating=4.9) + unscored) == 3.8
    assert prior_mean(results(10, rating=4.9) + unscored) == pytest.approx(4.9)


def test_weight_is_the_median_count():
    counts = [20, 30, 40, 100, 5000]
    assert confidence_weight([place(f"p{i}", 4.0, c) for i, c in enumerate(counts)]) == 40
    assert confidence_weight([place("a", 4.0, 20), place("b", 4.0, 30)]) == 25


def test_weight_is_clamped_to_ten():
    assert confidence_weight(results(5, count=3)) == 10


def test_weight_is_clamped_to_200():
    assert confidence_weight(results(5, count=900)) == 200


def test_weight_without_results_is_the_lower_clamp():
    assert confidence_weight([]) == 10
    assert confidence_weight([place("a", None, 0)]) == 10


@pytest.mark.parametrize(
    ("trust", "weight"), [(Trust.HIGH, 20), (Trust.MEDIUM, 40), (Trust.LOW, 80)]
)
def test_trust_scales_the_median_count(trust, weight):
    counts = [20, 30, 40, 100, 5000]
    places = [place(f"p{i}", 4.0, c) for i, c in enumerate(counts)]
    assert confidence_weight(places, trust.factor) == weight


@pytest.mark.parametrize("factor", [0, -1, float("nan")])
def test_a_factor_not_above_zero_is_an_error(factor):
    with pytest.raises(ValueError):
        confidence_weight(results(5, count=60), factor)


def test_medium_trust_is_the_weight_without_a_factor():
    assert Trust.MEDIUM.factor == 1
    assert confidence_weight(results(5, count=60), Trust.MEDIUM.factor) == confidence_weight(results(5, count=60))


@pytest.mark.parametrize(("count", "weight"), [(15, 10), (19, 10), (30, 15)])
def test_high_trust_is_clamped_to_ten_after_the_factor(count, weight):
    assert confidence_weight(results(5, count=count), Trust.HIGH.factor) == weight


@pytest.mark.parametrize(("count", "weight"), [(120, 200), (101, 200), (90, 180)])
def test_low_trust_is_clamped_to_200_after_the_factor(count, weight):
    assert confidence_weight(results(5, count=count), Trust.LOW.factor) == weight


def test_high_trust_brings_a_median_above_200_below_the_clamp():
    assert confidence_weight(results(5, count=300)) == 200
    assert confidence_weight(results(5, count=300), Trust.HIGH.factor) == 150


def test_low_trust_brings_a_median_below_ten_above_the_clamp():
    assert confidence_weight(results(5, count=8)) == 10
    assert confidence_weight(results(5, count=8), Trust.LOW.factor) == 16


@pytest.mark.parametrize("trust", list(Trust))
def test_trust_without_results_is_the_lower_clamp(trust):
    assert confidence_weight([], trust.factor) == 10


def test_lower_trust_scores_few_perfect_ratings_lower():
    places = results(10, rating=4.0, count=50) + [place("few", 5.0, 5)]
    scores = {t: bayesian_scores(places, t.factor)["few"] for t in Trust}
    assert scores[Trust.HIGH] > scores[Trust.MEDIUM] > scores[Trust.LOW]
    m = prior_mean(places)
    assert scores[Trust.LOW] == pytest.approx((100 * m + 5 * 5.0) / 105)


def test_scores_use_the_prior_and_weight_of_the_results():
    places = results(8, rating=4.1, count=50) + [
        place("few", 5.0, 12),
        place("well-known", 4.6, 2000),
    ]
    scores = bayesian_scores(places)
    m = prior_mean(places)
    assert m == pytest.approx(4.24)
    assert scores["few"] == pytest.approx((50 * m + 12 * 5.0) / 62)
    assert scores["well-known"] == pytest.approx((50 * m + 2000 * 4.6) / 2050)
    assert scores["well-known"] > scores["few"]


def test_scores_of_an_empty_list():
    assert bayesian_scores([]) == {}


def test_scores_of_a_place_without_rating_is_none_not_zero():
    scores = bayesian_scores([place("a", 4.5, 40), place("b", None, 0)])
    assert scores["b"] is None
    assert scores["a"] is not None


def test_scores_leave_out_a_rating_without_count():
    rated = results(10, rating=4.0, count=50)
    unrated = place("z", 4.9, 0)
    scores = bayesian_scores(rated + [unrated])
    assert scores["z"] is None
    assert scores["p0"] == bayesian_scores(rated)["p0"]


def test_scores_accept_any_iterable():
    assert list(bayesian_scores(iter(results(2)))) == ["p0", "p1"]
