"""The Place model and the map area a search asks for."""

from collections.abc import Iterable
from dataclasses import dataclass
from typing import NamedTuple


# Price levels from cheap to very expensive, as `Place.price` holds them.
PRICE_LEVELS = (1, 2, 3, 4)


class Position(NamedTuple):
    latitude: float
    longitude: float


class BoundingBox(NamedTuple):
    """The visible map area, in degrees.

    `west` is greater than `east` when the area crosses the 180th
    meridian.
    """

    south: float
    west: float
    north: float
    east: float

    def contains(self, position: Position) -> bool:
        if not self.south <= position.latitude <= self.north:
            return False
        if self.west <= self.east:
            return self.west <= position.longitude <= self.east
        return position.longitude >= self.west or position.longitude <= self.east


@dataclass(frozen=True)
class Place:
    """One place as a provider reports it.

    `rating` is normalised to 0-5 (None: the provider has no rating) and
    `count` is the number of ratings behind it. `histogram` holds the
    count per star 1-5 where a provider gives it; nothing uses it in M1.
    `provider` is the provider's name and `url` the provider's own page
    for the place (docs/data-sources.md, "Rules for any provider").
    `open_now` is the provider's answer at search time (None: unknown)
    and `price` its price level from 1 (cheap) to 4 (very expensive),
    None when unknown (docs/rating.md, "Open now and price").
    `opening_hours` (text for people, one line per day or group of days),
    `website` and `wheelchair` (text for people) are what the provider
    says, None when it says nothing; the place page then looks them up in
    OpenStreetMap (`places/overpass.py`).

    A place several providers know holds each provider's own place in
    `entries` and their combined rating, count and histogram in its own
    fields (`rating/merged.py`); `id`, `name`, `provider` and `url` are
    then those of its first entry.
    """

    id: str
    name: str
    position: Position
    rating: float | None
    count: int
    category: str
    address: str
    provider: str
    url: str
    histogram: tuple[int, int, int, int, int] | None = None
    open_now: bool | None = None
    price: int | None = None
    opening_hours: str | None = None
    website: str | None = None
    wheelchair: str | None = None
    entries: tuple["Place", ...] = ()

    @property
    def sources(self) -> tuple["Place", ...]:
        """What each provider says about the place: its entries, or itself."""
        return self.entries or (self,)

    @property
    def keys(self) -> frozenset[tuple[str, str]]:
        """(provider name, place id) of every source."""
        return frozenset((s.provider, s.id) for s in self.sources)

    def __post_init__(self):
        if self.rating is not None and not 0 <= self.rating <= 5:
            raise ValueError(f"rating {self.rating} of {self.id} is outside 0-5")
        if self.count < 0:
            raise ValueError(f"count {self.count} of {self.id} is negative")
        if self.price is not None and self.price not in PRICE_LEVELS:
            raise ValueError(f"price {self.price} of {self.id} is outside 1-4")


def unique(places: Iterable[Place]) -> list[Place]:
    """One place per provider and id, at its first position, with its last entry.

    Pins and the result list both show a provider's answer through this,
    so they always hold the same places in the same order.
    """
    return list({(p.provider, p.id): p for p in places}.values())
