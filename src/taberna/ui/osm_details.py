"""What the rating provider does not say about a place, from OpenStreetMap:
the group "From OpenStreetMap" at the end of the place page.

The lookup starts when the page opens and only if opening hours, website
or wheelchair access is missing; it ends when the page closes. A page that
another one covered meanwhile looks it up when it is back. Without a match,
or when anything fails, the page stays as it is.
"""

import logging
from collections.abc import Callable
from dataclasses import replace

from gi.repository import Adw, Gio, GLib
from phosh_toolkit import closing, tasks

from taberna.places import overpass
from taberna.places.overpass import OsmDetails, Overpass, Transport
from taberna.places.pacing import Cancelled
from taberna.places.place import Place
from taberna.ui.attribution import osm_attribution
from taberna.ui.provider_links import ExternalLinkButton, Launch, link_title, open_failed_text, website_button

TITLE = f"From {overpass.NAME}"
FIELDS = {"opening_hours": "Opening Hours", "website": "Website", "wheelchair": "Wheelchair Access"}
log = logging.getLogger("taberna.osm_details")


def missing(place: Place) -> list[str]:
    """The fields the provider gave nothing for."""
    return [name for name in FIELDS if not getattr(place, name)]


def wanted(place: Place, details: OsmDetails) -> OsmDetails | None:
    """`details` without what the provider said itself; None if nothing is left."""
    left = replace(details, **{name: None for name in FIELDS if name not in missing(place)})
    return left if any(getattr(left, name) for name in FIELDS) else None


class OsmGroup(Adw.PreferencesGroup):
    """One row per value, the licence's attribution and the link to the object."""

    def __init__(self, details: OsmDetails, launch: Launch) -> None:
        super().__init__(title=TITLE)
        self.link = ExternalLinkButton(
            link_title(overpass.NAME), details.url, open_failed_text(overpass.NAME), launch
        )
        self.set_header_suffix(self.link)
        self.rows: list[Adw.ActionRow] = []
        for name, title in FIELDS.items():
            value = getattr(details, name)
            if not value:
                continue
            row = Adw.ActionRow(title=title, subtitle=GLib.markup_escape_text(value), subtitle_selectable=True)
            row.add_css_class("property")
            if name == "website":
                row.add_suffix(website_button(value, launch))
            self.add(row)
            self.rows.append(row)
        # Below the rows and not dimmed, unlike a group's description.
        self.attribution = osm_attribution("ODbL")
        self.attribution.set_margin_top(12)
        self.add(self.attribution)


class OsmLookup:
    def __init__(self, enabled: Callable[[], bool], client: Overpass | None = None) -> None:
        """`enabled()` is the switch in the Preferences."""
        self._enabled = enabled
        self.client = client or Overpass()

    def start(self, page, recorded: Transport | None = None) -> None:
        """Look up what `page` (a PlacePage) lacks and add it once it arrives.
        `recorded` answers instead of the server, for a sample provider."""
        if not missing(page.place):
            return
        # The lookup under way; None before it, after its end and once cancelled.
        running: Gio.Cancellable | None = None
        ended = False

        def begin(_page=None) -> None:
            nonlocal running
            if ended or running is not None or not self._enabled():
                return
            cancellable = running = Gio.Cancellable()
            tasks.run(
                _look_up,
                lambda details, _error: done(details, cancellable),
                self.client, page.place, cancellable, recorded,
            )

        def done(details: OsmDetails | None, cancellable: Gio.Cancellable) -> None:
            nonlocal running, ended
            if cancellable.is_cancelled() or closing.closed(page):
                return
            running, ended = None, True
            left = wanted(page.place, details) if details is not None else None
            if left is not None:
                page.add_group(OsmGroup(left, page.launch))

        def cancel(_page) -> None:
            nonlocal running
            if running is not None:
                running.cancel()
                running = None

        # "hidden" also comes when another page is pushed over this one.
        page.connect("hidden", cancel)
        page.connect("shown", begin)
        begin()


def _look_up(client: Overpass, place: Place, cancellable, recorded) -> OsmDetails | None:
    """None also after a failure: the page then shows nothing, and the log
    gets the status only, neither the place nor its position."""
    try:
        return client.details(place, cancellable, recorded)
    except Cancelled:
        return None
    except overpass.LookupFailed as error:
        log.warning("OpenStreetMap details: %s", error)
        return None
