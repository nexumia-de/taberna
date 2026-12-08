---
type: Decision Record
title: The trimmed score drops only the unusual share of 1★ and 5★
description: The trimmed score removes the 1★ and 5★ ratings a place has beyond the median share of its search area, not all of them.
tags: [decision, rating, score]
generated: { by: claude-code/2.1.330, at: 2026-11-30T23:30:00Z }
sources:
  - id: issue-31
    resource: https://github.com/nexumia-de/taberna/issues/31
    title: Issue #31, trimmed score, with the owner's decision of 2026-11-30
---

# Status

Accepted (2026-11-30) by the owner, asked in an agent session; the work
item is issue #31.[^issue-31] It replaces the postponement recorded on
2026-11-29.

# Decision

Of the two variants in [rating maths](../rating.md#trimmed-score-only-with-a-histogram-not-built-yet)
the owner chose the second: drop **only the unusual share** of 1★ and 5★
ratings, the part above the median share of the current search, instead
of all 1★ and 5★ ratings.

# Why

Dropping all of them caps every place at 4.0 and removes exactly the
information that separates a very good place from a good one. Dropping
the excess keeps honest 5★ ratings and still takes out bots and revenge
reviews, which show as a share far above what is normal nearby.

# Consequences

- Needs per-star counts, which Foursquare does not deliver; Tripadvisor
  has them but its terms forbid the score, so the score waits for a
  provider that allows it ([decision](no-tripadvisor.md)).
- A search needs at least 10 places with a histogram for a meaningful
  median; below that no trimmed score is shown.

[^issue-31]: Issue #31, trimmed score, with the owner's decision of 2026-11-30
