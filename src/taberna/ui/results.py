"""The result list: one group per provider, in the provider's own order,
and the search's state when there is nothing to list.

The same widget is the bottom sheet's content on the phone and the
sidebar on the desktop (`ui/result_panel.py`). It shows each answer
through `places.unique`, like the pins, so both hold the same places in
the same order. Selecting is two-way: a row asks `on_select(place)`,
and `select(place)` (from the pins) marks and scrolls to its row.
"""

from collections.abc import Callable
from dataclasses import dataclass, field

from gi.repository import Adw, GLib, GObject, Gtk

from taberna.places.place import Place, Position, unique
from taberna.places.provider import Provider
from taberna.rating.filters import FilterSettings, rank
from taberna.ui.result_row import ResultRow, rating_text

# Every place the pins show, in the provider's order: the filters are issue #17.
SHOW_ALL = FilterSettings(min_rating=None, min_count=None, min_score=None)

NOTHING_FOUND_TEXT = "Move the map or choose another category"
EMPTY_TEXT = "Move the map to an area and tap Search Here"


@dataclass
class _Section:
    group: Adw.PreferencesGroup
    places: list[Place]
    attribution: str
    rows: list[ResultRow] = field(default_factory=list)


@dataclass(frozen=True)
class Problem:
    text: str
    preferences: bool = False
    offline: bool = False


def places_text(count: int) -> str:
    return f"{count:,} Place" + ("" if count == 1 else "s")


