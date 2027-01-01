"""Filters and sort orders: every filter on and off, every order, ties, empty input."""

from dataclasses import replace

import pytest

from taberna.places import Place, Position
from taberna.rating import (
    SCORE_SHOWN,
    FilterSettings,
    Hint,
    SortOrder,
    Trust,
    bayesian_scores,
    offered_sort_orders,
    rank,
)

ORIGIN = Position(48.5, 9.0)
NOTHING = FilterSettings(
    min_rating=None, min_count=None, min_score=None, sort=SortOrder.SCORE
)


def place(id, rating=4.5, count=50, north_metres=0.0, open_now=None, price=None):
    return Place(
        id=id,
        name=id,
        position=Position(48.5 + north_metres / 111_195, 9.0),
        rating=rating,
        count=count,
        category="cafe",
        address="Somewhere 1",
        provider="Test provider",
        url=f"https://example.org/{id}",
        open_now=open_now,
        price=price,
    )


def ids(ranked):
    return [r.place.id for r in ranked]


def only(sort, **filters):
    return FilterSettings(
        **{"min_rating": None, "min_count": None, "min_score": None, **filters},
        sort=sort,
    )


# Defaults


def test_defaults_are_those_of_the_docs():
    settings = FilterSettings()
    assert settings.min_rating == 4.0
    assert settings.min_count == 20
    assert settings.min_score is None
    assert settings.sort is SortOrder.PROVIDER
    assert settings.open_now is False
    assert settings.prices == {1, 2, 3, 4}


def test_rank_uses_the_default_settings():
    places = [place("good"), place("low", rating=3.9), place("few", count=19)]
    assert ids(rank(places)) == ["good"]


# Empty input


@pytest.mark.parametrize("sort", list(SortOrder))
def test_empty_input(sort):
    assert rank([], only(sort), ORIGIN) == []
    assert rank([], FilterSettings(sort=sort), ORIGIN) == []


# Minimum rating


def test_minimum_rating_keeps_the_limit_and_above():
    places = [place("a", 4.0), place("b", 3.99), place("c", 4.8)]
    assert ids(rank(places, only(SortOrder.RATING, min_rating=4.0))) == ["c", "a"]


def test_minimum_rating_hides_places_without_rating():
    places = [place("a", 4.5), place("none", None, 0)]
    assert ids(rank(places, only(SortOrder.SCORE, min_rating=0.0))) == ["a"]


def test_minimum_rating_off_keeps_every_rating():
    places = [place("a", 1.0), place("none", None, 0), place("b", 4.9)]
    assert ids(rank(places, only(SortOrder.RATING))) == ["b", "a", "none"]


# Minimum count


def test_minimum_count_keeps_the_limit_and_above():
    places = [place("a", count=20), place("b", count=19), place("c", count=500)]
    assert ids(rank(places, only(SortOrder.COUNT, min_count=20))) == ["c", "a"]


def test_minimum_count_off_keeps_every_count():
    places = [place("a", count=0), place("b", count=3)]
    assert ids(rank(places, only(SortOrder.COUNT))) == ["b", "a"]


# Minimum score


def test_minimum_score_keeps_the_limit_and_above():
    places = [place("low", 3.0, 100), place("high", 5.0, 100), place("mid", 4.0, 10)]
    scores = bayesian_scores(places)
    limit = scores["mid"]
    kept = rank(places, only(SortOrder.SCORE, min_score=limit))
    assert ids(kept) == ["high", "mid"]
    assert all(r.score >= limit for r in kept)


def test_minimum_score_hides_places_without_score():
    places = [place("a", 4.5), place("none", None, 0), place("zero", 4.9, 0)]
    assert ids(rank(places, only(SortOrder.SCORE, min_score=0.0))) == ["a"]


def test_minimum_score_off_keeps_places_without_score():
    places = [place("none", None, 0), place("a", 4.5)]
    assert ids(rank(places, NOTHING)) == ["a", "none"]


def test_all_filters_together():
    places = [
        place("ok", 4.5, 100),
        place("low", 3.5, 100),
        place("few", 4.9, 5),
        place("none", None, 0),
    ]
    settings = FilterSettings(min_rating=4.0, min_count=20, min_score=3.0)
    assert ids(rank(places, settings)) == ["ok"]


# Open now and price (docs/rating.md, "Open now and price")


def test_open_now_off_keeps_open_closed_and_unknown():
    places = [place("open", open_now=True), place("closed", open_now=False), place("unknown")]
    assert ids(rank(places, only(SortOrder.PROVIDER))) == ["open", "closed", "unknown"]


def test_open_now_hides_closed_places_and_keeps_unknown_hours():
    places = [place("open", open_now=True), place("closed", open_now=False), place("unknown")]
    assert ids(rank(places, only(SortOrder.PROVIDER, open_now=True))) == ["open", "unknown"]


