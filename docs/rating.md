---
type: Concept
title: Rating maths
description: Filters, Bayesian score and trimmed score used to rank places, with formulas, defaults and worked examples.
tags: [rating, score, algorithm]
generated: { by: claude-code/2.1.330, at: 2026-11-30T23:00:00Z }
sources:
  - id: imdb
    resource: https://en.wikipedia.org/wiki/Bayesian_average
    title: Wikipedia, Bayesian average (read 2026-11-27)
---

All maths lives in `src/taberna/rating/` as pure functions with unit
tests; the UI only displays results.

# Inputs per place

- `rating`: provider's average, normalised to 0–5 (Foursquare's 0–10
  is divided by 2).
- `count`: number of ratings.
- `histogram`: count per star 1–5, **only if the provider gives it**.
  None of the official APIs checked so far does
  ([data sources](data-sources.md)).

# Filters

Applied before sorting; each can be switched off.

| Filter | Default | Note |
|---|---|---|
| minimum rating | 4.0 | on the raw rating |
| minimum count | 20 | hides places with too few ratings to judge |
| minimum score | off | on the Bayesian score |

# Bayesian score (always available)

```
score = (C · m + count · rating) / (C + count)
```

- `m`: prior, the mean rating of all results of the current search
  (fallback 3.8 for fewer than 10 results).
- `C`: confidence weight, the median count of the current search,
  clamped to 10…200 (user setting "how much to trust few ratings").

Example (m = 4.1, C = 50): 12 ratings at 5.0 → 4.27; 2 000 ratings at
4.6 → 4.59. The well-known place ranks first.[^imdb]

# Trimmed score (only with a histogram, M2)

Not part of M1: M1 ranks by the Bayesian score only. The trim rule
below is not decided; the owner postponed it to M2 because it needs
per-star counts, which Foursquare, the M1 provider, does not deliver
([open questions](open-questions.md)).

What the owner asked for: recompute the average without the 1★ and 5★
ratings, to drop bots and revenge reviews.

```
trimmed = (2·n2 + 3·n3 + 4·n4) / (n2 + n3 + n4)
```

- Caps the result at 4.0 and loses all information of places most people
  rate 5★. Better variant, the recommendation for the M2 decision: drop
  only the share of 1★ and 5★ that is unusual for the search area
  (above the area's median share), not all of them. The owner chooses
  between this variant and dropping all 1★ and 5★.
- Needs at least 10 ratings in 2★–4★, otherwise shown as "–".
- Without a histogram the app shows only the Bayesian score and says
  why in the place page. This is the case for every place in M1.

# Suspicion hints (later)

Without review texts a bot check is weak. Possible signals where the
provider gives them: very high rating with very low count, many ratings
in a short time, a J-shaped histogram (many 5★ and 1★, few in between).
Shown as a hint, never as a filter by default.
