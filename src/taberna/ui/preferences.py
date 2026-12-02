"""The Preferences dialog; the provider key row comes with #19."""

from gi.repository import Adw
from phosh_toolkit.style import style_row

from taberna.store.settings import Store


def present(parent, store: Store) -> Adw.PreferencesDialog:
    dialog = Adw.PreferencesDialog()
    page = Adw.PreferencesPage()
    appearance = Adw.PreferencesGroup(title="Appearance")
    appearance.add(style_row(store.load().style, store.set_style))
    page.add(appearance)
    dialog.add(page)
    dialog.present(parent)
    return dialog
