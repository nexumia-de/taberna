---
type: Concept
title: Architecture
description: Planned Python modules of Taberna, one job per file, and the data flow from provider to map.
tags: [architecture, code, modules]
generated: { by: claude-code/2.1.356, at: 2026-12-22T22:34:40Z }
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

`meson.build` lists every file of `src/taberna/` by name in
`python.install_sources()`; a new module must be added there, or the
installed app fails with `ModuleNotFoundError` while the tests, which run
from the source tree, still pass. `tests/test_meson_install.py` compares
the list with the files (issue #64).

# Modules (planned)

```
src/taberna/
  __main__.py            entry point
  config.py.in           APP_ID and BUILD_LABEL, written by meson
  application.py         Adw.Application, actions (preferences, about, report-problem, whats-new), style sheet, Ctrl+F
  fetch.py               one blocking HTTP request with the app's user agent (providers, place search, place details)
  window.py              main window: one AdwNavigationView with the main page; runs the searches, opens places
  map/
    __init__.py
    view.py              MapView: Shumate.SimpleMap, attribution, position kept over a restart, glide to a found place
    fit.py               the zoom at which an area fills the map (Web Mercator)
    tiles.py             the OSM raster source
    tile_loading.py      TileLoading: has libshumate look at a resting map's tiles again
    downloader.py        tile download with the app's user agent and a disk cache; reports ok or failed
    state.py             ViewState and ViewStore: position and zoom as JSON
    locate.py            Locator: "My Location" tap, location source, centring (no widgets)
    own_marker.py        OwnMarker and AccuracyCircle: dot and accuracy circle of the own position
    pins.py              PlacePins: one rating pill per place, per provider; the selected pin
  places/
    __init__.py          public names
    place.py             Place, Position, BoundingBox
    distance.py          distance between two positions (haversine)
    geo_uri.py           the geo: URI (RFC 5870) of a position, for Directions
    google_maps_url.py   the Google Maps URL of a name and position, for the link out
    provider.py          Provider interface and its errors
    fake.py              fake providers, answer from fake-places.json and fake-places-2.json
    fake-places.json     invented sample data, a few dozen places
    fake-places-2.json   the second sample provider's, some of them the same places
    fake-overpass.json   an Overpass answer with invented objects near the sample places
    registry.py          the offered providers: Google always, the sample providers with TABERNA_PROVIDER (fake, fake-key, fake-two)
    google.py            Google Places (New) Text Search in the visible area (test provider)
    foursquare.py        Foursquare client (not built for now, decisions/google-test-provider.md)
    matching.py          same place across providers: distance and normalised names
    nominatim.py         place search by name: request, answer, answers kept in memory
    overpass.py          opening hours, website, wheelchair access from OpenStreetMap: query, answer, choice of the object
    opening_hours.py     OpenStreetMap's opening_hours in words (pure)
    pacing.py            the wait between two requests to an OpenStreetMap server
    search.py            Search: every switched-on provider in its own worker, results per provider, free allowance, cancel
  rating/
    __init__.py          public functions
    bayes.py             Bayesian score
    trimmed.py           trimmed score from a histogram (waits for a provider)
    filters.py           filter settings, sort orders, rank()
    combined.py          combined rating, count and histogram over providers; their score
    merged.py            one Place for the entries of several providers, with the combined values
    hints.py             suspicion hints of a place or a search
    shares.py            star shares of a histogram and their median over a search
  ui/
    main_page.py         MainPage: header bar, main menu, map with the result list, banners, bottom bar
    results.py           ResultList: one group per provider, in the provider's own order; the search's states
    result_groups.py     ResultGroup: the answers shown together (one provider, or all combinable ones)
    provider_links.py    a row's link to the provider's page, or a menu of one per provider; the website button
    attribution.py       the label "© OpenStreetMap contributors" with its link
    osm_details.py       what the provider lacks, from OpenStreetMap: when to look it up, the group on the place page
    result_row.py        ResultRow: name, rating and count, category, distance, attribution, hint icon, link to the provider (score badge once shown)
    result_panel.py      the list as a bottom sheet over the map (phone) or a sidebar beside it (wide window)
    place_search.py      PlaceSearchPage: a place by name; choosing one moves the map
    key_request.py       what a search still needs: a provider switched on, a key
    filters.py           FilterPage: category, minimum rating and count, sort, hiding places with hints, Reset with Undo
    hints.py             suspicion hints in words: HintIcon for a row, HintGroup for the place page
    minute_check.py      MinuteCheck: keeps the opening state right while it is on screen (list and place page)
    place_page.py        PlacePage: facts without the missing ones, attribution; star, "Open at …" and "Directions" in the bottom bar
    favourite_button.py  the star: add or remove a favourite, Undo toast
    favourite_places.py  what each favourite shows; its details from the last search or fetched by id, in memory only
    favourites_page.py   FavouritesPage from the main menu: sorted by name, a row opens the place page, empty status page
    preferences.py       Preferences dialog: provider switches with free searches left, a key group per switched-on provider, place search server, details from OpenStreetMap, Trust in Few Ratings (only once the score is shown), style row
    provider_key.py      the provider key group: enter, check, keep, remove with Undo
    about.py             About dialog: version and build label, links, release notes
  store/
    keys.py              the provider keys in the keyring (phosh_toolkit.keyring)
    favourites.py        favourites: versioned JSON in the user data dir, written atomically
    settings.py          the app's settings: JSON store of phosh_toolkit.settings (style, providers, category, searches, place search server)
    usage.py             searches per provider and month (free allowance)
tests/                   pytest, run by scripts/check.sh (README: Tests)
  rating/                unit tests for every formula
  store/                 stored settings round trip, favourites file, provider keys with a fake keyring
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
before the window opens. **Trust in Few Ratings** is stored as `trust`
(`Store.trust`, Medium for files from before #33); a change calls
`Window.apply_trust` of every window, which re-ranks the list and the
pins without a request ([rating maths](rating.md#trust-in-few-ratings)).

# Search

Owner decision: [free providers first, Google as a test provider](decisions/google-test-provider.md).
The bottom bar holds a category (`Gtk.DropDown`: restaurant, café, bar,
bakery, shop; kept in the settings), **Search Here** and **My
Location**; the places are in the [result list](#result-list). **Search Here** asks every switched-on
provider that is ready (no key needed, or its key is known and set) for
the visible area (`MapView.visible_box()`: the smallest and largest
latitude and longitude of all four widget corners, so a rotated map
still gives west < east), each in its own worker
(`places/search.py`); a new search cancels the last. While providers
are still answering, a spinner (`phosh_toolkit.widgets.spinner`) replaces
the button's label; the button stays active (a greyed one looked broken)
and a tap then stops the search (**Stop Searching**), keeping the places
that already arrived. Nothing searches on a map move, so a metered
provider is called only on a tap. This replaces the search 500 ms after
the map stops that issue #14 planned.

Below zoom level 10 (`SEARCH_ZOOM` in `map/view.py`; a phone then shows
about 35 km across) a tap asks no provider and counts nothing: a toast
says "Zoom in to search" and the places of the last search stay. A
provider returns only a few places per search (Google 20), so a wider
area would spend a search on a random handful. `Window.run_search`
checks this after the providers: without a ready provider the toast
asks for one first, since zooming in would not help yet.

Each provider's answer replaces its own pins (`map/pins.py`) and its own
group in the result list (`ui/results.py`); only providers whose terms
allow it share a group ([below](#places-several-providers-know)). A failed provider shows a toast with one plain sentence
per error kind (`ui/search_errors.py`: "Could not reach Google", "The free
Google searches for this key are used up"); a refused key is a lasting
problem, so "Google did not accept the key" shows in the key banner with
**Open Preferences** until the key changes; the provider's own message, meant
for developers, goes to the log with the key redacted and shows only in
the key status in the Preferences. The others still show. "Sample data
found no places here" is a toast only when another provider found places;
otherwise the result list says "Nothing Found". The selected row or the
selected pin opens the place page.

A provider with `free_searches_per_month` (Google: 1,000) has its
searches counted per local calendar month in the settings
(`store/usage.py`), before the call, since a call that reaches the
provider is billed. At the allowance the search is not sent and a toast
says why. The Preferences show "n of 1000 free searches used this month".

Google (`places/google.py`): one `places:searchText` POST with the key in
`X-Goog-Api-Key`, the field mask `places.id,displayName,location,rating,
userRatingCount,formattedAddress,googleMapsUri,primaryType`, the
category as `includedType` with `strictTypeFiltering` and the area as
`locationRestriction.rectangle`; 20 places at most. Errors: `API_KEY_INVALID`
and 403 → key rejected with Google's message (API not enabled, billing
off, restricted key), 429 → quota, 5xx → network. The key check asks for
`places.id` only (no charge). The request goes through
`phosh_toolkit.http.Client.open`, so error bodies can be read.

# Pins

`PlacePins` (`map/pins.py`) shows one `Pin` per place with the raw
rating to one decimal ("–" without one; the score stays hidden,
[decision](decisions/score-hidden.md)). The button is 44×44 px or more,
the pill in it smaller, so that the map stays visible.

- **Selection**: a tap selects the place, a tap on the selected pin
  opens its page (`on_activate`). At most one place is selected over all
  providers. `selected` is the place, `select(place)` sets it from
  outside (the result list, issue #16) and the signal
  `selection-changed` tells the new place or `None`; the result list
marks the same place's row. A tap on the map
  outside the pins ends the selection (`MapView.map_tap`); a drag does not.
- **Over a search**: the pins remember provider and place id. A new
  search removes the pins (`selection-changed` with `None`); when the
  provider's answer has the place again, it is selected again, otherwise
  the selection ends. After a failed search it waits for the next answer.
- **Stacking**: of overlapping pins the better rating is on top, at a
  tie the place the provider lists first; the selected pin is above all.
  Between providers the later answer is on top, because their ratings
  are not ranked against each other
  ([decision](decisions/google-test-provider.md)).

# Places several providers know

Issue #40, [decision](decisions/combine-where-allowed.md). The answers of
all providers with `combinable` share one group of the list
(`ui/result_groups.py`), rebuilt with each answer; every other provider
has its own. `rating.merged.merge()` matches the group's answers
([matching](data-sources.md#matching-the-same-place)) and gives one
`Place` per place, with the combined rating and count in its own fields
and each provider's own place in `entries`. List, pins, filters and place
page treat it like any other place, so the UI computes nothing.

- `Place.sources` are the entries, or the place itself; `Place.keys` the
  (provider name, id) of each. Selection, the row for a place and the
  favourites compare these sets, so a place stays the same one when a
  second provider's answer joins it.
- The group's id is that of its first provider that answered;
  `ResultList.groups()` names the providers behind each. `PlacePins`
  gets the providers that answered, so that a selection kept over a
  search ends only when none of the place's providers has it any more.
- A favourite may know a provider that did not answer the last search:
  its page then shows the favourite's own entries, not only the row's.
- A place page that is open when a further answer arrives keeps what it
  shows; opened again it has all providers.

# Provider key

`store/keys.py` (`ProviderKeys`) is the only place that reads and writes
a provider key. It keeps one key per provider id in the keyring through
`phosh_toolkit.keyring` (Secret Service; in the Flatpak libsecret uses
the Secret portal, so the manifest needs no `--talk-name`). When the
keyring does not take a key (no daemon, no portal, refused), the toolkit
keeps it in memory; `ProviderKeys.session_only` tells, and the
Preferences say "Saved for this session only" with a warning icon and
the reason, right after saving and whenever they are opened again until
the app quits. What was tested of the portal:
[below](#secret-portal-test). The entry is named "Good Places <provider> key" (e.g. "Good
Places Foursquare key"), the name Passwords and Keys shows outside the
Flatpak; it is set when a key is saved, so an entry saved before keeps
its old name `provider-key-<id>` until the key is saved again.

Each key is asked of the keyring once and then answered from memory.
When the window opens, `ProviderKeys.load` asks in a worker
(`phosh_toolkit.tasks`): a locked keyring holds the lookup until its
unlock prompt is answered, and the window must not wait for it. Until
the keyring has answered, the main page shows no key request. Preferences opened before that say "Looking up the
key…" and join the same lookup (`load` runs at most one per provider)
instead of asking the keyring on the main thread. A key is never in `settings.json`, the repository, a log line
(only provider id and "stored"/"removed" are logged) or a problem
report (a report holds only the user's text, version and device).
`PHOSH_TOOLKIT_TEST_KEYRING=memory` keeps tests and screenshots away
from the host's keyring.

The Preferences list every offered provider with a switch (**Rating
Providers**) and show a **<provider> Key** group below for each
switched-on provider that `requires_key`:

- a password row with an apply button; applying runs the provider's
  `check_key` in a worker and shows "Key works" or the provider's reason
  (with `phosh_toolkit.redact` taking the key out of it); the worker
  returns the check's error instead of raising it, because
  `phosh_toolkit.tasks` logs a raised error with its traceback and a
  provider's message may contain the key;
- a rejected key (`KeyRejected`) is not kept; a key that could not be
  checked (`NetworkError`, `QuotaExceeded`) is kept and the row says so,
  because the key may be fine and the user may be offline;
- a row with the provider's description and link for getting a key
  (`Provider.key_help`, text from the provider module);
- **Remove Key** clears the keyring entry at once and offers Undo in a
  toast; Undo does not replace a key saved after the removal.

## Secret portal test

Tested on 2026-12-22 (issue #65) without a phone: `ProviderKeys` and the
toolkit's `Keyring` in a bubblewrap sandbox that carries the app's
`/.flatpak-info`, against the real xdg-desktop-portal 1.18.4 and
gnome-keyring 46.1 of Ubuntu 24.04, with `XDG_CURRENT_DESKTOP=Phosh:GNOME`
and the `phosh-portals.conf` of Phosh 0.38 (it names `gnome-keyring` for
the Secret portal).

- With an unlocked login keyring: the key is there in a new process and
  after a restart of the keyring daemon. libsecret keeps it encrypted in
  the app's own data folder (`keyrings/default.keyring`), so it does not
  appear in Passwords and Keys; the portal only gives the secret that
  encrypts it.
- Without a usable login keyring: the key works until the app quits,
  `session_only` is true, and a new process has no key.
- When the portal itself refuses the app (xdg-desktop-portal 1.20 with
  libsecret 0.21.7, given an incomplete sandbox): the same.

Not tested: a phone (part of the check in issue #21), the built Flatpak
with its runtime's libsecret and D-Bus filter, a success through the
portal with those newer versions (there libsecret fell back to the
Secret Service, which a Flatpak cannot reach), and the unlock prompt on
Phosh.

## Request on the main page

The main page reveals a banner over the map with an **Open Preferences**
button when no provider is switched on ("Switch on a rating provider to
search.") or a switched-on provider has no key ("Add your own <provider>
key to look up ratings."), and hides it once nothing is missing; the
window checks again when the Preferences close. The group is built with libadwaita 1.5 widgets only (written
when CI ran Ubuntu 24.04; it now runs Ubuntu 26.04 with 1.9). Keys are kept per provider id.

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
shows Germany until the user has asked for the own location (issue #12). The file is JSON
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

libshumate puts off loading tiles while the map moves fast and checks
again one frame later; the first look at a new map layer counts as a fast
move. When that check sees the frame time of the first look, it never
checks again and the map stays empty until it is moved (`should_defer` in
`shumate/shumate-map-layer.c`, the same in 1.2 beta and 1.7.0; fixed in
1.7.1, which the Flatpak has since toolkit v0.17.0). So
`TileLoading` (`map/tile_loading.py`) sends two viewport notifications
once the map is shown and after each move or new source. The gap of 50 ms
counts from the end of libshumate's idle callback: slow frames hold that
callback up, and looks counted in frames were used up before it ran
(issue #93). The Flatpak no longer needs it, but it stays: the tests run
with the distribution's libshumate, which still has the fault, and so may
a system the app is installed on without Flatpak. It can go when the
libshumate the tests run with ([dependencies](dependencies.md)) is 1.7.1
or newer.

# Place search

The search button at the start of the main header bar (and Ctrl+F,
`win.search-places`) pushes **Search Places**, a page whose header bar
is a search entry; it takes the focus, since typing is the page's only
job. Enter asks Nominatim in a worker (`phosh_toolkit.tasks`) and shows
the places as one boxed list with the OpenStreetMap attribution below,
or a status page (hint, no places, failure). A new search or leaving the
page cancels the running one. A tap on a place pops back to the map and
`MapView.show_area` glides there, zoomed so that the place's bounding
box fills the map (`map/fit.py`, street level without one). The place's
own position stays in the middle, not the middle of its box: Hamburg's
box reaches to an island in the North Sea. A city or town
(`FoundPlace.settlement`) opens at `SEARCH_ZOOM` or closer, so that
**Search Here** works at once also in Berlin. A map that
was never laid out waits for its first frame. It does not start a
rating search: that stays on **Search Here**, which costs allowance.
Rules of the server: [data sources](data-sources.md#place-search-nominatim).

# Own location

The bottom bar of the main page (`Gtk.ActionBar`: **Filters**, **Search
Here**, then this button) has the icon button "My Location" (tooltip, accessible
label, 44×44 px). `Locator` (`map/locate.py`, no widgets) creates the
source on the first tap, not at start: `phosh_toolkit.location.Location`
with a distance threshold of 25 m, which asks the XDG location portal
through libportal; the Flatpak needs no extra permission. libportal is
imported only then, so the rest of the app and the tests do not need its
typelibs. The source is injected, so the tests use a fake with the same
signals (`changed`, `failed`) and no portal.

- First tap: the portal's permission dialog appears; the first fix
  centres the map. Later taps centre on the latest fix at once.
- Every fix moves the own position (`map/own_marker.py`): `OwnMarker`,
  a dot in the accent colour, over `AccuracyCircle`, a layer that draws
  the circle of the fix's accuracy in metres at the current zoom (never
  smaller than the dot). The circle is drawn, not a marker widget:
  libshumate hides a marker wider or taller than the map, which took the
  dot with it as soon as the circle outgrew the screen (zoomed in, or a
  coarse fix). When the map lies wholly inside the circle, the layer
  tints the whole map. Later fixes move the marker but never the map.
- Centring zooms in to level 15 if the map is further out and keeps a
  closer zoom (`MapView.center_on`).
- Refused or unavailable: an `AdwToast` that says the effect, "Location
  is turned off or not allowed" (user says no, portal refuses) or
  "Location is not available on this system" (no libportal); the reason
  is in the log. The map stays; the next tap asks again. Taps in a row
  replace the toast instead of queueing it again.
- The location stops when the page goes away.

# Result list

`ResultList` (`ui/results.py`) holds one boxed group per provider with
one `ResultRow` per place: name, "★ 4.6 · 2,000 ratings", category, the
distance from the own position once **My Location** has a fix (it
follows the fix without reordering), the provider's attribution as
plain text, and a 44 px link button to the provider's page of the place
("Open at …", as on the place page), which the provider's terms ask for
on every row ([data sources](data-sources.md#rules-for-any-provider)). The rows of a
provider are `rating.filters.rank()` of all its places with the stored
filters ([filters](#filters)), so the UI computes no score; the score badge
appears only once `SCORE_SHOWN` ([decision](decisions/score-hidden.md)).

- **Layout** (`ui/result_panel.py`): one `AdwMultiLayoutView`. Below
  700 sp an `AdwBottomSheet` lies over the map; collapsed its bar says
  "12 Places", the first place with its rating and, not dimmed, the
  attribution of every provider whose places are listed (the collapsed
  sheet and the pins show their data without the rows), and it can be
  pulled up. The bar appears with the first search. The map's attribution and
  scale move up by the bar's height (`MapView.set_bottom_inset`). From
  700 sp (a desktop window, a phone in landscape) the window's
  breakpoint switches to an `AdwOverlaySplitView` with the list as a
  360 px sidebar. The main page is the navigation root, so the sheet's
  vertical drag never meets a swipe back; pushed pages have no sheet.
- **Selection**: a tap on a row selects its pin, the map glides there at
  the same zoom and the sheet goes down so the pin shows; a tap on the
  selected row (it shows an arrow) opens the place, like the pin. A
  selected pin marks its row and scrolls to it; a tap on the map clears
  both.
- **States** as compact `AdwStatusPage`s: "No Results Yet" before a
  search, "Searching", "Nothing Found" (move the map or choose another
  category), "No Matching Places" when the filters hide every place
  found (with **Show Filters**; a provider whose places are all hidden
  shows no group), "Search Failed"
  with the error sentence (offline icon for a network error), and
  "Cannot Search" with **Open Preferences** when a provider or key is
  missing (also when no provider is ready and no places are listed). A
  problem shows only if no provider found places. A search stopped
  before any answer goes back to "No Results Yet", after an empty answer
  to "Nothing Found". "Zoom in to search" stays a toast, because the last
  places stay in the list.
- **Toasts**: a provider without places beside another's places gets one
  toast for all such providers ("A and B found no places here"), and
  none if a provider's error toast was shown in the same search, so the
  error is not replaced at once.

# Filters

**Filters** in the bottom bar pushes `FilterPage` (`ui/filters.py`), a
scrolling `AdwPreferencesPage` without text fields: the category (a combo
row, "Applies with the next search"), the minimum rating as a stepped
slider (Any, 3.0 to 4.8 in steps of 0.2), the minimum number of ratings
(Any, 10, 20, 50, 100, 500) and the sort order of
`offered_sort_orders()`: distance only once **My Location** has a fix,
score never while it is hidden, and so no minimum score either. The
page only edits values; the window stores them
(`Store.set_filters`, `settings.json`) and gives them to the list, which
re-ranks the places it has and hands them to the pins. Rating, count
and sort apply at once and ask no provider; the category is used by the
next **Search Here**, because it needs a new request. **Open Now** (an
`AdwSwitchRow`) and **Price** (`ui/price_buttons.py`) also apply at
once; the window shows them (`FilterPage.set_offered`) only while a
switched-on provider has `offers_open_now` or `offers_price`, and a
hidden one does not apply or count (`filters.effective`). **Hide Places
With Hints** (off) hides every place with a
[suspicion hint](rating.md#suspicion-hints). Each row's
answer keeps its fetch time; the row says it once the answer is 15
minutes old, from the next day on with the date
(`ResultList.refresh_hours`, called by [`MinuteCheck`](#opening-state-and-time)).

- Stored as `min_rating`, `min_count`, `min_score`, `sort`, `open_now`,
  `prices` and `hide_hints` beside the other settings; a file without
  them (before #17, #34 for open now and price, #42 for the last) opens with the
  defaults of [rating maths](rating.md#filters), and a value the app
  cannot use (outside 0–5, unknown sort, a score filter while the score
  is hidden, no price level at all) falls back to its default (`Store.filters`, tested). A
  value between the steps (an edited file) applies as the step the page
  shows.
- A stored distance sort waits for the own position: until then the
  page shows and `rank()` gets the provider's order (`filters.effective`),
  and the button and **Reset Filters** do not count it. Later fixes
  re-apply the filters only for a distance sort.
- **Search Here** without a ready provider keeps the places of the last
  search, also those the filters hide (`ResultList.found`).
- `app.filters` opens the page of the active window (release shot
  `filters`).
- The button says how many settings but the category differ from the
  defaults ("Filters (2)", accent colour); **Reset Filters** at the end
  of the page sets them back, with Undo in a toast. The category is not
  a filter of the shown places, so neither counts nor resets it.

# Place page

`PlacePage` (`ui/place_page.py`) is pushed onto the window's navigation
view by a tap on the selected row or the selected pin. It takes the
row's `RankedPlace` (`ResultList.ranked`), so score and distance are the
ones the list shows and the UI computes nothing; a place without a row
gets neither, but still its suspicion hints. One boxed group: the name as its title, the provider's
attribution as its description (the provider's terms), and property
rows Rating ("★ 4.6 of 5"), Ratings, Category, Price ("€€"), Address,
Status ("Open now", "Closed now") and Distance (from the own position),
with the texts of the result row (`price_text`, `hours_text`). A fact the provider did not give is left out,
not shown as "Unknown" (the row's "Hours unknown" would also contradict
opening hours that come from OpenStreetMap below); a place without rating has no Rating and
Ratings rows. Only once `SCORE_SHOWN`: the score badge beside the title
and one sentence below the group, "Score corrected for the number of
ratings", with "; <provider> gives no star distribution" when the place
has no histogram ([decision](decisions/score-hidden.md)).

Once the answer is 15 minutes old, Status says "Open as of 14:05", like
the row. The window passes the time: `ResultList.fetched` (the time the
row uses) for a place of the search, else `FavouritePlaces.fetched`, the
oldest answer behind a favourite the search lacks. Favourites keep their
answers as long as the app runs, so an answer from an earlier day also
says its date: "Open as of 21 Dec, 14:05" (`as_of_text`). An open page
does not keep saying "now", nor a bare time after midnight
(`PlacePage.refresh_hours`, called by [`MinuteCheck`](#opening-state-and-time)).

A place with [suspicion hints](rating.md#suspicion-hints) gets a second
group, **About These Ratings**, with one row per hint (`HintGroup`,
`ui/hints.py`). `RankedPlace.hints` carries them; for a place the
filters hide, `ResultList.ranked` takes every provider's entry the search
has and compares with the whole search, and for one outside the search it
gives only the hints that need no comparison.

The bottom bar (thumb reach) holds "Open at <provider>" (the provider's
page of the place; left out without a URL) and **Directions**, the
suggested action. These and **Open in Google Maps** below go through `Gtk.UriLauncher`, so in the Flatpak
the OpenURI portal lets the user pick the app. Directions opens
`geo:<lat>,<lon>` (`places/geo_uri.py`, RFC 5870, six decimals) with
no name label: `?q=…(name)` is an Android convention that some Linux
map apps read as a search instead of a position. When nothing handles
the URI, a toast says "No app for directions is installed". The bar is
not homogeneous, so "Open at <provider>" gets the room "Directions"
leaves at 360 px and ellipsizes beyond it.

Open in Google Maps (issue #71, variant C of the [provider
terms](provider-terms.md#google)) opens
`https://www.google.com/maps/search/?api=1&query=<name> <lat>,<lon>`,
percent-encoded, built by `places/google_maps_url.py` from the place's
name and position; without a name the query is the position. No API, no
key, and nothing goes to Google before the tap. A third text does not
fit in the bottom bar at 360 px (a menu button there cut the provider's
link to "Open at …"), so it is in the header bar's menu (**More**,
`LinkMenu` in `ui/provider_links.py`); without the provider's link in the
bar (no URL, or several providers with a row each) it is a button in its
place. A place from Google has only
its own link, which carries the same text.

