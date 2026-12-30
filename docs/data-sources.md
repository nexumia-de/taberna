---
type: Concept
title: Data sources
description: Rating providers compared by data, cost and terms; what each lets the app show on an OpenStreetMap map; the Nominatim place search and its usage policy (read 2026-12-22); the Overpass lookup of place details and its usage policy (read 2026-12-30); the hosts the app talks to. Google, Foursquare and TomTom were checked on 2026-12-01 (provider terms check), Tripadvisor Terra on 2026-12-03 (below); Yelp is not yet.
tags: [data, api, terms, ratings]
generated: { by: claude-code/2.1.330, at: 2026-12-17T12:00:00Z }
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
  - id: ta-legacy
    resource: https://tripadvisor-content-api.readme.io/reference/overview
    title: Tripadvisor legacy Content API, overview (read 2026-12-03)
  - id: ta-terra
    resource: https://docs.terra.tripadvisor.com/docs/overview
    title: Tripadvisor Terra, About the Terra Platform (read 2026-12-03, updated 2026-09-07)
  - id: ta-faq
    resource: https://docs.terra.tripadvisor.com/docs/faq
    title: Terra, Legacy Content API Migration (read 2026-12-03, updated 2026-06-18)
  - id: ta-terms
    resource: https://docs.terra.tripadvisor.com/docs/api-master-terms
    title: Terra, API Master Terms and Conditions, for the Discover package (read 2026-12-03, updated 2026-06-16)
  - id: ta-caching
    resource: https://docs.terra.tripadvisor.com/docs/caching-policy
    title: Terra, Caching Policy (read 2026-12-03, updated 2026-04-30)
  - id: ta-linking
    resource: https://docs.terra.tripadvisor.com/docs/linking-policy
    title: Terra, Linking Policy (read 2026-12-03, updated 2026-02-18)
  - id: ta-display
    resource: https://docs.terra.tripadvisor.com/docs/display-requirements
    title: Terra, Brand Guidelines and Resources (read 2026-12-03, updated 2026-11-02)
  - id: ta-pricing
    resource: https://docs.terra.tripadvisor.com/docs/usage-based-pricing
    title: Terra, Discover Usage-based Pricing (read 2026-12-03, updated 2026-06-16)
  - id: ta-limits
    resource: https://docs.terra.tripadvisor.com/docs/rate-limits
    title: Terra, API Access and Rate Limits (read 2026-12-03, updated 2026-09-18)
  - id: ta-nearby
    resource: https://docs.terra.tripadvisor.com/reference/locationsnearbyget
    title: Terra, Search Nearby Locations (read 2026-12-03, updated 2026-09-28)
  - id: ta-catalog-nearby
    resource: https://docs.terra.tripadvisor.com/reference/cataloglocationsnearbyget
    title: Terra, Search Nearby Locations Catalog (read 2026-12-03, updated 2026-09-28)
  - id: ta-location
    resource: https://docs.terra.tripadvisor.com/reference/locationget
    title: Terra, Location Details (read 2026-12-03, updated 2026-09-28)
  - id: ta-allowlist
    resource: https://docs.terra.tripadvisor.com/docs/guide-for-managing-allowed-locations
    title: Terra, How to Manage your Allowlist (read 2026-12-03, updated 2026-11-03)
  - id: gmp-places-policies
    resource: https://developers.google.com/maps/documentation/places/web-service/policies
    title: Google Places API (New), Policies and attributions, "Exceptions from caching restrictions" (read 2026-12-22)
  - id: nominatim-policy
    resource: https://operations.osmfoundation.org/policies/nominatim/
    title: OSMF, Nominatim Usage Policy (aka Geocoding Policy) (read 2026-12-22)
  - id: overpass-commons
    resource: https://dev.overpass-api.de/overpass-doc/en/preface/commons.html
    title: Overpass API User's Manual, Commons (read 2026-12-30)
  - id: overpass-wiki
    resource: https://wiki.openstreetmap.org/wiki/Overpass_API
    title: OpenStreetMap Wiki, Overpass API, public instances (read 2026-12-30, revision 3137810)
---

