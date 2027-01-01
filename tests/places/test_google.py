"""Google Places (New) Text Search against recorded-shape answers (no network)."""

import json

import pytest

from taberna.places import BoundingBox, KeyRejected, NetworkError, NoKey, QuotaExceeded, SearchCancelled
from taberna.places.google import CHECK_FIELDS, SEARCH_FIELDS, URL, GoogleProvider

KEY = "AIza-test-key"
BOX = BoundingBox(south=50.47, west=12.30, north=50.49, east=12.34)
# The shape of a Text Search answer (Place resource fields); every place is invented.
ANSWER = {
    "places": [
        {
            "id": "ChIJ-invented-1",
            "displayName": {"text": "Café Lindenblüte", "languageCode": "de"},
            "location": {"latitude": 50.48, "longitude": 12.32},
            "rating": 4.6,
            "userRatingCount": 312,
            "formattedAddress": "Marktstraße 1, 08209 Auerbach, Germany",
            "googleMapsUri": "https://maps.google.com/?cid=1",
            "primaryType": "cafe",
            "currentOpeningHours": {"openNow": True, "weekdayDescriptions": ["Monday: 8:00 AM – 6:00 PM"]},
            "priceLevel": "PRICE_LEVEL_MODERATE",
        },
        {
            "id": "ChIJ-invented-2",
            "displayName": {"text": "Neue Bäckerei"},
            "location": {"latitude": 50.481, "longitude": 12.321},
            "primaryType": "bakery",
        },
        {"id": "ChIJ-no-location", "displayName": {"text": "Lost"}},
    ]
}


class Transport:
    def __init__(self, status=200, body=ANSWER):
        self.status = status
        self.body = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.calls = []

    def __call__(self, url, headers, body, cancellable):
        self.calls.append((url, headers, json.loads(body)))
        return self.status, self.body


def provider(transport, key=KEY):
    return GoogleProvider(lambda _id: key, transport)


def test_search_asks_for_the_visible_rectangle_with_the_rating_fields():
    transport = Transport()
    provider(transport).search(BOX, "cafe")
    url, headers, body = transport.calls[0]
    assert url == URL
    assert headers["X-Goog-Api-Key"] == KEY
    assert headers["X-Goog-FieldMask"] == SEARCH_FIELDS
    assert " " not in SEARCH_FIELDS
    assert "places.rating" in SEARCH_FIELDS and "places.userRatingCount" in SEARCH_FIELDS
    assert body["includedType"] == "cafe" and body["strictTypeFiltering"] is True
    assert body["pageSize"] == 20
    assert body["locationRestriction"]["rectangle"] == {
        "low": {"latitude": 50.47, "longitude": 12.30},
        "high": {"latitude": 50.49, "longitude": 12.34},
    }


def test_shops_are_google_stores():
    transport = Transport()
    provider(transport).search(BOX, "shop")
    assert transport.calls[0][2]["includedType"] == "store"


def test_results_become_places_and_incomplete_ones_are_left_out():
    places = provider(Transport()).search(BOX, None)
    assert [p.name for p in places] == ["Café Lindenblüte", "Neue Bäckerei"]
    first, second = places
    assert first.rating == 4.6 and first.count == 312
    assert first.url == "https://maps.google.com/?cid=1"
    assert first.provider == "Google" and first.category == "cafe"
    assert first.id == "google:ChIJ-invented-1"
    assert second.rating is None and second.count == 0 and second.category == "bakery"
    assert (first.open_now, first.price) == (True, 2)
    # Google leaves out currentOpeningHours and priceLevel when it does not know them.
    assert (second.open_now, second.price) == (None, None)
    # The place page shows Google's own hours; only without them OpenStreetMap is asked.
    assert (first.opening_hours, second.opening_hours) == ("Monday: 8:00 AM – 6:00 PM", None)


def test_opening_hours_and_price_cost_no_more_than_the_rating():
    # Both are Text Search Enterprise fields, like rating and userRatingCount
    # (docs/data-sources.md, "Opening hours and price level").
    fields = SEARCH_FIELDS.split(",")
    assert "places.currentOpeningHours" in fields and "places.priceLevel" in fields
    assert GoogleProvider.offers_open_now and GoogleProvider.offers_price


@pytest.mark.parametrize(
    ("row", "open_now", "price"),
    [
        ({"currentOpeningHours": {"openNow": False}, "priceLevel": "PRICE_LEVEL_VERY_EXPENSIVE"}, False, 4),
        ({"currentOpeningHours": {}, "priceLevel": "PRICE_LEVEL_FREE"}, None, 1),
        ({"currentOpeningHours": {"openNow": "yes"}, "priceLevel": "PRICE_LEVEL_UNSPECIFIED"}, None, None),
        ({"priceLevel": "PRICE_LEVEL_INEXPENSIVE"}, None, 1),
        ({"priceLevel": "PRICE_LEVEL_EXPENSIVE"}, None, 3),
        ({"priceLevel": "SOMETHING_NEW"}, None, None),
    ],
)
def test_open_now_and_price_levels(row, open_now, price):
    base = {"id": "x", "displayName": {"text": "X"}, "location": {"latitude": 50.48, "longitude": 12.32}}
    (place,) = provider(Transport(body={"places": [{**base, **row}]})).search(BOX, "cafe")
    assert (place.open_now, place.price) == (open_now, price)


