---
type: Log
title: Change log of the knowledge bundle
description: What changed in docs/ and why, newest first.
tags: [log]
generated: { by: claude-code/2.1.312, at: 2026-12-01T14:00:00Z }
---

## 2026-12-01
* **Update**: own location (issue #12): [architecture](architecture.md) describes the bottom bar, `Locator`, `OwnMarker` and what a refusal does; [design](design.md) names the button and the marker. Finding: the Flatpak needs no permission for the portal; an `AdwToast` title is cut to one line, so the reason goes in a wrapping label. The check on the phone (portal dialog, position) is still open.
* **Update**: map view review (#52): [architecture](architecture.md): the attribution is a link (libshumate's licence widget has none), cached tiles no longer hide the offline banner, Retry keeps the zoom limits, the position is written 1 s after the map stops. Finding: `phosh_toolkit.settings.JsonStore` fails on a `map.json` that is valid JSON but no object (toolkit issue).
* **Update**: map view (issue #11): [architecture](architecture.md) describes `map/` (view, tiles, downloader, state), the kept position and the offline banner; [data sources](data-sources.md) records how the app keeps the OSM tile usage policy; [dependencies](dependencies.md) lists `libshumate` and `protobuf-c` from the toolkit submodule. Finding: libshumate 1.7's `TileDownloader` ignores `Shumate.set_user_agent`, so the app downloads tiles itself.
* **Update**: app shell (issue #8): [architecture](architecture.md) lists `window.py`, `ui/about.py` and `ui/preferences.py`; [dependencies](dependencies.md) lists `phosh-toolkit` v0.9.1; the version is bumped in `meson.build` and `src/taberna/__init__.py` by `release.py prepare`, and the About dialog shows `BUILD_LABEL` of the nightly app next to it. Review: added the issue forms `.github/ISSUE_TEMPLATE/` that Report a Problem… and About fill in; the `test` job takes the toolkit commit from the manifest ([dependencies](dependencies.md)). Second review: Report a Problem sends the ASCII User-Agent `Taberna/<version>`; with the nightly's build label (`·`) the header arrived garbled.
* **Research**: issue #2, the providers' terms read on their own pages: new concept [provider terms](provider-terms.md); [data sources](data-sources.md) corrected (Foursquare rating and count are Premium, no free calls; Google ratings not allowed next to an OSM map; TomTom has no ratings); [open questions](open-questions.md) lists the owner's decision; the [M1 provider decision](decisions/m1-rating-provider.md) records that its free-allowance condition failed.

## 2026-11-30
* **Update**: pytest set up (`tests/`, `pyproject.toml`, `test` job in `tests.yml`); the ruleset requires `test`, so the owner re-imports it; [architecture](architecture.md) and [dependencies](dependencies.md) mention it; pytest pinned to Ubuntu's 7.4.4-1.
* **Fix**: the reusable workflows and the pre-commit hooks are pinned to phosh-toolkit v0.9.1, whose release script accepts an app without a release; with v0.8.1 the nightly build and the tag job failed on every push to `main` (issue #46). The empty `<releases/>` in the metainfo is correct and stays until the first release.
* **Fix**: the app is built with meson and defines `profile` and `build_label`, so the nightly build (app id `de.nexumia.Taberna.Devel`) works: with the `simple` build it installed `data/de.nexumia.Taberna.Devel.desktop`, which does not exist ([architecture](architecture.md)).
* **Decision**: the owner decided the trim rule ([decision](decisions/trim-rule.md)) and the scope of M2 to M4 ([decision](decisions/m2-m4-plan.md)); every goal of M2 to M4 is an issue now (#28 to #44), owner tasks are #26 and #27. Updated [rating maths](rating.md) with the trim formula and the confidence steps, [roadmap](roadmap.md), [architecture](architecture.md), [open questions](open-questions.md) (repository setup done) and the [provider decision](decisions/m1-rating-provider.md) (key now).
* **Decision**: recorded the owner's answers of issue #1: visible name ([decision](decisions/visible-name.md)), trim rule postponed to M2 ([rating maths](rating.md), [product](product.md)), own key per user; [roadmap](roadmap.md) links the four milestones and marks M0 done; [open questions](open-questions.md) updated; [architecture](architecture.md) marks the trimmed score as M2.
* **Decision**: owner chose Foursquare as the M1 rating provider ([decision](decisions/m1-rating-provider.md)); updated [open questions](open-questions.md) and [data sources](data-sources.md).

## 2026-11-27
* **Creation**: bundle with [product](product.md), [rating maths](rating.md), [data sources](data-sources.md), [architecture](architecture.md), [roadmap](roadmap.md), [design](design.md), [dependencies](dependencies.md), [open questions](open-questions.md) and the decision [own app](decisions/own-app.md). Repository skeleton: placeholder window, metadata, Flatpak manifest, CI pinned to phosh-toolkit v0.8.1.
