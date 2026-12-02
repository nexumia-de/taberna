"""The package identity agrees with the metadata files."""

import re
import xml.etree.ElementTree as ET
from pathlib import Path

import taberna

DATA = Path(__file__).resolve().parent.parent / "data"


def test_app_id():
    assert taberna.APP_ID == "de.nexumia.Taberna"
    assert (DATA / f"{taberna.APP_ID}.desktop").is_file()
    assert ET.parse(DATA / f"{taberna.APP_ID}.metainfo.xml").findtext("id") == taberna.APP_ID


def test_version_is_dotted_numbers():
    assert re.fullmatch(r"\d+\.\d+\.\d+", taberna.VERSION)


def test_user_agent_is_ascii_without_the_build_label():
    # The nightly's build label ("main · 0fe52ac") is not valid in a header.
    assert taberna.USER_AGENT.isascii()
    assert taberna.USER_AGENT == f"Taberna/{taberna.VERSION} (+https://github.com/nexumia-de/taberna)"
