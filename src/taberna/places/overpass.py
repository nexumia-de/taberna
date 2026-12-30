"""What OpenStreetMap knows about one place: opening hours, website and
wheelchair access, asked of the Overpass API.

One query for the named shops and restaurants within 50 m of the place,
only when its page opens and the provider lacks one of the three
(`ui/osm_details.py`). The object is chosen with the rules that match
places across providers (`matching.py`); without a match there is
nothing to show. Why this server and what its operator allows:
docs/decisions/osm-details-server.md.
"""

import json
import os
import re
import threading
import time
import urllib.parse
from collections import OrderedDict
from collections.abc import Callable
from dataclasses import dataclass

from taberna.places import opening_hours
from taberna.places.matching import MATCH_DISTANCE_METRES, match, normalised_name
from taberna.places.pacing import Cancelled, Pace
from taberna.places.place import Place, Position

NAME = "OpenStreetMap"
# Not overpass-api.de: its operators discourage apps that only use the data.
SERVER_HOST = "overpass.private.coffee"
SERVER = f"https://{SERVER_HOST}/api/interpreter"
OPERATOR = "Private.coffee"
# The operator's page about the server, with its privacy information.
OPERATOR_URL = f"https://{SERVER_HOST}/"
# Replaces the server for tests and screenshots (like TABERNA_GEOCODER_URL).
ENV_VAR = "TABERNA_OVERPASS_URL"
QUERY_TIMEOUT = 10  # seconds the server may work on the query
MIN_INTERVAL = 1.0  # seconds between two requests
PAUSE = 60.0  # seconds without requests after the server refused one
CACHE_SIZE = 50
# Kinds of places the app searches for. A car park, a bus stop or a square
# may carry the restaurant's name too, but not its hours.
AMENITIES = frozenset(
    "bar biergarten cafe fast_food food_court ice_cream nightclub pharmacy pub restaurant".split()
)
# The app's categories of places to eat or drink, and the shops and crafts
# that may be one: a bakery with tables is a café for one source and a
# shop for the other.
FOOD_CATEGORIES = frozenset("restaurant cafe bar bakery".split())
FOOD_SHOPS = frozenset(
    "alcohol bakery beverages butcher cheese chocolate coffee confectionery deli farm ice_cream "
    "pasta pastry seafood tea wine".split()
)
FOOD_CRAFTS = frozenset("bakery brewery caterer coffee_roaster confectionery distillery winery".split())
WHEELCHAIR = {"yes": "Accessible", "limited": "Partly accessible", "no": "Not accessible"}

_BARE_DOMAIN = re.compile(r"[\w-]+(\.[\w-]+)+(/\S*)?")

# (status, body) of a POST (url, headers, body, cancellable); raises
# Cancelled, or anything else when there is no answer.
Transport = Callable[[str, dict[str, str], bytes, object], tuple[int, bytes]]


class LookupFailed(Exception):
    """No usable answer. The text is for the log and names the status only."""


@dataclass(frozen=True)
class OsmDetails:
    """The values in words, None where OpenStreetMap has none, and the
    object's page on openstreetmap.org."""

    url: str
    opening_hours: str | None = None
    website: str | None = None
    wheelchair: str | None = None


def query(position: Position) -> str:
    """Overpass QL: named objects near the position with their centre."""
    around = f"around:{MATCH_DISTANCE_METRES},{position.latitude:.6f},{position.longitude:.6f}"
    return f'[out:json][timeout:{QUERY_TIMEOUT}];nwr({around})["name"][~"^(amenity|shop|craft)$"~"."];out center;'


def parse(raw: bytes) -> list[tuple[Place, dict[str, str]]]:
    """The answer's shops and restaurants as places, each with its tags."""
    try:
        data = json.loads(raw)
    except ValueError:
        raise LookupFailed("unreadable answer") from None
    elements = data.get("elements") if isinstance(data, dict) else None
    # A query that ran out of time answers 200 with a remark and part of the objects.
    if not isinstance(elements, list) or data.get("remark"):
        raise LookupFailed("incomplete answer")
    found = []
    for element in elements:
        entry = _entry(element) if isinstance(element, dict) else None
        if entry is not None:
            found.append(entry)
    return found


def _entry(element: dict) -> tuple[Place, dict[str, str]] | None:
    tags = element.get("tags")
    kind, number = element.get("type"), element.get("id")
    if not isinstance(tags, dict) or kind not in ("node", "way", "relation") or type(number) is not int:
        return None
    tags = {key: value.strip() for key, value in tags.items() if isinstance(value, str)}
    if not tags.get("name") or not _is_business(tags):
        return None
    point = element if kind == "node" else element.get("center") or {}
    try:
        position = Position(float(point["lat"]), float(point["lon"]))
    except (KeyError, TypeError, ValueError):
        return None
    object_id = f"{kind}/{number}"
    url = f"https://www.openstreetmap.org/{object_id}"
    return Place(object_id, tags["name"], position, None, 0, "", "", NAME, url), tags


