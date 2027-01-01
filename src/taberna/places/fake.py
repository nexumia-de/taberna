"""Providers that answer from recorded, invented data sets.

For development, tests and screenshots: no network, no key
(docs/architecture.md, "Places").
"""

import json
from pathlib import Path

from taberna.places.place import BoundingBox, Place, Position
from taberna.places.provider import (
    Cancellable,
    KeyHelp,
    KeyRejected,
    PlaceGone,
    ProviderError,
    SearchCancelled,
)

DATA = Path(__file__).with_name("fake-places.json")
SECOND_DATA = Path(__file__).with_name("fake-places-2.json")
OSM_DATA = Path(__file__).with_name("fake-overpass.json")
# The only key the keyed fake provider accepts.
SAMPLE_KEY = "sample-key"


def recorded_osm_answer(url, headers, body, cancellable=None) -> tuple[int, bytes]:
    """An Overpass answer with invented objects near the sample places, so
    that nobody asks OpenStreetMap about places that do not exist."""
    return 200, OSM_DATA.read_bytes()


def _load(data: Path, provider: str) -> list[Place]:
    places = []
    for row in json.loads(data.read_text(encoding="utf-8")):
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
                provider=provider,
                url=row["url"],
                histogram=tuple(histogram) if histogram else None,
                open_now=row.get("open_now"),
                price=row.get("price"),
                opening_hours=row.get("opening_hours"),
                website=row.get("website"),
                wheelchair=row.get("wheelchair"),
            )
        )
    return places


class FakeProvider:
    """Answers from `fake-places.json`; every place there is invented.

    `error` makes every search raise it, to try the error states of the
    UI without a real provider. `requires_key` makes it behave like a
    provider with a key: the only key it accepts is `SAMPLE_KEY`.
    Like Foursquare's `sort=RATING`, it returns the best-rated places
    first and places without rating last. Its opening state is recorded,
    not computed from a clock, so tests and screenshots do not depend on
    the time of day; some places have no hours or no price, like real
    answers.
    """

    name = "Sample data"
    attribution = "Invented sample data, not real places"
    key_help = KeyHelp(
        text=f"Any real provider needs your own key. This sample provider accepts {SAMPLE_KEY}.",
        link_label="Sample Data Page",
        url="https://example.org/sample-data",
    )
    offers_open_now = True
    offers_price = True
    # Invented data under no terms: a favourite keeps its name and position.
    favourite_fields = ("name", "position")
    combinable = True
    # What `places/overpass.py` asks for this provider's places instead of the server.
    osm_transport = staticmethod(recorded_osm_answer)
    _data = DATA

    def __init__(self, error: ProviderError | None = None, requires_key: bool = False):
        self.id = "fake-key" if requires_key else "fake"
        self.requires_key = requires_key
        self._places = _load(self._data, type(self).name)
        self._error = error
        self.categories = tuple(sorted({place.category for place in self._places}))

    def check_key(self, key: str) -> None:
        if self._error is not None:
            raise self._error.with_traceback(None)
        if key != SAMPLE_KEY:
            raise KeyRejected("The sample provider only accepts " + SAMPLE_KEY + ".")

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
        found = [
            place
            for place in self._places
            if box.contains(place.position) and category in (None, place.category)
        ]
        return sorted(found, key=_best_first)

    def details(self, place_id: str, cancellable: Cancellable | None = None) -> Place:
        if cancellable is not None and cancellable.is_cancelled():
            raise SearchCancelled()
        if self._error is not None:
            raise self._error.with_traceback(None)
        place = next((p for p in self._places if p.id == place_id), None)
        if place is None:
            raise PlaceGone(f"{self.name} has no place {place_id}.")
        return place


class SecondFakeProvider(FakeProvider):
    """A second sample provider: it knows some of the first one's places
    under slightly different names and positions, with other ratings, and
    some only it knows. For trying places several providers know."""

    name = "Second sample"
    attribution = "More invented data, not real places"
    _data = SECOND_DATA

    def __init__(self, error: ProviderError | None = None):
        super().__init__(error)
        self.id = "fake-two"


def _best_first(place: Place) -> tuple[bool, float, int]:
    """The provider's own order: highest rating, then most ratings."""
    return (place.rating is None, -(place.rating or 0.0), -place.count)