The map is OpenStreetMap; ratings must come from elsewhere. Only
official APIs with the user's own key; no scraping
([AGENTS.md](../AGENTS.md)). Google, Foursquare and TomTom were checked on
their own pages on 2026-12-01, with quoted clauses, dates and links, in
[provider terms](provider-terms.md); Tripadvisor on 2026-12-03 in
[Tripadvisor Terra](#tripadvisor-terra-checked-on-2026-12-03). The
figures for Yelp come from a web search on 2026-11-27 and must be
checked on the provider's own page before implementation.

# Comparison

| Provider | Rating | Count | Histogram | Cost for one user | Use on an OSM map |
|---|---|---|---|---|---|
| Google Places API (New) | 1–5 | yes | no | 1 000 free calls a month for rating and count (Enterprise SKU), then $20 to $35 per 1000; billing account required | **no**: "Customer must not use Google Maps Content from the Places API in conjunction with a non-Google map" (outside the EEA); with an EEA billing address rating display is not a permitted use at all[^gmp-terms] |
| Foursquare Places API | 0–10, Premium field[^fsq-fields] | yes (`stats.total_ratings`, Premium) | no | rating and count are Premium: $18.75 per 1000 calls, no free calls[^fsq-pricing] | allowed with "Powered by Foursquare"; no mixing with other signals, no caching ([terms](provider-terms.md)) |
| TomTom Search / Places Search | none | none | no | free allowance | not applicable: no rating data |
| Yelp Fusion API | 1–5 | yes | no | free access ended 2024; paid plans or trial[^yelp-tc] | to confirm |
| Tripadvisor Terra (the legacy Content API is deprecated) | 1–5 | yes (`traveler_ratings.overall.count`) | yes, count per star (`traveler_ratings.breakdowns`), restaurants, attractions and hotels; whether the Discover package returns it is to confirm | first 1,000 billable entities of the account free once, then $0.015 each; payment method needed (to confirm) | **no for the planned use**: re-sorting by our own score and other uses are forbidden, no caching ([check](#tripadvisor-terra-checked-on-2026-12-03)) |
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
and offline results. The owner decided on 2026-12-04 (issue #48):
Google only as a link, Foursquare's raw rating, count and own sort, and
the score hidden until Foursquare allows it in writing
([decision](decisions/score-hidden.md)). The earlier decision:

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
gives a star distribution, which the trimmed score needs; its terms were
checked on 2026-12-03 and forbid the planned use (see below). **Google** only if its terms allow an OSM map; otherwise
the app would have to show Google's map, which defeats the purpose.

# Tripadvisor Terra (checked on 2026-12-03)

Issue #28, read on Tripadvisor's own pages on 2026-12-03 (no summaries,
no search snippets); quotes are verbatim, `updatedAt` is the date in
the page's front matter. Not legal advice. **Result: the planned use is
not allowed. Per-star counts exist, but Tripadvisor's terms forbid
re-sorting by our own score and a score computed from its data, and
allow no caching. The owner decided on 2026-12-04: no Tripadvisor for
now ([issue #58](https://github.com/nexumia-de/taberna/issues/58#issuecomment-7421865400)).**

## What the "Content API" is now

The API this bundle called "Tripadvisor Content API" is dead: "This API
is deprecated. The legacy Tripadvisor Content API is no longer being
updated. Please migrate to Terra, our new and actively maintained API
platform."[^ta-legacy] "The legacy Content API will be sunset and API
keys deprecated on **August 31, 2026**" (three months before this
check), and "your existing Content API
account and key will not be associated with the new one".[^ta-faq] The
replacement is **Terra**, "Tripadvisor's comprehensive content delivery
platform for partners", sold in tiered packages; the self-service entry
package is **Discover**.[^ta-terra] The Master Terms below "are
applicable for partners who leverage our Discover tiered package. All other
customers should refer to their individually agreed terms with
Tripadvisor."[^ta-terms] Sign-up is at tripadvisor.com/developers, which
answered HTTP 403 to every automated request, so the sign-up form
(who may register, whether a payment method is needed, what the
"Customer Application" entry must say) could not be read.

## Does an endpoint return the count per star, and for which kinds?

Yes, on the full Location endpoints. `traveler_ratings` "carries
`overall` alongside three sibling arrays: `subratings`, `breakdowns` and
`language_counts`"; `breakdowns` is the "Distribution of reviews across
each rating value (e.g. how many reviews rated the Location 5, 4, 3)",
each entry with `rating` (integer) and `count`; `overall` has `rating`
and `count` ("Total number of reviews contributing to this
rating").[^ta-location] Kinds: "A Location is an accommodation, a
restaurant or an attraction"; the nearby filter `category` takes
`RESTAURANT`, `ATTRACTION` or `HOTEL`.[^ta-location][^ta-nearby] **There
is no shop kind**; whether a shop appears as an attraction was not
checkable without a key. The catalog endpoints return "only the lightweight
catalog projection of a Location": `overall_rating` with its count, no
star counts.[^ta-catalog-nearby] No page says which fields each package
returns: Discover "gets you our most common, factual Location content,
and a limited number of UGC (User Generated Content) such as Reviews and
Photos".[^ta-terra] Whether a Discover key gets `breakdowns` must be
confirmed with the first real call.

## Map, list, attribution, logo, links

No clause forbids an OpenStreetMap map under the data, and the terms
license display: "solely to (a) enable the display of the Licensed
Content through the Customer Application to End Users" (3.1.1).
Conditions: "include a Mark (as specified by Tripadvisor) and link back
to the relevant Tripadvisor Site (as specified by Tripadvisor) pursuant
to the requirements of the Linking Policy in connection with all
displays of the Licensed Content" (3.4.2(a)); "display all Licensed
Content returned in the applicable Service application programming
interface(s) response as-is" (3.4.2(e)); "not display the Licensed
Content or Marks next to other content or marks without clearly
demarcating the Licensed Content and Marks from other content and marks
(e.g. labeling such other content with its respective brand marks)"
(3.4.2(h)); "not display the Licensed Content in a manner that would
imply that the Licensed Content is Customer's or a third party's
content" (3.4.2(g)); and make all displays "non-indexable by search
engines" (3.4.3(c)).[^ta-terms] The Linking Policy: "Property name
linking to the Tripadvisor property page" and "Property review count
linking to Tripadvisor".[^ta-linking] Logo rules are only referenced:
"follow all guidelines in our Logo & Guidelines page as well as our
Brand Guidelines for Partners".[^ta-display] Both pages are rendered
by script (the asset library answered with an empty shell), so the
logo size, colour and bubble rules could not be read and must be read
by hand before the client is built.

## Our own score next to Tripadvisor's, and re-sorting

**Forbidden for sorting, doubtful for showing.**

- 3.4.2(d): the customer shall "not modify or alter any display, sort or
  ranking order". Tripadvisor's own order is `rating,desc` (the default
  of the nearby endpoints).[^ta-terms][^ta-nearby] Sorting by a
  Bayesian or trimmed score is a different order.
- 3.4.2(f): "not combine any Licensed Content with any other content
  (e.g. aggregating Tripadvisor ratings or reviews with other ratings or
  reviews to create a new aggregated rating or review system)". A
  Bayesian score uses the Tripadvisor counts of *other* places for its
  prior (`C` and `m`, [rating maths](rating.md)); that is Tripadvisor
  content only, so (f) is not clearly hit.
- 3.4.4(a): the customer shall not "modify, edit, shorten, add to,
  transform, adapt, create derivative works of, reproduce, distribute or
  copy the TA Materials". A corrected score computed from the star
  counts is arguably a derivative work; the terms do not say.
- 3.4.2(e) and (j): content "as-is", and no display "in any way which may
  be misleading or confusing"; a second number beside the official
  rating invites that reading.[^ta-terms]
- Allowed: filtering by a user's own request: the customer "may not
  selectively display reviews, rankings, ratings, or any other
  indication of the quality of an Active Property unless explicitly
  requested by an End User", so a minimum-rating or minimum-count
  filter that the user sets is fine. The API's own `min_rating` and
  `sort` (`rating,desc` or `distance,asc`) are fine.[^ta-terms]

## What may be stored

"Except as explicitly provided in your contract with Tripadvisor,
caching, copying, downloading, storing or indexing content is not
permitted for any content, except that the Location ID attribute can be
cached solely to improve the speed of your application."[^ta-caching]
So only the Location ID: no ratings, counts or names on disk, and no
offline results (#44). On termination the customer must "destroy, delete
and/or return any copies of the Licensed Content" (7.3.1).[^ta-terms]

## Same screen as Foursquare (M3)

**Forbidden.** 3.4.5: "During the Agreement Term, Customer will not
license, collect or display content similar to the Licensed Content,
including without limitation displaying or using the TA Materials on the
Customer Application alongside or in conjunction with other
user-generated content."[^ta-terms] Foursquare's rating is
user-generated content, so a screen with both, and the combined score
of M3 (#37 to #40), are out; 3.4.2(f) says the same about aggregating
ratings. Foursquare's own terms forbid the same mix from its side
([provider terms](provider-terms.md)). One provider per screen: switching
between them in preferences would be allowed by these clauses.

## Cost for one person with their own key

- Free: "the **first 1,000 billable entities for your account are
  free**"; it is "granted once per account lifetime and does not repeat
  monthly". After that $0.015 per entity (tier 1), down to $0.009 above
  5,000 entities in a month. The old 5,000-call free tier ended with the
  legacy API.[^ta-pricing][^ta-faq]
- Unit: "each location ID returned in a successful response counts as
  one billable entity", for nearby and search calls too, so a call with
  20 results costs 20 entities ($0.30), a full area of 60 results
  $0.90.[^ta-pricing]
- Area search exists: `GET /locations/nearby` takes a bounding box or a
  centre with a radius of at most 8 km, `size` at most 20, and the
  offset "must not exceed 40", so "a single center point returns at most
  60 Locations" (a bounding box too); sorting by distance is
  for radius searches only. The catalog variant has no offset limit but
  returns no star counts.[^ta-nearby][^ta-catalog-nearby]
- Rate: "1 request per second", burst 5, for the search and nearby
  endpoints; the package allows 10,000 calls a day.[^ta-limits]
- **Allowlist**: the full endpoints return only IDs on the key's
  allowlist ("A Location you are not licensed to access returns `404`").
  The documented workflow is "search the catalog → find Location IDs →
  add them to your allowlist → retrieve full content".[^ta-location][^ta-allowlist]
  A first look at a new area therefore costs about two entities per
  place (catalog, then full), roughly $0.03 per place, and an empty
  `data` array "in a dense area usually indicates the allowlist". Whether
  the Discover package may call the allowlist endpoint is not stated; it
  would have to be tried with a key.

## Coverage

Not checked: the reference pages show examples for Paris only (latitude
48.8566) and no response bodies, and no page names a German town. A
spot check of five places needs a key; none exists yet (#26).

## Consequences

- The trimmed score cannot be shown or used for sorting under these
  terms. The owner's answer on 2026-12-04
  ([issue #58](https://github.com/nexumia-de/taberna/issues/58#issuecomment-7421865400)):
  no Tripadvisor for now; the trimmed score (#31, #32) stays out until a
  provider allows it, #29 (the client) and #30 are closed, and work
  continues with the Bayesian score on Foursquare
  ([decision](decisions/no-tripadvisor.md)).
- Any Tripadvisor work needs a Terra account and key; the earlier plan
  of a "Content API" key with a free allowance is obsolete.

[^ta-legacy]: Tripadvisor legacy Content API, overview (read 2026-12-03).
[^ta-terra]: Terra, About the Terra Platform, "What Do I Get Access To?" (read 2026-12-03).
[^ta-faq]: Terra, Legacy Content API Migration, "When do I need to migrate by?", "Pricing", "Accounts, contracts & compliance" (read 2026-12-03).
[^ta-terms]: Terra, API Master Terms and Conditions, sections 3, 7.3.1 and the callout (read 2026-12-03).
[^ta-caching]: Terra, Caching Policy (read 2026-12-03).
[^ta-linking]: Terra, Linking Policy (read 2026-12-03).
[^ta-display]: Terra, Brand Guidelines and Resources (read 2026-12-03).
[^ta-pricing]: Terra, Discover Usage-based Pricing (read 2026-12-03).
[^ta-limits]: Terra, API Access and Rate Limits (read 2026-12-03).
[^ta-nearby]: Terra, Search Nearby Locations, "Search parameters" and "Limits" (read 2026-12-03).
[^ta-catalog-nearby]: Terra, Search Nearby Locations Catalog (read 2026-12-03).
[^ta-location]: Terra, Location Details, "Ratings", `TravelerRatings` and `Breakdown` schemas (read 2026-12-03).
[^ta-allowlist]: Terra, How to Manage your Allowlist (read 2026-12-03).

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

# Place search (Nominatim)

**Search Places** (issue #22) finds a town, street or landmark by name
with Nominatim, OpenStreetMap's geocoder, at
`https://nominatim.openstreetmap.org/search` (`format=jsonv2`, at most
10 results, the visible map area as `viewbox` so that nearby places come
first, the locale as `accept-language`). The `viewbox` is rounded
outwards to 0.01°: Nominatim answers HTTP 400 when two of its sides are
equal, which plain rounding gave at street level (checked live on
2026-12-22). It needs no key and no account.
Chosen because the map is OpenStreetMap already, so the results match
the map and the attribution is the same; the commercial geocoders need a
key and an account. Its usage policy, read on its own page on
2026-12-22[^nominatim-policy], and what the app does:

| Policy | The app |
|---|---|
| "No heavy uses (an absolute maximum of 1 request per second)" | `Geocoder` sends one request at a time and waits until a second has passed since the last one |
| "Provide a valid HTTP Referer or User-Agent identifying the application" | `taberna.USER_AGENT` through `taberna/fetch.py` |
| "Clearly display attribution as suitable for your medium"; data under the ODbL | "© OpenStreetMap contributors" with a link to the copyright page under the result list |
| "Auto-complete search … you must not implement such a service on the client side using the API" | a search runs only on Enter, never while typing |
| "Apps must make sure that they can switch the service at our request at any time … without requiring a software update" | the server is a setting (Preferences, **Place Search**, `place_search_server`); `TABERNA_GEOCODER_URL` replaces it for tests and screenshots |
| "If at all possible, set up a proxy and also enable caching of requests"; "Clients sending repeatedly the same query may be classified as faulty" | the last 50 answers stay in memory for the session, so the same search does not ask again; the firm runs no proxy |
| Use "directly triggered by the end-user … is ok, provided that your number of users is moderate"; "periodic requests from apps are considered bulk geocoding" | only the user's own searches, nothing periodic or in the background |
| "Please do not submit personal data" | only the typed text, the visible area and the language are sent |

Policy text on LLMs: "Use of the public API is only permitted where the
application developer has made a deliberate, informed decision to use
it and is directly responsible for complying with this policy." The
firm decided this for the app on issue #22 and keeps the table above.
If the app ever has many users, the policy asks for an own Nominatim or
a commercial provider; the server setting makes that a change of
address.

# Place details (Overpass)

Issue #43. When a place page opens and the provider gave no opening
hours, no website or no wheelchair access, the app asks the Overpass API
at `https://overpass.private.coffee/api/interpreter` for named objects within
50 m of the place (`places/overpass.py`):

```
[out:json][timeout:10];nwr(around:50,<lat>,<lon>)["name"][~"^(amenity|shop|craft)$"~"."];out center;
```

- **Choice of the object**: the rules of [matching](#matching-the-same-place),
  with OpenStreetMap as one more source. Only shops, crafts and places to
  eat or drink count (`AMENITIES`, not `shop=vacant`): a car park, bus
  stop or square often carries the restaurant's name too. The object's
  kind must fit the place's category (`_is_kind()`: places to eat or drink
  and food shops, or shops), or "Adler Apotheke" would give its hours to
  "Restaurant Adler" next door; the same normalised name wins over a
  nearer one that is only similar. No match, nothing shown.
- **Values**: `opening_hours` in words (`places/opening_hours.py`), as
  written in OpenStreetMap when it is not one of the simple forms;
  `website`, else `contact:website`, only as `http` or `https`;
  `wheelchair` `yes`, `limited` or `no` as Accessible, Partly accessible or
  Not accessible. A value the provider gave is never replaced or repeated.
- **Licence**: the data is under the ODbL. The values stand apart in the
  group **From OpenStreetMap**, with "© OpenStreetMap contributors, ODbL",
  the link to the copyright page and a link to the object on
  openstreetmap.org. Nothing is stored on disk.
- **Privacy**: the request holds the place's position, no name, rating or
  own location. The switch **Details From OpenStreetMap** in the
  Preferences (on by default) names the server, links to its operator and
  turns it off.

**The server** is Private.coffee's
([decision](decisions/osm-details-server.md), issue #130). Its operators
say in the wiki's list of public instances, read on 2026-12-30:

> Feel free to use our service in any project, there is no rate limit in
> place. Please notify us in advance if you intend to use our service in a
> large scale project.[^overpass-wiki]

Its own pages (`overpass.private.coffee`, `private.coffee`) could not be
opened in the cloud environment. A web search result of 2026-12-30 gives
them as: no personal data in requests, a user agent with project name and
contact, notice before more than ten requests a second, logs with
shortened IP addresses. Not quoted, because the pages were not read (#132).

| Rule | The app |
|---|---|
| Notice before large scale use | one small query per opened page, never for a list, none when no value is missing; one at a time and a second apart; the last 50 answers stay in memory for the session. If the app ever has many users, the firm has to notify the operators |
| User agent with project and contact (search result) | `taberna.USER_AGENT` through `taberna/fetch.py`: app, version and repository |
| No personal data in requests (search result) | only the place's position |
| Refusals | no request for the next minute after HTTP 403, 406, 429 or 504 (this project's choice) |

**Not `overpass-api.de`**, the server v0.3.0 asked. Its operators do not
want apps like this one (#111):

> This server is for use by the OSM community only. You may use it for
> one-off manual queries and for running regular scripts to help with QA
> of OpenStreetMap. […] Usage in websites and apps that only use
> OpenStreetMap data (as opposed to editing/maintaining OSM data) is
> strongly discouraged. Be aware that response times of the server are
> very long and do not allow direct user interaction.[^overpass-wiki]

The manual, written by the developers of that server, names as
"problematic behaviour": "Setting up an app for more than just OSM
mappers and relying on the public instances as
backend."[^overpass-commons]

A failure shows nothing; the log gets the status only, never the place.
The sample providers answer from `places/fake-overpass.json` (invented
objects in the format of a real answer), so nobody asks OpenStreetMap
about places that do not exist. `TABERNA_OVERPASS_URL` replaces the
server for tests.

**Not checked: a live server.** The cloud environment blocks
`overpass.private.coffee` (2026-12-30), and connections to
`overpass-api.de` were cut before TLS was set up. So the form of a real
answer and its time are open (#132). Both run the same software (Overpass
API 0.7.62, says the wiki), so the query is the same.

[^overpass-commons]: Overpass API User's Manual, Commons (read 2026-12-30).
[^overpass-wiki]: OpenStreetMap Wiki, Overpass API, public instances (read 2026-12-30, revision 3137810).

# Hosts

What the app talks to, and what a development environment needs to
allow to check it live:

| Host | For |
|---|---|
| `tile.openstreetmap.org` | map tiles |
| `nominatim.openstreetmap.org` | **Search Places**, on Enter only; replaceable in the Preferences |
| `overpass.private.coffee` | place details, unless switched off |
| `places.googleapis.com` | Google, when switched on |
| `api.github.com` | Report a Problem, only when the user sends a report |

To read the policies: `private.coffee`, `dev.overpass-api.de`,
`wiki.openstreetmap.org` and `operations.osmfoundation.org`. On 2026-12-30
the cloud environment allowed the second and the third;
`overpass.private.coffee` was [blocked](#place-details-overpass).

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

# Favourites

Issue #35. A favourite keeps only the provider's id, the provider's
place id and the time it was added, plus the place fields the
provider's terms allow to keep (`Provider.favourite_fields`); the rest
is fetched again when the favourites are shown (#36): from the last
search, else with `Provider.details` (Google: Place Details (New),
`GET places/<id>` with the same fields as the search, Place Details
Enterprise SKU, 1,000 free calls a month,[^gmp-pricing-details] counted
apart from the searches). Fetched details stay in memory for the run,
like search results.

| Provider | Kept besides the ids | Why |
|---|---|---|
| Google Places (New) | nothing | "The place ID, used to uniquely identify a place, is exempt from the caching restrictions"[^gmp-places-policies]; name and position are Google Maps Content and may not be stored |
| Foursquare (not built) | nothing | only `fsq_place_id` may be kept ([provider terms](provider-terms.md)) |
| Tripadvisor (not built) | nothing | only the Location ID ([what may be stored](#what-may-be-stored)) |
| Sample data | name, position | invented data under no terms |

A provider that does not set `favourite_fields` keeps the id only.

[^gmp-places-policies]: Google Places API (New), Policies and attributions, "Exceptions from caching restrictions" (read 2026-12-22).
[^gmp-pricing-details]: Google Maps Platform pricing, as recorded in [provider terms](provider-terms.md) ("the rating needs Place Details Enterprise … 1,000 free calls a month").

# Opening hours and price level

Issue #34; what each provider gives for **Open Now** and **Price**, and
what it costs per search:

| Provider | Open now | Price | Extra cost per call |
|---|---|---|---|
| Google Places (New) | `currentOpeningHours.openNow` (left out when Google has no hours) | `priceLevel`, `FREE` and `INEXPENSIVE` as 1 up to `VERY_EXPENSIVE` as 4 | none: both trigger the Text Search Enterprise SKU, which `rating` and `userRatingCount` already trigger (Google's Text Search page, read 2026-12-22) |
| Sample data | recorded `open_now`, some places without | recorded `price`, some places without | none, no network |

The place page shows Google's hours as **Opening Hours**, one line per day
(`currentOpeningHours.weekdayDescriptions`, part of the field already
asked for). Google's website and wheelchair fields are not requested, so
those two come from [OpenStreetMap](#place-details-overpass).

Open now is the provider's answer at search time; like every result it
lives in memory only. Google's opening hours are Google Maps Content
under the same terms as its ratings (test provider only,
[decision](decisions/google-test-provider.md)).

# Several providers

Providers are queried in parallel (#37). The entries of those whose terms
allow it (`Provider.combinable`) are matched to places (below) and shown
once, with each provider's rating and the combined one
([decision](decisions/combine-where-allowed.md)); today these are only
the sample providers. Foursquare's terms forbid mixing its rating
with other signals (see above), so a combined score including Foursquare is
not allowed without Foursquare's written consent; Google's terms forbid
Google data on this map at all, and Tripadvisor's Master Terms forbid
showing its data "alongside or in conjunction with other user-generated
content" (3.4.5), which excludes Foursquare on the same screen.

## Matching the same place

`src/taberna/places/matching.py`, `match()`, pure functions with tests.
Two entries of different providers are the same place when both hold:

- **Distance** less than `MATCH_DISTANCE_METRES` = **50 m**
  (haversine, `places/distance.py`).
- **Names** similar after normalising: lower case, accents removed
  ("Bäckerei" → "backerei"), punctuation to spaces, then legal forms
  (GmbH, KG, e. K., Ltd, S.r.l., …) and the generic words of the app's
  categories (restaurant, pizzeria, café, bar, bakery, Bäckerei, shop,
  Markt, … in German, English, Italian and French) dropped; a name of
  generic words only keeps them. Similar means a `difflib`
  `SequenceMatcher` ratio of at least `NAME_SIMILARITY` = **0.8**, or one
  name contained in the other word by word ("lowen" in "zum lowen").

Pairs are merged nearest first, and a merged place never holds two
entries of the same provider: with several candidates the nearest wins,
and entries of one provider are never merged. An entry without a match
stays a place of its own. 50 m and 0.8 are this project's choice, not
taken from a provider: 50 m covers the gap between providers' pins of
one shop front, 0.8 accepts spelling variants ("Müller"/"Mueller",
0.92) and rejects different names ("Napoli"/"Kyoto"). Both are named
constants and change with real pairs once a second provider with
ratings is in use.
