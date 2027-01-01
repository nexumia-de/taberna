"""The main window: one AdwNavigationView with the main page
(`ui/main_page.py`) at its root; it runs the searches and opens places.

The result list is a bottom sheet over the map, or a sidebar beside it
in a wide window (`ui/result_panel.py`). The Filters page
(`ui/filters.py`) is pushed from the bottom bar; its settings are stored
and hide or sort the list and the pins at once, as does the trust in
few ratings from Preferences (`apply_trust`). The Favourites page
(`ui/favourites_page.py`) comes from the main menu; the favourites also
have their own pins, which the filters do not hide.
"""

from gi.repository import Adw, Gio
from phosh_toolkit import closing

from taberna import NAME
from taberna.places.place import BoundingBox
from taberna.places.provider import NetworkError, Provider
from taberna.rating.bayes import Trust
from taberna.rating.filters import FilterSettings, SortOrder
from taberna.ui import result_panel, search_errors
from taberna.ui.favourite_places import FavouritePlaces
from taberna.ui.favourites_page import FavouritesPage
from taberna.ui.filters import FilterPage, effective
from taberna.ui.key_request import ready, request_text
from taberna.ui.main_page import MainPage
from taberna.ui.osm_details import OsmLookup
from taberna.ui.result_groups import names_text

ZOOM_IN_TEXT = "Zoom in to search"
FAVOURITES_UNREADABLE_TEXT = "Could not read Favourites, starting with none"


def found_nothing_text(names: list[str]) -> str:
    """"A found no places here", "A and B …", "A, B and C …": one toast for all."""
    return f"{names_text(names)} found no places here"


