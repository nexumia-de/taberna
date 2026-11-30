---
okf_version: "0.2"
---

# Taberna knowledge bundle

Good Places (code name Taberna): find well-rated restaurants and shops
on a map. [OKF v0.2](https://github.com/GoogleCloudPlatform/knowledge-catalog/blob/main/okf/SPEC.md)
bundle; shared knowledge is in phosh-toolkit's `docs/`. Changes:
[log.md](log.md).

# What to build

* [Product](product.md) - What the app does, for whom, and what it deliberately does not do.
* [Rating maths](rating.md) - Filters, the Bayesian score and the trimmed score, with formulas and examples.
* [Data sources](data-sources.md) - Rating providers compared by data, cost and terms; what each allows the app to show.
* [Architecture](architecture.md) - Planned modules, one job per file, and how data flows from provider to map.
* [Roadmap](roadmap.md) - Milestone goals M0 to M4.
* [Design](design.md) - Screens at 360×720, accent colour, attribution.

# Project

* [Dependencies](dependencies.md) - Modules in the Flatpak and their licences.
* [Open questions](open-questions.md) - The owner's answers before and during M1, and what is still theirs to do.

# Decisions

* [Own app on libshumate](decisions/own-app.md) - Build a new app instead of forking GNOME Maps or another maps app.
* [The visible name is Good Places](decisions/visible-name.md) - Code name Taberna stays; users see Good Places. Owner decision of 2026-11-29.
* [Foursquare is the M1 rating provider](decisions/m1-rating-provider.md) - Owner decision of 2026-11-30, with two conditions.