def test_an_empty_answer_is_no_places():
    assert provider(Transport(body={})).search(BOX, "bar") == []


def test_without_a_key_nothing_is_sent():
    transport = Transport()
    with pytest.raises(NoKey):
        provider(transport, key=None).search(BOX, "cafe")
    assert transport.calls == []


def test_a_cancelled_search_sends_nothing():
    class Cancelled:
        def is_cancelled(self):
            return True

    transport = Transport()
    with pytest.raises(SearchCancelled):
        provider(transport).search(BOX, "cafe", Cancelled())
    assert transport.calls == []


def test_the_key_check_asks_for_ids_only():
    transport = Transport(body={"places": [{"id": "x"}]})
    provider(transport).check_key("other-key")
    _url, headers, body = transport.calls[0]
    assert headers["X-Goog-FieldMask"] == CHECK_FIELDS == "places.id"
    assert headers["X-Goog-Api-Key"] == "other-key"
    assert body["pageSize"] == 1


def _google_error(code, status, message, reason=None):
    error = {"code": code, "status": status, "message": message}
    if reason:
        error["details"] = [{"@type": "type.googleapis.com/google.rpc.ErrorInfo", "reason": reason}]
    return {"error": error}


@pytest.mark.parametrize(
    ("status", "body", "kind"),
    [
        (400, _google_error(400, "INVALID_ARGUMENT", "API key not valid.", "API_KEY_INVALID"), KeyRejected),
        (403, _google_error(403, "PERMISSION_DENIED", "Places API (New) has not been used.", "SERVICE_DISABLED"), KeyRejected),
        (429, _google_error(429, "RESOURCE_EXHAUSTED", "Quota exceeded."), QuotaExceeded),
        (503, b"<html>unavailable</html>", NetworkError),
    ],
    ids=["invalid key", "api not enabled", "quota", "server down"],
)
def test_errors(status, body, kind):
    with pytest.raises(kind) as caught:
        provider(Transport(status, body)).search(BOX, "cafe")
    assert KEY not in str(caught.value)


def test_a_refused_key_says_why():
    body = _google_error(403, "PERMISSION_DENIED", "Billing is not enabled.", "BILLING_DISABLED")
    with pytest.raises(KeyRejected, match="Billing is not enabled"):
        provider(Transport(403, body)).check_key(KEY)


def test_the_provider_tells_the_user_about_the_terms_and_the_free_allowance():
    google = provider(Transport())
    assert google.requires_key and google.free_searches_per_month == 1000
    assert "EEA" in google.key_help.text
    assert google.key_help.url.startswith("https://developers.google.com/")


class GetTransport:
    def __init__(self, status=200, body=None):
        self.status = status
        self.body = json.dumps(body if body is not None else ANSWER["places"][0]).encode()
        self.calls = []

    def __call__(self, url, headers, body, cancellable):
        self.calls.append((url, headers, body))
        return self.status, self.body


def test_details_ask_for_one_place_by_id_with_the_search_fields():
    from taberna.places.google import DETAILS_FIELDS, DETAILS_URL

    transport = GetTransport()
    place = provider(transport).details("google:ChIJ-invented-1")
    url, headers, body = transport.calls[0]
    # A GET without a body; the field mask without the "places." prefix.
    assert url == DETAILS_URL + "ChIJ-invented-1" and body is None
    assert headers["X-Goog-FieldMask"] == DETAILS_FIELDS
    assert DETAILS_FIELDS.split(",") == [f.removeprefix("places.") for f in SEARCH_FIELDS.split(",")]
    assert place.id == "google:ChIJ-invented-1" and place.rating == 4.6
    assert GoogleProvider.free_details_per_month == 1000


def test_details_of_a_place_google_no_longer_knows():
    from taberna.places.provider import PlaceGone

    gone = GetTransport(404, {"error": {"code": 404, "message": "Not found", "status": "NOT_FOUND"}})
    with pytest.raises(PlaceGone):
        provider(gone).details("google:ChIJ-gone")
    transport = GetTransport()
    with pytest.raises(PlaceGone):
        provider(transport).details("google:../places:searchText")
    assert transport.calls == []


def test_a_details_id_from_a_changed_file_stays_one_path_segment():
    from taberna.places.google import DETAILS_URL

    transport = GetTransport()
    provider(transport).details("google:a?b#c")
    assert transport.calls[0][0] == DETAILS_URL + "a%3Fb%23c"


def test_details_without_a_key_send_nothing():
    transport = GetTransport()
    with pytest.raises(NoKey):
        provider(transport, key=None).details("google:ChIJ-invented-1")
    assert transport.calls == []
