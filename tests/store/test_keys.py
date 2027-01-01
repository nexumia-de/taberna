"""The provider keys: kept per provider, over a restart, only in the keyring."""

import logging
from unittest import mock

from phosh_toolkit.keyring import Keyring

from taberna.places import FakeProvider
from taberna.store import keys as keys_module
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


def test_a_key_the_keyring_did_not_take_is_for_this_session_only(keyring):
    keyring.works = False
    keys = ProviderKeys(keyring)
    keys.set("fake-key", KEY)
    assert keys.get("fake-key") == KEY
    assert keys.session_only("fake-key")
    keyring.restart()
    keys = ProviderKeys(keyring)
    assert keys.get("fake-key") is None
    assert not keys.session_only("fake-key")


def test_a_key_the_keyring_took_or_none_is_not_for_this_session_only(keys):
    assert not keys.session_only("fake-key")
    keys.set("fake-key", KEY)
    assert not keys.session_only("fake-key")


def test_the_toolkits_keyring_reports_a_refused_key(monkeypatch):
    """The real `Keyring` without libsecret, not the fake one."""
    monkeypatch.delenv("PHOSH_TOOLKIT_TEST_KEYRING", raising=False)
    keyring = Keyring("de.nexumia.Taberna.Test", {})
    monkeypatch.setattr(keyring, "_secret", lambda: None)
    keys = ProviderKeys(keyring)
    keys.set("fake-key", KEY)
    assert keys.session_only("fake-key")
    keys.clear("fake-key")
    assert not keys.session_only("fake-key")


def run_at_once(fn, done=None, *args):
    done(fn(*args), None)


def test_load_asks_the_keyring_once_and_tells_the_listeners(keyring):
    keyring.secrets["provider-key-fake-key"] = KEY
    keys = ProviderKeys(keyring)
    heard = []
    keys.connect(lambda: heard.append(keys.get("fake-key")))
    assert not keys.known("fake-key")
    with mock.patch.object(keys_module.tasks, "run", run_at_once):
        keys.load("fake-key")
    assert keys.known("fake-key")
    assert heard == [KEY]
    keyring.secrets.clear()
    assert keys.get("fake-key") == KEY


def test_a_key_saved_while_the_lookup_runs_is_kept(keys):
    pending = []
    with mock.patch.object(keys_module.tasks, "run", lambda *call: pending.append(call)):
        keys.load("fake-key")
    keys.set("fake-key", KEY)
    fn, done, *args = pending[0]
    done(None, None)
    assert keys.get("fake-key") == KEY


def test_the_keyring_entry_is_named_after_the_app_and_provider(keyring):
    provider = FakeProvider(requires_key=True)
    ProviderKeys(keyring, providers=[provider]).set(provider.id, KEY)
    assert keyring.stored_labels == {"provider-key-fake-key": "Good Places Sample data key"}
