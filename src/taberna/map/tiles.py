"""The OpenStreetMap raster tile source.

Usage rules: https://operations.osmfoundation.org/policies/tiles/
(recorded in docs/data-sources.md); the downloader keeps them.
"""

import os

import gi

gi.require_version("Shumate", "1.0")
from gi.repository import Shumate  # noqa: E402

from taberna.map.downloader import TileDownloader  # noqa: E402

OSM_URL = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
# Tests and screenshots serve blank tiles from a local server (docs/data-sources.md).
URL = os.environ.get("TABERNA_TILE_URL", OSM_URL)
# The attribution text the OSM licence asks for, shown on the map.
LICENSE = "© OpenStreetMap contributors"
LICENSE_URI = "https://www.openstreetmap.org/copyright"
MAX_ZOOM = 19


def osm_source(url: str = URL, cache_dir: str | None = None) -> tuple[Shumate.RasterRenderer, TileDownloader]:
    """A raster source for OpenStreetMap and the downloader that reports its tiles."""
    downloader = TileDownloader(url, cache_dir)
    source = Shumate.RasterRenderer(
        id="osm",
        name="OpenStreetMap",
        license=LICENSE,
        license_uri=LICENSE_URI,
        min_zoom_level=0,
        max_zoom_level=MAX_ZOOM,
        tile_size=256,
        projection=Shumate.MapProjection.MERCATOR,
        data_source=downloader,
    )
    return source, downloader
