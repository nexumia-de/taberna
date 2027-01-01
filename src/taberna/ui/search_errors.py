"""What a failed search tells the user: one short sentence that says the
effect (design P6), while the provider's own message, often meant for
developers, goes to the log only. The key status in the Preferences
(ui/provider_key.py) still shows that message where the key is fixed."""

import logging

from phosh_toolkit.redact import redact

from taberna.places.provider import (
    KeyRejected,
    NetworkError,
    NoKey,
    Provider,
    QuotaExceeded,
)

log = logging.getLogger(__name__)


def toast_text(name: str, error: Exception) -> str:
    if isinstance(error, NoKey):
        return f"{name} needs a key"
    if isinstance(error, KeyRejected):
        return f"{name} did not accept the key"
    if isinstance(error, QuotaExceeded):
        return f"The free {name} searches for this key are used up"
    if isinstance(error, NetworkError):
        return f"Could not reach {name}"
    return f"{name} could not search here"


def needs_preferences(error: Exception) -> bool:
    """Whether the fix is in the Preferences (the key): shown in the key
    banner with Open Preferences instead of a toast."""
    return isinstance(error, (NoKey, KeyRejected))


def describe(provider: Provider, error: Exception, key: str | None = None) -> str:
    """Log the details (the key redacted) and return the toast's sentence."""
    log.warning("search of %s failed: %s: %s", provider.id, type(error).__name__, redact(str(error), key))
    return toast_text(provider.name, error)
