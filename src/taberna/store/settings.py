"""The only place that reads and writes the app's settings (JSON store of phosh_toolkit)."""

from dataclasses import dataclass, field

from phosh_toolkit.settings import JsonStore, app_dir

from taberna.rating.bayes import Trust
from taberna.rating.filters import SCORE_SHOWN, FilterSettings, SortOrder
from taberna.store import usage

VERSION = 1


@dataclass
class Settings:
    # "system", "light" or "dark" (phosh_toolkit.style.STYLES).
    style: str = "system"
    # Ids of the providers the user switched on; searches ask each of them.
    providers: list[str] = field(default_factory=list)
    # The category of the last search (None: the provider's default).
    category: str | None = None
    # Searches per provider in the current month: {id: {"month": "2026-12", "count": 3}}.
    searches: dict[str, dict] = field(default_factory=dict)
    # The Nominatim server for Search Places; "" is OpenStreetMap's own.
    place_search_server: str = ""
    # The filter page (rating/filters.py); None switches a filter off.
    # Files written before the page lack these keys and get the defaults.
    min_rating: float | None = FilterSettings.min_rating
    min_count: int | None = FilterSettings.min_count
    min_score: float | None = FilterSettings.min_score
    sort: str = FilterSettings.sort.value
    # Files written before the open-now and price filters lack these keys:
    # open now off and every price level, as before.
    open_now: bool = FilterSettings.open_now
    prices: list[int] = field(default_factory=lambda: sorted(FilterSettings.prices))
    # Hide Places With Hints; off in files written before the switch.
    hide_hints: bool = FilterSettings.hide_hints
    # Preferences, "Trust in Few Ratings" (rating/bayes.py, `Trust`);
    # files written before the row lack it and get Medium.
    trust: str = Trust.MEDIUM.value
    # Preferences, "Details From OpenStreetMap": whether a place page looks up
    # what the provider lacks; files written before it lack it and get it on.
    osm_details: bool = True


class Store(JsonStore):
    def __init__(self, path=None) -> None:
        super().__init__(path or app_dir("config", "taberna") / "settings.json", Settings, VERSION)

    def set_style(self, style: str) -> None:
        settings = self.load()
        settings.style = style
        self.save(settings)

    def set_provider_enabled(self, provider_id: str, enabled: bool) -> None:
        settings = self.load()
        ids = [i for i in settings.providers if i != provider_id]
        if enabled:
            ids.append(provider_id)
        settings.providers = ids
        self.save(settings)

    def set_category(self, category: str | None) -> None:
        settings = self.load()
        settings.category = category
        self.save(settings)

    def set_place_search_server(self, url: str) -> None:
        settings = self.load()
        settings.place_search_server = url.strip()
        self.save(settings)

    def osm_details(self) -> bool:
        """Only a stored `true` allows the request: anything else an edited
        file may hold sends nothing."""
        return self.load().osm_details is True

    def set_osm_details(self, enabled: bool) -> None:
        settings = self.load()
        settings.osm_details = enabled
        self.save(settings)

    def filters(self) -> FilterSettings:
        """The stored filters; a value the app cannot use falls back to its default."""
        settings = self.load()
        values = {}
        for name in ("min_rating", "min_count", "min_score"):
            value = getattr(settings, name)
            if value is None or (isinstance(value, (int, float)) and not isinstance(value, bool)):
                try:
                    FilterSettings(**{name: value})
                    values[name] = value
                except ValueError:
                    pass
        try:
            values["sort"] = SortOrder(settings.sort)
        except ValueError:
            pass
        if isinstance(settings.open_now, bool):
            values["open_now"] = settings.open_now
        if isinstance(settings.hide_hints, bool):
            values["hide_hints"] = settings.hide_hints
        prices = settings.prices
        # No level at all is not a choice the page offers (the last one
        # stays on): it would hide every place with a price.
        if isinstance(prices, list) and prices and all(type(p) is int for p in prices):
            try:
                values["prices"] = FilterSettings(prices=frozenset(prices)).prices
            except ValueError:
                pass
        if not SCORE_SHOWN:
            # docs/decisions/score-hidden.md: no score filter or sort while it is hidden.
            values["min_score"] = None
            if values.get("sort") is SortOrder.SCORE:
                del values["sort"]
        return FilterSettings(**values)

    def set_filters(self, filters: FilterSettings) -> None:
        settings = self.load()
        settings.min_rating = filters.min_rating
        settings.min_count = filters.min_count
        settings.min_score = filters.min_score
        settings.sort = filters.sort.value
        settings.open_now = filters.open_now
        settings.prices = sorted(filters.prices)
        settings.hide_hints = filters.hide_hints
        self.save(settings)

    def trust(self) -> Trust:
        """The stored trust in few ratings; a value the app cannot use is Medium."""
        try:
            return Trust(self.load().trust)
        except (ValueError, TypeError):
            return Trust.MEDIUM

    def set_trust(self, trust: Trust) -> None:
        settings = self.load()
        settings.trust = trust.value
        self.save(settings)

    def searches_this_month(self, provider_id: str, today=None) -> int:
        return usage.count(self.load().searches, provider_id, today)

    def count_search(self, provider_id: str, today=None) -> int:
        """Count one search of the provider; returns this month's total."""
        settings = self.load()
        settings.searches, total = usage.add(settings.searches, provider_id, today)
        self.save(settings)
        return total
