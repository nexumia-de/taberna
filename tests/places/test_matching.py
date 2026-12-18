"""Matching the same place across providers, with invented pairs
(docs/data-sources.md, "Several providers")."""

import random
import time
from math import cos, radians

import pytest

from taberna.places import Place, Position
from taberna.places.matching import (
    MATCH_DISTANCE_METRES,
    NAME_SIMILARITY,
    match,
    normalised_name,
    similar_names,
)

ORIGIN = Position(48.52, 9.05)
METRES_PER_DEGREE = 111_195


def at(north=0.0, east=0.0):
    """A position `north` and `east` metres from ORIGIN."""
    return Position(
        ORIGIN.latitude + north / METRES_PER_DEGREE,
        ORIGIN.longitude + east / (METRES_PER_DEGREE * cos(radians(ORIGIN.latitude))),
    )


def entry(provider, name, position=ORIGIN, id=None):
    id = id or f"{provider}:{name}"
    return Place(
        id=id,
        name=name,
        position=position,
        rating=4.5,
        count=40,
        category="cafe",
        address="Somewhere 1",
        provider=provider,
        url=f"https://example.org/{id}",
    )


def ids(merged):
    return [[e.id for e in m.entries] for m in merged]


def test_constants_are_the_documented_ones():
    assert MATCH_DISTANCE_METRES == 50
    assert NAME_SIMILARITY == 0.8


@pytest.mark.parametrize(
    ("name", "normalised"),
    [
        ("Café Rossi", "rossi"),
        ("ROSSI GmbH & Co. KG", "rossi"),
        ("Bäckerei Müller e. K.", "muller"),
        ("Restaurant Zum Löwen", "zum lowen"),
        ("Bäckerei", "backerei"),
        ("Sushi-Bar Kyōto!", "sushi kyoto"),
    ],
)
def test_normalised_name(name, normalised):
    assert normalised_name(name) == normalised


def test_similar_names():
    assert similar_names("muller", "mueller")
    assert similar_names("lowen", "zum lowen")
    assert not similar_names("napoli", "sushi kyoto")
    assert not similar_names("ab", "kebab")
    assert not similar_names("", "")


def test_same_name_20_m_apart_is_one_place():
    a, b = entry("A", "Café Rossi"), entry("B", "Café Rossi", at(north=20))
    assert ids(match([a, b])) == [[a.id, b.id]]


def test_same_name_300_m_apart_is_two_branches():
    a, b = entry("A", "Café Rossi"), entry("B", "Café Rossi", at(east=300))
    assert ids(match([a, b])) == [[a.id], [b.id]]


def test_just_inside_and_outside_the_distance():
    a = entry("A", "Rossi")
    assert len(match([a, entry("B", "Rossi", at(north=49))])) == 1
    assert len(match([a, entry("B", "Rossi", at(north=51))])) == 2


def test_cafe_rossi_and_rossi_10_m_apart_is_one_place():
    a, b = entry("A", "Café Rossi"), entry("B", "Rossi", at(east=10))
    assert ids(match([a, b])) == [[a.id, b.id]]


def test_two_different_names_in_one_building_stay_apart():
    a = entry("A", "Pizzeria Napoli")
    b = entry("B", "Sushi Bar Kyoto", at(north=3))
    assert ids(match([a, b])) == [[a.id], [b.id]]


def test_entries_of_the_same_provider_are_never_merged():
    a, b = entry("A", "Rossi", id="a1"), entry("A", "Rossi", at(north=5), id="a2")
    assert ids(match([a, b])) == [["a1"], ["a2"]]


def test_with_several_candidates_the_nearest_wins():
    far = entry("B", "Rossi", at(north=30), id="b-far")
    a = entry("A", "Rossi")
    near = entry("B", "Rossi", at(north=-8), id="b-near")
    assert ids(match([far, a, near])) == [["b-far"], [a.id, "b-near"]]


def test_three_providers():
    a = entry("A", "Café Rossi")
    b = entry("B", "Rossi GmbH", at(north=12))
    c = entry("C", "Caffè Rossi", at(east=-15))
    other = entry("C", "Napoli", at(north=5))
    merged = match([a, b, other, c])
    assert ids(merged) == [[a.id, b.id, c.id], [other.id]]


def test_no_input_is_changed_and_nothing_is_lost():
    places = [entry("A", "Rossi"), entry("B", "Rossi", at(north=5)), entry("B", "Napoli")]
    before = list(places)
    merged = match(places)
    assert places == before
    assert sorted(e.id for m in merged for e in m.entries) == sorted(p.id for p in places)


def test_200_entries_per_provider_are_quick():
    rng = random.Random(7)
    places = []
    for provider in "ABC":
        for n in range(200):
            position = at(north=rng.uniform(-1500, 1500), east=rng.uniform(-1500, 1500))
            places.append(entry(provider, f"Place {rng.randrange(400)}", position, f"{provider}{n}"))
    start = time.perf_counter()
    match(places)
    # Well under 100 ms on a laptop; the limit is generous for slow CI.
    assert time.perf_counter() - start < 0.5
