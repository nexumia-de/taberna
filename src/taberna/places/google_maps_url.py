"""The Google Maps URL that shows a place there: a link out, no API, no
key (docs/provider-terms.md, variant C)."""

from urllib.parse import quote

from taberna.places.geo_uri import coordinates
from taberna.places.place import Position

SEARCH_URL = "https://www.google.com/maps/search/?api=1&query="


def google_maps_url(name: str, position: Position) -> str:
    """A search for the name at the position, or for the position alone without a name."""
    query = " ".join([*name.split(), coordinates(position)])
    return SEARCH_URL + quote(query, safe="")
