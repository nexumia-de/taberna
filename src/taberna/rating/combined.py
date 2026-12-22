"""The combined rating of a place found by several providers
(docs/rating.md, "Several providers").

    rating    = sum(count_i * rating_i) / sum(count_i)
    count     = sum(count_i)
    histogram = per-star sum of the histograms the providers give

Only provider entries with a rating and at least one rating behind it
take part. The Bayesian score of a merged place is the one of
`rating/bayes.py`, computed from these combined values, with `m` and
`C` from the combined values of the whole search.

Pure functions, no UI. `rating/merged.py` makes the places the UI shows
of these values, only for providers whose terms allow it.
"""

from collections.abc import Iterable, Sequence
from typing import NamedTuple

from taberna.places.place import Place
from taberna.rating.bayes import bayesian_score, confidence_weight, prior_mean

Histogram = tuple[int, int, int, int, int]


class Combined(NamedTuple):
    """The combined values of one merged place.

    `rating` is None when no provider entry has a rating with at least
    one rating behind it; `histogram` is None when no such entry gives
    one.
    """

    rating: float | None
    count: int
    histogram: Histogram | None


def combine(entries: Sequence[Place]) -> Combined:
    """The combined rating, count and histogram of one merged place.

    `entries` are the per-provider entries of the place. A single entry
    keeps its own values unchanged, so a place found by one provider
    gets exactly the numbers it had before.
    """
    if not entries:
        raise ValueError("a merged place needs at least one entry")
    if len(entries) == 1:
        only = entries[0]
        return Combined(only.rating, only.count, only.histogram)
    kept = [e for e in entries if e.rating is not None and e.count > 0]
    if not kept:
        return Combined(None, 0, None)
    count = sum(e.count for e in kept)
    # Rounded, or 3.2 and 3.2 give 3.1999999999999997, which "3.2 or more" hides.
    rating = round(sum(e.count * e.rating for e in kept) / count, 6)
    return Combined(rating, count, _summed([e.histogram for e in kept]))


def _summed(histograms: Iterable[Histogram | None]) -> Histogram | None:
    given = [h for h in histograms if h is not None]
    if not given:
        return None
    return tuple(sum(stars) for stars in zip(*given, strict=True))


def combined_scores(
    places: Iterable[Sequence[Place]], factor: float = 1.0
) -> list[float | None]:
    """The Bayesian score of every merged place of one search, in order.

    `places` are all merged places of the search before any filter,
    each as its per-provider entries: `m` and `C` come from their
    combined values, so a filtered list would shift them.
    """
    combined = [combine(entries) for entries in places]
    prior = prior_mean(combined)
    weight = confidence_weight(combined, factor)
    return [bayesian_score(c.rating, c.count, prior, weight) for c in combined]
