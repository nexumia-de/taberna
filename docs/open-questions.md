---
type: Concept
title: Open questions
description: Decisions the owner has made before or during M1, with the answers and where they are recorded.
tags: [planning, owner]
generated: { by: claude-code/2.1.330, at: 2026-11-30T23:00:00Z }
sources:
  - id: issue-1
    resource: https://github.com/nexumia-de/taberna/issues/1#issuecomment-7262046067
    title: Issue #1, the owner's answers (2026-11-29)
---

1. **First rating provider**: answered 2026-11-30 in issue #3: **Foursquare
   Places API** ([decision](decisions/m1-rating-provider.md), first
   client: issue #20). Open for the owner: create the developer account
   and key when the manual check before the first release (#21) is due.
2. **Visible name**: decided: **Good Places**
   ([decision](decisions/visible-name.md)).[^issue-1]
3. **Trim rule**: postponed to M2. It needs per-star counts, which
   Foursquare does not deliver; M1 ranks by the Bayesian score only
   ([rating maths](rating.md#trimmed-score-only-with-a-histogram-m2),
   [roadmap](roadmap.md)).[^issue-1]
4. **Provider key**: every user enters their own key in the preferences;
   the app ships no key. Development and tests use recorded or fake
   provider responses; the owner adds a real key later for the manual
   check.[^issue-1]
5. **Repository setup**: milestones
   [M1](https://github.com/nexumia-de/taberna/milestone/1),
   [M2](https://github.com/nexumia-de/taberna/milestone/2),
   [M3](https://github.com/nexumia-de/taberna/milestone/3) and
   [M4](https://github.com/nexumia-de/taberna/milestone/4) exist, with
   the M1 issues. Still for the owner: import
   `.github/rulesets/main.json`, add the secrets `RELEASE_TOKEN` and
   `UPDATE_TOKEN`, add `nexumia-de/taberna` to phosh-apps' `apps.txt`
   after the first release.

[^issue-1]: Issue #1, the owner's answers (2026-11-29)
