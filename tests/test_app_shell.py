"""The app shell: actions, main menu, About dialog and Preferences dialog."""

import json
import threading
import time
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qs, urlsplit

import pytest

gi = pytest.importorskip("gi")
try:
    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
    gi.require_version("Soup", "3.0")
except ValueError:
    pytest.skip("GTK, libadwaita or libsoup typelibs missing", allow_module_level=True)

from gi.repository import Adw, Gio, GLib, Gtk  # noqa: E402

import taberna  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    # The token never reaches the host's keyring in tests, and startup
    # reads no settings file of the host.
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("PHOSH_TOOLKIT_TEST_KEYRING", "memory")
        mp.setenv("XDG_CONFIG_HOME", str(tmp_path_factory.mktemp("config")))
        mp.setenv("XDG_DATA_HOME", str(tmp_path_factory.mktemp("data")))
        from taberna.application import Application

        application = Application()
        # Registering runs startup (actions, Adw init) as in the real app.
        # One instance per module: its D-Bus object stays exported.
        application.set_flags(application.get_flags() | Gio.ApplicationFlags.NON_UNIQUE)
        assert application.register(None)
        yield application


@pytest.mark.parametrize("name", ["preferences", "report-problem", "about", "filters", "favourites", "whats-new"])
def test_action_exists(app, name):
    assert app.lookup_action(name) is not None


@pytest.mark.parametrize(
    ("form", "fields"),
    [("bug.yml", ["what", "version", "device"]), ("feature.yml", ["problem"])],
)
def test_issue_forms_have_the_fields_the_report_fills_in(form, fields):
    # Report a Problem… and About open these forms with the fields filled in
    # (phosh-toolkit docs/feedback.md); GitHub drops unknown ones.
    text = (ROOT / ".github" / "ISSUE_TEMPLATE" / form).read_text()
    for field in fields:
        assert f"id: {field}\n" in text
    if "device" in fields:
        assert "- Phone (Phosh)\n" in text and "- Desktop\n" in text


def test_main_menu_entries():
    from taberna.ui import main_page

    menu = main_page.main_menu()
    entries = [
        (
            menu.get_item_attribute_value(i, "label").get_string(),
            menu.get_item_attribute_value(i, "action").get_string(),
        )
        for i in range(menu.get_n_items())
    ]
    assert entries == [
        ("_Favourites", "app.favourites"),
        ("_Preferences", "app.preferences"),
        ("_Report a Problem…", "app.report-problem"),
        ("_What's New", "app.whats-new"),
        ("_About Good Places", "app.about"),
    ]


def test_menu_actions_are_the_app_actions(app):
    from taberna.ui import main_page

    for _, action in main_page.MENU:
        assert app.lookup_action(action.removeprefix("app.")) is not None


def test_window_has_one_navigation_view_with_the_main_page(app):
    from taberna.window import Window

    win = Window(app)
    assert isinstance(win.navigation, Adw.NavigationView)
    assert win.navigation.find_page("main") is not None
    assert win.get_size_request() == (360, 294)


def test_an_update_gives_one_toast_and_the_next_start_none(app):
    """A start of the app: its actions are made, then it is activated."""
    from phosh_toolkit.settings import app_dir

    state = app_dir("data", taberna.APP_ID) / "whats-new.json"
    state.parent.mkdir(parents=True, exist_ok=True)
    state.write_text(json.dumps({"account": {"version": "0.0.1", "entries": []}}))
    with mock.patch.object(Adw.ToastOverlay, "add_toast") as add_toast:
        app._add_actions()
        app.activate()
        # A second launch only brings the running app to the front.
        app.activate()
        (call,) = add_toast.call_args_list
        toast = call.args[0]
        assert toast.get_title().startswith("Updated to ")
        assert toast.get_action_name() == "app.whats-new"
        assert json.loads(state.read_text())["account"]["version"] != "0.0.1"

        add_toast.reset_mock()
        app._add_actions()
        app.activate()
        add_toast.assert_not_called()


def _wait(condition, seconds=5):
    context = GLib.MainContext.default()
    deadline = time.monotonic() + seconds
    while not condition() and time.monotonic() < deadline:
        context.iteration(False)
        time.sleep(0.01)
    assert condition()


def test_window_looks_the_key_up_in_a_worker_and_asks_for_it_then(app, keyring):
    """A locked keyring holds its lookup until the unlock prompt is
    answered; the window opens without waiting for it."""
    from taberna.places import FakeProvider
    from taberna.store.keys import ProviderKeys
    from taberna.window import Window

    unlocked = threading.Event()
    threads = []

    def lookup(kind):
        threads.append(threading.current_thread())
        unlocked.wait(5)
        return None

    keyring.lookup = lookup
    keys = ProviderKeys(keyring)
    provider = FakeProvider(requires_key=True)
    app.store.set_provider_enabled(provider.id, True)
    with mock.patch.object(app, "providers", [provider]), mock.patch.object(app, "keys", keys):
        win = Window(app)
        assert not win.main_page.key_banner.get_revealed()
        unlocked.set()
        _wait(lambda: keys.known(provider.id))
        assert win.main_page.key_banner.get_revealed()
    assert threads and threading.main_thread() not in threads


def test_window_swaps_the_key_request_for_the_page_when_the_key_is_saved(app, keys):
    from taberna.places import FakeProvider
    from taberna.window import Window

    provider = FakeProvider(requires_key=True)
    app.store.set_provider_enabled(provider.id, True)
    with mock.patch.object(app, "providers", [provider]), mock.patch.object(app, "keys", keys):
        win = Window(app)
        _wait(lambda: keys.known(provider.id))
        assert win.main_page.key_banner.get_revealed()
        keys.set(provider.id, "sample-key")
        assert not win.main_page.key_banner.get_revealed()
        keys.clear(provider.id)
        assert win.main_page.key_banner.get_revealed()


def test_about_dialog_has_version_license_links_and_issue_form(app):
    from taberna.ui import about

    dialog = about.build()
    assert dialog.get_version() == taberna.VERSION_LABEL
    assert dialog.get_license_type().value_nick == "agpl-3-0"
    assert dialog.get_application_name() == "Good Places"
    query = parse_qs(urlsplit(dialog.get_issue_url()).query)
    assert "github.com/nexumia-de/taberna/issues/new" in dialog.get_issue_url()
    assert query["template"] == ["bug.yml"]
    assert query["version"] == [taberna.VERSION_LABEL]


