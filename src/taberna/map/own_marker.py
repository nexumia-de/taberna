"""The own position on the map: a dot inside the circle of the fix's accuracy."""

import math

import gi

gi.require_version("Gdk", "4.0")
gi.require_version("Graphene", "1.0")
gi.require_version("Gsk", "4.0")
gi.require_version("Gtk", "4.0")
gi.require_version("Shumate", "1.0")
from gi.repository import Gdk, Graphene, Gsk, Gtk, Shumate  # noqa: E402

DOT_SIZE = 18  # px, with its border
# A fix is never drawn smaller than the dot, however good it is.
MIN_CIRCLE = DOT_SIZE
FILL_ALPHA = 0.18
EDGE_ALPHA = 0.5


class OwnMarker(Shumate.Marker):
    """The dot; the circle is `AccuracyCircle`, a layer below it."""

    __gtype_name__ = "TabernaOwnMarker"

    def __init__(self) -> None:
        super().__init__(can_target=False)
        self.dot = Gtk.Box(css_classes=["taberna-own-location"], width_request=DOT_SIZE, height_request=DOT_SIZE)
        self.set_child(self.dot)


class AccuracyCircle(Shumate.Layer):
    """The circle of the fix's accuracy, drawn instead of a marker widget:
    libshumate hides a marker that is wider or taller than the map, and the
    circle often is (zoomed in, or a coarse fix)."""

    __gtype_name__ = "TabernaAccuracyCircle"

    def __init__(self, viewport: Shumate.Viewport) -> None:
        # The colour comes from style.css; the layer itself takes no input.
        super().__init__(viewport=viewport, css_classes=["taberna-accuracy"], can_target=False)
        self.fix = None  # (latitude, longitude, accuracy in m)
        for prop in ("latitude", "longitude", "zoom-level", "rotation"):
            viewport.connect(f"notify::{prop}", lambda *_: self.queue_draw())

    def move(self, latitude: float, longitude: float, accuracy: float) -> None:
        self.fix = (latitude, longitude, max(accuracy, 0.0))
        self.queue_draw()

    def diameter_px(self) -> int:
        """Twice the accuracy in metres over metres per pixel at the current zoom."""
        if self.fix is None:
            return 0
        latitude, longitude, accuracy = self.fix
        viewport = self.get_viewport()
        per_px = viewport.get_reference_map_source().get_meters_per_pixel(
            viewport.get_zoom_level(), latitude, longitude
        )
        return max(round(2 * accuracy / per_px), MIN_CIRCLE) if per_px > 0 else MIN_CIRCLE

    def do_snapshot(self, snapshot: Gtk.Snapshot) -> None:
        if self.fix is None:
            return
        x, y = self.get_viewport().location_to_widget_coords(self, *self.fix[:2])
        radius = self.diameter_px() / 2
        width, height = self.get_width(), self.get_height()
        fill = _with_alpha(self.get_color(), FILL_ALPHA)
        if all(math.hypot(x - cx, y - cy) <= radius for cx in (0, width) for cy in (0, height)):
            # The map is inside the circle: no edge to draw, and no huge node.
            area = Graphene.Rect()
            area.init(0, 0, width, height)
            snapshot.append_color(fill, area)
            return
        bounds = Graphene.Rect()
        bounds.init(x - radius, y - radius, 2 * radius, 2 * radius)
        # Kept in its own name: init_from_rect returns a plain struct that does not own the memory.
        circle = Gsk.RoundedRect()
        circle.init_from_rect(bounds, radius)
        snapshot.push_rounded_clip(circle)
        snapshot.append_color(fill, bounds)
        snapshot.pop()
        snapshot.append_border(circle, [1.0] * 4, [_with_alpha(self.get_color(), EDGE_ALPHA)] * 4)


def _with_alpha(color: Gdk.RGBA, alpha: float) -> Gdk.RGBA:
    result = color.copy()
    result.alpha = color.alpha * alpha
    return result
