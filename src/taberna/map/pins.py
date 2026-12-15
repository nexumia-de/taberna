"""One pin per place: a small pill with the place's rating, per provider."""

from collections.abc import Callable

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Shumate", "1.0")
from gi.repository import Gtk, Shumate  # noqa: E402

from taberna.places.place import Place  # noqa: E402


def pin_label(place: Place) -> str:
    """The rating with one decimal, or a dash for a place without one."""
    return f"{place.rating:.1f}" if place.rating is not None else "–"


class PlacePins(Shumate.MarkerLayer):
    """Pins of every provider; `on_activate(place)` when one is tapped."""

    __gtype_name__ = "TabernaPlacePins"

    def __init__(self, viewport: Shumate.Viewport) -> None:
        super().__init__(viewport=viewport, selection_mode=Gtk.SelectionMode.NONE)
        self.on_activate: Callable[[Place], None] | None = None
        self._markers: dict[str, list[Shumate.Marker]] = {}

    def show(self, provider_id: str, places: list[Place]) -> None:
        """Replace the provider's pins with these places."""
        self.clear(provider_id)
        markers = []
        for place in places:
            button = Gtk.Button(label=pin_label(place), css_classes=["taberna-pin", "pill"])
            button.set_tooltip_text(place.name)
            button.update_property([Gtk.AccessibleProperty.LABEL], [f"{place.name}, {pin_label(place)}"])
            button.connect("clicked", lambda _b, p=place: self._activated(p))
            marker = Shumate.Marker(child=button)
            marker.set_location(place.position.latitude, place.position.longitude)
            self.add_marker(marker)
            markers.append(marker)
        self._markers[provider_id] = markers

    def _activated(self, place: Place) -> None:
        if self.on_activate is not None:
            self.on_activate(place)

    def clear(self, provider_id: str | None = None) -> None:
        ids = [provider_id] if provider_id is not None else list(self._markers)
        for pid in ids:
            for marker in self._markers.pop(pid, []):
                self.remove_marker(marker)

    def count(self) -> int:
        return sum(len(markers) for markers in self._markers.values())
