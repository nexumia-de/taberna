"""One pin per place: a small pill with the place's rating, per group of
the result list (a provider, or the providers whose ratings are combined).

A favourite's pin also shows a star. Favourites have their own pins as
well, shown whatever the filters or the category hide, except where a
place's pin of the last search already shows them.
A tap selects a pin, a tap on the selected pin opens its place.
"""

from collections.abc import Callable, Iterable

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Pango", "1.0")
gi.require_version("Shumate", "1.0")
from gi.repository import GObject, Gtk, Pango, Shumate  # noqa: E402
from phosh_toolkit.widgets import weakly  # noqa: E402

from taberna.places.place import Place, unique  # noqa: E402

# (provider id, place id), as `Favourite.key`.
Key = tuple[str, str]
# A longer name is cut, so that the selected pin fits a phone's map.
NAME_CHARS = 18
TOUCH_SIZE = 44  # px, more than the pill shows


def pin_label(place: Place) -> str:
    """The rating with one decimal, or a dash for a place without one."""
    return f"{place.rating:.1f}" if place.rating is not None else "–"


class Pin(Shumate.Marker):
    """One place's marker: a button of touch size around a smaller pill."""

    __gtype_name__ = "TabernaPin"

    def __init__(self, place: Place, on_tap: Callable[["Pin"], None], favourite: bool = False) -> None:
        self.place = place
        self.favourite = favourite
        self._star = Gtk.Image(icon_name="starred-symbolic", visible=favourite, accessible_role=Gtk.AccessibleRole.PRESENTATION)
        # Expands, so that a lone dash sits in the middle of the pill.
        self._rating = Gtk.Label(label=pin_label(place), css_classes=["heading"], hexpand=True)
        self._name = Gtk.Label(
            label=place.name,
            css_classes=["heading"],
            ellipsize=Pango.EllipsizeMode.END,
            max_width_chars=NAME_CHARS,
            visible=False,
        )
        pill = Gtk.Box(
            css_classes=["taberna-pin-pill"],
            spacing=6,
            halign=Gtk.Align.CENTER,
            valign=Gtk.Align.CENTER,
        )
        pill.append(self._star)
        pill.append(self._rating)
        pill.append(self._name)
        self.button = Gtk.Button(
            child=pill,
            css_classes=["taberna-pin"],
            width_request=TOUCH_SIZE,
            height_request=TOUCH_SIZE,
            tooltip_text=place.name,
        )
        super().__init__(child=self.button)
        self._on_tap = on_tap
        # Weakly, or a pin of an earlier search would hold itself.
        self.button.connect("clicked", weakly(self._on_clicked))
        self.set_location(place.position.latitude, place.position.longitude)
        self._selected = False
        self.show_selected(False)

    def _on_clicked(self, _button: Gtk.Button) -> None:
        self._on_tap(self)

    def set_favourite(self, favourite: bool) -> None:
        if favourite != self.favourite:
            self.favourite = favourite
            self.show_selected(self._selected)

    def show_selected(self, selected: bool) -> None:
        """Selected: larger, in the accent colour (style.css) and with the name."""
        self._selected = selected
        self._star.set_visible(self.favourite)
        # A favourite known only by what it keeps has no rating: the star alone.
        self._rating.set_visible(not (self.favourite and self.place.rating is None))
        if self.favourite:
            self.button.add_css_class("favourite")
        else:
            self.button.remove_css_class("favourite")
        if selected:
            self.button.add_css_class("selected")
        else:
            self.button.remove_css_class("selected")
        self._rating.set_css_classes(["title-4" if selected else "heading"])
        self._name.set_visible(selected)
        parts = [self.place.name]
        if self._rating.get_visible():
            parts.append(pin_label(self.place))
        if self.favourite:
            parts.append("favourite")
        if selected:
            parts.append("selected")
        label = ", ".join(parts)
        self.button.update_property([Gtk.AccessibleProperty.LABEL], [label])


