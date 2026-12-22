"""One row of the result list: name, raw rating and count, category,
distance, whether it is open and its price where the provider gives
them, the provider's attribution and a link to the provider's page of
the place; a score badge once the score may be shown
(docs/decisions/score-hidden.md)."""

from datetime import datetime, timedelta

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
PRICE_SIGNS = {1: "€", 2: "€€", 3: "€€€", 4: "€€€€"}
# "Open now" is the provider's answer at search time; after this long
# the row says when that was (docs/rating.md, "Open now and price").
STALE_AFTER = timedelta(minutes=15)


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


def hours_text(open_now: bool | None, as_of: datetime | None = None) -> str:
    """"Open now", "Closed now", "Hours unknown"; "Open as of 14:05" for
    an answer older than `STALE_AFTER`, fetched at `as_of`."""
    if open_now is None:
        return "Hours unknown"
    state = "Open" if open_now else "Closed"
    return f"{state} as of {as_of:%H:%M}" if as_of is not None else f"{state} now"


def price_text(price: int | None) -> str:
    return PRICE_SIGNS[price] if price is not None else "Price unknown"


def status_text(place: Place, hours: bool, price: bool, as_of: datetime | None = None) -> str | None:
    """"Open now · €€" for a row's second line: only what the provider
    gives (`hours`, `price`), with unknown values said, not left out."""
    parts = []
    if hours:
        parts.append(hours_text(place.open_now, as_of))
    if price:
        parts.append(price_text(place.price))
    return " · ".join(parts) or None


def score_text(ranked: RankedPlace) -> str | None:
    """The badge's text, None while the score is hidden."""
    if not filters.SCORE_SHOWN:
        return None
    return f"{ranked.score:.1f}" if ranked.score is not None else "–"


class LinkButton(Gtk.Button):
    """A row's link to the provider's own page of the place."""

    def __init__(self, place: Place) -> None:
        title = link_title(place.provider)
        super().__init__(
            icon_name="adw-external-link-symbolic",
            css_classes=["flat"],
            valign=Gtk.Align.CENTER,
            width_request=44,
            height_request=44,
            tooltip_text=title,
        )
        self.url = place.url
        self.update_property([Gtk.AccessibleProperty.LABEL], [title])
        self.connect("clicked", self._on_clicked)

    def _on_clicked(self, _button: Gtk.Button) -> None:
        Gtk.UriLauncher(uri=self.url).launch(self.get_root(), None, None, None)


class ResultRow(Adw.ActionRow):
    """A tap on the row selects its place; on the selected row it opens it.
    The selected row is tinted and shows an arrow, so the colour is not the
    only sign."""

    def __init__(
        self,
        ranked: RankedPlace,
        attribution: str,
        hours: bool = False,
        price: bool = False,
        as_of: datetime | None = None,
    ) -> None:
        super().__init__(title=GLib.markup_escape_text(ranked.place.name), activatable=True)
        self.place = ranked.place
        self.attribution = attribution
        # Whether the provider gives opening hours and price levels.
        self.hours = hours
        self.price = price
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
            self.link = LinkButton(ranked.place)
            self.add_suffix(self.link)
        self._open = Gtk.Image(icon_name="go-next-symbolic", visible=False)
        self.add_suffix(self._open)
        self.update(ranked, as_of)

    def update(self, ranked: RankedPlace, as_of: datetime | None = None) -> None:
        """New facts for the same place, e.g. a distance after a new own
        position, or `as_of` once the answer is older than `STALE_AFTER`."""
        self.ranked = ranked
        self.facts = facts(ranked)
        self.status = status_text(ranked.place, self.hours, self.price, as_of)
        lines = [self.facts, self.status, self.attribution]
        self.set_subtitle(GLib.markup_escape_text("\n".join(line for line in lines if line)))

    def set_selected(self, selected: bool) -> None:
        self.selected = selected
        if selected:
            self.add_css_class("taberna-selected")
        else:
            self.remove_css_class("taberna-selected")
        self._open.set_visible(selected)
        # A tristate in GTK: an int, not a bool.
        self.update_state([Gtk.AccessibleState.SELECTED], [int(selected)])
