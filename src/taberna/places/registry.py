"""The providers the app offers.

Google is always offered (the owner's test provider, switched on in the
Preferences). `TABERNA_PROVIDER` adds the sample provider for
development, tests and screenshots: `fake` (no key), `fake-key` (a
key is needed; it accepts only the sample key) or `fake-two` (`fake` and
a second sample provider that knows some of the same places).
"""

import os
from collections.abc import Callable, Mapping

from taberna.places.fake import FakeProvider, SecondFakeProvider
from taberna.places.google import GoogleProvider
from taberna.places.provider import Provider

ENV_VAR = "TABERNA_PROVIDER"


def providers_from_environment(environ: Mapping[str, str] = os.environ) -> list[Provider]:
    """The sample providers `TABERNA_PROVIDER` names, none when it is unset."""
    name = environ.get(ENV_VAR, "").strip().lower()
    if not name:
        return []
    if name == "fake":
        return [FakeProvider()]
    if name == "fake-key":
        return [FakeProvider(requires_key=True)]
    if name == "fake-two":
        return [FakeProvider(), SecondFakeProvider()]
    raise ValueError(f"{ENV_VAR}={name!r} is not a known provider (known: fake, fake-key, fake-two)")


def available_providers(
    key_source: Callable[[str], str | None],
    environ: Mapping[str, str] = os.environ,
) -> list[Provider]:
    """Every provider the Preferences offer, the sample providers first."""
    return [*providers_from_environment(environ), GoogleProvider(key_source)]
