"""The provider keys: kept per provider, over a restart, only in the keyring."""

import logging

from taberna.store.keys import ProviderKeys
from taberna.store.settings import Store

KEY = "k3y-1234-secret"


def test_no_key_at_first(keys):
    assert keys.get("fake-key") is None


def test_a_key_survives_a_restart(keyring):
    ProviderKeys(keyring).set("fake-key", KEY)
    # A new object on the same keyring stands for the next start of the app.
    assert ProviderKeys(keyring).get("fake-key") == KEY


def test_one_key_per_provider(keys):
    keys.set("a", "key-a")
    keys.set("b", "key-b")
    keys.clear("a")
    assert keys.get("a") is None
    assert keys.get("b") == "key-b"


def test_clear_removes_the_key_from_the_keyring(keys, keyring):
    keys.set("fake-key", KEY)
    keys.clear("fake-key")
    assert keys.get("fake-key") is None
    assert keyring.secrets == {}


def test_listeners_hear_of_set_and_clear(keys):
    heard = []
    keys.connect(lambda: heard.append(keys.get("fake-key")))
    keys.set("fake-key", KEY)
    keys.clear("fake-key")
    assert heard == [KEY, None]


def test_the_key_is_neither_in_the_settings_file_nor_in_the_log(keys, tmp_path, caplog):
    store = Store(tmp_path / "settings.json")
    store.set_style("dark")
    with caplog.at_level(logging.DEBUG):
        keys.set("fake-key", KEY)
        keys.clear("fake-key")
    assert KEY not in (tmp_path / "settings.json").read_text()
    assert KEY not in caplog.text
    assert "fake-key" in caplog.text


def test_default_keyring_in_memory_mode_never_touches_the_host(monkeypatch):
    monkeypatch.setenv("PHOSH_TOOLKIT_TEST_KEYRING", "memory")
    keys = ProviderKeys()
    keys.set("fake-key", KEY)
    assert keys.get("fake-key") == KEY
    keys.clear("fake-key")
    assert keys.get("fake-key") is None