def test_about_dialog_shows_the_build_label_of_a_nightly(app):
    from taberna.ui import about

    with mock.patch.object(about, "VERSION_LABEL", "0.0.0 (main · 0fe52ac)"):
        assert about.build().get_version() == "0.0.0 (main · 0fe52ac)"


def test_preferences_dialog_has_the_style_row_showing_the_stored_style(tmp_path, keys):
    from taberna.store.settings import Store
    from taberna.ui import preferences

    store = Store(tmp_path / "settings.json")
    store.set_style("dark")
    with mock.patch.object(Adw.PreferencesDialog, "present") as present:
        dialog = preferences.present(None, store, [], keys)
    present.assert_called_once()
    assert isinstance(dialog, Adw.PreferencesDialog)
    row = _find(dialog.get_visible_page(), Adw.ComboRow)
    assert row.get_title() == "Style"
    assert row.get_selected() == 2


def test_choosing_a_style_applies_it_at_once_and_keeps_it(tmp_path, keys):
    from taberna.store.settings import Store
    from taberna.ui import preferences

    manager = Adw.StyleManager.get_default()
    before = manager.get_color_scheme()
    store = Store(tmp_path / "settings.json")
    try:
        with mock.patch.object(Adw.PreferencesDialog, "present"):
            row = _find(
                preferences.present(None, store, [], keys).get_visible_page(),
                Adw.ComboRow,
            )
        row.set_selected(1)
        assert manager.get_color_scheme() == Adw.ColorScheme.FORCE_LIGHT
        assert Store(tmp_path / "settings.json").load().style == "light"
    finally:
        manager.set_color_scheme(before)


def _row_titled(widget, title):
    """The first preferences row with this title, depth first."""
    if isinstance(widget, Adw.PreferencesRow) and widget.get_title() == title:
        return widget
    child = widget.get_first_child()
    while child is not None:
        found = _row_titled(child, title)
        if found is not None:
            return found
        child = child.get_next_sibling()
    return None


def test_the_openstreetmap_switch_names_the_server_and_is_kept(tmp_path, keys):
    from taberna.store.settings import Store
    from taberna.ui import preferences

    store = Store(tmp_path / "settings.json")
    with mock.patch.object(Adw.PreferencesDialog, "present"):
        dialog = preferences.present(None, store, [], keys)
    row = _row_titled(dialog.get_visible_page(), "Details From OpenStreetMap")
    assert row.get_active() and "overpass-api.de" in row.get_subtitle()
    row.set_active(False)
    assert not Store(tmp_path / "settings.json").osm_details()


def test_opening_a_place_without_hours_shows_them_from_openstreetmap(app, keys):
    from taberna.places import BoundingBox, FakeProvider
    from taberna.window import Window

    provider = FakeProvider()
    places = {p.name: p for p in provider.search(BoundingBox(-90, -180, 90, 180), None)}
    with mock.patch.object(app, "providers", [provider]), mock.patch.object(app, "keys", keys):
        win = Window(app)
        win.present()
        win.open_place(places["Das Kleine Schnitzel"], provider.id)
        page = win.navigation.get_visible_page()
        _wait(lambda: _row_titled(page, "Opening Hours") is not None)
        assert "Tue–Fri: 11:30–14:00, 17:30–22:00" in _row_titled(page, "Opening Hours").get_subtitle()
        win.navigation.pop()
        app.store.set_osm_details(False)
        with mock.patch("taberna.ui.osm_details.tasks.run") as run:
            win.open_place(places["Das Kleine Schnitzel"], provider.id)
        run.assert_not_called()
        app.store.set_osm_details(True)
        win.destroy()


def test_no_trust_row_while_the_score_is_hidden(tmp_path, keys):
    from taberna.rating import filters
    from taberna.store.settings import Store
    from taberna.ui import preferences

    assert not filters.SCORE_SHOWN
    with mock.patch.object(Adw.PreferencesDialog, "present"):
        dialog = preferences.present(None, Store(tmp_path / "settings.json"), [], keys)
    assert _row_titled(dialog.get_visible_page(), "Trust in Few Ratings") is None


def test_the_trust_row_shows_the_stored_step_and_keeps_a_new_one(tmp_path, keys, monkeypatch):
    from taberna.rating import filters
    from taberna.rating.bayes import Trust
    from taberna.store.settings import Store
    from taberna.ui import preferences

    monkeypatch.setattr(filters, "SCORE_SHOWN", True)
    store = Store(tmp_path / "settings.json")
    told = []
    with mock.patch.object(Adw.PreferencesDialog, "present"):
        dialog = preferences.present(None, store, [], keys, told.append)
    row = _row_titled(dialog.get_visible_page(), "Trust in Few Ratings")
    assert isinstance(row, Adw.ComboRow)
    model = row.get_model()
    assert [model.get_string(i) for i in range(model.get_n_items())] == ["High", "Medium", "Low"]
    assert row.get_selected() == 1
    assert row.get_subtitle() == preferences.TRUST_TEXTS[Trust.MEDIUM]
    row.set_selected(2)
    assert row.get_subtitle() == "A place needs many ratings to rank high"
    assert told == [Trust.LOW]
    assert Store(tmp_path / "settings.json").trust() is Trust.LOW
    with mock.patch.object(Adw.PreferencesDialog, "present"):
        again = preferences.present(None, store, [], keys)
    assert _row_titled(again.get_visible_page(), "Trust in Few Ratings").get_selected() == 2
    # One sentence each, sentence case, no trailing period.
    assert all(text[0].isupper() and not text.endswith(".") for text in preferences.TRUST_TEXTS.values())


def test_app_applies_the_stored_style_at_startup(app, tmp_path):
    from taberna.store.settings import Store

    manager = Adw.StyleManager.get_default()
    before = manager.get_color_scheme()
    store = Store(tmp_path / "settings.json")
    store.set_style("dark")
    try:
        with mock.patch.object(app, "store", store):
            app._apply_style()
        assert manager.get_color_scheme() == Adw.ColorScheme.FORCE_DARK
    finally:
        manager.set_color_scheme(before)


