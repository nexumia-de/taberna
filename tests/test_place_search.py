"""Search Places: the page, moving the map, the server setting and the real request."""

import json
import time
from unittest import mock
from urllib.parse import parse_qs, urlsplit

import pytest

gi = pytest.importorskip("gi")
try:
    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
    gi.require_version("Soup", "3.0")
    gi.require_version("Shumate", "1.0")
except ValueError:
    pytest.skip("GTK, libadwaita or libshumate typelibs missing", allow_module_level=True)

from gi.repository import Adw, GLib, Gtk  # noqa: E402

import taberna  # noqa: E402
from taberna.places import nominatim  # noqa: E402
from taberna.places.place import BoundingBox  # noqa: E402
from taberna.store.settings import Store  # noqa: E402
from tile_server import serve  # noqa: E402

ROWS = [
    {
        "lat": "48.1371436",
        "lon": "11.5753989",
        "name": "Marienplatz",
        "display_name": "Marienplatz, Altstadt-Lehel, München, Deutschland",
        "boundingbox": ["48.1321436", "48.1421436", "11.5703989", "11.5803989"],
    },
    {"lat": "53.55", "lon": "9.99", "name": "Hamburg", "display_name": "Hamburg, Deutschland"},
]


@pytest.fixture(scope="module", autouse=True)
def adw():
    Adw.init()


def _wait(condition, seconds=5):
    context = GLib.MainContext.default()
    deadline = time.monotonic() + seconds
    while not condition() and time.monotonic() < deadline:
        context.iteration(False)
        time.sleep(0.01)
    assert condition()


def _geocoder(answer, urls=None):
    def transport(url, headers, cancellable):
        if urls is not None:
            urls.append(url)
        if isinstance(answer, Exception):
            raise answer
        return answer

    return nominatim.Geocoder(transport)


def _page(answer, urls=None, chosen=None):
    from taberna.ui.place_search import PlaceSearchPage

    return PlaceSearchPage(
        _geocoder(answer, urls),
        lambda: "https://geo.example",
        lambda: BoundingBox(48.0, 11.0, 48.5, 12.0),
        (chosen if chosen is not None else []).append,
    )


def test_the_page_starts_with_a_hint_and_an_empty_entry():
    page = _page((200, b"[]"))
    assert page.state == "hint"
    assert page.entry.get_text() == ""
    assert page.get_title() == "Search Places"


def test_an_empty_query_asks_nothing():
    urls = []
    page = _page((200, b"[]"), urls)
    page.search("   ")
    assert page.state == "hint" and urls == []


def test_enter_lists_the_places_with_the_osm_attribution_and_a_tap_chooses_one():
    urls, chosen = [], []
    page = _page((200, json.dumps(ROWS).encode()), urls, chosen)
    page.entry.set_text("Marienplatz")
    page.entry.emit("activate")
    _wait(lambda: page.state == "results")
    params = parse_qs(urlsplit(urls[0]).query)
    assert params["q"] == ["Marienplatz"] and params["viewbox"] == ["11.00,48.50,12.00,48.00"]
    rows = [page.list.get_row_at_index(i) for i in range(2)]
    assert [row.get_title() for row in rows] == ["Marienplatz", "Hamburg"]
    assert rows[0].get_subtitle() == "Altstadt-Lehel, München, Deutschland"
    assert "© OpenStreetMap contributors" in page.attribution.get_label()
    assert "https://www.openstreetmap.org/copyright" in page.attribution.get_label()
    page.list.emit("row-activated", rows[1])
    assert [place.name for place in chosen] == ["Hamburg"]


def test_typing_alone_asks_nothing():
    # Nominatim's policy forbids searching while typing.
    urls = []
    page = _page((200, b"[]"), urls)
    page.entry.set_text("Marien")
    page.entry.emit("search-changed")
    _wait(lambda: True)
    GLib.MainContext.default().iteration(False)
    assert urls == [] and page.state == "hint"


