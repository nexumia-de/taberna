"""Search Places: a pushed page that finds a place by name; choosing one moves the map.

Nominatim's usage policy forbids searching while typing, so the search
runs on Enter only. The answer carries the OpenStreetMap attribution.
"""

from collections.abc import Callable

from gi.repository import Adw, Gio, GLib, Gtk
from phosh_toolkit import tasks, widgets

from taberna.places import nominatim
from taberna.places.nominatim import FoundPlace
from taberna.places.place import BoundingBox

TITLE = "Search Places"


class PlaceSearchPage(Adw.NavigationPage):
    """`server()` gives the Nominatim server, `near()` the visible map area
    (results there come first) and `on_choose(place)` moves the map."""

    def __init__(
        self,
        geocoder: nominatim.Geocoder,
        server: Callable[[], str],
        near: Callable[[], BoundingBox | None],
        on_choose: Callable[[FoundPlace], None],
    ) -> None:
        super().__init__(title=TITLE, tag="place-search")
        self.geocoder = geocoder
        self._server = server
        self._near = near
        self._on_choose = on_choose
        self._cancellable: Gio.Cancellable | None = None
        self.places: list[FoundPlace] = []

        self.entry = Gtk.SearchEntry(placeholder_text="Town, street or place", hexpand=True)
        self.entry.update_property([Gtk.AccessibleProperty.LABEL], [TITLE])
        self.entry.connect("activate", lambda _entry: self.search(self.entry.get_text()))
        header = Adw.HeaderBar(title_widget=Adw.Clamp(child=self.entry, maximum_size=480))

        self.stack = Gtk.Stack()
        self.stack.add_named(
            Adw.StatusPage(
                icon_name="system-search-symbolic",
                title="Search for a Place",
                description="Type a name and press Enter",
            ),
            "hint",
        )
        self.stack.add_named(widgets.loading_page(), "searching")
        self.stack.add_named(
            Adw.StatusPage(
                icon_name="edit-find-symbolic",
                title="No Places Found",
                description="Check the spelling or try a larger place",
            ),
            "empty",
        )
        self.error_page = Adw.StatusPage(icon_name="network-error-symbolic", title="Search Failed")
        self.stack.add_named(self.error_page, "error")

        self.list = Gtk.ListBox(css_classes=["boxed-list"], selection_mode=Gtk.SelectionMode.NONE)
        self.list.connect("row-activated", lambda _list, row: self._on_choose(self.places[row.get_index()]))
        self.attribution = Gtk.Label(
            label=f'<a href="{nominatim.ATTRIBUTION_URI}">'
            f"{GLib.markup_escape_text(nominatim.ATTRIBUTION)}</a>",
            use_markup=True,
            halign=Gtk.Align.END,
            css_classes=["caption", "dim-label"],
        )
        box = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=12,
            margin_top=12,
            margin_bottom=12,
            margin_start=12,
            margin_end=12,
        )
        box.append(self.list)
        box.append(self.attribution)
        self.stack.add_named(
            Gtk.ScrolledWindow(
                child=Adw.Clamp(child=box), hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True
            ),
            "results",
        )

        view = Adw.ToolbarView(content=self.stack)
        view.add_top_bar(header)
        self.set_child(view)
        # Typing is this page's only job: the entry takes the focus
        # (phosh-toolkit docs/adaptive-libadwaita.md, rule 11).
        self.connect("shown", lambda _page: self.entry.grab_focus())
        self.connect("hidden", lambda _page: self.cancel())

    @property
    def state(self) -> str:
        return self.stack.get_visible_child_name()

    def search(self, query: str) -> None:
        if not query.strip():
            return
        self.cancel()
        cancellable = self._cancellable = Gio.Cancellable()
        url = nominatim.search_url(
            self._server(), query, self._near(), nominatim.language(GLib.get_language_names())
        )
        self.stack.set_visible_child_name("searching")
        tasks.run(
            self.geocoder.search,
            lambda places, error: self._done(cancellable, places, error),
            url,
            cancellable,
        )

    def cancel(self) -> None:
        if self._cancellable is not None:
            self._cancellable.cancel()
            self._cancellable = None
            if self.state == "searching":
                self.stack.set_visible_child_name("hint")

    def _done(self, cancellable: Gio.Cancellable, places, error) -> None:
        if cancellable is not self._cancellable:
            return
        self._cancellable = None
        if isinstance(error, nominatim.Cancelled):
            return
        if error is not None:
            if not isinstance(error, nominatim.PlaceSearchError):
                error = nominatim.PlaceSearchError("The place search gave an answer the app cannot read")
            self.error_page.set_description(str(error))
            self.stack.set_visible_child_name("error")
            return
        self.show(places)

    def show(self, places: list[FoundPlace]) -> None:
        self.places = list(places)
        self.list.remove_all()
        for place in self.places:
            row = Adw.ActionRow(
                title=GLib.markup_escape_text(place.name),
                subtitle=GLib.markup_escape_text(place.detail),
                activatable=True,
            )
            row.add_suffix(Gtk.Image(icon_name="go-next-symbolic"))
            self.list.append(row)
        self.stack.set_visible_child_name("results" if self.places else "empty")
