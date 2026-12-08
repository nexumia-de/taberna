---
type: Decision Record
title: Scope of M2 to M4
description: The owner's answers of 2026-11-30 that turned the goals of M2, M3 and M4 into issues, including Tripadvisor in M2, three confidence steps, favourites with pins and offline results only where terms allow.
tags: [decision, planning, roadmap]
generated: { by: claude-code/2.1.330, at: 2026-11-30T23:30:00Z }
sources:
  - id: milestones
    resource: https://github.com/nexumia-de/taberna/milestones
    title: Milestones M2 to M4 with the issues #28 to #44, created 2026-11-30 from the owner's answers
---

# Status

Accepted (2026-11-30) by the owner, asked in an agent session; the
answers are written into the issues they shaped.[^milestones]

# Decisions

- **All goals of M2 to M4 are issues now**, concrete enough to start
  without further questions; [roadmap](../roadmap.md) keeps the goals
  only.
- **Tripadvisor moves from M3 into M2** (issues #28 to #30): the
  trimmed score needs per-star counts and only Tripadvisor may deliver
  them ([data sources](../data-sources.md)). #28 checks its terms first;
  a blocking clause goes back to the owner. Until M3 one provider is
  active at a time; M3 keeps parallel search, matching and the combined
  score (#37 to #40). *Replaced on 2026-12-04: Tripadvisor's terms
  forbid the trimmed score, so there is no Tripadvisor
  ([decision](no-tripadvisor.md)).*
- **Trim rule**: only the unusual share ([decision](trim-rule.md),
  #31, #32).
- **Confidence weight in three steps** instead of a slider: High,
  Medium, Low trust in few ratings, as factor ½, 1, 2 on the median
  count (#33).
- **Favourites are star, list and pins**: favourites stay visible on
  the map even when a filter would hide them (#35, #36).
- **Offline last results only if the provider's terms allow storing
  them**; otherwise only map position and filters are restored (#44).
- **The Foursquare key is created now**, not at the release, so that
  the client is built against real recorded responses (#26; changes a
  consequence of the [provider decision](m1-rating-provider.md)).

# Consequences

- Suspicion hints (#41, #42) leave out "many ratings in a short time":
  no official API compared gives rating dates.
- OSM details (#43) add the Overpass host as the only request besides
  map tiles and rating providers.

[^milestones]: Milestones M2 to M4 with the issues #28 to #44, created 2026-11-30 from the owner's answers
