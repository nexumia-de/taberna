"""The Preferences dialog: rating providers with their keys, and the style."""

from collections.abc import Sequence

from gi.repository import Adw, GObject
from phosh_toolkit.style import style_row

from taberna.places.provider import Provider
from taberna.store import usage
from taberna.store.keys import ProviderKeys
from taberna.store.settings import Store
from taberna.ui.provider_key import ProviderKeyGroup


def present(
    parent, store: Store, providers: Sequence[Provider], keys: ProviderKeys
) -> Adw.PreferencesDialog:
    dialog = Adw.PreferencesDialog()
    page = Adw.PreferencesPage()
    enabled = set(store.load().providers)
    focus = None
    if providers:
        group = Adw.PreferencesGroup(
            title="Rating Providers",
            description="Each search asks every provider that is on. "
            "Their results stay apart: each list shows one provider's ratings.",
        )
        page.add(group)
        key_groups = []
        for provider in providers:
            switch = Adw.SwitchRow(
                title=provider.name,
                subtitle=usage_text(store, provider),
                active=provider.id in enabled,
            )
            switch.connect(
                "notify::active",
                lambda row, _pspec, p=provider: store.set_provider_enabled(p.id, row.get_active()),
            )
            group.add(switch)
            if provider.requires_key:
                key_group = ProviderKeyGroup(provider, keys, dialog.add_toast)
                switch.bind_property("active", key_group, "visible", GObject.BindingFlags.SYNC_CREATE)
                key_groups.append(key_group)
            focus = focus or switch
        for key_group in key_groups:
            page.add(key_group)
    appearance = Adw.PreferencesGroup(title="Appearance")
    appearance.add(style_row(store.load().style, store.set_style))
    page.add(appearance)
    dialog.add(page)
    # No text field focused when the page opens (on-screen keyboard).
    if focus is not None:
        dialog.set_focus(focus)
    dialog.present(parent)
    return dialog


def usage_text(store: Store, provider: Provider) -> str:
    free = getattr(provider, "free_searches_per_month", None)
    if free is None:
        return provider.attribution
    used = store.searches_this_month(provider.id)
    left = usage.allowance_left(used, free)
    return f"{used} of {free} free searches used this month, {left} left"