def _is_business(tags: dict[str, str]) -> bool:
    return tags.get("amenity") in AMENITIES or tags.get("shop", "vacant") != "vacant" or "craft" in tags


def _is_kind(category: str, tags: dict[str, str]) -> bool:
    """Whether the object can be of the place's category. The names' rule
    alone takes "Adler Apotheke" for "Restaurant Adler" next door."""
    shops = {value.strip() for value in tags.get("shop", "").split(";")} - {"", "vacant"}
    amenity, craft = tags.get("amenity"), tags.get("craft")
    if category in FOOD_CATEGORIES:
        eats = amenity in AMENITIES and amenity != "pharmacy"
        return eats or bool(shops & FOOD_SHOPS) or craft in FOOD_CRAFTS
    if category == "shop":
        return bool(shops) or craft is not None or amenity == "pharmacy"
    return True


def choose(place: Place, found: list[tuple[Place, dict[str, str]]]) -> OsmDetails | None:
    """The details of the object that is the same place, None without one.
    The same name wins over a nearer one that is only similar."""
    tags_of = {candidate.id: tags for candidate, tags in found if _is_kind(place.category, tags)}
    candidates = [candidate for candidate, _ in found if candidate.id in tags_of]
    name = normalised_name(place.name)
    same_name = [candidate for candidate in candidates if normalised_name(candidate.name) == name]
    for group in (same_name, candidates):
        for merged in match([place, *group]):
            if merged.entries[0] is place and len(merged.entries) > 1:
                entry = merged.entries[1]
                return _details(entry.url, tags_of[entry.id])
    return None


def _details(url: str, tags: dict[str, str]) -> OsmDetails:
    hours = tags.get("opening_hours")
    return OsmDetails(
        url,
        opening_hours.in_words(hours) if hours else None,
        web_address(tags.get("website", "")) or web_address(tags.get("contact:website", "")),
        WHEELCHAIR.get(tags.get("wheelchair", "")),
    )


def web_address(value: str) -> str | None:
    """The first address of the tag if it is a web address, else None: it
    is opened from the app, so no other scheme passes."""
    first = value.split(";")[0].strip()
    if _BARE_DOMAIN.fullmatch(first):
        first = "https://" + first
    try:
        parts = urllib.parse.urlsplit(first)
    except ValueError:
        return None
    usable = parts.scheme in ("http", "https") and parts.netloc and not re.search(r"\s", first)
    return first if usable else None


class Overpass:
    """Asks the server from a worker thread: one request at a time, a second
    apart, none for a minute after a refusal; answers stay in memory."""

    def __init__(self, transport: Transport | None = None, clock=time.monotonic, sleep=time.sleep):
        self._transport = transport or _soup_transport
        self._clock = clock
        self._pace = Pace(MIN_INTERVAL, clock, sleep)
        self._lock = threading.Lock()
        self._paused_until: float | None = None
        self._cache: OrderedDict[str, list] = OrderedDict()

    def details(self, place: Place, cancellable=None, recorded: Transport | None = None) -> OsmDetails | None:
        """Blocks; raises LookupFailed or Cancelled. `recorded` answers
        instead of the server (the sample providers)."""
        text = query(place.position)
        if recorded is not None:
            return choose(place, _ask(recorded, text, cancellable)[1])
        with self._lock:
            if text not in self._cache:
                if self._paused_until is not None and self._clock() < self._paused_until:
                    raise LookupFailed("waiting after a refusal")
                self._pace.wait(cancellable)
                status, found = _ask(self._transport, text, cancellable)
                if found is None:
                    if status in (403, 406, 429, 504):
                        self._paused_until = self._clock() + PAUSE
                    raise LookupFailed(f"status {status}")
                self._cache[text] = found
            self._cache.move_to_end(text)
            while len(self._cache) > CACHE_SIZE:
                self._cache.popitem(last=False)
            found = self._cache[text]
        return choose(place, found)


def _ask(transport: Transport, text: str, cancellable) -> tuple[int, list | None]:
    """(status, objects); the objects are None unless the status is 200."""
    url = os.environ.get(ENV_VAR, "").strip() or SERVER
    body = urllib.parse.urlencode({"data": text}).encode()
    try:
        status, raw = transport(url, {"Accept": "application/json"}, body, cancellable)
    except Cancelled:
        raise
    except Exception:
        raise LookupFailed("no answer") from None
    return status, parse(raw) if status == 200 else None


def _soup_transport(url, headers, body, cancellable):
    from taberna import fetch

    try:
        return fetch.fetch("POST", url, headers, body, "application/x-www-form-urlencoded", cancellable)
    except fetch.Cancelled:
        raise Cancelled() from None