class Window(Adw.ApplicationWindow):
    def __init__(self, app: Adw.Application) -> None:
        # Imported here: search pulls in Gio workers the shell tests do not need.
        from taberna.places import nominatim
        from taberna.places.search import Search
        from taberna.ui.place_search import PlaceSearchPage

        super().__init__(application=app, title=NAME)
        self.app = app
        self.set_default_size(360, 720)
        self.set_size_request(360, 294)
        self.navigation = Adw.NavigationView()
        self.main_page = MainPage()
        self.navigation.add(self.main_page)
        self.set_content(self.navigation)
        # Closed pages and dialogs are freed (docs/architecture.md, "Closed pages").
        closing.Closer("taberna").follow(self, self.navigation)
        wide = Adw.Breakpoint.new(Adw.BreakpointCondition.parse(result_panel.WIDE))
        wide.add_setter(self.main_page.panel.view, "layout-name", result_panel.SIDEBAR)
        self.add_breakpoint(wide)
        self.results = self.main_page.results
        self.results.on_select = self.select_place
        self.results.on_activate = self.open_place
        self._found_nothing: list[Provider] = []
        self._error_shown = False
        self.search = Search(app.store, self._on_result)
        self.osm_lookup = OsmLookup(app.store.osm_details)
        # The three pages in closing.keep() are held here and shown again.
        self.place_search = closing.keep(PlaceSearchPage(
            nominatim.Geocoder(),
            lambda: nominatim.server_url(app.store.load().place_search_server),
            self.main_page.map_view.visible_box,
            self.go_to_place,
        ))
        action = Gio.SimpleAction.new("search-places", None)
        action.connect("activate", lambda *_: self.show_page(self.place_search))
        self.add_action(action)
        stored = app.store.load()
        self.filter_page = closing.keep(FilterPage(app.store.filters(), stored.category))
        self.filter_page.on_change = self.apply_filters
        self.filter_page.on_category = app.store.set_category
        action = Gio.SimpleAction.new("filters", None)
        action.connect("activate", lambda *_: self.show_page(self.filter_page))
        self.add_action(action)
        self.main_page.on_search = lambda box: self.run_search(box, self.filter_page.selected_category())
        self.main_page.on_cancel_search = self.cancel_search
        pins = self.main_page.map_view.pins
        pins.provider_ids = {p.name: p.id for p in app.providers}
        pins.on_activate = self.open_place
        pins.connect("selection-changed", lambda _pins, place: self.results.select(place))
        # After the main page's handler, which gives the list the new origin.
        self.main_page.map_view.connect("own-location-moved", lambda _view: self._on_origin())
        self.favourite_places = FavouritePlaces(
            app.favourites,
            app.providers,
            app.keys,
            app.store,
            lambda: app.store.load().providers,
            self.show_favourites,
        )
        self.favourites_page = closing.keep(FavouritesPage(self.favourite_places, self.open_place))
        action = Gio.SimpleAction.new("favourites", None)
        action.connect("activate", lambda *_: self.show_page(self.favourites_page))
        self.add_action(action)
        app.favourites.connect(self.show_favourites)
        self.connect("destroy", lambda _win: app.favourites.disconnect(self.show_favourites))
        self.results.set_trust(app.store.trust())
        self.apply_filters(self.filter_page.filters, store=False)
        app.keys.connect(self.refresh)
        self.refresh()
        if app.favourites.problem is not None:
            # Once, in the first window; the unreadable file was kept aside.
            # Its own toast, which a later error toast does not replace.
            app.favourites.problem = None
            self.main_page.toasts.add_toast(Adw.Toast(title=FAVOURITES_UNREADABLE_TEXT, use_markup=False))

    def apply_filters(self, filters: FilterSettings, store: bool = True) -> None:
        """Hide and sort the list and the pins at once; no provider is asked."""
        if store:
            self.app.store.set_filters(filters)
        # What the page shows: a distance sort waits for the own position,
        # open now and price for a provider that gives them.
        page = self.filter_page
        applied = effective(
            filters, self.main_page.map_view.own_position is not None, page.hours_offered, page.price_offered
        )
        self.main_page.show_filters(applied)
        self.results.set_filters(applied)
        self._sync_pins()

    def apply_trust(self, trust: Trust) -> None:
        """Score the current results again; no provider is asked."""
        ids = list(self.results.groups())
        before = [self.results.shown(i) for i in ids]
        self.results.set_trust(trust)
        # Pins show no score: redraw them only when the order changed.
        if [self.results.shown(i) for i in ids] != before:
            self._sync_pins()
        page = self.navigation.find_page("place")
        if page is not None:
            page.set_ranked(self.results.ranked(page.place))

    def _on_origin(self) -> None:
        # Only the first fix or a distance sort changes what is shown; the
        # main page already gave the list the new distances.
        if not self.filter_page.origin_known or self.filter_page.filters.sort is SortOrder.DISTANCE:
            self.filter_page.set_origin_known(True)
            self.apply_filters(self.filter_page.filters, store=False)

    def _sync_pins(self) -> None:
        """The pins show what the list shows, group by group in its order."""
        pins = self.main_page.map_view.pins
        for group_id, provider_ids in self.results.groups().items():
            pins.show(group_id, self.results.shown(group_id), provider_ids)

    def enabled(self) -> list[Provider]:
        ids = self.app.store.load().providers
        return [p for p in self.app.providers if p.id in ids]

    def refresh(self) -> None:
        """After the providers or a key changed: ask for what is missing,
        and offer open now and price only if a provider gives them."""
        enabled = self.enabled()
        offered = (any(p.offers_open_now for p in enabled), any(p.offers_price for p in enabled))
        if offered != (self.filter_page.hours_offered, self.filter_page.price_offered):
            self.filter_page.set_offered(*offered)
            self.apply_filters(self.filter_page.filters, store=False)
        self.main_page.show_key_request(enabled, self.app.keys)
        for provider in enabled:
            if provider.requires_key and not self.app.keys.known(provider.id):
                self.app.keys.load(provider.id)
        # A key or provider may now give the favourites' details.
        self.favourite_places.forget_failures()
        if self.navigation.get_visible_page() is self.favourites_page:
            self.favourite_places.fetch_missing()
        self.show_favourites()

    def show_favourites(self) -> None:
        """The favourites' pins and page after a change or new details."""
        keys = {entry.key for entry in self.app.favourites.entries()}
        self.main_page.map_view.pins.show_favourites(keys, self.favourite_places.pins())
        # The list names only its own places' providers, and only after a search.
        self.main_page.map_view.set_pin_attribution(self.favourite_places.attributions())
        self.favourites_page.refresh()

    def run_search(self, box: BoundingBox, category: str) -> None:
        self.app.store.set_category(category)
        providers = [p for p in self.enabled() if ready(p, self.app.keys)]
        if not providers:
            text = request_text(self.enabled(), self.app.keys) or "No provider is ready"
            self.main_page.show_toast(text)
            if not self.results.found():
                # The list says it too; places of an earlier search stay, like
                # their pins, also those the filters hide now.
                self.results.begin()
                self.results.fail(text, preferences=True)
                self.results.finish()
            return
        if not self.main_page.map_view.can_search():
            # Checked after the providers, so zooming in is not asked in vain.
            # Nothing is asked or counted; the places of the last search stay.
            self.main_page.show_toast(ZOOM_IN_TEXT)
            return
        self.main_page.map_view.pins.clear()
        self.results.begin()
        self._found_nothing = []
        self._error_shown = False
        self.main_page.set_searching(True)
        self.search.run(providers, box, category)
        if self.search.pending == 0:
            self._search_done()

    def cancel_search(self) -> None:
        """Stop waiting for the providers; places that already arrived stay."""
        self.search.cancel()
        self.main_page.set_searching(False)
        self.results.finish(cancelled=True)

    def _search_done(self) -> None:
        self.main_page.set_searching(False)
        self.results.finish()
        # The map needs the favourites' positions; asked once per run each.
        self.favourite_places.fetch_missing()
        # Without places the list itself says "Nothing Found"; a toast
        # would replace the toast of a failed provider, which matters more.
        if self.results.state == "list" and self._found_nothing and not self._error_shown:
            self.main_page.show_toast(found_nothing_text([p.name for p in self._found_nothing]))

    def _on_result(self, provider: Provider, places, error) -> None:
        if error is not None:
            text = search_errors.describe(provider, error, self.app.keys.get(provider.id))
            preferences = search_errors.needs_preferences(error)
            if preferences:
                self.main_page.show_key_problem(text)
            else:
                self.main_page.show_toast(text)
                self._error_shown = True
            self.results.fail(text, preferences=preferences, offline=isinstance(error, NetworkError))
        else:
            # The list first: the pins then publish a selection kept over the
            # search, and the list marks its row.
            group_id = self.results.show(provider, places)
            self.favourite_places.remember(provider.id, places)
            self.main_page.map_view.pins.show(group_id, self.results.shown(group_id), [provider.id])
            self.show_favourites()
            if not places:
                self._found_nothing.append(provider)
        # Answers that came without a call (allowance, category) arrive
        # while the run is still starting; the button waits for the calls.
        if self.search.pending == 0 and not self.search.starting:
            self._search_done()

    def go_to_place(self, place) -> None:
        self.navigation.pop_to_page(self.main_page)
        self.main_page.map_view.show_area(place.latitude, place.longitude, place.area, place.settlement)

    def select_place(self, place) -> None:
        """A row was chosen: its pin is selected and the map glides to it."""
        self.main_page.map_view.pins.select(place)
        self.main_page.map_view.glide_to(place.position.latitude, place.position.longitude)
        self.main_page.panel.show_map()

    def show_page(self, page: Adw.NavigationPage) -> None:
        if self.navigation.get_visible_page() is not page:
            self.navigation.push(page)

    def open_place(self, place, provider_id: str | None = None) -> None:
        from taberna.ui.place_page import PlacePage

        # The row's place may know more providers than the one given.
        ranked = self.results.ranked(place)
        by_name = {p.name: p for p in self.app.providers}
        first, *rest = ranked.place.sources
        if provider_id is not None and (first.provider, first.id) == (place.provider, place.id):
            provider = next((p for p in self.app.providers if p.id == provider_id), None)
        else:
            provider = by_name.get(first.provider)
        # A provider that does not say what its terms allow to keep: the id only.
        page = PlacePage(
            ranked,
            provider.attribution if provider is not None else first.provider,
            self.app.favourites,
            provider.id if provider is not None else "",
            getattr(provider, "favourite_fields", ()),
            [(by_name[s.provider].id, s.id) for s in rest if s.provider in by_name],
            {p.name: p.attribution for p in self.app.providers},
            # A favourite the search lacks has the time of its own answer.
            self.results.fetched(ranked.place) or self.favourite_places.fetched(ranked.place),
        )
        # Closing the page right after removing a favourite keeps the Undo.
        page.connect("hidden", self._on_place_hidden)
        self.navigation.push(page)
        self.osm_lookup.start(page, getattr(provider, "osm_transport", None))

    def _on_place_hidden(self, page: Adw.NavigationPage) -> None:
        if page.star is not None:
            # To the page below: the main page or Favourites.
            below = getattr(self.navigation.get_visible_page(), "toasts", self.main_page.toasts)
            page.star.hand_over_undo(below.add_toast)
