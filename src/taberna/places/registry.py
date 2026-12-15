"""The providers the app offers.

Google is always offered (the owner's test provider, switched on in the
Preferences). `TABERNA_PROVIDER` adds the sample provider for
development, tests and screenshots: `fake` (no key) or `fake-key` (a
key is needed; it accepts only the sample key).
"""

import os
from collections.abc import Callable, Mapping

from taberna.places.fake import FakeProvider
from taberna.places.google import GoogleProvider
from taberna.places.provider import Provider

ENV_VAR = "TABERNA_PROVIDER"


def provider_from_environment(
    environ: Mapping[str, str] = os.environ,
) -> Provider | None:
    """The sample provider `TABERNA_PROVIDER` names, None when it is unset."""
    name = environ.get(ENV_VAR, "").strip().lower()
    if not name:
        return None
    if name == "fake":
        return FakeProvider()
    if name == "fake-key":
        return FakeProvider(requires_key=True)
    raise ValueError(f"{ENV_VAR}={name!r} is not a known provider (known: fake, fake-key)")


def available_providers(
    key_source: Callable[[str], str | None],
    environ: Mapping[str, str] = os.environ,
) -> list[Provider]:
    """Every provider the Preferences offer, the sample provider first."""
    providers: list[Provider] = []
    sample = provider_from_environment(environ)
    if sample is not None:
        providers.append(sample)
    providers.append(GoogleProvider(key_source))
    return providers
