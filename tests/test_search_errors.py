"""Search errors: one plain sentence per kind for the toast, the provider's
own message only in the log, with the key redacted."""

import logging
from types import SimpleNamespace

import pytest

from taberna.places.provider import (
    KeyRejected,
    NetworkError,
    NoKey,
    ProviderError,
    QuotaExceeded,
)
from taberna.ui import search_errors

GOOGLE = SimpleNamespace(id="google", name="Google")
RAW = "Places API (New) has not been used in project 123 before or it is disabled."


@pytest.mark.parametrize(
    "error, text",
    [
        (NoKey(RAW), "Google needs a key"),
        (KeyRejected(f"Google refused the key: {RAW}"), "Google did not accept the key"),
        (QuotaExceeded(f"Google's limit for this key is used up: {RAW}"), "The free Google searches for this key are used up"),
        (NetworkError("Secure connection failed: unacceptable TLS certificate"), "Could not reach Google"),
        (ProviderError(RAW), "Google could not search here"),
    ],
)
def test_each_kind_says_its_effect_without_the_raw_message(error, text, caplog):
    with caplog.at_level(logging.WARNING, logger="taberna.ui.search_errors"):
        assert search_errors.describe(GOOGLE, error) == text
    assert str(error) in caplog.text


def test_only_key_problems_go_to_the_key_banner():
    assert search_errors.needs_preferences(KeyRejected())
    assert search_errors.needs_preferences(NoKey())
    assert not search_errors.needs_preferences(NetworkError())
    assert not search_errors.needs_preferences(QuotaExceeded())


def test_the_log_never_shows_the_key(caplog):
    with caplog.at_level(logging.WARNING, logger="taberna.ui.search_errors"):
        search_errors.describe(GOOGLE, ProviderError("bad key AIzaSECRET"), "AIzaSECRET")
    assert "AIzaSECRET" not in caplog.text
