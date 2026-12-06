"""Distance between two positions on the earth."""

from math import asin, cos, radians, sin, sqrt

from taberna.places.place import Position

EARTH_RADIUS_METRES = 6_371_000


def distance_metres(a: Position, b: Position) -> float:
    """Great-circle distance by the haversine formula, in metres."""
    lat1, lat2 = radians(a.latitude), radians(b.latitude)
    dlat = lat2 - lat1
    dlon = radians(b.longitude - a.longitude)
    h = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_METRES * asin(min(1.0, sqrt(h)))
