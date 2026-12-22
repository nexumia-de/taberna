"""When the resting map is looked at again (issue #93), without a real map."""

import pytest

gi = pytest.importorskip("gi")
try:
    gi.require_version("Shumate", "1.0")
except ValueError:
    pytest.skip("libshumate typelib missing", allow_module_level=True)

from gi.repository import GLib  # noqa: E402

from taberna.map.tile_loading import LOOK_GAP_MS, LOOKS, TileLoading  # noqa: E402


class FakeMap:
    """Looks at its tiles like libshumate: in an idle callback after a notification."""

    def __init__(self, realized=True):
        self.realized = realized
        self.asked = []
        self.looked = []
        self._realize = None

    def connect(self, signal, callback):
        assert signal == "realize"
        self._realize = callback

    def realize(self):
        self.realized = True
        self._realize(self)

    def get_realized(self):
        return self.realized

    def get_viewport(self):
        return self

    def notify(self, _name):
        self.asked.append(GLib.get_monotonic_time())
        GLib.idle_add(self._look)

    def _look(self):
        self.looked.append(GLib.get_monotonic_time())
        return GLib.SOURCE_REMOVE


def _run(milliseconds):
    context = GLib.MainContext.default()
    end = GLib.get_monotonic_time() + milliseconds * 1000
    while GLib.get_monotonic_time() < end:
        context.iteration(False)


def test_a_change_gives_the_looks_and_then_rests():
    fake = FakeMap()
    TileLoading(fake).ensure()
    _run(LOOK_GAP_MS * (LOOKS + 4))
    assert len(fake.looked) == LOOKS


def test_the_gap_counts_from_the_look_and_not_from_the_question():
    """Slow frames hold up idle callbacks; the looks must not end up side by side."""
    fake = FakeMap()
    busy_until = GLib.get_monotonic_time() + 4 * LOOK_GAP_MS * 1000
    GLib.timeout_add(0, lambda: GLib.get_monotonic_time() < busy_until, priority=GLib.PRIORITY_HIGH_IDLE)
    TileLoading(fake).ensure()
    _run(LOOK_GAP_MS * (LOOKS + 8))
    assert len(fake.looked) == LOOKS
    assert fake.looked[0] >= busy_until
    gaps = [later - earlier for earlier, later in zip(fake.looked, fake.looked[1:])]
    assert min(gaps) >= LOOK_GAP_MS * 1000 * 0.9


def test_a_map_that_is_not_shown_is_looked_at_once_it_is():
    fake = FakeMap(realized=False)
    TileLoading(fake).ensure()
    _run(LOOK_GAP_MS * 3)
    assert fake.asked == []
    fake.realize()
    _run(LOOK_GAP_MS * (LOOKS + 4))
    assert len(fake.looked) == LOOKS
