---
type: Concept
title: Dependencies
description: Modules in Taberna's Flatpak with version and licence.
tags: [dependencies, licences, flatpak]
generated: { by: claude-code/2.1.330, at: 2026-11-27T12:00:00Z }
---

# Modules

| Module | Version | Licence | Updates |
|---|---|---|---|
| `taberna` | this repository | AGPL-3.0-or-later | – |

Planned for M1: `libshumate` and `protobuf-c` from
`toolkit/flatpak/libshumate.yml` (git submodule), and `phosh-toolkit`
(GPL-3.0-or-later). All are compatible with AGPL-3.0-or-later.

Development only, not in the Flatpak: `python3-pytest` (MIT) from
Ubuntu 24.04, installed by the `test` job in `.github/workflows/tests.yml`.

Runtime: `org.gnome.Platform` 51 (GTK4, libadwaita, PyGObject,
libportal).
