"""The result list: row content, its states and the selection it shares with the pins."""

from dataclasses import replace
from unittest import mock

import pytest

gi = pytest.importorskip("gi")
try:
    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
    gi.require_version("Shumate", "1.0")
except ValueError:
    pytest.skip("GTK, libadwaita or libshumate typelibs missing", allow_module_level=True)

from gi.repository import Adw, Gtk, Shumate  # noqa: E402

from taberna.places import Place, Position  # noqa: E402
from taberna.rating import filters  # noqa: E402
from taberna.rating.filters import RankedPlace  # noqa: E402
from taberna.rating.hints import Hint  # noqa: E402
from taberna.ui import provider_links, result_row  # noqa: E402
from taberna.ui.hints import HintIcon  # noqa: E402


class Provider:
    def __init__(self, id="a", name="A", attribution="Ratings from A", hours=False, price=False, combinable=False):
        self.id, self.name, self.attribution = id, name, attribution
        self.offers_open_now, self.offers_price = hours, price
        self.combinable = combinable


def _place(id, rating=4.6, count=2000, provider="A", latitude=48.5, name=None, url=""):
    return Place(id, name or f"Place {id}", Position(latitude, 9.0), rating, count, "cafe", "", provider, url)


@pytest.fixture
def results():
    from taberna.ui.results import ResultList

    Adw.init()
    return ResultList()


@pytest.mark.parametrize(
    ("metres", "text"),
    [(3, "10 m"), (84, "80 m"), (994, "990 m"), (995, "1.0 km"), (1240, "1.2 km"), (9949, "9.9 km"), (15400, "15 km")],
)
def test_distances_are_as_exact_as_they_help(metres, text):
    assert result_row.distance_text(metres) == text


def test_a_row_says_rating_count_category_distance_and_attribution(results):
    place = _place("x")
    assert result_row.facts(RankedPlace(place, 4.5, 350)) == "★ 4.6 · 2,000 ratings · Café · 350 m"
    assert result_row.facts(RankedPlace(_place("y", None, 0), None, None)) == "No rating · Café"
    assert result_row.facts(RankedPlace(_place("z", 5.0, 1), 4.0, None)) == "★ 5.0 · 1 rating · Café"
    results.show(Provider(), [_place("x", name="Fish & Chips")])
    row = results.rows()[0]
    assert row.get_title() == "Fish &amp; Chips"
    assert row.get_subtitle() == "★ 4.6 · 2,000 ratings · Café\nRatings from A"
    # No page of the provider, no link.
    assert row.link is None


def test_a_row_links_to_the_providers_page_of_the_place(results, monkeypatch):
    launched = []
    monkeypatch.setattr(Gtk.UriLauncher, "launch", lambda self, *_: launched.append(self.get_uri()))
    results.show(Provider(), [_place("x", url="https://a.example/x")])
    link = results.rows()[0].link
    assert link.get_tooltip_text() == "Open at A"
    assert link.get_size_request() == (44, 44)
    link.emit("clicked")
    assert launched == ["https://a.example/x"]
    assert provider_links.link_title("Google") == "Open in Google Maps"


def test_no_score_badge_while_the_score_is_hidden(results, monkeypatch):
    assert not filters.SCORE_SHOWN
    results.show(Provider(), [_place("x")])
    assert results.rows()[0].score_badge is None
    monkeypatch.setattr(filters, "SCORE_SHOWN", True)
    results.show(Provider(), [_place("x"), _place("y", None, 0)])
    badges = [row.score_badge for row in results.rows()]
    assert badges[0] is not None and badges[0].get_label().replace(".", "").isdigit()
    assert badges[1].get_label() == "–"


def test_rows_show_the_pins_places_in_the_pins_order(results):
    from taberna.map.pins import PlacePins

    pins = PlacePins(Shumate.Viewport())
    answers = [
        (Provider("a", "A"), [_place("1", 3.0), _place("2", 4.8), _place("1", 3.5), _place("3", None, 0)]),
        (Provider("b", "B"), [_place("9", 4.0, provider="B")]),
        # A second answer of A replaces its places and moves them last, on both.
        (Provider("a", "A"), [_place("4", 4.1), _place("2", 4.8)]),
    ]
    for provider, places in answers:
        results.show(provider, places)
        pins.show(provider.id, places)
        assert results.places() == pins.places()
    assert [p.id for p in results.places()] == ["9", "4", "2"]