def _find(widget, kind):
    """The first descendant of `kind`, depth first."""
    if isinstance(widget, kind):
        return widget
    child = widget.get_first_child()
    while child is not None:
        found = _find(child, kind)
        if found is not None:
            return found
        child = child.get_next_sibling()
    return None


def test_about_and_preferences_actions_open_their_dialogs(app):
    with (
        mock.patch("taberna.application.about.present") as about_present,
        mock.patch("taberna.application.preferences.present") as prefs_present,
    ):
        app.lookup_action("about").activate(None)
        app.lookup_action("preferences").activate(None)
    about_present.assert_called_once()
    prefs_present.assert_called_once()


def _zoom_in(win):
    """Close enough for Search Here: the start-up zoom shows a whole country."""
    win.main_page.map_view.simple_map.get_viewport().set_zoom_level(12)


def test_search_here_puts_each_providers_places_on_the_map_and_in_the_list(app, keys):
    from taberna.places import BoundingBox, FakeProvider
    from taberna.window import Window

    provider = FakeProvider()
    app.store.set_provider_enabled(provider.id, True)
    with mock.patch.object(app, "providers", [provider]), mock.patch.object(app, "keys", keys):
        win = Window(app)
        _zoom_in(win)
        assert not win.main_page.key_banner.get_revealed()
        win.run_search(BoundingBox(-90, -180, 90, 180), "cafe")
        _wait(lambda: win.main_page.map_view.pins.count() > 0)
        assert win.results.state == "list"
        assert win.results.places() == win.main_page.map_view.pins.places()
        assert app.store.load().category == "cafe"
        place = next(p for p in provider.search(BoundingBox(-90, -180, 90, 180), "cafe"))
        win.open_place(place)
        page = win.navigation.get_visible_page()
        assert page.place == place
        assert page.directions_uri.startswith("geo:")
        assert page.link_button.get_child().get_label() == f"Open at {provider.name}"
        page.star.emit("clicked")
        assert app.favourites.contains(provider.id, place.id)
        assert app.favourites.entries()[-1].name == place.name
        with mock.patch.object(Adw.ToastOverlay, "add_toast") as add_toast:
            page.star.emit("clicked")
            assert not app.favourites.contains(provider.id, place.id)
            # Swiping back at once: the Undo moves to the main page.
            win.present()
            win.navigation.pop()
            _wait(lambda: add_toast.call_count == 1)
        moved = add_toast.call_args_list[-1].args[0]
        assert moved.get_button_label() == "Undo"
        moved.emit("button-clicked")
        assert app.favourites.contains(provider.id, place.id)
        app.favourites.remove(provider.id, place.id)
        win.destroy()
    app.store.set_provider_enabled(provider.id, False)


def test_an_unreadable_favourites_file_gives_a_toast_once_and_an_empty_list(app, tmp_path):
    from taberna.store.favourites import Favourites
    from taberna.window import FAVOURITES_UNREADABLE_TEXT, Window

    path = tmp_path / "favourites.json"
    path.write_text("{ broken", encoding="utf-8")
    broken = Favourites(path)
    with mock.patch.object(app, "favourites", broken), mock.patch.object(Adw.ToastOverlay, "add_toast") as toast:
        Window(app)
        Window(app)
    (call,) = toast.call_args_list
    assert call.args[0].get_title() == FAVOURITES_UNREADABLE_TEXT
    assert len(broken) == 0
    assert any(p.name.startswith("favourites.json.bad-") for p in tmp_path.iterdir())


def test_a_pin_selects_first_then_opens_and_stays_selected_over_a_search(app, counted):
    from taberna.places import BoundingBox

    win, _boxes = counted
    page = win.main_page
    pins = page.map_view.pins
    world = BoundingBox(-90, -180, 90, 180)
    win.run_search(world, "cafe")
    _wait(lambda: not page.searching)
    pins.get_first_child().button.emit("clicked")
    place = pins.selected
    assert place is not None
    assert win.navigation.get_visible_page() is page
    pins.get_last_child().button.emit("clicked")
    assert win.navigation.get_visible_page().place == place
    win.navigation.pop()

    found = pins.count()
    win.run_search(world, "cafe")
    _wait(lambda: not page.searching)
    assert (pins.count(), pins.selected) == (found, place)
    win.run_search(world, "bar")
    _wait(lambda: not page.searching)
    assert pins.count() > 0 and pins.selected is None


def test_a_row_and_its_pin_select_each_other(counted):
    from taberna.places import BoundingBox
    from taberna.ui import result_panel

    win, _boxes = counted
    page = win.main_page
    pins, results, panel = page.map_view.pins, win.results, page.panel
    assert not panel.sheet.get_reveal_bottom_bar()
    win.run_search(BoundingBox(-90, -180, 90, 180), "cafe")
    _wait(lambda: not page.searching)
    assert results.places() == pins.places()
    assert panel.sheet.get_reveal_bottom_bar() and panel.sheet.get_can_open()
    assert panel.title.get_label() == f"{pins.count()} Places"

    # Phone: a row selects its pin, centres it and lowers the sheet.
    panel.sheet.set_open(True)
    row = results.rows()[2]
    with mock.patch.object(page.map_view, "glide_to") as glide:
        row.emit("activated")
    glide.assert_called_once_with(row.place.position.latitude, row.place.position.longitude)
    assert pins.selected == row.place and row.selected
    assert not panel.sheet.get_open()
    assert win.navigation.get_visible_page() is page
    row.emit("activated")
    assert win.navigation.get_visible_page().place == row.place
    win.navigation.pop()

    # A pin marks its row; a tap on the map unmarks it.
    pin = next(p for p in pins.get_first_child().get_parent() if p.place == results.rows()[0].place)
    pin.button.emit("clicked")
    assert [r.selected for r in results.rows()][:3] == [True, False, False]
    pins.select(None)
    assert not any(r.selected for r in results.rows())

    # Desktop: the same list is the sidebar, and a row leaves it in place.
    panel.view.set_layout_name(result_panel.SIDEBAR)
    assert results.get_ancestor(Adw.OverlaySplitView) is panel.split
    results.rows()[1].emit("activated")
    assert pins.selected == results.rows()[1].place
    panel.view.set_layout_name(result_panel.SHEET)
    assert results.get_ancestor(Adw.BottomSheet) is panel.sheet


