"""The provider key row in the Preferences and the main page without a key."""

import logging
from unittest import mock

import pytest

gi = pytest.importorskip("gi")
try:
    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
except ValueError:
    pytest.skip("GTK or libadwaita typelibs missing", allow_module_level=True)

from gi.repository import Adw, GLib, Gtk  # noqa: E402
from phosh_toolkit import feedback_report, tasks  # noqa: E402
from phosh_toolkit.redact import redact  # noqa: E402

from taberna.places import FakeProvider, NetworkError, QuotaExceeded  # noqa: E402
from taberna.places.provider import KeyRejected  # noqa: E402
from taberna.store.settings import Store  # noqa: E402
from taberna.ui import preferences, provider_key  # noqa: E402

KEY = "sample-key"
WRONG = "wrong-k3y-9876"
REAL_RUN = tasks.run


@pytest.fixture(autouse=True)
def sync_tasks():
    """Run the check at once instead of in a worker thread."""

    def run(fn, done=None, *args):
        try:
            result = fn(*args)
        except Exception as error:
            done(None, error)
        else:
            done(result, None)

    with mock.patch.object(provider_key.tasks, "run", run):
        yield


@pytest.fixture
def provider():
    return FakeProvider(requires_key=True)


@pytest.fixture
def toasts():
    return []


@pytest.fixture
def group(provider, keys, toasts):
    return provider_key.ProviderKeyGroup(provider, keys, toasts.append)


def _all(widget, kind):
    found = [widget] if isinstance(widget, kind) else []
    child = widget.get_first_child()
    while child is not None:
        found += _all(child, kind)
        child = child.get_next_sibling()
    return found


def _enter(group, text):
    group._entry.set_text(text)
    group._entry.emit("apply")


def test_group_shows_the_providers_description_and_link(group, provider):
    assert group.get_description() == provider.key_help.text
    assert provider.key_help.link_label in [r.get_title() for r in _all(group, Adw.ActionRow)]


def test_group_without_a_key_says_so_and_cannot_remove(group):
    assert group._status.get_title() == "No key yet."
    assert not group._remove.get_sensitive()


def _deferred(pending):
    """A `tasks.run` that keeps each call until the test delivers it."""
    return lambda fn, done=None, *args: pending.append(lambda: done(fn(*args), None))


def test_group_opened_while_the_keyring_is_locked_does_not_wait(keys, keyring, provider):
    keyring.secrets["provider-key-fake-key"] = KEY
    keyring.lookup = mock.Mock(wraps=keyring.lookup)
    pending = []
    with mock.patch.object(provider_key.tasks, "run", _deferred(pending)):
        group = provider_key.ProviderKeyGroup(provider, keys, [].append)
        again = provider_key.ProviderKeyGroup(provider, keys, [].append)
    assert keyring.lookup.call_count == 0
    assert len(pending) == 1
    assert group._status.get_title() == "Looking up the key…"
    assert not group._remove.get_sensitive()
    pending.pop()()
    assert keyring.lookup.call_count == 1
    for opened in (group, again):
        assert opened._status.get_title() == "A key is saved."
        assert opened._remove.get_sensitive()


def test_a_key_saved_while_the_keyring_is_locked_keeps_its_status(keys, provider):
    pending = []
    with mock.patch.object(provider_key.tasks, "run", _deferred(pending)):
        group = provider_key.ProviderKeyGroup(provider, keys, [].append)
        _enter(group, KEY)
    lookup, check = pending
    check()
    lookup()
    assert keys.get(provider.id) == KEY
    assert group._status.get_title() == "Key works"
    assert group._remove.get_sensitive()


def test_a_working_key_is_kept_and_reported(group, keys, provider):
    _enter(group, f"  {KEY} ")
    assert keys.get(provider.id) == KEY
    assert group._status.get_title() == "Key works"
    assert group._entry.get_text() == ""
    assert group._remove.get_sensitive()


def test_a_rejected_key_is_not_kept_and_the_reason_is_shown(group, keys, provider):
    _enter(group, WRONG)
    assert keys.get(provider.id) is None
    assert group._status.get_title() == "The sample provider only accepts sample-key."


@pytest.mark.parametrize("error", [NetworkError("No connection."), QuotaExceeded("Used up.")])
def test_a_key_that_could_not_be_checked_is_kept_with_the_reason(keys, toasts, error):
    provider = FakeProvider(error=error, requires_key=True)
    group = provider_key.ProviderKeyGroup(provider, keys, toasts.append)
    _enter(group, WRONG)
    assert keys.get(provider.id) == WRONG
    assert group._status.get_title() == f"Key saved, but not checked: {error}"


