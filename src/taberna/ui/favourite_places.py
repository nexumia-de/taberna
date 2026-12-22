"""What each favourite can show, and fetching what it may not keep
(for the Favourites page `ui/favourites_page.py` and the map's pins).

A favourite keeps only what its provider's terms allow
(`store/favourites.py`); its rating, address and, for Google, even its
name and position come from the provider again. They are taken from the
last search where it found the place, else fetched by id
(`Provider.details`) when the Favourites page or the map needs them:
when the page opens and after a search. Fetched places stay in memory
for this run only, like search results, and each favourite is fetched
at most once per run unless it failed for lack of a connection or a key.
"""

import logging
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass

from phosh_toolkit import tasks

from taberna.places.place import Place
from taberna.places.provider import NetworkError, NoKey, PlaceGone, Provider, ProviderError, SearchCancelled
from taberna.store import usage
from taberna.store.favourites import Favourite, Favourites
from taberna.ui.key_request import needs_key, ready

log = logging.getLogger("taberna.favourites")

LOADING_TEXT = "Loading details…"
OFFLINE_TEXT = "Details need a connection"
FAILED_TEXT = "Details not available"
UNKNOWN_PROVIDER_TEXT = "Its provider is no longer offered"


def key_missing_text(provider: Provider) -> str:
    return f"{provider.name} key missing"


def switched_off_text(provider: Provider) -> str:
    return f"{provider.name} is switched off"


def gone_text(provider: Provider) -> str:
    return f"{provider.name} no longer knows this place"


def allowance_text(provider: Provider) -> str:
    return f"Free {provider.name} details of this month used up"


def usage_id(provider_id: str) -> str:
    """The key under which `Store.count_search` counts the details calls."""
    return f"{provider_id}:details"


@dataclass(frozen=True)
class Shown:
    """One favourite as the page and the map show it.

    `place` is what the provider gave in this run, else a place made of
    the stored name and position; None when not even the position is
    known. `complete` says the place came from the provider. `note` says
    why details are missing, None when nothing is.
    """

    entry: Favourite
    provider: Provider | None
    place: Place | None
    title: str
    note: str | None
    complete: bool


def stored_place(entry: Favourite, provider: Provider | None, title: str) -> Place | None:
    """The place made of what the favourite keeps; None without a position."""
    if entry.position is None:
        return None
    return Place(
        id=entry.id,
        name=title,
        position=entry.position,
        rating=None,
        count=0,
        category="",
        address="",
        provider=provider.name if provider is not None else entry.provider,
        url="",
    )