def test_a_refused_key_shows_in_the_key_banner_without_googles_message(app, keys):
    from taberna.places import BoundingBox, FakeProvider, KeyRejected
    from taberna.window import Window

    provider = FakeProvider(error=KeyRejected("Google refused the key: API not enabled in project 123"))
    app.store.set_provider_enabled(provider.id, True)
    with mock.patch.object(app, "providers", [provider]), mock.patch.object(app, "keys", keys):
        win = Window(app)
        _zoom_in(win)
        toasts = []
        win.main_page.toasts.add_toast = toasts.append
        win.run_search(BoundingBox(-90, -180, 90, 180), "cafe")
        banner = win.main_page.key_banner
        _wait(banner.get_revealed)
        assert banner.get_title() == "Sample data did not accept the key"
        assert banner.get_action_name() == "app.preferences"
        assert toasts == []
        win.refresh()
        assert not banner.get_revealed()
    app.store.set_provider_enabled(provider.id, False)


def test_a_failed_search_shows_a_plain_toast(app, keys):
    from taberna.places import BoundingBox, FakeProvider, NetworkError
    from taberna.window import Window

    provider = FakeProvider(error=NetworkError("Secure connection failed: unacceptable TLS certificate"))
    app.store.set_provider_enabled(provider.id, True)
    with mock.patch.object(app, "providers", [provider]), mock.patch.object(app, "keys", keys):
        win = Window(app)
        _zoom_in(win)
        toasts = []
        win.main_page.toasts.add_toast = toasts.append
        win.run_search(BoundingBox(-90, -180, 90, 180), "cafe")
        _wait(lambda: toasts)
    app.store.set_provider_enabled(provider.id, False)
    (toast,) = toasts
    assert toast.get_title() == "Could not reach Sample data"
    assert toast.get_custom_title() is None


def test_search_here_shows_a_spinner_until_the_providers_answered(app, keys):
    from taberna.places import BoundingBox, FakeProvider
    from taberna.ui.main_page import SEARCH_TOOLTIP, STOP_LABEL
    from taberna.window import Window

    provider = FakeProvider()
    app.store.set_provider_enabled(provider.id, True)
    with mock.patch.object(app, "providers", [provider]), mock.patch.object(app, "keys", keys):
        win = Window(app)
        _zoom_in(win)
        page = win.main_page
        assert not page.searching
        win.run_search(BoundingBox(-90, -180, 90, 180), "cafe")
        assert page.searching
        assert page.search_button.get_tooltip_text() == STOP_LABEL
        assert page.search_button.get_sensitive()
        _wait(lambda: not page.searching)
        assert page.search_button.get_tooltip_text() == SEARCH_TOOLTIP
        assert page.map_view.pins.count() > 0
    app.store.set_provider_enabled(provider.id, False)


def test_a_tap_while_searching_stops_the_search(app, keys):
    from taberna.places import BoundingBox, FakeProvider
    from taberna.window import Window

    provider = FakeProvider()
    app.store.set_provider_enabled(provider.id, True)
    with mock.patch.object(app, "providers", [provider]), mock.patch.object(app, "keys", keys):
        win = Window(app)
        page = win.main_page
        page.map_view.visible_box = lambda: BoundingBox(-90, -180, 90, 180)
        _zoom_in(win)
        page.search_button.emit("clicked")
        assert page.searching
        page.search_button.emit("clicked")
        assert not page.searching
        for _ in range(50):
            GLib.MainContext.default().iteration(False)
            time.sleep(0.01)
        assert page.map_view.pins.count() == 0
        assert not page.searching
        assert win.results.state == "empty"
    app.store.set_provider_enabled(provider.id, False)


@pytest.fixture
def counted(app, keys):
    """A window whose metered sample provider notes every request's area."""
    from taberna.places import FakeProvider
    from taberna.window import Window

    class Counted(FakeProvider):
        free_searches_per_month = 1000

        def search(self, box, category, cancellable=None):
            boxes.append(box)
            return super().search(box, category, cancellable)

    boxes = []
    provider = Counted()
    provider.id = "counted"
    app.store.set_provider_enabled(provider.id, True)
    with mock.patch.object(app, "providers", [provider]), mock.patch.object(app, "keys", keys):
        win = Window(app)
        win.main_page.map_view.simple_map.get_viewport().set_location(48.52, 9.05)
        _zoom_in(win)
        yield win, boxes
    app.store.set_provider_enabled(provider.id, False)


def _run_loop(seconds):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        GLib.MainContext.default().iteration(False)
        time.sleep(0.01)


def test_moving_the_map_asks_nothing_and_a_tap_asks_once(app, counted):
    win, boxes = counted
    page = win.main_page
    used = app.store.searches_this_month("counted")
    viewport = page.map_view.simple_map.get_viewport()
    viewport.set_zoom_level(12)
    for step in range(5):
        viewport.set_location(48.52 + step / 100, 9.05)
        _run_loop(0.02)
    # Longer than any wait for the map to stop would be.
    _run_loop(1.2)
    assert boxes == []
    assert not page.searching
    page.search_button.emit("clicked")
    _wait(lambda: not page.searching)
    assert boxes == [page.map_view.visible_box()]
    assert app.store.searches_this_month("counted") == used + 1


def test_raising_the_minimum_count_removes_pins_and_rows_without_a_request(app, counted):
    from taberna.places import BoundingBox
    from taberna.rating.filters import FilterSettings
    from taberna.ui import filters
    from taberna.window import Window

    win, boxes = counted
    page = win.main_page
    win.filter_page.set_filters(FilterSettings(min_rating=None, min_count=None))
    assert page.filter_button.get_label() == "Filters (2)"
    win.filter_page.category.set_selected(filters.CATEGORIES.index("cafe"))
    # What Search Here calls, with an area that holds all sample places.
    page.on_search(BoundingBox(48, 8, 49, 10))
    _wait(lambda: not page.searching)
    assert app.store.load().category == "cafe"
    before = len(win.results.rows())
    assert before == page.map_view.pins.count() > 1
    asked = len(boxes)
    win.activate_action("win.filters", None)
    assert win.navigation.get_visible_page() is win.filter_page
    win.filter_page.count.set_selected(filters.COUNT_STEPS.index(100))
    rows = win.results.places()
    assert 0 < len(rows) < before
    assert all(p.count >= 100 for p in rows)
    assert page.map_view.pins.places() == rows
    assert len(boxes) == asked
    # Kept over a restart, the category too.
    again = Window(app)
    assert again.filter_page.filters == FilterSettings(min_rating=None, min_count=100)
    assert again.filter_page.selected_category() == "cafe"
    assert again.main_page.filter_button.get_label() == "Filters (2)"
    win.filter_page.set_filters(FilterSettings())
    app.store.set_category(None)


