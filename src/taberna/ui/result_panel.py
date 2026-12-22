"""Where the result list sits: a bottom sheet over the map on the phone,
a sidebar beside it on the desktop.

One `AdwMultiLayoutView` holds both layouts; the window's breakpoint
(`WIDE`) switches `layout-name`. Collapsed, the sheet shows the number of
places and the first one; it appears with the first search.
"""

from gi.repository import Adw, Gtk, Pango

from taberna.ui.results import ResultList

SHEET, SIDEBAR = "sheet", "sidebar"
# A phone in landscape or a desktop window: the list beside the map.
WIDE = "min-width: 700sp"
SIDEBAR_WIDTH = 360


class ResultPanel(Adw.Bin):
    def __init__(self, map_widget: Gtk.Widget, results: ResultList) -> None:
        """`map_widget` has `set_bottom_inset(pixels)` like `MapView`."""
        super().__init__()
        self.results = results
        self.title = Gtk.Label(css_classes=["heading"], xalign=0, ellipsize=Pango.EllipsizeMode.END)
        self.subtitle = Gtk.Label(
            css_classes=["caption", "dimmed"], xalign=0, ellipsize=Pango.EllipsizeMode.END
        )
        # Not dimmed: the providers' terms ask for a clear attribution.
        self.attribution = Gtk.Label(css_classes=["caption"], xalign=0, wrap=True)
        bar = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            valign=Gtk.Align.CENTER,
            height_request=44,
            margin_start=18,
            margin_end=18,
            margin_top=6,
            margin_bottom=6,
        )
        bar.append(self.title)
        bar.append(self.subtitle)
        bar.append(self.attribution)
        self.sheet = Adw.BottomSheet(
            content=Adw.LayoutSlot(id="map"),
            sheet=Adw.LayoutSlot(id="list"),
            bottom_bar=bar,
            reveal_bottom_bar=False,
            can_open=False,
        )
        self.split = Adw.OverlaySplitView(
            content=Adw.LayoutSlot(id="map"),
            sidebar=Adw.LayoutSlot(id="list"),
            min_sidebar_width=SIDEBAR_WIDTH,
            max_sidebar_width=SIDEBAR_WIDTH,
        )
        self.view = Adw.MultiLayoutView()
        self.view.add_layout(Adw.Layout(name=SHEET, content=self.sheet))
        self.view.add_layout(Adw.Layout(name=SIDEBAR, content=self.split))
        self.view.set_child("map", map_widget)
        self.view.set_child("list", results)
        self.view.set_layout_name(SHEET)
        self.set_child(self.view)
        self._map = map_widget
        # The collapsed sheet lies over the map: its attribution and scale move up.
        self.sheet.connect("notify::bottom-bar-height", lambda *_: self._inset())
        self.view.connect("notify::layout-name", lambda *_: self._inset())
        results.connect("changed", lambda *_: self._update())
        self._update()

    @property
    def wide(self) -> bool:
        return self.view.get_layout_name() == SIDEBAR

    def show_map(self) -> None:
        """After a row was chosen: on the phone the sheet goes down, so the pin shows."""
        if not self.wide:
            self.sheet.set_open(False)

    def _inset(self) -> None:
        self._map.set_bottom_inset(0 if self.wide else self.sheet.get_bottom_bar_height())

    def _update(self) -> None:
        title, subtitle = self.results.summary()
        self.title.set_label(title)
        self.subtitle.set_label(subtitle)
        self.subtitle.set_visible(bool(subtitle))
        attribution = self.results.attributions()
        self.attribution.set_label(attribution)
        self.attribution.set_visible(bool(attribution))
        self.sheet.update_property([Gtk.AccessibleProperty.LABEL], [". ".join(t for t in (title, subtitle, attribution) if t)])
        started = self.results.state != "empty"
        self.sheet.set_reveal_bottom_bar(started)
        self.sheet.set_can_open(started)
        if not started:
            self.sheet.set_open(False)
