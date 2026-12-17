"""Star shares of a histogram and their median over one search
(docs/rating.md, "Suspicion hints"; the trimmed score uses the same
median).

`s5 = n5 / n` with `n = n1 + ... + n5`. The median of a share counts
only the places of the search that have a histogram with at least one
rating, and needs at least 10 of them: fewer give no meaningful median.
"""

from collections.abc import Iterable
from statistics import median

MIN_PLACES_FOR_MEDIAN = 10

Histogram = tuple[int, int, int, int, int]


def share(histogram: Histogram | None, stars: int) -> float | None:
    """The share of `stars` (1-5) in the histogram; None without ratings."""
    if histogram is None:
        return None
    total = sum(histogram)
    if total == 0:
        return None
    return histogram[stars - 1] / total


def median_share(histograms: Iterable[Histogram | None], stars: int) -> float | None:
    """The median share of `stars` over the search; None for fewer than 10."""
    shares = [s for s in (share(h, stars) for h in histograms) if s is not None]
    if len(shares) < MIN_PLACES_FOR_MEDIAN:
        return None
    return median(shares)
