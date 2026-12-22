"""The result list: one group per provider, in the provider's own order,
and one for all providers whose ratings may be combined, in which a
place several of them know shows once (`ui/result_groups.py`); and the
search's state when there is nothing to list.

The same widget is the bottom sheet's content on the phone and the
sidebar on the desktop (`ui/result_panel.py`). It shows each answer
through `places.place.unique`, like the pins, so both hold the same places in
the same order. The filters (`set_filters`, from the Filters page) hide
rows and sort them without a new search, as does `set_trust` (from
Preferences); `shown(group_id)` gives the
pins the same places in the same order. Selecting is two-way: a row asks `on_select(place)`,
and `select(place)` (from the pins) marks and scrolls to its row.
Once an answer is older than `STALE_AFTER`, its rows say when it came
("Open as of 14:05"); a minute timer checks the wall clock, so this also
holds after a suspend.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from gi.repository import Adw, GLib, GObject, Gtk

from taberna.places.place import Place, Position, unique
from taberna.places.provider import Provider
from taberna.rating.bayes import Trust
from taberna.rating.filters import FilterSettings, RankedPlace, rank
from taberna.rating.hints import place_hints
from taberna.rating.shares import median_share
from taberna.ui.result_groups import Answer, ResultGroup, combinable
from taberna.ui.result_row import ResultRow, rating_text, stale_since, status_text

# Every place, in the provider's order: until the window sets the stored filters.
SHOW_ALL = FilterSettings(min_rating=None, min_count=None, min_score=None)

NOTHING_FOUND_TEXT = "Move the map or choose another category"
FILTERED_TITLE = "No Matching Places"
EMPTY_TEXT = "Move the map to an area and tap Search Here"


def filtered_text(count: int) -> str:
    """The places found but hidden, in sentence case for a description."""
    return f"Loosen the filters to see the {places_text(count).lower()} found"


@dataclass(frozen=True)
class Problem:
    text: str
    preferences: bool = False
    offline: bool = False


def places_text(count: int) -> str:
    return f"{count:,} Place" + ("" if count == 1 else "s")


class ResultList(Adw.Bin):
    """States (`state`): "empty" before a search, "searching" until the first
    places, "list", "none" when nothing was found, "filtered" when the
    filters hide every place found and "failed" when nothing was found
    because of a problem."""

    __gtype_name__ = "TabernaResultList"

    @GObject.Signal
    def changed(self) -> None:
        """The state or the places changed: the summary may be different."""

    def __init__(self) -> None:
        super().__init__()
        self.on_select: Callable[[Place], None] | None = None
        self.on_activate: Callable[[Place], None] | None = None
        self._sections: dict[str, ResultGroup] = {}
        # `Place.keys` of the selected place.
        self._selected: frozenset[tuple[str, str]] = frozenset()
        self._origin: Position | None = None
        self._filters = SHOW_ALL
        self._trust = Trust.MEDIUM
        # The wall clock; tests replace it.
        self.clock: Callable[[], datetime] = datetime.now
        self._stale_timer = 0
        self._running = False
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
        self.filtered = Adw.StatusPage(
            icon_name="edit-find-symbolic",
            title=FILTERED_TITLE,
            child=Gtk.Button(
                label="Show Filters",
                action_name="win.filters",
                halign=Gtk.Align.CENTER,
                css_classes=["pill"],
            ),
        )
        self.stack = Gtk.Stack(vhomogeneous=False)
        for name, child in (
            ("empty", self.empty),
            ("searching", self.searching),
            ("none", self.nothing),
            ("failed", self.failed),
            ("filtered", self.filtered),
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
        """Every row's place, group by group in the order they arrived."""
        return [row.place for row in self.rows()]

    def shown(self, group_id: str) -> list[Place]:
        """The group's places the filters keep, in the list's order."""
        section = self._sections.get(group_id)
        return [row.place for row in section.rows] if section is not None else []

    def groups(self) -> dict[str, list[str]]:
        """The ids of the providers behind each group, by the group's id."""
        return {group_id: list(section.answers) for group_id, section in self._sections.items()}

    def found(self) -> int:
        """Every place found, also those the filters hide."""
        return sum(len(section.places) for section in self._sections.values())

    def ranked(self, place: Place) -> RankedPlace:
        """The place with the score, distance and hints its row shows, for
        the place page, and with every provider's entry the search has;
        without score and distance when no row holds it. A place with an
        entry the search lacks (a favourite whose other provider did not
        answer) stays as given, with the distance and its own hints alone."""
        row = next((r for r in self.rows() if r.place.keys & place.keys), None)
        if row is not None and place.keys <= row.place.keys:
            return row.ranked
        # Also for a place the filters hide the search knows what is usual here.
        five_star_median = None
        for section in self._sections.values():
            found = next((p for p in section.places if p.keys & place.keys), None)
            if found is not None:
                five_star_median = median_share((p.histogram for p in section.places), 5)
                if place.keys <= found.keys:
                    place = found
                break
        distance = row.ranked.distance if row is not None else None
        return RankedPlace(place, None, distance, tuple(place_hints(place, five_star_median)))

    def fetched(self, place: Place) -> datetime | None:
        """When the answer behind the place came, as its row says it; None
        for a place with an entry the search lacks."""
        for section in self._sections.values():
            if any(place.keys <= p.keys for p in section.places):
                return section.fetched
        return None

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
        if self.state == "filtered":
            return FILTERED_TITLE, filtered_text(self.found())
        return "No Results Yet", EMPTY_TEXT

    def attributions(self) -> str:
        """The attribution of every provider whose places are listed, for
        the collapsed sheet, which shows their data without the rows."""
        providers = [p for section in self._sections.values() for p in section.providers()]
        return " · ".join(dict.fromkeys(p.attribution for p in providers))

    def begin(self) -> None:
        """A search starts: the last places go."""
        self._problem = None
        self._answered = False
        self._running = True
        self.clear()
        self._set_state("searching")

    def show(self, provider: Provider, places: list[Place]) -> str:
        """Replace the provider's answer with these places; returns the id
        of the group they are in, which moves to the end of the list."""
        group_id = self._group_id(provider)
        old = self._sections.get(group_id)
        answers = dict(old.answers) if old is not None else {}
        answers.pop(provider.id, None)
        self._remove(group_id)
        self._answered = True
        places = unique(places)
        if places:
            answers[provider.id] = Answer(provider, places, self.clock())
        if answers:
            section = ResultGroup(answers)
            self._fill(section, rank(section.places, self._filters, self._origin, self._trust.factor))
            self.box.append(section.widget)
            self._sections[group_id] = section
            if section.hours and not self._stale_timer:
                self._stale_timer = GLib.timeout_add_seconds(60, self._on_stale_tick)
            if section.rows or not self._running:
                self._set_state(self._list_state())
                return group_id
        self.emit("changed")
        return group_id

    def _group_id(self, provider: Provider) -> str:
        """The group of the provider's places: the one of the combinable
        providers keeps the id of the first of them that answered."""
        for group_id, section in self._sections.items():
            if provider.id in section.answers or (combinable(provider) and section.combinable):
                return group_id
        return provider.id

    def fail(self, text: str, *, preferences: bool = False, offline: bool = False) -> None:
        """A provider could not search; shown by `finish` if nothing was found."""
        if self._problem is None or (preferences and not self._problem.preferences):
            self._problem = Problem(text, preferences, offline)

    def finish(self, cancelled: bool = False) -> None:
        """Every provider answered (or the search was stopped): say why the list is empty."""
        self._running = False
        if self._sections:
            self._set_state(self._list_state())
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
        for group_id in list(self._sections):
            self._remove(group_id)

    def select(self, place: Place | None) -> None:
        """Mark the place's row, or none, and scroll to it."""
        self._selected = frozenset() if place is None else place.keys
        for row in self.rows():
            row.set_selected(bool(row.place.keys & self._selected))
            if row.selected:
                self._scroll_to(row)

    def set_origin(self, origin: Position | None) -> None:
        """Measure distances from here; the rows keep their places and
        order unless the list is sorted by distance."""
        self._origin = origin
        self._rerank()

    def set_filters(self, filters: FilterSettings) -> None:
        """Hide and sort the rows by these settings, without a new search.
        Sorting by distance needs an origin (`filters.effective`)."""
        self._filters = filters
        self._rerank()

    def set_trust(self, trust: Trust) -> None:
        """Score with this trust in few ratings, without a new search."""
        self._trust = trust
        self._rerank()

    def refresh_hours(self) -> bool:
        """Add the fetch time to the rows of answers older than
        `STALE_AFTER`; True while an answer with hours may still turn stale."""
        waiting = False
        for section in self._sections.values():
            as_of = self._as_of(section)
            waiting = waiting or (section.hours and as_of is None)
            for row in section.rows:
                if row.status != status_text(row.place, row.hours, row.price, as_of):
                    row.update(row.ranked, as_of)
        return waiting

    def _as_of(self, section: ResultGroup) -> datetime | None:
        return stale_since(section.fetched, self.clock())

    def _on_stale_tick(self) -> bool:
        if self.refresh_hours():
            return GLib.SOURCE_CONTINUE
        self._stale_timer = 0
        return GLib.SOURCE_REMOVE

    def _rerank(self) -> None:
        for section in self._sections.values():
            ranked = rank(section.places, self._filters, self._origin, self._trust.factor)
            if [r.place for r in ranked] == [row.place for row in section.rows]:
                for row, item in zip(section.rows, ranked):
                    row.update(item, self._as_of(section))
            else:
                for row in section.rows:
                    section.widget.remove(row)
                section.rows.clear()
                self._fill(section, ranked)
        if self.state in ("list", "filtered") or (self.state == "searching" and self._list_state() == "list"):
            self._set_state(self._list_state())
        else:
            self.emit("changed")

    def _fill(self, section: ResultGroup, ranked) -> None:
        as_of = self._as_of(section)
        for item in ranked:
            row = section.new_row(item, as_of)
            row.connect("activated", self._on_row)
            row.set_selected(bool(item.place.keys & self._selected))
            section.widget.add(row)
            section.rows.append(row)
        # A group whose places are all hidden shows no empty group.
        section.widget.set_visible(bool(section.rows))

    def _list_state(self) -> str:
        return "list" if any(section.rows for section in self._sections.values()) else "filtered"

    def _remove(self, group_id: str) -> None:
        section = self._sections.pop(group_id, None)
        if section is not None:
            self.box.remove(section.widget)

    def _set_state(self, name: str) -> None:
        if name == "filtered":
            self.filtered.set_description(filtered_text(self.found()))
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
