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
  window.py              main window: one AdwNavigationView, header bar, main menu, map, offline banner
  map/
    __init__.py
    view.py              MapView: Shumate.SimpleMap, attribution, position kept over a restart
    tiles.py             the OSM raster source
    downloader.py        tile download with the app's user agent and a disk cache; reports ok or failed
    state.py             ViewState and ViewStore: position and zoom as JSON
    pins.py              one marker per place, selected state (#15)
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

# Map

`MapView` shows `Shumate.SimpleMap` with the OSM attribution
`© OpenStreetMap contributors` as a link to the copyright page: an own
label in libshumate's `map-license` style, because libshumate's licence
widget shows the text without the link. Retry replaces the map source,
which resets the zoom limits, so `MapView` sets them again. Pan, pinch zoom and double-click zoom are libshumate's
own gestures; there are no zoom buttons. The last position and zoom are
written 1 s after the map stops moving and when the widget goes away
(`ViewStore`, `$XDG_CONFIG_HOME/taberna/map.json`, in the Flatpak the
app's own config dir); on a first start or with an unusable file the map
shows Germany until the location is known (issue #12). The file is JSON
through `phosh_toolkit.settings`, not GSettings, so that there is no
schema to install and the tests need none; other settings (#9, #19) may
move it later.

The tile download is the app's own (`downloader.py`): libshumate 1.7's
`TileDownloader` always sends `libshumate/<version>` and ignores
`Shumate.set_user_agent`, but the OSM tile usage policy asks for a user
agent that names the app ([data sources](data-sources.md)). The
downloader reports every answer of the tile server and every failed
tile, but not tiles from the cache, which say nothing about the
connection; `MapView` turns that into the `tile-result` signal. The main
page shows an `AdwBanner` with Retry from a failed tile until the server
answers again; Retry hides it until the next failure. The environment variable `TABERNA_TILE_URL`
replaces the tile URL for tests and screenshots (`tests/tile_server.py`
serves blank tiles).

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