def test_the_j_shaped_sample_place_shows_its_hint_and_stays_until_hints_are_hidden(app, counted):
    """Issue #42, done when: the sample place with a J-shaped histogram shows
    its hint in row and page and stays in the list by default."""
    from taberna.places import BoundingBox
    from taberna.rating.filters import FilterSettings
    from taberna.window import Window

    win, boxes = counted
    page = win.main_page
    try:
        win.filter_page.set_filters(FilterSettings())
        page.on_search(BoundingBox(48, 8, 49, 10))
        _wait(lambda: not page.searching)
        asked = len(boxes)
        hinted = [row for row in win.results.rows() if row.hint is not None]
        assert [row.place.id for row in hinted] == ["fake-028"]
        assert hinted[0].hint.get_tooltip_text() == "Mostly 1★ and 5★ ratings"
        polarised = hinted[0].place
        win.open_place(polarised)
        assert [row.get_title() for row in win.navigation.get_visible_page().hints.rows] == [
            "Mostly 1★ and 5★ ratings"
        ]
        # Hidden only when the user asks for it: list and pins, no request.
        win.filter_page.hide_hints.set_active(True)
        assert polarised not in win.results.places() and win.results.places()
        assert page.map_view.pins.places() == win.results.places()
        assert page.filter_button.get_label() == "Filters (1)"
        assert len(boxes) == asked
        # A page opened from elsewhere (a favourite's pin) still has the hint.
        assert win.results.ranked(polarised).hints
        assert Window(app).filter_page.hide_hints.get_active()
    finally:
        win.filter_page.set_filters(FilterSettings())
        app.store.set_category(None)


def test_switching_trust_from_high_to_low_moves_few_perfect_ratings_down(app, counted, monkeypatch):
    """Issue #33, done when: with the sample data, a place with few
    perfect ratings moves down the list and the pins, without a request."""
    from taberna.places import BoundingBox
    from taberna.rating import filters as rating_filters
    from taberna.rating.bayes import Trust
    from taberna.rating.filters import FilterSettings, SortOrder
    from taberna.window import Window

    monkeypatch.setattr(rating_filters, "SCORE_SHOWN", True)
    win, boxes = counted
    page = win.main_page
    try:
        win.filter_page.set_filters(FilterSettings(min_rating=None, min_count=None, sort=SortOrder.SCORE))
        app.store.set_trust(Trust.HIGH)
        app._apply_trust(Trust.HIGH)
        page.on_search(BoundingBox(48, 8, 49, 10))
        _wait(lambda: not page.searching)
        asked = len(boxes)
        # The sample restaurant with 5.0 from 12 ratings (fake-places.json).
        few = next(p for p in win.results.places() if p.id == "fake-035")
        high = win.results.places().index(few)
        win.open_place(few)
        place_page = win.navigation.get_visible_page()
        high_score = win.results.ranked(few).score
        app.store.set_trust(Trust.LOW)
        app._apply_trust(Trust.LOW)
        low = win.results.places().index(few)
        assert low > high
        assert page.map_view.pins.places() == win.results.places()
        assert len(boxes) == asked
        # The open place page follows the list.
        low_score = win.results.ranked(few).score
        assert low_score < high_score
        with mock.patch.object(place_page.score_badge, "set_label") as set_label:
            app._apply_trust(Trust.LOW)
        set_label.assert_called_once_with(f"{low_score:.1f}")
        # Kept over a restart.
        restarted = Window(app)
        assert restarted.results._trust is Trust.LOW
        restarted.destroy()
    finally:
        win.navigation.pop_to_page(page)
        app.store.set_trust(Trust.MEDIUM)
        app._apply_trust(Trust.MEDIUM)
        win.filter_page.set_filters(FilterSettings())


def test_a_trust_change_that_keeps_the_order_leaves_the_pins(app, counted):
    from taberna.places import BoundingBox
    from taberna.rating.bayes import Trust

    win, _boxes = counted
    page = win.main_page
    page.on_search(BoundingBox(48, 8, 49, 10))
    _wait(lambda: not page.searching)
    # The score is hidden: the provider's order does not depend on the trust.
    with mock.patch.object(page.map_view.pins, "show") as show:
        app._apply_trust(Trust.LOW)
        app._apply_trust(Trust.MEDIUM)
    show.assert_not_called()
    assert page.map_view.pins.places() == win.results.places()


def test_no_provider_ready_keeps_the_places_the_filters_hide(app, counted):
    from taberna.places import BoundingBox
    from taberna.rating.filters import FilterSettings

    win, _boxes = counted
    page = win.main_page
    win.apply_filters(FilterSettings(min_rating=None, min_count=None), store=False)
    page.on_search(BoundingBox(48, 8, 49, 10))
    _wait(lambda: not page.searching)
    found = win.results.found()
    win.apply_filters(FilterSettings(min_rating=5.0), store=False)
    assert win.results.state == "filtered" and win.results.places() == []
    app.store.set_provider_enabled("counted", False)
    page.on_search(BoundingBox(48, 8, 49, 10))
    assert win.results.state == "filtered" and win.results.found() == found
    win.apply_filters(FilterSettings(min_rating=None, min_count=None), store=False)
    assert len(win.results.places()) == found


def test_only_the_first_fix_or_a_distance_sort_redraws_the_pins(app, counted):
    from taberna.rating.filters import FilterSettings, SortOrder

    win, _boxes = counted
    synced = []
    win._sync_pins = lambda: synced.append(True)
    view = win.main_page.map_view
    view.show_own_location(48.52, 9.05, 20)
    assert win.filter_page.origin_known and len(synced) == 1
    view.show_own_location(48.53, 9.05, 20)
    assert len(synced) == 1
    win.apply_filters(FilterSettings(sort=SortOrder.DISTANCE), store=False)
    win.filter_page.set_filters(FilterSettings(sort=SortOrder.DISTANCE))
    synced.clear()
    view.show_own_location(48.54, 9.05, 20)
    assert len(synced) == 1
    win.filter_page.set_filters(FilterSettings())


