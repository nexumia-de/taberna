"""The map widget against a local tile server: attribution, user agent, errors, position."""

import pytest

gi = pytest.importorskip("gi")
try:
    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
    gi.require_version("Shumate", "1.0")
    gi.require_version("Soup", "3.0")
except ValueError:
    pytest.skip("GTK, libadwaita or libshumate typelibs missing", allow_module_level=True)

from gi.repository import Adw, GLib, Gtk, Shumate  # noqa: E402

import taberna  # noqa: E402
from taberna.map.state import ViewState, ViewStore  # noqa: E402
from tile_server import serve  # noqa: E402

# Never a live server: a view that is not shown asks for nothing anyway.
NO_TILES = "http://127.0.0.1:9/{z}/{x}/{y}.png"


@pytest.fixture
def tile_server():
    """Serves blank tiles; see tests/tile_server.py for what it records."""
    server = serve()
    yield server
    server.shutdown()


@pytest.fixture(scope="module")
def adw():
    Adw.init()


def _show(view):
    window = Gtk.Window(child=view, default_width=360, default_height=720)
    window.present()
    return window


def _wait(condition, seconds=10):
    context = GLib.MainContext.default()
    end = GLib.get_monotonic_time() + seconds * 1_000_000
    while not condition() and GLib.get_monotonic_time() < end:
        context.iteration(False)
    return condition()


def _make(tmp_path, url):
    from taberna.map.view import MapView

    # The tile cache stays in the test's directory, not in the user's.
    return MapView(ViewStore(tmp_path), url, str(tmp_path / "cache"))


def test_attribution_names_openstreetmap(adw, tmp_path):
    view = _make(tmp_path, NO_TILES)
    source = view.simple_map.get_map_source()
    assert source.get_license() == "© OpenStreetMap contributors"
    assert source.get_license_uri() == "https://www.openstreetmap.org/copyright"
    # Shown as a link to the copyright page instead of libshumate's plain text.
    assert not view.simple_map.get_license().get_visible()
    assert view.attribution.get_visible()
    assert view.attribution.get_text() == "© OpenStreetMap contributors"
    assert 'href="https://www.openstreetmap.org/copyright"' in view.attribution.get_label()


def test_tiles_load_and_the_user_agent_names_the_app(adw, tmp_path, tile_server):
    view = _make(tmp_path, tile_server.url)
    results = []
    view.connect("tile-result", lambda _, ok: results.append(ok))
    window = _show(view)
    assert _wait(lambda: True in results)
    assert tile_server.agents
    assert all(a.startswith(f"Taberna/{taberna.VERSION} ") for a in tile_server.agents)
    window.destroy()


def test_tiles_come_from_the_cache_after_the_first_download(adw, tmp_path, tile_server):
    first = _make(tmp_path, tile_server.url)
    results = []
    first.connect("tile-result", lambda _, ok: results.append(ok))
    window = _show(first)
    assert _wait(lambda: len(results) >= 4)
    _wait(lambda: False, seconds=1)  # let the cache store the last tiles
    window.destroy()

    # A tile asked for again would fail now and be reported.
    tile_server.status = 503
    second = _make(tmp_path, tile_server.url)
    again = []
    second.connect("tile-result", lambda _, ok: again.append(ok))
    window = _show(second)
    _wait(lambda: False, seconds=2)
    window.destroy()
    # Tiles from the cache are not reported, so they cannot hide the banner.
    assert again == []
    assert len(tile_server.paths) == len(set(tile_server.paths))


def test_an_error_answer_is_a_failed_tile(adw, tmp_path, tile_server):
    tile_server.status = 503
    view = _make(tmp_path, tile_server.url)
    results = []
    view.connect("tile-result", lambda _, ok: results.append(ok))
    window = _show(view)
    assert _wait(lambda: False in results)
    assert True not in results
    window.destroy()


def test_an_invalid_tile_url_is_a_failed_tile(adw, tmp_path):
    view = _make(tmp_path, "file:///nonexistent/{z}/{x}/{y}.png")
    results = []
    view.connect("tile-result", lambda _, ok: results.append(ok))
    window = _show(view)
    assert _wait(lambda: False in results)
    window.destroy()


def test_unreachable_tiles_are_reported(adw, tmp_path):
    # Nothing listens on the discard port: the same failure as being offline.
    view = _make(tmp_path, "http://127.0.0.1:9/{z}/{x}/{y}.png")
    results = []
    view.connect("tile-result", lambda _, ok: results.append(ok))
    window = _show(view)
    assert _wait(lambda: False in results)
    assert True not in results
    window.destroy()


def test_a_move_seen_twice_in_one_frame_still_loads_tiles(adw, tmp_path):
    """Issue #93: libshumate looks at the map's speed twice at one frame time
    and then never asks for the tiles; here the first look is put into the
    frame of the second one."""
    view = _make(tmp_path, "file:///nonexistent/{z}/{x}/{y}.png")
    results = []
    view.connect("tile-result", lambda _, ok: results.append(ok))
    window = _show(view)
    assert _wait(lambda: False in results)
    _wait(lambda: False, seconds=0.3)  # all tiles of the first place are in

    moved = []

    def before_paint(clock):
        if moved:
            return
        moved.append(clock.get_frame_time())
        results.clear()
        view.simple_map.get_viewport().set_location(-33.87, 151.21)
        # The map layer looks at the move in an idle callback: run it now.
        context = GLib.MainContext.default()
        while context.iteration(False):
            pass

    clock = window.get_frame_clock()
    clock.connect("before-paint", before_paint)
    view.simple_map.queue_draw()
    assert _wait(lambda: moved)
    assert _wait(lambda: False in results, seconds=3)
    window.destroy()


