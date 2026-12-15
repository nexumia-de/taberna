"""The main window: one AdwNavigationView with the main page, a map that fills it.

Without the key a provider needs, a banner asks for it, once the keyring
has answered (a locked keyring waits for its unlock prompt).
"""

from gi.repository import Adw, Gio, Gtk

from taberna import NAME
from taberna.map import locate
from taberna.map.view import MapView
from taberna.places.provider import Provider
from taberna.store.keys import ProviderKeys

MENU = (
    ("_Preferences", "app.preferences"),
    ("_Report a Problem…", "app.report-problem"),
    (f"_About {NAME}", "app.about"),
)


def main_menu() -> Gio.Menu:
    menu = Gio.Menu()
    for label, action in MENU:
        menu.append(label, action)
    return menu


def needs_key(provider: Provider | None, keys: ProviderKeys) -> bool:
    """Only once the key is known: the window never waits for the keyring."""
    return (
        provider is not None
        and provider.requires_key
        and keys.known(provider.id)
        and keys.get(provider.id) is None
    )


class MainPage(Adw.NavigationPage):
    """The map under the header bar and above the bottom bar; a banner says when tiles do not load."""

    def __init__(self, map_view: MapView | None = None, location_source=locate.portal_location) -> None:
        super().__init__(title=NAME, tag="main")
        self.map_view = map_view or MapView()
        self.toasts = Adw.ToastOverlay(child=self.map_view)
        self._error_toast = None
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
        # The bar the filter button of issue #17 joins.
        self.bottom_bar = Gtk.ActionBar()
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

    def show_key_request(self, provider: Provider | None, keys: ProviderKeys) -> None:
        missing = needs_key(provider, keys)
        if missing:
            self.key_banner.set_title(f"Add your own {provider.name} key to look up ratings.")
        self.key_banner.set_revealed(missing)

    def _show_error(self, message: str) -> None:
        # A title is cut to one line; the reason of a refusal can be longer than the phone is wide.
        label = Gtk.Label(label=message, wrap=True, max_width_chars=32, xalign=0)
        if self._error_toast is not None:
            # Taps in a row replace the toast instead of queueing the same reason.
            self._error_toast.dismiss()
        self._error_toast = Adw.Toast(custom_title=label)
        self.toasts.add_toast(self._error_toast)

    def _on_tile_result(self, _view, ok: bool) -> None:
        self.banner.set_revealed(not ok)

    def _on_retry(self, _banner) -> None:
        # Hidden until a tile fails again: cached tiles are not reported.
        self.banner.set_revealed(False)
        self.map_view.set_source()


class Window(Adw.ApplicationWindow):
    def __init__(self, app: Adw.Application) -> None:
        super().__init__(application=app, title=NAME)
        self.set_default_size(360, 720)
        self.set_size_request(360, 294)
        self.navigation = Adw.NavigationView()
        self.main_page = MainPage()
        self.navigation.add(self.main_page)
        self.set_content(self.navigation)
        app.keys.connect(lambda: self.main_page.show_key_request(app.provider, app.keys))
        self.main_page.show_key_request(app.provider, app.keys)
        if app.provider is not None and app.provider.requires_key:
            app.keys.load(app.provider.id)
