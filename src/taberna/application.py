"""The Adw.Application: style sheet and the main window.

Placeholder until milestone M1 (docs/roadmap.md) adds the map.
"""

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, Gtk  # noqa: E402

from taberna import APP_ID  # noqa: E402

STYLE = "/app/share/de.nexumia.Taberna/style.css"


class Application(Adw.Application):
    def __init__(self) -> None:
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.DEFAULT_FLAGS)

    def do_startup(self) -> None:
        Adw.Application.do_startup(self)
        if not Gio.File.new_for_path(STYLE).query_exists():
            return
        provider = Gtk.CssProvider()
        provider.load_from_path(STYLE)
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

    def do_activate(self) -> None:
        window = self.props.active_window or self._new_window()
        window.present()

    def _new_window(self) -> Adw.ApplicationWindow:
        page = Adw.StatusPage(
            icon_name="find-location-symbolic",
            title="Good Places",
            description="Nothing here yet: the map and the filters come in the first milestone.",
        )
        view = Adw.ToolbarView(content=page)
        view.add_top_bar(Adw.HeaderBar())
        window = Adw.ApplicationWindow(application=self, title="Good Places", content=view)
        window.set_default_size(360, 720)
        window.set_size_request(360, 294)
        return window
