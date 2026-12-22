"""The `geo:` URI (RFC 5870) that hands a place to a navigation app."""

from taberna.places.place import Position


def _degrees(value: float) -> str:
    # Six decimals are about 0.1 m; no exponent, no trailing zeros, no "-0".
    text = f"{value:.6f}".rstrip("0").rstrip(".")
    return "0" if text == "-0" else text


def coordinates(position: Position) -> str:
    """"48.137154,11.576124": WGS 84 latitude and longitude."""
    if not -90 <= position.latitude <= 90 or not -180 <= position.longitude <= 180:
        raise ValueError(f"{position} is not a position on the earth")
    return f"{_degrees(position.latitude)},{_degrees(position.longitude)}"


def geo_uri(position: Position) -> str:
    """"geo:48.137154,11.576124": WGS 84 latitude and longitude only.

    No name label: `?q=…(name)` is an Android convention that some Linux
    apps read as a search instead of a position (docs/architecture.md,
    "Place page").
    """
    return f"geo:{coordinates(position)}"
