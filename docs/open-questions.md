---
type: Concept
title: Open questions
description: Decisions the owner has made before or during M1 and after it, with the answers and where they are recorded.
tags: [planning, owner]
generated: { by: claude-code/2.1.330, at: 2026-12-05T12:00:00Z }
sources:
  - id: issue-1
    resource: https://github.com/nexumia-de/taberna/issues/1#issuecomment-7262046067
    title: Issue #1, the owner's answers (2026-11-29)
  - id: issue-58
    resource: https://github.com/nexumia-de/taberna/issues/58#issuecomment-7421865400
    title: Issue #58, the owner's answer on Tripadvisor (2026-12-04)
  - id: issue-48
    resource: https://github.com/nexumia-de/taberna/issues/48#issuecomment-7421866651
    title: Issue #48, the owner's answer on Google and Foursquare (2026-12-04)
---

1. **First rating provider**: answered 2026-11-30 in issue #3: **Foursquare
   Places API** ([decision](decisions/m1-rating-provider.md), first
   client: issue #20). Open for the owner: create the developer account
   and key now (issue #26, decided 2026-11-30).
2. **Visible name**: decided: **Good Places**
   ([decision](decisions/visible-name.md)).[^issue-1]
3. **Trim rule**: decided 2026-11-30: drop only the unusual share of
   1★ and 5★ ([decision](decisions/trim-rule.md), issue #31). It needs
   per-star counts; Tripadvisor has them but its terms forbid the score,
   so it waits for a provider that allows it
   ([decision](decisions/no-tripadvisor.md)).
4. **Provider key**: every user enters their own key in the preferences;
   the app ships no key. Development and tests use recorded or fake
   provider responses; the owner adds a real key later for the manual
   check.[^issue-1]
5. **Repository setup**: done by the owner: ruleset `protect main`,
   the secrets `RELEASE_TOKEN` and `UPDATE_TOKEN`, milestones M1 to M4.
   Still for the owner: allow GitHub Actions to create pull requests
   (issue #27); after the first release `nexumia-de/taberna` goes into
   phosh-apps' `apps.txt` (phosh-apps issue #22).
6. **Provider terms** (issue #2, read 2026-12-01, [terms
   check](provider-terms.md)): answered 2026-12-04 in issue #48: the
   app shows Foursquare's raw rating, count, filters and own sort; the
   score is built and tested but hidden until Foursquare allows it;
   Google only as an "Open in Google Maps" link (issue #71)
   ([decision](decisions/score-hidden.md)).[^issue-48] Open for the
   owner: send the letter to Foursquare drafted in issue #48 and post
   the answer there (issue #72 waits for it).
7. **M2 to M4**: every goal is an issue since 2026-11-30; the owner's
   answers on Tripadvisor in M2, the confidence steps, favourites and
   offline results: [decision](decisions/m2-m4-plan.md).
8. **Tripadvisor terms** (issue #28, read 2026-12-03): per-star counts
   exist, but the Master Terms forbid re-sorting by our own score, and
   caching and mixing with Foursquare ([terms
   check](data-sources.md#tripadvisor-terra-checked-on-2026-12-03)).
   Answered 2026-12-04 in issue #58: **no Tripadvisor for now**; the
   trimmed score stays out until a provider allows it, #29 and #30 are
   closed, work continues with the Bayesian score on Foursquare
   ([decision](decisions/no-tripadvisor.md)).[^issue-58]

[^issue-1]: Issue #1, the owner's answers (2026-11-29)
[^issue-58]: Issue #58, the owner's answer on Tripadvisor (2026-12-04)
[^issue-48]: Issue #48, the owner's answer on Google and Foursquare (2026-12-04)
