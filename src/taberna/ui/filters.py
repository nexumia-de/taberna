"""The Filters page: category, open now, minimum rating, price, minimum
number of ratings, sort order and hiding places with hints, pushed from
the bottom bar of the main page.

The page only shows and edits values: the window stores them
(`store/settings.py`) and applies them to the list and the pins
(`rating.filters.rank()`). Everything but the category applies at once;
the category only with the next search, which costs a provider request.
Open now and price are offered only while a switched-on provider gives
them (`set_offered`).
"""

from collections.abc import Callable
from dataclasses import replace

from gi.repository import Adw, Gtk

from taberna.rating.filters import FilterSettings, SortOrder, offered_sort_orders
from taberna.ui.price_buttons import PriceButtons
from taberna.ui.result_row import CATEGORY_NAMES

CATEGORIES = tuple(CATEGORY_NAMES)
DEFAULTS = FilterSettings()
# The slider's steps; None is "Any" at its start.
RATING_STEPS = (None, 3.0, 3.2, 3.4, 3.6, 3.8, 4.0, 4.2, 4.4, 4.6, 4.8)
COUNT_STEPS = (0, 10, 20, 50, 100, 500)
SORT_NAMES = {
    SortOrder.PROVIDER: "Provider Order",
    SortOrder.SCORE: "Score",
    SortOrder.RATING: "Rating",
    SortOrder.COUNT: "Number of Ratings",
    SortOrder.DISTANCE: "Distance",
}
CATEGORY_HINT = "Applies with the next search"
OPEN_NOW_HINT = "Places with unknown hours stay in the list"
PRICE_HINT = "Places with unknown price stay in the list"
HIDE_HINTS_HINT = "Such as a very high rating from only a few ratings"


def effective(
    filters: FilterSettings,
    origin_known: bool,
    hours_offered: bool = True,
    price_offered: bool = True,
) -> FilterSettings:
    """What `rank()` gets: a sort the page does not offer now (distance
    without the own position) falls back to the provider's order, and a
    filter the page hides (no switched-on provider gives hours or price)
    is off."""
    if filters.sort not in offered_sort_orders(origin_known):
        filters = replace(filters, sort=SortOrder.PROVIDER)
    if not hours_offered:
        filters = replace(filters, open_now=DEFAULTS.open_now)
    if not price_offered:
        filters = replace(filters, prices=DEFAULTS.prices)
    return filters


def changed_count(filters: FilterSettings) -> int:
    """How many settings but the category differ from the defaults."""
    return sum(
        (
            filters.open_now != DEFAULTS.open_now,
            filters.min_rating != DEFAULTS.min_rating,
            filters.prices != DEFAULTS.prices,
            (filters.min_count or 0) != (DEFAULTS.min_count or 0),
            filters.sort is not DEFAULTS.sort,
            filters.hide_hints != DEFAULTS.hide_hints,
        )
    )


def button_label(filters: FilterSettings) -> str:
    """"Filters", or "Filters (2)" when two settings differ from the defaults."""
    count = changed_count(filters)
    return f"Filters ({count})" if count else "Filters"


def rating_text(min_rating: float | None) -> str:
    return "Any" if min_rating is None else f"{min_rating:.1f} or more"


def count_text(min_count: int) -> str:
    return "Any" if min_count == 0 else f"{min_count:,} or more"


def _nearest(steps, value) -> int:
    """The index of the step closest to a stored value (None: the first)."""
    if value is None:
        return 0
    numbers = [(abs(step - value), i) for i, step in enumerate(steps) if step is not None]
    return min(numbers)[1]


