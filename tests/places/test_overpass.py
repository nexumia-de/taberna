"""OpenStreetMap details: the query, the recorded answer (invented objects),
the choice of the object and the usage policy (one a second, cached, a pause)."""

import json
import threading
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs

import pytest

from taberna.places import BoundingBox, FakeProvider, Place, Position, overpass
from taberna.places.fake import OSM_DATA, recorded_osm_answer
from taberna.places.overpass import LookupFailed, OsmDetails, Overpass
from taberna.places.pacing import Cancelled

WORLD = BoundingBox(south=-90, west=-180, north=90, east=180)
SAMPLES = {place.name: place for place in FakeProvider().search(WORLD, None)}
SCHNITZEL = SAMPLES["Das Kleine Schnitzel"]
RAW = OSM_DATA.read_bytes()
EMPTY = b'{"elements": []}'


class Clock:
    def __init__(self):
        self.now = 100.0
        self.slept = []

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.slept.append(seconds)
        self.now += seconds


class Server:
    """Answers with (status, body) and keeps the requests; an exception is raised."""

    def __init__(self, *answers):
        self.answers = list(answers) or [(200, RAW)]
        self.requests = []

    def __call__(self, url, headers, body, cancellable):
        self.requests.append((url, headers, parse_qs(body.decode())["data"][0]))
        answer = self.answers[min(len(self.requests), len(self.answers)) - 1]
        if isinstance(answer, Exception):
            raise answer
        return answer


class Stopped:
    def is_cancelled(self):
        return True


def client(server):
    clock = Clock()
    return Overpass(server, clock, clock.sleep), clock


def at(place, metres_north):
    lat, lon = place.position
    return Position(lat + metres_north / 111_195, lon)


def objects(*elements):
    return overpass.parse(json.dumps({"elements": list(elements)}).encode())


def node(number, name, position, **tags):
    lat, lon = position
    tags = {"amenity": "restaurant", "name": name, **tags}
    return {"type": "node", "id": number, "lat": lat, "lon": lon, "tags": tags}


def test_the_fake_place_without_hours_gets_them_from_the_recorded_answer():
    assert SCHNITZEL.open_now is None and SCHNITZEL.opening_hours is None
    found = Overpass(Server()).details(SCHNITZEL, recorded=recorded_osm_answer)
    assert found == OsmDetails(
        "https://www.openstreetmap.org/node/900000001",
        "Mon: closed\nTue–Fri: 11:30–14:00, 17:30–22:00\nSat–Sun: 11:30–22:00",
        "https://example.org/kleines-schnitzel",
        "Partly accessible",
    )


def test_a_way_counts_with_its_centre_and_contact_website_stands_in():
    found = Overpass().details(SAMPLES["Café Pappelallee"], recorded=recorded_osm_answer)
    assert found.url == "https://www.openstreetmap.org/way/900000003"
    assert found.website == "https://www.example.org/pappelallee"
    assert found.wheelchair == "Accessible"


def test_hours_that_cannot_be_parsed_are_shown_as_written():
    found = Overpass().details(SAMPLES["Weltladen Brücke"], recorded=recorded_osm_answer)
    assert found.opening_hours == 'Mo-Fr 10:00-18:00 "during school holidays by appointment"'
    assert found.website is None and found.wheelchair is None


def test_another_name_at_the_same_door_is_no_match():
    assert Overpass().details(SAMPLES["Bar Quelle"], recorded=recorded_osm_answer) is None


def test_the_query_asks_for_named_objects_within_50_metres_of_the_place_only(monkeypatch):
    monkeypatch.delenv(overpass.ENV_VAR)
    server = Server()
    client(server)[0].details(SCHNITZEL)
    ((url, _headers, text),) = server.requests
    # Not overpass-api.de, whose policy discourages such apps (#130).
    assert url == "https://overpass.private.coffee/api/interpreter"
    assert "nwr(around:50,48.508930,9.052830)[\"name\"]" in text
    assert text.startswith("[out:json][timeout:10];") and text.endswith("out center;")
    # The position is all that leaves the device: no name, no rating.
    assert "Schnitzel" not in text