def test_every_price_level_is_kept_by_default():
    places = [place(f"p{level}", price=level) for level in (1, 2, 3, 4)] + [place("unknown")]
    assert ids(rank(places, only(SortOrder.PROVIDER))) == ["p1", "p2", "p3", "p4", "unknown"]


@pytest.mark.parametrize(
    ("prices", "kept"),
    [({1}, ["p1", "unknown"]), ({2, 4}, ["p2", "p4", "unknown"]), (set(), ["unknown"])],
)
def test_price_keeps_the_selected_levels_and_unknown_prices(prices, kept):
    places = [place(f"p{level}", price=level) for level in (1, 2, 3, 4)] + [place("unknown")]
    assert ids(rank(places, only(SortOrder.PROVIDER, prices=frozenset(prices)))) == kept


def test_open_now_and_price_together_with_the_other_filters():
    places = [
        place("kept", open_now=True, price=2),
        place("closed", open_now=False, price=2),
        place("dear", open_now=True, price=4),
        place("low", rating=3.0, open_now=True, price=2),
        place("unknown"),
    ]
    settings = FilterSettings(min_rating=4.0, min_count=20, open_now=True, prices=frozenset({1, 2}))
    assert ids(rank(places, settings)) == ["kept", "unknown"]


def test_the_open_now_and_price_filters_leave_the_score_alone():
    places = [place("open", open_now=True, count=500), place("closed", rating=3.0, open_now=False)]
    every = {r.place.id: r.score for r in rank(places, only(SortOrder.PROVIDER))}
    filtered = rank(places, only(SortOrder.PROVIDER, open_now=True))
    assert [(r.place.id, r.score) for r in filtered] == [("open", every["open"])]


# Score and prior come from all results


def test_scores_are_those_of_all_results_before_filtering():
    places = [place(f"p{i}", 3.0 + i * 0.2, 10 + i * 30) for i in range(10)]
    all_scores = bayesian_scores(places)
    for r in rank(places, FilterSettings(min_rating=4.0, min_count=200)):
        assert r.score == all_scores[r.place.id]


def test_place_without_rating_has_no_score_not_zero():
    (ranked,) = rank([place("none", None, 0)], NOTHING)
    assert ranked.score is None


# Sort orders


def test_score_order_ranks_the_well_known_place_first():
    places = [place(f"p{i}", 4.1, 50) for i in range(8)] + [
        place("few", 5.0, 12),
        place("well-known", 4.6, 2000),
    ]
    ranked = rank(places, NOTHING)
    assert ids(ranked)[:2] == ["well-known", "few"]
    assert [r.score for r in ranked] == sorted((r.score for r in ranked), reverse=True)


@pytest.mark.parametrize("trust", list(Trust))
def test_rank_scores_with_the_trust_factor(trust):
    places = [place(f"p{i}", 4.1, 50) for i in range(8)] + [place("few", 5.0, 12)]
    expected = bayesian_scores(places, trust.factor)
    assert {r.place.id: r.score for r in rank(places, NOTHING, factor=trust.factor)} == expected


def test_low_trust_moves_few_perfect_ratings_of_the_fake_data_down():
    """Issue #33, done when: switching from High to Low moves a place
    with few perfect ratings down the score order."""
    from taberna.places import BoundingBox, FakeProvider

    # The app searches one category at a time; fake-035 is 5.0 from 12 ratings.
    restaurants = FakeProvider().search(BoundingBox(-90, -180, 90, 180), "restaurant")
    position = {
        trust: ids(rank(restaurants, NOTHING, factor=trust.factor)).index("fake-035")
        for trust in Trust
    }
    assert position[Trust.HIGH] < position[Trust.MEDIUM] < position[Trust.LOW]


def test_trust_leaves_the_other_orders_alone():
    places = [place(f"p{i}", 4.0 + i / 10, 10 * (i + 1)) for i in range(6)]
    for sort in (SortOrder.PROVIDER, SortOrder.RATING, SortOrder.COUNT):
        settings = only(sort)
        assert ids(rank(places, settings, factor=Trust.LOW.factor)) == ids(
            rank(places, settings, factor=Trust.HIGH.factor)
        )


def test_provider_order_keeps_the_order_of_the_results():
    places = [
        place("b", 4.1, 30),
        place("none", None, 0),
        place("a", 4.9, 3000),
        place("c", 3.0, 1),
    ]
    assert ids(rank(places, only(SortOrder.PROVIDER))) == ["b", "none", "a", "c"]


def test_rating_order_is_highest_first():
    places = [place("a", 4.1), place("b", 4.9), place("c", 3.0)]
    assert ids(rank(places, only(SortOrder.RATING))) == ["b", "a", "c"]


def test_count_order_is_most_first():
    places = [place("a", count=30), place("b", count=3000), place("c", count=1)]
    assert ids(rank(places, only(SortOrder.COUNT))) == ["b", "a", "c"]


