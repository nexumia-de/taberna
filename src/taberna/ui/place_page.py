"""One place: name, its rating as the provider gives it, price level,
address, whether it is open and distance, the provider's attribution, its suspicion hints
(`ui/hints.py`), and in the bottom bar the star
(`ui/favourite_button.py`), "Open at <provider>" and "Directions" (a
`geo:` URI for a navigation app). "Open in Google Maps" is in the header
bar's menu, or in the bottom bar where "Open at <provider>" is not.

A place several providers know shows the combined rating and below it
one row per provider: its own rating and count, its attribution and the
link to its page, which then is not in the bottom bar.

The score badge and the sentence that explains it appear only once
`SCORE_SHOWN` (docs/decisions/score-hidden.md). A fact the provider did
not give is left out, not shown empty; opening hours, website and
wheelchair access may come from OpenStreetMap instead, as a group of
their own at the end (`ui/osm_details.py`).
"""

from collections.abc import Callable, Iterable, Mapping
from datetime import datetime

from gi.repository import Adw, Gio, GLib, Gtk, Pango
from phosh_toolkit import closing

from taberna.places.geo_uri import geo_uri
from taberna.places.google_maps_url import google_maps_url
from taberna.places.place import Place
from taberna.rating import filters
from taberna.rating.filters import RankedPlace
from taberna.rating.merged import rated_by
from taberna.store.favourites import Favourites, Key
from taberna.ui.favourite_button import FavouriteButton
from taberna.ui.hints import HintGroup
from taberna.ui.provider_links import (
    GOOGLE_MAPS,
    GOOGLE_MAPS_TITLE,
    Launch,
    LinkButton,
    LinkMenu,
    link_title,
    open_failed_text,
    website_button,
)
from taberna.ui.result_row import (
    as_of_text,
    category_name,
    distance_text,
    hours_text,
    price_text,
    rating_text,
    score_text,
)

DIRECTIONS_FAILED_TEXT = "No app for directions is installed"
WEBSITE = "Website"
STATUS = "Status"
MORE_TITLE = "More"


def fact_rows(ranked: RankedPlace, as_of: str | None = None) -> list[tuple[str, str]]:
    """Title and value of each fact row, without the facts that are missing.
    `as_of` says when the opening state was fetched, once that is long ago."""
    place = ranked.place
    rows = []
    if place.rating is not None:
        combined = rated_by(place) > 1
        rows.append(("Combined Rating" if combined else "Rating", f"★ {place.rating:.1f} of 5"))
        rows.append(("Ratings", f"{place.count:,}" + (f" from {rated_by(place)} providers" if combined else "")))
    if place.category:
        rows.append(("Category", category_name(place.category)))
    if place.price is not None:
        rows.append(("Price", price_text(place.price)))
    if place.address.strip():
        rows.append(("Address", place.address.strip()))
    if place.open_now is not None:
        rows.append((STATUS, hours_text(place.open_now, as_of)))
    if place.opening_hours:
        rows.append(("Opening Hours", place.opening_hours))
    if place.website:
        rows.append((WEBSITE, place.website))
    if place.wheelchair:
        rows.append(("Wheelchair Access", place.wheelchair))
    if ranked.distance is not None:
        rows.append(("Distance", distance_text(ranked.distance)))
    return rows


def score_note(ranked: RankedPlace) -> str | None:
    """The sentence under the facts that says what the score is; None while it is hidden."""
    if not filters.SCORE_SHOWN:
        return None
    note = "Score corrected for the number of ratings"
    if ranked.place.histogram is None:
        place = ranked.place
        note += "; no provider gives a" if place.entries else f"; {place.provider} gives no"
        note += " star distribution"
    return note


