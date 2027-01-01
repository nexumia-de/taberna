"""The stored style: default, round trip, a restart and broken files."""

import pytest

from taberna.store.settings import Store


def test_style_defaults_to_follow_system(tmp_path):
    assert Store(tmp_path / "settings.json").load().style == "system"


@pytest.mark.parametrize("style", ["system", "light", "dark"])
def test_style_survives_a_restart(tmp_path, style):
    path = tmp_path / "config" / "settings.json"
    Store(path).set_style(style)
    # A new Store object stands for the next start of the app.
    assert Store(path).load().style == style


def test_unknown_keys_are_dropped_and_a_broken_file_starts_over(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text('{"version": 1, "account": {"style": "dark", "gone": 1}}')
    assert Store(path).load().style == "dark"
    path.write_text("not json")
    assert Store(path).load().style == "system"
    assert path.with_suffix(".bad").exists()


def test_default_path_is_in_the_config_directory(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    assert Store().path == tmp_path / "taberna" / "settings.json"


def test_a_file_from_before_the_filter_page_opens_with_the_default_filters(tmp_path):
    from taberna.rating.filters import FilterSettings

    path = tmp_path / "settings.json"
    # What v0.2.2 wrote: version 1 without the filter keys.
    path.write_text(
        '{"version": 1, "account": {"style": "dark", "providers": ["fake"], "category": "cafe",'
        ' "searches": {}, "place_search_server": ""}}'
    )
    store = Store(path)
    assert store.filters() == FilterSettings()
    settings = store.load()
    assert (settings.style, settings.providers, settings.category) == ("dark", ["fake"], "cafe")


def test_filters_survive_a_restart(tmp_path):
    from taberna.rating.filters import FilterSettings, SortOrder

    path = tmp_path / "settings.json"
    chosen = FilterSettings(min_rating=None, min_count=100, sort=SortOrder.COUNT)
    Store(path).set_filters(chosen)
    assert Store(path).filters() == chosen
    assert Store(path).load().style == "system"


@pytest.mark.parametrize(
    ("key", "value"),
    [("min_rating", 7), ("min_rating", "4"), ("min_count", -1), ("min_count", True), ("sort", "nearest"),
     ("sort", "score"), ("min_score", 4.2)],
)
def test_a_stored_filter_the_app_cannot_use_falls_back_to_its_default(tmp_path, key, value):
    import json

    from taberna.rating.filters import FilterSettings

    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"version": 1, "account": {"min_count": 50, key: value}}))
    expected = FilterSettings(min_count=FilterSettings.min_count if key == "min_count" else 50)
    assert Store(path).filters() == expected


def test_a_file_from_before_the_trust_row_opens_with_medium(tmp_path):
    from taberna.rating.bayes import Trust
    from taberna.rating.filters import FilterSettings, SortOrder

    path = tmp_path / "settings.json"
    # What main wrote before issue #33: the filters, but no "trust".
    path.write_text(
        '{"version": 1, "account": {"style": "dark", "providers": ["fake"], "category": "cafe",'
        ' "searches": {}, "place_search_server": "", "min_rating": 4.4, "min_count": 50,'
        ' "min_score": null, "sort": "count"}}'
    )
    store = Store(path)
    assert store.trust() is Trust.MEDIUM
    assert store.filters() == FilterSettings(min_rating=4.4, min_count=50, sort=SortOrder.COUNT)
    store.set_trust(Trust.LOW)
    again = Store(path)
    assert again.trust() is Trust.LOW
    assert again.filters() == FilterSettings(min_rating=4.4, min_count=50, sort=SortOrder.COUNT)
    assert again.load().style == "dark"


@pytest.mark.parametrize("trust", ["high", "medium", "low"])
def test_trust_survives_a_restart(tmp_path, trust):
    from taberna.rating.bayes import Trust

    path = tmp_path / "settings.json"
    Store(path).set_trust(Trust(trust))
    assert Store(path).trust() is Trust(trust)


@pytest.mark.parametrize("value", ["none", 2, None, ["low"], {"x": 1}])
def test_a_stored_trust_the_app_cannot_use_is_medium(tmp_path, value):
    import json

    from taberna.rating.bayes import Trust

    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"version": 1, "account": {"trust": value}}))
    assert Store(path).trust() is Trust.MEDIUM


