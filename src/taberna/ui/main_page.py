"""The main page: the map with the result list (`ui/result_panel.py`)
under the header bar and above the bottom bar.

The header bar opens **Search Places** (a place by name). The bottom bar
holds **Filters** (`ui/filters.py`, with the category), **Search Here**
for the visible area and **My Location**. A banner asks for a provider or a key the search still
needs; another says when tiles do not load.
"""

from collections.abc import Callable, Sequence

from gi.repository import Adw, Gio, Gtk
from phosh_toolkit import widgets

from taberna import NAME
from taberna.map import locate
from taberna.map.view import MapView
from taberna.places.place import BoundingBox
from taberna.places.provider import Provider
from taberna.store.keys import ProviderKeys
from taberna.ui.key_request import request_text
from taberna.rating.filters import FilterSettings
from taberna.ui import filters
from taberna.ui.result_panel import ResultPanel
from taberna.ui.results import ResultList

MENU = (
    ("_Favourites", "app.favourites"),
    ("_Preferences", "app.preferences"),
    ("_Report a Problem…", "app.report-problem"),
    ("_What's New", "app.whats-new"),
    (f"_About {NAME}", "app.about"),
)
SEARCH_LABEL = "Search Here"
STOP_LABEL = "Stop Searching"
SEARCH_TOOLTIP = "Search the visible area"


def main_menu() -> Gio.Menu:
    menu = Gio.Menu()
    for label, action in MENU:
        menu.append(label, action)
    return menu


class MainPage(Adw.NavigationPage):
    """The map and the result list under the header bar and above the bottom bar; a banner says when tiles do not load."""

    def __init__(self, map_view: MapView | None = None, location_source=locate.portal_location) -> None:
        super().__init__(title=NAME, tag="main")
        self.map_view = map_view or MapView()
        self.results = ResultList()
        self.panel = ResultPanel(self.map_view, self.results)
        # Over the sheet's bar, so that a toast is not hidden behind it.
        self.toasts = Adw.ToastOverlay(child=self.panel)
        self._error_toast = None
        # Set by the window: on_search(box) and on_cancel_search().
        self.on_search: Callable[[BoundingBox], None] | None = None
        self.on_cancel_search: Callable[[], None] | None = None
        self.map_view.connect("own-location-moved", lambda view: self.results.set_origin(view.own_position))
        self.locator = locate.Locator(self.map_view, self.get_root, self._show_error, location_source)
        self.connect("unrealize", lambda *_: self.locator.stop())
        self.map_view.connect("tile-result", self._on_tile_result)
        self.banner = Adw.Banner(
            title="The map cannot load. Check the internet connection.",
            button_label="Retry",
        )
        self.banner.connect("button-clicked", self._on_retry)
        self.key_banner = Adw.Banner(button_label="Open Preferences", action_name="app.preferences")
        header = Adw.HeaderBar()
        button = Gtk.MenuButton(
            icon_name="open-menu-symbolic",
            menu_model=main_menu(),
            primary=True,
            tooltip_text="Main Menu",
        )
        button.update_property([Gtk.AccessibleProperty.LABEL], ["Main Menu"])
        header.pack_end(button)
        find = Gtk.Button(icon_name="system-search-symbolic", action_name="win.search-places")
        find.set_tooltip_text("Search Places")
        find.update_property([Gtk.AccessibleProperty.LABEL], ["Search Places"])
        header.pack_start(find)

        self.bottom_bar = Gtk.ActionBar()
        self.filter_button = Gtk.Button(
            label=filters.button_label(FilterSettings()),
            action_name="win.filters",
            tooltip_text="Category, rating and sort order",
            height_request=44,
        )
        self.bottom_bar.pack_start(self.filter_button)
        # A spinner replaces the label while a search runs; the stack keeps the width.
        self._search_stack = Gtk.Stack(hhomogeneous=True, vhomogeneous=True)
        self._search_stack.add_named(Gtk.Label(label=SEARCH_LABEL), "label")
        searching = widgets.spinner()
        searching.set_size_request(16, 16)
        searching.set_halign(Gtk.Align.CENTER)
        searching.set_valign(Gtk.Align.CENTER)
        self._search_stack.add_named(searching, "spinner")
        self.search_button = Gtk.Button(child=self._search_stack, css_classes=["suggested-action"])
        self.search_button.update_property([Gtk.AccessibleProperty.LABEL], [SEARCH_LABEL])
        self.search_button.set_tooltip_text(SEARCH_TOOLTIP)
        self.search_button.connect("clicked", self._on_search)
        self.bottom_bar.set_center_widget(self.search_button)
        self.locate_button = Gtk.Button(
            icon_name="find-location-symbolic",
            css_classes=["flat"],
            width_request=44,
            height_request=44,
            tooltip_text="My Location",
        )
        self.locate_button.update_property([Gtk.AccessibleProperty.LABEL], ["My Location"])
        self.locate_button.connect("clicked", lambda _: self.locator.locate())
        self.bottom_bar.pack_end(self.locate_button)

        view = Adw.ToolbarView(content=self.toasts)
        view.add_top_bar(header)
        view.add_top_bar(self.banner)
        view.add_top_bar(self.key_banner)
        view.add_bottom_bar(self.bottom_bar)
        self.set_child(view)

    def show_filters(self, settings: FilterSettings) -> None:
        """The filter button says how many filters differ from the defaults."""
        label = filters.button_label(settings)
        self.filter_button.set_label(label)
        count = filters.changed_count(settings)
        if count:
            self.filter_button.add_css_class("accent")
        else:
            self.filter_button.remove_css_class("accent")
        self.filter_button.update_property(
            [Gtk.AccessibleProperty.LABEL], [f"Filters, {count} changed" if count else "Filters"]
        )

    def show_key_request(self, enabled: Sequence[Provider], keys: ProviderKeys) -> None:
        text = request_text(enabled, keys)
        if text is not None:
            self.key_banner.set_title(text)
        self.key_banner.set_revealed(text is not None)

    def show_key_problem(self, text: str) -> None:
        """A refused key is a lasting problem: the key banner says it and opens the Preferences."""
        self.key_banner.set_title(text)
        self.key_banner.set_revealed(True)

    @property
    def searching(self) -> bool:
        return self._search_stack.get_visible_child_name() == "spinner"

    def set_searching(self, searching: bool) -> None:
        """Show that a search runs: a spinner in Search Here until the providers answered.
        The button stays active (a greyed one looks broken): a tap then stops the search."""
        self._search_stack.set_visible_child_name("spinner" if searching else "label")
        self.search_button.set_tooltip_text(STOP_LABEL if searching else SEARCH_TOOLTIP)
        self.search_button.update_property(
            [Gtk.AccessibleProperty.LABEL], [STOP_LABEL if searching else SEARCH_LABEL]
        )

    def show_toast(self, message: str) -> None:
        self._show_error(message)

    def _on_search(self, _button) -> None:
        if self.searching:
            if self.on_cancel_search is not None:
                self.on_cancel_search()
        elif self.on_search is not None:
            self.on_search(self.map_view.visible_box())

    def _show_error(self, message: str) -> None:
        if self._error_toast is not None:
            # Taps in a row replace the toast instead of queueing the same reason.
            self._error_toast.dismiss()
        self._error_toast = Adw.Toast(title=message, use_markup=False)
        self.toasts.add_toast(self._error_toast)

    def _on_tile_result(self, _view, ok: bool) -> None:
        self.banner.set_revealed(not ok)

    def _on_retry(self, _banner) -> None:
        # Hidden until a tile fails again: cached tiles are not reported.
        self.banner.set_revealed(False)
        self.map_view.set_source()
