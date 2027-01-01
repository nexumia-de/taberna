"""The only place that reads and writes the favourites: the places the
user starred, in `favourites.json` in the user data directory.

Each entry keeps the provider's id, the provider's place id and the time
it was added, plus only the place fields the provider's terms allow to
keep (`Provider.favourite_fields`, docs/data-sources.md, "Favourites");
the rest is fetched again when needed. A place several providers know is
one entry with the other providers' ids in `others`. The file is written atomically.
A file the app cannot read is kept under another name and the list
starts empty (`problem` says so); a file of a newer version is copied
aside before it is first overwritten. Logs name ids and counts only.
"""

import json
import logging
import os
import shutil
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from phosh_toolkit.settings import app_dir

from taberna.places.place import Place, Position

log = logging.getLogger("taberna.favourites")

VERSION = 2
# (provider id, place id)
Key = tuple[str, str]
# Steps that turn the data of file version n into version n + 1; a file
# of an older version runs every step up to VERSION.
MIGRATIONS: dict[int, Callable[[dict], dict]] = {
    # 2 adds the optional "others"; without it an entry has one provider.
    # The new number makes a version 1 app copy the file aside first.
    1: lambda data: data,
}
# The fields besides the ids that an entry may keep.
FIELDS = ("name", "position")


@dataclass(frozen=True)
class Favourite:
    provider: str
    id: str
    # ISO 8601 in UTC, e.g. "2026-12-22T17:04:00+00:00".
    added: str
    name: str | None = None
    position: Position | None = None
    # The other providers that know the place, with its id there.
    others: tuple[Key, ...] = ()

    @property
    def key(self) -> Key:
        return (self.provider, self.id)

    @property
    def keys(self) -> tuple[Key, ...]:
        """Every provider's id of the place, its own first."""
        return (self.key, *self.others)


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def favourite(
    place: Place, provider_id: str, fields: Iterable[str], added: str, others: Iterable[Key] = ()
) -> Favourite:
    """The entry for `place`, with only the `fields` its provider allows to
    keep, and the ids alone of the `others`."""
    fields = set(fields)
    return Favourite(
        provider_id,
        place.id,
        added,
        name=place.name if "name" in fields else None,
        position=Position(*place.position) if "position" in fields else None,
        others=tuple(others),
    )


def _entry(item: object) -> Favourite | None:
    """One entry of the file; None when it lacks the ids."""
    if not isinstance(item, dict):
        return None
    key, added = _key(item), item.get("added")
    if key is None:
        return None
    others = item.get("others")
    keys = [_key(other) for other in others] if isinstance(others, list) else []
    name = item.get("name")
    position = _position(item.get("position"))
    return Favourite(
        *key,
        added if isinstance(added, str) else "",
        name=name if isinstance(name, str) else None,
        position=position,
        others=tuple(dict.fromkeys(k for k in keys if k is not None and k != key)),
    )


def _key(item: object) -> Key | None:
    """The provider and place id of an entry or of one of its `others`."""
    if not isinstance(item, dict):
        return None
    provider, place_id = item.get("provider"), item.get("id")
    if not (isinstance(provider, str) and provider and isinstance(place_id, str) and place_id):
        return None
    return provider, place_id


def _position(value: object) -> Position | None:
    """A stored position: a list of exactly two numbers, else none."""
    if not (isinstance(value, list) and len(value) == 2):
        return None
    if not all(isinstance(n, (int, float)) and not isinstance(n, bool) for n in value):
        return None
    return Position(float(value[0]), float(value[1]))


def _item(entry: Favourite) -> dict:
    item = {"provider": entry.provider, "id": entry.id, "added": entry.added}
    if entry.name is not None:
        item["name"] = entry.name
    if entry.position is not None:
        item["position"] = list(entry.position)
    if entry.others:
        item["others"] = [{"provider": provider, "id": place_id} for provider, place_id in entry.others]
    return item


class Unreadable(ValueError):
    """The file is not a favourites file this app can read."""


