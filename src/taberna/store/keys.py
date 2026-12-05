"""The user's provider keys: in the keyring, never in the settings file."""

import logging
from collections.abc import Callable

from phosh_toolkit.keyring import Keyring

from taberna import APP_ID

# Tests and screenshots set it to "memory": the host's keyring stays untouched.
TEST_KEYRING = "PHOSH_TOOLKIT_TEST_KEYRING"

log = logging.getLogger("taberna.keys")


class ProviderKeys:
    """One key per provider id, kept through `phosh_toolkit.keyring`.

    Nothing here logs a key, only the provider id and what happened.
    """

    def __init__(self, keyring: Keyring | None = None) -> None:
        self._keyring = keyring or Keyring(APP_ID, {}, memory_env=TEST_KEYRING)
        self._listeners: list[Callable[[], None]] = []

    @staticmethod
    def _kind(provider_id: str) -> str:
        return f"provider-key-{provider_id}"

    def get(self, provider_id: str) -> str | None:
        return self._keyring.lookup(self._kind(provider_id)) or None

    def set(self, provider_id: str, key: str) -> None:
        self._keyring.store(self._kind(provider_id), key)
        log.info("key of %s stored", provider_id)
        self._changed()

    def clear(self, provider_id: str) -> None:
        self._keyring.clear(self._kind(provider_id))
        log.info("key of %s removed", provider_id)
        self._changed()

    def connect(self, listener: Callable[[], None]) -> None:
        """Call `listener` after every `set` and `clear`."""
        self._listeners.append(listener)

    def _changed(self) -> None:
        for listener in self._listeners:
            listener()
