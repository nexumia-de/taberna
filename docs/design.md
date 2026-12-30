---
type: Concept
title: Design
description: Taberna's screens at 360×720, accent colour and attribution placement.
tags: [design, ui]
generated: { by: claude-code/2.1.355, at: 2026-12-22T18:45:00Z }
sources:
  - id: gtk-accents
    resource: https://github.com/nexumia-de
    title: "--accent-bg-color in the style.css of Mirage, Vestigia, Pensum, Ephyra, Nauta, Cirro and Pulsus (read 2026-12-01)"
  - id: domus-accents
    resource: https://github.com/nexumia-de/domus/blob/main/docs/design.md
    title: Domus design, accent table for Household, Mixtura, Culina and Emptio (read 2026-12-01)
  - id: accent-decision
    resource: https://github.com/nexumia-de/phosh-toolkit/blob/main/docs/decisions/app-accent-colours.md
    title: One accent colour per app (phosh-toolkit decision)
  - id: wcag
    resource: https://www.w3.org/TR/WCAG22/#contrast-minimum
    title: WCAG 2.2, 1.4.3 Contrast (Minimum) and 1.4.11 Non-text Contrast
  - id: page-composition
    resource: https://github.com/nexumia-de/phosh-toolkit/blob/main/docs/design.md#page-composition
    title: phosh-toolkit design, page composition (P8 no trailing period)
  - id: libadwaita
    resource: https://gnome.pages.gitlab.gnome.org/libadwaita/doc/1.7/css-variables.html#accent-colors
    title: libadwaita 1.7 CSS variables, accent colours
---

# Accent colour

