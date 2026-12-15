"""The result list: one group per provider, in the provider's own order."""

from collections.abc import Callable

from gi.repository import Adw, GLib, Gtk

from taberna.places.place import Place
from taberna.places.provider import Provider

CATEGORY_NAMES = {
    "restaurant": "Restaurant",
    "cafe": "Café",
    "bar": "Bar",
    "bakery": "Bakery",
    "shop": "Shop",
}


def summary(place: Place) -> str:
    """"★ 4.6 · 1,234 ratings · Café" for a row's subtitle."""
    parts = []
    if place.rating is not None:
        parts.append(f"★ {place.rating:.1f}")
        parts.append(f"{place.count:,} rating" + ("" if place.count == 1 else "s"))
    else:
        parts.append("No rating")
    parts.append(CATEGORY_NAMES.get(place.category, place.category.title()))
    return " · ".join(parts)


class ResultsPage(Adw.NavigationPage):
    """Pushed from the main page; `on_activate(place)` opens a place."""

    def __init__(self, on_activate: Callable[[Place], None]) -> None:
        super().__init__(title="Results", tag="results")
        self._on_activate = on_activate
        self._groups: dict[str, Adw.PreferencesGroup] = {}
        self.page = Adw.PreferencesPage()
        self.empty = Adw.StatusPage(
            icon_name="system-search-symbolic",
            title="No Results Yet",
            description="Move the map to an area and tap Search Here.",
        )
        self.stack = Gtk.Stack()
        self.stack.add_named(self.empty, "empty")
        self.stack.add_named(self.page, "list")
        view = Adw.ToolbarView(content=self.stack)
        view.add_top_bar(Adw.HeaderBar())
        self.set_child(view)

    def show(self, provider: Provider, places: list[Place]) -> None:
        """Replace the provider's group with these places."""
        self.clear(provider.id)
        group = Adw.PreferencesGroup(
            title=provider.name,
            description=f"{provider.attribution} · {len(places)} place" + ("" if len(places) == 1 else "s"),
        )
        for place in places:
            row = Adw.ActionRow(
                title=GLib.markup_escape_text(place.name),
                subtitle=GLib.markup_escape_text(summary(place)),
                activatable=True,
            )
            row.add_suffix(Gtk.Image(icon_name="go-next-symbolic"))
            row.connect("activated", lambda _r, p=place: self._on_activate(p))
            group.add(row)
        self.page.add(group)
        self._groups[provider.id] = group
        self.stack.set_visible_child_name("list")

    def clear(self, provider_id: str | None = None) -> None:
        ids = [provider_id] if provider_id is not None else list(self._groups)
        for pid in ids:
            group = self._groups.pop(pid, None)
            if group is not None:
                self.page.remove(group)
        if not self._groups:
            self.stack.set_visible_child_name("empty")
