"""The only place that reads and writes the app's settings (JSON store of phosh_toolkit)."""

from dataclasses import dataclass, field

from phosh_toolkit.settings import JsonStore, app_dir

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

    def searches_this_month(self, provider_id: str, today=None) -> int:
        return usage.count(self.load().searches, provider_id, today)

    def count_search(self, provider_id: str, today=None) -> int:
        """Count one search of the provider; returns this month's total."""
        settings = self.load()
        settings.searches, total = usage.add(settings.searches, provider_id, today)
        self.save(settings)
        return total