class ProviderRow(Adw.ActionRow):
    """What one provider says about a place several know, and its attribution;
    a tap opens its page of the place, like the link."""

    def __init__(self, source: Place, attribution: str, launch: Launch) -> None:
        super().__init__(
            title=GLib.markup_escape_text(source.provider),
            subtitle=GLib.markup_escape_text(f"{rating_text(source)}\n{attribution}"),
        )
        self.link: LinkButton | None = None
        if source.url:
            self.link = LinkButton(source, launch)
            self.add_suffix(self.link)
            self.set_activatable_widget(self.link)


class PlacePage(Adw.NavigationPage):
    def __init__(
        self,
        ranked: RankedPlace,
        attribution: str,
        favourites: Favourites | None = None,
        provider_id: str = "",
        favourite_fields: tuple[str, ...] = (),
        others: Iterable[Key] = (),
        attributions: Mapping[str, str] | None = None,
        fetched: datetime | None = None,
        clock: Callable[[], datetime] = datetime.now,
    ) -> None:
        """`provider_id` and `favourite_fields` are those of the place's first
        source, `others` the ids of the rest; `attributions` are by provider
        name; `fetched` is when the answer with the opening state came."""
        place = ranked.place
        super().__init__(title=place.name, tag="place")
        self.place = place
        self._fetched = fetched
        self._clock = clock
        self._stale_timer = 0
        self.status_row: Adw.ActionRow | None = None
        self.directions_uri = geo_uri(place.position)
        page = self._content = Adw.PreferencesPage()
        # The provider's terms: its attribution wherever its data is shown;
        # with several, each provider's row has its own.
        self.facts = Adw.PreferencesGroup(
            title=GLib.markup_escape_text(place.name),
            description=None if place.entries else GLib.markup_escape_text(attribution),
        )
        self.score_badge: Gtk.Label | None = None
        score = score_text(ranked)
        if score is not None:
            self.score_badge = Gtk.Label(
                label=score,
                css_classes=["taberna-score", "heading", "numeric"],
                valign=Gtk.Align.CENTER,
                tooltip_text="Score",
            )
            self.facts.set_header_suffix(self.score_badge)
        self.rows: list[Adw.ActionRow] = []
        for title, value in fact_rows(ranked, self._as_of()):
            row = Adw.ActionRow(title=title, subtitle=GLib.markup_escape_text(value), subtitle_selectable=True)
            row.add_css_class("property")
            if title == WEBSITE:
                row.add_suffix(website_button(value, self.launch))
            elif title == STATUS:
                self.status_row = row
            self.facts.add(row)
            self.rows.append(row)
        page.add(self.facts)
        self.provider_rows = [
            ProviderRow(source, (attributions or {}).get(source.provider, source.provider), self.launch)
            for source in place.entries
        ]
        if self.provider_rows:
            group = Adw.PreferencesGroup(title="Ratings by Provider")
            for row in self.provider_rows:
                group.add(row)
            page.add(group)
        self.hints: HintGroup | None = None
        if ranked.hints:
            self.hints = HintGroup(place, ranked.hints)
            page.add(self.hints)
        note = score_note(ranked)
        if note is not None:
            page.add(Adw.PreferencesGroup(description=GLib.markup_escape_text(note)))

        # Thumb reach: the star and the ways out of the app in the bottom bar.
        # Not homogeneous: "Open at <provider>" takes the room "Directions" leaves at 360 px.
        bar = Gtk.Box(spacing=12, margin_top=6, margin_bottom=6, margin_start=12, margin_end=12)
        self.toasts = Adw.ToastOverlay(child=page)
        self.star: FavouriteButton | None = None
        if favourites is not None and provider_id:
            self.star = FavouriteButton(favourites, place, provider_id, favourite_fields, self.toasts.add_toast, others)
            bar.append(self.star)
        self.link_button: Gtk.Button | None = None
        if place.url and not place.entries:
            self.link_button = self._bar_link(
                link_title(place.provider), place.url, open_failed_text(place.provider)
            )
            bar.append(self.link_button)
        # Built from the name and position alone. Not a second time where the
        # provider's own link already goes to Google Maps.
        self.google_maps_button: Gtk.Button | None = None
        self.more_button: LinkMenu | None = None
        google_maps = (GOOGLE_MAPS_TITLE, google_maps_url(place.name, place.position), open_failed_text(GOOGLE_MAPS))
        if self.link_button is None:
            self.google_maps_button = self._bar_link(*google_maps)
            bar.append(self.google_maps_button)
        elif link_title(place.provider) != GOOGLE_MAPS_TITLE:
            # Three texts do not fit in the bottom bar at 360 px.
            self.more_button = LinkMenu("view-more-symbolic", MORE_TITLE, [google_maps], self.launch)
        self.directions_button = Gtk.Button(
            label="Directions", height_request=44, hexpand=True, css_classes=["suggested-action"]
        )
        self.directions_button.connect("clicked", self.launch, self.directions_uri, DIRECTIONS_FAILED_TEXT)
        bar.append(self.directions_button)
        bar_clamp = Adw.Clamp(child=bar, maximum_size=480)

        view = Adw.ToolbarView(content=self.toasts)
        header = Adw.HeaderBar()
        if self.more_button is not None:
            header.pack_end(self.more_button)
        view.add_top_bar(header)
        view.add_bottom_bar(bar_clamp)
        self.set_child(view)
        # Only while the page is on screen; back on it, the time is checked at once.
        self.connect("map", self._start_stale_timer)
        self.connect("unmap", self._stop_stale_timer)

    def _bar_link(self, title: str, url: str, failed_text: str) -> Gtk.Button:
        button = Gtk.Button(
            child=Gtk.Label(label=title, ellipsize=Pango.EllipsizeMode.END),
            height_request=44,
            hexpand=True,
            tooltip_text=title,
        )
        button.connect("clicked", self.launch, url, failed_text)
        return button

    def _as_of(self) -> str | None:
        return as_of_text(self._fetched, self._clock()) if self._fetched is not None else None

    def refresh_hours(self) -> bool:
        """Add the fetch time to the opening state once the answer is old,
        and its date from the next day on; False when there is nothing to say."""
        if self.status_row is None or self._fetched is None:
            return False
        self.status_row.set_subtitle(GLib.markup_escape_text(hours_text(self.place.open_now, self._as_of())))
        return True

    def _start_stale_timer(self, _page: Gtk.Widget) -> None:
        if self.refresh_hours() and not self._stale_timer:
            self._stale_timer = GLib.timeout_add_seconds(60, self._on_stale_tick)

    def _stop_stale_timer(self, _page: Gtk.Widget) -> None:
        if self._stale_timer:
            GLib.source_remove(self._stale_timer)
            self._stale_timer = 0

    def _on_stale_tick(self) -> bool:
        self.refresh_hours()
        return GLib.SOURCE_CONTINUE

    def set_ranked(self, ranked: RankedPlace) -> None:
        """A new score for this place, e.g. after Trust in Few Ratings changed.
        No score (the list no longer holds the place) keeps the old one."""
        if self.score_badge is not None and ranked.score is not None:
            self.score_badge.set_label(score_text(ranked))

    def add_group(self, group: Adw.PreferencesGroup) -> None:
        """At the end, so that nothing on the page moves when it arrives late."""
        self._content.add(group)

    def launch(self, button: Gtk.Button, uri: str, failed_text: str) -> None:
        """Open `uri` in another app; a toast says when that failed."""
        def finished(launcher: Gtk.UriLauncher, result: Gio.AsyncResult) -> None:
            try:
                launcher.launch_finish(result)
            except GLib.Error as error:
                if not (
                    error.matches(Gtk.DialogError.quark(), Gtk.DialogError.DISMISSED)
                    or error.matches(Gio.io_error_quark(), Gio.IOErrorEnum.CANCELLED)
                ) and not closing.closed(self):
                    self.toasts.add_toast(Adw.Toast(title=failed_text))

        Gtk.UriLauncher(uri=uri).launch(button.get_root(), None, finished)
