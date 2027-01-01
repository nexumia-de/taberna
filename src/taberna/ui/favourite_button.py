"""The star on the place page: adds the place to the favourites or
removes it at once, with a toast that offers Undo (`store/favourites.py`).
A place several providers know is starred with every provider's id, and
shows as starred when any of them is."""

from collections.abc import Callable, Iterable

from gi.repository import Adw, Gtk

from taberna.places.place import Place
from taberna.store.favourites import Favourite, Favourites, Key

ADD_TEXT = "Add to Favourites"
REMOVE_TEXT = "Remove from Favourites"
REMOVED_TEXT = "Favourite removed"
SAVE_FAILED_TEXT = "Could not save Favourites"


class FavouriteButton(Gtk.Button):
    def __init__(
        self,
        favourites: Favourites,
        place: Place,
        provider_id: str,
        fields: Iterable[str],
        show_toast: Callable[[Adw.Toast], None],
        others: Iterable[Key] = (),
    ) -> None:
        super().__init__(width_request=44, height_request=44, valign=Gtk.Align.CENTER)
        self.favourites = favourites
        self.place = place
        self.provider_id = provider_id
        self.fields = tuple(fields)
        # The ids of the other providers that know the place.
        self.others = tuple(others)
        self.show_toast = show_toast
        # The Undo toast still on screen and the entries it brings back.
        self._pending: tuple[Adw.Toast, list[Favourite]] | None = None
        self.connect("clicked", lambda _button: self.toggle())
        self.sync()

    def starred(self) -> bool:
        return any(self.favourites.contains(*key) for key in self.keys())

    def keys(self) -> list[Key]:
        return [(self.provider_id, self.place.id), *self.others]

    def sync(self) -> None:
        """Icon, tooltip and accessible label after the favourites changed."""
        starred = self.starred()
        text = REMOVE_TEXT if starred else ADD_TEXT
        self.set_icon_name("starred-symbolic" if starred else "non-starred-symbolic")
        self.set_tooltip_text(text)
        self.update_property([Gtk.AccessibleProperty.LABEL], [text])

    def toggle(self) -> None:
        try:
            if self.starred():
                self._offer_undo(self.favourites.remove_all(self.keys()))
            else:
                self.favourites.add(self.place, self.provider_id, self.fields, self.others)
        except OSError:
            # The store keeps what it had; the star shows that.
            self.show_toast(Adw.Toast(title=SAVE_FAILED_TEXT))
        self.sync()

    def _offer_undo(self, removed: list[Favourite]) -> None:
        toast = Adw.Toast(title=REMOVED_TEXT, button_label="Undo")
        toast.connect("button-clicked", lambda _toast: self.undo(removed))
        toast.connect("dismissed", self._on_dismissed)
        self._pending = (toast, removed)
        self.show_toast(toast)

    def _on_dismissed(self, toast: Adw.Toast) -> None:
        if self._pending is not None and self._pending[0] is toast:
            self._pending = None

    def hand_over_undo(self, show_toast: Callable[[Adw.Toast], None]) -> None:
        """The page is gone: a pending Undo moves to `show_toast`, so that
        swiping back right after removing does not lose it."""
        if self._pending is None:
            return
        toast, removed = self._pending
        self._pending = None
        toast.dismiss()
        self.show_toast = show_toast
        self._offer_undo(removed)

    def undo(self, removed: list[Favourite]) -> None:
        self._pending = None
        try:
            self.favourites.restore(*removed)
        except OSError:
            self.show_toast(Adw.Toast(title=SAVE_FAILED_TEXT))
        self.sync()