def test_the_nearest_matching_object_wins_and_far_ones_never_match():
    near = node(1, "Kleines Schnitzel", at(SCHNITZEL, 20), wheelchair="yes")
    nearer = node(2, "Das kleine Schnitzel", at(SCHNITZEL, 5), wheelchair="no")
    far = node(3, "Das Kleine Schnitzel", at(SCHNITZEL, 60), wheelchair="yes")
    assert overpass.choose(SCHNITZEL, objects(near, nearer, far)).wheelchair == "Not accessible"
    assert overpass.choose(SCHNITZEL, objects(far)) is None
    assert overpass.choose(SCHNITZEL, []) is None


def test_another_kind_of_business_with_a_similar_name_is_no_match():
    adler = replace(SCHNITZEL, name="Restaurant Adler", category="restaurant")
    pharmacy = node(1, "Adler Apotheke", at(adler, 5), amenity="pharmacy", opening_hours="24/7")
    books = node(2, "Adler Bücher", at(adler, 5), amenity=None, shop="books")
    restaurant = node(3, "Adler", at(adler, 25))
    assert overpass.choose(adler, objects(pharmacy, books)) is None
    assert overpass.choose(adler, objects(pharmacy, books, restaurant)).url.endswith("/3")
    shop = replace(adler, name="Adler Apotheke", category="shop")
    assert overpass.choose(shop, objects(restaurant, pharmacy)).url.endswith("/1")
    assert overpass.choose(shop, objects(restaurant)) is None


@pytest.mark.parametrize(
    "tags",
    [
        {"amenity": "cafe"},
        {"amenity": None, "shop": "bakery"},
        {"amenity": None, "shop": "books; coffee"},
        {"amenity": None, "craft": "bakery"},
    ],
)
def test_places_to_eat_and_food_shops_go_by_each_others_category(tags):
    """A bakery with tables is a café for one source and a shop for the other."""
    for category in ("cafe", "bakery", "restaurant", "bar"):
        place = replace(SCHNITZEL, category=category)
        assert overpass.choose(place, objects(node(1, place.name, place.position, **tags))) is not None


def test_a_place_without_a_known_category_matches_every_kind():
    place = replace(SCHNITZEL, category="")
    assert overpass.choose(place, objects(node(1, place.name, place.position, amenity="pharmacy"))) is not None


def test_the_same_name_wins_over_a_nearer_name_that_only_contains_it():
    adler = replace(SCHNITZEL, name="Adler", category="restaurant")
    garden = node(1, "Adler Biergarten am Fluss", at(adler, 5), amenity="biergarten")
    same = node(2, "Gasthaus Adler", at(adler, 30))
    assert overpass.choose(adler, objects(garden, same)).url.endswith("/2")


def test_a_place_several_providers_know_is_matched_too():
    merged = replace(SCHNITZEL, entries=(SCHNITZEL, replace(SCHNITZEL, id="s", provider="Second sample")))
    assert overpass.choose(merged, overpass.parse(RAW)).url.endswith("/900000001")


@pytest.mark.parametrize(
    "tags",
    [{"amenity": "parking"}, {"amenity": None, "highway": "bus_stop"}, {"amenity": None, "shop": "vacant"}],
)
def test_a_car_park_a_bus_stop_or_an_empty_shop_with_the_name_is_no_match(tags):
    assert objects(node(1, SCHNITZEL.name, SCHNITZEL.position, **tags)) == []


def test_objects_the_app_cannot_use_are_left_out():
    good = node(1, "Good", (48.0, 9.0))
    broken = [
        "text",
        {"type": "node", "id": 2},
        {**good, "id": "3/../../user"},
        {**good, "type": "area"},
        {**good, "lat": None},
        {**good, "type": "way"},
        node(4, " ", (48.0, 9.0)),
    ]
    assert [place.id for place, _tags in objects(*broken, good)] == ["node/1"]


@pytest.mark.parametrize(
    ("value", "address"),
    [
        ("https://example.org/a", "https://example.org/a"),
        ("http://example.org", "http://example.org"),
        ("www.example.org", "https://www.example.org"),
        ("www.müller.example", "https://www.müller.example"),
        ("https://a.example;https://b.example", "https://a.example"),
        ("javascript:alert(1)", None),
        ("file:///etc/passwd", None),
        ("https://", None),
        ("http://[broken", None),
        ("see our page", None),
        ("https://example.org/a\nb", None),
        ("", None),
    ],
)
def test_only_web_addresses_are_websites(value, address):
    assert overpass.web_address(value) == address


