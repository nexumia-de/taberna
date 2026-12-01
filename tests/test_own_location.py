"""Own location: marker, centring and the "My Location" button, against a fake location source."""

import pytest

gi = pytest.importorskip("gi")
try:
    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
    gi.require_version("Shumate", "1.0")
except ValueError:
    pytest.skip("GTK, libadwaita or libshumate typelibs missing", allow_module_level=True)

from gi.repository import Adw, GLib, GObject, Gsk, Gtk  # noqa: E402

from taberna.map.state import ViewStore  # noqa: E402

NO_TILES = "http://127.0.0.1:9/{z}/{x}/{y}.png"
MUNICH = (48.1374, 11.5755)


class FakeLocation(GObject.Object):
    """The part of `phosh_toolkit.location.Location` the app uses, without a portal."""

    __gsignals__ = {
        "changed": (GObject.SignalFlags.RUN_FIRST, None, (float, float, float)),
        "failed": (GObject.SignalFlags.RUN_FIRST, None, (str,)),
    }

    def __init__(self):
        super().__init__()
        self.fix = None
        self.running = False
        self.starts = []
        self.stops = 0

    def start(self, window):
        if not self.running:
            self.running = True
            self.starts.append(window)

    def stop(self):
        self.running = False
        self.stops += 1

    def report(self, latitude, longitude, accuracy):
        self.fix = (latitude, longitude, accuracy)
        self.emit("changed", latitude, longitude, accuracy)

    def refuse(self, message):
        self.running = False
        self.emit("failed", message)


def _wait(condition, seconds=10):
    context = GLib.MainContext.default()
    end = GLib.get_monotonic_time() + seconds * 1_000_000
    while not condition() and GLib.get_monotonic_time() < end:
        context.iteration(False)
    return condition()


@pytest.fixture(scope="module", autouse=True)
def adw():
    Adw.init()


@pytest.fixture
def page(tmp_path):
    from taberna.map.view import MapView
    from taberna.window import MainPage

    source = FakeLocation()
    page = MainPage(MapView(ViewStore(tmp_path), NO_TILES, str(tmp_path / "cache")), lambda: source)
    page.source = source
    page.toast_titles = []
    page.centred = []
    page.map_view.center_on = lambda *position: page.centred.append(position)
    page.toasts.add_toast = lambda toast: page.toast_titles.append(toast.get_custom_title().get_label())
    return page


def _view(page):
    viewport = page.map_view.simple_map.get_viewport()
    return viewport.get_latitude(), viewport.get_longitude(), viewport.get_zoom_level()


def _tap(page):
    page.locate_button.emit("clicked")


def test_the_button_is_a_touch_sized_icon_button_with_a_label(page):
    button = page.locate_button
    assert button.get_icon_name() == "find-location-symbolic"
    assert button.get_tooltip_text() == "My Location"
    assert button.get_accessible_role() == Gtk.AccessibleRole.BUTTON
    assert min(button.get_size_request()) >= 44
    assert button.get_ancestor(Gtk.ActionBar) is page.bottom_bar


def test_nothing_is_asked_before_the_first_tap(page):
    assert page.source.starts == []
    assert page.locator._source is None


def test_the_first_tap_asks_and_the_first_fix_centres_the_map(page):
    _tap(page)
    assert page.source.starts == [page.get_root()]
    assert page.centred == []

    page.source.report(*MUNICH, 30.0)
    assert page.centred == [MUNICH]
    assert page.map_view._own_marker.get_latitude() == pytest.approx(MUNICH[0])
    assert page.map_view._own_marker.get_longitude() == pytest.approx(MUNICH[1])
    assert page.toast_titles == []


def test_a_second_tap_centres_without_asking_again(page):
    _tap(page)
    page.source.report(*MUNICH, 30.0)
    page.source.report(48.14, 11.58, 20.0)
    _tap(page)
    assert len(page.source.starts) == 1
    assert page.centred == [MUNICH, (48.14, 11.58)]


def test_a_tap_before_the_first_fix_does_not_ask_twice(page):
    _tap(page)
    _tap(page)
    assert len(page.source.starts) == 1
    page.source.report(*MUNICH, 30.0)
    assert page.centred == [MUNICH]


def test_the_marker_follows_the_fixes_without_moving_the_map(page):
    page.map_view.show_own_location(*MUNICH, 30.0)
    before = _view(page)
    page.map_view.show_own_location(48.14, 11.58, 12.0)
    assert page.map_view._own_marker.get_latitude() == pytest.approx(48.14)
    assert _view(page) == before


def test_a_fix_after_the_first_does_not_pull_the_map_back(page):
    _tap(page)
    page.source.report(*MUNICH, 30.0)
    page.source.report(48.14, 11.58, 20.0)
    assert page.centred == [MUNICH]


def test_a_refusal_shows_the_reason_and_leaves_the_map_alone(page):
    before = _view(page)
    _tap(page)
    page.source.refuse("Permission denied")
    assert page.toast_titles == ["Location unavailable: Permission denied"]
    assert _view(page) == before
    assert page.map_view._own_marker is None