class FilterPage(Adw.NavigationPage):
    """`on_change(filters)` after any setting but the category changed;
    `on_category(category)` after the category changed."""

    def __init__(self, filters: FilterSettings = DEFAULTS, category: str | None = None) -> None:
        super().__init__(title="Filters", tag="filters")
        self.on_change: Callable[[FilterSettings], None] | None = None
        self.on_category: Callable[[str], None] | None = None
        self._filters = filters
        self._origin_known = False
        self._hours_offered = False
        self._price_offered = False
        self._sorts: tuple[SortOrder, ...] = ()
        self._updating = False
        self._undo_toast: Adw.Toast | None = None

        self.category = Adw.ComboRow(
            title="Category",
            subtitle=CATEGORY_HINT,
            model=Gtk.StringList.new([CATEGORY_NAMES[c] for c in CATEGORIES]),
        )
        self.category.connect("notify::selected", self._on_category)
        search = Adw.PreferencesGroup()
        search.add(self.category)

        self.open_now = Adw.SwitchRow(title="Open Now", subtitle=OPEN_NOW_HINT)
        self.open_now.connect("notify::active", self._on_change)
        self.hours = Adw.PreferencesGroup(visible=False)
        self.hours.add(self.open_now)

        self.rating_value = Gtk.Label(css_classes=["dimmed"], valign=Gtk.Align.CENTER)
        self.rating = Gtk.Scale(
            adjustment=Gtk.Adjustment(lower=0, upper=len(RATING_STEPS) - 1, step_increment=1, page_increment=1),
            round_digits=0,
            draw_value=False,
            hexpand=True,
            height_request=44,
            margin_start=6,
            margin_end=6,
            margin_top=6,
        )
        for i in range(len(RATING_STEPS)):
            self.rating.add_mark(i, Gtk.PositionType.BOTTOM, None)
        self.rating.update_property([Gtk.AccessibleProperty.LABEL], ["Minimum Rating"])
        self.rating.connect("value-changed", self._on_rating)
        rating_row = Adw.PreferencesRow(child=self.rating, activatable=False)
        rating = Adw.PreferencesGroup(title="Minimum Rating", header_suffix=self.rating_value)
        rating.add(rating_row)

        self.prices = PriceButtons()
        self.prices.on_change = lambda _levels: self._on_change()
        self.price = Adw.PreferencesGroup(title="Price", description=PRICE_HINT, visible=False)
        self.price.add(Adw.PreferencesRow(child=self.prices, activatable=False))

        self.count = Adw.ComboRow(
            title="Number of Ratings",
            model=Gtk.StringList.new([count_text(c) for c in COUNT_STEPS]),
        )
        self.count.connect("notify::selected", self._on_change)
        self.sort = Adw.ComboRow(title="Sort By")
        self.sort.connect("notify::selected", self._on_change)
        results = Adw.PreferencesGroup()
        results.add(self.count)
        results.add(self.sort)

        self.hide_hints = Adw.SwitchRow(title="Hide Places With Hints", subtitle=HIDE_HINTS_HINT)
        self.hide_hints.connect("notify::active", self._on_change)
        hints = Adw.PreferencesGroup()
        hints.add(self.hide_hints)

        self.reset_button = Gtk.Button(label="Reset Filters", halign=Gtk.Align.CENTER, css_classes=["pill"])
        self.reset_button.connect("clicked", lambda _: self.reset())
        reset = Adw.PreferencesGroup()
        reset.add(self.reset_button)

        prefs = Adw.PreferencesPage()
        for group in (search, self.hours, rating, self.price, results, hints, reset):
            prefs.add(group)
        self.toasts = Adw.ToastOverlay(child=prefs)
        view = Adw.ToolbarView(content=self.toasts)
        view.add_top_bar(Adw.HeaderBar())
        self.set_child(view)
        self._show(filters)
        self.set_category(category)

    @property
    def filters(self) -> FilterSettings:
        """The settings as stored, also a sort the page does not offer now."""
        return self._filters

    def selected_category(self) -> str:
        return CATEGORIES[self.category.get_selected()]

    def set_category(self, category: str | None) -> None:
        if category in CATEGORIES:
            self._updating = True
            self.category.set_selected(CATEGORIES.index(category))
            self._updating = False

    @property
    def origin_known(self) -> bool:
        return self._origin_known

    def set_origin_known(self, known: bool) -> None:
        """Offer sorting by distance only once the own position is known."""
        if known != self._origin_known:
            self._origin_known = known
            self._show(self._filters)

    @property
    def hours_offered(self) -> bool:
        return self._hours_offered

    @property
    def price_offered(self) -> bool:
        return self._price_offered

    def set_offered(self, hours: bool, price: bool) -> None:
        """Show the open now switch and the price buttons only while a
        switched-on provider gives opening hours or price levels."""
        self._hours_offered, self._price_offered = hours, price
        self.hours.set_visible(hours)
        self.price.set_visible(price)
        self._label()

    def applied(self) -> FilterSettings:
        """What applies now: the stored settings without what the page hides."""
        return effective(self._filters, self._origin_known, self._hours_offered, self._price_offered)

    def set_filters(self, filters: FilterSettings) -> None:
        """Show these settings and report them like a change by the user."""
        self._show(filters)
        self._changed(filters)

    def reset(self) -> None:
        """Back to the defaults, with a toast that undoes it."""
        before = self._filters
        self.set_filters(replace(DEFAULTS, min_score=before.min_score))
        if self._undo_toast is not None:
            self._undo_toast.dismiss()
        self._undo_toast = Adw.Toast(title="Filters reset", button_label="Undo")
        self._undo_toast.connect("button-clicked", lambda _: self.set_filters(before))
        self.toasts.add_toast(self._undo_toast)

    def _show(self, filters: FilterSettings) -> None:
        self._updating = True
        # A value between the steps (an edited file) becomes the step shown,
        # so that what the page shows is what applies.
        rating = _nearest(RATING_STEPS, filters.min_rating)
        count = _nearest(COUNT_STEPS, filters.min_count or 0)
        filters = replace(filters, min_rating=RATING_STEPS[rating], min_count=COUNT_STEPS[count] or None)
        self._filters = filters
        self.rating.set_value(rating)
        self.count.set_selected(count)
        self.open_now.set_active(filters.open_now)
        self.prices.set_levels(filters.prices)
        self.hide_hints.set_active(filters.hide_hints)
        self._sorts = offered_sort_orders(self._origin_known)
        self.sort.set_model(Gtk.StringList.new([SORT_NAMES[s] for s in self._sorts]))
        shown = effective(filters, self._origin_known).sort
        self.sort.set_selected(self._sorts.index(shown))
        self._updating = False
        self._label()

    def _label(self) -> None:
        text = rating_text(self._filters.min_rating)
        self.rating_value.set_label(text)
        self.rating.update_property([Gtk.AccessibleProperty.VALUE_TEXT], [text])
        # A distance sort that waits for the own position, or a hidden
        # filter, is not shown, so not counted.
        self.reset_button.set_sensitive(changed_count(self.applied()) > 0)

    def _from_widgets(self) -> FilterSettings:
        sort = self._sorts[self.sort.get_selected()]
        if sort is effective(self._filters, self._origin_known).sort:
            # Untouched: a stored distance sort waits for the own position.
            sort = self._filters.sort
        count = COUNT_STEPS[self.count.get_selected()]
        return replace(
            self._filters,
            min_rating=RATING_STEPS[round(self.rating.get_value())],
            min_count=count or None,
            sort=sort,
            open_now=self.open_now.get_active(),
            prices=self.prices.levels,
            hide_hints=self.hide_hints.get_active(),
        )

    def _changed(self, filters: FilterSettings) -> None:
        self._filters = filters
        self._label()
        if self.on_change is not None:
            self.on_change(filters)

    def _on_change(self, *_args) -> None:
        if self._updating:
            return
        filters = self._from_widgets()
        if filters != self._filters:
            self._changed(filters)

    def _on_rating(self, _scale) -> None:
        self._on_change()

    def _on_category(self, *_args) -> None:
        if not self._updating and self.on_category is not None:
            self.on_category(self.selected_category())
