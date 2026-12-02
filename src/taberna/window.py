"""The main window: one AdwNavigationView with the main page.

The content is a placeholder until the map arrives (issue #11).
"""

from gi.repository import Adw, Gio, Gtk

from taberna import NAME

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


def main_page() -> Adw.NavigationPage:
    status = Adw.StatusPage(
        icon_name="find-location-symbolic",
        title=NAME,
        description="Nothing here yet: the map and the filters come in the first milestone.",
    )
    view = Adw.ToolbarView(content=status)
    header = Adw.HeaderBar()
    button = Gtk.MenuButton(
        icon_name="open-menu-symbolic",
        menu_model=main_menu(),
        primary=True,
        tooltip_text="Main Menu",
    )
    button.update_property([Gtk.AccessibleProperty.LABEL], ["Main Menu"])
    header.pack_end(button)
    view.add_top_bar(header)
    return Adw.NavigationPage(title=NAME, child=view, tag="main")


class Window(Adw.ApplicationWindow):
    def __init__(self, app: Adw.Application) -> None:
        super().__init__(application=app, title=NAME)
        self.set_default_size(360, 720)
        self.set_size_request(360, 294)
        self.navigation = Adw.NavigationView()
        self.navigation.add(main_page())
        self.set_content(self.navigation)
