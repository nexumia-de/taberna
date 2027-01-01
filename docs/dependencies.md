---
type: Concept
title: Dependencies
description: Modules in Taberna's Flatpak with version and licence.
tags: [dependencies, licences, flatpak]
generated: { by: claude-code/2.1.358, at: 2027-01-01T21:15:00Z }
---

# Modules

| Module | Version | Licence | Updates |
|---|---|---|---|
| `libshumate` | 1.7.1 | LGPL-2.1-or-later | from `toolkit/flatpak/libshumate.yml` (the toolkit's update check) |
| `protobuf-c` | 1.5.2 | BSD-2-Clause | from `toolkit/flatpak/libshumate.yml` (nested module) |
| `phosh-toolkit` | v0.33.0 | GPL-3.0-or-later | `x-checker-data` (git tag) |
| `taberna` | this repository | AGPL-3.0-or-later | – |

`phosh-toolkit` provides `feedback` (Report a Problem), `release_notes`
("What's New" in the About dialog) and `whats_new` (the toast
and dialog [after an update](architecture.md#after-an-update)); its
licence text is installed to
`/app/share/licenses/de.nexumia.Taberna/phosh-toolkit/`. The package is
installed by the toolkit's own `scripts/install-lib.sh`, which knows its
files ([toolkit usage](https://github.com/nexumia-de/phosh-toolkit/blob/main/docs/toolkit-usage.md#3c-shared-python-package));
it exists from v0.29.0 on, so never pin an older tag. `scripts/check.sh`
reads the commit from the manifest and fetches the same one, so the
update check's manifest bump also moves the tests. `feedback` fills in the
issue forms in `.github/ISSUE_TEMPLATE/` (`bug.yml`: `what`, `version`,
`device`; `feature.yml`: `problem`).

`libshumate` is the map widget (GTK 4, raster tiles, touch gestures) and
`protobuf-c` its dependency for vector tiles; neither is in
`org.gnome.Platform`. The manifest lists
`toolkit/flatpak/libshumate.yml`, which installs their licence texts to
`/app/share/licenses/de.nexumia.Taberna/libshumate/` and `…/protobuf-c/`.
`toolkit/` is a git submodule of phosh-toolkit at the commit the
`phosh-toolkit` module pins (v0.33.0): when the module moves to a new tag,
move the submodule in the same pull request
(`git -C toolkit checkout <tag>`). Both modules are compatible with
AGPL-3.0-or-later (licence texts read from the libshumate 1.7.0 tarball:
`COPYING` is LGPL-2.1). libsoup 3, used for the tile download, comes from
the runtime.

Development only, not in the Flatpak: `gir1.2-shumate-1.0` for the tests
(they run against the distribution's libshumate, the Flatpak has 1.7.1)
and `python3-pytest` 9.0.2-4 (MIT), both from Ubuntu 26.04.

Runtime: `org.gnome.Platform` 51 (GTK4, libadwaita, PyGObject,
libportal).

# Updates of the workflows

Dependabot (`.github/dependabot.yml`) proposes new versions of the
GitHub Actions and of phosh-toolkit's reusable workflows once a week. It
skips releases younger than three days; phosh-toolkit is exempt, because
it is our own and tagged more often than that
([why](https://github.com/nexumia-de/phosh-toolkit/blob/main/docs/dependency-updates.md#dependabots-waiting-time)).
Third-party actions keep the wait.

# The check command

`scripts/check.sh` is what the `test` job runs and what to run before
every push ([why](https://github.com/nexumia-de/phosh-toolkit/blob/main/docs/check-command.md)).
It fetches phosh-toolkit at the manifest's commit into `.phosh-toolkit/`
(ignored by Git), installs the packages into a local Docker image and
runs the metadata checks and the tests in it. Docker keeps the image, so
only the first run on a host waits for apt.

- **Why a container:** the bottom sheet of the result list needs
  libadwaita 1.6; the CI runners and cloud hosts are Ubuntu 24.04 with
  1.5. The container has 1.9.
- **Why Ubuntu 26.04** and not Debian trixie, which the job used until
  2026-12-23: the cloud environment blocks `deb.debian.org` and allows
  `archive.ubuntu.com`, so only this image gives a session and CI the
  same result.
- **Docker on a cloud host** is installed but not running; the script
  then stops and names the command that starts it.
- **Pins:** the image by digest and pytest by version, both only in the
  script. No bot updates them: the version in Ubuntu's release pocket
  never changes. To move the digest, take `docker-content-digest` of
  `https://registry-1.docker.io/v2/library/ubuntu/manifests/26.04` (as
  for the checker image in phosh-toolkit's dependency updates).

# The tests in the shipped runtime

CI also runs the tests inside the built Flatpak, on the GTK, libadwaita,
Python and libshumate users get: the jobs *Tests in the runtime (x86_64)*
and *(aarch64)* of `.github/workflows/flatpak.yml`
(`runtime-tests: require`). A failure there fails *Flatpak OK*, which the
ruleset requires. `scripts/check.sh` does not run them, because they need
the built app. With the app installed from the same commit:

```sh
../phosh-toolkit/scripts/test-in-runtime.sh de.nexumia.Taberna
```

How it works and what tests trip over there:
[runtime tests](https://github.com/nexumia-de/phosh-toolkit/blob/main/docs/runtime-tests.md).
A test that needs something only the host has is skipped there with the
reason; none needs that so far.
