"""The Preferences dialog: the provider key and the style."""

from gi.repository import Adw
from phosh_toolkit.style import style_row

from taberna.places.provider import Provider
from taberna.store.keys import ProviderKeys
from taberna.store.settings import Store
from taberna.ui.provider_key import ProviderKeyGroup


def present(
    parent, store: Store, provider: Provider | None, keys: ProviderKeys
) -> Adw.PreferencesDialog:
    dialog = Adw.PreferencesDialog()
    page = Adw.PreferencesPage()
    if provider is not None and provider.requires_key:
        group = ProviderKeyGroup(provider, keys, dialog.add_toast)
        page.add(group)
        # No text field focused when the page opens (on-screen keyboard).
        dialog.set_focus(group.link)
    appearance = Adw.PreferencesGroup(title="Appearance")
    appearance.add(style_row(store.load().style, store.set_style))
    page.add(appearance)
    dialog.add(page)
    dialog.present(parent)
    return dialog