class ResultList(Adw.Bin):
    """States (`state`): "empty" before a search, "searching" until the first
    places, "list", "none" when nothing was found and "failed" when nothing
    was found because of a problem."""

    __gtype_name__ = "TabernaResultList"

    @GObject.Signal
    def changed(self) -> None:
        """The state or the places changed: the summary may be different."""

    def __init__(self) -> None:
        super().__init__()
        self.on_select: Callable[[Place], None] | None = None
        self.on_activate: Callable[[Place], None] | None = None
        self._sections: dict[str, _Section] = {}
        self._selected: tuple[str, str] | None = None
        self._origin: Position | None = None
        self._problem: Problem | None = None
        # A provider answered this search, even if with no places.
        self._answered = False

        self.box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=24)
        clamp = Adw.Clamp(child=self.box, margin_top=12, margin_bottom=24, margin_start=12, margin_end=12)
        self.scroller = Gtk.ScrolledWindow(
            child=clamp,
            hscrollbar_policy=Gtk.PolicyType.NEVER,
            propagate_natural_height=True,
            vexpand=True,
        )
        self.empty = Adw.StatusPage(
            icon_name="system-search-symbolic", title="No Results Yet", description=EMPTY_TEXT
        )
        self.searching = Adw.StatusPage(title="Searching", paintable=Adw.SpinnerPaintable(widget=self))
        self.nothing = Adw.StatusPage(
            icon_name="system-search-symbolic", title="Nothing Found", description=NOTHING_FOUND_TEXT
        )
        self.preferences_button = Gtk.Button(
            label="Open Preferences",
            action_name="app.preferences",
            halign=Gtk.Align.CENTER,
            css_classes=["suggested-action"],
        )
        self.failed = Adw.StatusPage(child=self.preferences_button)
        self.stack = Gtk.Stack(vhomogeneous=False)
        for name, child in (
            ("empty", self.empty),
            ("searching", self.searching),
            ("none", self.nothing),
            ("failed", self.failed),
            ("list", self.scroller),
        ):
            if isinstance(child, Adw.StatusPage):
                # Small enough for the sheet's height on a phone, and clear of its drag handle.
                child.add_css_class("compact")
                child.set_margin_top(18)
            self.stack.add_named(child, name)
        self.stack.set_visible_child_name("empty")
        self.set_child(self.stack)

    @property
    def state(self) -> str:
        return self.stack.get_visible_child_name()

    def rows(self) -> list[ResultRow]:
        return [row for section in self._sections.values() for row in section.rows]

    def places(self) -> list[Place]:
        """Every row's place, provider by provider in the order they arrived."""
        return [row.place for row in self.rows()]

    def summary(self) -> tuple[str, str]:
        """Title and subtitle of the collapsed bottom sheet: the number of
        places and the first, or the state."""
        rows = self.rows()
        if rows:
            first = rows[0].place
            return places_text(len(rows)), f"{first.name} · {rating_text(first)}"
        if self.state == "searching":
            return "Searching", ""
        if self.state == "none":
            return "Nothing Found", NOTHING_FOUND_TEXT
        if self.state == "failed":
            return self.failed.get_title(), self.failed.get_description()
        return "No Results Yet", EMPTY_TEXT

    def attributions(self) -> str:
        """The attribution of every provider whose places are listed, for
        the collapsed sheet, which shows their data without the rows."""
        return " · ".join(dict.fromkeys(section.attribution for section in self._sections.values()))

    def begin(self) -> None:
        """A search starts: the last places go."""
        self._problem = None
        self._answered = False
        self.clear()
        self._set_state("searching")

    def show(self, provider: Provider, places: list[Place]) -> None:
        """Replace the provider's group with these places."""
        self._remove(provider.id)
        self._answered = True
        places = unique(places)
        if places:
            group = Adw.PreferencesGroup(title=GLib.markup_escape_text(provider.name))
            section = _Section(group, places, provider.attribution)
            for ranked in rank(places, SHOW_ALL, self._origin):
                row = ResultRow(ranked, provider.attribution)
                row.connect("activated", self._on_row)
                row.set_selected((ranked.place.provider, ranked.place.id) == self._selected)
                group.add(row)
                section.rows.append(row)
            self.box.append(group)
            self._sections[provider.id] = section
            self._set_state("list")
        else:
            self.emit("changed")

    def fail(self, text: str, *, preferences: bool = False, offline: bool = False) -> None:
        """A provider could not search; shown by `finish` if nothing was found."""
        if self._problem is None or (preferences and not self._problem.preferences):
            self._problem = Problem(text, preferences, offline)

    def finish(self, cancelled: bool = False) -> None:
        """Every provider answered (or the search was stopped): say why the list is empty."""
        if self._sections:
            self._set_state("list")
        elif self._problem is not None:
            problem = self._problem
            self.failed.set_title("Cannot Search" if problem.preferences else "Search Failed")
            self.failed.set_description(problem.text)
            self.failed.set_icon_name(
                "network-offline-symbolic"
                if problem.offline
                else "dialog-password-symbolic"
                if problem.preferences
                else "dialog-warning-symbolic"
            )
            self.preferences_button.set_visible(problem.preferences)
            self._set_state("failed")
        else:
            # Stopped before any provider answered: as if there was no search.
            self._set_state("empty" if cancelled and not self._answered else "none")

    def clear(self) -> None:
        for provider_id in list(self._sections):
            self._remove(provider_id)

    def select(self, place: Place | None) -> None:
        """Mark the place's row, or none, and scroll to it."""
        self._selected = None if place is None else (place.provider, place.id)
        for row in self.rows():
            row.set_selected((row.place.provider, row.place.id) == self._selected)
            if row.selected:
                self._scroll_to(row)

    def set_origin(self, origin: Position | None) -> None:
        """Measure distances from here; the rows keep their places and order."""
        self._origin = origin
        for section in self._sections.values():
            for row, ranked in zip(section.rows, rank(section.places, SHOW_ALL, origin)):
                row.update(ranked)

    def _remove(self, provider_id: str) -> None:
        section = self._sections.pop(provider_id, None)
        if section is not None:
            self.box.remove(section.group)

    def _set_state(self, name: str) -> None:
        self.stack.set_visible_child_name(name)
        self.emit("changed")

    def _on_row(self, row: ResultRow) -> None:
        callback = self.on_activate if row.selected else self.on_select
        if callback is not None:
            callback(row.place)

    def _scroll_to(self, row: ResultRow) -> None:
        viewport = self.scroller.get_child()
        if isinstance(viewport, Gtk.Viewport):
            viewport.scroll_to(row, None)
