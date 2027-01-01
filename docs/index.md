---
okf_version: "0.2"
---

# Taberna knowledge bundle

Good Places (code name Taberna): find well-rated restaurants and shops
on a map. [OKF v0.2](https://github.com/GoogleCloudPlatform/knowledge-catalog/blob/main/okf/SPEC.md)
bundle; shared knowledge is in phosh-toolkit's `docs/`. Changes: one
file per entry in [log.d/](log.d/), entries until 2026-12-22 in
[log.md](log.md).

# What to build

* [Product](product.md) - What the app does, for whom, and what it deliberately does not do.
* [Rating maths](rating.md) - Filters, the Bayesian score and the trimmed score, with formulas and examples.
* [Data sources](data-sources.md) - Rating providers compared by data, cost and terms; what each allows the app to show; the Nominatim place search, the Overpass place details and their usage policies; hosts.
* [Provider terms check](provider-terms.md) - Google, Foursquare and TomTom terms read on 2026-12-01 with quoted clauses: what may appear on an OSM map, cost for one user, privacy.
* [Architecture](architecture.md) - Planned modules, one job per file, and how data flows from provider to map.
* [Roadmap](roadmap.md) - Milestone goals M0 to M4.
* [Design](design.md) - Screens at 360×720, accent colour, attribution.

# Project

* [Dependencies](dependencies.md) - Modules in the Flatpak and their licences; the check command and its container; the tests in the shipped runtime.
* [Open questions](open-questions.md) - The owner's answers before and during M1, and what is still theirs to do.

# Decisions

* [Free providers first; Google as a test provider](decisions/google-test-provider.md) - No paid provider for now; Google Places switchable with the user's own key despite the EEA terms; several providers at once, kept apart; searches only on Search Here, counted against the free allowance. Owner decisions of 2026-12-15.
* [Ratings are combined only where terms allow it](decisions/combine-where-allowed.md) - Places several providers know show once with a combined rating, only for providers marked combinable; Google stays apart. Firm decision of 2026-12-22.
* [Own app on libshumate](decisions/own-app.md) - Build a new app instead of forking GNOME Maps or another maps app.
* [The visible name is Good Places](decisions/visible-name.md) - Code name Taberna stays; users see Good Places. Owner decision of 2026-11-29.
* [The trimmed score drops only the unusual share](decisions/trim-rule.md) - Not all 1★ and 5★ ratings, only those above the area's median share. Owner decision of 2026-11-30.
* [No Tripadvisor for now](decisions/no-tripadvisor.md) - Its terms forbid the trimmed score and re-sorting; the trimmed score waits for a provider that allows it. Owner decision of 2026-12-04.
* [Scope of M2 to M4](decisions/m2-m4-plan.md) - Tripadvisor in M2 (replaced by the decision above), three confidence steps, favourites with pins, offline only where terms allow. Owner decisions of 2026-11-30.
* [Place details come from Private.coffee's Overpass server](decisions/osm-details-server.md) - Not from `overpass-api.de`, whose operators discourage such apps; on by default. Firm decision of 2026-12-30.
* [Foursquare is the M1 rating provider](decisions/m1-rating-provider.md) - Owner decision of 2026-11-30, with two conditions.
* [The score stays hidden until Foursquare allows it](decisions/score-hidden.md) - Raw rating, count and Foursquare's own sort; Google only as a link. Owner decision of 2026-12-04.
