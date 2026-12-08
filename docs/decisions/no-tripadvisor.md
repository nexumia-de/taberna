---
type: Decision Record
title: No Tripadvisor for now; the trimmed score waits for a provider that allows it
description: Owner decision of 2026-12-04 on issue #58 - Tripadvisor's terms forbid the trimmed score and re-sorting, so Tripadvisor is not built; the trimmed score stays out until a provider with per-star counts allows it.
tags: [decision, places, rating, terms]
generated: { by: claude-code/2.1.330, at: 2026-12-08T14:00:00Z }
sources:
  - id: issue-58
    resource: https://github.com/nexumia-de/taberna/issues/58#issuecomment-7421865400
    title: Issue #58, the owner's decision (2026-12-04)
---

# Status

Accepted (2026-12-04) by the owner in issue #58:[^issue-58] option 1 of
three. It replaces the Tripadvisor part of the [M2 to M4
plan](m2-m4-plan.md).

# Context

The trimmed score ([decision](trim-rule.md)) needs per-star counts.
Foursquare has none; Tripadvisor has them, which was the only reason to
add it in M2. The terms check of issue #28 ([data
sources](../data-sources.md#tripadvisor-terra-checked-on-2026-12-03))
found that Tripadvisor's Master Terms forbid changing its sort or
ranking order (3.4.2(d)) and derivative works (3.4.4(a)), allow only the
Location ID to be stored, and forbid its data next to other
user-generated content (3.4.5). The legacy Content API is gone; Terra
costs money per place returned.

Options were: (1) no Tripadvisor, (2) Tripadvisor as its own mode,
shown as-is, (3) ask Tripadvisor in writing for an agreement.

# Decision

- **No Tripadvisor client** and no provider chooser for it: issues #29
  (client) and #30 (choose the provider) are closed as not planned.
- **The trimmed score stays out** (#31 module, #32 place page and sort)
  until a provider with per-star counts allows a re-computed score and
  re-sorting. The rule itself stays fixed in [rating maths](../rating.md)
  and the [trim rule](trim-rule.md).
- Work continues on Foursquare with the Bayesian score, which itself
  stays hidden until Foursquare allows it ([decision](score-hidden.md)).

# Consequences

- One provider, Foursquare, until another one is chosen; the
  multi-provider work of M3 (#37 to #40) has no second provider yet.
- Option 3 (a written agreement with Tripadvisor, whose Order would
  override the Master Terms, 1.2) can still be tried later; a new issue
  would bring Tripadvisor back.
- Offline results (#44) only need Foursquare's caching terms.

[^issue-58]: Issue #58, the owner's decision (2026-12-04)
