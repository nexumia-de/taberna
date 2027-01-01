"""Suspicion hints (docs/rating.md, "Suspicion hints").

A hint is information for the user, never a penalty in a score; it hides
a place only when the user asks for that (`FilterSettings.hide_hints`).
Three signals; "many ratings in a short time" is not built because no
official API compared gives rating dates.
"""

from collections.abc import Iterable
from enum import Enum

from taberna.places.place import Place
from taberna.rating.shares import median_share, share

# Few ratings, very high rating.
HIGH_RATING = 4.8
FEW_RATINGS = 20

# Polarised: many 1★ and 5★, few in between (J-shaped histogram).
POLARISED_MIN_COUNT = 30
POLARISED_EXTREME_SHARE = 0.85
POLARISED_ONE_STAR_SHARE = 0.15

# Much more 5★ than usual here: the 5★ share above the search's median.
FIVE_STAR_EXCESS = 0.25


class Hint(Enum):
    FEW_RATINGS_VERY_HIGH = "few-ratings-very-high"
    POLARISED = "polarised"
    MANY_FIVE_STARS = "many-five-stars"


def place_hints(place: Place, five_star_median: float | None) -> list[Hint]:
    """The hints of one place, in the order of `Hint`.

    `five_star_median` is the median 5★ share of the search
    (`shares.median_share`), None when the search has too few
    histograms. An empty list for places without enough data.
    """
    hints = []
    if (
        place.rating is not None
        and 0 < place.count < FEW_RATINGS
        and place.rating >= HIGH_RATING
    ):
        hints.append(Hint.FEW_RATINGS_VERY_HIGH)
    histogram = place.histogram
    if histogram is not None and sum(histogram) >= POLARISED_MIN_COUNT:
        n, n1, n5 = sum(histogram), histogram[0], histogram[4]
        if (n1 + n5) / n >= POLARISED_EXTREME_SHARE and n1 / n >= POLARISED_ONE_STAR_SHARE:
            hints.append(Hint.POLARISED)
    five = share(histogram, 5)
    if (
        five is not None
        and five_star_median is not None
        and five - five_star_median >= FIVE_STAR_EXCESS
    ):
        hints.append(Hint.MANY_FIVE_STARS)
    return hints


def search_hints(places: Iterable[Place]) -> dict[str, list[Hint]]:
    """The hints of every place of one search by its id.

    `places` are all results before any filter: the median 5★ share
    comes from them.
    """
    places = list(places)
    five_star_median = median_share((p.histogram for p in places), 5)
    return {p.id: place_hints(p, five_star_median) for p in places}