class FavouritePlaces:
    """`on_change()` runs on the main loop when fetched details arrive.
    `enabled()` gives the ids of the switched-on providers."""

    def __init__(
        self,
        favourites: Favourites,
        providers: Sequence[Provider],
        keys,
        store,
        enabled: Callable[[], Iterable[str]],
        on_change: Callable[[], None],
    ) -> None:
        self.favourites = favourites
        self.providers = providers
        self.keys = keys
        self.store = store
        self.enabled = enabled
        self.on_change = on_change
        # (provider id, place id): favourites the provider gave in this run.
        self._places: dict[tuple[str, str], Place] = {}
        # Every place of the provider's last search, for a place starred later.
        self._latest: dict[str, dict[str, Place]] = {}
        self._failed: dict[tuple[str, str], str] = {}
        self._pending: set[tuple[str, str]] = set()

    def provider(self, provider_id: str) -> Provider | None:
        return next((p for p in self.providers if p.id == provider_id), None)

    def remember(self, provider_id: str, places: Iterable[Place]) -> None:
        """A search answer: what it says about favourites is the newest."""
        self._latest[provider_id] = {p.id: p for p in places}
        for place in self._latest[provider_id].values():
            if self.favourites.contains(provider_id, place.id):
                self._places[(provider_id, place.id)] = place
                self._failed.pop((provider_id, place.id), None)

    def place(self, entry: Favourite) -> Place | None:
        """The provider's place for the favourite in this run, None when not known."""
        found = self._places.get(entry.key) or self._latest.get(entry.provider, {}).get(entry.id)
        if found is not None:
            self._places[entry.key] = found
        return found

    def shown(self) -> list[Shown]:
        """Every favourite, sorted by name."""
        rows = [self._shown(entry) for entry in self.favourites.entries()]
        return sorted(rows, key=lambda s: (s.title.casefold(), s.entry.provider, s.entry.id))

    def pins(self) -> list[tuple[str, Place]]:
        """(provider id, place) of every favourite whose position is known."""
        return [(s.entry.provider, s.place) for s in self.shown() if s.place is not None]

    def _shown(self, entry: Favourite) -> Shown:
        provider = self.provider(entry.provider)
        place = self.place(entry)
        if place is not None:
            return Shown(entry, provider, place, place.name, None, True)
        if entry.name:
            title = entry.name
        elif provider is not None:
            title = f"Place from {provider.name}"
        else:
            title = "Unknown place"
        return Shown(entry, provider, stored_place(entry, provider, title), title, self._note(entry, provider), False)

    def _note(self, entry: Favourite, provider: Provider | None) -> str | None:
        if provider is None:
            return UNKNOWN_PROVIDER_TEXT
        if needs_key(provider, self.keys):
            return key_missing_text(provider)
        if provider.id not in set(self.enabled()):
            return switched_off_text(provider)
        if entry.key in self._pending:
            return LOADING_TEXT
        reason = self._failed.get(entry.key)
        if reason == "offline":
            return OFFLINE_TEXT
        if reason == "gone":
            return gone_text(provider)
        if reason == "allowance":
            return allowance_text(provider)
        if reason is not None:
            return FAILED_TEXT
        return None

    def fetch_missing(self) -> int:
        """Ask the providers for every favourite still without details;
        returns how many calls started."""
        enabled = set(self.enabled())
        started = 0
        for entry in self.favourites.entries():
            key = entry.key
            if key in self._pending or self.place(entry) is not None or self._failed.get(key) == "gone":
                continue
            provider = self.provider(entry.provider)
            details = getattr(provider, "details", None)
            if provider is None or details is None or provider.id not in enabled or not ready(provider, self.keys):
                continue
            free = getattr(provider, "free_details_per_month", None)
            if usage.allowance_left(self.store.searches_this_month(usage_id(provider.id)), free) == 0:
                self._failed[key] = "allowance"
                continue
            if free is not None:
                # Counted before the call: a call that reaches the provider is billed.
                self.store.count_search(usage_id(provider.id))
            self._pending.add(key)
            started += 1
            tasks.run(_details, lambda outcome, _error, k=key: self._done(k, outcome), provider, entry.id)
        if started:
            log.info("fetching details of %d favourites", started)
            self.on_change()
        return started

    def _done(self, key: tuple[str, str], outcome) -> None:
        self._pending.discard(key)
        place, reason = outcome if outcome is not None else (None, "failed")
        if place is not None and self.favourites.contains(*key):
            self._places[key] = place
            self._failed.pop(key, None)
        elif reason is not None:
            self._failed[key] = reason
        self.on_change()


def _details(provider: Provider, place_id: str) -> tuple[Place | None, str | None]:
    """(place, None) or (None, reason): returned, not raised, so the worker
    does not log a traceback for an expected failure."""
    try:
        return provider.details(place_id), None
    except NetworkError:
        return None, "offline"
    except PlaceGone:
        return None, "gone"
    except NoKey:
        return None, "key"
    except SearchCancelled:
        return None, "failed"
    except ProviderError as error:
        log.info("details of %s failed: %s", provider.id, type(error).__name__)
        return None, "failed"
    except Exception:
        log.exception("details of %s broke", provider.id)
        return None, "failed"
