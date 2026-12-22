---
type: Decision Record
title: Ratings are combined only for providers whose terms allow it
description: Firm decision of 2026-12-22 on issue #40 - places several providers know are shown once with a combined rating, but only for providers marked combinable; Google stays apart, so only the sample providers are combined today.
tags: [decision, rating, places, providers, terms]
generated: { by: claude-code/2.1.355, at: 2026-12-22T18:30:00Z }
sources:
  - id: issue-40
    resource: https://github.com/nexumia-de/taberna/issues/40
    title: "Issue #40, Rows and place page: each provider's rating and the combined score"
  - id: test-provider
    resource: google-test-provider.md
    title: Free providers first; Google as a switchable test provider (owner decision of 2026-12-15)
---

# Status

Accepted (2026-12-22), decided by the firm while implementing issue
#40,[^issue-40] not by the owner. Easy to undo: one attribute per provider.

# Context

Issue #40 asks for one row and one page per place with every provider's
rating and the combined one. The later owner decision of 2026-12-15 keeps
several providers apart, "nothing is mixed or ranked across
providers",[^test-provider] because of the terms of the providers known
so far ([data sources](../data-sources.md#several-providers)).

# Decision

- Each provider says whether its terms allow combining its ratings
  (`Provider.combinable`); one that does not say so is not combinable.
- The places of all combinable providers are matched and shown once, in
  one group, with the combined rating
  ([rating maths](../rating.md#several-providers)). Every other provider
  keeps its own group and pins, as decided on 2026-12-15.
- **Google is not combinable.** Neither would Foursquare or Tripadvisor
  be. Today only the two sample providers (`TABERNA_PROVIDER=fake-two`)
  are, so nothing changes yet for users with a Google key.

# Consequences

- A new provider's client sets `combinable` only after its terms were
  read for it, with the clause quoted in
  [provider terms](../provider-terms.md).
- Users see nothing of this until then, so the change has no changelog
  entry; the first combinable provider they can switch on brings it.
- The Bayesian score of a combined place follows `SCORE_SHOWN` like any
  other ([score hidden](score-hidden.md)); the trimmed score is not built
  (#31, #32) and will use the summed histogram the merged place carries.

[^issue-40]: Issue #40
[^test-provider]: Free providers first; Google as a switchable test provider