def test_a_bug_in_the_check_is_not_shown_and_keeps_nothing(keys, toasts, caplog):
    provider = FakeProvider(requires_key=True)
    provider.check_key = mock.Mock(side_effect=RuntimeError(f"boom {WRONG}"))
    group = provider_key.ProviderKeyGroup(provider, keys, toasts.append)
    with caplog.at_level(logging.DEBUG):
        _enter(group, WRONG)
    assert keys.get(provider.id) is None
    assert group._status.get_title() == "The key could not be checked."
    assert WRONG not in caplog.text


@pytest.mark.parametrize(
    "error", [KeyRejected(f"Key {WRONG} is not valid."), RuntimeError(f"boom {WRONG}")]
)
def test_the_worker_logs_no_key_when_the_check_fails(keys, toasts, caplog, error):
    provider = FakeProvider(requires_key=True)
    provider.check_key = mock.Mock(side_effect=error)
    group = provider_key.ProviderKeyGroup(provider, keys, toasts.append)
    with mock.patch.object(provider_key.tasks, "run", REAL_RUN), caplog.at_level(logging.DEBUG):
        _enter(group, WRONG)
        context = GLib.MainContext.default()
        for _ in range(500):
            if group._entry.get_sensitive():
                break
            context.iteration(False)
            GLib.usleep(2000)
    assert group._entry.get_sensitive()
    assert WRONG not in caplog.text
    assert "task failed" not in caplog.text


def test_an_empty_entry_checks_nothing(group, provider):
    with mock.patch.object(provider, "check_key") as check:
        _enter(group, "   ")
    check.assert_not_called()


def test_the_providers_reason_never_shows_the_key(keys, toasts):
    provider = FakeProvider(requires_key=True)
    provider.check_key = mock.Mock(side_effect=KeyRejected(f"Key {WRONG} is not valid."))
    group = provider_key.ProviderKeyGroup(provider, keys, toasts.append)
    _enter(group, WRONG)
    assert WRONG not in group._status.get_title()


def test_removing_the_key_clears_it_and_offers_undo(group, keys, provider, toasts):
    keys.set(provider.id, KEY)
    group._remove.emit("activated")
    assert keys.get(provider.id) is None
    assert not group._remove.get_sensitive()
    (toast,) = toasts
    assert toast.get_button_label() == "Undo"
    toast.emit("button-clicked")
    assert keys.get(provider.id) == KEY
    assert group._status.get_title() == "A key is saved."


def test_undo_keeps_a_key_saved_after_the_removal(group, keys, provider, toasts):
    keys.set(provider.id, WRONG)
    group._remove.emit("activated")
    _enter(group, KEY)
    toasts[0].emit("button-clicked")
    assert keys.get(provider.id) == KEY


def test_a_stored_key_shows_as_saved(provider, keys, toasts):
    keys.set(provider.id, KEY)
    group = provider_key.ProviderKeyGroup(provider, keys, toasts.append)
    assert group._status.get_title() == "A key is saved."
    assert group._remove.get_sensitive()


def _shown(group):
    return group._status.get_title(), group._status.get_subtitle()


def test_a_key_the_keyring_did_not_take_says_for_this_session_only(keyring, keys, provider, toasts):
    keyring.works = False
    group = provider_key.ProviderKeyGroup(provider, keys, toasts.append)
    _enter(group, KEY)
    assert _shown(group) == ("Key works. Saved for this session only", provider_key.SESSION_ONLY_REASON)
    assert group._icon.has_css_class("warning")
    # Preferences opened again later.
    again = provider_key.ProviderKeyGroup(provider, keys, toasts.append)
    assert _shown(again) == ("Saved for this session only", provider_key.SESSION_ONLY_REASON)
    assert again._icon.has_css_class("warning")
    assert again._remove.get_sensitive()


def test_an_unchecked_key_the_keyring_did_not_take_says_both(keyring, keys, toasts):
    keyring.works = False
    provider = FakeProvider(error=NetworkError("No connection."), requires_key=True)
    group = provider_key.ProviderKeyGroup(provider, keys, toasts.append)
    _enter(group, KEY)
    assert group._status.get_title() == "Saved for this session only, not checked: No connection."


