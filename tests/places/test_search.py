"""One search over several providers: results per provider, the free allowance, cancelling."""

import threading
import time

from gi.repository import GLib

from taberna.places import BoundingBox, FakeProvider, NetworkError, QuotaExceeded, SearchCancelled
from taberna.places.search import Search
from taberna.store.settings import Store

ALL = BoundingBox(south=-90, west=-180, north=90, east=180)


class Metered(FakeProvider):
    """A fake with a free allowance, like Google."""

    free_searches_per_month = 2

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.id = "metered"
        self.name = "Metered"


def _wait(condition, seconds=5):
    context = GLib.MainContext.default()
    deadline = time.monotonic() + seconds
    while not condition() and time.monotonic() < deadline:
        context.iteration(False)
        time.sleep(0.01)
    assert condition()


def test_each_provider_answers_on_its_own(tmp_path):
    results = []
    search = Search(Store(tmp_path / "s.json"), lambda p, places, error: results.append((p.id, places, error)))
    broken = FakeProvider(error=NetworkError("offline"))
    broken.id = "broken"
    search.run([FakeProvider(), broken], ALL, "cafe")
    _wait(lambda: len(results) == 2)
    by_id = {pid: (places, error) for pid, places, error in results}
    assert by_id["fake"][0] and all(p.category == "cafe" for p in by_id["fake"][0])
    assert by_id["broken"][0] is None and isinstance(by_id["broken"][1], NetworkError)


def test_a_category_the_provider_does_not_know_asks_nothing(tmp_path):
    results = []
    search = Search(Store(tmp_path / "s.json"), lambda p, places, error: results.append(places))
    search.run([FakeProvider()], ALL, "no-such-category")
    _wait(lambda: results)
    assert results == [[]]


def test_the_free_allowance_is_counted_and_never_exceeded(tmp_path):
    store = Store(tmp_path / "s.json")
    results = []
    search = Search(store, lambda p, places, error: results.append(error))
    for _ in range(3):
        search.run([Metered()], ALL, None)
        _wait(lambda: search.pending == 0 and results)
    assert store.searches_this_month("metered") == 2
    assert results[0] is None and results[1] is None
    assert isinstance(results[2], QuotaExceeded)


def test_a_new_search_drops_the_answers_of_the_last(tmp_path):
    results = []
    search = Search(Store(tmp_path / "s.json"), lambda p, places, error: results.append(places))
    search.run([FakeProvider()], ALL, "bar")
    search.run([FakeProvider()], ALL, "cafe")
    _wait(lambda: results)
    time.sleep(0.2)
    GLib.MainContext.default().iteration(False)
    assert len(results) == 1 and all(p.category == "cafe" for p in results[0])


def test_a_new_search_cancels_the_request_still_running(tmp_path):
    started, stopped = threading.Event(), threading.Event()

    class Slow(FakeProvider):
        def search(self, box, category, cancellable=None):
            started.set()
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                if cancellable.is_cancelled():
                    stopped.set()
                    raise SearchCancelled
                time.sleep(0.005)
            return []

    results = []
    search = Search(Store(tmp_path / "s.json"), lambda p, places, error: results.append((places, error)))
    before = time.monotonic()
    search.run([Slow()], ALL, "bar")
    # The request runs in a worker: run() is back long before it ends.
    assert time.monotonic() - before < 1
    assert started.wait(2)
    search.run([FakeProvider()], ALL, "cafe")
    assert stopped.wait(2)
    _wait(lambda: results)
    ((places, error),) = results
    assert error is None and all(p.category == "cafe" for p in places)


def test_a_category_the_provider_does_not_know_is_not_counted(tmp_path):
    store = Store(tmp_path / "s.json")
    results = []
    Search(store, lambda p, places, error: results.append(places)).run([Metered()], ALL, "no-such-category")
    assert results == [[]]
    assert store.searches_this_month("metered") == 0
