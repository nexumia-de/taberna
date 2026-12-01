---
type: Concept
title: Architecture
description: Planned Python modules of Taberna, one job per file, and the data flow from provider to map.
tags: [architecture, code, modules]
generated: { by: claude-code/2.1.330, at: 2026-12-01T01:30:00Z }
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
    __init__.py          Place dataclass and Provider interface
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
    preferences.py       Preferences dialog: provider key, style, defaults
    about.py             About dialog: version and build label, links, release notes
  store/
    favourites.py        favourites (JSON in user data dir)
    settings.py          GSettings wrapper
tests/                   pytest, run by the `test` job (README: Tests)
  rating/                unit tests for every formula
  places/                provider client against recorded responses
```

# Data flow

1. Map stops moving → `search` waits 500 ms, cancels the previous
   request, asks the provider for the visible box and the chosen
   category.
2. Provider module returns `Place` objects (id, name, position,
   rating 0–5, count, optional histogram, category, url).
3. `rating` computes scores and applies filters.
4. `map.pins` and `ui.results` show the same sorted list; selecting
   either selects both.

# Shared code

From phosh-toolkit: `location`, `style`, `feedback`,
`release_notes`. A provider client or the rating maths moves to the
toolkit only if a second app needs it.
