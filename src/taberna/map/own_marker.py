"""The marker for the own position: a dot inside the circle of the fix's accuracy."""

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Shumate", "1.0")
from gi.repository import Gtk, Shumate  # noqa: E402

DOT_SIZE = 18  # px, with its border
# A fix is never drawn smaller than the dot, however good it is.
MIN_CIRCLE = DOT_SIZE


class OwnMarker(Shumate.Marker):
    """Dot and accuracy circle; the circle is resized with the zoom level."""

    __gtype_name__ = "TabernaOwnMarker"

    def __init__(self, viewport: Shumate.Viewport) -> None:
        super().__init__(can_target=False)
        self._viewport = viewport
        self.accuracy = 0.0
        self.circle = Gtk.Box(css_classes=["taberna-accuracy"], halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
        self.dot = Gtk.Box(
            css_classes=["taberna-own-location"],
            halign=Gtk.Align.CENTER,
            valign=Gtk.Align.CENTER,
            width_request=DOT_SIZE,
            height_request=DOT_SIZE,
        )
        overlay = Gtk.Overlay(child=self.circle)
        overlay.add_overlay(self.dot)
        self.set_child(overlay)
        viewport.connect("notify::zoom-level", lambda *_: self._resize())

    def move(self, latitude: float, longitude: float, accuracy: float) -> None:
        self.accuracy = max(accuracy, 0.0)
        self.set_location(latitude, longitude)
        self._resize()

    def circle_px(self) -> int:
        """The circle's diameter at the current zoom: twice the accuracy in metres over metres per pixel."""
        source = self._viewport.get_reference_map_source()
        per_px = source.get_meters_per_pixel(
            self._viewport.get_zoom_level(), self.get_latitude(), self.get_longitude()
        )
        return max(round(2 * self.accuracy / per_px), MIN_CIRCLE) if per_px > 0 else MIN_CIRCLE

    def _resize(self) -> None:
        size = self.circle_px()
        self.circle.set_size_request(size, size)
