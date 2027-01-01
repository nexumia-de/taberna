"""The map widget: OSM tiles, pan and pinch zoom, the position kept over a restart."""

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Shumate", "1.0")
from gi.repository import GLib, GObject, Gtk, Shumate  # noqa: E402

from taberna.map import tiles  # noqa: E402
from taberna.map.fit import fit_zoom  # noqa: E402
from taberna.map.own_marker import AccuracyCircle, OwnMarker  # noqa: E402
from taberna.map.pins import PlacePins  # noqa: E402
from taberna.map.state import MAX_ZOOM, MIN_ZOOM, ViewState, ViewStore  # noqa: E402
from taberna.map.tile_loading import TileLoading  # noqa: E402
from taberna.places.place import BoundingBox, Position  # noqa: E402

SAVE_DELAY_MS = 1000
# Centring on the own position zooms in to street level, but never out.
LOCATE_ZOOM = 15.0
# A search needs at least this zoom: a phone then shows about 35 km across
# (a city and its surroundings). A provider gives only a few places per
# search, so a wider area would spend a search on a random handful.
SEARCH_ZOOM = 10.0


def clamp_box(south: float, west: float, north: float, east: float) -> BoundingBox:
    """A valid area from the corners: latitudes within ±90, and the whole
    world's width when the map shows more than one turn of the globe."""
    south, north = max(min(south, north), -90.0), min(max(south, north), 90.0)
    if east - west >= 360 or west < -180 or east > 180:
        west, east = -180.0, 180.0
    return BoundingBox(south=south, west=west, north=north, east=east)


def box_from_corners(corners: list[tuple[float, float]]) -> BoundingBox:
    """The area around all (latitude, longitude) corners of the widget.

    On a rotated map the top-left and bottom-right corners are not the
    north-west and south-east of the visible area, so all four corners
    count: their smallest and largest latitude and longitude."""
    latitudes = [latitude for latitude, _ in corners]
    longitudes = [longitude for _, longitude in corners]
    return clamp_box(min(latitudes), min(longitudes), max(latitudes), max(longitudes))


