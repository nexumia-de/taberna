"""What each favourite can show, and fetching what it may not keep
(for the Favourites page `ui/favourites_page.py` and the map's pins).

A favourite keeps only what its provider's terms allow
(`store/favourites.py`); its rating, address and, for Google, even its
name and position come from the provider again. They are taken from the
last search where it found the place, else fetched by id
(`Provider.details`) when the Favourites page or the map needs them:
when the page opens and after a search. Fetched places stay in memory
for this run only, like search results, and each favourite is fetched
at most once per run unless it failed for lack of a connection or a key,
or the user asks again (`forget_failures`). A favourite with the ids of
several providers is asked of each of them and shows their combined
rating, like the result list (`rating/merged.py`).
"""

import logging
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, replace
from datetime import datetime
from typing import NamedTuple

from phosh_toolkit import tasks

from taberna.places.place import Place
from taberna.places.provider import (
    KeyRejected,
    NetworkError,
    NoKey,
    PlaceGone,
    Provider,
    ProviderError,
    QuotaExceeded,
    SearchCancelled,
)
from taberna.rating.merged import merged_place
from taberna.store import usage
from taberna.store.favourites import Favourite, Favourites, Key
from taberna.ui.key_request import needs_key, ready

log = logging.getLogger("taberna.favourites")

LOADING_TEXT = "Loading details…"
OFFLINE_TEXT = "Details need a connection"
FAILED_TEXT = "Details not available"
UNKNOWN_PROVIDER_TEXT = "Its provider is no longer offered"

# Why a favourite has no details: "offline", "key" (none yet), "refused"
# (the key), "quota" (the provider's own limit), "allowance" (the free
# calls the app keeps to), "gone" or "failed".
# Asked again by itself; the others only after `forget_failures`.
ASKED_AGAIN = ("offline", "key", "allowance")
# These concern the provider, not one place: the others are not asked.
STOPS = ("offline", "key", "refused", "quota")


def key_missing_text(provider: Provider) -> str:
    return f"{provider.name} key missing"


