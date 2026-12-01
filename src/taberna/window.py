"""The main window: one AdwNavigationView with the main page, a map that fills it."""

from gi.repository import Adw, Gio, Gtk

from taberna import NAME
from taberna.map.view import MapView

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


class MainPage(Adw.NavigationPage):
    """The map under the header bar; a banner says when tiles do not load."""

    def __init__(self, map_view: MapView | None = None) -> None:
        super().__init__(title=NAME, tag="main")
        self.map_view = map_view or MapView()
        self.map_view.connect("tile-result", self._on_tile_result)
        self.banner = Adw.Banner(
            title="The map cannot load. Check the internet connection.",
            button_label="Retry",
        )
        self.banner.connect("button-clicked", self._on_retry)
        header = Adw.HeaderBar()
        button = Gtk.MenuButton(
            icon_name="open-menu-symbolic",
            menu_model=main_menu(),
            primary=True,
            tooltip_text="Main Menu",
        )
        button.update_property([Gtk.AccessibleProperty.LABEL], ["Main Menu"])
        header.pack_end(button)
        view = Adw.ToolbarView(content=self.map_view)
        view.add_top_bar(header)
        view.add_top_bar(self.banner)
        self.set_child(view)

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