def test_a_row_with_hints_has_one_icon_that_names_them(results):
    # Ten histograms, so that the search has a usual 5★ share (0 here).
    usual = [replace(_place(f"u{i}", 4.0, 100), histogram=(0, 0, 0, 100, 0)) for i in range(10)]
    both = replace(_place("both", 5.0, 12), histogram=(0, 0, 0, 0, 12))
    results.show(Provider(), [both, *usual])
    row = results.rows()[0]
    assert row.hint.get_icon_name() == "dialog-information-symbolic"
    assert row.hint.get_tooltip_text() == "Only 12 ratings\nMore 5★ ratings than usual here"
    with mock.patch.object(HintIcon, "update_property") as update:
        HintIcon(row.place, row.ranked.hints)
    update.assert_called_once_with(
        [Gtk.AccessibleProperty.LABEL], ["Only 12 ratings, More 5★ ratings than usual here"]
    )
    assert all(other.hint is None for other in results.rows()[1:])


def test_the_page_of_a_place_the_filters_hide_keeps_its_hints(results):
    usual = [replace(_place(f"u{i}", 4.0, 100), histogram=(0, 0, 0, 100, 0)) for i in range(10)]
    many = replace(_place("many", 5.0, 40), histogram=(0, 0, 0, 0, 40))
    results.show(Provider(), [many, *usual])
    results.set_filters(filters.FilterSettings(min_rating=None, min_count=None, hide_hints=True))
    assert many not in results.places() and len(results.places()) == 10
    assert results.ranked(many) == RankedPlace(many, None, None, (Hint.MANY_FIVE_STARS,))
    # Not in this search: only the hints that need no comparison.
    outside = replace(_place("outside", 5.0, 3), histogram=(0, 0, 0, 0, 3))
    assert results.ranked(outside).hints == (Hint.FEW_RATINGS_VERY_HIGH,)


def test_states_of_a_search(results):
    assert results.state == "empty"
    results.begin()
    assert results.state == "searching"
    results.show(Provider(), [])
    results.finish()
    assert results.state == "none"
    assert results.summary() == ("Nothing Found", "Move the map or choose another category")

    results.begin()
    results.fail("Could not reach A", offline=True)
    results.fail("B needs a key", preferences=True)
    results.fail("Could not reach C", offline=True)
    results.finish()
    assert results.state == "failed"
    # The problem the user can fix comes first, with its button.
    assert results.failed.get_description() == "B needs a key"
    assert results.preferences_button.get_visible()
    assert results.preferences_button.get_action_name() == "app.preferences"

    results.begin()
    results.fail("Could not reach A", offline=True)
    results.finish()
    assert (results.failed.get_icon_name(), results.preferences_button.get_visible()) == (
        "network-offline-symbolic",
        False,
    )

    results.begin()
    results.finish(cancelled=True)
    assert results.state == "empty"

    # Stopped after a provider answered without places: that is an answer.
    results.begin()
    results.show(Provider(), [])
    results.finish(cancelled=True)
    assert results.state == "none"


def test_places_from_one_provider_win_over_anothers_failure(results):
    results.begin()
    results.fail("Could not reach B", offline=True)
    results.show(Provider(), [_place("x", name="Café Zentral"), _place("y")])
    results.finish()
    assert results.state == "list"
    assert results.summary() == ("2 Places", "Café Zentral · ★ 4.6 · 2,000 ratings")


