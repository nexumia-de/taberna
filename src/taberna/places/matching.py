"""The same place across providers (docs/data-sources.md, "Several
providers").

Two entries of different providers are one place when they are less
than `MATCH_DISTANCE_METRES` apart and their normalised names are
similar: a `difflib` ratio of at least `NAME_SIMILARITY`, or one name
contained in the other word by word. Nearer pairs are merged first, and
a merged place holds at most one entry per provider, so with several
candidates the nearest wins. Pure functions, no UI.
"""

import re
import unicodedata
from collections.abc import Iterable
from difflib import SequenceMatcher
from math import cos, radians
from typing import NamedTuple

from taberna.places.distance import distance_metres
from taberna.places.place import Place

MATCH_DISTANCE_METRES = 50
NAME_SIMILARITY = 0.8

# Legal forms (German, English, French, Italian, Dutch), after
# normalising: "GmbH & Co. KG" becomes "gmbh co kg", "e. K." "ek".
LEGAL_FORMS = frozenset(
    "ag co ek eg ev gbr gmbh inc kg kgaa llc ltd mbh ohg plc sa sarl sas "
    "se snc spa srl ug bv nv".split()
)
# Generic words of the app's categories (restaurant, cafe, bar, bakery,
# shop), in the languages the names come in; without accents.
GENERIC_WORDS = frozenset(
    "restaurant ristorante trattoria osteria pizzeria gaststatte gaststaette "
    "gasthaus gasthof wirtshaus imbiss bistro brasserie "
    "cafe caffe kaffee coffee eiscafe konditorei "
    "bar pub kneipe "
    "bakery backerei baeckerei backstube boulangerie "
    "shop store laden markt supermarkt supermarket".split()
)

_METRES_PER_DEGREE = 111_195
_NOT_ALNUM = re.compile(r"[^0-9a-z]+")
_GERMAN_E_FORM = re.compile(r"\be\.\s*([gkv])\b\.?")


class MergedPlace(NamedTuple):
    """One place with its entries, at most one per provider, in the
    order the entries were given."""

    entries: tuple[Place, ...]


def normalised_name(name: str) -> str:
    """Lower case, without accents, punctuation, legal forms and generic
    words; the words are joined by single spaces.

    A name of generic words only keeps them ("Bäckerei" stays
    "backerei"), so it can still match its own spelling.
    """
    plain = unicodedata.normalize("NFKD", name.casefold())
    plain = "".join(c for c in plain if not unicodedata.combining(c))
    plain = _GERMAN_E_FORM.sub(r"e\1", plain)
    words = [w for w in _NOT_ALNUM.split(plain) if w and w not in LEGAL_FORMS]
    specific = [w for w in words if w not in GENERIC_WORDS]
    return " ".join(specific or words)


def similar_names(a: str, b: str) -> bool:
    """Whether two normalised names name the same place."""
    if not a or not b:
        return False
    if f" {a} " in f" {b} " or f" {b} " in f" {a} ":
        return True
    matcher = SequenceMatcher(None, a, b)
    # The quick ratios are upper bounds of ratio() and much cheaper.
    return (
        matcher.real_quick_ratio() >= NAME_SIMILARITY
        and matcher.quick_ratio() >= NAME_SIMILARITY
        and matcher.ratio() >= NAME_SIMILARITY
    )


def match(places: Iterable[Place]) -> list[MergedPlace]:
    """Merge the entries of all providers of one search into places.

    Unmatched entries stay places with one entry. The result keeps the
    order of each place's first entry in `places`.
    """
    places = list(places)
    names = [normalised_name(p.name) for p in places]
    pairs = sorted(
        (distance, i, j)
        for i, j, distance in _near_pairs(places)
        if places[i].provider != places[j].provider and similar_names(names[i], names[j])
    )
    group = list(range(len(places)))
    members = {i: [i] for i in group}
    for _, i, j in pairs:
        a, b = group[i], group[j]
        if a == b:
            continue
        if {places[k].provider for k in members[a]} & {places[k].provider for k in members[b]}:
            continue
        a, b = min(a, b), max(a, b)
        for k in members[b]:
            group[k] = a
        members[a].extend(members.pop(b))
    return [MergedPlace(tuple(places[k] for k in sorted(members[a]))) for a in sorted(members)]


def _near_pairs(places: list[Place]) -> Iterable[tuple[int, int, float]]:
    """Every pair less than `MATCH_DISTANCE_METRES` apart, as (i, j, metres).

    A sweep over the entries sorted by latitude, so only neighbours in a
    narrow band are measured.
    """
    band = MATCH_DISTANCE_METRES / _METRES_PER_DEGREE
    order = sorted(range(len(places)), key=lambda k: places[k].position.latitude)
    for n, i in enumerate(order):
        a = places[i].position
        lon_band = band / max(cos(radians(a.latitude)), 1e-6)
        for j in order[n + 1 :]:
            b = places[j].position
            if b.latitude - a.latitude >= band:
                break
            gap = abs(b.longitude - a.longitude)
            if min(gap, 360 - gap) > 1.01 * lon_band:
                continue
            distance = distance_metres(a, b)
            if distance < MATCH_DISTANCE_METRES:
                yield min(i, j), max(i, j), distance