class PlacePins(Shumate.MarkerLayer):
    """Pins of every group, at most one of them selected.

    `on_activate(place)` is called when the selected pin is tapped.
    `provider_ids` gives a provider's id by its name; a place's source of
    a provider that is not in it belongs to the group's own id.
    """

    __gtype_name__ = "TabernaPlacePins"

    @GObject.Signal(arg_types=(object,))
    def selection_changed(self, place: Place | None) -> None:
        """Another place is selected, or none (None), e.g. while a search runs."""

    def __init__(self, viewport: Shumate.Viewport) -> None:
        super().__init__(viewport=viewport, selection_mode=Gtk.SelectionMode.NONE)
        self.on_activate: Callable[[Place], None] | None = None
        self.provider_ids: dict[str, str] = {}
        self._pins: dict[str, list[Pin]] = {}
        # (provider id, place id) of every favourite, and the pins of those
        # whose position is known.
        self._favourite_keys: set[Key] = set()
        self._favourites: dict[Key, Pin] = {}
        # (provider id, place id) of each source, not the pin: a search
        # removes the pins, and the place is selected again when a
        # provider's answer has it.
        self._selected: set[Key] = set()
        self._published: Place | None = None

    @property
    def selected(self) -> Place | None:
        """The selected place, None without one on the map."""
        pin = self._selected_pin()
        return pin.place if pin is not None else None

    def show(self, group_id: str, places: list[Place], answered: Iterable[str] | None = None) -> None:
        """Replace the group's pins with these places. `answered` are the
        ids of the providers whose answer they show (default: the group's
        id): a selected place none of them has any more is not waited for."""
        self._remove(group_id)
        self._pins[group_id] = [Pin(p, self._on_tap) for p in unique(places)]
        for pin in self._pins[group_id]:
            self.add_marker(pin)
        if self._selected and self._selected_pin() is None:
            gone = {group_id} if answered is None else set(answered)
            self._selected = {key for key in self._selected if key[0] not in gone}
        self._update()

    def show_favourites(self, keys: set[Key], places: list[tuple[str, Place]]) -> None:
        """The favourites: (provider id, place id) of each, and (provider id,
        place) of those whose position is known."""
        self._favourite_keys = set(keys)
        old, self._favourites = self._favourites, {}
        for provider_id, place in places:
            key = (provider_id, place.id)
            # An unchanged favourite keeps its pin, and a tap on it that is
            # under way while the details of others arrive.
            same = key in old and old[key].place == place
            self._favourites[key] = old.pop(key) if same else Pin(place, self._on_tap, favourite=True)
        for pin in old.values():
            if pin.get_parent() is not None:
                self.remove_marker(pin)
        self._update()

    def select(self, place: Place | None) -> None:
        """Select the place's pin, or none; a place without a pin selects none."""
        self._selected = next(
            (keys for keys, pin in self._shown_pins() if place is not None and pin.place.keys & place.keys), set()
        )
        self._update()

    def clear(self, group_id: str | None = None) -> None:
        """Remove the pins; the selection returns if the next `show` has its place."""
        for gid in [group_id] if group_id is not None else list(self._pins):
            self._remove(gid)
        self._update()

    def count(self) -> int:
        """The pins of the search, without the favourites' own pins."""
        return sum(len(pins) for pins in self._pins.values())

    def favourite_places(self) -> list[Place]:
        """The places of the favourites' own pins on the map."""
        return [pin.place for pin in self._favourites.values() if pin.get_parent() is not None]

    def places(self) -> list[Place]:
        """Every pin's place, group by group in the order they arrived."""
        return [pin.place for pins in self._pins.values() for pin in pins]

    def _remove(self, group_id: str) -> None:
        for pin in self._pins.pop(group_id, []):
            self.remove_marker(pin)

    def _keys(self, group_id: str, place: Place) -> set[Key]:
        """(provider id, place id) of every source of the place."""
        return {(self.provider_ids.get(s.provider, group_id), s.id) for s in place.sources}

    def _search_keys(self) -> set[Key]:
        return {key for gid, pins in self._pins.items() for pin in pins for key in self._keys(gid, pin.place)}

    def _uncovered(self):
        """(keys, pin) of the favourites' own pins that no search pin covers."""
        search = self._search_keys()
        for (provider_id, place_id), pin in self._favourites.items():
            keys = {(provider_id, place_id)} | self._keys(provider_id, pin.place)
            if not keys & search:
                yield keys, pin

    def _shown_pins(self):
        """(keys, pin) of the search's pins, then of the favourites' own pins
        that no search pin covers."""
        for group_id, pins in self._pins.items():
            for pin in pins:
                yield self._keys(group_id, pin.place), pin
        yield from self._uncovered()

    def _selected_pin(self) -> Pin | None:
        if not self._selected:
            return None
        return next((pin for keys, pin in self._shown_pins() if keys & self._selected), None)

    def _on_tap(self, pin: Pin) -> None:
        if pin is not self._selected_pin():
            self.select(pin.place)
        elif self.on_activate is not None:
            self.on_activate(pin.place)

    def _update(self) -> None:
        """Bring look, stacking and the published selection in line."""
        selected = self._selected_pin()
        uncovered = [pin for _keys, pin in self._uncovered()]
        for pin in self._favourites.values():
            if pin not in uncovered and pin.get_parent() is not None:
                self.remove_marker(pin)
            elif pin in uncovered and pin.get_parent() is None:
                self.add_marker(pin)
        for group_id, pins in self._pins.items():
            # The last child is on top: of overlapping pins the better rating,
            # at a tie the one the list shows first. Only within a group,
            # whose ratings are not ranked against another's
            # (docs/decisions/google-test-provider.md).
            for pin in sorted(reversed(pins), key=_rating_or_lowest):
                pin.set_favourite(bool(self._keys(group_id, pin.place) & self._favourite_keys))
                pin.show_selected(pin is selected)
                pin.insert_before(self, None)
        # Above the search's pins: the filters do not hide a favourite.
        for pin in uncovered:
            pin.show_selected(pin is selected)
            pin.insert_before(self, None)
        if selected is not None:
            selected.insert_before(self, None)
        place = selected.place if selected is not None else None
        if place != self._published:
            self._published = place
            self.emit("selection-changed", place)


def _rating_or_lowest(pin: Pin) -> float:
    return pin.place.rating if pin.place.rating is not None else -1.0
