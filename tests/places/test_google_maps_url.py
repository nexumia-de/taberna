"""The URL the place page's "Open in Google Maps" opens."""

from urllib.parse import parse_qs, urlsplit

import pytest

from taberna.places.google_maps_url import google_maps_url
from taberna.places.place import Position

MUNICH = Position(48.137154, 11.576124)
BASE = "https://www.google.com/maps/search/?api=1&query="


@pytest.mark.parametrize(
    ("name", "position", "query"),
    [
        ("Rosa", MUNICH, "Rosa%2048.137154%2C11.576124"),
        ("Café Rosa", MUNICH, "Caf%C3%A9%20Rosa%2048.137154%2C11.576124"),
        ("", MUNICH, "48.137154%2C11.576124"),
        ("  \n ", MUNICH, "48.137154%2C11.576124"),
        (" Two\n Lines ", MUNICH, "Two%20Lines%2048.137154%2C11.576124"),
        ("Sydney", Position(-33.8567844, 151.0), "Sydney%20-33.856784%2C151"),
    ],
)
def test_the_query_is_the_name_and_the_coordinates(name, position, query):
    assert google_maps_url(name, position) == BASE + query


@pytest.mark.parametrize("name", ["Fish & Chips", "A=B?C#D", "50 % + 1/2", "寿司 🍣", 'Joe\'s "Bar"'])
def test_no_character_of_a_name_leaves_the_query(name):
    parts = urlsplit(google_maps_url(name, MUNICH))
    assert (parts.netloc, parts.path, parts.fragment) == ("www.google.com", "/maps/search/", "")
    assert parse_qs(parts.query) == {"api": ["1"], "query": [f"{name} 48.137154,11.576124"]}


def test_a_position_off_the_earth_is_refused():
    with pytest.raises(ValueError):
        google_maps_url("Rosa", Position(90.5, 0))
