"""The Filters page's price row: four toggle buttons for the price
levels 1-4, each with its sign and a word, so the level does not depend
on reading the € signs alone, and a check mark when it is on, so the
state does not depend on the shading alone. Several can be on; the last one stays on,
because no level at all would hide every place with a price.
"""

from collections.abc import Callable

from gi.repository import Gtk, Pango

from taberna.places.place import PRICE_LEVELS
from taberna.ui.result_row import PRICE_SIGNS

PRICE_WORDS = {1: "Cheap", 2: "Moderate", 3: "Pricey", 4: "Luxury"}


class PriceButtons(Gtk.Box):
    """`on_change(levels)` after the user switched a level on or off."""

    def __init__(self) -> None:
        super().__init__(spacing=6, homogeneous=True, margin_top=6, margin_bottom=6, margin_start=6, margin_end=6)
        self.on_change: Callable[[frozenset[int]], None] | None = None
        self._updating = False
        self.buttons: dict[int, Gtk.ToggleButton] = {}
        self._checks: dict[int, Gtk.Image] = {}
        for level in PRICE_LEVELS:
            content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            top = Gtk.Box(spacing=4, halign=Gtk.Align.CENTER)
            self._checks[level] = Gtk.Image(icon_name="object-select-symbolic", pixel_size=12)
            top.append(self._checks[level])
            top.append(Gtk.Label(label=PRICE_SIGNS[level], css_classes=["heading"]))
            content.append(top)
            content.append(Gtk.Label(label=PRICE_WORDS[level], css_classes=["caption"], ellipsize=Pango.EllipsizeMode.END))
            button = Gtk.ToggleButton(child=content, height_request=52)
            button.update_property([Gtk.AccessibleProperty.LABEL], [f"{PRICE_WORDS[level]} ({PRICE_SIGNS[level]})"])
            button.connect("toggled", self._on_toggled)
            button.connect("notify::active", lambda b, _p, level=level: self._checks[level].set_visible(b.get_active()))
            self.buttons[level] = button
            self.append(button)
            self._checks[level].set_visible(False)

    @property
    def levels(self) -> frozenset[int]:
        return frozenset(level for level, button in self.buttons.items() if button.get_active())

    def set_levels(self, levels: frozenset[int]) -> None:
        """Show these levels without reporting a change."""
        self._updating = True
        for level, button in self.buttons.items():
            button.set_active(level in levels)
        self._updating = False

    def _on_toggled(self, button: Gtk.ToggleButton) -> None:
        if self._updating:
            return
        if not self.levels:
            # The last level stays on.
            self._updating = True
            button.set_active(True)
            self._updating = False
            return
        if self.on_change is not None:
            self.on_change(self.levels)
