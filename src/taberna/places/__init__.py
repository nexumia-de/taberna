"""Places: the Place model, the Provider interface and the providers."""

from taberna.places.distance import distance_metres
from taberna.places.fake import FakeProvider, SecondFakeProvider
from taberna.places.matching import MergedPlace, match
from taberna.places.place import BoundingBox, Place, Position
from taberna.places.provider import (
    KeyHelp,
    KeyRejected,
    NetworkError,
    NoKey,
    PlaceGone,
    Provider,
    ProviderError,
    QuotaExceeded,
    SearchCancelled,
)
from taberna.places.registry import providers_from_environment

__all__ = [
    "BoundingBox",
    "FakeProvider",
    "KeyHelp",
    "KeyRejected",
    "MergedPlace",
    "NetworkError",
    "NoKey",
    "Place",
    "PlaceGone",
    "Position",
    "Provider",
    "ProviderError",
    "QuotaExceeded",
    "SearchCancelled",
    "SecondFakeProvider",
    "distance_metres",
    "match",
    "providers_from_environment",
]
