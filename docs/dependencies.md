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
| `libshumate` | 1.7.0 | LGPL-2.1-or-later | from `toolkit/flatpak/libshumate.yml` (the toolkit's update check) |
| `protobuf-c` | 1.5.2 | BSD-2-Clause | from `toolkit/flatpak/libshumate.yml` (nested module) |
| `phosh-toolkit` | v0.10.0 | GPL-3.0-or-later | `x-checker-data` (git tag) |
| `taberna` | this repository | AGPL-3.0-or-later | – |

`phosh-toolkit` provides `feedback` (Report a Problem) and `release_notes`
("What's New" in the About dialog); its licence text is installed to
`/app/share/licenses/de.nexumia.Taberna/phosh-toolkit/`. The `test` job
reads the commit from the manifest and checks out the same one, so the
update check's manifest bump also moves the tests. `feedback` fills in the
issue forms in `.github/ISSUE_TEMPLATE/` (`bug.yml`: `what`, `version`,
`device`; `feature.yml`: `problem`).

`libshumate` is the map widget (GTK 4, raster tiles, touch gestures) and
`protobuf-c` its dependency for vector tiles; neither is in
`org.gnome.Platform`. The manifest lists
`toolkit/flatpak/libshumate.yml`, which installs their licence texts to
`/app/share/licenses/de.nexumia.Taberna/libshumate/` and `…/protobuf-c/`.
`toolkit/` is a git submodule of phosh-toolkit at the commit the
`phosh-toolkit` module pins (v0.10.0): when the module moves to a new tag,
move the submodule in the same pull request
(`git -C toolkit checkout <tag>`). Both modules are compatible with
AGPL-3.0-or-later (licence texts read from the libshumate 1.7.0 tarball:
`COPYING` is LGPL-2.1). libsoup 3, used for the tile download, comes from
the runtime.

Development only, not in the Flatpak: `gir1.2-shumate-1.0` for the tests
(the tests run against the distribution's libshumate, the Flatpak has 1.7), `python3-pytest` 7.4.4-1 (MIT)
from Ubuntu 24.04, pinned in the `test` job in
`.github/workflows/tests.yml`. No bot updates it: the version in Ubuntu's
release pocket never changes, and when the runner moves to a newer Ubuntu
the install fails until the pin is updated.

Runtime: `org.gnome.Platform` 51 (GTK4, libadwaita, PyGObject,
libportal).