def test_the_collapsed_sheet_names_the_providers_of_its_places():
    from taberna.ui.result_panel import ResultPanel
    from taberna.ui.results import ResultList

    Adw.init()

    class Map(Gtk.Box):
        def set_bottom_inset(self, pixels):
            pass

    results = ResultList()
    panel = ResultPanel(Map(), results)
    assert not panel.attribution.get_visible()
    results.begin()
    results.show(Provider("a", "A", "Ratings from A"), [_place("x")])
    results.show(Provider("b", "B", "Ratings from B"), [])
    results.show(Provider("c", "C", "Ratings from C"), [_place("y", provider="C")])
    assert panel.attribution.get_label() == "Ratings from A · Ratings from C"
    assert panel.attribution.get_visible()
    assert not panel.attribution.has_css_class("dimmed")


def test_a_row_selects_first_then_opens(results):
    chosen, opened = [], []
    results.on_select, results.on_activate = chosen.append, opened.append
    results.show(Provider(), [_place("x"), _place("y")])
    first, second = results.rows()
    first.emit("activated")
    assert (chosen, opened) == ([first.place], [])
    # The window answers by selecting the pin, which selects the row.
    results.select(first.place)
    assert (first.selected, second.selected) == (True, False)
    assert first.has_css_class("taberna-selected")
    first.emit("activated")
    assert opened == [first.place]
    results.select(None)
    assert not any(row.selected for row in results.rows())


def test_the_selection_returns_with_the_next_answer(results):
    place = _place("x")
    results.show(Provider(), [place])
    results.select(place)
    results.clear()
    results.show(Provider(), [_place("y"), place])
    assert [row.selected for row in results.rows()] == [False, True]


def test_distances_follow_the_own_position_without_reordering(results):
    near, far = _place("near", latitude=48.5), _place("far", latitude=48.6)
    results.show(Provider(), [far, near])
    results.set_origin(Position(48.5, 9.0))
    assert [row.facts.rsplit(" · ", 1)[1] for row in results.rows()] == ["11 km", "10 m"]
    assert results.places() == [far, near]


def test_the_list_never_scrolls_sideways(results):
    assert results.scroller.get_policy()[0] == Gtk.PolicyType.NEVER


def test_filters_hide_and_sort_rows_without_a_new_answer(results):
    from taberna.rating.filters import FilterSettings, SortOrder

    few, many, unrated = _place("few", count=5), _place("many", rating=4.2, count=900), _place("none", rating=None, count=0)
    results.show(Provider(), [few, many, unrated])
    results.set_filters(FilterSettings(min_rating=None, min_count=None, sort=SortOrder.COUNT))
    assert results.places() == [many, few, unrated]
    results.set_filters(FilterSettings(min_rating=None, min_count=20))
    assert results.places() == [many] == results.shown("a")
    assert results.found() == 3
    assert results.summary()[0] == "1 Place"


def test_a_provider_whose_places_are_all_hidden_shows_no_group(results):
    from taberna.rating.filters import FilterSettings

    results.show(Provider(), [_place("x", count=5)])
    results.show(Provider("b", "B"), [_place("y", count=50, provider="B")])
    results.set_filters(FilterSettings(min_rating=None, min_count=20))
    assert results.places() == [_place("y", count=50, provider="B")]
    assert not results._sections["a"].widget.get_visible()


def test_when_the_filters_hide_everything_the_list_says_so(results):
    from taberna.rating.filters import FilterSettings

    results.set_filters(FilterSettings(min_rating=None, min_count=100))
    results.begin()
    results.show(Provider(), [_place("x", count=5), _place("y", count=50)])
    # Other providers may still answer.
    assert results.state == "searching"
    results.finish()
    assert results.state == "filtered"
    assert results.summary() == ("No Matching Places", "Loosen the filters to see the 2 places found")
    assert results.filtered.get_child().get_action_name() == "win.filters"
    assert results.filtered.get_description() == "Loosen the filters to see the 2 places found"
    results.set_filters(FilterSettings(min_rating=None, min_count=None))
    assert results.state == "list" and len(results.rows()) == 2