def test_a_distance_sort_waiting_for_the_position_is_not_counted(app):
    from taberna.rating.filters import FilterSettings, SortOrder
    from taberna.window import Window

    app.store.set_filters(FilterSettings(sort=SortOrder.DISTANCE))
    try:
        win = Window(app)
        assert win.filter_page.filters.sort is SortOrder.DISTANCE
        assert win.main_page.filter_button.get_label() == "Filters"
        assert not win.filter_page.reset_button.get_sensitive()
        win.main_page.map_view.show_own_location(48.52, 9.05, 20)
        assert win.main_page.filter_button.get_label() == "Filters (1)"
        assert win.filter_page.reset_button.get_sensitive()
    finally:
        app.store.set_filters(FilterSettings())


def test_the_app_action_opens_the_filters_of_the_active_window(app):
    from taberna.window import Window

    win = Window(app)
    win.present()
    _wait(lambda: app.props.active_window is win)
    app.activate_action("filters", None)
    assert win.navigation.get_visible_page() is win.filter_page
    win.destroy()


def test_a_map_zoomed_out_too_far_asks_to_zoom_in_and_keeps_the_places(app, counted):
    from taberna.map.view import SEARCH_ZOOM
    from taberna.places import BoundingBox

    win, boxes = counted
    page = win.main_page
    page.map_view.visible_box = lambda: BoundingBox(48, 8, 49, 10)
    toasts = []
    page.toasts.add_toast = toasts.append
    viewport = page.map_view.simple_map.get_viewport()
    # The limit itself is close enough.
    viewport.set_zoom_level(SEARCH_ZOOM)
    page.search_button.emit("clicked")
    _wait(lambda: not page.searching)
    found = page.map_view.pins.count()
    assert len(boxes) == 1 and found > 0 and toasts == []
    used = app.store.searches_this_month("counted")

    viewport.set_zoom_level(SEARCH_ZOOM - 0.1)
    page.search_button.emit("clicked")
    assert not page.searching
    _run_loop(0.2)
    assert [toast.get_title() for toast in toasts] == ["Zoom in to search"]
    assert len(boxes) == 1
    assert app.store.searches_this_month("counted") == used
    assert page.map_view.pins.count() == found


def test_a_search_without_places_says_so(counted):
    from taberna.places import BoundingBox

    win, _boxes = counted
    page = win.main_page
    toasts = []
    page.toasts.add_toast = toasts.append
    win.run_search(BoundingBox(0, 0, 1, 1), "cafe")
    _wait(lambda: not page.searching)
    # The list says it, a toast would repeat it.
    assert toasts == []
    assert win.results.state == "none"
    assert page.panel.title.get_label() == "Nothing Found"


def test_a_provider_without_places_is_named_beside_anothers_places(app, keys):
    from taberna.places import BoundingBox, FakeProvider
    from taberna.window import Window

    class Empty(FakeProvider):
        name = "Empty"

        def search(self, box, category, cancellable=None):
            return []

    found, empty = FakeProvider(), Empty()
    empty.id = "empty"
    for provider in (found, empty):
        app.store.set_provider_enabled(provider.id, True)
    with mock.patch.object(app, "providers", [found, empty]), mock.patch.object(app, "keys", keys):
        win = Window(app)
        _zoom_in(win)
        toasts = []
        win.main_page.toasts.add_toast = toasts.append
        win.run_search(BoundingBox(-90, -180, 90, 180), "cafe")
        _wait(lambda: not win.main_page.searching)
    assert [toast.get_title() for toast in toasts] == ["Empty found no places here"]
    assert win.results.state == "list"
    assert win.results.places() == win.main_page.map_view.pins.places()
    for provider in (found, empty):
        app.store.set_provider_enabled(provider.id, False)


def test_without_a_provider_switched_on_the_banner_asks_for_one(app, keys):
    from taberna.window import Window

    with mock.patch.object(app, "keys", keys):
        win = Window(app)
    assert win.main_page.key_banner.get_revealed()
    assert "provider" in win.main_page.key_banner.get_title()


def test_zoomed_out_without_a_provider_a_tap_asks_for_the_provider_first(app, keys):
    from taberna.map.view import SEARCH_ZOOM
    from taberna.window import Window

    with mock.patch.object(app, "keys", keys):
        win = Window(app)
        page = win.main_page
        page.map_view.simple_map.get_viewport().set_zoom_level(SEARCH_ZOOM - 1)
        toasts = []
        page.toasts.add_toast = toasts.append
        page.search_button.emit("clicked")
    # Zooming in would not help yet, so the toast names what would.
    assert [toast.get_title() for toast in toasts] == ["Switch on a rating provider to search"]
    # The sheet says it too, with the way to the fix.
    assert win.results.state == "failed"
    assert win.results.preferences_button.get_visible()


def test_the_main_page_fits_a_phone_with_changed_filters():
    from taberna.rating.filters import FilterSettings, SortOrder
    from taberna.ui.main_page import MainPage

    page = MainPage()
    page.show_filters(FilterSettings(min_rating=None, min_count=None, sort=SortOrder.COUNT))
    assert page.filter_button.get_label() == "Filters (3)"
    minimum, _natural, _b, _b2 = page.measure(Gtk.Orientation.HORIZONTAL, -1)
    # 360 px is the phone; the margin covers wider fonts (CI's screenshots
    # of v0.2.0 overflowed with a bar that measured 288 px here).
    assert minimum <= 300


MARIENPLATZ = {
    "lat": "48.1371436",
    "lon": "11.5753989",
    "name": "Marienplatz",
    "display_name": "Marienplatz, Altstadt-Lehel, München, Deutschland",
    "boundingbox": ["48.1321436", "48.1421436", "11.5703989", "11.5803989"],
}


def test_the_header_button_and_ctrl_f_open_the_page_once(app):
    from taberna.window import Window

    win = Window(app)
    assert app.get_accels_for_action("win.search-places") == ["<Control>f"]
    win.activate_action("win.search-places", None)
    win.activate_action("win.search-places", None)
    assert win.navigation.get_visible_page() is win.place_search
    assert win.navigation.get_navigation_stack().get_n_items() == 2


