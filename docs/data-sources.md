---
type: Concept
title: Data sources
description: Rating providers compared by data, cost and terms; what each lets the app show on an OpenStreetMap map. Prices and terms must be re-checked before implementing.
tags: [data, api, terms, ratings]
generated: { by: claude-code/2.1.330, at: 2026-11-30T20:00:00Z }
sources:
  - id: gmp-terms
    resource: https://cloud.google.com/maps-platform/terms/maps-service-terms
    title: Google Maps Platform Service Specific Terms (search result read 2026-11-27)
  - id: fsq-fields
    resource: https://docs.foursquare.com/fsq-developers-places/reference/response-fields
    title: Foursquare Places API, response fields (search result read 2026-11-27)
  - id: fsq-pricing
    resource: https://foursquare.com/pricing/
    title: Foursquare pricing (search result read 2026-11-27)
  - id: yelp-tc
    resource: https://techcrunch.com/2024/08/02/yelps-lack-of-transparency-around-api-charges-angers-developers
    title: TechCrunch, Yelp ends free API access (2024-08-02)
---

The map is OpenStreetMap; ratings must come from elsewhere. Only
official APIs with the user's own key; no scraping
([AGENTS.md](../AGENTS.md)). Every figure below comes from a web search
on 2026-11-27 and must be checked on the provider's own page before
implementation.

# Comparison

| Provider | Rating | Count | Histogram | Cost for one user | Use on an OSM map |
|---|---|---|---|---|---|
| Google Places API (New) | 1–5 | yes | no | free monthly allowance, then paid | **unclear**: several Google services forbid their content "with a non-Google map"; the Places section was not confirmed[^gmp-terms] |
| Foursquare Places API | 0–10, "Premium" field[^fsq-fields] | yes (stats, Premium) | no | first 10 000 calls a month free; Premium fields may be billed higher[^fsq-pricing] | allowed with attribution (to confirm) |
| Yelp Fusion API | 1–5 | yes | no | free access ended 2024; paid plans or trial[^yelp-tc] | to confirm |
| Tripadvisor Content API | 1–5 | yes | partly (rating counts by star) | free allowance after sign-up (to confirm) | to confirm; strict display rules |
| OpenStreetMap / Overpass | none | – | – | free | yes |

# Decision for M1

The owner chose **Foursquare Places API** on 2026-11-30 (issue #3,
[decision](decisions/m1-rating-provider.md)). Conditions: issue #2 must
first confirm from Foursquare's own current terms and pricing pages that
rating and count may be shown on an OpenStreetMap map and that the free
allowance covers one person; if it finds a clause against this, ask the
owner for the next-best option instead of switching. The provider stays
behind the small interface of issue #13, and development runs against
recorded responses only. The reasoning:

**Foursquare** as the first provider: free allowance large enough for
one person, ratings and counts, no rule found against an OSM map. Its
coverage in Germany is weaker than Google's; check on a few known
streets before committing. **Tripadvisor** is the only candidate that
may give a star distribution, which the trimmed score needs; check its
terms second. **Google** only if its terms allow an OSM map; otherwise
the app would have to show Google's map, which defeats the purpose.

# Rules for any provider

- Key entered in preferences, stored in the keyring, never in the
  repository or logs.
- Cache only what the terms allow (often only the place id); results
  live in memory for the session.
- Attribution and a link to the provider's place page on every list
  row and place page.
- One provider = one module implementing the same small interface
  ([architecture](architecture.md)).

# Several providers

Later: query providers in parallel, match places by name similarity and
distance (< 50 m), show each provider's rating and a combined score
weighted by count. Terms may forbid mixing data of two providers on one
screen; check per provider first.
