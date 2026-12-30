"""Keeps a text that depends on the time of day right while it is on screen.

"Open now" turns into "Open as of 14:05" and that into "Open as of 21 Dec,
14:05" without anybody touching the app. `MinuteCheck` calls a widget's
check once a minute, but only while the widget is mapped and its window is
visible (not `Gtk.Window:suspended`), and at once whenever that changes or
the window becomes active: GLib's timers do not count while the device is
suspended, so after waking up the next tick can be almost a minute away.
"""

from collections.abc import Callable

from gi.repository import GLib, GObject, Gtk

SECONDS = 60
WINDOW_SIGNALS = ("notify::is-active", "notify::suspended")


class MinuteCheck:
    """`check` updates the texts by the wall clock; it returns False when
    there is nothing to keep up to date, which stops the timer until the
    next `now()`."""

    def __init__(self, widget: Gtk.Widget, check: Callable[[], bool]) -> None:
        self._check = check
        self._timer = 0
        self._window: Gtk.Window | None = None
        self._handlers: list[int] = []
        widget.connect("map", self._on_map)
        widget.connect("unmap", self._on_unmap)

    @property
    def running(self) -> bool:
        return bool(self._timer)

    def now(self) -> None:
        """Check at once, and every minute from now on while on screen."""
        wanted = self._check() and self._window is not None and not self._window.is_suspended()
        if wanted and not self._timer:
            self._timer = GLib.timeout_add_seconds(SECONDS, self._on_tick)
        elif not wanted:
            self._stop()

    def _stop(self) -> None:
        if self._timer:
            GLib.source_remove(self._timer)
            self._timer = 0

    def _on_tick(self) -> bool:
        if self._check():
            return GLib.SOURCE_CONTINUE
        self._timer = 0
        return GLib.SOURCE_REMOVE

    def _on_map(self, widget: Gtk.Widget) -> None:
        self._window = widget.get_root()
        self._handlers = [self._window.connect(signal, self._on_window) for signal in WINDOW_SIGNALS]
        self.now()

    def _on_unmap(self, _widget: Gtk.Widget) -> None:
        # The window outlives a closed page: it must not hold its handlers.
        for handler in self._handlers:
            self._window.disconnect(handler)
        self._handlers = []
        self._window = None
        self._stop()

    def _on_window(self, _window: Gtk.Window, _property: GObject.ParamSpec) -> None:
        self.now()
