"""Waits between the requests to one of OpenStreetMap's free servers.

The place search and the place details use it: their usage policies limit
the request rate (docs/data-sources.md). The caller holds its own lock,
so that requests go out one at a time.
"""

import time


class Cancelled(Exception):
    """The cancellable was cancelled while waiting or before the answer was read."""


class Pace:
    def __init__(self, interval: float, clock=time.monotonic, sleep=time.sleep):
        """`interval` seconds lie between two `wait`s, at least."""
        self._interval = interval
        self._clock = clock
        self._sleep = sleep
        self._last: float | None = None

    def wait(self, cancellable=None) -> None:
        """Returns when the next request may go out; raises Cancelled."""
        while True:
            if cancellable is not None and cancellable.is_cancelled():
                raise Cancelled()
            left = 0 if self._last is None else self._last + self._interval - self._clock()
            if left <= 0:
                self._last = self._clock()
                return
            self._sleep(min(left, 0.1))
