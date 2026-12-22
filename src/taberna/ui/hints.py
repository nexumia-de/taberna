"""How suspicion hints look (rating/hints.py; docs/rating.md,
"Suspicion hints"): neutral words that describe the numbers, one small
icon in a result row and a group with one row per hint on the place page.

No warning colour or icon: a hint informs, it does not accuse.
"""

from collections.abc import Sequence

from gi.repository import Adw, Gtk

from taberna.places.place import Place
from taberna.rating.hints import Hint
from taberna.rating.shares import share

ICON = "dialog-information-symbolic"
GROUP_TITLE = "About These Ratings"


def hint_text(hint: Hint, place: Place) -> tuple[str, str]:
    """What the numbers of the place show, and the numbers behind it."""
    if hint is Hint.FEW_RATINGS_VERY_HIGH:
        ratings = "rating" if place.count == 1 else "ratings"
        return f"Only {place.count:,} {ratings}", "A few more can change the average"
    # The other hints exist only for places with a histogram.
    total = sum(place.histogram)
    if hint is Hint.POLARISED:
        one, five = place.histogram[0], place.histogram[4]
        return "Mostly 1★ and 5★ ratings", f"Of {total:,} ratings, {one:,} are 1★ and {five:,} are 5★"
    return "More 5★ ratings than usual here", f"{share(place.histogram, 5):.0%} of {total:,} ratings are 5★"


class HintIcon(Gtk.Image):
    """The one icon of a result row, however many hints its place has."""

    def __init__(self, place: Place, hints: Sequence[Hint]) -> None:
        titles = [hint_text(hint, place)[0] for hint in hints]
        super().__init__(icon_name=ICON, css_classes=["dimmed"], tooltip_text="\n".join(titles))
        self.update_property([Gtk.AccessibleProperty.LABEL], [", ".join(titles)])


class HintGroup(Adw.PreferencesGroup):
    """One row per hint, for the place page."""

    def __init__(self, place: Place, hints: Sequence[Hint]) -> None:
        super().__init__(title=GROUP_TITLE)
        self.rows: list[Adw.ActionRow] = []
        for hint in hints:
            title, subtitle = hint_text(hint, place)
            row = Adw.ActionRow(title=title, subtitle=subtitle)
            row.add_prefix(
                Gtk.Image(icon_name=ICON, css_classes=["dimmed"], accessible_role=Gtk.AccessibleRole.PRESENTATION)
            )
            self.add(row)
            self.rows.append(row)
