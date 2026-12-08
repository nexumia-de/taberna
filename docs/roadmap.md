---
type: Concept
title: Roadmap
description: Milestone goals of Taberna; work items are GitHub issues in the matching milestones.
tags: [planning, roadmap]
generated: { by: claude-code/2.1.330, at: 2026-11-30T23:00:00Z }
---

Goals only; work items become issues in milestones `M<n> – <goal>`
(phosh-toolkit `docs/planning.md`).

- **M0 – Skeleton**: repository, CI, metadata, placeholder window,
  this plan. *Done.*
- **[M1 – Map and one provider](https://github.com/nexumia-de/taberna/milestone/1)**:
  OSM map with own location, area search at the chosen provider, pins
  and result list, minimum rating and minimum count filters,
  Foursquare's own sort (the Bayesian score is built but hidden until
  Foursquare allows it, [decision](decisions/score-hidden.md)), place
  page with attribution and an "Open in Google Maps" link, key in
  preferences, Report a Problem, About, style row. First release.
- **[M2 – Better ranking](https://github.com/nexumia-de/taberna/milestone/2)**:
  confidence weight in three steps, open-now and price filters,
  favourites as star, list and pins. No Tripadvisor; the trimmed score
  without the unusual share of 1★ and 5★ waits for a provider whose
  terms allow it ([decision](decisions/no-tripadvisor.md)).
- **[M3 – Several providers](https://github.com/nexumia-de/taberna/milestone/3)**:
  all providers with a key searched in parallel, place matching,
  combined score.
- **[M4 – Polish](https://github.com/nexumia-de/taberna/milestone/4)**:
  suspicion hints, OSM details for missing data, offline last results
  where the provider's terms allow storing them.

How the goals of M2 to M4 became issues:
[decision](decisions/m2-m4-plan.md).
