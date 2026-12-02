"""Shared fixtures: a keyring that stays in the test."""

import pytest

from taberna.store.keys import ProviderKeys


class FakeKeyring:
    """What `phosh_toolkit.keyring.Keyring` offers, in a dict."""

    def __init__(self):
        self.secrets = {}

    def store(self, kind, value):
        self.secrets[kind] = value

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
