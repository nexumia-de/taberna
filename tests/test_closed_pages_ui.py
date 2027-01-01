"""Closed pages and dialogs are freed (#125): each kind is opened in the
app's window, closed as the user does, and then nothing may hold it.
What this does not show: the memory of a phone."""

import gc
import threading
import time
from collections import Counter
from unittest import mock

import pytest

gi = pytest.importorskip("gi")
try:
    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
    gi.require_version("Soup", "3.0")
except ValueError:
    pytest.skip("GTK, libadwaita or libsoup typelibs missing", allow_module_level=True)

from gi.repository import Adw, Gio, GLib, Gtk  # noqa: E402

from taberna.map.pins import Pin  # noqa: E402
from taberna.places import BoundingBox, FakeProvider  # noqa: E402
from taberna.places.fake import SAMPLE_KEY  # noqa: E402
from taberna.ui.result_row import ResultRow  # noqa: E402

TIMES = 3
EVERYWHERE = BoundingBox(-90, -180, 90, 180)
# Lacks opening hours, which the recorded OpenStreetMap answer has.
WITHOUT_HOURS = "Das Kleine Schnitzel"


def _run_until(condition, seconds=10):
    context = GLib.MainContext.default()
    deadline = time.monotonic() + seconds
    while not condition():
        assert time.monotonic() < deadline, "timed out"
        context.iteration(False)
        time.sleep(0.002)


def _wait(seconds):
    end = time.monotonic() + seconds
    _run_until(lambda: time.monotonic() > end)


@pytest.fixture
def provider():
    return FakeProvider(requires_key=True)


@pytest.fixture
def window(app, keys, provider):
    from taberna.window import Window

    keys.set(provider.id, SAMPLE_KEY)
    app.store.set_provider_enabled(provider.id, True)
    with mock.patch.object(app, "providers", [provider]), mock.patch.object(app, "keys", keys):
        win = Window(app)
        win.present()
        _run_until(lambda: win.get_mapped() and app.props.active_window is win)
        yield win
        win.destroy()
    app.store.set_provider_enabled(provider.id, False)


def _place(provider, name=WITHOUT_HOURS):
    return next(p for p in provider.search(EVERYWHERE, None) if p.name == name)


def _inside(widget):
    found = [widget]
    for parent in found:  # grows
        child = parent.get_first_child()
        while child is not None:
            found.append(child)
            child = child.get_next_sibling()
    return found


def _parts(widget):
    """Weak references to `widget` and every widget in it. GObject's, not
    Python's: PyGObject drops the Python object of a widget still shown."""
    return [part.weak_ref() for part in _inside(widget)]


def _left(refs):
    """The types of what is still there after a while."""
    end = time.monotonic() + 5
    while any(ref() for ref in refs) and time.monotonic() < end:
        _wait(0.05)
        gc.collect()
    return Counter(type(ref()).__name__ for ref in refs if ref() is not None)


def _titles(page):
    return [part.get_title() for part in _inside(page) if isinstance(part, Adw.PreferencesRow)]


def _pop(win):
    page = win.navigation.get_visible_page()
    win.navigation.pop()
    _run_until(lambda: page.get_parent() is None)


def place(win, provider):
    win.open_place(_place(provider), provider.id)
    page = win.navigation.get_visible_page()
    _run_until(lambda: "Opening Hours" in _titles(page))


def place_with_removed_star(win, provider):
    """Its Undo moves to the page below."""
    place(win, provider)
    page = win.navigation.get_visible_page()
    page.star.emit("clicked")
    page.star.emit("clicked")


def place_before_its_details(win, provider):
    """Closed while OpenStreetMap is asked; the answer comes afterwards."""
    answer = provider.osm_transport
    release = threading.Event()

    def late(*request):
        release.wait(5)
        return answer(*request)

    with mock.patch.object(provider, "osm_transport", late):
        win.open_place(_place(provider), provider.id)
    GLib.timeout_add(600, release.set)


@pytest.mark.parametrize(
    "open_page", [place, place_with_removed_star, place_before_its_details], ids=lambda f: f.__name__
)
def test_a_closed_page_is_freed(window, provider, open_page, capfd):
    refs = []
    for _ in range(TIMES):
        open_page(window, provider)
        refs += _parts(window.navigation.get_visible_page())
        _pop(window)
    window.main_page.toasts.dismiss_all()
    assert len(refs) > TIMES
    assert not _left(refs)
    assert "Traceback" not in capfd.readouterr().err


def preferences(app):
    app.lookup_action("preferences").activate(None)


