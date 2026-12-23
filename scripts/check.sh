#!/usr/bin/env bash
# The test and lint steps of this app's CI, in one command: run it before
# every push. The test job of .github/workflows/tests.yml calls it, so
# both run the same.
#
# Usage: scripts/check.sh [PYTEST-ARGUMENT...]
#
# Needs Docker: the checks run in the image below on every host, because
# the result list needs libadwaita 1.6 and Ubuntu 24.04 (cloud hosts, CI
# runners) has 1.5. Fetches phosh-toolkit at the commit the Flatpak
# manifest pins into .phosh-toolkit/ (ignored by Git), so the tests run
# against the code the app ships, not the toolkit's main.
# After phosh-toolkit's examples/check.sh; the container is Taberna's own
# (docs/dependencies.md#the-check-command).
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

# The only place of the image; how to move it: docs/dependencies.md.
base=ubuntu:26.04@sha256:a8417def3fc37c2d8cf513fe69ef871d415a45a27847779fae461c5047710edd
packages=(
  python3-pytest=9.0.2-4 python3-gi gir1.2-gtk-4.0 gir1.2-adw-1
  gir1.2-soup-3.0 gir1.2-shumate-1.0
  xvfb xauth dbus appstream desktop-file-utils
)

toolkit=.phosh-toolkit
manifest=$(echo de.nexumia.*.yml)
pin() { sed -n "/- name: phosh-toolkit/,/commit:/s/^ *$1: *//p" "$manifest"; }
url=$(pin url)
commit=$(pin commit)
if [[ ! $commit =~ ^[0-9a-f]{40}$ ]]; then
  echo "check: no phosh-toolkit commit in $manifest" >&2
  exit 1
fi
# A Git hook in a linked worktree inherits GIT_DIR, which wins over "git -C".
# shellcheck disable=SC2046  # a list of names
unset $(git rev-parse --local-env-vars)
# One run at a time prepares the checkout, under a lock on its folder.
mkdir -p "$toolkit"
exec 9<"$toolkit"
flock 9
# A repository of its own first: without a complete one, "git -C" would
# act on the app's.
git rev-parse --resolve-git-dir "$toolkit/.git" >/dev/null 2>&1 ||
  git init -q "$toolkit"
git -C "$toolkit" cat-file -e "$commit^{commit}" 2>/dev/null ||
  git -C "$toolkit" fetch -q --depth 1 "$url" "$commit"
# Only when needed: another run may be testing with these files.
if [[ $(git -C "$toolkit" rev-parse -q --verify HEAD) != "$commit" ||
      -n $(git -C "$toolkit" status --porcelain) ]]; then
  git -C "$toolkit" checkout -q --force --detach "$commit"
fi
exec 9<&-

if ! docker info >/dev/null 2>&1; then
  echo "check: needs a running Docker daemon for $base." >&2
  echo "check: on a cloud host start it with: (dockerd >/tmp/dockerd.log 2>&1 &)" >&2
  exit 1
fi

# The packages are a layer of a local image: Docker keeps it, so only the
# first run on a host waits for apt.
echo "check: preparing the image (first run: about a minute)"
# apt-install.sh calls sudo up to toolkit v0.18.0; the image has none.
image=$(docker build --quiet --file - "$toolkit/scripts" <<EOF
FROM $base
SHELL ["bash", "-euo", "pipefail", "-c"]
COPY apt-install.sh /tmp/
RUN sudo() { "\$@"; }; export -f sudo; /tmp/apt-install.sh ${packages[*]}
EOF
)

# In the container, as root. The repository is mounted read-only, so a run
# leaves nothing behind and the tests cannot change the checkout.
run=(docker run --rm --init --volume "$PWD:/app:ro" --workdir /app
  --env PYTHONDONTWRITEBYTECODE=1 --env PYTHONPATH="$toolkit/lib"
  --env PHOSH_TOOLKIT_TEST_KEYRING=memory "$image")

# Checks
"${run[@]}" "$toolkit/scripts/precheck.sh"
"${run[@]}" dbus-run-session -- xvfb-run -a \
  /usr/bin/python3 -m pytest -p no:cacheprovider -v "$@"
echo "check: passed."