def test_no_places_and_a_failure_have_their_own_state():
    page = _page((200, b"[]"))
    page.search("Nowhere")
    _wait(lambda: page.state == "empty")
    page = _page(OSError("offline"))
    page.search("Munich")
    _wait(lambda: page.state == "error")
    assert "internet connection" in page.error_page.get_description()


def test_leaving_the_page_stops_the_search():
    page = _page((200, json.dumps(ROWS).encode()))
    page.search("Munich")
    page.cancel()
    assert page.state == "hint"
    _wait(lambda: True)
    for _ in range(50):
        GLib.MainContext.default().iteration(False)
        time.sleep(0.01)
    assert page.state == "hint"


def test_the_server_setting_is_used_and_an_old_settings_file_opens(tmp_path):
    path = tmp_path / "settings.json"
    # A file written before the setting existed.
    path.write_text('{"version": 1, "account": {"style": "dark", "providers": ["fake"]}}')
    store = Store(path)
    assert store.load().place_search_server == ""
    assert store.load().style == "dark" and store.load().providers == ["fake"]
    store.set_place_search_server(" https://geo.example ")
    assert Store(path).load().place_search_server == "https://geo.example"
    assert nominatim.server_url(Store(path).load().place_search_server, {}) == "https://geo.example"


def _entry_row(widget):
    if isinstance(widget, Adw.EntryRow):
        return widget
    child = widget.get_first_child()
    while child is not None:
        found = _entry_row(child)
        if found is not None:
            return found
        child = child.get_next_sibling()
    return None


def test_the_preferences_switch_the_server_and_empty_means_osm(tmp_path, keys):
    from taberna.ui import preferences

    store = Store(tmp_path / "settings.json")
    toasts = []
    with mock.patch.object(Adw.PreferencesDialog, "present"), mock.patch.object(
        Adw.PreferencesDialog, "add_toast", lambda _dialog, toast: toasts.append(toast.get_title())
    ):
        dialog = preferences.present(None, store, [], keys)
        row = _entry_row(dialog.get_visible_page())
        assert row.get_title() == "Server"
        assert row.get_text() == nominatim.DEFAULT_SERVER
        row.set_text("https://geo.example/")
        row.emit("apply")
        assert store.load().place_search_server == "https://geo.example"
        row.set_text("geo.example")
        row.emit("apply")
        assert toasts and store.load().place_search_server == "https://geo.example"
        row.set_text("")
        row.emit("apply")
        assert store.load().place_search_server == ""
        assert row.get_text() == nominatim.DEFAULT_SERVER


def _apply_button_shows(widget):
    if isinstance(widget, Gtk.Button) and widget.get_icon_name() == "adw-entry-apply-symbolic":
        return widget.get_mapped()
    child = widget.get_first_child()
    while child is not None:
        if _apply_button_shows(child):
            return True
        child = child.get_next_sibling()
    return False


def test_an_applied_server_does_not_offer_apply_again(tmp_path):
    from taberna.ui.preferences import place_search_group

    store = Store(tmp_path / "settings.json")
    group = place_search_group(store, lambda _toast: None)
    window = Adw.Window(content=group)
    window.present()
    row = _entry_row(group)
    _wait(row.get_mapped)
    row.grab_focus_without_selecting()
    # The slash is taken off, so the row's text changes while it is applied.
    row.set_text("https://geo.example/")
    _wait(lambda: _apply_button_shows(row))
    row.get_delegate().emit("activate")
    assert store.load().place_search_server == "https://geo.example"
    _wait(lambda: not _apply_button_shows(row))
    window.destroy()


def test_the_request_names_the_app_in_its_user_agent():
    server = serve()
    try:
        coder = nominatim.Geocoder()
        url = nominatim.search_url(f"http://127.0.0.1:{server.server_port}", "Munich", None, None)
        # The test server answers with a tile: not a place list.
        with pytest.raises(nominatim.PlaceSearchError):
            coder.search(url)
        assert server.agents == [taberna.USER_AGENT]
        assert server.paths[0].startswith("/search?q=Munich")
    finally:
        server.shutdown()
