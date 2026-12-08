---
type: Concept
title: Provider terms check
description: What Google, Foursquare and TomTom's current terms say about showing ratings on an OpenStreetMap map, with quoted clauses, cost for one user and the consequences for the plan. Read on 2026-12-01.
tags: [data, terms, google, foursquare, tomtom, privacy]
generated: { by: claude-code/2.1.312, at: 2026-12-01T14:00:00Z }
sources:
  - id: gmp-tos
    resource: https://cloud.google.com/maps-platform/terms
    title: Google Maps Platform Terms of Service, non-EEA billing address (page read 2026-12-01, last modified 2026-08-26)
  - id: gmp-sst
    resource: https://cloud.google.com/maps-platform/terms/maps-service-terms
    title: Google Maps Platform Service Specific Terms, non-EEA (read 2026-12-01, last modified 2026-11-24)
  - id: gmp-eea-tos
    resource: https://cloud.google.com/terms/maps-platform/eea
    title: Google Maps Platform EEA Terms of Service (read 2026-12-01, last modified 2026-08-26)
  - id: gmp-eea-sst
    resource: https://cloud.google.com/terms/maps-platform/eea/maps-service-terms
    title: Google Maps Platform EEA Service Specific Terms (read 2026-12-01, last modified 2026-10-28)
  - id: gmp-eea-uses
    resource: https://cloud.google.com/terms/maps-platform/eea-places-api-permitted-uses
    title: Places API Permitted Uses for Customers with an EEA billing address (read 2026-12-01, last modified 2025-06-04)
  - id: gmp-places-pol
    resource: https://developers.google.com/maps/documentation/places/web-service/policies
    title: Policies and attributions for Places API (New) (read 2026-12-01)
  - id: gmp-tiles-pol
    resource: https://developers.google.com/maps/documentation/tile/policies
    title: Map Tiles API Policies (read 2026-12-01)
  - id: gmp-pricing
    resource: https://developers.google.com/maps/billing-and-pricing/pricing
    title: Google Maps Platform pricing (read 2026-12-01, last updated 2026-11-17)
  - id: gmp-fields
    resource: https://developers.google.com/maps/documentation/places/web-service/data-fields
    title: Places API (New) data fields and their SKUs (read 2026-12-01)
  - id: gmp-text-search
    resource: https://developers.google.com/maps/documentation/places/web-service/text-search
    title: Text Search (New) (read 2026-12-01)
  - id: gmp-setup
    resource: https://developers.google.com/maps/documentation/places/web-service/cloud-setup
    title: Set up your Google Cloud project, Places API (New) (read 2026-12-01)
  - id: gmp-urls
    resource: https://developers.google.com/maps/documentation/urls/get-started
    title: Google Maps URLs (read 2026-12-01)
  - id: fsq-usage
    resource: https://docs.foursquare.com/fsq-developers-places/reference/usage-guidelines
    title: Foursquare Places API usage guidelines (read 2026-12-01)
  - id: fsq-eula
    resource: https://foursquare.com/legal/terms/apilicenseagreement/
    title: Foursquare Places API (Self-Service) EULA (read 2026-12-01, last updated 2024-02-29)
  - id: fsq-master
    resource: https://foursquare.com/legal/terms/developermasterterms/
    title: Foursquare Developer Master Terms of Service (read 2026-12-01, last updated 2024-02-29)
  - id: fsq-aup
    resource: https://foursquare.com/legal/terms/places-api/aup/
    title: Foursquare Platform & Acceptable Use Policy (read 2026-12-01, last updated 2024-03-12)
  - id: fsq-fields
    resource: https://docs.foursquare.com/fsq-developers-places/reference/response-fields
    title: Foursquare Places response fields (read 2026-12-01)
  - id: fsq-pricing
    resource: https://foursquare.com/pricing/
    title: Foursquare pricing (read 2026-12-01)
  - id: fsq-credit
    resource: https://docs.foursquare.com/fsq-developers-places/reference/visual-crediting-policy
    title: Foursquare Visual Crediting Policy (read 2026-12-01)
  - id: tt-fuzzy
    resource: https://developer.tomtom.com/search-api/documentation/search-service/fuzzy-search
    title: TomTom Search API, Fuzzy Search response (read 2026-12-01)
  - id: tt-places
    resource: https://developer.tomtom.com/places-search-api/documentation/product-information/introduction
    title: TomTom Places Search API introduction (read 2026-12-01)