def test_choosing_a_place_goes_back_to_the_map_and_moves_it_there(app):
    from taberna.places import nominatim
    from taberna.window import Window

    win = Window(app)
    win.set_default_size(360, 720)
    win.present()
    win.place_search.geocoder = nominatim.Geocoder(
        lambda url, headers, cancellable: (200, json.dumps([MARIENPLATZ]).encode())
    )
    win.activate_action("win.search-places", None)
    win.place_search.search("Marienplatz")
    _wait(lambda: win.place_search.state == "results")
    win.place_search.list.emit("row-activated", win.place_search.list.get_row_at_index(0))
    assert win.navigation.get_visible_page() is win.main_page
    viewport = win.main_page.map_view.simple_map.get_viewport()
    # The area of Marienplatz (about 700 m) fills the phone: street level, not the city.
    _wait(
        lambda: abs(viewport.get_latitude() - 48.1371) < 0.0005
        and abs(viewport.get_longitude() - 11.5754) < 0.0005
        and viewport.get_zoom_level() > 13,
        10,
    )
    win.destroy()


def test_a_large_city_opens_close_enough_for_search_here(app):
    from taberna.places.nominatim import FoundPlace
    from taberna.places.place import BoundingBox
    from taberna.window import Window

    # Berlin's own area fills a phone at zoom 9.3, where Search Here only says "Zoom in to search".
    area = BoundingBox(south=52.338, west=13.088, north=52.676, east=13.761)
    berlin = FoundPlace("Berlin", "Deutschland", 52.5174, 13.3951, area, settlement=True)
    win = Window(app)
    win.set_default_size(360, 720)
    win.present()
    map_view = win.main_page.map_view
    viewport = map_view.simple_map.get_viewport()
    viewport.set_zoom_level(4)
    win.activate_action("win.search-places", None)
    win.go_to_place(berlin)
    _wait(lambda: abs(viewport.get_latitude() - 52.5174) < 0.0005 and map_view.can_search(), 10)
    assert viewport.get_zoom_level() < 11
    win.destroy()


def test_escape_in_the_search_entry_goes_back_to_the_map(app):
    from taberna.window import Window

    win = Window(app)
    win.present()
    win.activate_action("win.search-places", None)
    win.place_search.entry.emit("stop-search")
    assert win.navigation.get_visible_page() is win.main_page
    win.destroy()


def test_found_nothing_is_one_toast_for_every_such_provider():
    from taberna.window import found_nothing_text

    assert found_nothing_text(["A"]) == "A found no places here"
    assert found_nothing_text(["A", "B"]) == "A and B found no places here"
    assert found_nothing_text(["A", "B", "C"]) == "A, B and C found no places here"


def test_a_providers_error_toast_is_not_replaced_by_found_nothing(app, keys):
    from taberna.places import BoundingBox, FakeProvider, NetworkError
    from taberna.window import Window

    class Empty(FakeProvider):
        name = "Empty"

        def search(self, box, category, cancellable=None):
            return []

    found, empty, failing = FakeProvider(), Empty(), FakeProvider(error=NetworkError("no route"))
    empty.id, failing.id, failing.name = "empty", "failing", "Failing"
    for provider in (found, empty, failing):
        app.store.set_provider_enabled(provider.id, True)
    with mock.patch.object(app, "providers", [found, empty, failing]), mock.patch.object(app, "keys", keys):
        win = Window(app)
        _zoom_in(win)
        toasts = []
        win.main_page.toasts.add_toast = toasts.append
        win.run_search(BoundingBox(-90, -180, 90, 180), "cafe")
        _wait(lambda: not win.main_page.searching)
    for provider in (found, empty, failing):
        app.store.set_provider_enabled(provider.id, False)
    assert [toast.get_title() for toast in toasts] == ["Could not reach Failing"]
    assert win.results.state == "list"



def test_open_now_removes_the_closed_sample_places_from_list_and_pins(app, counted):
    """Issue #34, done when: switching on "Open Now" removes the closed
    places of the fake data from list and pins, without a request."""
    from taberna.places import BoundingBox
    from taberna.rating.filters import FilterSettings
    from taberna.ui import filters

    win, boxes = counted
    page = win.main_page
    assert win.filter_page.hours.get_visible() and win.filter_page.price.get_visible()
    win.filter_page.set_filters(FilterSettings())
    win.filter_page.category.set_selected(filters.CATEGORIES.index("restaurant"))
    page.on_search(BoundingBox(48, 8, 49, 10))
    _wait(lambda: not page.searching)
    before = win.results.places()
    assert {p.open_now for p in before} == {True, False, None}
    asked = len(boxes)
    win.filter_page.open_now.set_active(True)
    after = win.results.places()
    assert after == [p for p in before if p.open_now is not False]
    assert page.map_view.pins.places() == after
    assert page.filter_button.get_label() == "Filters (1)"
    assert any(row.status.startswith("Hours unknown") for row in win.results.rows())
    win.filter_page.prices.buttons[1].set_active(False)
    assert all(p.price != 1 for p in win.results.places())
    assert any(p.price is None for p in win.results.places())
    assert page.map_view.pins.places() == win.results.places()
    assert len(boxes) == asked
    win.filter_page.set_filters(FilterSettings())
    assert win.results.places() == before
    app.store.set_category(None)


def test_open_now_and_price_are_hidden_without_a_provider_that_gives_them(app, keys):
    from taberna.places import FakeProvider
    from taberna.rating.filters import FilterSettings
    from taberna.window import Window

    class Plain(FakeProvider):
        offers_open_now = False
        offers_price = False

    provider = Plain()
    provider.id = "plain"
    app.store.set_provider_enabled(provider.id, True)
    try:
        app.store.set_filters(FilterSettings(open_now=True))
        with mock.patch.object(app, "providers", [provider]), mock.patch.object(app, "keys", keys):
            win = Window(app)
            assert not win.filter_page.hours.get_visible() and not win.filter_page.price.get_visible()
            # The stored switch waits for a provider with hours and is not counted.
            assert win.filter_page.filters.open_now
            assert win.main_page.filter_button.get_label() == "Filters"
            provider.offers_open_now = True
            win.refresh()
            assert win.filter_page.hours.get_visible() and not win.filter_page.price.get_visible()
            assert win.main_page.filter_button.get_label() == "Filters (1)"
    finally:
        app.store.set_filters(FilterSettings())
        app.store.set_provider_enabled(provider.id, False)


