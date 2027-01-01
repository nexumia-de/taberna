---
type: Decision Record
title: Free providers first; Google Places as a switchable test provider
description: Owner decisions of 2026-12-15 - no paid provider for now (Foursquare's rating fields cost from the first call), Google Places as a provider the user switches on with their own key, despite the EEA terms; several providers can be on, their results stay apart.
tags: [decision, places, providers, google, terms]
generated: { by: claude-code/2.1.330, at: 2026-12-15T21:00:00+01:00 }
sources:
  - id: terms
    resource: ../provider-terms.md
    title: Provider terms check of 2026-12-01
  - id: google-text-search
    resource: https://developers.google.com/maps/documentation/places/web-service/text-search
    title: Google Places API (New), Text Search (read 2026-12-15)
---

# Status

Accepted (2026-12-15), the owner in a session on the phone. Replaces the
Google part of [score hidden](score-hidden.md) ("Google only as a link")
for the owner's own testing; the Foursquare client of issue #20 is not
built for now.

# Context

The owner wants to try rating providers on the phone. Foursquare's
`rating` and `stats` are Premium fields with no free calls ($18.75 per
1000, [terms check](../provider-terms.md)). Google Places gives 1,000
Enterprise calls (with `rating` and `userRatingCount`) a month free, but
needs a billing account, and its EEA terms do not allow Places content
"With any Map", including next to an OpenStreetMap map.[^terms]

# Decision

- **Free first.** The owner wants providers that cost nothing ("statt
  Foursquare wollen wir kostenloses, also u.a. Google"). Foursquare stays
  documented but is not built now.
- **Google as a test provider.** Offered in the Preferences for every
  user, off by default; its key help says plainly that Google's terms do
  not allow its ratings next to this map in the EEA. The owner chose this
  knowing the terms ("Google als privater Testanbieter"). The risk is on
  the key owner's Google account.
- **Several providers at once, kept apart.** Every switched-on provider
  is asked; pins and result groups are per provider, nothing is mixed or
  ranked across providers (Foursquare's Master Terms 7.5.7 forbid that
  for its data, and it keeps each provider's attribution clear). Since
  #40 providers whose terms allow it are
  [combined](combine-where-allowed.md); Google stays apart.
- **Stay in the free allowance.** A search runs only on **Search Here**,
  never on every map move. The app counts searches per provider and
  local calendar month and stops at the free allowance (1,000 for
  Google) with a message. The key check uses Text Search with the
  `places.id` field mask (IDs Only SKU, no charge).[^google-text-search]
  The owner should also set a daily quota cap in Google Cloud, because
  Google counts its billing month itself.

# Consequences

- Searching a visible area is one Text Search call with
  `locationRestriction.rectangle`, the category as `includedType` with
  `strictTypeFiltering`, 20 places at most (no further pages).
- Public release: v0.2.0 (2026-12-15) was the first stable release that
  offers Google. Asked before it whether Google should stay in stable
  releases or only in the nightly, the owner answered "du darfst mergen"
  ("you may merge"), as the session that asked reports. That allowed the
  release; it does not choose between the two.
- Google stays in the stable app (the firm, 2027-01-01, without a further
  answer from the owner): the decision above already offers it to every
  user, it is off until a user switches it on with their own key, and the
  key help names the EEA terms. Taking it out would remove a search that
  users of the stable app may have set up. The conflict with Google's EEA
  terms remains. Revisit when the owner says otherwise, Google changes
  its terms or a free provider without this limit appears.
