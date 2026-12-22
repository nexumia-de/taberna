"""The groups of the result list: which answers belong together and what
is known of their places.

Every provider whose terms forbid combining its ratings has a group of
its own; the providers that allow it (`Provider.combinable`) share one,
in which each place shows once (`rating/merged.py`).
"""

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime

from gi.repository import Adw, GLib

from taberna.places.place import Place
from taberna.places.provider import Provider
from taberna.rating.merged import merge
from taberna.ui.result_row import ResultRow


def names_text(names: Sequence[str]) -> str:
    """"A", "A and B", "A, B and C"."""
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


@dataclass(frozen=True)
class Answer:
    provider: Provider
    places: list[Place]
    fetched: datetime


def combinable(provider: Provider) -> bool:
    return getattr(provider, "combinable", False)


@dataclass
class ResultGroup:
    """The answers of one group, by provider id, at least one."""

    answers: dict[str, Answer]
    rows: list[ResultRow] = field(default_factory=list)

    def __post_init__(self) -> None:
        # Every place of the answers; the rows are those the filters keep.
        self.places = merge(answer.places for answer in self.answers.values())
        self.widget = Adw.PreferencesGroup(
            title=GLib.markup_escape_text(names_text([p.name for p in self.providers()]))
        )

    @property
    def combinable(self) -> bool:
        return all(combinable(p) for p in self.providers())

    @property
    def hours(self) -> bool:
        return any(p.offers_open_now for p in self.providers())

    @property
    def fetched(self) -> datetime:
        """When the oldest answer came."""
        return min(answer.fetched for answer in self.answers.values())

    def providers(self) -> list[Provider]:
        return [answer.provider for answer in self.answers.values()]

    def providers_of(self, place: Place) -> list[Provider]:
        """The providers that know the place, in the order of its sources."""
        providers = self.providers()
        if len(providers) == 1:
            return providers
        by_name = {p.name: p for p in providers}
        return [by_name[s.provider] for s in place.sources]

    def new_row(self, ranked, as_of: datetime | None) -> ResultRow:
        providers = self.providers_of(ranked.place)
        return ResultRow(
            ranked,
            " · ".join(dict.fromkeys(p.attribution for p in providers)),
            any(p.offers_open_now for p in providers),
            any(p.offers_price for p in providers),
            as_of,
        )
