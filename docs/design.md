---
type: Concept
title: Design
description: Taberna's screens at 360×720, accent colour and attribution placement.
tags: [design, ui]
generated: { by: claude-code/2.1.330, at: 2026-12-01T15:00:00Z }
---

# Accent colour

Terracotta `#b4472c` with white text, in `data/style.css`. Chosen
for food and markets; to be checked against the other apps' accents
and for contrast in light and dark before M1.

# Screens (phone)

- **Main**: map fills the window; header bar with title, search and
  main menu; a bottom sheet with the result list that can be pulled up
  (thumb reach). Filter button and "My Location" in the bottom bar:
  "My Location" is an icon button (`find-location-symbolic`) at the end
  of the bar; the own position is a dot in the accent colour inside a
  circle of the fix's accuracy; a refusal shows a toast.
- **Filters**: pushed page with category, minimum rating (stepped
  slider 3.0–4.8), minimum count (0, 10, 20, 50, 100, 500), open now,
  sort (score, rating, count, distance).
- **Place**: pushed page with name, score badge, raw rating and count,
  histogram if available, address, hours, distance, buttons "Open at
  <provider>" and "Directions" (`geo:`), favourite toggle.
- **Preferences**: provider and key, confidence weight, style.

Desktop width: `AdwBreakpoint` shows the list as a sidebar beside the
map instead of the bottom sheet.

# Attribution

OSM attribution on the map (license term of the tiles); provider name
and logo-free text link on each result row and the place page.
