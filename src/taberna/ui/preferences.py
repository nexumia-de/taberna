"""The Preferences dialog; the rows come with the style (#9) and the provider key (#19)."""

from gi.repository import Adw


def present(parent) -> Adw.PreferencesDialog:
    dialog = Adw.PreferencesDialog()
    dialog.add(Adw.PreferencesPage())
    dialog.present(parent)
    return dialog
