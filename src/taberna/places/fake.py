"""A provider that answers from a recorded, invented data set.

For development, tests and screenshots: no network, no key
(docs/architecture.md, "Places").
"""

import json
from pathlib import Path

from taberna.places.place import BoundingBox, Place, Position
from taberna.places.provider import Cancellable, ProviderError, SearchCancelled

DATA = Path(__file__).with_name("fake-places.json")


def _load() -> list[Place]:
    places = []
    for row in json.loads(DATA.read_text(encoding="utf-8")):
        histogram = row.get("histogram")
        places.append(
            Place(
                id=row["id"],
                name=row["name"],
                position=Position(row["lat"], row["lon"]),
                rating=row["rating"],
                count=row["count"],
                category=row["category"],
                address=row["address"],
                provider=FakeProvider.name,
                url=row["url"],
                histogram=tuple(histogram) if histogram else None,
            )
        )
    return places


class FakeProvider:
    """Answers from `fake-places.json`; every place there is invented.

    `error` makes every search raise it, to try the error states of the
    UI without a real provider.
    """

    name = "Sample data"
    attribution = "Invented sample data, not real places"

    def __init__(self, error: ProviderError | None = None):
        self._places = _load()
        self._error = error
        self.categories = tuple(sorted({place.category for place in self._places}))

    def search(
        self,
        box: BoundingBox,
        category: str | None,
        cancellable: Cancellable | None = None,
    ) -> list[Place]:
        if cancellable is not None and cancellable.is_cancelled():
            raise SearchCancelled()
        if self._error is not None:
            # Drop the traceback of the last search, or it grows each time.
            raise self._error.with_traceback(None)
        return [
            place
            for place in self._places
            if box.contains(place.position) and category in (None, place.category)
        ]
