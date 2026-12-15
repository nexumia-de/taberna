"""TABERNA_PROVIDER selects the provider."""

import pytest

from taberna.places import FakeProvider, provider_from_environment


def test_fake_provider_by_name():
    assert isinstance(
        provider_from_environment({"TABERNA_PROVIDER": "fake"}), FakeProvider
    )


def test_name_ignores_case_and_spaces():
    assert isinstance(
        provider_from_environment({"TABERNA_PROVIDER": " Fake "}), FakeProvider
    )


@pytest.mark.parametrize("environ", [{}, {"TABERNA_PROVIDER": ""}])
def test_unset_gives_none(environ):
    assert provider_from_environment(environ) is None


def test_unknown_name_is_an_error():
    with pytest.raises(ValueError, match="nope"):
        provider_from_environment({"TABERNA_PROVIDER": "nope"})


def test_fake_key_provider_requires_a_key():
    provider = provider_from_environment({"TABERNA_PROVIDER": "fake-key"})
    assert isinstance(provider, FakeProvider) and provider.requires_key


def test_google_is_always_offered_and_the_sample_provider_comes_first():
    from taberna.places.google import GoogleProvider
    from taberna.places.registry import available_providers

    assert [type(p) for p in available_providers(lambda _id: None, {})] == [GoogleProvider]
    providers = available_providers(lambda _id: None, {"TABERNA_PROVIDER": "fake"})
    assert [p.id for p in providers] == ["fake", "google"]
