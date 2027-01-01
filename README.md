# Good Places (Taberna)

Find well-rated restaurants, cafés and shops on a map, on a Linux phone
with Phosh or on the desktop. Filter by minimum rating and minimum number
of ratings, and sort by a corrected score that does not let a place with
five 5-star ratings beat one with two thousand 4.6-star ratings (once the
rating provider confirms its terms allow it; until then the provider's
own order).

**Status:** planning. Nothing works yet; the plan is in
[docs/index.md](docs/index.md).

- Map: OpenStreetMap via libshumate; it fills the main window and keeps
  its position over a restart. Screenshots use blank tiles from
  `tests/tile_server.py`, never live ones.
- Ratings: from a rating provider's official API with your own key
  ([data sources](docs/data-sources.md)).
- No account, no tracking; your location stays on the phone except for
  the area searched, which goes to the rating provider, and for **Search
  Places**, which sends the typed text and the visible map area to
  OpenStreetMap's Nominatim server (or the one set in the Preferences).
  Opening a place whose opening hours, website or wheelchair access the
  provider lacks sends the place's position to
  `overpass.private.coffee`, a server run by Private.coffee; a switch in
  the Preferences turns that off. **Open in Google Maps** on a place's
  page sends its name and position to Google, only when tapped.

## Tests

```sh
scripts/check.sh
```

It runs what CI's `test` job runs (required to merge): the metadata
checks and the tests, headless, in a container, so the host needs only
Docker and Git ([details](docs/dependencies.md#the-check-command)).
Arguments go to pytest, for a narrow run while working:

```sh
scripts/check.sh tests/test_osm_details.py -k markup
```

CI runs the same tests a second time inside the built Flatpak
([details](docs/dependencies.md#the-tests-in-the-shipped-runtime)).

## Support

Development is voluntary. If the app helps you:
[liberapay.com/suitably](https://liberapay.com/suitably).

## Licence

AGPL-3.0-or-later; metadata CC0-1.0. See `REUSE.toml`.
