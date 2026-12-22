"""The interface every rating provider implements, and its errors."""

from dataclasses import dataclass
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


class PlaceGone(ProviderError):
    """The provider no longer knows the place id `details` was asked for."""


class SearchCancelled(ProviderError):
    """The search was cancelled, for example because the map moved on."""


class Cancellable(Protocol):
    """What a provider needs from a cancellable; `Gio.Cancellable` fits."""

    def is_cancelled(self) -> bool: ...


@dataclass(frozen=True)
class KeyHelp:
    """How the user gets a key: shown under the key row in the preferences."""

    text: str
    link_label: str
    url: str


class Provider(Protocol):
    """One rating provider.

    `search` blocks, so the caller runs it off the main thread. It
    returns the places in `box` of the given category (None: every
    category the provider knows) in the provider's own best-first order
    (Foursquare: `sort=RATING`), which the provider sort order keeps
    (docs/decisions/score-hidden.md); it raises `SearchCancelled` once
    `cancellable` is cancelled and another `ProviderError` on the
    failures above. Results are never written to disk
    (docs/data-sources.md, "Rules for any provider").

    A provider that `requires_key` works only with the user's own key;
    `check_key` makes one cheap request with a key the user just typed,
    before it is kept (`store/keys.py` keeps it).

    `offers_open_now` and `offers_price` say whether its places carry
    `Place.open_now` and `Place.price`; the Filters page offers those
    filters only then, and only then do rows say "Hours unknown" or
    "Price unknown".

    `favourite_fields` names the `Place` fields besides the id that its
    terms allow to keep in the favourites ("name", "position"); empty:
    only the place id (docs/data-sources.md, "Favourites").

    `combinable` says whether its terms allow its ratings to be combined
    with other providers' (docs/decisions/combine-where-allowed.md). The
    places of all combinable providers are matched and shown once, with
    a combined rating; every other provider's stay apart. A provider that
    does not say so is not combinable.

    `details(place_id, cancellable)`, where a provider has it, blocks like
    `search` and returns the one place with that id, or raises
    `PlaceGone` or another `ProviderError`. The favourites use it for what
    they may not keep; `free_details_per_month`, where set, is its free
    allowance, counted apart from the searches.
    """

    id: str
    name: str
    attribution: str
    categories: tuple[str, ...]
    requires_key: bool
    key_help: KeyHelp
    offers_open_now: bool
    offers_price: bool
    favourite_fields: tuple[str, ...]
    combinable: bool

    def check_key(self, key: str) -> None:
        """Blocks like `search`; returns when `key` works, else raises
        `KeyRejected`, `QuotaExceeded` or `NetworkError` with a message
        for the user."""
        ...

    def search(
        self,
        box: BoundingBox,
        category: str | None,
        cancellable: Cancellable | None = None,
    ) -> list[Place]: ...
