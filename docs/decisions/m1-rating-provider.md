---
type: Decision Record
title: Foursquare is the M1 rating provider
description: The owner chose the Foursquare Places API to rank the map in M1, under two conditions.
tags: [decision, places, data]
generated: { by: claude-code/2.1.330, at: 2026-11-30T20:00:00Z }
sources:
  - id: issue-3
    resource: https://github.com/nexumia-de/taberna/issues/3
    title: Issue #3, the owner's decision and conditions (2026-11-30)
---

# Status

Accepted (2026-11-30) by the owner in issue #3,[^issue-3] option A of four
(Foursquare, Tripadvisor, Google, TomTom or another). Comparison:
[data sources](../data-sources.md).

# Conditions

- Issue #2 confirms from Foursquare's own current terms and pricing
  pages that rating and count may be shown on an OpenStreetMap map and
  that the free allowance covers one person's use. If #2 finds a clause
  against it, ask the owner for the next-best option; do not switch
  provider without an answer.
- The provider stays behind the small interface of issue #13; development
  runs against recorded responses only.

# Consequences

- Issue #20 (client for the chosen provider) is unblocked.
- The owner creates the developer account and key now, so that the
  client is built against real recorded responses (issue #26, changed
  on 2026-11-30, [plan](m2-m4-plan.md)); the check on the phone stays in
  issue #21.

[^issue-3]: Issue #3, the owner's decision and conditions (2026-11-30)
