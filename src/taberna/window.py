"""The main window: one AdwNavigationView with the main page, a map that fills it.

The header bar opens **Search Places** (a place by name). The bottom bar
holds the search: a category, **Search Here** for the visible area, the
result list and **My Location**. A banner asks for a
provider or a key the search still needs, once the keyring has answered
(a locked keyring waits for its unlock prompt).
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
from taberna.ui import search_errors
from taberna.ui.key_request import ready, request_text
from taberna.ui.results import CATEGORY_NAMES

MENU = (
    ("_Preferences", "app.preferences"),
    ("_Report a Problem…", "app.report-problem"),
    (f"_About {NAME}", "app.about"),
)
CATEGORIES = tuple(CATEGORY_NAMES)
SEARCH_LABEL = "Search Here"
STOP_LABEL = "Stop Searching"
SEARCH_TOOLTIP = "Search the visible area"
ZOOM_IN_TEXT = "Zoom in to search"


def main_menu() -> Gio.Menu:
    menu = Gio.Menu()
    for label, action in MENU:
        menu.append(label, action)
    return menu


class MainPage(Adw.NavigationPage):
    """The map under the header bar and above the bottom bar; a banner says when tiles do not load."""

    def __init__(self, map_view: MapView | None = None, location_source=locate.portal_location) -> None:
        super().__init__(title=NAME, tag="main")
        self.map_view = map_view or MapView()
        self.toasts = Adw.ToastOverlay(child=self.map_view)
        self._error_toast = None
        # Set by the window: on_search(box, category), on_cancel_search() and on_show_results().
        self.on_search: Callable[[BoundingBox, str], None] | None = None
        self.on_cancel_search: Callable[[], None] | None = None
        self.on_show_results: Callable[[], None] | None = None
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
        self.category = Gtk.DropDown.new_from_strings([CATEGORY_NAMES[c] for c in CATEGORIES])
        self.category.set_tooltip_text("Category")
        self.category.update_property([Gtk.AccessibleProperty.LABEL], ["Category"])
        self.bottom_bar.pack_start(self.category)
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
        self.results_button = Gtk.Button(
            icon_name="view-list-bullet-symbolic",
            css_classes=["flat"],
            width_request=44,
            height_request=44,
            tooltip_text="Results",
            sensitive=False,
        )
        self.results_button.update_property([Gtk.AccessibleProperty.LABEL], ["Results"])
        self.results_button.connect("clicked", lambda _: self.on_show_results and self.on_show_results())
        self.bottom_bar.pack_end(self.results_button)

        view = Adw.ToolbarView(content=self.toasts)
        view.add_top_bar(header)
        view.add_top_bar(self.banner)
        view.add_top_bar(self.key_banner)
        view.add_bottom_bar(self.bottom_bar)
        self.set_child(view)

    def selected_category(self) -> str:
        return CATEGORIES[self.category.get_selected()]

    def select_category(self, category: str | None) -> None:
        if category in CATEGORIES:
            self.category.set_selected(CATEGORIES.index(category))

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
            self.on_search(self.map_view.visible_box(), self.selected_category())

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


class Window(Adw.ApplicationWindow):
    def __init__(self, app: Adw.Application) -> None:
        # Imported here: search pulls in Gio workers the shell tests do not need.
        from taberna.places import nominatim
        from taberna.places.search import Search
        from taberna.ui.place_search import PlaceSearchPage
        from taberna.ui.results import ResultsPage

        super().__init__(application=app, title=NAME)
        self.app = app
        self.set_default_size(360, 720)
        self.set_size_request(360, 294)
        self.navigation = Adw.NavigationView()
        self.main_page = MainPage()
        self.navigation.add(self.main_page)
        self.set_content(self.navigation)
        self.results = ResultsPage(self.open_place)
        self.search = Search(app.store, self._on_result)
        self.place_search = PlaceSearchPage(
            nominatim.Geocoder(),
            lambda: nominatim.server_url(app.store.load().place_search_server),
            self.main_page.map_view.visible_box,
            self.go_to_place,
        )
        action = Gio.SimpleAction.new("search-places", None)
        action.connect("activate", lambda *_: self.show_page(self.place_search))
        self.add_action(action)
        self._found = 0
        self.main_page.on_search = self.run_search
        self.main_page.on_cancel_search = self.cancel_search
        self.main_page.on_show_results = self.show_results
        self.main_page.map_view.pins.on_activate = self.open_place
        self.main_page.select_category(app.store.load().category)
        app.keys.connect(self.refresh)
        self.refresh()

    def enabled(self) -> list[Provider]:
        ids = self.app.store.load().providers
        return [p for p in self.app.providers if p.id in ids]

    def refresh(self) -> None:
        """After the providers or a key changed: ask for what is missing."""
        enabled = self.enabled()
        self.main_page.show_key_request(enabled, self.app.keys)
        for provider in enabled:
            if provider.requires_key and not self.app.keys.known(provider.id):
                self.app.keys.load(provider.id)

    def run_search(self, box: BoundingBox, category: str) -> None:
        self.app.store.set_category(category)
        providers = [p for p in self.enabled() if ready(p, self.app.keys)]
        if not providers:
            self.main_page.show_toast(request_text(self.enabled(), self.app.keys) or "No provider is ready")
            return
        if not self.main_page.map_view.can_search():
            # Checked after the providers, so zooming in is not asked in vain.
            # Nothing is asked or counted; the places of the last search stay.
            self.main_page.show_toast(ZOOM_IN_TEXT)
            return
        self._found = 0
        self.main_page.map_view.pins.clear()
        self.results.clear()
        self.main_page.results_button.set_sensitive(False)
        self.main_page.set_searching(True)
        self.search.run(providers, box, category)
        if self.search.pending == 0:
            self.main_page.set_searching(False)

    def cancel_search(self) -> None:
        """Stop waiting for the providers; places that already arrived stay."""
        self.search.cancel()
        self.main_page.set_searching(False)

    def _on_result(self, provider: Provider, places, error) -> None:
        # Answers that came without a call (allowance, category) arrive
        # while the run is still starting; the button waits for the calls.
        if self.search.pending == 0 and not self.search.starting:
            self.main_page.set_searching(False)
        if error is not None:
            text = search_errors.describe(provider, error, self.app.keys.get(provider.id))
            if search_errors.needs_preferences(error):
                self.main_page.show_key_problem(text)
            else:
                self.main_page.show_toast(text)
            return
        self.main_page.map_view.pins.show(provider.id, places)
        self.results.show(provider, places)
        self._found += len(places)
        self.main_page.results_button.set_sensitive(self._found > 0)
        self.main_page.results_button.set_tooltip_text(f"Results ({self._found})")
        if not places:
            self.main_page.show_toast(f"{provider.name} found no places here")

    def go_to_place(self, place) -> None:
        self.navigation.pop_to_page(self.main_page)
        self.main_page.map_view.show_area(place.latitude, place.longitude, place.area, place.settlement)

    def show_results(self) -> None:
        self.show_page(self.results)

    def show_page(self, page: Adw.NavigationPage) -> None:
        if self.navigation.get_visible_page() is not page:
            self.navigation.push(page)

    def open_place(self, place) -> None:
        from taberna.ui.place_page import PlacePage

        provider = next((p for p in self.app.providers if p.name == place.provider), None)
        attribution = provider.attribution if provider is not None else place.provider
        self.navigation.push(PlacePage(place, attribution))