Terracotta `#b4472c` with white text, in `data/style.css`. Chosen for
food and markets. Checked on 2026-12-01 (issue #10); no change needed.

**Against the other apps.** Distance is CIEDE2000 (ΔE00; about 2 is
the smallest difference a person sees, above 10 the colours are clearly
different side by side). Taberna's hue is 12°. Accents as each app
sets them[^gtk-accents][^domus-accents][^accent-decision]:

| App | Accent | Hue | ΔE00 |
|---|---|---|---|
| Mirage (amber) | `#a94f0b` | 26° | 9.8 |
| Mixtura (copper) | `#9a4a12` | 25° | 9.9 |
| Culina (beet) | `#a02b45` | 347° | 16.6 |
| Pulsus (red) | `#c6345a` | 344° | 17.2 |
| Vestigia (violet) | `#6741d9` | 255° | 42.6 |
| Pensum (indigo) | `#5b4fc7` | 246° | 41.7 |
| Household (blue) | `#1a5c8a` | 205° | 43.4 |
| Ephyra (blue) | `#00a4dc` | 195° | 54.6 |
| Nauta (teal) | `#127a8a` | 188° | 45.1 |
| Cirro (teal) | `#0e7c86` | 185° | 46.2 |
| Emptio (green) | `#1f6b4a` | 154° | 51.2 |

The nearest are the orange-browns Mirage and Mixtura and, on the other
side, the pinks Culina and Pulsus; terracotta sits in the gap between
them. Moving it towards red brings it closer to Culina and Pulsus,
moving it towards orange closer to Mirage and Mixtura, so it stays.

**Contrast** (WCAG 2.2, text at least 4.5:1[^wcag]). The accent text colour is
what libadwaita derives from `--accent-bg-color` (`--accent-color`[^libadwaita]); it
is lighter in dark mode, so the one `--accent-bg-color` serves both
styles. Measured with libadwaita 1.7 rendering a suggested button, an
accent label and a selected row, in both styles:

| Pair | Light | Dark |
|---|---|---|
| `--accent-fg-color` `#ffffff` on `--accent-bg-color` `#b4472c` | 5.41 | 5.41 |
| Accent text on the window background | 6.20 (`#a63a1f` on `#fafafb`) | 8.47 (`#ffa88a` on `#222226`) |
| Accent text on a card | 6.47 (on `#ffffff`) | 6.72 (on `#333337`) |

The app icon's pin (`#b4472c`) is 4.19:1 on the map tile's beige and
3.6:1 on its green, above the 3:1 graphics need. The accent fill alone
(switch, check mark) is 5.19:1 against the light window and 2.93:1
against the dark one; every such control also has a label or a shape, so
the colour is never the only carrier ([design rules](https://github.com/nexumia-de/phosh-toolkit/blob/main/docs/design.md)).
Re-check these numbers when the accent or the libadwaita version changes.

# Screens (phone)

- **Main**: map fills the window; header bar with title, search and
  main menu; a bottom sheet with the result list that can be pulled up
  (thumb reach); collapsed it shows the number of places and the first
  one with the providers' attribution. A row: name, raw rating and
  count, category, distance, a line "Open now · €€" where the provider
  gives hours or price ("Hours unknown", "Price unknown" when it does not
  know them; "Open as of 14:05" once the answer is 15 minutes old), the
  provider's attribution as text, one dimmed
  `dialog-information-symbolic` icon when the place has
  [suspicion hints](rating.md#suspicion-hints) (tooltip and accessible
  label name them), a link
  button to the provider's page of the place; the selected row is tinted and shows an
  arrow. A tap on a row selects its pin and lowers the sheet, a second
  tap opens the place. **Filters**, **Search Here** and "My Location" in the bottom bar (the
category moved from the bar to the Filters page):
  "My Location" is an icon button (`find-location-symbolic`) at the end
  of the bar; the own position is a dot in the accent colour inside a
  circle of the fix's accuracy; a refusal shows a toast.
  A pin is a small pill with the rating, edged in the accent colour. The
  selected pin is larger, filled with the accent colour and also shows
  the place's name (cut after about 18 characters), so that the first tap
  already says which place it is; a second tap opens the page, a tap on
  the map elsewhere unselects it.
- **Search Places**: pushed page from the search button
  (`system-search-symbolic`) at the start of the main header bar; the
  search entry is its header bar title and has the focus. Results are
  one boxed list (name, rest of the address) with
  "© OpenStreetMap contributors" below; a tap goes back to the map and
  moves it there.
  A place several providers know is one row and one pin: "★ 4.2 · 1,240
  ratings from 2 providers", every provider's attribution, and the link
  button opens a menu with one link per provider.
- **Filters**: pushed page from the text button **Filters** at the
  start of the bottom bar ("Filters (2)" in the accent colour when two
  settings differ from the defaults). Category ("Applies with the next
  search"), minimum rating (stepped slider Any, 3.0–4.8), number of
  ratings (Any, 10, 20, 50, 100, 500 or more), sort (provider order,
  rating, number of ratings, distance once the own position is known;
  score only once it is shown, [decision](decisions/score-hidden.md)),
  **Open Now** (a switch, after the category) and **Price** (four toggle
  buttons under the rating, each a € sign over a word: Cheap, Moderate,
  Pricey, Luxury, with a check mark while on; the last one stays on), both only while a
  switched-on provider gives them, **Hide Places With Hints** (a switch,
  off by default), **Reset Filters** with Undo. Changes
  apply to list and pins at once. When the filters hide every place
  found, the list says "No Matching Places" with **Show Filters**.
- **Place**: pushed page with name, score badge (once the score is
  shown), raw rating and count, **About These Ratings** with one row per
  suspicion hint (neutral words that describe the numbers, no red and no
  warning style; left out without hints), histogram if available, price level ("€€"), address, status ("Open now",
  "Open as of 14:05" once the answer is 15 minutes old, "Open as of 21 Dec, 14:05" from the next day on), hours, distance, buttons "Open at <provider>" and "Directions" (`geo:`),
  favourite toggle; "Open in Google Maps" (text, no logo) in the header
  bar's menu **More** (`view-more-symbolic`), because a third text does
  not fit in the bottom bar at 360 px. A place several providers know:
  "Combined Rating" and "Ratings: 1,240 from 2 providers", then the group
  "Ratings by Provider" with one row each (its rating and count, its
  attribution, the link to its page); the bottom bar then has the
  star, "Open in Google Maps" and "Directions".
  What the provider lacks of opening hours, website and wheelchair access
  comes as a second group "From OpenStreetMap" at the end: the group title
  marks every value in it, an icon button beside the title opens the
  object on openstreetmap.org, and "© OpenStreetMap contributors, ODbL"
  stands below the rows (a caption label, not the group's description,
  whose dimming made the link too faint). The website row has an "Open
  Website" button.
- **Favourites**: pushed page from **Favourites**, the first entry of
  the main menu. One boxed list sorted by name: a star, the name, rating,
  count and category with the provider's attribution below, or why
  details are missing, the link to the provider's page, a chevron;
  without a position a remove button (Undo toast) instead of both; a
  banner with **Open Preferences** when a key is missing. Empty: status page with the star icon, "No
  Favourites", "Open a place and tap its star to keep it here". On the
  map a favourite's pin shows a star (accent colour) before the rating,
  also on its own pin when the filters hide it.
- **Preferences**: provider and key, the place search server, the switch
  "Details From OpenStreetMap" (names the server it asks and links to its operator), confidence weight (once the score is shown), style.

Desktop width (from 700 sp): `AdwBreakpoint` shows the list as a 360 px
sidebar beside the map instead of the bottom sheet.

# Texts

Single-sentence banners, toasts and status page descriptions end
without a period ("Switch on a rating provider to search", "No
provider is ready"); periods only between sentences.[^page-composition]
Secondary text and icons use the `dimmed` style class, not the
deprecated `dim-label`.

# Attribution

OSM attribution on the map (license term of the tiles); provider name
and logo-free text link on each result row and the place page.