## Details from OpenStreetMap

Issue #43. `Place.opening_hours`, `website` and `wheelchair` are what the
provider says (text for people; `merged_place()` takes the first entry's);
they are rows of the first group. If one of them is missing,
`Window.open_place` has `OsmLookup` (`ui/osm_details.py`) ask
`places/overpass.py` in a worker and adds the group **From
OpenStreetMap** at the end of the page once the answer is there, so
nothing on the page moves. It holds only the values the provider lacks,
one row each, the link to the object beside the title and the
attribution below the rows. Closing the page cancels the request; a page
that another one covered meanwhile asks again when it is back. No
match, a failure or an answer without anything new: the page stays as it
is, without a spinner or message, because the provider's facts are
complete without it. Search results and favourites are never looked up.

- The switch is `osm_details` in `settings.json` (`Store.osm_details`): a
  file from before has it on; a value that is not `true` sends nothing.
  The server and why it is this one:
  [decision](decisions/osm-details-server.md).
- A provider with `osm_transport` (the sample providers) answers from
  recorded data instead of the server.
- Query, choice of the object, policy and licence:
  [data sources](data-sources.md#place-details-overpass).

# Favourites

The star (`ui/favourite_button.py`) sits first in the place page's
bottom bar, an icon-only 44×44 button whose tooltip and accessible
label say "Add to Favourites" or "Remove from Favourites". Removing acts
at once; a toast "Favourite removed" offers Undo, which puts the same
entry back, time added included. When the page closes while that
toast is still shown (swiping back right after removing), the Undo
moves to a toast on the main page. A write that fails leaves file and
star as they were and says "Could not save Favourites".

`store/favourites.py` (`Favourites`, made in `Application.do_startup`,
so a second launch that only activates the running app does not touch
the file) is the only
place that reads and writes `$XDG_DATA_HOME/taberna/favourites.json`:
`{"version": 2, "favourites": [{"provider", "id", "added", "name"?,
"position"?, "others"?: [{"provider", "id"}]}]}`, keyed by provider id and place id, with only the
fields the provider's terms allow ([data sources](data-sources.md#favourites)).
It is not the settings store of `phosh_toolkit.settings`: favourites
are user data, not configuration, and the app must know when the file
could not be read. Each change is written to a `.tmp` file (mode 600,
`fsync`) that replaces the old file. On start:

- no file: no favourites;
- a file the app cannot read (not JSON, no version, no list) is renamed
  to `favourites.json.bad-<UTC time>` (with `-2`, `-3` … when that
  name is taken) and the list starts empty; the first window shows
  "Could not read Favourites, starting with none" in its own toast.
  Bytes that are not UTF-8 count as unreadable. When the rename fails,
  the file is never overwritten: every change says "Could not save
  Favourites" until the next start;
- an older version runs the steps in `MIGRATIONS` up to `VERSION`
  (1 → 2, issue #40: `others` is new and optional, nothing else changes;
  tests pin that a version 1 file opens and is written with nothing lost);
- a newer version is read as far as this app understands it and copied
  to `favourites.json.v<n>` before the first write, so a downgrade
  loses nothing (skipped when that file is gone by then);
- entries without provider or id are skipped; a position that is not a
  list of exactly two numbers is dropped.

Logs name provider and place ids and counts only, never names,
positions or paths.

A place several providers know is one favourite: the provider of its
first entry, and the ids alone of the `others`. It shows as starred when
any of its ids is a favourite, and the star then removes every favourite
with one of them (two, if it was starred at each provider before), Undo
brings all back. A favourite starred with one id does not gain others by
itself.

## Favourites page and pins

Issue #36. **Favourites** in the main menu (`app.favourites`, which
opens the active window's `win.favourites`) pushes
`ui/favourites_page.py`: every favourite sorted by name, each row with a
star, its rating, count and category, its provider's attribution and the
link to the provider's page, like a row of the result list. A row opens
the place page (swipe back returns to the list; an Undo of a removed
star moves to the list's own toast overlay). Without favourites an
`AdwStatusPage` says "Open a place and tap its star to keep it here".

`ui/favourite_places.py` decides what a favourite shows. A favourite
keeps only what its provider's terms allow, so rating, address and, for
Google, name and position come from the provider again: from the
provider's last search where it found the place (no call), else by id
through `Provider.details`. Details are fetched when the Favourites page
opens and after each search (the map needs the positions), at most once
per favourite and run. Only a missing connection or key or a used-up
allowance is asked again by itself; anything else after a key or
provider changed or a tap on the row (`forget_failures`). Each provider
is asked for one place first and for the others only once it answered,
so that being offline or a refused key costs one call of the allowance,
not one per favourite. The favourite keeps its id when the provider
answers with a renewed one. A favourite with several ids is asked of each
provider and shows what they gave, combined where allowed; one answer is
enough. They stay in memory like search results and
are never written. A provider's `free_details_per_month` (Google: Place
Details Enterprise, 1,000) is counted in the settings' `searches` under
`<id>:details` and kept like the search allowance. Without details a row
shows what is kept and says why: "Details need a connection", "Google
key missing" (with a banner that opens the Preferences), "Google did not
accept the key", "Google is switched off" (a switched-off provider is
not asked and needs no key), "… no longer knows this place", "Free …
details of this month used up", "Its provider is no longer offered". A
favourite keeps its row and pin while details arrive, so that a tap is
not lost. A row without a known position asks again and toasts the
reason instead of opening a page; it has a button that removes the
favourite, with Undo, because the star is on the place page.

`map/pins.py` gives a favourite's pin a star beside its rating (a
symbol, not only a colour). Every favourite with a known position also
has its own pin, above the search's pins, whatever the filters or the
category hide; it is left out where a pin of the search already shows
the place. Its own pins never enter the result list. A tap selects such
a pin, a second tap opens its place page, like any pin. The window
redraws them when `Favourites.connect` reports a change and when
details arrive, and names the providers of the shown details above the
map's own attribution (`MapView.set_pin_attribution`): the list names
only its own places' providers, and only after a search.

