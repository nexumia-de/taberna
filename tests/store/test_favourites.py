"""The favourites file: add, remove, undo, a restart, broken files and file versions."""

import json
import logging
import os
import stat

import pytest

from taberna.places import Place, Position
from taberna.store import favourites as module
from taberna.store.favourites import Favourite, Favourites

PLACE = Place(
    "p1", "Café Rosa", Position(48.137154, 11.576124), 4.6, 1234, "cafe", "Marienplatz 1", "Sample data", ""
)
OTHER = Place("p2", "Zur Post", Position(48.2, 11.6), 4.1, 80, "restaurant", "", "Sample data", "")
ADDED = "2026-12-22T17:04:00+00:00"


@pytest.fixture
def path(tmp_path):
    return tmp_path / "data" / "taberna" / "favourites.json"


def _open(path):
    # A new object stands for the next start of the app.
    return Favourites(path, clock=lambda: ADDED)


def _file(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_a_starred_place_is_still_starred_after_a_restart(path):
    _open(path).add(PLACE, "fake", ("name", "position"))
    again = _open(path)
    assert again.contains("fake", "p1")
    assert again.entries() == [Favourite("fake", "p1", ADDED, "Café Rosa", Position(48.137154, 11.576124))]
    assert again.problem is None


def test_only_the_fields_the_terms_allow_are_kept(path):
    _open(path).add(PLACE, "google", ())
    assert _file(path) == {"version": 2, "favourites": [{"provider": "google", "id": "p1", "added": ADDED}]}
    assert "Café Rosa" not in path.read_text(encoding="utf-8")


def test_the_file_is_readable_by_the_user_only(path):
    _open(path).add(PLACE, "fake", ())
    assert stat.S_IMODE(os.stat(path).st_mode) == 0o600
    assert [p.name for p in path.parent.iterdir()] == ["favourites.json"]


def test_adding_twice_keeps_one_entry_with_the_first_time(path):
    times = iter(["2026-12-01T10:00:00+00:00", "2026-12-02T10:00:00+00:00"])
    store = Favourites(path, clock=lambda: next(times))
    store.add(PLACE, "fake", ())
    store.add(PLACE, "fake", ())
    assert [e.added for e in store.entries()] == ["2026-12-01T10:00:00+00:00"]


def test_the_same_id_of_two_providers_are_two_favourites(path):
    store = _open(path)
    store.add(PLACE, "fake", ())
    store.add(PLACE, "google", ())
    assert len(_open(path)) == 2


def test_remove_acts_at_once_and_undo_brings_back_the_same_entry(path):
    store = _open(path)
    store.add(PLACE, "fake", ("name",))
    store.add(OTHER, "fake", ("name",))
    removed = store.remove("fake", "p1")
    assert not _open(path).contains("fake", "p1")
    store.restore(removed)
    again = _open(path)
    assert again.contains("fake", "p1")
    assert removed in again.entries()
    assert store.remove("fake", "missing") is None


def test_a_failed_write_keeps_the_file_and_the_list_as_they_were(path, monkeypatch):
    store = _open(path)
    store.add(PLACE, "fake", ())
    before = path.read_bytes()

    def full(*_args, **_kwargs):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(module.os, "fsync", full)
    with pytest.raises(OSError):
        store.add(OTHER, "fake", ())
    with pytest.raises(OSError):
        store.remove("fake", "p1")
    assert store.contains("fake", "p1") and not store.contains("fake", "p2")
    assert path.read_bytes() == before
    assert sorted(p.name for p in path.parent.iterdir()) == ["favourites.json"]


@pytest.mark.parametrize(
    "text",
    ["not json {", "[]", "null", '{"favourites": []}', '{"version": "1", "favourites": []}', '{"version": 1}'],
)
def test_an_unreadable_file_is_kept_and_the_list_starts_empty(path, text):
    path.parent.mkdir(parents=True)
    path.write_text(text, encoding="utf-8")
    store = _open(path)
    assert len(store) == 0
    assert store.problem is not None
    kept = [p for p in path.parent.iterdir() if p.name.startswith("favourites.json.bad-")]
    assert len(kept) == 1 and kept[0].read_text(encoding="utf-8") == text
    # Starring again writes a fresh file beside the kept one.
    store.add(PLACE, "fake", ())
    assert _open(path).contains("fake", "p1")
    assert kept[0].exists()


def test_entries_without_ids_are_skipped_and_odd_fields_dropped(path):
    path.parent.mkdir(parents=True)
    rows = [
        {"provider": "fake", "id": "p1", "added": ADDED, "name": 3, "position": ["x", 1]},
        {"provider": "fake"},
        "p3",
        {"provider": "fake", "id": "p1", "added": "later"},
        {"provider": "fake", "id": "p4", "added": ADDED, "position": "12"},
        {"provider": "fake", "id": "p5", "added": ADDED, "position": [True, False]},
        {"provider": "fake", "id": "p6", "added": ADDED, "position": [1, 2, 3]},
        {"provider": "fake", "id": "p7", "added": ADDED, "position": [48, 11.5]},
    ]
    path.write_text(json.dumps({"version": 1, "favourites": rows}), encoding="utf-8")
    store = _open(path)
    assert store.entries() == [
        Favourite("fake", "p1", ADDED),
        Favourite("fake", "p4", ADDED),
        Favourite("fake", "p5", ADDED),
        Favourite("fake", "p6", ADDED),
        Favourite("fake", "p7", ADDED, position=Position(48.0, 11.5)),
    ]
    assert store.problem is None


def test_a_file_that_is_not_utf8_is_kept_and_the_list_starts_empty(path):
    path.parent.mkdir(parents=True)
    path.write_bytes(b'\xff\xfe{"version": 1}')
    store = _open(path)
    assert len(store) == 0 and store.problem is not None
    (kept,) = [p for p in path.parent.iterdir() if p.name.startswith("favourites.json.bad-")]
    assert kept.read_bytes() == b'\xff\xfe{"version": 1}'


def test_a_second_broken_file_in_the_same_second_keeps_the_first(path, monkeypatch):
    path.parent.mkdir(parents=True)
    for text in ("first {", "second {"):
        path.write_text(text, encoding="utf-8")
        _open(path)
    kept = sorted(p.read_text(encoding="utf-8") for p in path.parent.iterdir() if ".bad-" in p.name)
    assert kept == ["first {", "second {"]


def test_a_broken_file_that_cannot_be_moved_aside_is_never_overwritten(path, monkeypatch):
    path.parent.mkdir(parents=True)
    path.write_text("broken {", encoding="utf-8")

    def refuse(*_args):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(module.Path, "replace", refuse)
    store = _open(path)
    assert store.problem is not None
    with pytest.raises(OSError):
        store.add(PLACE, "fake", ())
    assert not store.contains("fake", "p1")
    assert path.read_text(encoding="utf-8") == "broken {"


def test_a_file_of_format_version_1_opens(path):
    # Written by the first version that kept favourites (issue #35). A
    # later format must keep this test green through a migration.
    path.parent.mkdir(parents=True)
    path.write_text(
        '{\n "version": 1,\n "favourites": [\n'
        '  {"provider": "google", "id": "ChIJ2V-Mo_l1nkcRfZixfUq4DAE", "added": "2026-12-22T17:04:00+00:00"},\n'
        '  {"provider": "fake", "id": "fake-001", "added": "2026-12-22T17:05:00+00:00",'
        ' "name": "Café Rosa", "position": [48.137154, 11.576124]}\n ]\n}\n',
        encoding="utf-8",
    )
    store = _open(path)
    assert store.entries() == [
        Favourite("google", "ChIJ2V-Mo_l1nkcRfZixfUq4DAE", "2026-12-22T17:04:00+00:00"),
        Favourite("fake", "fake-001", "2026-12-22T17:05:00+00:00", "Café Rosa", Position(48.137154, 11.576124)),
    ]


def test_a_version_1_file_is_written_in_version_2_with_nothing_lost(path):
    path.parent.mkdir(parents=True)
    rows = [
        {"provider": "google", "id": "g1", "added": ADDED},
        {"provider": "fake", "id": "p9", "added": ADDED, "name": "Zur Post", "position": [48.2, 11.6]},
    ]
    path.write_text(json.dumps({"version": 1, "favourites": rows}), encoding="utf-8")
    store = _open(path)
    store.add(PLACE, "fake", (), [("fake-two", "s1")])
    data = _file(path)
    assert data["version"] == 2 and data["favourites"][:2] == rows
    assert [e.id for e in _open(path).entries()] == ["g1", "p9", "p1"]


def test_a_file_of_an_older_version_runs_every_step_up_to_the_new_one(path, monkeypatch):
    # The mechanism a version 3 will use.
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"version": 1, "favourites": [{"provider": "fake", "id": "p9"}]}), encoding="utf-8")

    def to_3(data):
        items = [{**item, "added": item.get("added") or "unknown"} for item in data["favourites"]]
        return {"version": 3, "favourites": items}

    monkeypatch.setattr(module, "VERSION", 3)
    monkeypatch.setattr(module, "MIGRATIONS", {**module.MIGRATIONS, 2: to_3})
    store = _open(path)
    assert store.entries() == [Favourite("fake", "p9", "unknown")]
    store.add(PLACE, "fake", ())
    assert _file(path)["version"] == 3
    assert [e.id for e in _open(path).entries()] == ["p9", "p1"]


