"""One search over every switched-on provider, each in its own worker.

Results stay per provider: Foursquare-style terms forbid mixing one
provider's ratings with another's (docs/provider-terms.md), so nothing
here merges or ranks across providers. A new search cancels the last.
"""

import logging
from collections.abc import Callable, Sequence

from gi.repository import Gio
from phosh_toolkit import tasks

from taberna.places.place import BoundingBox, Place
from taberna.places.provider import Provider, ProviderError, QuotaExceeded, SearchCancelled
from taberna.store import usage

log = logging.getLogger("taberna.search")


class Search:
    """`on_result(provider, places, error)` runs on the main loop once per
    provider of a search that was not cancelled; exactly one of `places`
    and `error` is None."""

    def __init__(
        self,
        store,
        on_result: Callable[[Provider, list[Place] | None, ProviderError | None], None],
    ) -> None:
        self._store = store
        self._on_result = on_result
        self._cancellable: Gio.Cancellable | None = None
        self.pending = 0
        # True while run() hands out its answers that need no call.
        self.starting = False

    def run(self, providers: Sequence[Provider], box: BoundingBox, category: str | None) -> None:
        self.cancel()
        cancellable = self._cancellable = Gio.Cancellable()
        self.pending = 0
        self.starting = True
        for provider in providers:
            if category is not None and category not in provider.categories:
                # Nothing to ask: no call, nothing counted.
                self._on_result(provider, [], None)
                continue
            free = getattr(provider, "free_searches_per_month", None)
            used = self._store.searches_this_month(provider.id)
            if usage.allowance_left(used, free) == 0:
                self._on_result(
                    provider,
                    None,
                    QuotaExceeded(
                        f"The {free} free {provider.name} searches of this month are used up; "
                        "the next ones would cost money."
                    ),
                )
                continue
            if free is not None:
                # Counted before the call: a call that reaches the provider is billed.
                self._store.count_search(provider.id)
            self.pending += 1
            tasks.run(
                _search,
                lambda outcome, _error, p=provider: self._done(p, cancellable, outcome),
                provider,
                box,
                category,
                cancellable,
            )
        self.starting = False

    def cancel(self) -> None:
        if self._cancellable is not None:
            self._cancellable.cancel()
            self._cancellable = None

    def _done(self, provider: Provider, cancellable: Gio.Cancellable, outcome) -> None:
        if cancellable is not self._cancellable or cancellable.is_cancelled():
            return
        self.pending -= 1
        places, error = outcome
        if isinstance(error, SearchCancelled):
            return
        self._on_result(provider, places, error)


def _search(provider: Provider, box: BoundingBox, category: str | None, cancellable):
    """(places, None) or (None, error): returned, not raised, so the worker
    does not log a traceback for an expected failure."""
    try:
        return provider.search(box, category, cancellable), None
    except ProviderError as error:
        log.info("search of %s failed: %s", provider.id, type(error).__name__)
        return None, error
    except Exception:
        log.exception("search of %s broke", provider.id)
        return None, ProviderError(f"{provider.name} gave an answer the app cannot read.")
