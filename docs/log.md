---
type: Log
title: Change log of the knowledge bundle
description: What changed in docs/ and why, newest first.
tags: [log]
generated: { by: claude-code/2.1.330, at: 2026-12-07T12:00:00Z }
---

## 2026-12-07
* **Review**: PR #66: [architecture](architecture.md#provider-key): Preferences opened while the keyring is still locked no longer ask it on the main thread; they say "Looking up the key…" and wait for the window's lookup, and `ProviderKeys.load` runs at most one lookup per provider.
* **Code**: issue #61 (items 3 and 4): [architecture](architecture.md#provider-key): the window looks the provider key up in a worker, so a locked keyring no longer holds the window until its unlock prompt is answered; keys are then answered from memory. The keyring entry is named "Good Places <provider> key" instead of `provider-key-<id>`. Items 1 (say "Saved for this session only", needs nexumia-de/phosh-toolkit#96 and a toolkit tag) and 2 (test the Secret portal on Phosh) moved to issue #65.

## 2026-12-06
* **Update**: the reusable workflows and the pre-commit hooks of phosh-toolkit are pinned to v0.10.0 (`3cf8d3f`, before v0.9.1). Its Flatpak workflow takes each screenshot once (phone, light) on a pull request instead of at every size and colour scheme, and a newer push cancels the builds of the older one; release pull requests, pushes to the default branch and tags are unchanged. The `phosh-toolkit` module in the manifest stays at its tag.
* **Review**: PR #62 (issue #7): [rating maths](rating.md) says where a rated place without score goes in score order; `rank()` scores each place itself, so places sharing an id keep their own score, and `FilterSettings` rejects limits outside 0-5 and negative counts.
* **Code**: issue #7: `rating/filters.py` with `FilterSettings`, the sort orders and `rank()`, and `places/distance.py`, with tests; [rating maths](rating.md) describes the sort orders and where places without rating go, [architecture](architecture.md) lists the files.

## 2026-12-05
* **Review**: PR #59 (issue #28): [data sources](data-sources.md) quotes checked again against Tripadvisor's pages; one quote corrected ("Discover tiered package"), the allowlist page date, the nearby offset limit and the open question whether Discover returns `breakdowns` added; the owner's answer on #58 (no Tripadvisor for now) recorded there and in [open questions](open-questions.md).

## 2026-12-03
* **Research**: issue #28, Tripadvisor's terms read on its own pages: [data sources](data-sources.md) has a new section with the quoted answers. The legacy Content API is deprecated (replaced by Terra Discover); per-star counts exist, but the Master Terms forbid sorting by our own score (3.4.2(d)), allow only the Location ID to be stored, and forbid user-generated content on the same screen (3.4.5). Comparison table and [open questions](open-questions.md) updated; issue #58 asks the owner.

## 2026-12-02
* **Code**: review of issue #19: a failed key check no longer reaches `phosh_toolkit.tasks`' traceback log (a provider's message could hold the key; every rejected key was logged as `task failed`), and Undo after Remove Key keeps a key saved in the meantime; [architecture](architecture.md) notes both.
* **Code**: issue #19: the provider key in the Preferences, kept in the keyring (`store/keys.py`, `ui/provider_key.py`), checked with one request when saved, removable with Undo; the main page asks for the key when the provider needs one. The `Provider` interface gets `id`, `requires_key`, `key_help` and `check_key`; `TABERNA_PROVIDER=fake-key` is a fake that needs a key. [Architecture](architecture.md) describes it. Until the real client (issue #20) lands, no provider needs a key outside development, so users see no key row yet.
* **Code**: issue #9: `store/settings.py` (toolkit JSON store) and the style row in the Preferences; [architecture](architecture.md) says why the settings are not in GSettings and corrects the module list; the app tests use their own config directory, never the host's settings file.
* **Code**: issue #6: `rating/bayes.py` with the Bayesian score and its tests; [rating maths](rating.md) states which places take part in `m` and `C`.
* **Update**: app shell merged with main after #25: [dependencies](dependencies.md) lists the pytest pin once instead of twice.

## 2026-12-01
* **Update**: app shell (issue #8): [architecture](architecture.md) lists `window.py`, `ui/about.py` and `ui/preferences.py`; [dependencies](dependencies.md) lists `phosh-toolkit` v0.9.1; the version is bumped in `meson.build` and `src/taberna/__init__.py` by `release.py prepare`, and the About dialog shows `BUILD_LABEL` of the nightly app next to it. Review: added the issue forms `.github/ISSUE_TEMPLATE/` that Report a Problem… and About fill in; the `test` job takes the toolkit commit from the manifest ([dependencies](dependencies.md)). Second review: Report a Problem sends the ASCII User-Agent `Taberna/<version>`; with the nightly's build label (`·`) the header arrived garbled.
* **Code**: review of issue #13: `BoundingBox.contains` handles an area across the 180th meridian, and the fake provider's configured error no longer grows its traceback on every search; [architecture](architecture.md) notes the box rule.
* **Code**: issue #13: `places` package with the `Place` model, the `Provider` interface and its errors, a fake provider with invented recorded data and `TABERNA_PROVIDER=fake`, with tests; [architecture](architecture.md) describes them.
* **Design**: issue #10: the accent colour `#b4472c` was checked against the other apps' accents (nearest ΔE00 9.8) and for contrast (white on accent 5.41:1, accent text 6.2:1 light and 8.47:1 dark); it passes, so `data/style.css` and the icon stay. Result and ratios in [design](design.md).
* **Design**: review of issue #10's check: [design](design.md) gets `sources` with footnotes (the GTK apps' accents come from their `style.css`, not their `docs/design.md`) and its phosh-toolkit links point to GitHub instead of outside the repository.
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
