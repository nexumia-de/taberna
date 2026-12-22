"""The geo: URI a place's Directions button opens."""

import pytest

from taberna.places.geo_uri import geo_uri
from taberna.places.place import Position


@pytest.mark.parametrize(
    ("position", "uri"),
    [
        (Position(48.137154, 11.576124), "geo:48.137154,11.576124"),
        (Position(48.1, 11.0), "geo:48.1,11"),
        (Position(-33.8567844, 151.2152967), "geo:-33.856784,151.215297"),
        (Position(-0.0000001, 0.0), "geo:0,0"),
        (Position(90, -180), "geo:90,-180"),
        (Position(1e-7, 2.5e-5), "geo:0,0.000025"),
    ],
)
def test_geo_uri_has_latitude_then_longitude_in_plain_decimals(position, uri):
    assert geo_uri(position) == uri


@pytest.mark.parametrize("position", [Position(90.5, 0), Position(0, 180.1), Position(float("nan"), 0)])
def test_geo_uri_refuses_a_position_off_the_earth(position):
    with pytest.raises(ValueError):
        geo_uri(position)
