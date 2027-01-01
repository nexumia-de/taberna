"""The Favourites page from the main menu: every favourite sorted by name
(`ui/favourite_places.py` says what each can show); a row opens the
place page. One without a position has no page to open: its row offers
to remove it, with Undo. An empty list is a status page that says how to add one; a
banner asks for a missing key, and each row without details says why.
"""

from collections.abc import Callable

from gi.repository import Adw, GLib, Gtk
from phosh_toolkit.widgets import weakly

from taberna.places.place import Place
from taberna.store.favourites import Favourite
from taberna.ui.favourite_button import REMOVE_TEXT, REMOVED_TEXT, SAVE_FAILED_TEXT
from taberna.ui.favourite_places import FAILED_TEXT, LOADING_TEXT, FavouritePlaces, Shown, key_missing_text
from taberna.ui.provider_links import provider_link
from taberna.ui.result_row import category_name, rating_text

TITLE = "Favourites"
EMPTY_TITLE = "No Favourites"
EMPTY_TEXT = "Open a place and tap its star to keep it here"


def subtitle(shown: Shown) -> str:
    """"★ 4.6 · 312 ratings · Café" and the providers' attribution below,
    or why the details are missing."""
    if shown.note is not None:
        return shown.note
    place = shown.place
    if not shown.complete or place is None:
        return ""
    parts = [rating_text(place)]
    if place.category:
        parts.append(category_name(place.category))
    lines = [" · ".join(parts)]
    if shown.attributions:
        # The providers' terms: their attribution on every row that shows their data.
        lines.append(" · ".join(dict.fromkeys(shown.attributions)))
    return "\n".join(lines)


def key_banner_text(shown: list[Shown]) -> str | None:
    """"Add your own Google key to see all details", None when no row lacks one."""
    missing = [s.provider.name for s in shown if s.provider is not None and s.note == key_missing_text(s.provider)]
    missing = list(dict.fromkeys(missing))
    if not missing:
        return None
    return f"Add your own {' and '.join(missing)} key to see all details"


class FavouriteRow(Adw.ActionRow):
    """One favourite; `on_open(shown)` is called when it is tapped,
    `on_remove(shown)` by the button of a row that has no page to open."""

    def __init__(
        self, shown: Shown, on_open: Callable[[Shown], None], on_remove: Callable[[Shown], None]
    ) -> None:
        super().__init__(activatable=True)
        self.shown = shown
        self.link: Gtk.Widget | None = None
        self.add_prefix(Gtk.Image(icon_name="starred-symbolic", accessible_role=Gtk.AccessibleRole.PRESENTATION))
        self._arrow = Gtk.Image(icon_name="go-next-symbolic", accessible_role=Gtk.AccessibleRole.PRESENTATION)
        self.add_suffix(self._arrow)
        self.remove_button = Gtk.Button(
            icon_name="user-trash-symbolic",
            css_classes=["flat"],
            valign=Gtk.Align.CENTER,
            width_request=44,
            height_request=44,
            tooltip_text=REMOVE_TEXT,
        )
        self.remove_button.update_property([Gtk.AccessibleProperty.LABEL], [REMOVE_TEXT])
        self._on_remove = on_remove
        # Weakly, or a removed row would hold itself.
        self.remove_button.connect("clicked", weakly(self._on_remove_clicked))
        self.add_suffix(self.remove_button)
        self.connect("activated", lambda _row: on_open(self.shown))
        self.update(shown)

    def _on_remove_clicked(self, _button: Gtk.Button) -> None:
        self._on_remove(self.shown)

    def update(self, shown: Shown) -> None:
        """New facts of the same favourite."""
        link = provider_link(shown.place) if shown.place is not None else None
        if self.link is not None and (link is None or self.link.urls != link.urls):
            self.remove(self.link)
            self.link = None
        if self.link is None and link is not None:
            self.link = link
            # Before the arrow, as in the result list.
            self.remove(self._arrow)
            self.add_suffix(self.link)
            self.add_suffix(self._arrow)
        self.shown = shown
        self._arrow.set_visible(shown.place is not None)
        self.remove_button.set_visible(shown.place is None and shown.note != LOADING_TEXT)
        self.set_title(GLib.markup_escape_text(shown.title))
        self.set_subtitle(GLib.markup_escape_text(subtitle(shown)))


class FavouritesPage(Adw.NavigationPage):
    """`on_open(place, provider_id)` opens a row's place."""

    def __init__(self, places: FavouritePlaces, on_open: Callable[[Place, str], None]) -> None:
        super().__init__(title=TITLE, tag="favourites")
        self.places = places
        self.on_open = on_open
        self.rows: list[FavouriteRow] = []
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
        """Show the favourites again, after a change or when details arrived.
        A favourite keeps its row, so that a tap or the focus on it is not
        lost while details arrive one by one."""
        shown = self.places.shown()
        keys = [s.entry.key for s in shown]
        if keys != [row.shown.entry.key for row in self.rows]:
            old = {row.shown.entry.key: row for row in self.rows}
            for row in self.rows:
                self.group.remove(row)
            self.rows = [old.get(s.entry.key) or FavouriteRow(s, self.open, self.remove_favourite) for s in shown]
            for row in self.rows:
                self.group.add(row)
        for row, s in zip(self.rows, shown, strict=True):
            row.update(s)
        banner = key_banner_text(shown)
        self.banner.set_title(banner or "")
        self.banner.set_revealed(banner is not None)
        self.stack.set_visible_child_name("list" if shown else "empty")

    def open(self, shown: Shown) -> None:
        """The place page, with what is known; without a position, ask again."""
        if shown.place is not None:
            self.on_open(shown.place, shown.provider_id)
            return
        self.places.forget_failures()
        if not self.places.fetch_missing():
            # Why it was not asked; shown anew, as the failures were forgotten.
            self.refresh()
            note = next((s.note for s in self.places.shown() if s.entry.key == shown.entry.key), None)
            self.toasts.add_toast(Adw.Toast(title=note or FAILED_TEXT, use_markup=False))

    def remove_favourite(self, shown: Shown) -> None:
        """At once, with Undo, like the star on the place page."""
        try:
            removed = self.places.favourites.remove(*shown.entry.key)
        except OSError:
            self.toasts.add_toast(Adw.Toast(title=SAVE_FAILED_TEXT))
            return
        if removed is not None:
            toast = Adw.Toast(title=REMOVED_TEXT, button_label="Undo")
            toast.connect("button-clicked", lambda _toast: self._undo(removed))
            self.toasts.add_toast(toast)

    def _undo(self, removed: Favourite) -> None:
        try:
            self.places.favourites.restore(removed)
        except OSError:
            self.toasts.add_toast(Adw.Toast(title=SAVE_FAILED_TEXT))
