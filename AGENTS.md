@../phosh-toolkit/agents/core.md
@../phosh-toolkit/agents/gtk-app.md

# Taberna

Finds well-rated restaurants and shops on an OpenStreetMap map and
filters them by rating, number of ratings and a corrected score. What
is to be built and in which order: [docs/index.md](docs/index.md).

- Rating data only through official APIs with the user's own key; never
  scrape websites or apps, never cache beyond what the provider's terms
  allow ([data sources](docs/data-sources.md)).
- Show each provider's attribution and link back to its place page
  wherever its data is shown.
- Score maths lives in one pure module with unit tests
  ([rating](docs/rating.md)); the UI never computes scores itself.
