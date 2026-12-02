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