def test_main_page_shows_a_banner_only_while_tiles_fail(adw, tmp_path):
    from taberna.window import MainPage

    page = MainPage(_make(tmp_path, NO_TILES))
    assert not page.banner.get_revealed()
    page.map_view.emit("tile-result", False)
    assert page.banner.get_revealed()
    page.map_view.emit("tile-result", True)
    assert not page.banner.get_revealed()
    page.map_view.emit("tile-result", False)
    page.banner.emit("button-clicked")
    assert not page.banner.get_revealed()


def test_retry_keeps_the_zoom_limits(adw, tmp_path):
    view = _make(tmp_path, NO_TILES)
    view.set_source()
    viewport = view.simple_map.get_viewport()
    assert (viewport.get_min_zoom_level(), viewport.get_max_zoom_level()) == (2, 19)


def test_first_start_opens_on_germany(adw, tmp_path):
    simple_map = _make(tmp_path, NO_TILES).simple_map
    viewport = simple_map.get_viewport()
    assert (viewport.get_latitude(), viewport.get_longitude()) == pytest.approx((51.1657, 10.4515))
    assert viewport.get_zoom_level() == 6


def test_the_last_position_is_restored_and_saved(adw, tmp_path):
    ViewStore(tmp_path).save(ViewState(48.1374, 11.5755, 13))
    view = _make(tmp_path, NO_TILES)
    viewport = view.simple_map.get_viewport()
    assert (viewport.get_latitude(), viewport.get_longitude()) == pytest.approx((48.1374, 11.5755))
    assert viewport.get_zoom_level() == 13

    viewport.set_location(53.55, 9.99)
    viewport.set_zoom_level(15)
    view.save()
    assert ViewStore(tmp_path).load() == ViewState(53.55, 9.99, 15)


def test_closing_the_window_saves_the_position_at_once(adw, tmp_path):
    view = _make(tmp_path, NO_TILES)
    window = _show(view)
    view.simple_map.get_viewport().set_location(49.0, 9.0)
    window.destroy()
    assert ViewStore(tmp_path).load().latitude == pytest.approx(49.0)


def test_a_move_is_saved_after_a_short_delay(adw, tmp_path):
    view = _make(tmp_path, NO_TILES)
    view.simple_map.get_viewport().set_location(50.0, 8.0)
    assert not (tmp_path / "map.json").exists()
    assert _wait(lambda: (tmp_path / "map.json").exists(), seconds=5)
    assert ViewStore(tmp_path).load().latitude == pytest.approx(50.0)


def test_a_tap_on_the_map_ends_the_pin_selection(adw, tmp_path):
    from taberna.places import BoundingBox, FakeProvider

    view = _make(tmp_path, NO_TILES)
    places = FakeProvider().search(BoundingBox(-90, -180, 90, 180), None)
    view.pins.show("fake", places)
    view.pins.select(places[0])
    assert view.map_tap.get_widget() is view.simple_map.get_map()
    view.map_tap.emit("released", 1, 10.0, 10.0)
    assert view.pins.selected is None


def test_map_has_no_zoom_buttons_and_metric_scale(adw, tmp_path):
    simple_map = _make(tmp_path, NO_TILES).simple_map
    assert not simple_map.get_property("show-zoom-buttons")
    assert simple_map.get_scale().get_unit() == Shumate.Unit.METRIC


def test_a_zoomed_out_map_searches_a_valid_area():
    from taberna.map.view import clamp_box

    box = clamp_box(-95.0, -250.0, 95.0, 250.0)
    assert (box.south, box.west, box.north, box.east) == (-90.0, -180.0, 90.0, 180.0)
    box = clamp_box(48.5, 9.0, 48.6, 9.1)
    assert (box.south, box.west, box.north, box.east) == (48.5, 9.0, 48.6, 9.1)


def test_box_from_corners_of_a_rotated_map():
    """Issue #78: rotated 180 degrees, the top-left corner is the south-east;
    west must still be less than east and south less than north."""
    from taberna.map.view import box_from_corners

    # Top-left, top-right, bottom-left, bottom-right of a map turned upside down.
    corners = [(48.5, 9.1), (48.5, 9.0), (48.6, 9.1), (48.6, 9.0)]
    box = box_from_corners(corners)
    assert (box.south, box.west, box.north, box.east) == (48.5, 9.0, 48.6, 9.1)


def test_box_from_corners_covers_a_map_turned_45_degrees():
    from taberna.map.view import box_from_corners

    # Turned 45 degrees: each corner is the extreme of one direction only.
    corners = [(48.6, 9.05), (48.55, 9.1), (48.55, 9.0), (48.5, 9.05)]
    box = box_from_corners(corners)
    assert (box.south, box.west, box.north, box.east) == (48.5, 9.0, 48.6, 9.1)


def test_visible_box_of_a_rotated_map(adw, tmp_path):
    view = _make(tmp_path, NO_TILES)
    window = _show(view)
    try:
        _wait(lambda: view.simple_map.get_map().get_width() > 0)
        view.simple_map.get_viewport().set_rotation(3.0)
        box = view.visible_box()
        assert box.west < box.east
        assert box.south < box.north
    finally:
        window.destroy()