def key_refused_text(provider: Provider) -> str:
    return f"{provider.name} did not accept the key"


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

    `place` is what its providers gave in this run, else a place made of
    the stored name and position; None when not even the position is
    known. `provider_id` is the provider of the place's first source and
    `attributions` name every provider whose data it shows. `complete`
    says the place came from a provider. `note` says why details are
    missing, None when nothing is, and `provider` whom it is about.
    """

    entry: Favourite
    provider: Provider | None
    place: Place | None
    title: str
    note: str | None
    complete: bool
    provider_id: str
    attributions: tuple[str, ...] = ()


class Given(NamedTuple):
    """What a provider said about a place in this run, and when."""

    place: Place
    fetched: datetime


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
        # The wall clock; tests replace it.
        self.clock: Callable[[], datetime] = datetime.now
        # (provider id, place id): favourites the provider gave in this run.
        self._places: dict[Key, Given] = {}
        # Every place of the provider's last search, for a place starred later.
        self._latest: dict[str, dict[str, Given]] = {}
        self._failed: dict[Key, str] = {}
        self._pending: set[Key] = set()

    def provider(self, provider_id: str) -> Provider | None:
        return next((p for p in self.providers if p.id == provider_id), None)

    def remember(self, provider_id: str, places: Iterable[Place]) -> None:
        """A search answer: what it says about favourites is the newest."""
        now = self.clock()
        self._latest[provider_id] = {p.id: Given(p, now) for p in places}
        for place_id, given in self._latest[provider_id].items():
            if self.favourites.contains(provider_id, place_id):
                self._places[(provider_id, place_id)] = given
                self._failed.pop((provider_id, place_id), None)

    def _found(self, key: Key) -> Place | None:
        """What the provider said about this place in this run, None when not known."""
        given = self._given(key)
        if given is None:
            return None
        self._places[key] = given
        return given.place

    def _given(self, key: Key) -> Given | None:
        # The last search first: it is newer than what an earlier one or a fetch gave.
        return self._latest.get(key[0], {}).get(key[1]) or self._places.get(key)

    def fetched(self, place: Place) -> datetime | None:
        """When the oldest of the answers behind the place came; None when
        no provider gave it in this run."""
        ids = {p.name: p.id for p in self.providers}
        given = [self._given((ids.get(s.provider, ""), s.id)) for s in place.sources]
        return min((g.fetched for g in given if g is not None), default=None)

    def shown(self) -> list[Shown]:
        """Every favourite, sorted by name."""
        enabled = set(self.enabled())
        rows = [self._shown(entry, enabled) for entry in self.favourites.entries()]
        return sorted(rows, key=lambda s: (s.title.casefold(), s.entry.provider, s.entry.id))

    def pins(self) -> list[tuple[str, Place]]:
        """(provider id, place) of every favourite whose position is known."""
        return [(s.provider_id, s.place) for s in self.shown() if s.place is not None]

    def attributions(self) -> str:
        """The attribution of every provider whose data the pins show."""
        return " · ".join(dict.fromkeys(text for s in self.shown() for text in s.attributions))

    def _shown(self, entry: Favourite, enabled: set[str]) -> Shown:
        found = [(self.provider(key[0]), key[0], p) for key in entry.keys if (p := self._found(key)) is not None]
        if len(found) > 1:
            # Together only what the providers' terms allow to combine.
            found = [f for f in found if getattr(f[0], "combinable", False)] or found[:1]
        if found:
            place = merged_place([p for _provider, _id, p in found])
            provider, provider_id, _ = next(f for f in found if f[2] is place.sources[0])
            attributions = tuple(p.attribution for p, _id, _place in found if p is not None)
            return Shown(entry, provider, place, place.name, None, True, provider_id, attributions)
        provider = self.provider(entry.provider)
        if entry.name:
            title = entry.name
        elif provider is not None:
            title = f"Place from {provider.name}"
        else:
            title = "Unknown place"
        place = stored_place(entry, provider, title)
        about = self._note_key(entry, enabled)
        provider = self.provider(about[0])
        return Shown(entry, provider, place, title, self._note(about, provider, enabled), False, entry.provider)

    def _note_key(self, entry: Favourite, enabled: set[str]) -> Key:
        """The id the note is about: one being fetched, else the first of a
        provider that is switched on, else the first."""
        on = [key for key in entry.keys if key[0] in enabled and self.provider(key[0]) is not None]
        return next((key for key in on if key in self._pending), next(iter(on), entry.key))

    def _note(self, key: Key, provider: Provider | None, enabled: set[str]) -> str | None:
        if provider is None:
            return UNKNOWN_PROVIDER_TEXT
        # Before the key: a switched-off provider needs none.
        if provider.id not in enabled:
            return switched_off_text(provider)
        if needs_key(provider, self.keys):
            return key_missing_text(provider)
        if key in self._pending:
            return LOADING_TEXT
        reason = self._failed.get(key)
        if reason == "offline":
            return OFFLINE_TEXT
        if reason == "refused":
            return key_refused_text(provider)
        if reason == "gone":
            return gone_text(provider)
        if reason == "allowance":
            return allowance_text(provider)
        if reason is not None:
            return FAILED_TEXT
        return None

    def fetch_missing(self) -> int:
        """Ask the providers for every favourite still without details;
        returns how many ids are being fetched now.

        Each provider is asked for one place first and for the others only
        once it answered: without a connection or with a refused key a long
        list costs one call of the free allowance, not one per favourite."""
        enabled = set(self.enabled())
        waiting: dict[str, list[Key]] = {}
        for key in (key for entry in self.favourites.entries() for key in entry.keys):
            if key in self._pending or self._found(key) is not None:
                continue
            if self._failed.get(key, "offline") not in ASKED_AGAIN:
                continue
            if self._askable(key[0], enabled):
                waiting.setdefault(key[0], []).append(key)
        started = 0
        for first, *rest in waiting.values():
            if self._ask(first, rest):
                started += 1 + len(rest)
        if started:
            log.info("fetching details of %d ids", started)
        if waiting:
            self.on_change()
        return started

    def forget_failures(self) -> None:
        """After a key or provider changed, or when the user asks: the next
        `fetch_missing` asks again, except for places that are gone."""
        self._failed = {key: reason for key, reason in self._failed.items() if reason == "gone"}

    def _askable(self, provider_id: str, enabled: set[str]) -> bool:
        provider = self.provider(provider_id)
        return (
            provider is not None
            and getattr(provider, "details", None) is not None
            and provider_id in enabled
            and ready(provider, self.keys)
        )

    def _ask(self, key: Key, rest: Sequence[Key] = ()) -> bool:
        """Fetch one favourite; `rest` waits for its answer. False when the
        free allowance is used up."""
        provider = self.provider(key[0])
        free = getattr(provider, "free_details_per_month", None)
        if usage.allowance_left(self.store.searches_this_month(usage_id(provider.id)), free) == 0:
            self._fail([key, *rest], "allowance")
            return False
        if free is not None:
            # Counted before the call: a call that reaches the provider is billed.
            self.store.count_search(usage_id(provider.id))
        self._pending.update([key, *rest])
        tasks.run(_details, lambda outcome, _error: self._done(key, rest, outcome), provider, key[1])
        return True

    def _fail(self, keys: Iterable[Key], reason: str) -> None:
        for key in keys:
            self._pending.discard(key)
            self._failed[key] = reason

    def _done(self, key: Key, rest: Sequence[Key], outcome) -> None:
        place, reason = outcome if outcome is not None else (None, "failed")
        self._pending.discard(key)
        if place is not None:
            self._places[key] = Given(place, self.clock())
            self._failed.pop(key, None)
        else:
            self._fail([key], reason)
        self._ask_rest(rest, reason)
        self.on_change()

    def _ask_rest(self, rest: Sequence[Key], reason: str | None) -> None:
        """The favourites that waited for the first answer, which failed for `reason`."""
        self._pending.difference_update(rest)
        # A search may have found some of them, or the user removed them, meanwhile.
        rest = [key for key in rest if self.favourites.contains(*key) and self._found(key) is None]
        if not rest or not self._askable(rest[0][0], set(self.enabled())):
            return
        if reason in STOPS:
            self._fail(rest, reason)
        elif reason == "failed":
            # Maybe only that place: the next one tells.
            self._ask(rest[0], rest[1:])
        else:
            for key in rest:
                self._ask(key)


def _details(provider: Provider, place_id: str) -> tuple[Place | None, str | None]:
    """(place, None) or (None, reason): returned, not raised, so the worker
    does not log a traceback for an expected failure."""
    try:
        # Google may answer with a renewed id; the favourite keeps the one it has.
        return replace(provider.details(place_id), id=place_id), None
    except NetworkError:
        return None, "offline"
    except PlaceGone:
        return None, "gone"
    except NoKey:
        return None, "key"
    except KeyRejected:
        return None, "refused"
    except QuotaExceeded:
        return None, "quota"
    except SearchCancelled:
        return None, "failed"
    except ProviderError as error:
        log.info("details of %s failed: %s", provider.id, type(error).__name__)
        return None, "failed"
    except Exception:
        log.exception("details of %s broke", provider.id)
        return None, "failed"
