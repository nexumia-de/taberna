"""The About dialog (phosh-toolkit docs/support.md and docs/feedback.md)."""

from pathlib import Path

from gi.repository import Adw, Gtk
from phosh_toolkit import feedback, release_notes

from taberna import APP_ID, NAME, REPO, REPO_URL, SUPPORT_URL, VERSION_LABEL

# Used when the app runs from the source tree, without installed metainfo.
SOURCE_METAINFO = Path(__file__).resolve().parents[3] / "data" / "de.nexumia.Taberna.metainfo.xml"


def build() -> Adw.AboutDialog:
    dialog = Adw.AboutDialog(
        application_name=NAME,
        application_icon=APP_ID,
        version=VERSION_LABEL,
        developer_name="suitably",
        website=REPO_URL,
        issue_url=feedback.issue_url(REPO, VERSION_LABEL),
        license_type=Gtk.License.AGPL_3_0,
        comments="Find well-rated restaurants and shops on a map.",
    )
    release_notes.add_to(dialog, APP_ID, SOURCE_METAINFO)
    dialog.add_link("Support Development", SUPPORT_URL)
    return dialog


def present(parent) -> Adw.AboutDialog:
    dialog = build()
    dialog.present(parent)
    return dialog
