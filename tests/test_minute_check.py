"""When the opening state is checked: at once when the window becomes
active or visible again, each minute while it is visible, else never.

What this does not show: that a compositor sends these states. The tests
emit the window's signals themselves and put in the value of
`is_suspended()`; the clock is injected and no device sleeps."""

from dataclasses import replace
from datetime import datetime
from unittest import mock

import pytest

gi = pytest.importorskip("gi")
try:
    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
except ValueError:
    pytest.skip("GTK or libadwaita typelibs missing", allow_module_level=True)

from gi.repository import Adw, Gtk  # noqa: E402

from taberna.places import FakeProvider, Place, Position  # noqa: E402
from taberna.rating.filters import RankedPlace  # noqa: E402

FETCHED = datetime(2026, 12, 21, 20, 0)
NEXT_DAY = datetime(2026, 12, 22, 7, 30)
PLACE = Place("x", "Café Rosa", Position(48.5, 9.0), 4.6, 2000, "cafe", "", "Sample data", "")


def _list(place, clock):
    from taberna.ui.results import ResultList

    results = ResultList()
    results.clock = clock
    results.show(FakeProvider(), [place])
    return results, lambda: results.rows()[0].status.split(" · ")[0]


def _page(place, clock):
    from taberna.ui.place_page import PlacePage

    page = PlacePage(RankedPlace(place, None, None), "A", fetched=FETCHED, clock=clock)
    return page, lambda: page.status_row.get_subtitle()


@pytest.fixture(params=[_list, _page], ids=["list", "page"])
def shown(request):
    """The list or the page in a window: window, widget, its text, the clock."""
    Adw.init()
    now = [FETCHED]
    widget, text = request.param(replace(PLACE, open_now=True), lambda: now[0])
    window = Gtk.Window(child=widget)
    window.present()
    yield window, widget, text, now
    window.destroy()


def test_a_window_that_becomes_active_again_checks_the_time_at_once(shown):
    window, widget, text, now = shown
    assert text() == "Open now" and widget.minute_check.running
    # The phone slept: no tick came.
    now[0] = NEXT_DAY
    assert text() == "Open now"
    window.notify("is-active")
    assert text() == "Open as of 21 Dec, 20:00"


def test_no_timer_runs_while_the_window_is_not_visible(shown):
    window, widget, text, now = shown
    with mock.patch.object(Gtk.Window, "is_suspended", return_value=True):
        window.notify("suspended")
        assert not widget.minute_check.running
    now[0] = NEXT_DAY
    window.notify("suspended")
    assert text() == "Open as of 21 Dec, 20:00" and widget.minute_check.running


def test_a_widget_off_screen_leaves_the_window_alone(shown):
    window, widget, text, now = shown
    window.set_child(None)
    assert not widget.minute_check.running
    now[0] = NEXT_DAY
    window.notify("is-active")
    assert text() == "Open now" and not widget.minute_check.running
    window.set_child(widget)
    assert text() == "Open as of 21 Dec, 20:00" and widget.minute_check.running


def test_an_answer_without_hours_needs_no_timer():
    Adw.init()
    page, _text = _page(PLACE, lambda: FETCHED)
    window = Gtk.Window(child=page)
    window.present()
    assert page.get_mapped() and not page.minute_check.running
    window.destroy()
