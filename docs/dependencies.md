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

Development only, not in the Flatpak: `python3-pytest` 7.4.4-1 (MIT)
from Ubuntu 24.04, pinned in the `test` job in
`.github/workflows/tests.yml`. No bot updates it: the version in Ubuntu's
release pocket never changes, and when the runner moves to a newer Ubuntu
the install fails until the pin is updated.

Runtime: `org.gnome.Platform` 51 (GTK4, libadwaita, PyGObject,
libportal).
