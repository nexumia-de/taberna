"""The Adw.Application: style sheet, app actions and the main window."""

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, Gtk  # noqa: E402

from phosh_toolkit import feedback, http, style, whats_new  # noqa: E402
from taberna import APP_ID, NAME, REPO, USER_AGENT, VERSION_LABEL  # noqa: E402
from taberna.places.registry import available_providers  # noqa: E402
from taberna.store.favourites import Favourites  # noqa: E402
from taberna.store.keys import ProviderKeys  # noqa: E402
from taberna.store.settings import Store  # noqa: E402
from taberna.ui import about, preferences  # noqa: E402
from taberna.window import Window  # noqa: E402

STYLE = "/app/share/de.nexumia.Taberna/style.css"


class Application(Adw.Application):
    def __init__(self) -> None:
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        self.store = Store()
        # The providers read keys through self.keys, made right after them.
        self.providers = available_providers(lambda provider_id: self.keys.get(provider_id))
        self.keys = ProviderKeys(providers=self.providers)

    def do_startup(self) -> None:
        Adw.Application.do_startup(self)
        # Only in the primary instance: a second launch just activates it,
        # and must not read (or move aside) the favourites file.
        self.favourites = Favourites()
        self._add_actions()
        self._apply_style()
        if not Gio.File.new_for_path(STYLE).query_exists():
            return
        provider = Gtk.CssProvider()
        provider.load_from_path(STYLE)
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

    def do_activate(self) -> None:
        window = self.props.active_window or Window(self)
        window.present()
        self.whats_new.announce(window.main_page.toasts.add_toast)

    def _apply_style(self) -> None:
        style.apply(self.store.load().style)

    def _add_actions(self) -> None:
        for name, handler in (
            ("preferences", self._on_preferences),
            ("about", self._on_about),
            ("filters", self._on_filters),
            ("favourites", self._on_favourites),
        ):
            action = Gio.SimpleAction.new(name, None)
            action.connect("activate", handler)
            self.add_action(action)
        self.set_accels_for_action("app.preferences", ["<Control>comma"])
        self.set_accels_for_action("win.search-places", ["<Control>f"])
        # The token is kept in the keyring (phosh-toolkit docs/feedback.md).
        feedback.install(
            self, repo=REPO, app_name=NAME, version=VERSION_LABEL, client=http.Client(USER_AGENT)
        )
        self.whats_new = whats_new.install(self, source=about.SOURCE_METAINFO)

    def _on_preferences(self, *_) -> None:
        dialog = preferences.present(
            self.props.active_window, self.store, self.providers, self.keys, self._apply_trust
        )
        window = self.props.active_window
        if window is not None and hasattr(window, "refresh"):
            # A provider switched on or off changes what the window asks for.
            dialog.connect("closed", lambda *_: window.refresh())

    def _apply_trust(self, trust) -> None:
        # Every window re-scores its results at once, without a new search.
        for window in self.get_windows():
            if hasattr(window, "apply_trust"):
                window.apply_trust(trust)

    def _on_filters(self, *_) -> None:
        # The Filters page of the active window, also over D-Bus (release.toml's shot).
        window = self.props.active_window
        if window is not None:
            window.activate_action("win.filters", None)

    def _on_favourites(self, *_) -> None:
        window = self.props.active_window
        if window is not None:
            window.activate_action("win.favourites", None)

    def _on_about(self, *_) -> None:
        about.present(self.props.active_window)
