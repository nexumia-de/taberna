---
type: Decision Record
title: Place details come from Private.coffee's Overpass server
description: Firm decision of 2026-12-30 on issue #130 - the lookup of opening hours, website and wheelchair access asks overpass.private.coffee, whose operators allow any project, instead of overpass-api.de, whose operators discourage such apps; it stays on by default.
tags: [decision, openstreetmap, overpass, privacy, terms]
generated: { by: claude-code/2.1.355, at: 2026-12-30T18:30:00Z }
sources:
  - id: issue-130
    resource: https://github.com/nexumia-de/taberna/issues/130
    title: "Issue #130, Place details: the public Overpass server discourages apps like this one"
  - id: overpass-wiki
    resource: https://wiki.openstreetmap.org/wiki/Overpass_API
    title: OpenStreetMap Wiki, Overpass API, public instances (read 2026-12-30, revision 3137810)
---

# Status

Accepted (2026-12-30), decided by the firm on issue #130,[^issue-130] not
by the owner. Easy to undo: the server is one constant
(`SERVER_HOST` in `places/overpass.py`), the default one field
(`osm_details` in `store/settings.py`).

# Context

Up to v0.3.0 the place details asked `overpass-api.de`. Its operators
"strongly" discourage apps that only use OpenStreetMap data
([quotes](../data-sources.md#place-details-overpass)).

# Decision

- The app asks `overpass.private.coffee`: "Feel free to use our service
  in any project, there is no rate limit in place."[^overpass-wiki]
- The lookup stays **on by default**, and the stored switch keeps its
  value: who switched it off keeps it off. The request holds as little as
  before (the place's position), and the details help most users.
- The Preferences name the new server and link to its operator's page.

Other instances in the wiki's list[^overpass-wiki]:

| Instance | Why not |
|---|---|
| VK Maps | allows any project too, but the positions of viewed places would go to a large Russian advertising company |
| OpenStreetMap France | reserved for contributing to OpenStreetMap |
| Geofabrik, Tracestrack, Overspan | payment required |
| NextGIS, MapLark, Mapsource, Overpass.ch, FairwayMapper | every user would need an account and a key |
| dresel.systems and other regional ones | no single address for the whole world |

Off by default, or a server the user enters, was the fallback while no
server allowed the app; few users would find it.

# Consequences

- Neither a live answer nor the operator's own pages could be checked in
  the cloud environment; #132 does that. If the server does not answer,
  the place page stays as it is without the group.
- If the app ever has many users, the firm has to tell the operators
  first, as they ask.

[^issue-130]: Issue #130
[^overpass-wiki]: OpenStreetMap Wiki, Overpass API, public instances
