---
type: Concept
title: Open questions
description: Decisions only the owner can make before or during M1.
tags: [planning, owner]
generated: { by: claude-code/2.1.330, at: 2026-11-27T12:00:00Z }
---

1. **First rating provider**: Foursquare (recommended), Tripadvisor or
   Google ([data sources](data-sources.md)). Needs the owner to create
   a developer account and key.
2. **Visible name**: "Good Places" is a suggestion; alternatives
   "Rated Places", "Place Ratings", "Top Spots". Not yet checked against
   Flathub.
3. **Trim rule**: drop all 1★ and 5★, or only the unusual share
   ([rating maths](rating.md#trimmed-score-only-with-a-histogram)).
4. **Repository setup**: import `.github/rulesets/main.json`, add the
   secrets `RELEASE_TOKEN` and `UPDATE_TOKEN`, create milestones
   M1–M4, add `nexumia-de/taberna` to phosh-apps' `apps.txt` after the
   first release.