def test_sorted_by_distance_the_rows_follow_the_own_position(results):
    from taberna.rating.filters import FilterSettings, SortOrder

    near, far = _place("near", latitude=48.5), _place("far", latitude=48.6)
    results.show(Provider(), [far, near])
    results.set_origin(Position(48.5, 9.0))
    results.set_filters(FilterSettings(min_rating=None, min_count=None, sort=SortOrder.DISTANCE))
    assert results.places() == [near, far]
    results.set_origin(Position(48.6, 9.0))
    assert results.places() == [far, near]


def test_set_trust_resorts_the_score_order_without_a_new_answer(results):
    from taberna.rating.bayes import Trust
    from taberna.rating.filters import FilterSettings, SortOrder

    places = [_place(f"p{i}", 4.1, 50) for i in range(8)] + [_place("few", 5.0, 20), _place("good", 4.5, 300)]
    results.set_filters(FilterSettings(min_rating=None, min_count=None, sort=SortOrder.SCORE))
    results.show(Provider(), places)
    results.set_trust(Trust.HIGH)
    assert [p.id for p in results.places()][:2] == ["few", "good"]
    results.set_trust(Trust.LOW)
    assert [p.id for p in results.places()][:2] == ["good", "few"]


def test_hours_and_price_texts_say_unknown_values():
    assert result_row.hours_text(True) == "Open now"
    assert result_row.hours_text(False) == "Closed now"
    assert result_row.hours_text(None) == "Hours unknown"
    assert result_row.hours_text(True, "14:05") == "Open as of 14:05"
    assert result_row.hours_text(False, "09:00") == "Closed as of 09:00"
    assert result_row.hours_text(None, "09:00") == "Hours unknown"
    assert [result_row.price_text(level) for level in (1, 2, 3, 4, None)] == [
        "€", "€€", "€€€", "€€€€", "Price unknown"
    ]


def test_a_row_says_open_and_price_only_where_the_provider_gives_them(results):
    import dataclasses

    open_cheap = dataclasses.replace(_place("x"), open_now=True, price=1)
    unknown = _place("y", latitude=48.6)
    results.show(Provider("a", "A", "Ratings from A", hours=True, price=True), [open_cheap, unknown])
    results.show(Provider("b", "B", "Ratings from B"), [_place("z", provider="B")])
    subtitles = {row.place.id: row.get_subtitle() for row in results.rows()}
    assert subtitles["x"] == "★ 4.6 · 2,000 ratings · Café\nOpen now · €\nRatings from A"
    assert subtitles["y"] == "★ 4.6 · 2,000 ratings · Café\nHours unknown · Price unknown\nRatings from A"
    # A provider that gives neither: no line of unknowns.
    assert subtitles["z"] == "★ 4.6 · 2,000 ratings · Café\nRatings from B"


def test_after_15_minutes_a_row_says_when_open_now_was_fetched(results):
    import dataclasses
    from datetime import datetime, timedelta

    from taberna.rating.filters import FilterSettings

    now = [datetime(2026, 12, 22, 14, 5)]
    results.clock = lambda: now[0]
    results.show(Provider(hours=True), [dataclasses.replace(_place("x"), open_now=False)])
    (row,) = results.rows()
    assert row.status == "Closed now"
    now[0] += timedelta(minutes=14, seconds=59)
    assert results.refresh_hours() is True
    assert row.status == "Closed now"
    now[0] += timedelta(seconds=1)
    # Still to be checked: tomorrow the time needs its date.
    assert results.refresh_hours() is True
    assert row.status == "Closed as of 14:05"
    assert "Closed as of 14:05" in row.get_subtitle()
    # Rows made again after a filter change keep the time.
    results.set_filters(FilterSettings(min_rating=None, min_count=None, min_score=None))
    assert results.rows()[0].status == "Closed as of 14:05"


