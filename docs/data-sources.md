---
type: Concept
title: Data sources
description: Rating providers compared by data, cost and terms; what each lets the app show on an OpenStreetMap map. Google, Foursquare and TomTom were checked on their own pages on 2026-12-01 (provider terms check); Yelp and Tripadvisor are not yet.
tags: [data, api, terms, ratings]
generated: { by: claude-code/2.1.312, at: 2026-12-01T14:00:00Z }
sources:
  - id: gmp-terms
    resource: https://cloud.google.com/maps-platform/terms/maps-service-terms
    title: Google Maps Platform Service Specific Terms, sections 15 and 16 (read 2026-12-01, last modified 2026-11-24)
  - id: fsq-fields
    resource: https://docs.foursquare.com/fsq-developers-places/reference/response-fields
    title: Foursquare Places API, response fields (read 2026-12-01)
  - id: fsq-pricing
    resource: https://foursquare.com/pricing/
    title: Foursquare pricing, Places API (read 2026-12-01)
  - id: yelp-tc
    resource: https://techcrunch.com/2024/08/02/yelps-lack-of-transparency-around-api-charges-angers-developers
    title: TechCrunch, Yelp ends free API access (2024-08-02)
---

The map is OpenStreetMap; ratings must come from elsewhere. Only
official APIs with the user's own key; no scraping
([AGENTS.md](../AGENTS.md)). Google, Foursquare and TomTom were checked on
their own pages on 2026-12-01, with quoted clauses, dates and links, in
[provider terms](provider-terms.md). The figures for Yelp and
Tripadvisor come from a web search on 2026-11-27 and must be checked on
the provider's own page before implementation.

# Comparison

| Provider | Rating | Count | Histogram | Cost for one user | Use on an OSM map |
|---|---|---|---|---|---|
| Google Places API (New) | 1–5 | yes | no | 1 000 free calls a month for rating and count (Enterprise SKU), then $20 to $35 per 1000; billing account required | **no**: "Customer must not use Google Maps Content from the Places API in conjunction with a non-Google map" (outside the EEA); with an EEA billing address rating display is not a permitted use at all[^gmp-terms] |
| Foursquare Places API | 0–10, Premium field[^fsq-fields] | yes (`stats.total_ratings`, Premium) | no | rating and count are Premium: $18.75 per 1000 calls, no free calls[^fsq-pricing] | allowed with "Powered by Foursquare"; no mixing with other signals, no caching ([terms](provider-terms.md)) |
| TomTom Search / Places Search | none | none | no | free allowance | not applicable: no rating data |
| Yelp Fusion API | 1–5 | yes | no | free access ended 2024; paid plans or trial[^yelp-tc] | to confirm |
| Tripadvisor Content API | 1–5 | yes | partly (rating counts by star) | free allowance after sign-up (to confirm) | to confirm; strict display rules |
| OpenStreetMap / Overpass | none | – | – | free | yes |

# Decision for M1 and the result of the terms check

The terms check of issue #2 (2026-12-01) found: Google ratings cannot
appear on the place page next to an OSM map (variant "place page only")
and a "Google mode" with Google's map is not possible with an EEA billing
address; only a link "Open in Google Maps" is clearly allowed. For
Foursquare, rating and count may be shown on an OSM map, but they cost
$18.75 per 1000 calls from the first call, and the Master Terms 7.5.7
forbid to "co-mingle any ranking and/or signal information obtained
from the Foursquare Service with your own and/or third party signal
information". That conflicts with a corrected score, a combined score
and offline results. The owner decides how to go on
([open questions](open-questions.md)). The earlier decision:

The owner chose **Foursquare Places API** on 2026-11-30 (issue #3,
[decision](decisions/m1-rating-provider.md)). Conditions: issue #2 must
first confirm from Foursquare's own current terms and pricing pages that
rating and count may be shown on an OpenStreetMap map and that the free
allowance covers one person; if it finds a clause against this, ask the
owner for the next-best option instead of switching. The provider stays
behind the small interface of issue #13, and development runs against
recorded responses only. The reasoning:

**Foursquare** as the first provider: ratings and counts, no rule found
against an OSM map (the assumed free allowance for ratings turned out
wrong in the terms check above). Its
coverage in Germany is weaker than Google's; check on a few known
streets before committing. **Tripadvisor** is the only candidate that
may give a star distribution, which the trimmed score needs; check its
terms second. **Google** only if its terms allow an OSM map; otherwise
the app would have to show Google's map, which defeats the purpose.

# OpenStreetMap map tiles

The map tiles come from `https://tile.openstreetmap.org/{z}/{x}/{y}.png`,
under the [tile usage policy](https://operations.osmfoundation.org/policies/tiles/)
(read 2026-12-01). What the app does to keep it:

- A valid `User-Agent` that names the app: `Taberna/<version>
  (+https://github.com/nexumia-de/taberna)` (`taberna.USER_AGENT`), set by
  `map/downloader.py`. libshumate's own downloader would send
  `libshumate/<version>` whatever the app sets, so the app downloads the
  tiles itself.
- At most two connections to the tile server.
- Tiles are cached on disk for 7 days; after that they are asked for again
  with the stored ETag or date, and a 304 keeps the cached tile. The
  cache is limited to 100 MB.
- Attribution "© OpenStreetMap contributors" with a link to
  `https://www.openstreetmap.org/copyright` is visible on the map at all
  times.
- No tile prefetching or bulk download; only the tiles of the visible map
  are requested.

# Rules for any provider

- Key entered in preferences, stored in the keyring, never in the
  repository or logs.
- Cache only what the terms allow (often only the place id; Foursquare
  pay-as-you-go: no caching at all); results live in memory only while
  they are shown.
- Attribution and a link to the provider's place page on every list
  row and place page (Foursquare: "Powered by Foursquare" on every
  screen that shows its data).
- One provider = one module implementing the same small interface
  ([architecture](architecture.md)).

# Several providers

Later: query providers in parallel, match places by name similarity and
distance (< 50 m), show each provider's rating and a combined score
weighted by count. Foursquare's terms forbid mixing its rating with
other signals (see above), so a combined score including Foursquare is
not allowed without Foursquare's written consent; Google's terms forbid
Google data on this map at all.