def test_a_file_of_a_newer_version_is_read_and_copied_aside_before_it_is_written(path):
    path.parent.mkdir(parents=True)
    newer = {"version": 7, "favourites": [{"provider": "fake", "id": "p9", "added": ADDED, "note": "kept"}]}
    path.write_text(json.dumps(newer), encoding="utf-8")
    store = _open(path)
    assert store.problem is None
    assert store.contains("fake", "p9")
    store.add(PLACE, "fake", ())
    assert json.loads((path.parent / "favourites.json.v7").read_text(encoding="utf-8")) == newer
    assert _file(path)["version"] == 2


def test_a_newer_file_gone_before_the_first_write_does_not_block_saving(path):
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"version": 7, "favourites": []}), encoding="utf-8")
    store = _open(path)
    path.unlink()
    store.add(PLACE, "fake", ())
    assert _open(path).contains("fake", "p1")


def test_logs_name_ids_and_counts_only(path, caplog):
    caplog.set_level(logging.INFO, logger="taberna.favourites")
    store = _open(path)
    store.add(PLACE, "fake", ("name", "position"))
    store.remove("fake", "p1")
    path.write_text("broken", encoding="utf-8")
    _open(path)
    text = caplog.text
    assert "p1" in text
    for private in ("Café Rosa", "48.13", str(path.parent)):
        assert private not in text


