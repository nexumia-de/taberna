"""Picks the provider named in the environment."""

import os
from collections.abc import Mapping

from taberna.places.fake import FakeProvider
from taberna.places.provider import Provider

ENV_VAR = "TABERNA_PROVIDER"


def provider_from_environment(
    environ: Mapping[str, str] = os.environ,
) -> Provider | None:
    """The provider `TABERNA_PROVIDER` names, None when it is unset.

    Only `fake` and `fake-key` (a fake provider that needs a key) exist
    until the real client (issue #20) lands.
    """
    name = environ.get(ENV_VAR, "").strip().lower()
    if not name:
        return None
    if name == "fake":
        return FakeProvider()
    if name == "fake-key":
        return FakeProvider(requires_key=True)
    raise ValueError(f"{ENV_VAR}={name!r} is not a known provider (known: fake, fake-key)")
