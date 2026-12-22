---
type: Concept
title: Product
description: What Good Places (Taberna) does, for whom, and what it deliberately leaves out.
tags: [product, scope]
generated: { by: claude-code/2.1.330, at: 2026-11-30T23:00:00Z }
---

# Problem

The owner uses Google Maps to find good restaurants and shops but wants
no Google app, and uses a Linux phone (Phosh). Sites like "Wer kennt den
Besten" aggregate ratings but have a poor map. Native Linux map apps
(GNOME Maps, OsmAnd, Organic Maps/CoMaps, Pure Maps) use OpenStreetMap,
which has no ratings.

# What the app does

1. Shows an OpenStreetMap map at the user's location (or a searched
   place).
2. Searches the visible area for places of a chosen kind (restaurant,
   café, bar, bakery, shop, …) at a rating provider.
3. Filters the results:
   - minimum rating (e.g. ≥ 4.3),
   - minimum number of ratings (e.g. ≥ 50),
   - open now (where the provider has opening hours),
   - category and price level (where the provider has them).
4. Sorts by a **corrected score** ([rating maths](rating.md)) so that a
   place with few perfect ratings does not beat a place many people
   rated highly. Until Foursquare allows a score computed from its
   rating, the app sorts by Foursquare's own order instead and shows no
   score ([decision](decisions/score-hidden.md)). Once a provider gives
   the distribution of stars and its terms allow it, also by a score
   without the 1★ and 5★ extremes
   ([decision](decisions/no-tripadvisor.md)).
5. Shows results as pins on the map and as a list below it; a place
   page shows name, scores (once shown), raw rating and count, address, hours,
   distance and a link to the provider's page, to directions in
   another app (`geo:` URI) and to the place in Google Maps.
6. Keeps favourites and the last filter settings locally.
7. Adds opening hours, website and wheelchair access from OpenStreetMap
   to a place page when the provider lacks them
   ([data sources](data-sources.md#place-details-overpass)).

# Later (not in the first release)

- Several providers at once, matched to one place, with a combined
  score ([data sources](data-sources.md#several-providers)).

# Not in scope

- Own reviews or accounts; the app only reads.
- Scraping websites or apps of any provider, also not to get the star
  distribution.
- Navigation; the app hands over to a navigation app via `geo:`.
- Contacting Google services other than through an official API the
  owner chose and holds a key for.
