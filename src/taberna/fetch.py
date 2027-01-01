"""One blocking HTTP request with the app's user agent, body read in full.

For worker threads: the providers and the place search call it and turn
the two exceptions into their own errors. The body of an error answer is
read too, because APIs explain the error there.
"""

from gi.repository import Gio

from taberna import USER_AGENT


class Cancelled(Exception):
    """The cancellable was cancelled before the answer was read."""


class Unreachable(Exception):
    """No answer: offline, DNS, TLS, or the connection broke."""


def fetch(method, url, headers, body=None, content_type="application/json", cancellable=None):
    """(status, body) of the request; raises Cancelled or Unreachable."""
    from phosh_toolkit import http

    gio_cancellable = cancellable if isinstance(cancellable, Gio.Cancellable) else None
    try:
        status, _headers, stream = _client().open(
            method, url, headers, body, content_type, gio_cancellable
        )
        chunks = []
        try:
            while True:
                chunk = stream.read_bytes(65536, gio_cancellable)
                if chunk.get_size() == 0:
                    break
                chunks.append(chunk.get_data())
        finally:
            stream.close(None)
    except http.HttpError as error:
        if error.kind == http.CANCELLED:
            raise Cancelled() from None
        raise Unreachable(str(error)) from None
    except Exception as error:  # GLib.Error while reading
        if gio_cancellable is not None and gio_cancellable.is_cancelled():
            raise Cancelled() from None
        raise Unreachable(getattr(error, "message", "") or "The connection broke.") from None
    return status, b"".join(chunks)


_CLIENT = None


def _client():
    global _CLIENT
    if _CLIENT is None:
        from phosh_toolkit import http

        _CLIENT = http.Client(USER_AGENT)
    return _CLIENT
