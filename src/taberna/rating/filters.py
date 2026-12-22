"""Filters and sort orders of the results (docs/rating.md, "Filters").

`rank()` is the one function the UI calls: it takes all results of the
current search and the filter settings and returns what the result
list shows, with score and distance per place.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from enum import Enum
from typing import NamedTuple

from taberna.places.distance import distance_metres
from taberna.places.place import PRICE_LEVELS, Place, Position
from taberna.rating.bayes import bayesian_score, confidence_weight, prior_mean
from taberna.rating.hints import Hint, place_hints
from taberna.rating.shares import median_share


# Foursquare's terms may forbid showing a score computed from its
# rating (docs/decisions/score-hidden.md). Until Foursquare says it is
# allowed, the UI offers no score sort or filter and shows no score.
SCORE_SHOWN = False


class SortOrder(Enum):
    PROVIDER = "provider"
    SCORE = "score"
    RATING = "rating"
    COUNT = "count"
    DISTANCE = "distance"


@dataclass(frozen=True)
class FilterSettings:
    """What the user filters and sorts by; None switches a filter off.

    `open_now` keeps only the places that are open (and those with
    unknown hours); `prices` are the price levels kept, all by default
    (places with unknown price are always kept). `hide_hints` hides the
    places with a suspicion hint (rating/hints.py); off by default, a
    hint alone never hides a place.
    """

    min_rating: float | None = 4.0
    min_count: int | None = 20
    min_score: float | None = None
    sort: SortOrder = SortOrder.PROVIDER
    open_now: bool = False
    prices: frozenset[int] = frozenset(PRICE_LEVELS)
    hide_hints: bool = False

    def __post_init__(self):
        object.__setattr__(self, "prices", frozenset(self.prices))
        if not self.prices <= set(PRICE_LEVELS):
            raise ValueError(f"prices {sorted(self.prices)} are not all within 1-4")
        for name in ("min_rating", "min_score"):
            value = getattr(self, name)
            if value is not None and not 0 <= value <= 5:
                raise ValueError(f"{name} {value} is outside 0-5")
        if self.min_count is not None and self.min_count < 0:
            raise ValueError(f"min_count {self.min_count} is negative")


def offered_sort_orders(origin_known: bool) -> tuple[SortOrder, ...]:
    """The sort orders the filter page offers, in the order it lists them.

    Distance needs the own position; score only once `SCORE_SHOWN`.
    """
    return tuple(
        order
        for order in SortOrder
        if (order is not SortOrder.SCORE or SCORE_SHOWN)
        and (order is not SortOrder.DISTANCE or origin_known)
    )


class RankedPlace(NamedTuple):
    """One place of the result list.

    `score` is None when the place has no score (shown as "–" once
    `SCORE_SHOWN`; never shown before);
    `distance` is in metres, None when `rank()` got no origin;
    `hints` are its suspicion hints, mostly none.
    """

    place: Place
    score: float | None
    distance: float | None
    hints: tuple[Hint, ...] = ()


def rank(
    places: Iterable[Place],
    settings: FilterSettings = FilterSettings(),
    origin: Position | None = None,
    factor: float = 1.0,
) -> list[RankedPlace]:
    """Filter and sort the results of one search.

    `places` are all results before any filter, because the prior and
    weight of the score and the median behind a hint come from them.
    `origin` is where distances are measured from; sorting by distance
    needs it. `factor` scales the confidence weight (`Trust.factor`, the
    Preferences row "Trust in Few Ratings").

    Places with unknown hours pass "open now" and places with unknown
    price pass every price selection; the row marks them instead.
    Provider order keeps the order of `places`, which is the provider's
    own sort (Foursquare: `sort=RATING`). Places without rating are
    hidden by a minimum rating and come last in every other sort order;
    in score order, rated places without score come just before them.
    Ties keep the order of `places`.
    """
    if settings.sort is SortOrder.DISTANCE and origin is None:
        raise ValueError("sorting by distance needs an origin")
    places = list(places)
    prior, weight = prior_mean(places), confidence_weight(places, factor)
    five_star_median = median_share((p.histogram for p in places), 5)
    ranked = [
        RankedPlace(
            p,
            bayesian_score(p.rating, p.count, prior, weight),
            None if origin is None else distance_metres(origin, p.position),
            tuple(place_hints(p, five_star_median)),
        )
        for p in places
    ]
    kept = [r for r in ranked if _passes(r, settings)]
    return sorted(kept, key=_SORT_KEYS[settings.sort])


def _passes(ranked: RankedPlace, settings: FilterSettings) -> bool:
    place = ranked.place
    if settings.min_rating is not None and (
        place.rating is None or place.rating < settings.min_rating
    ):
        return False
    if settings.min_count is not None and place.count < settings.min_count:
        return False
    if settings.min_score is not None and (
        ranked.score is None or ranked.score < settings.min_score
    ):
        return False
    # Unknown hours and an unknown price are kept: the row says so.
    if settings.open_now and place.open_now is False:
        return False
    if place.price is not None and place.price not in settings.prices:
        return False
    if settings.hide_hints and ranked.hints:
        return False
    return True


def _high_first(value: float | None, rated: bool = True) -> tuple[bool, float]:
    """A sort key: high values first, unrated places and None last."""
    if value is None or not rated:
        return (True, 0.0)
    return (False, -value)


_SORT_KEYS = {
    SortOrder.PROVIDER: lambda r: 0,
    SortOrder.SCORE: lambda r: (r.place.rating is None, *_high_first(r.score)),
    SortOrder.RATING: lambda r: _high_first(r.place.rating),
    SortOrder.COUNT: lambda r: _high_first(r.place.count, r.place.rating is not None),
    SortOrder.DISTANCE: lambda r: (r.place.rating is None, r.distance),
}