def test_an_unknown_wheelchair_value_is_left_out():
    found = overpass.choose(SCHNITZEL, objects(node(1, SCHNITZEL.name, SCHNITZEL.position, wheelchair="maybe")))
    assert found == OsmDetails("https://www.openstreetmap.org/node/1")


def test_the_same_place_is_asked_once_and_requests_are_a_second_apart():
    server = Server()
    overpass_client, clock = client(server)
    first = overpass_client.details(SCHNITZEL)
    assert overpass_client.details(SCHNITZEL) == first
    assert len(server.requests) == 1 and clock.slept == []
    overpass_client.details(SAMPLES["Bar Quelle"])
    assert len(server.requests) == 2 and sum(clock.slept) == pytest.approx(overpass.MIN_INTERVAL)


def test_the_memory_keeps_only_the_last_answers():
    server = Server((200, EMPTY))
    overpass_client, _clock = client(server)
    for metres in range(overpass.CACHE_SIZE + 1):
        overpass_client.details(replace(SCHNITZEL, position=at(SCHNITZEL, metres)))
    asked = len(server.requests)
    overpass_client.details(SCHNITZEL)
    assert len(server.requests) == asked + 1


@pytest.mark.parametrize("status", [429, 504])
def test_after_a_refusal_the_server_is_left_alone_for_a_minute(status):
    server = Server((status, b"busy"), (200, RAW))
    overpass_client, clock = client(server)
    with pytest.raises(LookupFailed, match=f"^status {status}$"):
        overpass_client.details(SCHNITZEL)
    with pytest.raises(LookupFailed, match="waiting"):
        overpass_client.details(SCHNITZEL)
    assert len(server.requests) == 1
    clock.now += overpass.PAUSE
    assert overpass_client.details(SCHNITZEL).wheelchair == "Partly accessible"


@pytest.mark.parametrize(
    ("answer", "text"),
    [
        ((400, b"bad query"), "status 400"),
        ((200, b"<html>"), "unreadable answer"),
        ((200, b"[]"), "incomplete answer"),
        ((200, b'{"elements": [], "remark": "runtime error: Query timed out"}'), "incomplete answer"),
        (TimeoutError("48.50893,9.05283 timed out"), "no answer"),
    ],
)
def test_a_failure_names_the_status_only_and_is_asked_again_next_time(answer, text):
    server = Server(answer, (200, RAW))
    overpass_client, _clock = client(server)
    with pytest.raises(LookupFailed) as failed:
        overpass_client.details(SCHNITZEL)
    assert str(failed.value) == text
    assert overpass_client.details(SCHNITZEL) is not None


def test_a_closed_page_sends_no_request():
    server = Server()
    with pytest.raises(Cancelled):
        client(server)[0].details(SCHNITZEL, Stopped())
    assert server.requests == []


def test_a_request_the_page_cancelled_says_so():
    with pytest.raises(Cancelled):
        client(Server(Cancelled()))[0].details(SCHNITZEL)


def test_the_recorded_answer_never_reaches_the_server():
    server = Server()
    client(server)[0].details(SCHNITZEL, recorded=recorded_osm_answer)
    assert server.requests == []


def test_the_request_names_the_app_and_carries_the_query_as_a_form(monkeypatch):
    pytest.importorskip("gi")
    from taberna import USER_AGENT

    seen = {}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            seen.update(self.headers.items())
            seen["body"] = self.rfile.read(int(self.headers["Content-Length"])).decode()
            self.send_response(200)
            self.end_headers()
            self.wfile.write(RAW)

        def log_message(self, *_):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.handle_request, daemon=True).start()
    monkeypatch.setenv(overpass.ENV_VAR, f"http://127.0.0.1:{server.server_port}/api/interpreter")
    assert Overpass().details(SCHNITZEL).wheelchair == "Partly accessible"
    server.server_close()
    assert seen["User-Agent"] == USER_AGENT and "@" not in USER_AGENT
    assert seen["Content-Type"] == "application/x-www-form-urlencoded"
    assert parse_qs(seen["body"])["data"] == [overpass.query(SCHNITZEL.position)]


def test_place_has_no_osm_fields_by_default():
    place = Place("x", "X", Position(0, 0), None, 0, "", "", "p", "")
    assert (place.opening_hours, place.website, place.wheelchair) == (None, None, None)
