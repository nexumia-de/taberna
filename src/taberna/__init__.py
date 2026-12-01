"""Good Places (Taberna): find well-rated places on an OpenStreetMap map."""

try:
    from taberna.config import APP_ID, BUILD_LABEL
except ImportError:  # run from the source tree, config.py is not built
    APP_ID = "de.nexumia.Taberna"
    BUILD_LABEL = ""
VERSION = "0.0.0"
