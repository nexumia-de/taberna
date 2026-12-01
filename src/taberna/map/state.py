"""Where the map was left: position and zoom, kept over a restart. No GTK."""

import math
from dataclasses import dataclass

from phosh_toolkit.settings import JsonStore, app_dir

# Shown until the user asks for the own location ("My Location"): Germany.
DEFAULT_LATITUDE = 51.1657
DEFAULT_LONGITUDE = 10.4515
DEFAULT_ZOOM = 6.0
MIN_ZOOM = 2.0
MAX_ZOOM = 19.0  # the highest level the OSM tile servers have
MAX_LATITUDE = 85.0511  # the edge of the Web Mercator map


@dataclass
class ViewState:
    latitude: float = DEFAULT_LATITUDE
    longitude: float = DEFAULT_LONGITUDE
    zoom: float = DEFAULT_ZOOM

    def sane(self) -> "ViewState":
        """The state itself if it is a usable position, else the default.

        The file is edited by hand or by an older version at times: wrong
        types and out-of-range numbers must not reach the map.
        """
        try:
            lat, lon, zoom = float(self.latitude), float(self.longitude), float(self.zoom)
        except (TypeError, ValueError):
            return ViewState()
        if not all(map(math.isfinite, (lat, lon, zoom))):
            return ViewState()
        if abs(lat) > MAX_LATITUDE or abs(lon) > 180:
            return ViewState()
        return ViewState(lat, lon, min(max(zoom, MIN_ZOOM), MAX_ZOOM))


class ViewStore:
    """The state in `$XDG_CONFIG_HOME/taberna/map.json` (in the Flatpak: the app's own dir)."""

    def __init__(self, directory=None) -> None:
        directory = directory or app_dir("config", "taberna")
        self._store = JsonStore(directory / "map.json", ViewState)

    def load(self) -> ViewState:
        return self._store.load().sane()

    def save(self, state: ViewState) -> None:
        try:
            self._store.save(state)
        except OSError:
            pass  # a read-only home loses the position, not the map
