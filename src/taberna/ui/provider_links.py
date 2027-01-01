"""The links from a row to the providers' own pages of the place, which
the providers' terms ask for on every row that shows their data, to the
place's website and to the place in Google Maps."""

from collections.abc import Callable

from gi.repository import Gtk
from phosh_toolkit.widgets import weakly

from taberna.places.place import Place

LINKS_TITLE = "Open at a Provider"
GOOGLE_MAPS = "Google Maps"
GOOGLE_MAPS_TITLE = f"Open in {GOOGLE_MAPS}"
WEBSITE_TITLE = "Open Website"
WEBSITE_FAILED_TEXT = "Could not open the website"

# launch(button, url, failed_text) opens the URL and can say a failure.
Launch = Callable[[Gtk.Button, str, str], None]


def link_title(provider_name: str) -> str:
    return GOOGLE_MAPS_TITLE if provider_name == "Google" else f"Open at {provider_name}"


def open_failed_text(provider_name: str) -> str:
    return f"Could not open {provider_name}"


def provider_link(place: Place) -> Gtk.Widget | None:
    """The link button of a row: one link, or a menu of one per provider
    for a place several of them have a page of; None without any page."""
    linked = [source for source in place.sources if source.url]
    if not linked:
        return None
    return LinkButton(linked[0]) if len(linked) == 1 else LinksButton(linked)


def website_button(url: str, launch: Launch) -> "ExternalLinkButton":
    return ExternalLinkButton(WEBSITE_TITLE, url, WEBSITE_FAILED_TEXT, launch)


class ExternalLinkButton(Gtk.Button):
    """The icon button in a row that opens `url` outside the app: with
    `launch` where a failure can be said, else silently."""

    def __init__(self, title: str, url: str, failed_text: str, launch: Launch | None = None) -> None:
        super().__init__(
            icon_name="adw-external-link-symbolic",
            css_classes=["flat"],
            valign=Gtk.Align.CENTER,
            width_request=44,
            height_request=44,
            tooltip_text=title,
        )
        self.urls = [url]
        self.update_property([Gtk.AccessibleProperty.LABEL], [title])
        if launch is None:
            self.connect("clicked", self._on_clicked)
        else:
            self.connect("clicked", launch, url, failed_text)

    def _on_clicked(self, _button: Gtk.Button) -> None:
        Gtk.UriLauncher(uri=self.urls[0]).launch(self.get_root(), None, None, None)


class LinkButton(ExternalLinkButton):
    """The link to one provider's page of the place."""

    def __init__(self, place: Place, launch: Launch | None = None) -> None:
        super().__init__(link_title(place.provider), place.url, open_failed_text(place.provider), launch)


class LinkMenu(Gtk.MenuButton):
    """An icon button with a menu of links, each (title, url, failed_text):
    with `launch` where a failure can be said, else silently."""

    def __init__(
        self, icon_name: str, title: str, links: list[tuple[str, str, str]], launch: Launch | None = None
    ) -> None:
        super().__init__(
            icon_name=icon_name,
            valign=Gtk.Align.CENTER,
            width_request=44,
            height_request=44,
            tooltip_text=title,
        )
        self.urls = [url for _title, url, _failed_text in links]
        self._launch = launch
        self.update_property([Gtk.AccessibleProperty.LABEL], [title])
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.buttons: list[Gtk.Button] = []
        for link_text, url, failed_text in links:
            button = Gtk.Button(
                child=Gtk.Label(label=link_text, xalign=0),
                css_classes=["flat"],
                height_request=44,
            )
            # Weakly: the menu holds the button, which would hold the menu.
            button.connect("clicked", weakly(self._on_clicked), url, failed_text)
            box.append(button)
            self.buttons.append(button)
        self.set_popover(Gtk.Popover(child=box))

    def _on_clicked(self, button: Gtk.Button, url: str, failed_text: str) -> None:
        self.popdown()
        if self._launch is None:
            Gtk.UriLauncher(uri=url).launch(self.get_root(), None, None, None)
        else:
            self._launch(button, url, failed_text)


class LinksButton(LinkMenu):
    """A menu with the link to every provider's page of the place."""

    def __init__(self, places: list[Place]) -> None:
        links = [(link_title(place.provider), place.url, open_failed_text(place.provider)) for place in places]
        super().__init__("adw-external-link-symbolic", LINKS_TITLE, links)
        self.add_css_class("flat")
