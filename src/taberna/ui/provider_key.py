"""The provider key in the Preferences: enter, check, keep, remove."""

import logging
from collections.abc import Callable

from gi.repository import Adw, Gtk
from phosh_toolkit import tasks
from phosh_toolkit.redact import redact
from phosh_toolkit.widgets import weakly

from taberna.places.provider import KeyRejected, Provider, ProviderError
from taberna.store.keys import ProviderKeys

log = logging.getLogger("taberna.keys")

OK, WARNING, ERROR = "success", "warning", "error"
SESSION_ONLY = "Saved for this session only"
SESSION_ONLY_REASON = "The system’s keyring did not accept the key, so it is gone when the app quits"
_ICONS = {
    None: "dialog-password-symbolic",
    OK: "emblem-ok-symbolic",
    WARNING: "dialog-warning-symbolic",
    ERROR: "dialog-error-symbolic",
}


class ProviderKeyGroup(Adw.PreferencesGroup):
    """Key row, link to the provider's page for getting a key, status and Remove.

    Its rows call it weakly, or it would hold itself and the closed dialog.
    A key check holds it until the key is saved, also after the dialog closed."""

    def __init__(self, provider: Provider, keys: ProviderKeys, toast: Callable[[Adw.Toast], None]):
        super().__init__(title=f"{provider.name} Key", description=provider.key_help.text)
        self._provider = provider
        self._keys = keys
        self._toast = toast

        self._entry = Adw.PasswordEntryRow(title="Key", show_apply_button=True)
        self._entry.connect("apply", weakly(self._on_apply))
        self.add(self._entry)

        self.link = link = Adw.ActionRow(title=provider.key_help.link_label, activatable=True)
        link.add_suffix(Gtk.Image(icon_name="adw-external-link-symbolic"))
        link.connect("activated", weakly(self._on_link))
        self.add(link)

        self._status = Adw.ActionRow(title="")
        self._icon = Gtk.Image()
        self._status.add_prefix(self._icon)
        self.add(self._status)

        # Not Adw.ButtonRow (libadwaita 1.6): written when CI had 1.5.
        self._remove = Adw.ActionRow(title="Remove Key", activatable=True)
        self._remove.add_css_class("error")
        self._remove.connect("activated", weakly(self._on_remove))
        self.add(self._remove)

        # Until the keyring answers (a locked one waits for its unlock
        # prompt), the dialog must not block on `get`.
        self._looking = not keys.known(provider.id)
        if self._looking:
            self._remove.set_sensitive(False)
            self._say("Looking up the key…")
            keys.load(provider.id, self._on_loaded)
        else:
            self._show_stored()

    def _on_loaded(self) -> None:
        # A key saved meanwhile already shows its own status.
        if self._looking:
            self._looking = False
            self._show_stored()

    def _show_stored(self) -> None:
        stored = self._keys.get(self._provider.id) is not None
        self._remove.set_sensitive(stored)
        if stored and self._keys.session_only(self._provider.id):
            self._say(SESSION_ONLY, WARNING, SESSION_ONLY_REASON)
        else:
            self._say("A key is saved." if stored else "No key yet.")

    def _say(self, text: str, level: str | None = None, detail: str = "") -> None:
        self._status.set_title(text)
        self._status.set_subtitle(detail)
        for old in (OK, WARNING, ERROR, "dimmed"):
            self._icon.remove_css_class(old)
        self._icon.set_from_icon_name(_ICONS[level])
        self._icon.add_css_class(level or "dimmed")

    def _on_link(self, row: Adw.ActionRow) -> None:
        Gtk.UriLauncher(uri=self._provider.key_help.url).launch(row.get_root(), None, None, None)

    def _on_apply(self, entry: Adw.PasswordEntryRow) -> None:
        key = entry.get_text().strip()
        if not key:
            return
        self._entry.set_sensitive(False)
        self._say("Checking the key…")
        tasks.run(self._check, lambda error, _: self._checked(key, error), key)

    def _check(self, key: str) -> Exception | None:
        """The check's error as the result: `tasks.run` would log a raised
        one with its traceback, and the message may contain the key."""
        try:
            self._provider.check_key(key)
        except Exception as error:
            return error
        return None

    def _checked(self, key: str, error: Exception | None) -> None:
        self._entry.set_sensitive(True)
        if error is None:
            self._keep(key)
            if self._keys.session_only(self._provider.id):
                self._say(f"Key works. {SESSION_ONLY}", WARNING, SESSION_ONLY_REASON)
            else:
                self._say("Key works", OK)
        elif isinstance(error, KeyRejected):
            self._say(redact(str(error), key) or "The provider did not accept the key.", ERROR)
        elif isinstance(error, ProviderError):
            # Quota or network: the key may be fine, so keep it.
            self._keep(key)
            reason = redact(str(error), key) or "The provider could not be reached."
            if self._keys.session_only(self._provider.id):
                self._say(f"{SESSION_ONLY}, not checked: {reason}", WARNING, SESSION_ONLY_REASON)
            else:
                self._say(f"Key saved, but not checked: {reason}", WARNING)
        else:
            log.warning("key check of %s failed: %s", self._provider.id, type(error).__name__)
            self._say("The key could not be checked.", ERROR)

    def _keep(self, key: str) -> None:
        self._looking = False
        self._keys.set(self._provider.id, key)
        self._entry.set_text("")
        self._remove.set_sensitive(True)

    def _on_remove(self, *_) -> None:
        key = self._keys.get(self._provider.id)
        if key is None:
            return
        self._keys.clear(self._provider.id)
        self._remove.set_sensitive(False)
        self._say("No key yet.")
        toast = Adw.Toast(title="Key removed", button_label="Undo")
        toast.connect("button-clicked", weakly(self._undo), key)
        self._toast(toast)

    def _undo(self, _toast: Adw.Toast, key: str) -> None:
        # A key saved since the removal stays.
        if self._keys.get(self._provider.id) is None:
            self._keys.set(self._provider.id, key)
        self._show_stored()
