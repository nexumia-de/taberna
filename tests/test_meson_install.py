"""meson.build installs every file of the taberna package.

The tests run from the source tree, so a module that meson does not
install only fails in the Flatpak (issue #64).
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "src" / "taberna"
# Written by configure_file() as config.py, not by install_sources().
CONFIGURED = {"config.py.in"}

INSTALL_SOURCES = re.compile(r"python\.install_sources\((.*?)\)", re.S)
QUOTED = re.compile(r"'([^']*)'")
SUBDIR = re.compile(r"subdir:\s*'([^']*)'")
# A commented-out path is not installed; no path in meson.build has a '#'.
COMMENT = re.compile(r"#[^\n]*")


def _installed():
    """Map each file meson installs from src/ to the subdir it goes to."""
    installed = {}
    meson = COMMENT.sub("", (ROOT / "meson.build").read_text())
    for call in INSTALL_SOURCES.findall(meson):
        subdir = SUBDIR.search(call).group(1)
        for path in QUOTED.findall(SUBDIR.sub("", call)):
            installed[path] = subdir
    return installed


def _package_files():
    return {
        path.relative_to(ROOT).as_posix()
        for path in PACKAGE.rglob("*")
        if path.is_file()
        and "__pycache__" not in path.parts
        and path.name not in CONFIGURED
    }


def test_every_package_file_is_installed():
    missing = _package_files() - _installed().keys()
    assert not missing, f"add to meson.build install_sources: {sorted(missing)}"


def test_every_installed_file_exists():
    gone = {path for path in _installed() if not (ROOT / path).is_file()}
    assert not gone, f"remove from meson.build: {sorted(gone)}"


def test_each_file_goes_to_its_package_directory():
    wrong = {
        path: subdir
        for path, subdir in _installed().items()
        if Path(path).parent.relative_to("src").as_posix() != subdir
    }
    assert not wrong, f"wrong subdir in meson.build: {wrong}"
