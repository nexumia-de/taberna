"""The interface every rating provider implements, and its errors."""

from typing import Protocol

from taberna.places.place import BoundingBox, Place


class ProviderError(Exception):
    """Base of every error a provider raises from `search`."""


class NoKey(ProviderError):
    """The user has not entered a key for this provider."""


class KeyRejected(ProviderError):
    """The provider refused the key."""


class QuotaExceeded(ProviderError):
    """The provider's allowance for the key is used up."""


class NetworkError(ProviderError):
    """The provider could not be reached or answered with garbage."""


class SearchCancelled(ProviderError):
    """The search was cancelled, for example because the map moved on."""


class Cancellable(Protocol):
    """What a provider needs from a cancellable; `Gio.Cancellable` fits."""

    def is_cancelled(self) -> bool: ...


class Provider(Protocol):
    """One rating provider.

    `search` blocks, so the caller runs it off the main thread. It
    returns the places in `box` of the given category (None: every
    category the provider knows), raises `SearchCancelled` once
    `cancellable` is cancelled and another `ProviderError` on the
    failures above. Results are never written to disk
    (docs/data-sources.md, "Rules for any provider").
    """

    name: str
    attribution: str
    categories: tuple[str, ...]

    def search(
        self,
        box: BoundingBox,
        category: str | None,
        cancellable: Cancellable | None = None,
    ) -> list[Place]: ...