def test_a_list_left_open_overnight_says_the_date(results):
    """Issue #118: the ticks alone, nothing else updates the rows."""
    import dataclasses
    from datetime import datetime

    from taberna.ui import minute_check

    ticks = []
    now = [datetime(2026, 12, 21, 20, 0)]
    results.clock = lambda: now[0]
    window = Gtk.Window(child=results)
    window.present()
    try:
        with mock.patch.object(
            minute_check.GLib, "timeout_add_seconds", lambda _seconds, tick: ticks.append(tick) or 1
        ), mock.patch.object(minute_check.GLib, "source_remove"):
            results.show(Provider(hours=True), [dataclasses.replace(_place("x"), open_now=True)])
            (tick,) = ticks
            (row,) = results.rows()
            now[0] = datetime(2026, 12, 21, 23, 59)
            assert tick() is True
            assert row.status == "Open as of 20:00"
            now[0] = datetime(2026, 12, 22, 0, 0)
            assert tick() is True
            assert row.status == "Open as of 21 Dec, 20:00"
            # The next search clears the list: nothing left to check.
            results.begin()
            assert tick() is False
            assert not results.minute_check.running
    finally:
        window.destroy()


def test_an_answer_from_an_earlier_day_says_its_date():
    from datetime import datetime

    fetched = datetime(2026, 12, 2, 23, 50)
    assert result_row.as_of_text(fetched, datetime(2026, 12, 2, 23, 59)) is None
    # Still "now" shortly after midnight.
    assert result_row.as_of_text(fetched, datetime(2026, 12, 3, 0, 4, 59)) is None
    assert result_row.as_of_text(fetched, datetime(2026, 12, 3, 0, 5)) == "2 Dec, 23:50"
    assert result_row.as_of_text(datetime(2026, 12, 3, 0, 1), datetime(2026, 12, 3, 23, 0)) == "00:01"


def test_the_place_page_gets_the_fetch_time_of_the_places_group(results):
    from datetime import datetime, timedelta

    from taberna.rating import merged_place

    first = datetime(2026, 12, 22, 14, 5)
    now = [first]
    results.clock = lambda: now[0]
    x, z = _place("x"), _place("z", rating=1.0, provider="B")
    results.show(Provider(hours=True), [x])
    now[0] += timedelta(minutes=3)
    results.show(Provider("b", "B", hours=True), [z])
    assert results.fetched(x) == first
    assert results.fetched(z) == now[0]
    # Also for a place the filters hide.
    results.set_filters(filters.FilterSettings(min_rating=4.0, min_count=None, min_score=None))
    assert [row.place for row in results.rows()] == [x]
    assert results.fetched(z) == now[0]
    # Not for a place, or a provider's entry of it, the search lacks.
    assert results.fetched(_place("y")) is None
    assert results.fetched(merged_place([x, _place("9", provider="C")])) is None


def _two_providers(results, reverse=False):
    """A place both providers know, and one each knows alone; A gives no hours."""
    a = Provider("a", "A", combinable=True, price=True)
    b = Provider("b", "B", "Ratings from B", combinable=True, hours=True)
    answers = [
        (a, [_place("1", 4.8, 40, name="Café Rosa", url="https://a.example/1"), _place("2", 4.5, latitude=48.6)]),
        (b, [_place("9", 4.2, 1200, "B", name="Rosa", url="https://b.example/9"), _place("8", 4.6, 50, "B", 48.7)]),
    ]
    return [results.show(provider, places) for provider, places in (reversed(answers) if reverse else answers)]


@pytest.mark.parametrize("reverse", [False, True])
def test_a_place_two_providers_know_is_one_row_with_the_combined_rating(results, reverse):
    groups = _two_providers(results, reverse)
    # One group for both, which keeps its id when the second answer comes.
    assert groups == [groups[0]] * 2 and {g: set(ids) for g, ids in results.groups().items()} == {
        groups[0]: {"a", "b"}
    }
    # Best combined rating first, whichever answer came first.
    assert [row.get_title() for row in results.rows()] == ["Place 8", "Place 2", "Rosa"]
    assert results.found() == 3
    row = results.rows()[-1]
    assert row.facts == "★ 4.2 · 1,240 ratings from 2 providers · Café"
    assert row.get_subtitle().split("\n")[-1] == "Ratings from B · Ratings from A"
    # A row only one of them knows names only that one.
    assert results.rows()[1].get_subtitle() == "★ 4.5 · 2,000 ratings · Café\nPrice unknown\nRatings from A"
    assert results.rows()[0].get_subtitle() == "★ 4.6 · 50 ratings · Café\nHours unknown\nRatings from B"


