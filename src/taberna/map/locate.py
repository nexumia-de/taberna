"""The "My Location" action: ask for the position on the first tap, follow it, centre the map. No GTK widgets."""

import logging
from collections.abc import Callable

log = logging.getLogger(__name__)

# The portal reports a move from this distance on: the marker keeps up while
# walking, and a standing phone does not wake the app for GPS noise.
DISTANCE_M = 25

# The effect for the toast; the portal's reason is in the log (phosh_toolkit.location logs it).
NOT_AVAILABLE = "Location is not available on this system"
NOT_ALLOWED = "Location is turned off or not allowed"


def portal_location():
    """The portal-backed source; libportal is loaded only now, when the user asks for it."""
    from phosh_toolkit.location import Location

    return Location(DISTANCE_M)


class Locator:
    """Wires a location source (`start(window)`, `stop()`, `fix`, `running`, signals
    `changed` and `failed`, like `phosh_toolkit.location.Location`) to the map."""

    def __init__(
        self,
        map_view,
        window: Callable[[], object],
        on_error: Callable[[str], None],
        source_factory: Callable[[], object] = portal_location,
    ) -> None:
        self._map = map_view
        self._window = window
        self._on_error = on_error
        self._factory = source_factory
        self._source = None
        self._centre_on_fix = False

    def locate(self) -> None:
        """Centre on the own position; ask the portal first if it is not running (first tap or after a failure)."""
        source = self._source or self._create()
        if source is None:
            return
        if source.running and source.fix:
            self._map.center_on(*source.fix[:2])
            return
        self._centre_on_fix = True
        source.start(self._window())

    def stop(self) -> None:
        if self._source is not None:
            self._source.stop()

    def _create(self):
        try:
            self._source = self._factory()
        except (ImportError, ValueError) as error:  # libportal's typelib is missing
            log.warning("location unavailable: %s", error)
            self._on_error(NOT_AVAILABLE)
            return None
        self._source.connect("changed", self._on_changed)
        self._source.connect("failed", self._on_failed)
        return self._source

    def _on_changed(self, _source, latitude: float, longitude: float, accuracy: float) -> None:
        self._map.show_own_location(latitude, longitude, accuracy)
        if self._centre_on_fix:
            self._centre_on_fix = False
            self._map.center_on(latitude, longitude)

    def _on_failed(self, _source, _message: str) -> None:
        self._centre_on_fix = False
        self._on_error(NOT_ALLOWED)