class Favourites:
    def __init__(self, path: Path | None = None, clock: Callable[[], str] = now) -> None:
        self.path = Path(path) if path is not None else app_dir("data", "taberna") / "favourites.json"
        self.clock = clock
        # Set when the file could not be read; the window shows a toast.
        self.problem: str | None = None
        self._entries: dict[Key, Favourite] = {}
        # Every entry by each of its keys.
        self._index: dict[Key, Favourite] = {}
        self._newer: int | None = None
        # Set when an unreadable file could not be moved aside: writing
        # would replace the only copy, so every change fails instead.
        self._blocked = False
        self._listeners: list[Callable[[], None]] = []
        self._load()

    def __len__(self) -> int:
        return len(self._entries)

    def entries(self) -> list[Favourite]:
        """Every favourite, the first added first."""
        return list(self._entries.values())

    def contains(self, provider_id: str, place_id: str) -> bool:
        return (provider_id, place_id) in self._index

    def get(self, provider_id: str, place_id: str) -> Favourite | None:
        """The favourite that has this id of this provider."""
        return self._index.get((provider_id, place_id))

    def connect(self, listener: Callable[[], None]) -> None:
        """Call `listener` after every change that was saved."""
        self._listeners.append(listener)

    def disconnect(self, listener: Callable[[], None]) -> None:
        if listener in self._listeners:
            self._listeners.remove(listener)

    def add(
        self, place: Place, provider_id: str, fields: Iterable[str], others: Iterable[Key] = ()
    ) -> Favourite:
        """Star `place`, which the `others` know as well; raises OSError when
        the file cannot be written, and then keeps nothing."""
        entry = favourite(place, provider_id, fields, self.clock(), others)
        self.restore(entry)
        return next(self._index[key] for key in entry.keys if key in self._index)

    def restore(self, *entries: Favourite) -> None:
        """Put removed favourites back as they were (Undo); raises OSError
        like `add`. One that is starred again by now is left as it is."""
        new = {e.key: e for e in entries if not any(key in self._index for key in e.keys)}
        if new:
            self._write({**self._entries, **new})
            for entry in new.values():
                log.info("favourite added: %s %s, %d in all", entry.provider, entry.id, len(self._entries))

    def remove(self, provider_id: str, place_id: str) -> Favourite | None:
        """Unstar a place at once; returns the entry for Undo. Raises OSError like `add`."""
        return next(iter(self.remove_all([(provider_id, place_id)])), None)

    def remove_all(self, keys: Iterable[Key]) -> list[Favourite]:
        """Unstar every favourite that has one of these ids, like `remove`: a
        place several providers know may have been starred at each of them."""
        found = {e.key: e for key in keys if (e := self._index.get(key)) is not None}
        if found:
            self._write({k: v for k, v in self._entries.items() if k not in found})
            for entry in found.values():
                log.info("favourite removed: %s %s, %d in all", entry.provider, entry.id, len(self._entries))
        return list(found.values())

    def _load(self) -> None:
        try:
            text = self.path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return
        except (OSError, UnicodeDecodeError) as error:
            self._keep_unreadable(type(error).__name__)
            return
        try:
            entries = self._parse(text)
        except Unreadable as error:
            self._keep_unreadable(str(error))
            return
        first: dict[Key, Favourite] = {}
        for entry in entries:
            first.setdefault(entry.key, entry)
        self._set(first)
        log.info("favourites loaded: %d", len(self._entries))

    def _set(self, entries: dict[Key, Favourite]) -> None:
        self._entries = entries
        self._index = {other: entry for entry in entries.values() for other in entry.others} | entries

    def _parse(self, text: str) -> list[Favourite]:
        try:
            data = json.loads(text)
        except ValueError:
            raise Unreadable("not JSON") from None
        if not isinstance(data, dict):
            raise Unreadable("not an object")
        version = data.get("version")
        if type(version) is not int or version < 1:
            raise Unreadable("no version")
        if version > VERSION:
            # Written by a newer app: read what this one knows, keep the
            # original before the first write drops what it does not.
            self._newer = version
        for step in range(version, VERSION):
            data = MIGRATIONS[step](data)
        items = data.get("favourites")
        if not isinstance(items, list):
            raise Unreadable("no list")
        entries = [e for e in map(_entry, items) if e is not None]
        if len(entries) < len(items):
            log.warning("favourites: skipped %d entries without ids", len(items) - len(entries))
        return entries

    def _keep_unreadable(self, reason: str) -> None:
        # Kept for a bug report, never overwritten by a later broken file.
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
        kept = self.path.with_name(f"{self.path.name}.bad-{stamp}")
        n = 1
        while kept.exists():
            n += 1
            kept = self.path.with_name(f"{self.path.name}.bad-{stamp}-{n}")
        self.problem = "unreadable"
        try:
            self.path.replace(kept)
        except OSError as error:
            self._blocked = True
            log.warning(
                "favourites file unreadable (%s) and not moved aside (%s); not writing", reason, type(error).__name__
            )
            return
        log.warning("favourites file unreadable (%s), kept under another name; starting empty", reason)

    def _write(self, entries: dict[tuple[str, str], Favourite]) -> None:
        if self._blocked:
            raise PermissionError("the unreadable favourites file is still in place")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self._newer is not None and self.path.exists():
            shutil.copy2(self.path, self.path.with_name(f"{self.path.name}.v{self._newer}"))
            log.info("favourites file of version %d copied aside before writing version %d", self._newer, VERSION)
        text = json.dumps({"version": VERSION, "favourites": [_item(e) for e in entries.values()]}, indent=1)
        tmp = self.path.with_name(self.path.name + ".tmp")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                os.fchmod(f.fileno(), 0o600)
                f.write(text)
                f.flush()
                os.fsync(f.fileno())
            tmp.replace(self.path)
        except OSError:
            tmp.unlink(missing_ok=True)
            raise
        self._newer = None
        self._set(entries)
        for listener in self._listeners:
            listener()
