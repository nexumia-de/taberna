"""The Bayesian score (docs/rating.md, "Bayesian score").

    score = (C * m + count * rating) / (C + count)

`m` and `C` come from the current results: only places with a rating
and at least one rating behind it take part, because only they can get
a score.
"""

from collections.abc import Iterable
from enum import Enum
from statistics import fmean, median
from typing import Protocol

from taberna.places.place import Place

FALLBACK_PRIOR = 3.8
MIN_RESULTS_FOR_PRIOR = 10
MIN_CONFIDENCE_WEIGHT = 10
MAX_CONFIDENCE_WEIGHT = 200


class Trust(Enum):
    """The Preferences row "Trust in Few Ratings": how much `C` trusts
    few ratings, as a factor on the median count (docs/rating.md)."""

    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"

    @property
    def factor(self) -> float:
        return _FACTORS[self]


_FACTORS = {Trust.HIGH: 0.5, Trust.MEDIUM: 1.0, Trust.LOW: 2.0}


class Rated(Protocol):
    """What `m` and `C` read of a result: a `Place`, or the combined
    values of a place found by several providers (`rating/combined.py`).
    """

    @property
    def rating(self) -> float | None: ...

    @property
    def count(self) -> int: ...


def _rated(places: Iterable[Rated]) -> list[Rated]:
    return [p for p in places if p.rating is not None and p.count > 0]


def prior_mean(places: Iterable[Rated]) -> float:
    """`m`: the mean rating of the results, 3.8 for fewer than 10."""
    rated = _rated(places)
    if len(rated) < MIN_RESULTS_FOR_PRIOR:
        return FALLBACK_PRIOR
    return fmean(p.rating for p in rated)


def confidence_weight(places: Iterable[Rated], factor: float = 1.0) -> float:
    """`C`: the median count of the results times `factor` (`Trust.factor`),
    clamped to 10...200 after the factor."""
    if not factor > 0:
        raise ValueError(f"factor {factor} is not above 0")
    rated = _rated(places)
    if not rated:
        return float(MIN_CONFIDENCE_WEIGHT)
    typical = median(p.count for p in rated) * factor
    return float(min(max(typical, MIN_CONFIDENCE_WEIGHT), MAX_CONFIDENCE_WEIGHT))


def bayesian_score(
    rating: float | None, count: int, prior: float, weight: float
) -> float | None:
    """The score of one place; None without a rating or without ratings."""
    if rating is None or count <= 0:
        return None
    return (weight * prior + count * rating) / (weight + count)


def bayesian_scores(places: Iterable[Place], factor: float = 1.0) -> dict[str, float | None]:
    """The score of every place by its id.

    `places` are all results of the current search before any filter:
    `m` and `C` come from them, so a filtered list would shift them.
    """
    places = list(places)
    prior = prior_mean(places)
    weight = confidence_weight(places, factor)
    return {p.id: bayesian_score(p.rating, p.count, prior, weight) for p in places}