def report(app):
    app.lookup_action("report-problem").activate(None)


def about(app):
    app.lookup_action("about").activate(None)


def whats_new(app):
    app.lookup_action("whats-new").activate(None)


def _open_dialog(win, action):
    action(win.app)
    _run_until(lambda: win.get_visible_dialog() is not None)
    # libadwaita forgets a close() that comes while the dialog opens.
    _wait(0.3)
    return win.get_visible_dialog()


def _close(dialog):
    dialog.close()
    _run_until(lambda: dialog.get_parent() is None)


@pytest.mark.parametrize("action", [preferences, report, about, whats_new], ids=lambda f: f.__name__)
def test_a_closed_dialog_is_freed(window, action, capfd):
    refs = []
    for _ in range(TIMES):
        dialog = _open_dialog(window, action)
        refs += _parts(dialog)
        _close(dialog)
        del dialog
    assert not _left(refs)
    assert "Traceback" not in capfd.readouterr().err


def _key_group(dialog):
    from taberna.ui.provider_key import ProviderKeyGroup

    return next(part for part in _inside(dialog) if isinstance(part, ProviderKeyGroup))


def test_preferences_closed_with_the_undo_of_a_removed_key_are_freed(window):
    dialog = _open_dialog(window, preferences)
    refs = _parts(dialog)
    _key_group(dialog)._remove.emit("activated")
    _wait(0.1)
    _close(dialog)
    del dialog
    assert not _left(refs)


def test_a_key_is_still_saved_when_the_preferences_close_during_its_check(window, provider, keys, capfd):
    keys.clear(provider.id)
    release = threading.Event()
    with mock.patch.object(provider, "check_key", lambda key: release.wait(5)):
        dialog = _open_dialog(window, preferences)
        refs = _parts(dialog)
        group = _key_group(dialog)
        group._entry.set_text(SAMPLE_KEY)
        group._entry.emit("apply")
        _close(dialog)
        del dialog, group
        _wait(0.2)
        assert keys.get(provider.id) is None
        release.set()
        _run_until(lambda: keys.get(provider.id) == SAMPLE_KEY)
    assert not _left(refs)
    assert "Traceback" not in capfd.readouterr().err


@pytest.mark.parametrize("action", ["search-places", "filters", "favourites"])
def test_a_page_shown_again_keeps_its_content(window, action):
    """The window holds these three and pushes the same page every time."""
    seen = []
    for _ in range(2):
        window.activate_action(f"win.{action}", None)
        page = window.navigation.get_visible_page()
        assert page is not window.main_page
        assert page.get_child() is not None
        _run_until(page.get_child().get_mapped)
        seen.append((page, len(_inside(page))))
        _pop(window)
        _wait(0.1)
    assert seen[0] == seen[1]


def test_a_link_that_fails_after_the_page_closed_says_nothing(window, provider, capfd):
    """The app chooser may answer after the page is gone."""
    answers = []

    def launch(_self, _parent, _cancellable, done):
        answers.append(done)

    class Launcher:
        def launch_finish(self, _result):
            raise GLib.Error("no app", "g-io-error-quark", Gio.IOErrorEnum.NOT_FOUND)

    place(window, provider)
    refs = _parts(window.navigation.get_visible_page())
    with mock.patch.object(Gtk.UriLauncher, "launch", launch):
        window.navigation.get_visible_page().directions_button.emit("clicked")
    _pop(window)
    _wait(0.1)
    answers.pop()(Launcher(), None)
    assert not _left(refs)
    assert "Traceback" not in capfd.readouterr().err


def test_rows_and_pins_of_earlier_searches_are_freed(window, provider):
    window.main_page.map_view.simple_map.get_viewport().set_zoom_level(12)

    def search():
        window.run_search(EVERYWHERE, "restaurant")
        _run_until(lambda: window.search.pending == 0 and window.main_page.map_view.pins.count() > 0)

    refs = []
    for _ in range(TIMES):
        search()
        shown = [part for part in _inside(window) if isinstance(part, (ResultRow, Pin))]
        assert {type(part) for part in shown} == {ResultRow, Pin}
        refs += [part.weak_ref() for part in shown]
        del shown
    search()
    # The last search's are shown; those before it are gone.
    assert not _left(refs)


def test_the_row_of_a_removed_favourite_is_freed(window, provider):
    favourite = _place(provider)
    window.app.favourites.add(favourite, provider.id, ("name",), ())
    refs = [row.weak_ref() for row in window.favourites_page.rows]
    assert refs
    window.app.favourites.remove(provider.id, favourite.id)
    assert not _left(refs)
