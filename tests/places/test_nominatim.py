"""Place search by name: the request, the answer and the usage policy (one a second, cached)."""

import json
from urllib.parse import parse_qs, urlsplit

import pytest

from taberna.places import nominatim
from taberna.places.nominatim import FoundPlace, Geocoder, PlaceSearchError
from taberna.places.place import BoundingBox

MUNICH = BoundingBox(south=48.06, west=11.36, north=48.25, east=11.72)
ROWS = [
    {
        "lat": "48.1371436",
        "lon": "11.5753989",
        "name": "Marienplatz",
        "display_name": "Marienplatz, Altstadt-Lehel, München, Bayern, 80331, Deutschland",
        "boundingbox": ["48.1321436", "48.1421436", "11.5703989", "11.5803989"],
    },
    {"lat": "52.52", "lon": "13.40", "name": "", "display_name": "Berlin, Deutschland"},
    {"lat": "x", "lon": "13.40", "name": "Broken"},
    {"name": "No position"},
    "not a row",
]


def query(url):
    return {key: value[0] for key, value in parse_qs(urlsplit(url).query).items()}


def test_the_server_comes_from_the_environment_then_the_setting_then_osm():
    assert nominatim.server_url("", {}) == "https://nominatim.openstreetmap.org"
    assert nominatim.server_url(" https://geo.example/ ", {}) == "https://geo.example"
    env = {nominatim.ENV_VAR: "http://127.0.0.1:9"}
    assert nominatim.server_url("https://geo.example", env) == "http://127.0.0.1:9"


def test_the_language_comes_from_the_locale():
    assert nominatim.language(["de_DE.UTF-8", "de_DE", "de", "C"]) == "de-DE,de"
    assert nominatim.language(["C"]) is None


def test_the_request_prefers_the_visible_area_without_limiting_to_it():
    url = nominatim.search_url("https://geo.example", " Marienplatz ", MUNICH, "de")
    assert url.startswith("https://geo.example/search?")
    params = query(url)
    assert params["q"] == "Marienplatz"
    assert params["format"] == "jsonv2"
    assert params["limit"] == str(nominatim.LIMIT)
    # left, top, right, bottom; rounded so that a slightly moved map hits the cache.
    assert params["viewbox"] == "11.36,48.25,11.72,48.06"
    assert "bounded" not in params
    assert params["accept-language"] == "de"
    assert "viewbox" not in query(nominatim.search_url("https://geo.example", "x", None, None))


def test_a_map_at_street_level_still_gives_an_area_with_a_size():
    # Nominatim answers HTTP 400 when two sides are equal (seen live on 2026-12-22).
    street = BoundingBox(south=48.1361, west=11.5751, north=48.1382, east=11.5789)
    west, north, east, south = map(
        float, query(nominatim.search_url("https://geo.example", "x", street, None))["viewbox"].split(",")
    )
    assert west <= street.west < street.east <= east and west < east
    assert south <= street.south < street.north <= north and south < north


def test_a_city_is_a_settlement_and_a_state_or_a_square_is_not():
    rows = [{**ROWS[0], "addresstype": kind} for kind in ("city", "town", "state", "pedestrian")]
    places = nominatim.parse(json.dumps([*rows, ROWS[0]]).encode())
    assert [place.settlement for place in places] == [True, True, False, False, False]


def test_the_answer_gives_name_rest_of_the_address_position_and_area():
    places = nominatim.parse(json.dumps(ROWS).encode())
    assert places == [
        FoundPlace(
            "Marienplatz",
            "Altstadt-Lehel, München, Bayern, 80331, Deutschland",
            48.1371436,
            11.5753989,
            BoundingBox(south=48.1321436, west=11.5703989, north=48.1421436, east=11.5803989),
        ),
        # Without a name the first part of the address is the name.
        FoundPlace("Berlin", "Deutschland", 52.52, 13.40, None),
    ]


@pytest.mark.parametrize("raw", [b"<html>", b'{"error": "x"}'])
def test_an_unreadable_answer_is_an_error(raw):
    with pytest.raises(PlaceSearchError):
        nominatim.parse(raw)


class Clock:
    def __init__(self):
        self.now = 100.0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


def geocoder(answers, clock=None):
    """A Geocoder on a fake clock; the last answer repeats."""
    clock = clock or Clock()
    calls = []

    def transport(url, headers, cancellable):
        calls.append((url, headers, clock.now))
        answer = answers.pop(0) if len(answers) > 1 else answers[0]
        if isinstance(answer, Exception):
            raise answer
        return answer

    return Geocoder(transport, clock=clock, sleep=clock.sleep), calls


def test_requests_are_at_least_a_second_apart():
    clock = Clock()
    coder, calls = geocoder([(200, b"[]")], clock)
    coder.search("https://geo.example/search?q=a")
    clock.now += 0.3
    coder.search("https://geo.example/search?q=b")
    assert [time for _, _, time in calls] == [100.0, pytest.approx(101.0)]
    assert calls[0][1] == {"Accept": "application/json"}


def test_the_same_search_again_comes_from_memory():
    coder, calls = geocoder([(200, json.dumps(ROWS[:1]).encode())])
    first = coder.search("https://geo.example/search?q=a")
    assert coder.search("https://geo.example/search?q=a") == first
    assert len(calls) == 1


def test_the_memory_keeps_only_the_latest_searches():
    coder, calls = geocoder([(200, b"[]")])
    for n in range(nominatim.CACHE_SIZE + 1):
        coder.search(f"https://geo.example/search?q={n}")
    coder.search("https://geo.example/search?q=0")
    assert len(calls) == nominatim.CACHE_SIZE + 2


@pytest.mark.parametrize(
    ("answer", "text"),
    [
        ((429, b""), "refused"),
        ((403, b""), "refused"),
        ((500, b""), r"\(500\)"),
        (OSError("offline"), "internet connection"),
    ],
)
def test_failures_are_errors_for_the_user_and_not_kept(answer, text):
    coder, calls = geocoder([answer, (200, b"[]")])
    with pytest.raises(PlaceSearchError, match=text):
        coder.search("https://geo.example/search?q=a")
    assert coder.search("https://geo.example/search?q=a") == []
    assert len(calls) == 2


class Cancellable:
    def __init__(self, cancelled=False):
        self.cancelled = cancelled

    def is_cancelled(self):
        return self.cancelled


def test_a_cancelled_search_asks_nothing():
    coder, calls = geocoder([(200, b"[]")])
    with pytest.raises(nominatim.Cancelled):
        coder.search("https://geo.example/search?q=a", Cancellable(True))
    assert calls == []


def test_a_search_cancelled_while_it_waits_asks_nothing():
    clock = Clock()
    coder, calls = geocoder([(200, b"[]")], clock)
    coder.search("https://geo.example/search?q=a")
    cancellable = Cancellable()

    def sleep(seconds):
        cancellable.cancelled = True
        clock.sleep(seconds)

    coder._pace._sleep = sleep
    with pytest.raises(nominatim.Cancelled):
        coder.search("https://geo.example/search?q=b", cancellable)
    assert len(calls) == 1


def test_a_cancelled_transport_is_a_cancelled_search():
    coder, _ = geocoder([nominatim.Cancelled()])
    with pytest.raises(nominatim.Cancelled):
        coder.search("https://geo.example/search?q=a")
