"""Makes the map ask for its tiles again when libshumate has forgotten to.

While the map moves fast, libshumate puts off loading tiles and looks
again in a tick callback of the next frame; the first look at a new map
layer counts as a fast move too. When that callback sees the frame time
of the first look, `should_defer` in `shumate-map-layer.c` answers "still
moving" without asking for another callback, and the map stays empty
until the user moves it (libshumate 1.2 beta and 1.7.0, issue #93; fixed
in 1.7.1, which the Flatpak has, but not in the libshumate of the tests).
"""

import gi

gi.require_version("Shumate", "1.0")
from gi.repository import GLib, Shumate  # noqa: E402

# Two looks at different frame times find a resting map at rest. GTK moves
# the frame time on after 16 ms, also between frames.
LOOKS = 2
LOOK_GAP_MS = 50


class TileLoading:
    """Has libshumate look at the resting map again after it was shown, moved or got a new source."""

    def __init__(self, simple_map: Shumate.SimpleMap) -> None:
        self._map = simple_map
        self._source_id = 0
        self._looks_left = 0
        # libshumate's first look that can go wrong is the first one after this.
        simple_map.connect("realize", lambda *_: self.ensure())

    def ensure(self) -> None:
        """Call after each move and for a new source; does nothing while the map is not shown."""
        if self._source_id:
            GLib.source_remove(self._source_id)
            self._source_id = 0
        self._looks_left = LOOKS
        self._look_later()

    def _look_later(self) -> None:
        if self._looks_left > 0 and self._map.get_realized():
            self._source_id = GLib.timeout_add(LOOK_GAP_MS, self._look)

    def _look(self) -> bool:
        # Any notification of the viewport makes the map layer look at its
        # tiles; the rotation is not a move that MapView would save.
        self._map.get_viewport().notify("rotation")
        # It looks in an idle callback, which slow frames hold up. This one
        # has a lower priority, so the gap to the next look starts after it.
        self._source_id = GLib.idle_add(self._looked, priority=GLib.PRIORITY_LOW)
        return GLib.SOURCE_REMOVE

    def _looked(self) -> bool:
        self._source_id = 0
        self._looks_left -= 1
        self._look_later()
        return GLib.SOURCE_REMOVE
