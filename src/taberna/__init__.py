"""Good Places (Taberna): find well-rated places on an OpenStreetMap map."""

try:
    from taberna.config import APP_ID, BUILD_LABEL
except ImportError:  # run from the source tree, config.py is not built
    APP_ID = "de.nexumia.Taberna"
    BUILD_LABEL = ""
VERSION = "0.0.0"
# The nightly app is built from every push to main (phosh-toolkit
# docs/flatpak-workflow.md, "Release channels").
NIGHTLY = APP_ID.endswith(".Devel")
NAME = "Good Places (Nightly)" if NIGHTLY else "Good Places"
# About dialog, e.g. "0.0.0 (main · 0fe52ac)" for a nightly build.
VERSION_LABEL = f"{VERSION} ({BUILD_LABEL})" if BUILD_LABEL else VERSION
REPO = "nexumia-de/taberna"
REPO_URL = f"https://github.com/{REPO}"
# ASCII only: the build label's "·" is not valid in an HTTP header.
USER_AGENT = f"Taberna/{VERSION} (+{REPO_URL})"
# Voluntary support for development (phosh-toolkit docs/support.md).
SUPPORT_URL = "https://liberapay.com/suitably"