def test_a_late_fix_after_a_refusal_does_not_centre_the_map(page):
    _tap(page)
    page.source.refuse("Permission denied")
    page.source.report(*MUNICH, 30.0)
    assert page.centred == []


def test_a_tap_after_a_refusal_asks_again(page):
    _tap(page)
    page.source.refuse("Permission denied")
    _tap(page)
    assert len(page.source.starts) == 2


def test_a_missing_portal_library_is_a_toast_too(tmp_path):
    from taberna.map.view import MapView
    from taberna.window import MainPage

    def missing():
        raise ValueError("Namespace Xdp not available")

    page = MainPage(MapView(ViewStore(tmp_path), NO_TILES, str(tmp_path / "cache")), missing)
    titles = []
    page.toasts.add_toast = lambda toast: titles.append(toast.get_custom_title().get_label())
    _tap(page)
    assert titles == ["Location unavailable: Namespace Xdp not available"]


def test_the_circle_follows_the_accuracy_and_the_zoom(page):
    marker_view = page.map_view
    viewport = marker_view.simple_map.get_viewport()
    viewport.set_zoom_level(15)
    marker_view.show_own_location(*MUNICH, 100.0)
    circle = marker_view.accuracy_circle
    near = circle.diameter_px()
    viewport.set_zoom_level(16)
    assert circle.diameter_px() == pytest.approx(near * 2, abs=2)
    marker_view.show_own_location(*MUNICH, 1.0)
    assert circle.diameter_px() == 18  # never smaller than the dot


def _centred_on(view, latitude, longitude):
    viewport = view.simple_map.get_viewport()
    return (viewport.get_latitude(), viewport.get_longitude()) == pytest.approx((latitude, longitude), abs=1e-4)


def test_centring_zooms_in_but_never_out(tmp_path):
    from taberna.map.view import MapView

    view = MapView(ViewStore(tmp_path), NO_TILES, str(tmp_path / "cache"))
    viewport = view.simple_map.get_viewport()
    window = Gtk.Window(child=view, default_width=360, default_height=720)
    window.present()  # the glide runs on the frame clock
    view.simple_map.get_map().set_go_to_duration(50)
    view.center_on(*MUNICH)
    assert _wait(lambda: _centred_on(view, *MUNICH) and viewport.get_zoom_level() == 15)

    viewport.set_zoom_level(17)
    view.center_on(53.55, 9.99)
    assert _wait(lambda: _centred_on(view, 53.55, 9.99))
    assert viewport.get_zoom_level() == 17
    window.destroy()


def test_the_location_stops_with_the_page(page):
    _tap(page)
    page.locator.stop()
    assert page.source.stops == 1 and not page.source.running


def test_the_dot_stays_when_the_circle_is_larger_than_the_map(tmp_path):
    from taberna.map.view import MapView

    view = MapView(ViewStore(tmp_path), NO_TILES, str(tmp_path / "cache"))
    window = Gtk.Window(child=view, default_width=360, default_height=720)
    window.present()
    view.simple_map.get_viewport().set_location(*MUNICH)
    view.simple_map.get_viewport().set_zoom_level(18)
    view.show_own_location(*MUNICH, 100.0)  # 0.4 m per px: the circle is 500 px wide
    marker = view._own_marker
    assert _wait(lambda: marker.get_mapped())
    window.destroy()


def test_taps_in_a_row_replace_the_toast(tmp_path):
    from taberna.map.view import MapView
    from taberna.window import MainPage

    def missing():
        raise ValueError("Namespace Xdp not available")

    page = MainPage(MapView(ViewStore(tmp_path), NO_TILES, str(tmp_path / "cache")), missing)
    dismissed = []
    _tap(page)
    page._error_toast.connect("dismissed", lambda toast: dismissed.append(toast))
    first = page._error_toast
    _tap(page)
    assert dismissed == [first] and page._error_toast is not first


def _nodes(node):
    yield node
    if isinstance(node, Gsk.ContainerNode):
        for i in range(node.get_n_children()):
            yield from _nodes(node.get_child(i))
    elif hasattr(node, "get_child"):
        yield from _nodes(node.get_child())


@pytest.mark.parametrize(("accuracy", "kinds"), [(60.0, {"RoundedClipNode", "BorderNode"}), (5000.0, {"ColorNode"})])
def test_the_circle_is_drawn_or_covers_the_map(tmp_path, accuracy, kinds):
    from taberna.map.view import MapView

    view = MapView(ViewStore(tmp_path), NO_TILES, str(tmp_path / "cache"))
    window = Gtk.Window(child=view, default_width=360, default_height=720)
    window.present()
    view.simple_map.get_viewport().set_location(*MUNICH)
    view.simple_map.get_viewport().set_zoom_level(15)
    view.show_own_location(*MUNICH, accuracy)
    circle = view.accuracy_circle
    assert _wait(lambda: circle.get_width() > 0)
    snapshot = Gtk.Snapshot()
    type(circle).do_snapshot(circle, snapshot)
    found = {type(node).__name__ for node in _nodes(snapshot.to_node())}
    assert kinds <= found
    if accuracy > 1000:
        assert "RoundedClipNode" not in found  # no circle thousands of pixels wide
    window.destroy()
