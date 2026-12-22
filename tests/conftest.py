"""Shared fixtures: a keyring that stays in the test, no Overpass server."""

import pytest

from taberna.store.keys import ProviderKeys


@pytest.fixture(autouse=True)
def no_overpass_server(monkeypatch):
    """No test asks the real server: a request without a fake transport is refused."""
    monkeypatch.setenv("TABERNA_OVERPASS_URL", "http://127.0.0.1:9/")


class FakeKeyring:
    """What `phosh_toolkit.keyring.Keyring` offers, in a dict.

    `works = False` stands for a keyring that takes nothing: what is stored
    then lives in `memory`, which a new start (`restart`) does not have.
    """

    def __init__(self):
        self.works = True
        self.memory = {}
        self.secrets = {}
        self.labels = {}
        self.stored_labels = {}

    def store(self, kind, value):
        if not self.works:
            self.memory[kind] = value
            return
        self.memory.pop(kind, None)
        self.secrets[kind] = value
        self.stored_labels[kind] = self.labels.get(kind, kind)

    def lookup(self, kind):
        return self.memory.get(kind, self.secrets.get(kind))

    def session_only(self, kind):
        return kind in self.memory

    def restart(self):
        self.memory.clear()

    def clear(self, kind):
        self.memory.pop(kind, None)
        self.secrets.pop(kind, None)


@pytest.fixture
def keyring():
    return FakeKeyring()


@pytest.fixture
def keys(keyring):
    return ProviderKeys(keyring)