# After an update

Issue #123, [`whats_new`](https://github.com/nexumia-de/phosh-toolkit/blob/main/docs/shared-connection.md#after-an-update-whats_new)
of phosh-toolkit. `Application` installs `app.whats-new` at startup and
calls `announce()` after presenting the window. The first start after an
update that brought a feature shows one toast on the main page ("Updated
to 0.3" with **What's New**); **What's New** in the main menu opens the
same dialog at any time. The notes come from the metainfo, like those in
the About dialog; the last version is kept in `whats-new.json` in the
app's data directory (`$XDG_DATA_HOME/de.nexumia.Taberna/`). The first
version with this knows no earlier one and shows no toast.

# Opening state and time

`MinuteCheck` (`ui/minute_check.py`) keeps "Open now" and "Open as of
14:05" right in the result list and on the place page. It compares with
the wall clock:

- every minute while the widget is mapped, the window is not
  `Gtk.Window:suspended` and an answer has opening hours;
- at once when the widget is mapped, and on `notify::is-active` and
  `notify::suspended` of the window. GLib's timers do not count while the
  device is suspended, so after unlocking the next tick can be almost a
  minute away.

Checked on 2026-12-30 with phoc 0.38.0 (Ubuntu 24.04, headless) and a
stand-in for the lock screen, a layer surface over everything that takes
the keyboard: the window's `is-active` turns false when it appears and
true when it goes. That phoc never set `suspended`, neither behind the
lock screen nor behind another app, so with it the minute timer goes on
there; a window that is only inactive keeps it on purpose, because on the
desktop it can still be seen. Not checked: the phone itself (phoc 0.59,
Phosh's own lock screen, a real suspend).

# Closed pages

`Window` follows its navigation view and its dialogs with phosh-toolkit's
`closing.Closer`, which empties a page or dialog once it is closed;
otherwise its buttons' handlers would keep it until the app quits
([why](https://github.com/nexumia-de/phosh-toolkit/blob/main/docs/closed-pages.md)).
What follows from it:

- The place search, the filters and the favourites are pages the window
  holds and shows again: each is wrapped in `closing.keep()`.
- Preferences is a class of its own (`PreferencesDialog`), because the
  closer empties only the app's classes.
- Late answers to a place page (the OpenStreetMap details, a link that
  could not be opened) ask `closing.closed(page)` first. `MinuteCheck`
  stops its timer and leaves the window's signals when the page leaves
  the screen.
- A key check that is still running when Preferences closes saves the key
  all the same: it holds its `ProviderKeyGroup`, not the dialog's content,
  so no `waiting` is needed.
- Widgets whose own children call them connect with `widgets.weakly()`,
  after `super().__init__()`: `LinkMenu`, `ProviderKeyGroup`, `Pin` and
  `FavouriteRow`. Without it the pins of every earlier search stayed too.

`tests/test_closed_pages_ui.py` opens and closes each of them and then
looks for what is left, with GObject's `weak_ref()`. Python's `weakref` is
no proof: PyGObject 3.56 drops the Python object of a widget still shown.

# Data flow

1. A tap on **Search Here** → `places.search` cancels the previous
   search and asks each ready provider, in its own worker, for the
   visible box and the chosen category ([search](#search)).
2. Provider module returns `Place` objects (id, name, position,
   rating 0–5, count, optional histogram, category, url).
3. `map.pins` and `ui.results` show the same places, group by group: a
   provider's in its own order, or those of all combinable providers
   ([several providers](#places-several-providers-know)). Both take them
   through `places.place.unique`, and a provider's new answer moves its
   group last on both. A pin and its row select each
   other ([result list](#result-list)).
4. `rating.filters.rank()` hides and sorts each provider's places by the
   stored filters; the pins show the list's places
   (`ResultList.shown`), so both still match ([filters](#filters)).

# Providers

`Provider` (`places/provider.py`) has `name`, `attribution`,
`categories` and a blocking `search(box, category, cancellable)` that
returns `Place` objects; the caller runs it off the main thread.
Errors: `NoKey`, `KeyRejected`, `QuotaExceeded`, `NetworkError` and
`SearchCancelled`, all `ProviderError`. `cancellable` is anything with
`is_cancelled()`, so a `Gio.Cancellable` fits. A `BoundingBox` whose
`west` is greater than its `east` crosses the 180th meridian. The
`places` package does not import GTK and never writes results to disk.

A provider says with `combinable` whether its ratings may be combined
with others' ([above](#places-several-providers-know)); without it they
are not.

A provider also has an `id`, `requires_key`, `key_help` (`KeyHelp`: text,
link label and URL) and a blocking `check_key(key)` that makes one cheap
request.

`TABERNA_PROVIDER=fake-key` selects a fake provider that requires a key
and accepts only `sample-key` (for tests and screenshots of the key row).
`TABERNA_PROVIDER=fake-two` selects `fake` and a second one
(`SecondFakeProvider`, 17 places): 12 are places of the first under
slightly different names and positions with other ratings, 5 only it knows.
`TABERNA_PROVIDER=fake` selects the fake provider (`FakeProvider`): no
network, no key. Its data is invented (35 places around an invented
town, categories restaurant, cafe, bar, bakery and shop) and has what
the Bayesian sort needs to show: places with 2 to 15 ratings at 4.8 to
5.0, places with 400 to 3 100 ratings at 4.2 to 4.7, middling and bad
ones, and two without ratings. Like Foursquare's `sort=RATING`, it
returns the best-rated places first (more ratings break ties) and those
without rating last, because the default sort keeps the provider's
order ([decision](decisions/score-hidden.md)). Tests run against it
(`tests/places/`).

# Shared code

From phosh-toolkit: `location`, `style`, `feedback`,
`release_notes`, `whats_new`, `closing`, `widgets.weakly`. A provider client or the rating maths moves to the
toolkit only if a second app needs it.
