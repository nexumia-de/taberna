"""TABERNA_PROVIDER selects the sample providers."""

import pytest

from taberna.places import BoundingBox, FakeProvider, providers_from_environment


@pytest.mark.parametrize("name", ["fake", " Fake "])
def test_fake_provider_by_name_whatever_the_case_and_spaces(name):
    (provider,) = providers_from_environment({"TABERNA_PROVIDER": name})
    assert isinstance(provider, FakeProvider) and not provider.requires_key


@pytest.mark.parametrize("environ", [{}, {"TABERNA_PROVIDER": ""}])
def test_unset_gives_none(environ):
    assert providers_from_environment(environ) == []


def test_unknown_name_is_an_error():
    with pytest.raises(ValueError, match="nope"):
        providers_from_environment({"TABERNA_PROVIDER": "nope"})


def test_fake_key_provider_requires_a_key():
    (provider,) = providers_from_environment({"TABERNA_PROVIDER": "fake-key"})
    assert isinstance(provider, FakeProvider) and provider.requires_key


def test_fake_two_gives_two_providers_with_their_own_places():
    first, second = providers_from_environment({"TABERNA_PROVIDER": "fake-two"})
    assert (first.id, second.id) == ("fake", "fake-two")
    assert first.name != second.name and first.attribution != second.attribution
    world = BoundingBox(-90, -180, 90, 180)
    assert {p.provider for p in second.search(world, None)} == {second.name}
    assert not {p.id for p in first.search(world, None)} & {p.id for p in second.search(world, None)}


def test_only_the_sample_providers_may_be_combined():
    from taberna.places.registry import available_providers

    providers = available_providers(lambda _id: None, {"TABERNA_PROVIDER": "fake-two"})
    assert {p.id: p.combinable for p in providers} == {"fake": True, "fake-two": True, "google": False}


def test_google_is_always_offered_and_the_sample_provider_comes_first():
    from taberna.places.google import GoogleProvider
    from taberna.places.registry import available_providers

    assert [type(p) for p in available_providers(lambda _id: None, {})] == [GoogleProvider]
    providers = available_providers(lambda _id: None, {"TABERNA_PROVIDER": "fake"})
    assert [p.id for p in providers] == ["fake", "google"]
