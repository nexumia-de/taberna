"""One `Place` for the entries several providers have of the same place
(docs/rating.md, "Several providers").

The merged place carries the combined rating, count and histogram
(`rating/combined.py`), so filters, sort orders and scores work on them
like on any place, and keeps the providers' own places in `entries`.
Only for providers whose terms allow it (`Provider.combinable`). Pure
functions, no UI.
"""

from collections.abc import Iterable, Sequence
from dataclasses import replace

from taberna.places.matching import match
from taberna.places.place import Place
from taberna.rating.combined import combine


def merged_place(entries: Sequence[Place]) -> Place:
    """The one place `entries` (at most one per provider) stand for.

    A single entry is returned as it is. Else the entry with the most
    ratings comes first and gives id, name, position, category and link,
    whatever the order the providers answered in; address, opening state,
    price, opening hours, website and wheelchair access are the first
    entry's that has one.
    """
    if len(entries) == 1:
        return entries[0]
    combined = combine(entries)
    ordered = tuple(sorted(entries, key=lambda e: (-e.count, e.provider)))
    return replace(
        ordered[0],
        rating=combined.rating,
        count=combined.count,
        histogram=combined.histogram,
        address=next((e.address for e in ordered if e.address.strip()), ""),
        open_now=next((e.open_now for e in ordered if e.open_now is not None), None),
        price=next((e.price for e in ordered if e.price is not None), None),
        opening_hours=next((e.opening_hours for e in ordered if e.opening_hours), None),
        website=next((e.website for e in ordered if e.website), None),
        wheelchair=next((e.wheelchair for e in ordered if e.wheelchair), None),
        entries=ordered,
    )


def merge(answers: Iterable[Sequence[Place]]) -> list[Place]:
    """The places of several providers' answers, each place once.

    One answer keeps the provider's own order. Several have no common
    order, so the best combined rating comes first, then the most
    ratings; places without rating come last.
    """
    answers = [answer for answer in answers if answer]
    if len(answers) <= 1:
        return [place for answer in answers for place in answer]
    # Sorted, so that the order the answers arrived in changes nothing.
    entries = sorted((p for answer in answers for p in answer), key=lambda p: p.provider)
    places = [merged_place(found.entries) for found in match(entries)]
    return sorted(places, key=lambda p: (p.rating is None, -(p.rating or 0.0), -p.count, p.name))


def rated_by(place: Place) -> int:
    """How many providers' ratings are behind the place's rating."""
    return sum(s.rating is not None and s.count > 0 for s in place.sources)
