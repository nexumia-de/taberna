"""The zoom at which a found place fills the map."""

import math

import pytest

from taberna.map import fit
from taberna.map.state import MIN_ZOOM
from taberna.places.place import BoundingBox

MUNICH = BoundingBox(south=48.06, west=11.36, north=48.25, east=11.72)


def test_a_place_without_an_area_opens_at_street_level():
    assert fit.fit_zoom(None, 360, 600) == fit.PLACE_ZOOM
    assert fit.fit_zoom(BoundingBox(48.1, 11.5, 48.1, 11.5), 360, 600) == fit.PLACE_ZOOM


def test_a_city_fills_a_phone():
    zoom = fit.fit_zoom(MUNICH, 360, 600)
    # 0.36° across fills 360 px at zoom log2(360 * 360 / (256 * 0.36)) ≈ 10.46.
    assert zoom == pytest.approx(math.log2(360 * 360 / (256 * 0.36)) - fit.MARGIN)
    assert fit.fit_zoom(MUNICH, 1000, 700) > zoom


def test_a_tall_area_is_limited_by_the_height():
    tall = BoundingBox(south=47.0, west=11.0, north=55.0, east=11.1)
    assert fit.fit_zoom(tall, 360, 600) < fit.fit_zoom(tall, 360, 6000)


def test_an_area_across_the_180th_meridian_is_narrow():
    fiji = BoundingBox(south=-19.0, west=177.0, north=-16.0, east=-179.0)
    assert fit.fit_zoom(fiji, 360, 600) > 5


def test_the_whole_world_stays_within_the_zoom_limits():
    assert fit.fit_zoom(BoundingBox(-90, -180, 90, 180), 360, 600) == MIN_ZOOM
