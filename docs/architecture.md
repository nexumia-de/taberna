---
type: Concept
title: Architecture
description: Planned Python modules of Taberna, one job per file, and the data flow from provider to map.
tags: [architecture, code, modules]
generated: { by: claude-code/2.1.330, at: 2026-12-01T15:30:00Z }
---

Python, GTK4, libadwaita, libshumate (map, from the toolkit's shared
Flatpak module), libportal location through `phosh_toolkit.location`.

Built with meson (`meson.build`, `meson_options.txt`). The Flatpak
workflow builds the nightly app on every push to `main` with
`-Dprofile=development -Dbuild_label=<branch> · <commit>`: app id
`de.nexumia.Taberna.Devel`, name "Good Places (Nightly)", desktop file,
metainfo, icon and licence directory renamed from the stable files in
`data/`; `taberna.config` holds `APP_ID` and `BUILD_LABEL` for the code
(phosh-toolkit `docs/flatpak-workflow.md`, "Release channels").

# Modules (planned)

```
src/taberna/
  __main__.py            entry point
  config.py.in           APP_ID and BUILD_LABEL, written by meson
  application.py         Adw.Application, actions (preferences, about, report-problem), style sheet
  window.py              main window: one AdwNavigationView, header bar, main menu
  map/
    __init__.py          wiring
    view.py              Shumate.SimpleMap, OSM source, attribution
    pins.py              one marker per place, selected state
  places/
    __init__.py          public names
    place.py             Place, Position, BoundingBox
    provider.py          Provider interface and its errors
    fake.py              fake provider, answers from fake-places.json
    fake-places.json     invented sample data, a few dozen places
    registry.py          TABERNA_PROVIDER picks the provider
    foursquare.py        Foursquare client (first provider)
    tripadvisor.py       Tripadvisor client with per-star counts (M2)
    matching.py          same place across providers (M3)
    search.py            debounced area search, cancel on map move
  rating/
    __init__.py          public functions
    bayes.py             Bayesian score
    trimmed.py           trimmed score from a histogram (M2)
    filters.py           filter settings and application
    combined.py          combined score over providers (M3)
    hints.py             suspicion hints (M4)
  ui/
    results.py           result list (bottom sheet)
    filters.py           filter page
    place.py             place page
    preferences.py       Preferences dialog: style row (phosh_toolkit.style), later provider key, defaults
    about.py             About dialog: version and build label, links, release notes
  store/
    favourites.py        favourites (JSON in user data dir)
    settings.py          the app's settings: JSON store of phosh_toolkit.settings (style)
tests/                   pytest, run by the `test` job (README: Tests)
  rating/                unit tests for every formula
  store/                 stored settings round trip
  places/                provider client against recorded responses
```

# Settings

`store/settings.py` is the only place that reads and writes the app's
settings. It uses the JSON store of `phosh_toolkit.settings` like the
other apps (`$XDG_CONFIG_HOME/taberna/settings.json`, which is inside the
app's own directory in the Flatpak), not GSettings: nothing needs a
schema, change signals or system integration. The style row of
`phosh_toolkit.style` shows the stored `style` (`system`, `light`,
`dark`) in the Preferences, applies a choice at once and calls
`Store.set_style`; `Application` applies the stored style at startup,
before the window opens.

# Data flow

1. Map stops moving → `search` waits 500 ms, cancels the previous
   request, asks the provider for the visible box and the chosen
   category.
2. Provider module returns `Place` objects (id, name, position,
   rating 0–5, count, optional histogram, category, url).
3. `rating` computes scores and applies filters.
4. `map.pins` and `ui.results` show the same sorted list; selecting
   either selects both.

# Providers

`Provider` (`places/provider.py`) has `name`, `attribution`,
`categories` and a blocking `search(box, category, cancellable)` that
returns `Place` objects; the caller runs it off the main thread.
Errors: `NoKey`, `KeyRejected`, `QuotaExceeded`, `NetworkError` and
`SearchCancelled`, all `ProviderError`. `cancellable` is anything with
`is_cancelled()`, so a `Gio.Cancellable` fits. A `BoundingBox` whose
`west` is greater than its `east` crosses the 180th meridian. The
`places` package does not import GTK and never writes results to disk.

`TABERNA_PROVIDER=fake` selects the fake provider (`FakeProvider`): no
network, no key. Its data is invented (34 places around an invented
town, categories restaurant, cafe, bar, bakery and shop) and has what
the Bayesian sort needs to show: places with 2 to 15 ratings at 4.8 to
5.0, places with 400 to 3 100 ratings at 4.2 to 4.7, middling and bad
ones, and two without ratings. Tests run against it
(`tests/places/`).

# Shared code

From phosh-toolkit: `location`, `style`, `feedback`,
`release_notes`. A provider client or the rating maths moves to the
toolkit only if a second app needs it.