class MapView(Gtk.Box):
    """A `Shumate.SimpleMap` with the OSM attribution; touch gestures are the map's own."""

    __gtype_name__ = "TabernaMapView"

    @GObject.Signal(arg_types=(bool,))
    def tile_result(self, ok: bool) -> None:
        """A tile downloaded (True) or failed, e.g. offline (False); cached tiles are not reported."""

    @GObject.Signal
    def own_location_moved(self) -> None:
        """`own_position` has a new value."""

    def __init__(
        self, store: ViewStore | None = None, tile_url: str = tiles.URL, cache_dir: str | None = None
    ) -> None:
        super().__init__()
        self._store = store or ViewStore()
        self._tile_url = tile_url
        self._cache_dir = cache_dir
        self._save_id = 0
        self._downloader = None
        self._result_id = 0
        self._own_marker = None
        # The last fix of the own location, None before the first.
        self.own_position: Position | None = None
        self.simple_map = Shumate.SimpleMap(
            # No buttons: the phone zooms by pinch, the desktop by wheel and double click.
            show_zoom_buttons=False,
            hexpand=True,
            vexpand=True,
        )
        self._tile_loading = TileLoading(self.simple_map)
        self.simple_map.get_scale().set_unit(Shumate.Unit.METRIC)
        # libshumate's attribution is plain text; this one links to the
        # copyright page and looks the same (libshumate styles "map-license").
        self.simple_map.get_license().set_visible(False)
        self.attribution = Gtk.Label(
            label=f'<a href="{tiles.LICENSE_URI}">{GLib.markup_escape_text(tiles.LICENSE)}</a>',
            use_markup=True,
        )
        badge = self._badge = Gtk.Box(
            css_name="map-license", orientation=Gtk.Orientation.VERTICAL, halign=Gtk.Align.END, valign=Gtk.Align.END
        )
        # Narrow and wrapped, so that it stays beside the scale on a phone.
        self.pin_attribution = Gtk.Label(wrap=True, max_width_chars=26, xalign=1, justify=Gtk.Justification.RIGHT, visible=False)
        badge.append(self.pin_attribution)
        self.attribution.set_halign(Gtk.Align.END)
        badge.append(self.attribution)
        overlay = Gtk.Overlay(child=self.simple_map)
        overlay.add_overlay(badge)
        self.append(overlay)
        self.set_source()

        viewport = self.simple_map.get_viewport()
        # Place pins under the own position.
        self.pins = PlacePins(viewport)
        self.simple_map.add_overlay_layer(self.pins)
        # A tap on the map ends the selection. A pin's button claims its own
        # taps, and a drag is no tap, so neither reaches this gesture.
        self.map_tap = Gtk.GestureClick()
        self.map_tap.connect("released", lambda *_: self.pins.select(None))
        self.simple_map.get_map().add_controller(self.map_tap)
        # The circle below the dot.
        self.accuracy_circle = AccuracyCircle(viewport)
        self.simple_map.add_overlay_layer(self.accuracy_circle)
        self._own_layer = Shumate.MarkerLayer(viewport=viewport, selection_mode=Gtk.SelectionMode.NONE)
        self.simple_map.add_overlay_layer(self._own_layer)
        state = self._store.load()
        viewport.set_location(state.latitude, state.longitude)
        viewport.set_zoom_level(state.zoom)
        # Connected after the restore: the restored position is not a change.
        for prop in ("latitude", "longitude", "zoom-level"):
            viewport.connect(f"notify::{prop}", self._on_moved)
        self.connect("unrealize", lambda *_: self.save())

    def set_source(self) -> None:
        """(Re)create the tile source; loads every tile of the view again."""
        if self._downloader is not None:
            # Requests of the old source still finishing are not news.
            self._downloader.disconnect(self._result_id)
        source, self._downloader = tiles.osm_source(self._tile_url, self._cache_dir)
        self._result_id = self._downloader.connect("tile-result", lambda _, ok: self.emit("tile-result", ok))
        self.simple_map.set_map_source(source)
        # set_map_source takes the zoom limits of the source (0 to 19).
        viewport = self.simple_map.get_viewport()
        viewport.set_min_zoom_level(int(MIN_ZOOM))
        viewport.set_max_zoom_level(int(MAX_ZOOM))
        self._tile_loading.ensure()

    def set_pin_attribution(self, text: str) -> None:
        """Whose data the favourites' pins show, above the map's own attribution."""
        self.pin_attribution.set_label(text)
        self.pin_attribution.set_visible(bool(text))

    def can_search(self) -> bool:
        """Whether the map is zoomed in far enough for a search."""
        return self.simple_map.get_viewport().get_zoom_level() >= SEARCH_ZOOM

    def visible_box(self) -> BoundingBox:
        """The area the map shows now."""
        viewport = self.simple_map.get_viewport()
        widget = self.simple_map.get_map()
        width, height = max(widget.get_width(), 1), max(widget.get_height(), 1)
        corners = [(0, 0), (width, 0), (0, height), (width, height)]
        return box_from_corners(
            [viewport.widget_coords_to_location(widget, x, y) for x, y in corners]
        )

    def show_own_location(self, latitude: float, longitude: float, accuracy: float) -> None:
        """Put the own-position marker on the map; it stays until the next call."""
        if self._own_marker is None:
            self._own_marker = OwnMarker()
            self._own_layer.add_marker(self._own_marker)
        self._own_marker.set_location(latitude, longitude)
        self.accuracy_circle.move(latitude, longitude, accuracy)
        self.own_position = Position(latitude, longitude)
        self.emit("own-location-moved")

    def center_on(self, latitude: float, longitude: float) -> None:
        """Glide to the position, zoomed in to at least `LOCATE_ZOOM`."""
        zoom = max(self.simple_map.get_viewport().get_zoom_level(), LOCATE_ZOOM)
        self.simple_map.get_map().go_to_full(latitude, longitude, zoom)

    def set_bottom_inset(self, pixels: int) -> None:
        """Keep the attribution and the scale above a bar that covers the map's bottom edge."""
        self._badge.set_margin_bottom(pixels)
        self.simple_map.get_scale().set_margin_bottom(pixels)

    def glide_to(self, latitude: float, longitude: float) -> None:
        """Glide to the position at the current zoom (a place chosen in the result list)."""
        self.simple_map.get_map().go_to(latitude, longitude)

    def show_area(
        self, latitude: float, longitude: float, area: BoundingBox | None, searchable: bool = False
    ) -> None:
        """Glide to a found place, zoomed so that an area of its size fills the
        map; `searchable` zooms in to at least `SEARCH_ZOOM`, so that Search
        Here works at once in a large city (its edges may then be cut off)."""
        widget = self.simple_map.get_map()
        if widget.get_width() > 0 and widget.get_height() > 0:
            zoom = fit_zoom(area, widget.get_width(), widget.get_height())
            if searchable:
                zoom = max(zoom, SEARCH_ZOOM)
            widget.go_to_full(latitude, longitude, zoom)
            return

        def when_laid_out(*_):
            # Not laid out yet (the page was never shown): wait for its first frame.
            if widget.get_width() <= 0 or widget.get_height() <= 0:
                return GLib.SOURCE_CONTINUE
            self.show_area(latitude, longitude, area, searchable)
            return GLib.SOURCE_REMOVE

        widget.add_tick_callback(when_laid_out)

    def state(self) -> ViewState:
        viewport = self.simple_map.get_viewport()
        return ViewState(viewport.get_latitude(), viewport.get_longitude(), viewport.get_zoom_level())

    def save(self) -> None:
        """Write the position now (also 1 s after the map stopped moving)."""
        if self._save_id:
            GLib.source_remove(self._save_id)
            self._save_id = 0
        self._store.save(self.state())

    def _on_moved(self, *_) -> None:
        self._tile_loading.ensure()
        if self._save_id:
            GLib.source_remove(self._save_id)
        self._save_id = GLib.timeout_add(SAVE_DELAY_MS, self._save_later)

    def _save_later(self) -> bool:
        self._save_id = 0
        self._store.save(self.state())
        return GLib.SOURCE_REMOVE
