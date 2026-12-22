"""One row of the result list: name, raw rating and count, category,
distance, the provider's attribution and a link to the provider's page
of the place; a score badge once the score may be shown
(docs/decisions/score-hidden.md)."""

from gi.repository import Adw, GLib, Gtk

from taberna.places.place import Place
from taberna.rating import filters
from taberna.rating.filters import RankedPlace

CATEGORY_NAMES = {
    "restaurant": "Restaurant",
    "cafe": "Café",
    "bar": "Bar",
    "bakery": "Bakery",
    "shop": "Shop",
}


def category_name(category: str) -> str:
    return CATEGORY_NAMES.get(category, category.title())


def link_title(provider_name: str) -> str:
    return "Open in Google Maps" if provider_name == "Google" else f"Open at {provider_name}"


def rating_text(place: Place) -> str:
    """"★ 4.6 · 1,234 ratings", or "No rating"."""
    if place.rating is None:
        return "No rating"
    return f"★ {place.rating:.1f} · {place.count:,} rating" + ("" if place.count == 1 else "s")


def distance_text(metres: float) -> str:
    """"80 m", "1.2 km", "15 km": as exact as it helps on foot."""
    if metres < 995:
        return f"{max(10, round(metres / 10) * 10)} m"
    if metres < 9950:
        return f"{metres / 1000:.1f} km"
    return f"{round(metres / 1000)} km"


def facts(ranked: RankedPlace) -> str:
    """"★ 4.6 · 1,234 ratings · Café · 350 m" for a row's first subtitle line."""
    parts = [rating_text(ranked.place), category_name(ranked.place.category)]
    if ranked.distance is not None:
        parts.append(distance_text(ranked.distance))
    return " · ".join(parts)


def score_text(ranked: RankedPlace) -> str | None:
    """The badge's text, None while the score is hidden."""
    if not filters.SCORE_SHOWN:
        return None
    return f"{ranked.score:.1f}" if ranked.score is not None else "–"


class ResultRow(Adw.ActionRow):
    """A tap on the row selects its place; on the selected row it opens it.
    The selected row is tinted and shows an arrow, so the colour is not the
    only sign."""

    def __init__(self, ranked: RankedPlace, attribution: str) -> None:
        super().__init__(title=GLib.markup_escape_text(ranked.place.name), activatable=True)
        self.place = ranked.place
        self.attribution = attribution
        self.selected = False
        self.score_badge: Gtk.Label | None = None
        score = score_text(ranked)
        if score is not None:
            self.score_badge = Gtk.Label(
                label=score,
                css_classes=["taberna-score", "heading", "numeric"],
                valign=Gtk.Align.CENTER,
                tooltip_text="Score",
            )
            self.add_prefix(self.score_badge)
        self.link: Gtk.Button | None = None
        if ranked.place.url:
            # The provider's terms: a link to its page on every row that shows its data.
            title = link_title(ranked.place.provider)
            self.link = Gtk.Button(
                icon_name="adw-external-link-symbolic",
                css_classes=["flat"],
                valign=Gtk.Align.CENTER,
                width_request=44,
                height_request=44,
                tooltip_text=title,
            )
            self.link.update_property([Gtk.AccessibleProperty.LABEL], [title])
            self.link.connect("clicked", self._on_link)
            self.add_suffix(self.link)
        self._open = Gtk.Image(icon_name="go-next-symbolic", visible=False)
        self.add_suffix(self._open)
        self.update(ranked)

    def update(self, ranked: RankedPlace) -> None:
        """New facts for the same place, e.g. a distance after a new own position."""
        self.ranked = ranked
        self.facts = facts(ranked)
        self.set_subtitle(GLib.markup_escape_text(f"{self.facts}\n{self.attribution}"))

    def set_selected(self, selected: bool) -> None:
        self.selected = selected
        if selected:
            self.add_css_class("taberna-selected")
        else:
            self.remove_css_class("taberna-selected")
        self._open.set_visible(selected)
        # A tristate in GTK: an int, not a bool.
        self.update_state([Gtk.AccessibleState.SELECTED], [int(selected)])

    def _on_link(self, button: Gtk.Button) -> None:
        Gtk.UriLauncher(uri=self.place.url).launch(button.get_root(), None, None, None)