def test_an_old_answer_says_its_time_on_the_place_page(app, counted):
    """Issue #105: from the list and for a favourite the search lacks."""
    from datetime import datetime, timedelta

    from taberna.places import BoundingBox
    from taberna.ui.result_row import as_of_text

    win, _boxes = counted
    provider = app.providers[0]
    fetched = datetime.now() - timedelta(minutes=20)
    clocks = (win.results.clock, win.favourite_places.clock)
    win.results.clock = win.favourite_places.clock = lambda: fetched
    known = [p for p in provider.search(BoundingBox(-90, -180, 90, 180), None) if p.open_now is not None]
    try:
        win.main_page.on_search(BoundingBox(48, 8, 49, 10))
        _wait(lambda: not win.main_page.searching)
        place = next(p for p in win.results.places() if p.open_now is not None)
        win.open_place(place)
        page = win.navigation.get_visible_page()
        state = "Open" if place.open_now else "Closed"
        assert page.status_row.get_subtitle() == f"{state} as of {as_of_text(fetched, datetime.now())}"
        win.navigation.pop_to_page(win.main_page)
        # Favourites keep an answer after the list is gone.
        win.results.clear()
        favourite = known[0]
        win.favourite_places.remember(provider.id, [favourite])
        win.open_place(favourite, provider.id)
        state = "Open" if favourite.open_now else "Closed"
        page = win.navigation.get_visible_page()
        assert page.status_row.get_subtitle() == f"{state} as of {as_of_text(fetched, datetime.now())}"
        # A new search's answer is "now" again.
        win.navigation.pop_to_page(win.main_page)
        win.favourite_places.clock = datetime.now
        win.favourite_places.remember(provider.id, [favourite])
        win.open_place(favourite, provider.id)
        assert win.navigation.get_visible_page().status_row.get_subtitle() == f"{state} now"
    finally:
        win.results.clock, win.favourite_places.clock = clocks
        win.navigation.pop_to_page(win.main_page)


def test_a_favourite_the_category_hides_is_on_the_map_and_opens_its_place(app, counted):
    from taberna.places import BoundingBox
    from taberna.ui import filters
    from taberna.ui.favourites_page import FavouritesPage

    win, _boxes = counted
    provider = app.providers[0]
    win.present()
    cafe = next(p for p in provider.search(BoundingBox(-90, -180, 90, 180), "cafe"))
    app.favourites.add(cafe, provider.id, provider.favourite_fields)
    try:
        win.filter_page.category.set_selected(filters.CATEGORIES.index("restaurant"))
        win.main_page.on_search(BoundingBox(48, 8, 49, 10))
        _wait(lambda: win.main_page.map_view.pins.count() > 0)
        pins = win.main_page.map_view.pins
        assert cafe.id not in [p.id for p in win.results.places()]
        assert [p.id for p in pins.favourite_places()] == [cafe.id]
        # After the search its details came from the provider.
        _wait(lambda: pins.favourite_places()[0].rating is not None)
        # The provider's terms: the map names it too, not only the list.
        assert win.main_page.map_view.pin_attribution.get_label() == provider.attribution
        pin = next(p for p in pins if getattr(p, "place", None) and p.place.id == cafe.id)
        pin.button.emit("clicked")
        pin.button.emit("clicked")
        page = win.navigation.get_visible_page()
        assert page.get_tag() == "place" and page.place.id == cafe.id
        assert page.star.starred()
        win.navigation.pop_to_page(win.main_page)
        # The same place from the main menu's Favourites page.
        app.lookup_action("favourites").activate(None)
        favourites = win.navigation.get_visible_page()
        assert isinstance(favourites, FavouritesPage) and favourites.state == "list"
        assert [row.get_title() for row in favourites.rows] == [cafe.name]
        favourites.rows[0].emit("activated")
        assert win.navigation.get_visible_page().place == cafe
    finally:
        app.favourites.remove(provider.id, cafe.id)
    assert win.main_page.map_view.pins.favourite_places() == []
    assert win.favourites_page.state == "empty"
    assert not win.main_page.map_view.pin_attribution.get_visible()


def test_a_place_two_providers_know_appears_once_with_both_ratings_on_its_page(app, keys):
    """Issue #40, "Done when"."""
    from taberna.places import BoundingBox, FakeProvider, SecondFakeProvider
    from taberna.window import Window

    providers = [FakeProvider(), SecondFakeProvider()]
    for provider in providers:
        app.store.set_provider_enabled(provider.id, True)
    with mock.patch.object(app, "providers", providers), mock.patch.object(app, "keys", keys):
        win = Window(app)
        _zoom_in(win)
        win.run_search(BoundingBox(-90, -180, 90, 180), "restaurant")
        _wait(lambda: not win.main_page.searching)
        pins = win.main_page.map_view.pins
        assert win.results.places() == pins.places()
        (place,) = [p for p in pins.places() if "vista" in p.name.lower()]
        assert place.keys == {("Sample data", "fake-009"), ("Second sample", "second-001")}
        row = next(r for r in win.results.rows() if r.place == place)
        row.emit("activated")
        assert pins.selected == place and row.selected
        row.emit("activated")
        page = win.navigation.get_visible_page()
        assert [r.get_title() for r in page.provider_rows] == ["Sample data", "Second sample"]
        assert [r.get_subtitle().split("\n")[0] for r in page.provider_rows] == [
            "★ 4.4 · 3,100 ratings",
            "★ 4.1 · 860 ratings",
        ]
        assert [r.get_subtitle().split("\n")[1] for r in page.provider_rows] == [p.attribution for p in providers]
        page.star.emit("clicked")
        (entry,) = app.favourites.entries()
        assert entry.keys == (("fake", "fake-009"), ("fake-two", "second-001"))
        # One pin still, now with the star, and one row on the Favourites page.
        assert pins.favourite_places() == []
        assert [p.favourite for p in pins if getattr(p, "place", None) == place] == [True]
        win.favourites_page.rows[0].emit("activated")
        assert win.navigation.get_visible_page().place == place
        app.favourites.remove("fake-two", "second-001")
        win.destroy()
    for provider in providers:
        app.store.set_provider_enabled(provider.id, False)
