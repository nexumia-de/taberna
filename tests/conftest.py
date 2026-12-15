"""Shared fixtures: a keyring that stays in the test."""

import pytest

from taberna.store.keys import ProviderKeys


class FakeKeyring:
    """What `phosh_toolkit.keyring.Keyring` offers, in a dict."""

    def __init__(self):
        self.secrets = {}
        self.labels = {}
        self.stored_labels = {}

    def store(self, kind, value):
        self.secrets[kind] = value
        self.stored_labels[kind] = self.labels.get(kind, kind)

    def lookup(self, kind):
        return self.secrets.get(kind)

    def clear(self, kind):
        self.secrets.pop(kind, None)


@pytest.fixture
def keyring():
    return FakeKeyring()


@pytest.fixture
def keys(keyring):
    return ProviderKeys(keyring)