def test_distance_order_is_nearest_first_with_metres():
    places = [place("far", north_metres=900), place("near", north_metres=100)]
    ranked = rank(places, only(SortOrder.DISTANCE), ORIGIN)
    assert ids(ranked) == ["near", "far"]
    assert [r.distance for r in ranked] == pytest.approx([100, 900], abs=1)


def test_distance_order_needs_an_origin():
    with pytest.raises(ValueError):
        rank([place("a")], only(SortOrder.DISTANCE))


def test_without_origin_there_is_no_distance():
    (ranked,) = rank([place("a")], NOTHING)
    assert ranked.distance is None


@pytest.mark.parametrize("sort", [s for s in SortOrder if s is not SortOrder.PROVIDER])
def test_places_without_rating_come_last(sort):
    places = [
        place("none-near", None, 0, north_metres=10),
        place("rated-low", 1.0, 1, north_metres=900),
        place("none-far", None, 0, north_metres=2000),
        place("rated-high", 4.9, 500, north_metres=500),
    ]
    order = ids(rank(places, only(sort), ORIGIN))
    assert order[2:] == ["none-near", "none-far"]


# Ties


@pytest.mark.parametrize("sort", list(SortOrder))
def test_ties_keep_the_input_order(sort):
    places = [place(id) for id in ["c", "a", "d", "b"]]
    assert ids(rank(places, only(sort), ORIGIN)) == ["c", "a", "d", "b"]


def test_ties_among_places_without_rating_keep_the_input_order():
    places = [place("z", None, 0), place("a", 4.0), place("y", None, 0)]
    assert ids(rank(places, NOTHING)) == ["a", "z", "y"]


def test_rank_accepts_any_iterable():
    assert ids(rank(iter([place("a"), place("b")]), NOTHING)) == ["a", "b"]


def test_score_order_puts_rated_places_without_score_before_unrated():
    places = [place("none", None, 0), place("zero", 4.9, 0), place("a", 4.0)]
    assert ids(rank(places, NOTHING)) == ["a", "zero", "none"]


def test_places_sharing_an_id_keep_their_own_score():
    places = [place("x", 4.9, 500), place("x", 3.0, 25)]
    first, second = rank(places, NOTHING)
    assert first.place.rating == 4.9
    assert first.score > second.score


# Settings


@pytest.mark.parametrize(
    "wrong",
    [
        {"min_rating": 5.1},
        {"min_rating": -0.1},
        {"min_score": 40.0},
        {"min_count": -1},
        {"prices": frozenset({0})},
        {"prices": frozenset({5, 1})},
    ],
)
def test_settings_outside_the_range_are_rejected(wrong):
    with pytest.raises(ValueError):
        FilterSettings(**wrong)


def test_settings_at_the_limits_are_accepted():
    FilterSettings(min_rating=0.0, min_count=0, min_score=5.0)
    FilterSettings(min_rating=5.0, min_score=0.0)
    assert FilterSettings(prices=[2, 1]).prices == frozenset({1, 2})


# Hiding places with suspicion hints (docs/rating.md, "Suspicion hints")


def test_a_hint_hides_a_place_only_when_the_user_asks():
    few, usual = place("few", rating=5.0, count=5), place("usual")
    everything = FilterSettings(min_rating=None, min_count=None)
    kept = rank([few, usual], everything)
    assert [(r.place.id, r.hints) for r in kept] == [("few", (Hint.FEW_RATINGS_VERY_HIGH,)), ("usual", ())]
    hidden = rank([few, usual], replace(everything, hide_hints=True))
    assert [r.place.id for r in hidden] == ["usual"]


def test_the_usual_5_star_share_comes_from_every_place_before_the_filters():
    others = [replace(place(f"o{i}", rating=3.0), histogram=(0, 0, 50, 0, 0)) for i in range(10)]
    many = replace(place("many", rating=4.8), histogram=(0, 0, 0, 10, 40))
    (only,) = rank([many, *others], FilterSettings(min_rating=4.0, min_count=None))
    assert only.place.id == "many" and only.hints == (Hint.MANY_FIVE_STARS,)


# Offered sort orders (docs/decisions/score-hidden.md)


def test_the_score_is_hidden_until_foursquare_allows_it():
    assert SCORE_SHOWN is False
    assert FilterSettings().sort is not SortOrder.SCORE
    assert FilterSettings().min_score is None


def test_offered_sort_orders_without_score_and_distance_only_with_position():
    assert offered_sort_orders(origin_known=True) == (
        SortOrder.PROVIDER,
        SortOrder.RATING,
        SortOrder.COUNT,
        SortOrder.DISTANCE,
    )
    assert offered_sort_orders(origin_known=False) == (
        SortOrder.PROVIDER,
        SortOrder.RATING,
        SortOrder.COUNT,
    )


def test_offered_sort_orders_include_the_score_once_shown(monkeypatch):
    monkeypatch.setattr("taberna.rating.filters.SCORE_SHOWN", True)
    assert SortOrder.SCORE in offered_sort_orders(origin_known=False)
