"""The only place that reads and writes the app's settings (JSON store of phosh_toolkit)."""

from dataclasses import dataclass

from phosh_toolkit.settings import JsonStore, app_dir

VERSION = 1


@dataclass
class Settings:
    # "system", "light" or "dark" (phosh_toolkit.style.STYLES).
    style: str = "system"


class Store(JsonStore):
    def __init__(self, path=None) -> None:
        super().__init__(path or app_dir("config", "taberna") / "settings.json", Settings, VERSION)

    def set_style(self, style: str) -> None:
        settings = self.load()
        settings.style = style
        self.save(settings)
