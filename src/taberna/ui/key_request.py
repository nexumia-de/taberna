"""What a search still needs from the user: a provider switched on, a key.

Only once the keyring has answered: the window never waits for it.
"""

from collections.abc import Sequence

from taberna.places.provider import Provider
from taberna.store.keys import ProviderKeys


def needs_key(provider: Provider | None, keys: ProviderKeys) -> bool:
    """Only once the key is known: the window never waits for the keyring."""
    return (
        provider is not None
        and provider.requires_key
        and keys.known(provider.id)
        and keys.get(provider.id) is None
    )


def ready(provider: Provider, keys: ProviderKeys) -> bool:
    """Whether a search may ask the provider now."""
    return not provider.requires_key or (keys.known(provider.id) and keys.get(provider.id) is not None)


def request_text(enabled: Sequence[Provider], keys: ProviderKeys) -> str | None:
    """What the banner asks for, None when nothing is missing."""
    if not enabled:
        return "Switch on a rating provider to search"
    missing = [p.name for p in enabled if needs_key(p, keys)]
    if missing:
        return f"Add your own {' and '.join(missing)} key to look up ratings"
    return None
