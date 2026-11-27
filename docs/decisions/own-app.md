---
type: Decision Record
title: Own app on libshumate instead of a fork
description: Taberna is a new Python/GTK4 app using libshumate rather than a fork of GNOME Maps, Pure Maps or Organic Maps.
tags: [decision, architecture]
generated: { by: claude-code/2.1.330, at: 2026-11-27T12:00:00Z }
---

# Status

Accepted (2026-11-27) by the owner: asked whether to fork an existing
Phosh maps app or build one, chose to build "Taberna".

# Context

- GNOME Maps (GJS, GTK4, adaptive) is the only good native maps app for
  Phosh, but large and built around routing; upstream removed its
  Foursquare integration, so rating features would stay a permanent
  downstream patch set.
- Pure Maps is Qt/Kirigami; Organic Maps/CoMaps and OsmAnd target
  Android/iOS, their Linux builds are desktop apps.

# Decision

New app in Python with GTK4/libadwaita, the map through libshumate (the
widget GNOME Maps uses) from phosh-toolkit's shared Flatpak module,
location and style from `phosh_toolkit`.

# Consequences

- Small codebase with one job; no upstream to follow.
- Routing, offline maps and search by address stay with other apps;
  Taberna hands over via `geo:`.
