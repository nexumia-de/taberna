"""OpenStreetMap's attribution under data that comes from it."""

from gi.repository import GLib, Gtk

from taberna.places import nominatim


def osm_attribution(licence: str = "") -> Gtk.Label:
    """"© OpenStreetMap contributors" with the link to the copyright page,
    then the licence's name where one is given."""
    text = f'<a href="{nominatim.ATTRIBUTION_URI}">{GLib.markup_escape_text(nominatim.ATTRIBUTION)}</a>'
    if licence:
        text += f", {GLib.markup_escape_text(licence)}"
    return Gtk.Label(label=text, use_markup=True, halign=Gtk.Align.END, css_classes=["caption"])
