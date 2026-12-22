"""The Filters page and the filter settings it edits."""

import pytest

gi = pytest.importorskip("gi")
try:
    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
except ValueError:
    pytest.skip("GTK or libadwaita typelibs missing", allow_module_level=True)

from gi.repository import Adw, Gtk  # noqa: E402

from taberna.rating import filters as rating_filters  # noqa: E402
from taberna.rating.filters import FilterSettings, SortOrder  # noqa: E402
from taberna.ui import filters  # noqa: E402


@pytest.fixture
def page():
    from taberna.ui.filters import FilterPage

    Adw.init()
    page = FilterPage()
    page.changes = []
    page.categories = []
    page.on_change = page.changes.append
    page.on_category = page.categories.append
    return page


def _sorts(page):
    model = page.sort.get_model()
    return [model.get_string(i) for i in range(model.get_n_items())]


def test_the_page_shows_the_defaults(page):
    assert page.rating_value.get_label() == "4.0 or more"
    assert page.count.get_selected_item().get_string() == "20 or more"
    assert page.sort.get_selected_item().get_string() == "Provider Order"
    assert not page.reset_button.get_sensitive()


def test_each_row_changes_one_setting_at_once(page):
    page.rating.set_value(0)
    assert page.changes[-1] == FilterSettings(min_rating=None)
    assert page.rating_value.get_label() == "Any"
    page.count.set_selected(filters.COUNT_STEPS.index(100))
    assert page.changes[-1] == FilterSettings(min_rating=None, min_count=100)
    page.count.set_selected(0)
    assert page.changes[-1].min_count is None
    page.sort.set_selected(_sorts(page).index("Number of Ratings"))
    assert page.changes[-1].sort is SortOrder.COUNT
    assert len(page.changes) == 4
    assert page.reset_button.get_sensitive()


def test_the_slider_has_off_and_the_steps_from_3_to_4_8(page):
    assert filters.RATING_STEPS[0] is None
    assert filters.RATING_STEPS[1:] == pytest.approx([3.0 + 0.2 * i for i in range(10)])
    page.rating.set_value(len(filters.RATING_STEPS) - 1)
    assert page.changes[-1].min_rating == 4.8
    assert page.rating_value.get_label() == "4.8 or more"


def test_counts_are_0_10_20_50_100_500():
    assert filters.COUNT_STEPS == (0, 10, 20, 50, 100, 500)


def test_distance_is_offered_only_with_the_own_position_and_score_not_while_hidden(page):
    assert not rating_filters.SCORE_SHOWN
    assert _sorts(page) == ["Provider Order", "Rating", "Number of Ratings"]
    page.set_origin_known(True)
    assert _sorts(page) == ["Provider Order", "Rating", "Number of Ratings", "Distance"]
    assert page.changes == []


def test_a_stored_distance_sort_waits_for_the_own_position(page):
    page.set_filters(FilterSettings(sort=SortOrder.DISTANCE))
    assert page.sort.get_selected_item().get_string() == "Provider Order"
    assert filters.effective(page.filters, False).sort is SortOrder.PROVIDER
    page.set_origin_known(True)
    assert page.sort.get_selected_item().get_string() == "Distance"
    assert page.filters.sort is SortOrder.DISTANCE


def test_a_value_between_the_steps_applies_as_the_step_shown():
    from taberna.ui.filters import FilterPage

    Adw.init()
    page = FilterPage(FilterSettings(min_rating=2.5, min_count=15))
    assert page.rating_value.get_label() == "3.0 or more"
    assert page.count.get_selected_item().get_string() == "10 or more"
    assert page.filters == FilterSettings(min_rating=3.0, min_count=10)


def test_the_category_applies_with_the_next_search(page):
    page.set_category("bar")
    assert page.categories == []
    page.category.set_selected(filters.CATEGORIES.index("cafe"))
    assert page.categories == ["cafe"] and page.selected_category() == "cafe"
    assert page.changes == []
    assert page.category.get_subtitle() == filters.CATEGORY_HINT


def test_reset_goes_back_to_the_defaults_and_can_be_undone(page):
    changed = FilterSettings(min_rating=None, min_count=500, sort=SortOrder.RATING)
    page.set_filters(changed)
    page.reset()
    assert page.changes[-1] == FilterSettings()
    assert page.count.get_selected_item().get_string() == "20 or more"
    assert not page.reset_button.get_sensitive()
    page._undo_toast.emit("button-clicked")
    assert page.changes[-1] == changed


@pytest.mark.parametrize(
    ("settings", "label"),
    [
        (FilterSettings(), "Filters"),
        (FilterSettings(min_count=0), "Filters (1)"),
        (FilterSettings(min_rating=4.6, sort=SortOrder.RATING), "Filters (2)"),
    ],
)
def test_the_button_says_how_many_filters_differ(settings, label):
    assert filters.button_label(settings) == label


def test_no_count_filter_is_the_same_as_zero():
    assert filters.changed_count(FilterSettings(min_count=None)) == filters.changed_count(FilterSettings(min_count=0))


def test_the_page_scrolls_and_focuses_no_text_field(page):
    prefs = page.toasts.get_child()
    assert isinstance(prefs, Adw.PreferencesPage)
    window = Adw.ApplicationWindow(default_width=360, default_height=720)
    view = Adw.NavigationView()
    view.add(page)
    window.set_content(view)
    window.present()
    for _ in range(20):
        from gi.repository import GLib

        GLib.MainContext.default().iteration(False)
    focus = window.get_focus()
    assert not isinstance(focus, (Gtk.Text, Gtk.Entry, Gtk.Editable))
    minimum = page.measure(Gtk.Orientation.HORIZONTAL, -1)[0]
    assert minimum <= 360
    window.destroy()
