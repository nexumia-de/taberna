---
type: Concept
title: Rating maths
description: Filters, Bayesian score and trimmed score used to rank places, with formulas, defaults and worked examples.
tags: [rating, score, algorithm]
generated: { by: claude-code/2.1.355, at: 2026-12-22T18:45:00Z }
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
- `open_now`: open, closed or unknown, the provider's answer at search
  time; `price`: level 1 (cheap) to 4 (very expensive) or unknown.

# Filters

Applied before sorting; each can be switched off.

| Filter | Default | Note |
|---|---|---|
| minimum rating | 4.0 | on the raw rating |
| minimum count | 20 | hides places with too few ratings to judge |
| minimum score | off | on the Bayesian score; not offered while the score is hidden |
| open now | off | keeps the places that are open |
| price | all four levels | keeps the selected levels 1–4 |
| hide places with hints | off | hides places with a [suspicion hint](#suspicion-hints) |

A place without rating is hidden by a minimum rating, and a place
without score by a minimum score.

## Open now and price

Places with unknown hours or unknown price are **kept** and the row says
"Hours unknown" or "Price unknown"; they are never removed silently.
"Open now" is what the provider answered at search time; once that
answer is older than 15 minutes, the row and the place page add the time
it was fetched ("Open as of 14:05", with the date when that was not
today: "Open as of 21 Dec, 14:05"), because the place may have closed
since. The place page leaves an unknown value out. The Filters
page offers the switch only when a switched-on provider gives opening
hours and the price buttons only when one gives price levels; a hidden
filter does not apply. Google's `PRICE_LEVEL_FREE` counts as level 1.

# Sort orders

| Order | Direction |
|---|---|
| provider (default) | the provider's own order: Foursquare's `sort=RATING` |
| score | highest first; not offered while the score is hidden |
| rating | highest first |
| count | most first |
| distance | nearest first, from the origin the UI passes |

Provider order keeps the results exactly as the provider returned them.
In every other order, places without rating come last; in score order, a
place with a rating but no ratings behind it (no score) comes just
before them. Ties keep the order the provider returned.

`rank(places, settings, origin)` in `src/taberna/rating/filters.py` is
the one function the UI calls: it takes all results of the search,
computes `m` and `C` from them before filtering, applies the filters and
the sort order of `FilterSettings`, and returns each kept place with its
score and its distance in metres. Open now and price level are M2.

**The score is not shown yet.** Foursquare's terms may forbid a score
computed from its rating ([decision](decisions/score-hidden.md)), so
`SCORE_SHOWN` in `filters.py` is false: `offered_sort_orders()` gives
the filter page every order but score (distance only with the own
position), and the UI shows no score badge and no minimum score. The
score is still computed and tested; issue #72 turns it on once
Foursquare allows it.

# Bayesian score (always available)

```
score = (C · m + count · rating) / (C + count)
```

- `m`: prior, the mean rating of all results of the current search
  (fallback 3.8 for fewer than 10 results).
- `C`: confidence weight, the median count of the current search
  times the factor of **Trust in Few Ratings**, clamped to 10…200
  after the factor ([plan](decisions/m2-m4-plan.md)).

# Trust in few ratings

A Preferences row with three steps (`Trust` in `rating/bayes.py`,
`confidence_weight(places, factor)`):

| Step | Factor on the median | Subtitle |
|---|---|---|
| High | ½ | A place with few ratings can rank high |
| Medium (default) | 1 | A place needs as many ratings as is usual nearby to rank high |
| Low | 2 | A place needs many ratings to rank high |

The clamp comes after the factor: a median of 15 gives `C` = 10 at
High, a median of 120 gives 200 at Low, a median of 300 gives 150 at
High. `rank(places, settings, origin, factor)` and `combined_scores()`
take the factor (above 0, else `ValueError`); the window gives it to the result list
(`ResultList.set_trust`), which re-ranks the places it has without a
provider request; an open place page takes the new score. Stored as `trust` (`high`, `medium`, `low`) in
`settings.json`; a file without it or with an unknown value opens with
Medium (`Store.trust`, tested).

The step only changes the score, so the row is shown only once
`SCORE_SHOWN` is true ([decision](decisions/score-hidden.md)); until
then the stored step is kept and used, but no list shows a score or
sorts by it. With the sample data, the restaurant `fake-035` (5.0 from
12 ratings) is third in score order at High, fourth at Medium and fifth
at Low (tested).

Only places with a rating and at least one rating take part in `m` and
`C`, and only they get a score; the others get none (shown as "–"), never
0. Without such a place, `m` is 3.8 and `C` is 10. The module returns
unrounded scores; the UI rounds them to two digits. It lives in
`src/taberna/rating/bayes.py` and its tests run the examples below.

Example (m = 4.1, C = 50): 12 ratings at 5.0 → 4.27; 2 000 ratings at
4.6 → 4.59. The well-known place ranks first.[^imdb]

# Trimmed score (only with a histogram, not built yet)

Not built yet: Foursquare, the only provider, delivers no per-star
counts, and Tripadvisor, which has them, forbids a re-computed score
and re-sorting. The score waits for a provider whose terms allow it
([decision](decisions/no-tripadvisor.md)); the rule below stays fixed.

What the owner asked for: recompute the average without the 1★ and 5★
ratings, to drop bots and revenge reviews. Dropping all of them,
`(2·n2 + 3·n3 + 4·n4) / (n2 + n3 + n4)`, caps the result at 4.0 and
loses all information of places most people rate 5★. The owner
therefore chose on 2026-11-30 to drop only the **unusual share**
([decision](decisions/trim-rule.md)):

```
s1 = n1 / n            s5 = n5 / n            n = n1 + … + n5
k1 = min(n1, m1 · n)   k5 = min(n5, m5 · n)
trimmed = (1·k1 + 2·n2 + 3·n3 + 4·n4 + 5·k5) / (k1 + n2 + n3 + n4 + k5)
```

- `m1`, `m5`: the medians of `s1` and `s5` over all places of the
  current search that have a histogram.
- A place at or below both medians keeps its raw average.
- No value, shown as "–" with the reason, when the place has no
  histogram, when `n2 + n3 + n4 < 10`, or when fewer than 10 places of
  the search have a histogram. This is the case for every place in M1.

Example (m1 = 0.05, m5 = 0.50): 100 ratings as 30/2/3/5/60 have the raw
average 3.63; kept are k1 = 5 and k5 = 50, so
(5 + 4 + 9 + 20 + 250) / 65 = 4.43.

# Several providers

When several providers report the same place (matching:
[data sources](data-sources.md#several-providers)), the merged place
gets one rating, count and histogram from its provider entries
(`src/taberna/rating/combined.py`, `combine()`):

```
rating    = Σ(count_i · rating_i) / Σ count_i
count     = Σ count_i
histogram = per-star sum of the histograms of the entries that have one
```

- All ratings are already on 0–5 (see "Inputs per place").
- An entry without a rating or with count 0 is left out of all three;
  without any entry left the place has no rating and count 0.
- The combined rating is rounded to 6 decimals, so that two providers
  with exactly the minimum rating of the filter pass it despite binary
  fractions.
- The trimmed score of a merged place uses the summed histogram; an
  entry without a histogram adds nothing to it.
- A place found by one provider keeps exactly its own rating, count and
  histogram.

The Bayesian score of a merged place is `bayesian_score()` of these
combined values; `m` and `C` come from the combined values of all
merged places of the search (`combined_scores()`), by the same rules
as above. A count-weighted mean lets the provider with more ratings
dominate, which is intended: its average is the better-founded one.

Example (m = 4.1, C = 50): provider A 4.8 from 40 ratings, provider B
4.2 from 1 200 → rating (192 + 5 040) / 1 240 = 4.22, count 1 240,
score (205 + 5 232) / 1 290 = 4.21. The tests run this example.

`src/taberna/rating/merged.py` makes one `Place` of the entries
(`merged_place()`) with these values, so `rank()` filters, sorts and
scores it like any other. The entry with the most ratings gives name,
position and category; address, opening state and price come from the
first entry that has one. `merge()` does this for a whole search: a
single answer keeps the provider's order, several have no common one, so
"provider order" is then the best combined rating first, then the most
ratings.

Only providers whose terms allow it are combined
([decision](decisions/combine-where-allowed.md)); the terms of Google,
Foursquare and Tripadvisor do not
([data sources](data-sources.md#several-providers)).

# Suspicion hints

Without review texts a bot check is weak, so a hint is only
information: never a penalty in a score, and it hides a place only when
the user switches on **Hide Places With Hints**.
`src/taberna/rating/hints.py` returns the hints of each place
(`search_hints()`, an empty list without enough data); `rank()` puts
them into `RankedPlace.hints`, with `m5` from all places of the search
before any filter. The thresholds are constants there:

| Hint | Rule | Needs |
|---|---|---|
| few ratings, very high rating | `rating ≥ 4.8` and `1 ≤ count < 20` | rating |
| polarised (J-shaped) | `(n1 + n5) / n ≥ 0.85` and `n1 / n ≥ 0.15` | histogram with `n ≥ 30` |
| much more 5★ than usual here | `s5 − m5 ≥ 0.25` | histogram; at least 10 places of the search with one |

- `n = n1 + … + n5` from the histogram, `s5 = n5 / n`.
- `m5`: the median 5★ share over the places of the search that have a
  histogram, the same median as in the trimmed score
  (`rating/shares.py`, `median_share()`); none with fewer than 10 such
  places, and then no "much more 5★" hint.
- The thresholds are judgement, not taken from a study: they flag what
  the owner described (bots, revenge reviews) and are tuned once real
  histograms exist.

"Many ratings in a short time" is not built: no official API compared
gives rating dates ([data sources](data-sources.md)).

A result row shows one icon, the place page one row per hint
(`ui/hints.py`, [design](design.md)). The words describe the numbers and
never accuse:

| Hint | Row title | Subtitle |
|---|---|---|
| few ratings, very high rating | Only 12 ratings | A few more can change the average |
| polarised | Mostly 1★ and 5★ ratings | Of 154 ratings, 30 are 1★ and 105 are 5★ |
| much more 5★ than usual here | More 5★ ratings than usual here | 92% of 12 ratings are 5★ |

The hints of a place [several providers](#several-providers) know use its
combined rating, count and histogram; the numbers in the words come from
the histogram, so they leave out a provider that gives none.

Google, the only real provider today, gives no histogram, so only the
first hint can appear with it; and as that hint means fewer than 20
ratings, it appears only once the minimum count (20 by default) is
lowered. The sample restaurant `fake-028` (4.0 from 154 ratings) has a
recorded J-shaped histogram and shows the polarised hint with the
default filters.
