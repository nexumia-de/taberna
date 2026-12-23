"""The place page's group "From OpenStreetMap": when it is looked up and what it shows."""

import logging
import time
from dataclasses import replace
from unittest import mock

import pytest

gi = pytest.importorskip("gi")
try:
    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
except ValueError:
    pytest.skip("GTK or libadwaita typelibs missing", allow_module_level=True)

from gi.repository import Adw, GLib, Gtk  # noqa: E402

from taberna.places import BoundingBox, FakeProvider  # noqa: E402
from taberna.places.fake import recorded_osm_answer  # noqa: E402
from taberna.places.overpass import OsmDetails, Overpass  # noqa: E402
from taberna.rating.filters import RankedPlace  # noqa: E402
from taberna.ui import place_page  # noqa: E402
from taberna.ui.osm_details import OsmLookup, missing, wanted  # noqa: E402
from taberna.ui.place_page import PlacePage, fact_rows  # noqa: E402

SAMPLES = {p.name: p for p in FakeProvider().search(BoundingBox(-90, -180, 90, 180), None)}
SCHNITZEL = SAMPLES["Das Kleine Schnitzel"]
COMPLETE = SAMPLES["Gasthaus Lindenhof"]


@pytest.fixture(autouse=True)
def adw():
    Adw.init()


@pytest.fixture
def requests():
    return []


def _page(place):
    page = PlacePage(RankedPlace(place, None, None), "Invented sample data")
    page.groups = []
    add = page.add_group
    page.add_group = lambda group: (page.groups.append(group), add(group))
    return page


def _look_up(place, requests, answer=None, enabled=True, before=lambda page: None):
    """Open a page for `place`, let the lookup end, and return the page."""

    def transport(*request):
        requests.append(request)
        if isinstance(answer, Exception):
            raise answer
        return answer or recorded_osm_answer(*request)

    page = _page(place)
    with mock.patch("taberna.ui.osm_details.tasks.run") as run:
        OsmLookup(lambda: enabled, Overpass(transport)).start(page)
    if run.called:
        work, done, *args = run.call_args.args
        before(page)
        done(work(*args), None)
    return page


def test_the_page_shows_what_the_provider_lacks_with_attribution_and_link(requests):
    page = _look_up(SCHNITZEL, requests)
    (group,) = page.groups
    assert group.get_title() == "From OpenStreetMap"
    assert group.attribution.get_text() == "© OpenStreetMap contributors, ODbL"
    assert 'href="https://www.openstreetmap.org/copyright"' in group.attribution.get_label()
    assert [(row.get_title(), row.get_subtitle()) for row in group.rows] == [
        ("Opening Hours", "Mon: closed\nTue–Fri: 11:30–14:00, 17:30–22:00\nSat–Sun: 11:30–22:00"),
        ("Website", "https://example.org/kleines-schnitzel"),
        ("Wheelchair Access", "Partly accessible"),
    ]
    assert group.link.get_tooltip_text() == "Open at OpenStreetMap"
    with mock.patch.object(place_page.Gtk, "UriLauncher") as launcher:
        group.link.emit("clicked")
    launcher.assert_called_once_with(uri="https://www.openstreetmap.org/node/900000001")


def test_the_providers_own_hours_stay_and_are_not_repeated(requests):
    place = SAMPLES["Café Pappelallee"]
    assert ("Opening Hours", "Every day: 08:00–18:00") in fact_rows(RankedPlace(place, None, None))
    (group,) = _look_up(place, requests).groups
    assert [row.get_title() for row in group.rows] == ["Website", "Wheelchair Access"]


def test_a_place_with_all_three_asks_nothing(requests):
    assert missing(COMPLETE) == []
    assert _look_up(COMPLETE, requests).groups == []
    assert requests == []
    titles = [title for title, _value in fact_rows(RankedPlace(COMPLETE, None, None))]
    assert titles[-3:] == ["Opening Hours", "Website", "Wheelchair Access"]


@pytest.mark.parametrize("field", ["opening_hours", "website", "wheelchair"])
def test_one_missing_field_is_enough_to_ask(requests, field):
    _look_up(replace(COMPLETE, **{field: None}), requests)
    assert len(requests) == 1


def test_switched_off_it_asks_nothing(requests):
    assert _look_up(SCHNITZEL, requests, enabled=False).groups == []
    assert requests == []


def test_a_match_without_anything_new_shows_no_group():
    details = OsmDetails("https://www.openstreetmap.org/node/1", wheelchair="Accessible")
    assert wanted(replace(SCHNITZEL, wheelchair="Not accessible"), details) is None
    assert wanted(SCHNITZEL, details) == details


def test_no_match_shows_nothing(requests):
    assert _look_up(SAMPLES["Bar Quelle"], requests).groups == []
    assert len(requests) == 1


@pytest.mark.parametrize("answer", [(504, b"Schnitzel 48.50893"), TimeoutError("Schnitzel 48.50893")])
def test_a_failure_shows_nothing_and_logs_the_status_only(requests, caplog, answer):
    with caplog.at_level(logging.DEBUG):
        assert _look_up(SCHNITZEL, requests, answer).groups == []
    (record,) = caplog.records
    expected = "status 504" if isinstance(answer, tuple) else "no answer"
    assert record.getMessage() == f"OpenStreetMap details: {expected}"


def test_a_page_closed_before_the_answer_stays_as_it_was(requests):
    assert _look_up(SCHNITZEL, requests, before=lambda page: page.emit("hidden")).groups == []
    assert requests == []


def test_a_page_covered_during_the_lookup_looks_it_up_when_it_is_back(requests):
    """The place search (Ctrl+F) is pushed over the place page."""

    def transport(*request):
        requests.append(request)
        return recorded_osm_answer(*request)

    page = _page(SCHNITZEL)
    with mock.patch("taberna.ui.osm_details.tasks.run") as run:
        OsmLookup(lambda: True, Overpass(transport)).start(page)
        page.emit("shown")
        assert run.call_count == 1
        page.emit("hidden")
        page.emit("shown")
        assert run.call_count == 2
        first, second = run.call_args_list
        for work, done, *args in (first.args, second.args):
            done(work(*args), None)
        assert len(page.groups) == 1 and len(requests) == 1
        # The answer is there: coming back once more asks nothing.
        page.emit("hidden")
        page.emit("shown")
        assert run.call_count == 2


def _shown_texts(widget):
    texts = [widget.get_text()] if isinstance(widget, Gtk.Label) else []
    child = widget.get_first_child()
    while child is not None:
        texts += _shown_texts(child)
        child = child.get_next_sibling()
    return texts


def test_markup_in_a_value_is_shown_as_text(requests):
    body = (
        '{"elements": [{"type": "node", "id": 1, "lat": 48.50893, "lon": 9.05283, "tags": '
        '{"amenity": "bar", "name": "Das Kleine Schnitzel", "opening_hours": "<b>late</b> & long"}}]}'
    )
    (group,) = _look_up(SCHNITZEL, requests, (200, body.encode())).groups
    # What the label shows: get_subtitle() gives the text or the markup, depending on libadwaita.
    assert "<b>late</b> & long" in _shown_texts(group.rows[0])


def test_the_worker_brings_the_group_to_the_open_page():
    page = _page(SCHNITZEL)
    OsmLookup(lambda: True, Overpass()).start(page, recorded_osm_answer)
    end = time.monotonic() + 5
    while not page.groups and time.monotonic() < end:
        GLib.MainContext.default().iteration(False)
    assert len(page.groups) == 1
