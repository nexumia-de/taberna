"""Distance between positions."""

import pytest

from taberna.places import Position, distance_metres


def test_same_position_is_zero():
    assert distance_metres(Position(48.5, 9.0), Position(48.5, 9.0)) == 0


def test_one_degree_of_latitude_is_about_111_km():
    d = distance_metres(Position(48.0, 9.0), Position(49.0, 9.0))
    assert d == pytest.approx(111_195, rel=1e-3)


def test_a_degree_of_longitude_shrinks_with_latitude():
    at_equator = distance_metres(Position(0.0, 9.0), Position(0.0, 10.0))
    at_48 = distance_metres(Position(48.0, 9.0), Position(48.0, 10.0))
    assert at_48 == pytest.approx(at_equator * 0.669, rel=1e-3)


def test_across_the_180th_meridian():
    d = distance_metres(Position(0.0, 179.5), Position(0.0, -179.5))
    assert d == pytest.approx(111_195, rel=1e-3)


def test_is_symmetric():
    a, b = Position(48.52, 9.05), Position(48.53, 9.06)
    assert distance_metres(a, b) == distance_metres(b, a)
