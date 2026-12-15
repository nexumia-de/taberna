"""The map position kept over a restart (no GTK)."""

import json

import pytest

from taberna.map import state
from taberna.map.state import ViewState, ViewStore


def test_first_start_shows_germany(tmp_path):
    loaded = ViewStore(tmp_path).load()
    assert loaded == ViewState(state.DEFAULT_LATITUDE, state.DEFAULT_LONGITUDE, state.DEFAULT_ZOOM)
    assert 47 < loaded.latitude < 55 and 5 < loaded.longitude < 16


def test_position_and_zoom_survive_a_restart(tmp_path):
    ViewStore(tmp_path).save(ViewState(52.52, 13.405, 14.25))
    assert ViewStore(tmp_path).load() == ViewState(52.52, 13.405, 14.25)


def test_a_broken_file_gives_the_default_and_is_kept(tmp_path):
    (tmp_path / "map.json").write_text("{not json")
    assert ViewStore(tmp_path).load() == ViewState()
    assert (tmp_path / "map.bad").exists()


@pytest.mark.parametrize(
    "account",
    [
        {"latitude": "north", "longitude": 10, "zoom": 6},
        {"latitude": None, "longitude": 10, "zoom": 6},
        {"latitude": 91, "longitude": 10, "zoom": 6},
        {"latitude": 50, "longitude": 181, "zoom": 6},
        {"latitude": float("nan"), "longitude": 10, "zoom": 6},
        {"latitude": 50, "longitude": 10, "zoom": float("inf")},
    ],
)
def test_an_unusable_position_gives_the_default(tmp_path, account):
    (tmp_path / "map.json").write_text(json.dumps({"version": 1, "account": account}))
    assert ViewStore(tmp_path).load() == ViewState()


def test_zoom_is_kept_within_the_limits(tmp_path):
    ViewStore(tmp_path).save(ViewState(50, 10, 99))
    assert ViewStore(tmp_path).load().zoom == state.MAX_ZOOM
    ViewStore(tmp_path).save(ViewState(50, 10, -3))
    assert ViewStore(tmp_path).load().zoom == state.MIN_ZOOM


def test_saving_in_a_read_only_place_does_not_raise(tmp_path):
    blocked = tmp_path / "file"
    blocked.write_text("x")
    ViewStore(blocked / "dir").save(ViewState())
