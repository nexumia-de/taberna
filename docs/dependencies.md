---
type: Concept
title: Dependencies
description: Modules in Taberna's Flatpak with version and licence.
tags: [dependencies, licences, flatpak]
generated: { by: claude-code/2.1.330, at: 2026-12-01T01:30:00Z }
---

# Modules

| Module | Version | Licence | Updates |
|---|---|---|---|
| `phosh-toolkit` | v0.9.1 | GPL-3.0-or-later | `x-checker-data` (git tag) |
| `taberna` | this repository | AGPL-3.0-or-later | – |

`phosh-toolkit` provides `feedback` (Report a Problem) and `release_notes`
("What's New" in the About dialog); its licence text is installed to
`/app/share/licenses/de.nexumia.Taberna/phosh-toolkit/`. The `test` job
reads the commit from the manifest and checks out the same one, so the
update check's manifest bump also moves the tests. `feedback` fills in the
issue forms in `.github/ISSUE_TEMPLATE/` (`bug.yml`: `what`, `version`,
`device`; `feature.yml`: `problem`).

Planned for M1: `libshumate` and `protobuf-c` from
`toolkit/flatpak/libshumate.yml` (git submodule). Both are compatible
with AGPL-3.0-or-later.

Development only, not in the Flatpak: `python3-pytest` 7.4.4-1 (MIT)
from Ubuntu 24.04, pinned in the `test` job in
`.github/workflows/tests.yml`. No bot updates it: the version in Ubuntu's
release pocket never changes, and when the runner moves to a newer Ubuntu
the install fails until the pin is updated.

Development only, not in the Flatpak: `python3-pytest` 7.4.4-1 (MIT)
from Ubuntu 24.04, pinned in the `test` job in
`.github/workflows/tests.yml`. No bot updates it: the version in Ubuntu's
release pocket never changes, and when the runner moves to a newer Ubuntu
the install fails until the pin is updated.

Runtime: `org.gnome.Platform` 51 (GTK4, libadwaita, PyGObject,
libportal).
