"""One place: its rating as the provider gives it, the address and a link to the provider."""

from gi.repository import Adw, GLib, Gtk

from taberna.places.place import Place
from taberna.ui.result_row import CATEGORY_NAMES


class PlacePage(Adw.NavigationPage):
    def __init__(self, place: Place, attribution: str) -> None:
        super().__init__(title=place.name, tag="place")
        self.place = place
        page = Adw.PreferencesPage()
        facts = Adw.PreferencesGroup(title=GLib.markup_escape_text(place.name), description=attribution)
        rating = f"★ {place.rating:.1f} of 5" if place.rating is not None else "No rating"
        for title, value in (
            ("Rating", rating),
            ("Ratings", f"{place.count:,}"),
            ("Category", CATEGORY_NAMES.get(place.category, place.category.title())),
            ("Address", place.address or "Unknown"),
        ):
            row = Adw.ActionRow(title=title, subtitle=GLib.markup_escape_text(value), subtitle_selectable=True)
            row.add_css_class("property")
            facts.add(row)
        page.add(facts)
        if place.url:
            links = Adw.PreferencesGroup()
            self.link = Adw.ActionRow(title=link_title(place.provider), activatable=True)
            self.link.add_suffix(Gtk.Image(icon_name="adw-external-link-symbolic"))
            self.link.connect("activated", self._on_link)
            links.add(self.link)
            page.add(links)
        view = Adw.ToolbarView(content=page)
        view.add_top_bar(Adw.HeaderBar())
        self.set_child(view)

    def _on_link(self, row: Adw.ActionRow) -> None:
        Gtk.UriLauncher(uri=self.place.url).launch(row.get_root(), None, None, None)


def link_title(provider_name: str) -> str:
    return "Open in Google Maps" if provider_name == "Google" else f"Open at {provider_name}"