def test_a_row_of_two_providers_links_to_both_pages(results, monkeypatch):
    launched = []
    monkeypatch.setattr(Gtk.UriLauncher, "launch", lambda self, *_: launched.append(self.get_uri()))
    _two_providers(results)
    link = results.rows()[-1].link
    assert isinstance(link, Gtk.MenuButton) and link.get_size_request() == (44, 44)
    assert [b.get_child().get_label() for b in link.buttons] == ["Open at B", "Open at A"]
    for button in link.buttons:
        button.emit("clicked")
    assert launched == ["https://b.example/9", "https://a.example/1"]


def test_filters_and_sort_work_on_the_combined_values(results):
    _two_providers(results)
    # 4.8 at A alone, 4.2 combined: below a minimum of 4.4.
    results.set_filters(filters.FilterSettings(min_rating=4.4, min_count=None))
    assert "Rosa" not in [row.get_title() for row in results.rows()]
    # 40 ratings at A alone, 1,240 combined.
    results.set_filters(filters.FilterSettings(min_rating=None, min_count=1201, sort=filters.SortOrder.COUNT))
    assert [row.get_title() for row in results.rows()] == ["Place 2", "Rosa"]


def test_the_places_of_a_provider_that_may_not_be_combined_stay_apart(results):
    _two_providers(results)
    google = Provider("google", "Google", "Ratings from Google")
    assert results.show(google, [_place("g", 4.9, 10, "Google", name="Café Rosa")]) == "google"
    assert list(results.groups()) == ["a", "google"]
    assert [row.get_title() for row in results.rows()] == ["Place 8", "Place 2", "Rosa", "Café Rosa"]
    assert results.rows()[-1].facts == "★ 4.9 · 10 ratings · Café"
    assert results.attributions() == "Ratings from A · Ratings from B · Ratings from Google"


def test_a_selected_place_stays_selected_when_the_second_provider_knows_it_too(results):
    a = Provider("a", "A", combinable=True)
    rosa = _place("1", 4.8, 40, name="Café Rosa")
    results.show(a, [rosa])
    results.select(rosa)
    results.show(Provider("b", "B", combinable=True), [_place("9", 4.2, 1200, "B", name="Rosa")])
    (row,) = results.rows()
    assert row.selected and len(row.place.sources) == 2
    # The place page gets both entries, whichever provider's place it is asked for.
    assert results.ranked(rosa).place is row.place


def test_the_place_page_keeps_a_provider_the_row_does_not_have(results):
    """A favourite of two providers while only one of them answered the search."""
    from taberna.rating import merged_place

    a = _place("1", 4.8, 40, name="Café Rosa")
    favourite = merged_place([a, _place("9", 4.2, 1200, "B", name="Rosa")])
    results.set_origin(Position(48.6, 9.0))
    results.show(Provider("a", "A", combinable=True), [a])
    ranked = results.ranked(favourite)
    assert ranked.place is favourite
    assert ranked.distance == results.rows()[0].ranked.distance
    # The row's score is that of its own rating, not of the combined one.
    assert ranked.score is None
    assert results.ranked(a) is results.rows()[0].ranked


def test_the_page_of_a_place_the_filters_hide_has_every_entry_of_the_search(results):
    """A favourite of one provider, while the filters hide the place two know."""
    few = _place("1", 5.0, 12, name="Café Rosa")
    results.show(Provider("a", "A", combinable=True), [few])
    assert results.ranked(few).hints == (Hint.FEW_RATINGS_VERY_HIGH,)
    results.show(Provider("b", "B", combinable=True), [_place("9", 3.5, 300, "B", name="Rosa")])
    results.set_filters(filters.FilterSettings())
    assert results.rows() == [] and results.found() == 1
    ranked = results.ranked(few)
    # 312 ratings at both: not "Only 12 ratings".
    assert ranked.place.count == 312 and len(ranked.place.entries) == 2
    assert ranked.hints == () and ranked.score is None and ranked.distance is None
