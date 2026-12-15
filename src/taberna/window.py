"""The main window: one AdwNavigationView with the main page.

The content is a placeholder until the map arrives (issue #11); without
the key a provider needs it asks for the key instead, once the keyring
has answered (a locked keyring waits for its unlock prompt).
"""

from gi.repository import Adw, Gio, Gtk

from taberna import NAME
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


def content(provider: Provider | None, keys: ProviderKeys) -> Adw.StatusPage:
    if needs_key(provider, keys):
        status = Adw.StatusPage(
            icon_name="dialog-password-symbolic",
            title="Add Your Key",
            description=f"{provider.name} needs your own key to look up ratings. "
            "It is kept on this device.",
        )
        button = Gtk.Button(
            label="Open Preferences",
            action_name="app.preferences",
            halign=Gtk.Align.CENTER,
        )
        button.add_css_class("pill")
        button.add_css_class("suggested-action")
        status.set_child(button)
        return status
    return Adw.StatusPage(
        icon_name="find-location-symbolic",
        title=NAME,
        description="Nothing here yet: the map and the filters come in the first milestone.",
    )


def main_page(provider: Provider | None, keys: ProviderKeys) -> Adw.NavigationPage:
    view = Adw.ToolbarView(content=content(provider, keys))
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
        self.main = main_page(app.provider, app.keys)
        self.navigation.add(self.main)
        self.set_content(self.navigation)
        app.keys.connect(lambda: self.main.get_child().set_content(content(app.provider, app.keys)))
        if app.provider is not None and app.provider.requires_key:
            app.keys.load(app.provider.id)
