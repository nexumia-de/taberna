---
type: Concept
title: Architecture
description: Planned Python modules of Taberna, one job per file, and the data flow from provider to map.
tags: [architecture, code, modules]
generated: { by: claude-code/2.1.330, at: 2026-11-30T23:00:00Z }
---

Python, GTK4, libadwaita, libshumate (map, from the toolkit's shared
Flatpak module), libportal location through `phosh_toolkit.location`.

# Modules (planned)

```
src/taberna/
  __main__.py            entry point
  application.py         Adw.Application, actions, style sheet
  window.py              main window: map page + result sheet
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
    preferences.py       provider key, style, defaults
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