def test_the_session_only_note_goes_with_the_key(keyring, keys, provider, toasts):
    keyring.works = False
    group = provider_key.ProviderKeyGroup(provider, keys, toasts.append)
    _enter(group, KEY)
    group._remove.emit("activated")
    assert _shown(group) == ("No key yet.", "")
    toasts[0].emit("button-clicked")
    assert group._status.get_title() == "Saved for this session only"
    keyring.works = True
    _enter(group, KEY)
    assert _shown(group) == ("Key works", "")


def test_the_link_opens_the_providers_page(group, provider):
    with mock.patch.object(Gtk.UriLauncher, "launch") as launch:
        link = next(r for r in _all(group, Adw.ActionRow) if r.get_activatable())
        link.emit("activated")
    launch.assert_called_once()


def _preferences(tmp_path, provider, keys):
    with mock.patch.object(Adw.PreferencesDialog, "present"):
        store = Store(tmp_path / "settings.json")
        if provider is not None:
            store.set_provider_enabled(provider.id, True)
        return preferences.present(None, store, [provider] if provider else [], keys)


@pytest.mark.parametrize(
    "provider", [None, FakeProvider()], ids=["no provider", "provider without a key"]
)
def test_preferences_have_no_key_row_where_none_is_needed(tmp_path, keys, provider):
    dialog = _preferences(tmp_path, provider, keys)
    assert _all(dialog.get_visible_page(), provider_key.ProviderKeyGroup) == []


def test_preferences_have_the_key_row_for_a_provider_that_needs_one(tmp_path, keys, provider):
    dialog = _preferences(tmp_path, provider, keys)
    groups = _all(dialog.get_visible_page(), provider_key.ProviderKeyGroup)
    assert len(groups) == 1 and groups[0].get_visible()


def test_the_key_row_shows_only_while_the_provider_is_on(tmp_path, keys, provider):
    from taberna.store.settings import Store

    dialog = _preferences(tmp_path, provider, keys)
    group = _all(dialog.get_visible_page(), provider_key.ProviderKeyGroup)[0]
    switch = next(r for r in _all(dialog.get_visible_page(), Adw.SwitchRow) if r.get_title() == provider.name)
    switch.set_active(False)
    assert not group.get_visible()
    assert Store(tmp_path / "settings.json").load().providers == []


def test_a_key_entered_once_is_used_after_a_restart_and_appears_in_no_report(
    tmp_path, keyring, provider, toasts, caplog
):
    from taberna.store.keys import ProviderKeys

    with caplog.at_level(logging.DEBUG):
        group = provider_key.ProviderKeyGroup(provider, ProviderKeys(keyring), toasts.append)
        _enter(group, KEY)
    # The next start: new objects, same keyring.
    assert ProviderKeys(keyring).get(provider.id) == KEY
    report = feedback_report.Report(
        kind=feedback_report.PROBLEM,
        title="Key",
        text="It does not work",
        version="0.0.0",
        device=feedback_report.DESKTOP,
    )
    assert KEY not in feedback_report.body(report)
    assert KEY not in feedback_report.form_url("nexumia-de/taberna", report)
    assert KEY not in caplog.text
    assert KEY not in redact(f"https://api.example/places?key={KEY}", KEY)


def test_main_page_without_a_key_asks_for_it_with_a_button_to_the_preferences(keys, provider):
    from taberna import window

    keys.get(provider.id)
    page = window.MainPage()
    page.show_key_request([provider], keys)
    assert page.key_banner.get_revealed()
    assert provider.name in page.key_banner.get_title()
    assert not page.key_banner.get_title().endswith(".")
    assert page.key_banner.get_action_name() == "app.preferences"
    assert page.key_banner.get_button_label() == "Open Preferences"


def test_the_request_without_a_provider_is_one_sentence_without_a_period(keys):
    from taberna.ui import key_request

    assert key_request.request_text([], keys) == "Switch on a rating provider to search"


def test_main_page_shows_no_error_without_a_key(keys, provider):
    from taberna import window

    keys.get(provider.id)
    page = window.MainPage()
    page.show_key_request([provider], keys)
    assert "error" not in page.key_banner.get_css_classes()
    assert "failed" not in page.key_banner.get_title().lower()


@pytest.mark.parametrize("provider", [None, FakeProvider()], ids=["none", "no key needed"])
def test_main_page_asks_for_no_key_where_none_is_needed(keys, provider):
    from taberna.ui import key_request

    assert not key_request.needs_key(provider, keys)


def test_main_page_asks_for_no_key_before_the_keyring_answered(keys, provider):
    from taberna.ui import key_request

    assert not key_request.needs_key(provider, keys)