---

Research for issue #2, read on the providers' own pages on 2026-12-01
(no summaries, no search snippets). Quotes are verbatim. Not legal
advice: where a clause can be read two ways, this page says so and the
owner decides ([question](open-questions.md)).

# Result in one table

| | Allowed? | Cost for one user | Privacy | Effort |
|---|---|---|---|---|
| Google A: rating on the place page only | **No** | n/a | n/a | n/a |
| Google B: Google mode (Map Tiles + Places) | **No** with an EEA billing address; **not clearly** otherwise | free caps are small, needs a billing account | viewport, searches and IP go to Google | large |
| Google C: "Open in Google Maps" link | **Yes** | free, no key | nothing sent to Google until the user taps | small |
| Foursquare, rating and count on an OSM map | **Yes**, with conditions below | rating and count are Premium fields: **no free calls**, $18.75 per 1000 calls | search centre and query go to Foursquare | as planned |
| TomTom | not applicable: **no rating field** | free allowance | – | – |

Recommendation: Foursquare ranks the map, Google only as variant C.
The owner agreed on 2026-12-04 (issue #48): Google only as variant C,
and Foursquare's raw rating, count and own sort without our score until
Foursquare allows it ([decision](decisions/score-hidden.md)).

# Google

A user's own key presumably makes that user the "Customer", so the
terms that apply depend on the **billing account address of the key's owner**: two
different sets of terms.[^gmp-eea-tos]

## Outside the EEA

- Maps Platform Terms 3.2.3(e): "Customer will not use the Google Maps
  Core Services with or near a non-Google Map in a Customer Application.
  For example, Customer will not (i) display or use Places content on a
  non-Google Map".[^gmp-tos]
- Service Specific Terms 15.2: "Customer must not use Google Maps Content
  from the Places API in conjunction with a non-Google map." 15.1 allows
  use "without a corresponding Google Map", but the app has an OSM map
  in the same window; on a wide window the place page sits next to it.
  Showing a Google rating on the place page is therefore not clearly
  allowed, and the "near a non-Google Map" wording blocks it in the
  split layout.[^gmp-sst]
- 3.2.3(d)(iii): the customer must not "use the Google Maps Core Services
  in a listings or directory service". A ranked list of places is
  arguably that, also on a Google map.[^gmp-tos]
- Google's Places policy: "Places API results displayed on a map must be
  shown on a Google Map".[^gmp-places-pol]

## Billing address in the EEA (a user in Germany)

- Service Specific Terms, definition: "'With any Map' means to (1)
  display Google Maps Content on, next to, or in a manner that is
  visually associated with any map, including a Google Map; or (2) link
  Google Maps Content to any map or link any map to Google Maps Content,
  unless the specific map being linked to is the source of the applicable
  Google Maps Content". 15.1: "Other than latitude,
  longitude, and place_id, Customer must not use Google Maps Content from
  the Places API With any Map."[^gmp-eea-sst] So a rating may not be on
  a Google map either: variant B is not possible.
- 15.2 limits Places content to the "Permitted Uses". The list covers
  address autocompletion, a business's own stores, sales teams, notes
  and reminders in productivity apps, real estate context, financial
  transactions, games, social posts and smart-home routines. Ranking or
  rating places for a user is not on it.[^gmp-eea-uses]

## The three variants

**A. Place page only: not allowed.** Outside the EEA by 15.2 and
3.2.3(e); in the EEA by the Permitted Uses. Matching a place needs Text
Search; its "IDs Only" SKU is unlimited, the rating needs Place Details
Enterprise.[^gmp-pricing] Cost would be 1,000 free calls a month, then
$20 per 1000, but the question does not arise.

**B. Google mode: not allowed in the EEA, not clearly elsewhere.**
Google's own policy allows a third-party renderer for 2D tiles ("When
you use the Map Tiles API to display Google Maps using a third-party
renderer, you must not overlap or obscure the Google logo"), requires
the Google Maps logo (16 to 19 dp high), the `copyright` string from the
viewport response and a session token, and forbids pre-fetching, caching and
offline use.[^gmp-tiles-pol] The
`rating` and `userRatingCount` fields are Text Search / Nearby Search
**Enterprise** SKU (1,000 free calls a month, then $35 per 1000); 2D tiles
have 100,000 free requests a month, then $0.60 per 1000. Text Search
returns "a maximum of 60 results across all pages", so a large area
cannot be ranked completely; Nearby Search returns 1 to 20 per
call.[^gmp-fields][^gmp-text-search] Every project needs billing ("a
Google Cloud project with billing enabled"), so a user needs a Google
Cloud billing account with a payment method.[^gmp-setup] Privacy: the viewport, the
searches, the IP address and the key go to Google; the terms also
require the app's terms to say it "includes Google Maps features and
content" and link Google's terms and privacy policy. The README's "no
tracking" would have to say so. Effort: a libshumate tile source with
session tokens and attribution, a second provider that returns Google
pins, and the legal wording; large. Even outside the EEA the
"listings or directory service" clause stays open.

**C. Link out: allowed.** "You don't need a Google API key to use Maps
URLs."[^gmp-urls] The button is built from our own data (name and
coordinates, no Google ID), so no Google Maps Content is used and the
"With any Map" rule does not apply. Free, no key, nothing sent to Google
until the user taps, small effort.

# Foursquare

The M1 condition of the [provider decision](decisions/m1-rating-provider.md)
asked: may rating and count be shown on an OSM map, and does the free
allowance cover one person? Answer: **showing them is allowed, but the
free allowance does not cover them, and three clauses limit the plan.**

## Allowed

Nothing in the usage guidelines, the self-service EULA, the Master
Terms or the Acceptable Use Policy limits the map under the data. The
EULA grants a licence "to (c) use, reproduce, distribute, transmit,
display and perform Places Data as part of Your Service". Conditions:
"branded attribution (i.e., 'Powered by Foursquare') on any page or
screen within Your Service where Places Data may appear" (EULA 2.2) and,
for a list, visual credit; a link to the venue page with the `ref`
parameter when basic data is shown.[^fsq-eula][^fsq-credit]

## Cost for one user

`rating` and `stats` (with `total_ratings`) are listed under **Places
Premium**.[^fsq-fields] Pricing: "Search, Details, Place Match &
Geotagging Candidates are Premium endpoints when requested with premium
tier fields", **$18.75 CPM for 0 to 100,000
calls**. The free calls ("up to 10,000 free calls on Pro endpoints";
the table says the first 500) apply to Pro fields only.[^fsq-pricing] So
the earlier note "10 000 calls a month free" in this bundle was wrong for
ratings. One search per map move is one call: 300 searches a month cost
about $5.60. Search returns up to 50 places per call and can sort by
`RATING`.

## Clauses that limit the plan

1. **No mixing of signals.** Master Terms 7.5.7: "where applicable,
   co-mingle any ranking and/or signal information obtained from the
   Foursquare Service with your own and/or third party signal
   information". 7.5.5: "modify or adapt the Foursquare Service or any
   underlying data, merge any portion of the Foursquare Service into
   another program, or create derivative works". AUP IV: "Combine,
   blend, or commingle datasets with, or make any modifications,
   adaptations, additions or alterations to, the Foursquare
   Services".[^fsq-master][^fsq-aup] Hits: the combined score over
   several providers (#39, #38), OSM details merged into a place (#43)
   and, arguably, our corrected score (#6, #31), which turns Foursquare's
   rating and count into a new number. Showing the raw rating and count,
   filtering by them and Foursquare's own `sort=RATING` is plainly
   allowed.
2. **No caching.** Usage guidelines: only `fsq_place_id` and photo IDs
   may be kept; for all other attributes "Pay as You Go & Sandbox
   Customers: no caching permitted" (enterprise: 24 hours on the device).
   Offline results (#44) are not possible with Foursquare data.[^fsq-usage]
3. **Internal-only scores.** EULA 2.3: attributes "not publicly available
   to users of the Foursquare City Guide mobile app ... (e.g.,
   'Calculated Scores' attributes and various other reliability
   metrics)" may only be used "on an internal basis". `veracity_rating` is such a metric; this
   check could not confirm whether `rating` and `total_ratings` are shown
   in City Guide (no key, no app).[^fsq-eula]

Also: AUP I forbids integrating Foursquare "with any other material
and/or services that may subject the Foursquare Services to any
'share-alike' concepts ... (including ODBL ...)". OSM data is ODbL.
Tiles drawn from it on screen are a produced work, so the map under the
pins is low risk; merging OSM records into Foursquare places (#43) is
the risk.[^fsq-aup] Privacy: each search sends the map centre, a radius
and the key to Foursquare.

Coverage in Germany could not be spot-checked: that needs a key (issue
#26).

# TomTom

No rating or count exists. The Search API `poi` object has `name`,
`phone`, `brands`, `url`, `categories`, `classifications`, `openingHours`
and `timeZone`; the newer Places Search API (Suggest, Discover, Details)
documents none either.[^tt-fuzzy][^tt-places] TomTom is useful only for
places and opening hours, not for ranking. Its terms were not read
further.

[^gmp-tos]: Google Maps Platform Terms of Service, non-EEA (read 2026-12-01).
[^gmp-sst]: Google Maps Platform Service Specific Terms, non-EEA, sections 15 and 16 (read 2026-12-01).
[^gmp-eea-tos]: Google Maps Platform EEA Terms of Service: applies to "Customers who have a billing account address in the European Economic Area" (read 2026-12-01).
[^gmp-eea-sst]: Google Maps Platform EEA Service Specific Terms, part B and section 15 (read 2026-12-01).
[^gmp-eea-uses]: Places API Permitted Uses, EEA (read 2026-12-01).
[^gmp-places-pol]: Policies and attributions for Places API (read 2026-12-01).
[^gmp-tiles-pol]: Map Tiles API Policies (read 2026-12-01).
[^gmp-pricing]: Google Maps Platform pricing, last updated 2026-11-17 (read 2026-12-01).
[^gmp-fields]: Places API data fields and their SKUs (read 2026-12-01).
[^gmp-text-search]: Text Search (New), response (read 2026-12-01).
[^gmp-setup]: Places API (New), set up your Google Cloud project, prerequisites (read 2026-12-01).
[^gmp-urls]: Google Maps URLs, "Get started" (read 2026-12-01).
[^fsq-usage]: Foursquare usage guidelines, "Data Retention" (read 2026-12-01).
[^fsq-eula]: Foursquare Places API (Self-Service) EULA, sections 1, 2.2, 2.3 (read 2026-12-01).
[^fsq-master]: Foursquare Developer Master Terms, sections 7.2 and 7.5 (read 2026-12-01).
[^fsq-aup]: Foursquare Platform & Acceptable Use Policy, sections I and IV (read 2026-12-01).
[^fsq-fields]: Foursquare Places response fields (read 2026-12-01).
[^fsq-pricing]: Foursquare pricing page, Places API (read 2026-12-01).
[^fsq-credit]: Foursquare Visual Crediting Policy (read 2026-12-01).
[^tt-fuzzy]: TomTom Fuzzy Search, `poi` object (read 2026-12-01).
[^tt-places]: TomTom Places Search API introduction (read 2026-12-01).
