"""The user's provider keys: in the keyring, never in the settings file."""

import logging
from collections.abc import Callable, Iterable

from phosh_toolkit import tasks
from phosh_toolkit.keyring import Keyring

from taberna import APP_ID, NAME
from taberna.places.provider import Provider

# Tests and screenshots set it to "memory": the host's keyring stays untouched.
TEST_KEYRING = "PHOSH_TOOLKIT_TEST_KEYRING"

log = logging.getLogger("taberna.keys")


def label(provider: Provider) -> str:
    """The entry's name in Passwords and Keys, e.g. "Good Places Foursquare key"."""
    return f"{NAME} {provider.name} key"


class ProviderKeys:
    """One key per provider id, kept through `phosh_toolkit.keyring`.

    Each key is looked up in the keyring once and then answered from
    memory; `load` does that lookup in a worker, because a locked keyring
    holds it until its unlock prompt is answered. Nothing here logs a key,
    only the provider id and what happened.
    """

    def __init__(self, keyring: Keyring | None = None, providers: Iterable[Provider] = ()) -> None:
        self._keyring = keyring or Keyring(APP_ID, {}, memory_env=TEST_KEYRING)
        for provider in providers:
            self._keyring.labels.setdefault(self._kind(provider.id), label(provider))
        self._known: dict[str, str | None] = {}
        self._listeners: list[Callable[[], None]] = []

    @staticmethod
    def _kind(provider_id: str) -> str:
        return f"provider-key-{provider_id}"

    def _lookup(self, provider_id: str) -> str | None:
        return self._keyring.lookup(self._kind(provider_id)) or None

    def load(self, provider_id: str) -> None:
        """Look the key up in a worker; listeners hear when it is known."""
        if provider_id not in self._known:
            tasks.run(self._lookup, lambda key, _: self._loaded(provider_id, key), provider_id)

    def _loaded(self, provider_id: str, key: str | None) -> None:
        # A key set or cleared while the lookup ran is newer.
        if provider_id not in self._known:
            self._known[provider_id] = key
            self._changed()

    def known(self, provider_id: str) -> bool:
        """Whether `get` answers without asking the keyring."""
        return provider_id in self._known

    def get(self, provider_id: str) -> str | None:
        if provider_id not in self._known:
            self._known[provider_id] = self._lookup(provider_id)
        return self._known[provider_id]

    def set(self, provider_id: str, key: str) -> None:
        self._keyring.store(self._kind(provider_id), key)
        self._known[provider_id] = key
        log.info("key of %s stored", provider_id)
        self._changed()

    def clear(self, provider_id: str) -> None:
        self._keyring.clear(self._kind(provider_id))
        self._known[provider_id] = None
        log.info("key of %s removed", provider_id)
        self._changed()

    def connect(self, listener: Callable[[], None]) -> None:
        """Call `listener` after every `set` and `clear` and when `load` is done."""
        self._listeners.append(listener)

    def _changed(self) -> None:
        for listener in self._listeners:
            listener()
