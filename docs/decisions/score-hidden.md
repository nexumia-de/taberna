---
type: Decision Record
title: The score stays hidden until Foursquare allows it; Google only as a link
description: Owner decision of 2026-12-04 on issue #48 - the app shows Foursquare's raw rating, count, filters and own sort; the Bayesian score is built and tested but not shown until Foursquare confirms it in writing; Google appears only as an "Open in Google Maps" link.
tags: [decision, rating, places, terms]
generated: { by: claude-code/2.1.330, at: 2026-12-08T12:00:00Z }
sources:
  - id: issue-48
    resource: https://github.com/nexumia-de/taberna/issues/48#issuecomment-7421866651
    title: Issue #48, the owner's decision (2026-12-04)
---

# Status

Accepted (2026-12-04) by the owner in issue #48:[^issue-48] option 1 of
three for Foursquare, variant C of three for Google. The terms behind
both questions: [provider terms](../provider-terms.md).

# Context

Foursquare's Master Terms 7.5.7 forbid to "co-mingle any ranking and/or
signal information obtained from the Foursquare Service with your own
and/or third party signal information", and 7.5.5 forbids derivative
works. A corrected score computed from Foursquare's rating and count may
fall under both. Google's terms do not allow its rating next to an
OpenStreetMap map.

# Decision

- **Foursquare**: the app shows the raw rating, the count, the minimum
  rating and minimum count filters, and sorts by Foursquare's own order
  (`sort=RATING` in the search request); it may also sort by rating,
  count and distance. The Bayesian score (`rating/bayes.py`, #6) is
  built and tested but not shown: no score badge, no score sort, no
  minimum score. One switch, `SCORE_SHOWN = False` in
  `src/taberna/rating/filters.py`, holds this; `offered_sort_orders()`
  leaves the score out while it is false and the default sort is
  `SortOrder.PROVIDER` ([rating maths](../rating.md#sort-orders)).
- The owner asks Foursquare in writing (support / legal@foursquare.com)
  whether a score computed from their rating and count, for display and
  sorting only, is allowed; the firm drafted the letter in issue #48.
- **Google**: only an "Open in Google Maps" link on the place page,
  built from the place's name and coordinates, no Google API and no key
  (issue #71).

# Consequences

- Issue #72 waits for Foursquare's answer: if allowed, `SCORE_SHOWN`
  becomes true and the score is the default sort again; if not, the
  owner chooses the next provider in issue #48 (its option 3).
- Issues #16, #17 and #18 show no score while `SCORE_SHOWN` is false.
- Still at risk under the same clauses and not changed by this
  decision: the trimmed score (#31, #32), the combined score (#39, #40),
  OSM details merged into a place (#43) and offline results (#44).

[^issue-48]: Issue #48, the owner's decision (2026-12-04)
