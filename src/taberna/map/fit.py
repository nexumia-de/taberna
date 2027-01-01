"""The zoom at which an area fills the map: Web Mercator maths, no GTK."""

import math

from taberna.map.state import MAX_LATITUDE, MIN_ZOOM
from taberna.places.place import BoundingBox

TILE_SIZE = 256  # pixels of an OSM tile at its own zoom level
# A place without an extent (or a tiny one) opens at street level.
PLACE_ZOOM = 17.0
# Room around the area, in zoom levels (0.3 is about 20 % of the width).
MARGIN = 0.3


def _mercator_y(latitude: float) -> float:
    latitude = math.radians(max(-MAX_LATITUDE, min(MAX_LATITUDE, latitude)))
    return math.log(math.tan(math.pi / 4 + latitude / 2))


def fit_zoom(area: BoundingBox | None, width: int, height: int) -> float:
    """The highest zoom that shows all of `area` in a map of width × height pixels."""
    if area is None:
        return PLACE_ZOOM
    # `west` > `east` when the area crosses the 180th meridian.
    span_x = area.east - area.west if area.west <= area.east else area.east + 360 - area.west
    span_y = abs(_mercator_y(area.north) - _mercator_y(area.south))
    zooms = []
    if span_x > 0:
        zooms.append(math.log2(max(width, 1) * 360 / (TILE_SIZE * span_x)))
    if span_y > 0:
        zooms.append(math.log2(max(height, 1) * 2 * math.pi / (TILE_SIZE * span_y)))
    if not zooms:
        return PLACE_ZOOM
    return max(MIN_ZOOM, min(PLACE_ZOOM, min(zooms) - MARGIN))
