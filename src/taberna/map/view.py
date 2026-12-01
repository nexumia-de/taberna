"""The map widget: OSM tiles, pan and pinch zoom, the position kept over a restart."""

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Shumate", "1.0")
from gi.repository import GLib, GObject, Gtk, Shumate  # noqa: E402

from taberna.map import tiles  # noqa: E402
from taberna.map.state import MAX_ZOOM, MIN_ZOOM, ViewState, ViewStore  # noqa: E402

SAVE_DELAY_MS = 1000


class MapView(Gtk.Box):
    """A `Shumate.SimpleMap` with the OSM attribution; touch gestures are the map's own."""

    __gtype_name__ = "TabernaMapView"

    @GObject.Signal(arg_types=(bool,))
    def tile_result(self, ok: bool) -> None:
        """A tile downloaded (True) or failed, e.g. offline (False); cached tiles are not reported."""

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
        self.simple_map = Shumate.SimpleMap(
            # No buttons: the phone zooms by pinch, the desktop by wheel and double click.
            show_zoom_buttons=False,
            hexpand=True,
            vexpand=True,
        )
        self.simple_map.get_scale().set_unit(Shumate.Unit.METRIC)
        # libshumate's attribution is plain text; this one links to the
        # copyright page and looks the same (libshumate styles "map-license").
        self.simple_map.get_license().set_visible(False)
        self.attribution = Gtk.Label(
            label=f'<a href="{tiles.LICENSE_URI}">{GLib.markup_escape_text(tiles.LICENSE)}</a>',
            use_markup=True,
        )
        badge = Gtk.Box(css_name="map-license", halign=Gtk.Align.END, valign=Gtk.Align.END)
        badge.append(self.attribution)
        overlay = Gtk.Overlay(child=self.simple_map)
        overlay.add_overlay(badge)
        self.append(overlay)
        self.set_source()

        viewport = self.simple_map.get_viewport()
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
        if self._save_id:
            GLib.source_remove(self._save_id)
        self._save_id = GLib.timeout_add(SAVE_DELAY_MS, self._save_later)

    def _save_later(self) -> bool:
        self._save_id = 0
        self._store.save(self.state())
        return GLib.SOURCE_REMOVE
