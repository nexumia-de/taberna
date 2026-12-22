"""The Place model and the map area a search asks for."""

from collections.abc import Iterable
from dataclasses import dataclass
from typing import NamedTuple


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

    def __post_init__(self):
        if self.rating is not None and not 0 <= self.rating <= 5:
            raise ValueError(f"rating {self.rating} of {self.id} is outside 0-5")
        if self.count < 0:
            raise ValueError(f"count {self.count} of {self.id} is negative")


def unique(places: Iterable[Place]) -> list[Place]:
    """One place per id, at its first position, with its last entry.

    Pins and the result list both show a provider's answer through this,
    so they always hold the same places in the same order.
    """
    return list({p.id: p for p in places}.values())
