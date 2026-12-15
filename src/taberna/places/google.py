"""Google Places API (New): Text Search in the visible map area.

The owner's private test provider (docs/decisions/google-test-provider.md):
Google's terms for a billing address in the EEA do not allow its ratings
next to a non-Google map (docs/provider-terms.md), so the app says so where
the provider is switched on. Each search is one Text Search call with the
rating fields (Enterprise SKU, 1,000 free calls a month); the key check
asks for place ids only (IDs Only SKU, no charge).
"""

import json
from collections.abc import Callable

from taberna.places.place import BoundingBox, Place, Position
from taberna.places.provider import (
    Cancellable,
    KeyHelp,
    KeyRejected,
    NetworkError,
    NoKey,
    ProviderError,
    QuotaExceeded,
    SearchCancelled,
)

URL = "https://places.googleapis.com/v1/places:searchText"
SEARCH_FIELDS = ",".join(
    "places." + field
    for field in (
        "id",
        "displayName",
        "location",
        "rating",
        "userRatingCount",
        "formattedAddress",
        "googleMapsUri",
        "primaryType",
    )
)
CHECK_FIELDS = "places.id"
# At most 20 places per call; the app asks for one page only.
PAGE_SIZE = 20
# The app's categories as Google's Table A types and a matching query
# (Text Search needs a query; the type filter keeps it strict).
CATEGORIES = {
    "restaurant": ("restaurant", "restaurant"),
    "cafe": ("cafe", "cafe"),
    "bar": ("bar", "bar"),
    "bakery": ("bakery", "bakery"),
    "shop": ("shop", "store"),
}
# Without a category the search asks for restaurants, the common case.
DEFAULT_CATEGORY = "restaurant"
_TYPE_TO_CATEGORY = {google_type: name for name, (_, google_type) in CATEGORIES.items()}

# (status, body) of a POST; raises NetworkError or SearchCancelled itself.
Transport = Callable[[str, dict[str, str], bytes, Cancellable | None], tuple[int, bytes]]


class GoogleProvider:
    """Google Places with the user's own key; `key_source(id)` gives it."""

    id = "google"
    name = "Google"
    attribution = "Ratings from Google"
    requires_key = True
    categories = tuple(CATEGORIES)
    # Searches with ratings that cost nothing each month (Enterprise SKU).
    free_searches_per_month = 1000
    key_help = KeyHelp(
        text="A Google Cloud API key with the Places API (New) enabled. Google asks "
        "for a billing account; 1,000 searches with ratings a month are free. "
        "Test only: Google's terms do not allow its ratings next to this map in the EEA.",
        link_label="Get a Key at Google Cloud",
        url="https://developers.google.com/maps/documentation/places/web-service/get-api-key",
    )

    def __init__(self, key_source: Callable[[str], str | None], transport: Transport | None = None):
        self._key_source = key_source
        self._transport = transport or _soup_transport

    def check_key(self, key: str) -> None:
        body = {"textQuery": "restaurant", "pageSize": 1}
        self._post(key, CHECK_FIELDS, body, None)

    def search(
        self,
        box: BoundingBox,
        category: str | None,
        cancellable: Cancellable | None = None,
    ) -> list[Place]:
        key = self._key_source(self.id)
        if not key:
            raise NoKey(f"Add your own {self.name} key in the Preferences.")
        query, google_type = CATEGORIES[category or DEFAULT_CATEGORY]
        body = {
            "textQuery": query,
            "includedType": google_type,
            "strictTypeFiltering": True,
            "pageSize": PAGE_SIZE,
            "locationRestriction": {
                "rectangle": {
                    "low": {"latitude": box.south, "longitude": box.west},
                    "high": {"latitude": box.north, "longitude": box.east},
                }
            },
        }
        data = self._post(key, SEARCH_FIELDS, body, cancellable)
        places = []
        for row in data.get("places", []):
            place = _place(row, category)
            if place is not None:
                places.append(place)
        return places

    def _post(self, key: str, fields: str, body: dict, cancellable: Cancellable | None) -> dict:
        if cancellable is not None and cancellable.is_cancelled():
            raise SearchCancelled()
        headers = {
            "X-Goog-Api-Key": key,
            "X-Goog-FieldMask": fields,
            "Accept": "application/json",
        }
        status, raw = self._transport(URL, headers, json.dumps(body).encode(), cancellable)
        try:
            data = json.loads(raw or b"{}")
        except ValueError:
            data = None
        if status == 200 and isinstance(data, dict):
            return data
        raise _error(status, data)


def _place(row: dict, category: str | None) -> Place | None:
    """One result as a Place; None when Google left out what a pin needs."""
    location = row.get("location") or {}
    name = (row.get("displayName") or {}).get("text")
    if not row.get("id") or not name or "latitude" not in location:
        return None
    rating = row.get("rating")
    return Place(
        id=f"google:{row['id']}",
        name=name,
        position=Position(location["latitude"], location["longitude"]),
        rating=float(rating) if rating is not None else None,
        count=int(row.get("userRatingCount") or 0),
        category=category or _TYPE_TO_CATEGORY.get(row.get("primaryType", ""), DEFAULT_CATEGORY),
        address=row.get("formattedAddress", ""),
        provider=GoogleProvider.name,
        url=row.get("googleMapsUri", ""),
    )


def _error(status: int, data) -> ProviderError:
    """The error for a failed call; Google's message is meant for developers,
    so it is passed on (it never contains the key)."""
    error = data.get("error", {}) if isinstance(data, dict) else {}
    message = error.get("message") or f"Google answered {status}."
    reasons = {
        detail.get("reason")
        for detail in error.get("details", [])
        if isinstance(detail, dict)
    }
    if "API_KEY_INVALID" in reasons or status == 401:
        return KeyRejected("Google did not accept the key.")
    if status == 429 or error.get("status") == "RESOURCE_EXHAUSTED":
        return QuotaExceeded(f"Google's limit for this key is used up: {message}")
    if status == 403:
        # API not enabled, billing off, or the key is restricted.
        return KeyRejected(f"Google refused the key: {message}")
    if status >= 500 or not error:
        return NetworkError(f"Google could not answer ({status}).")
    return ProviderError(message)


def _soup_transport(url, headers, body, cancellable):
    """POST through phosh_toolkit.http, reading the body of errors too."""
    from gi.repository import Gio

    from phosh_toolkit import http
    from taberna import USER_AGENT

    gio_cancellable = cancellable if isinstance(cancellable, Gio.Cancellable) else None
    try:
        status, _headers, stream = _client(USER_AGENT).open(
            "POST", url, headers, body, "application/json", gio_cancellable
        )
        chunks = []
        try:
            while True:
                chunk = stream.read_bytes(65536, gio_cancellable)
                if chunk.get_size() == 0:
                    break
                chunks.append(chunk.get_data())
        finally:
            stream.close(None)
    except http.HttpError as error:
        if error.kind == http.CANCELLED:
            raise SearchCancelled() from None
        raise NetworkError(str(error)) from None
    except Exception as error:  # GLib.Error while reading
        if gio_cancellable is not None and gio_cancellable.is_cancelled():
            raise SearchCancelled() from None
        raise NetworkError(getattr(error, "message", "") or "The connection broke.") from None
    return status, b"".join(chunks)


_CLIENT = None


def _client(user_agent):
    global _CLIENT
    if _CLIENT is None:
        from phosh_toolkit import http

        _CLIENT = http.Client(user_agent)
    return _CLIENT
