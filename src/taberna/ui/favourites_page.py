"""The Favourites page from the main menu: every favourite sorted by name
(`ui/favourite_places.py` says what each can show); a row opens the
place page. An empty list is a status page that says how to add one; a
banner asks for a missing key, and each row without details says why.
"""

from collections.abc import Callable

from gi.repository import Adw, GLib, Gtk

from taberna.places.place import Place
from taberna.ui.favourite_places import FavouritePlaces, Shown
from taberna.ui.key_request import needs_key
from taberna.ui.result_row import category_name, rating_text

TITLE = "Favourites"
EMPTY_TITLE = "No Favourites"
EMPTY_TEXT = "Open a place and tap its star to keep it here"


def subtitle(shown: Shown) -> str:
    """"★ 4.6 · 312 ratings · Café", or why the details are missing."""
    if shown.note is not None:
        return shown.note
    place = shown.place
    if not shown.complete or place is None:
        return ""
    parts = [rating_text(place)]
    if place.category:
        parts.append(category_name(place.category))
    return " · ".join(parts)


def key_banner_text(shown: list[Shown], keys) -> str | None:
    """"Add your own Google key to see the details", None when no key is missing."""
    missing = [s.provider.name for s in shown if s.provider is not None and needs_key(s.provider, keys)]
    missing = list(dict.fromkeys(missing))
    if not missing:
        return None
    return f"Add your own {' and '.join(missing)} key to see all details"


class FavouritesPage(Adw.NavigationPage):
    """`on_open(place, provider_id)` opens a row's place."""

    def __init__(self, places: FavouritePlaces, on_open: Callable[[Place, str], None]) -> None:
        super().__init__(title=TITLE, tag="favourites")
        self.places = places
        self.on_open = on_open
        self.rows: list[Adw.ActionRow] = []
        self._shown: list[Shown] = []
        self.empty = Adw.StatusPage(icon_name="starred-symbolic", title=EMPTY_TITLE, description=EMPTY_TEXT)
        self.group = Adw.PreferencesGroup()
        self.list_page = Adw.PreferencesPage()
        self.list_page.add(self.group)
        self.stack = Gtk.Stack()
        self.stack.add_named(self.empty, "empty")
        self.stack.add_named(self.list_page, "list")
        self.toasts = Adw.ToastOverlay(child=self.stack)
        self.banner = Adw.Banner(button_label="Open Preferences", action_name="app.preferences")
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        content.append(self.banner)
        self.toasts.set_vexpand(True)
        content.append(self.toasts)
        view = Adw.ToolbarView(content=content)
        view.add_top_bar(Adw.HeaderBar())
        self.set_child(view)
        self.connect("showing", lambda _page: self.places.fetch_missing())
        self.refresh()

    @property
    def state(self) -> str:
        return self.stack.get_visible_child_name()

    def refresh(self) -> None:
        """Show the favourites again, after a change or when details arrived."""
        self._shown = self.places.shown()
        for row in self.rows:
            self.group.remove(row)
        self.rows = [self._row(shown) for shown in self._shown]
        for row in self.rows:
            self.group.add(row)
        # The provider's terms: its attribution wherever its data is shown.
        attributions = dict.fromkeys(s.provider.attribution for s in self._shown if s.complete and s.provider)
        self.group.set_description(GLib.markup_escape_text(" · ".join(attributions)) or None)
        banner = key_banner_text(self._shown, self.places.keys)
        self.banner.set_title(banner or "")
        self.banner.set_revealed(banner is not None)
        self.stack.set_visible_child_name("list" if self._shown else "empty")

    def _row(self, shown: Shown) -> Adw.ActionRow:
        row = Adw.ActionRow(
            title=GLib.markup_escape_text(shown.title),
            subtitle=GLib.markup_escape_text(subtitle(shown)),
            activatable=True,
        )
        row.add_prefix(Gtk.Image(icon_name="starred-symbolic", accessible_role=Gtk.AccessibleRole.PRESENTATION))
        row.add_suffix(Gtk.Image(icon_name="go-next-symbolic", accessible_role=Gtk.AccessibleRole.PRESENTATION))
        row.connect("activated", lambda _row, s=shown: self.open(s))
        return row

    def open(self, shown: Shown) -> None:
        """The place page, with what is known; without a position, ask again."""
        if shown.place is not None:
            self.on_open(shown.place, shown.entry.provider)
            return
        if not self.places.fetch_missing():
            self.toasts.add_toast(Adw.Toast(title=shown.note or "Details not available", use_markup=False))
