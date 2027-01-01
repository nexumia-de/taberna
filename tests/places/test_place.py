"""The Place model and the bounding box."""

import dataclasses

import pytest

from taberna.places import BoundingBox, Place, Position


def make(**changes):
    values = dict(
        id="p1",
        name="Test",
        position=Position(48.5, 9.0),
        rating=4.5,
        count=10,
        category="cafe",
        address="Somewhere 1",
        provider="Test provider",
        url="https://example.org/p1",
    )
    return Place(**{**values, **changes})


def test_histogram_is_optional():
    assert make().histogram is None
    assert make(histogram=(1, 2, 3, 4, 5)).histogram == (1, 2, 3, 4, 5)


def test_open_now_and_price_are_unknown_unless_given():
    assert (make().open_now, make().price) == (None, None)
    assert (make(open_now=False, price=4).open_now, make(open_now=False, price=4).price) == (False, 4)


@pytest.mark.parametrize("price", [0, 5, -1])
def test_price_outside_1_to_4_is_rejected(price):
    with pytest.raises(ValueError):
        make(price=price)


def test_unrated_place_has_no_rating():
    assert make(rating=None, count=0).rating is None


@pytest.mark.parametrize("rating", [0, 5, 2.5])
def test_rating_within_range(rating):
    assert make(rating=rating).rating == rating


@pytest.mark.parametrize("rating", [-0.1, 5.1])
def test_rating_outside_range_is_rejected(rating):
    with pytest.raises(ValueError):
        make(rating=rating)


def test_negative_count_is_rejected():
    with pytest.raises(ValueError):
        make(count=-1)


def test_place_is_immutable():
    with pytest.raises(dataclasses.FrozenInstanceError):
        make().rating = 1.0


def test_box_contains_its_edges_and_inside():
    box = BoundingBox(south=48.0, west=9.0, north=49.0, east=10.0)
    assert box.contains(Position(48.5, 9.5))
    assert box.contains(Position(48.0, 9.0))
    assert box.contains(Position(49.0, 10.0))


def test_box_excludes_outside():
    box = BoundingBox(south=48.0, west=9.0, north=49.0, east=10.0)
    assert not box.contains(Position(47.9, 9.5))
    assert not box.contains(Position(48.5, 10.1))


def test_box_across_the_180th_meridian():
    box = BoundingBox(south=-20.0, west=170.0, north=-10.0, east=-170.0)
    assert box.contains(Position(-15.0, 175.0))
    assert box.contains(Position(-15.0, -175.0))
    assert box.contains(Position(-15.0, 180.0))
    assert not box.contains(Position(-15.0, 0.0))
    assert not box.contains(Position(-25.0, 175.0))