def test_listeners_hear_every_saved_change_only(path):
    store = _open(path)
    heard = []
    store.connect(lambda: heard.append(len(store)))
    store.add(PLACE, "fake", ("name",))
    removed = store.remove("fake", PLACE.id)
    store.restore(removed)
    assert heard == [1, 0, 1]
    assert store.get("fake", PLACE.id) == removed
    store.disconnect(store._listeners[0])
    store.remove("fake", PLACE.id)
    assert heard == [1, 0, 1]


def test_a_place_two_providers_know_is_one_favourite_with_both_ids(path):
    store = _open(path)
    store.add(PLACE, "fake", ("name",), [("fake-two", "s1")])
    assert _file(path)["favourites"] == [
        {
            "provider": "fake",
            "id": "p1",
            "added": ADDED,
            "name": "Café Rosa",
            "others": [{"provider": "fake-two", "id": "s1"}],
        }
    ]
    again = _open(path)
    assert len(again) == 1
    # Either provider alone still finds it, and removes the whole favourite.
    assert again.contains("fake", "p1") and again.contains("fake-two", "s1")
    assert not again.contains("fake", "s1")
    removed = again.remove("fake-two", "s1")
    assert len(_open(path)) == 0
    again.restore(removed)
    assert _open(path).entries() == [removed] and removed.others == (("fake-two", "s1"),)


def test_a_place_starred_at_each_provider_is_removed_and_restored_together(path):
    store = _open(path)
    store.add(PLACE, "fake", ())
    store.add(OTHER, "fake-two", ())
    heard = []
    store.connect(lambda: heard.append(len(store)))
    removed = store.remove_all([("fake", "p1"), ("fake-two", "p2"), ("fake", "unknown")])
    assert [e.key for e in removed] == [("fake", "p1"), ("fake-two", "p2")]
    store.restore(*removed)
    # One write each.
    assert heard == [0, 2]
    assert _open(path).entries() == removed


def test_an_undo_does_not_double_a_place_starred_again_meanwhile(path):
    store = _open(path)
    store.add(PLACE, "fake", (), [("fake-two", "p2")])
    removed = store.remove("fake", "p1")
    store.add(OTHER, "fake-two", ())
    store.restore(removed)
    assert [e.key for e in store.entries()] == [("fake-two", "p2")]


def test_odd_other_ids_in_the_file_are_dropped(path):
    path.parent.mkdir(parents=True)
    others = [{"provider": "b", "id": "2"}, "x", {"provider": "b"}, {"provider": "a", "id": "1"}, {"provider": "b", "id": "2"}]
    rows = [
        {"provider": "a", "id": "1", "added": ADDED, "others": others},
        {"provider": "a", "id": "3", "added": ADDED, "others": "b"},
    ]
    path.write_text(json.dumps({"version": 2, "favourites": rows}), encoding="utf-8")
    assert [e.others for e in _open(path).entries()] == [(("b", "2"),), ()]
