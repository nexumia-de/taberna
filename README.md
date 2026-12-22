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
  provider lacks sends the place's position to `overpass-api.de`; a
  switch in the Preferences turns that off. **Open in Google Maps** on a
  place's page sends its name and position to Google, only when tapped.

## Tests

Install `python3-pytest`, `python3-gi`, `gir1.2-gtk-4.0`,
`gir1.2-adw-1`, `gir1.2-soup-3.0`, `gir1.2-shumate-1.0`, `dbus`, `xvfb` and `xauth` (Ubuntu
24.04). The tests import `phosh_toolkit` from a checkout of
[phosh-toolkit](https://github.com/nexumia-de/phosh-toolkit) next to this
repository (`../phosh-toolkit`), at the commit the manifest pins. Then run
the tests headless, as CI does (job `test`, required to merge):

```sh
dbus-run-session -- xvfb-run -a /usr/bin/python3 -m pytest
```

## Support

Development is voluntary. If the app helps you:
[liberapay.com/suitably](https://liberapay.com/suitably).

## Licence

AGPL-3.0-or-later; metadata CC0-1.0. See `REUSE.toml`.