def test_a_file_from_before_open_now_and_price_keeps_its_filters(tmp_path):
    from taberna.rating.filters import FilterSettings, SortOrder

    path = tmp_path / "settings.json"
    # What main wrote before issue #34: every filter but "open_now" and "prices".
    path.write_text(
        '{"version": 1, "account": {"style": "dark", "providers": ["fake"], "category": "bar",'
        ' "searches": {"fake": {"month": "2026-12", "count": 3}}, "place_search_server": "",'
        ' "min_rating": 3.6, "min_count": null, "min_score": null, "sort": "rating", "trust": "low"}}'
    )
    store = Store(path)
    old = FilterSettings(min_rating=3.6, min_count=None, sort=SortOrder.RATING)
    assert store.filters() == old
    assert not old.open_now and old.prices == {1, 2, 3, 4}
    store.set_filters(FilterSettings(open_now=True, prices=frozenset({1, 2})))
    again = Store(path)
    assert again.filters() == FilterSettings(open_now=True, prices=frozenset({1, 2}))
    settings = again.load()
    assert (settings.style, settings.category, settings.trust) == ("dark", "bar", "low")
    assert settings.searches == {"fake": {"month": "2026-12", "count": 3}}


@pytest.mark.parametrize(
    ("key", "value"),
    [("open_now", "yes"), ("open_now", 1), ("open_now", None), ("prices", [0, 2]), ("prices", [5]),
     ("prices", "1234"), ("prices", [True]), ("prices", [1.0]), ("prices", None)],
)
def test_a_stored_open_now_or_price_the_app_cannot_use_falls_back(tmp_path, key, value):
    import json

    from taberna.rating.filters import FilterSettings

    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"version": 1, "account": {"min_count": 50, key: value}}))
    assert Store(path).filters() == FilterSettings(min_count=50)


def test_an_empty_price_selection_opens_with_every_level(tmp_path):
    # The page keeps one level on; an edited file with none would hide
    # every place with a price while all four buttons show off.
    from taberna.rating.filters import FilterSettings

    path = tmp_path / "settings.json"
    Store(path).set_filters(FilterSettings(prices=frozenset()))
    assert Store(path).filters().prices == {1, 2, 3, 4}


def test_a_file_from_before_the_openstreetmap_switch_opens_with_it_on(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text('{"version": 1, "account": {"style": "dark", "trust": "low"}}')
    store = Store(path)
    assert store.osm_details()
    assert (store.load().style, store.load().trust) == ("dark", "low")


def test_the_openstreetmap_switch_survives_a_restart(tmp_path):
    path = tmp_path / "settings.json"
    Store(path).set_osm_details(False)
    assert not Store(path).osm_details()


@pytest.mark.parametrize("stored", [True, False])
def test_the_openstreetmap_switch_of_v0_3_0_stays_as_it_was(tmp_path, stored):
    """v0.3.0 asked another server (#130); who switched it off keeps it off."""
    import json

    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"version": 1, "account": {"style": "dark", "osm_details": stored}}))
    store = Store(path)
    assert store.osm_details() is stored
    store.set_style("light")
    assert Store(path).osm_details() is stored


@pytest.mark.parametrize("value", ['"no"', "null", "1"])
def test_a_broken_openstreetmap_switch_sends_nothing(tmp_path, value):
    path = tmp_path / "settings.json"
    path.write_text(f'{{"version": 1, "account": {{"osm_details": {value}}}}}')
    assert not Store(path).osm_details()


def test_a_file_from_before_hide_hints_keeps_its_filters_and_hides_nothing(tmp_path):
    from taberna.rating.filters import FilterSettings, SortOrder

    path = tmp_path / "settings.json"
    # What main wrote before issue #42: every filter but "hide_hints".
    path.write_text(
        '{"version": 1, "account": {"style": "dark", "providers": ["fake"], "category": "bar",'
        ' "searches": {}, "place_search_server": "", "min_rating": 3.6, "min_count": null,'
        ' "min_score": null, "sort": "rating", "open_now": true, "prices": [1, 2], "trust": "low"}}'
    )
    store = Store(path)
    old = FilterSettings(
        min_rating=3.6, min_count=None, sort=SortOrder.RATING, open_now=True, prices=frozenset({1, 2})
    )
    assert store.filters() == old and not old.hide_hints
    store.set_filters(FilterSettings(hide_hints=True))
    again = Store(path)
    assert again.filters() == FilterSettings(hide_hints=True)
    assert (again.load().style, again.load().category, again.load().trust) == ("dark", "bar", "low")


@pytest.mark.parametrize("value", ["yes", 1, None])
def test_a_stored_hide_hints_the_app_cannot_use_is_off(tmp_path, value):
    import json

    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"version": 1, "account": {"hide_hints": value}}))
    assert Store(path).filters().hide_hints is False
