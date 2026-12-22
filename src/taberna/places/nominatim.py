"""Finds places by name with Nominatim, OpenStreetMap's geocoder.

The usage policy of the public server (docs/data-sources.md, "Place
search"): at most one request a second, a User-Agent that names the app,
attribution, no search while typing, the server switchable without an
update, results cached. So a search runs only when the user presses
Enter, requests wait for each other, answers stay in memory for the
session, and the server comes from the settings.
"""

import json
import math
import os
import threading
import time
import urllib.parse
from collections import OrderedDict
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from taberna.places.place import BoundingBox

DEFAULT_SERVER = "https://nominatim.openstreetmap.org"
# Replaces the server for tests and screenshots (like TABERNA_TILE_URL).
ENV_VAR = "TABERNA_GEOCODER_URL"
LIMIT = 10
MIN_INTERVAL = 1.0  # seconds; the policy's absolute maximum is one request a second
CACHE_SIZE = 50
# `addresstype` of the places in which people look for restaurants: the
# map opens them close enough for a rating search (map/fit.py).
SETTLEMENTS = frozenset({"city", "town", "municipality"})
ATTRIBUTION = "© OpenStreetMap contributors"
ATTRIBUTION_URI = "https://www.openstreetmap.org/copyright"

# (status, body) of a GET; raises Cancelled, or anything else when there is no answer.
Transport = Callable[[str, dict[str, str], object], tuple[int, bytes]]


class PlaceSearchError(Exception):
    """A search that found nothing because of a problem; the text is for the user."""


class Cancelled(Exception):
    pass


@dataclass(frozen=True)
class FoundPlace:
    name: str
    # The rest of the address: district, town, country.
    detail: str
    latitude: float
    longitude: float
    # The place's extent, None when Nominatim gave none.
    area: BoundingBox | None
    settlement: bool = False


def server_url(setting: str, environ=os.environ) -> str:
    """The server to ask: the environment, the user's setting, else the public one."""
    url = environ.get(ENV_VAR, "").strip() or setting.strip() or DEFAULT_SERVER
    return url.rstrip("/")


def language(names: Sequence[str]) -> str | None:
    """An `accept-language` value from GLib.get_language_names(), e.g. "de-DE,de"."""
    tags = []
    for name in names:
        tag = name.split(".")[0].split("@")[0].replace("_", "-")
        if tag and tag not in ("C", "POSIX") and tag not in tags:
            tags.append(tag)
    return ",".join(tags) or None


def search_url(server: str, query: str, near: BoundingBox | None, accept_language: str | None) -> str:
    """The request for `query`, preferring places in `near` (not limited to it)."""
    params = {"q": query.strip(), "format": "jsonv2", "limit": str(LIMIT)}
    if near is not None:
        params["viewbox"] = _viewbox(near)
    if accept_language:
        params["accept-language"] = accept_language
    return f"{server}/search?{urllib.parse.urlencode(params)}"


def _viewbox(near: BoundingBox) -> str:
    """left,top,right,bottom in steps of about 1 km, so that a slightly
    moved map hits the cache. Rounded outwards: at street level all sides
    could round to one value, and Nominatim refuses an area without a
    size (HTTP 400)."""
    west, south = (math.floor(value * 100) / 100 for value in (near.west, near.south))
    east, north = (math.ceil(value * 100) / 100 for value in (near.east, near.north))
    return ",".join(f"{value:.2f}" for value in (west, north, east, south))


def parse(raw: bytes) -> list[FoundPlace]:
    """The places of a jsonv2 answer; rows without a position are left out."""
    try:
        rows = json.loads(raw or b"[]")
    except ValueError:
        raise PlaceSearchError("The place search gave an answer the app cannot read") from None
    if not isinstance(rows, list):
        raise PlaceSearchError("The place search gave an answer the app cannot read")
    places = []
    for row in rows:
        place = _place(row) if isinstance(row, dict) else None
        if place is not None:
            places.append(place)
    return places


def _place(row: dict) -> FoundPlace | None:
    try:
        latitude, longitude = float(row["lat"]), float(row["lon"])
    except (KeyError, TypeError, ValueError):
        return None
    parts = [part.strip() for part in str(row.get("display_name") or "").split(",") if part.strip()]
    name = str(row.get("name") or "").strip() or (parts[0] if parts else "")
    if not name:
        return None
    if parts and parts[0] == name:
        parts = parts[1:]
    return FoundPlace(
        name,
        ", ".join(parts),
        latitude,
        longitude,
        _area(row.get("boundingbox")),
        str(row.get("addresstype")) in SETTLEMENTS,
    )


def _area(box) -> BoundingBox | None:
    """Nominatim's [south, north, west, east] as a BoundingBox."""
    try:
        south, north, west, east = (float(value) for value in box)
    except (TypeError, ValueError):
        return None
    return BoundingBox(south=south, west=west, north=north, east=east)


class Geocoder:
    """Asks the server from a worker thread; one request at a time, a
    second apart, and an answer already given comes from memory."""

    def __init__(self, transport: Transport | None = None, clock=time.monotonic, sleep=time.sleep):
        self._transport = transport or _soup_transport
        self._clock = clock
        self._sleep = sleep
        self._lock = threading.Lock()
        self._last: float | None = None
        self._cache: OrderedDict[str, list[FoundPlace]] = OrderedDict()

    def search(self, url: str, cancellable=None) -> list[FoundPlace]:
        with self._lock:
            if url in self._cache:
                self._cache.move_to_end(url)
                return self._cache[url]
            self._wait(cancellable)
            self._last = self._clock()
            try:
                status, raw = self._transport(url, {"Accept": "application/json"}, cancellable)
            except Cancelled:
                raise
            except Exception:
                raise PlaceSearchError("Places cannot be searched now. Check the internet connection.") from None
            if status == 429 or status == 403:
                raise PlaceSearchError("The place search server refused the search. Try again later.")
            if status != 200:
                raise PlaceSearchError(f"The place search server could not answer ({status})")
            places = parse(raw)
            self._cache[url] = places
            while len(self._cache) > CACHE_SIZE:
                self._cache.popitem(last=False)
            return places

    def _wait(self, cancellable) -> None:
        """Sleep until MIN_INTERVAL has passed since the last request."""
        while self._last is not None:
            if cancellable is not None and cancellable.is_cancelled():
                raise Cancelled()
            left = self._last + MIN_INTERVAL - self._clock()
            if left <= 0:
                return
            self._sleep(min(left, 0.1))
        if cancellable is not None and cancellable.is_cancelled():
            raise Cancelled()


def _soup_transport(url, headers, cancellable):
    from taberna import fetch

    try:
        return fetch.fetch("GET", url, headers, None, "application/json", cancellable)
    except fetch.Cancelled:
        raise Cancelled() from None
