"""The window: a desk with your monitor on it, a counter with every rice, and a panel for whatever you are changing.

It holds what is open (a page, a tab, an app, a review) and keeps the monitor,
the counter and the panel in step with the rice. What the pages and panels
show is in ui/pages/ and ui/panels/; applying and undoing is in ui/app.py.
"""

from __future__ import annotations

import time
from typing import Any, Callable

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, GLib, Gtk, Pango  # noqa: E402

from .. import APP_NAME  # noqa: E402
from .. import modules as M  # noqa: E402
from ..core import history  # noqa: E402
from ..core.state import Rice  # noqa: E402
from . import live, panels  # noqa: E402
from . import pen as P  # noqa: E402
from . import widgets as W  # noqa: E402
from .counter import HEIGHT as SHELF_HEIGHT  # noqa: E402
from .counter import Bowl, Face, RiceBox, Shelf  # noqa: E402
from .stage import Glow, Monitor, Pour  # noqa: E402

PAGES = (("look", "Look"), ("apps", "Apps"), ("rices", "Rices"), ("history", "History"))
TABS = (("colors", "Colours", "palette"), ("wallpaper", "Wallpaper", "image"), ("fonts", "Fonts", "font"), ("windows", "Windows", "window"),
        ("themes", "Themes", "folder"))
MENU = (("undo", "Undo the last change", "undo", "Ctrl Z"), ("snapshot", "Save a copy of my setup", "plus", ""),
        ("restore-original", "Go back to the original setup…", "shield", ""), ("refresh", "Look for apps again", "refresh", "F5"),
        ("keys", "Shortcuts", "keyboard", ""), ("tour", "Show me around", "sparkle", ""), ("about", "About LinuxRicer", "info", ""),
        ("quit", "Quit", "close", "Ctrl Q"))
# where the window can open; the names are the ones older settings files have
START = {"overview": ("look", "colors"), "colors": ("look", "colors"), "wallpaper": ("look", "wallpaper"), "fonts": ("look", "fonts"),
         "themes": ("look", "themes"), "rices": ("rices", ""), "backups": ("history", ""), "settings": ("settings", ""),
         "extensions": ("apps", "@ext"), "flatpak": ("apps", "@flat")}


class MainWindow(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title=APP_NAME, css_classes=["lr"])
        self.app = app
        self.page, self.tab = "", "colors"
        self.app_id: str | None = None  # the app that is open in the panel
        self.cat = "all"  # the group of apps on the wall; @ext and @flat are extensions and Flatpak apps
        self.job = None  # what is being reviewed
        self.busy, self.comparing, self.just_applied = False, False, False
        self.mix: Any = None  # taking parts of another rice
        self.change_id = ""  # the change that is open in the history
        self.folds: set[str] = set()  # lines that were opened stay open
        self.memory: dict[str, Any] = {}  # small choices inside panels: a tab, a search
        self._pages: dict[str, Any] = {}
        self._repaint_id, self._painted = 0, 0.0
        self._shelf_mode = ""
        self._panel_key: Any = None
        self._said = ""

        s = app.settings
        remembered = s.get("remember_window")
        self.set_default_size(*(int(s.get(k)) for k in ("window_width", "window_height")) if remembered else (1240, 820))
        if remembered and s.get("window_maximized"):
            self.maximize()
        self.set_size_request(360, 480)
        P.use_context(self)
        self._build()
        self._listen()
        page, more = START.get(s.get("start_page"), ("look", "colors"))
        if str(s.get("start_page")).startswith("cat:"):
            page, more = "apps", s.get("start_page")[4:]
        if page == "look":
            self.tab = more
        elif page == "apps":
            self.cat = more if more[0] == "@" or any(c.id == more for c in M.CATEGORIES) else "all"
        self.go(page)

    # ------------------------------------------------------------------ frame
    def _build(self) -> None:
        self.toasts = Adw.ToastOverlay()
        self.split = Adw.OverlaySplitView(sidebar_position=Gtk.PackType.END, min_sidebar_width=300, max_sidebar_width=364, sidebar_width_fraction=0.28,
                                          vexpand=True)
        self.pourer = Pour()
        root = Gtk.Overlay(child=W.vbox(self._header(), self.split))
        root.add_overlay(self.pourer)
        self.set_content(root)

        # the room: light on the wall, the page, and the shelf in front of it
        self.glow = Glow()
        self.monitor = Monitor(self.app, self._part, self.glow.set_wall)
        self.stack = Gtk.Stack(vexpand=True, hhomogeneous=False, vhomogeneous=False)
        self.stack.add_named(self.monitor, "stage")
        self.veil = W.Art(self._veil, 0, 190, can_target=False, valign=Gtk.Align.END)
        self.shelf = Shelf(self.app)
        self.shelf.set_valign(Gtk.Align.END)
        self.room = Gtk.Overlay(child=self.glow, vexpand=True)
        for o in (self.stack, self.veil, self.shelf):
            self.room.add_overlay(o)
        self.room.set_measure_overlay(self.stack, True)
        self.face = Face(self.rename)
        self.notice = Gtk.Revealer(transition_type=Gtk.RevealerTransitionType.SLIDE_DOWN)
        self.toasts.set_child(self.room)
        self.split.set_content(W.vbox(self.notice, self.toasts, self.face))

        # the side panel
        self.panel = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True)
        self.foot = Gtk.Box(css_classes=["lr-foot"], visible=False)
        self.split.set_sidebar(W.vbox(self.panel, self.foot, css=["lr-panel"]))

        for cond, small, short in (("max-width: 900sp", 1, False), ("max-width: 600sp", 2, False), ("max-height: 640px", 0, True),
                                   ("max-width: 900sp and max-height: 640px", 1, True), ("max-width: 600sp and max-height: 640px", 2, True)):
            bp = Adw.Breakpoint.new(Adw.BreakpointCondition.parse(cond))  # of those that hold, the last one counts
            bp.connect("apply", lambda _b, n=small, t=short: self._fit(n, t))
            bp.connect("unapply", lambda _b: self._fit(0, False))
            self.add_breakpoint(bp)
        self.narrow = self.tiny = self.short = False
        keys = Gtk.EventControllerKey()
        keys.connect("key-pressed", lambda _c, key, _code, _m: key == Gdk.KEY_Escape and self.job is not None and not self.busy and (self.cancel(), True)[1])
        self.add_controller(keys)

    def _header(self) -> Gtk.Widget:
        self.logo = Bowl(34, steam=False)
        self.brand = W.label(APP_NAME, "lr-title")
        brand = Gtk.Button(child=W.hbox(self.logo, self.brand, gap=10), css_classes=["lr-brand"], valign=Gtk.Align.CENTER)
        W.named(brand, APP_NAME)
        brand.connect("clicked", lambda *_: self.go("look"))
        nav = self.nav_row = Gtk.Box(spacing=6, css_classes=["lr-nav"], valign=Gtk.Align.CENTER)
        self.nav: dict[str, Gtk.ToggleButton] = {}
        for pid, name in PAGES:
            b = Gtk.ToggleButton(label=name)
            b.connect("clicked", lambda _b, p=pid: self.go(p))
            self.nav[pid] = b
            nav.append(b)
        self.find_words = W.hbox(Gtk.Label(label="Find anything"), W.label("Ctrl K", "lr-key"), gap=10)
        self.find = Gtk.Button(child=W.hbox(W.icon("search"), self.find_words, gap=9), css_classes=["lr-find"], valign=Gtk.Align.CENTER, tooltip_text="Find anything (Ctrl K)")
        W.named(self.find, "Find anything")
        self.find.connect("clicked", lambda *_: self.search())
        self.gear = Gtk.ToggleButton(child=W.icon("settings"), tooltip_text="Settings (Ctrl ,)", css_classes=["lr-round"], valign=Gtk.Align.CENTER)
        W.named(self.gear, "Settings")
        self.gear.connect("clicked", lambda *_: self.go("settings"))
        self.show_panel = Gtk.ToggleButton(child=W.icon("sliders"), tooltip_text="Show the panel", css_classes=["lr-round"], valign=Gtk.Align.CENTER, visible=False)
        W.named(self.show_panel, "Show the panel")
        self.show_panel.connect("toggled", lambda b: self.split.set_show_sidebar(b.get_active()))
        self.split.connect("notify::show-sidebar", lambda *_: self.show_panel.set_active(self.split.get_show_sidebar()))
        bar = self.bar = Gtk.CenterBox()
        bar.set_start_widget(W.hbox(Gtk.WindowControls(side=Gtk.PackType.START), brand, gap=4))
        bar.set_center_widget(nav)
        bar.set_end_widget(W.hbox(self.find, self.gear, self._menu(), self.show_panel, Gtk.WindowControls(side=Gtk.PackType.END), gap=6))
        self.head = W.vbox(bar, css=["lr-head"])
        return Gtk.WindowHandle(child=self.head)

    def _menu(self) -> Gtk.MenuButton:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, css_classes=["lr-menu"], width_request=290)
        pop = Gtk.Popover(child=box, has_arrow=False, css_classes=["lr-pop"], halign=Gtk.Align.END)
        self.menu: dict[str, Gtk.Button] = {}
        for what, name, glyph, key in MENU:
            b = Gtk.Button(child=W.hbox(W.icon(glyph), W.label(name, grow=True), W.label(key, "lr-key") if key else None, gap=12))
            W.named(b, name)

            def do(_b, what=what):
                pop.popdown()
                if what == "keys":
                    self.settings_at("keys")
                elif what == "tour":
                    from .dialogs import tour
                    tour(self)
                else:
                    self.app.activate_action(what, None)
            b.connect("clicked", do)
            self.menu[what] = b
            box.append(b)
        mb = Gtk.MenuButton(child=W.icon("menu"), popover=pop, tooltip_text="More", css_classes=["lr-round"], valign=Gtk.Align.CENTER, primary=True)
        W.named(mb, "More")
        return mb

    def _veil(self, pen: P.Pen, w: float, h: float) -> None:
        """The wall of apps ends softly behind the boxes."""
        c = W.ink(self, "c_wall")
        clear = c.copy()
        clear.alpha = 0
        pen.shade(0, 0, w, 90, [(0, clear), (1, c)], down=True)
        pen.fill(0, 90, w, h - 90, c)

    def _fit(self, small: int, short: bool) -> None:
        """Small windows: the panel slides in when you ask for it; low ones have no shelf. ``small``: 2 for a phone."""
        narrow, tiny = small > 0, small > 1
        if tiny != self.tiny:  # the pages get a row of their own, and the buttons of the counter too
            (self.head.remove if self.tiny else self.bar.set_center_widget)(self.nav_row if self.tiny else None)
            (self.head.append if tiny else self.bar.set_center_widget)(self.nav_row)
            self.nav_row.set_homogeneous(tiny)
            self.face.stack(tiny)
        self.narrow, self.tiny, self.short = narrow, tiny, short
        self.split.set_collapsed(narrow)
        self.split.set_show_sidebar(not narrow)
        self.show_panel.set_visible(narrow)
        self.find_words.set_visible(not narrow)
        self.brand.set_visible(not narrow)
        for on, css in ((narrow, "lr-narrow"), (tiny, "lr-tiny")):
            (self.add_css_class if on else self.remove_css_class)(css)
        self._dress()

    def _dress(self) -> None:
        """Bowl, shelf and light for this page and size."""
        p, bowl = self.page, self.app.settings.get("sidebar_palette")
        shelf = p in ("look", "apps", "history") and not self.short
        self.shelf.set_visible(shelf)
        self.shelf.set_bowl(bowl, 84 if self.narrow else 124)
        self.face.set_visible(p != "settings")
        self.veil.set_visible(p == "apps" and shelf)
        self.monitor.floor = SHELF_HEIGHT + 10 if shelf else 34
        self.monitor.queue_resize()
        self.glow.set_strength(0.62 if p in ("look", "history") else 0.2)

    # ---------------------------------------------------------- what it follows
    def _listen(self) -> None:
        app = self.app
        app.on("rice", self._rice)
        app.on("detected", self._found)
        app.on("backups", self._changes)
        app.on("themes", self._themes)
        app.on("fonts", self._fonts)
        app.on("drift", self._drift)
        app.on("style", lambda: (self.logo.queue_draw(), self.shelf.queue_draw(), self.monitor.queue_draw()))
        app.on("settings", self._setting)
        app.on("library", lambda: (self._fill_shelf(True), "rices" in self._pages and self._pages["rices"].fill(), self.repaint()))
        self.connect("close-request", self._on_close)
        self.connect("map", lambda *_: W.later(lambda: self.set_focus(None)))

    def _rice(self, what: str) -> None:
        if what == "rice" and not self.busy:  # another rice altogether, so everything in the panel is different
            W.later(self.refresh_panel)
        self.repaint()

    def _setting(self, key: str) -> None:
        if key in ("sidebar_palette", "*"):
            self._dress()
        if key in ("only_installed", "allow_system", "*"):
            self.refresh_page()
            self.refresh_panel()

    def _found(self) -> None:
        self.monitor.new.again()
        self.monitor.old.again()
        self.refresh_page()
        self.refresh_panel()
        self.repaint()

    def _themes(self) -> None:
        from .skin import forget_themes
        forget_themes()
        self.monitor.new.again()
        self.monitor.old.again()
        if self.page == "look" and self.tab == "themes":
            self.memory.pop("themes", None)
            self.refresh_panel()

    def _fonts(self) -> None:
        """A font is on its way, or here."""
        if self.page == "look" and self.tab == "fonts" and not self.app_id and self.job is None:
            W.later(self.fonts_again)
        elif self.page == "rices" and self.mix is None:
            self.about.show(self.about.data)
        self.repaint()

    def _changes(self) -> None:
        """Something was applied, undone or saved."""
        self.memory.pop("changes", None)
        if self.page == "history":
            self._fill_shelf(True)
            self.refresh_panel()
        self.repaint()

    def changes(self) -> list[history.Transaction]:
        """Copies and changes, the oldest first."""
        if "changes" not in self.memory:
            self.memory["changes"] = list(reversed(history.list_transactions()))
        return self.memory["changes"]

    # ----------------------------------------------------------------- routing
    def go(self, page: str) -> None:
        for pid, b in self.nav.items():
            b.set_active(pid == page)
        self.gear.set_active(page == "settings")
        if self.busy and page != "look":
            page = "look"
        if self.job is not None and page != "look":
            self.job = None
        if page == self.page:
            if page in ("look", "apps") and self.app_id:
                self.app_id = None
                self.refresh_panel()
            return
        if page != "rices":
            self.mix = None
        self.app_id = None
        self.comparing = False
        self.monitor.set_x(0)
        self.page = page
        self.monitor.touchable = page == "look"
        if page in ("look", "history"):
            self.stack.set_visible_child_name("stage")
        else:
            self._open_page(page)
        self._dress()
        self._fill_shelf()
        self._drift()
        self.refresh_panel()
        self._paint()

    def _open_page(self, page: str) -> None:
        if page not in self._pages:
            from .pages import build
            self._pages[page] = p = build(page, self)
            self.stack.add_named(p.widget, page)
        self._pages[page].shown()
        self.stack.set_visible_child_name(page)

    def refresh_page(self) -> None:
        p = self._pages.get(self.page)
        if p is not None:
            p.fill()

    def show_tab(self, tab: str) -> None:
        self.tab, self.app_id = tab, None
        if self.page != "look":
            self.go("look")
        else:
            self.refresh_panel()

    def open_app(self, mid: str, wall: bool = True) -> None:
        """One app in the panel. ``wall``: on the page with all of them."""
        if wall and self.page != "apps":
            self.cat = "all"
            self.go("apps")
        self.app_id = mid
        self.refresh_panel()
        if self.page == "apps":
            self._pages["apps"].mark(mid)
        self.split.set_show_sidebar(True)

    def open_cat(self, cat: str) -> None:
        self.cat, self.app_id = cat, None
        if self.page != "apps":
            self.go("apps")
        else:
            self._pages["apps"].fill()
            self.refresh_panel()

    def close_app(self) -> None:
        self.app_id = None
        self.refresh_panel()
        if self.page == "apps":
            self._pages["apps"].mark(None)

    def settings_at(self, section: str) -> None:
        self.go("settings")
        W.later(lambda: self._pages["settings"].jump(section))

    def show_change(self, txn_id: str) -> None:
        self.change_id = txn_id
        if self.page != "history":
            self.go("history")
        else:
            self._fill_shelf(True)
            self.refresh_panel()
            self._paint()

    def _part(self, part: str) -> None:
        """A click on something on the monitor."""
        skin = self.monitor.new.skin
        if part in ("terminal", "editor", "dock"):
            self.open_app(skin.part(part), wall=False)
        elif part == "bar":
            self.show_tab("windows") if not skin.here(skin.part("bar")) else self.open_app(skin.part("bar"), wall=False)
        else:
            self.show_tab({"icons": "themes"}.get(part, part))
        self.split.set_show_sidebar(True)

    def search(self) -> None:
        from .search import SearchDialog
        SearchDialog(self)

    # ------------------------------------------------------------------- panel
    def refresh_panel(self) -> None:
        """Make the panel again. It stays where it was scrolled to while it shows the same thing."""
        key = (self.page, self.tab, self.app_id, self.job is not None, self.cat, self.mix is not None, self.change_id)
        adj = self.panel.get_vadjustment()
        at = adj.get_value() if key == self._panel_key else 0.0
        self._panel_key = key
        body, foot = panels.build(self)
        body.add_css_class("lr-inside")
        self.panel.set_child(body)
        W.clear(self.foot)
        self.foot.set_visible(foot is not None)
        if foot is not None:
            foot.set_hexpand(True)
            self.foot.append(foot)
        if at:
            def back(*_a, tries=[0]):  # noqa: B006 - the new content gets its height a moment later
                tries[0] += 1
                adj.set_value(at)
                return adj.get_value() < at and tries[0] < 8
            self.panel.add_tick_callback(back)
        self.monitor.step_aside(self.page == "look" and self.job is None and not self.app_id and self.tab == "wallpaper")

    # ----------------------------------------------------------------- the rice
    def repaint(self) -> None:
        """Soon, and once for many changes: a slider sends more of them than can be drawn."""
        if not self._repaint_id:
            def go():
                self._repaint_id = 0
                self._paint()
                self._painted = time.monotonic()
                return False
            wait = 40 - (time.monotonic() - self._painted) * 1000
            self._repaint_id = GLib.timeout_add(int(wait), go) if wait > 1 else GLib.idle_add(go, priority=GLib.PRIORITY_HIGH_IDLE)

    def _paint(self) -> None:
        app, rice, now = self.app, self.app.rice, self.app.now
        if self.page == "history":
            self._paint_history()
            return
        self.monitor.set_opacity(1)
        if not self.busy:
            self.monitor.show(rice, now)
        self.logo.set_palette(rice.palette)
        self.shelf.bowl.set_palette(rice.palette)
        self.shelf.mark(rice.name, now.name if now else None)
        page = self._pages.get(self.page)
        if page is not None and hasattr(page, "paint"):
            page.paint()
        self._paint_face(rice, now, app.is_on_desktop())

    def _paint_face(self, rice: Rice, now: Rice | None, same: bool) -> None:
        if self.busy:
            sub = self._said
        elif same:
            sub = "On your desktop, checked and still as applied." if self.just_applied and not self.app.drifts else "This is on your desktop."
        else:
            self.just_applied = False
            coming = self.app.fonts.on_the_way
            sub = "Only on this screen so far." + (
                f" Getting {W.and_(coming)}…" if coming else f" Your desktop still has {now.name}." if now and now.name != rice.name else
                " Your desktop has it as it was before your changes." if now else "")
        n = sum(1 for m in self.app.targets_here() if self.app.module_on(m)) if self.app.env_ready else 0
        undo = same and any(t.kind != "snapshot" and not t.restored for t in self.changes())
        dark = rice.palette.dark
        sig = (self.page, same, self.busy, self.job is not None, self.comparing, n, undo, now is None, self.narrow, dark)
        acts: list[Gtk.Widget] = []
        if not self.busy:
            if self.job is None and self.mix is None:
                name, tip = ("Light", "This rice by day") if dark else ("Dark", "This rice by night")
                acts.append(W.round_button("sun" if dark else "moon", f"{name}: {tip.lower()}", self.app.other_half) if self.narrow else
                            W.button(name, self.app.other_half, "sun" if dark else "moon", "big", tip=tip))
            if undo and self.job is None:
                acts.append(W.button("Undo", self.app.undo_last, "undo", "big"))
            if not same and now is not None:
                b = Gtk.ToggleButton(css_classes=["lr-btn", "big"], active=self.comparing)
                W.fill_button(b, "Compare", "contrast")
                b.connect("clicked", lambda *_: self.compare())
                acts.append(b)
            if self.job is None:
                text = "Apply again" if same else f"Apply to {n} apps" if n and not self.narrow else "Apply"
                acts.append(W.button(text, self.app.apply_rice, "check" if same else "", "big", *(() if same else ("go",))))
        self.face.show(rice.name, sub, not self.busy, acts, sig)

    def _fill_shelf(self, again: bool = False) -> None:
        mode = "history" if self.page == "history" else "rices"
        if mode == self._shelf_mode and not again:
            return
        self._shelf_mode = mode
        if mode == "rices":
            groups = self.app.library.groups()
            self.shelf.fill([(name, [RiceBox(self.app, e.name, e.data, self._pick, name=e.name) for e in es]) for _id, name, es in groups],
                            [[e.shade for e in es] for _id, _n, es in groups])
            now = self.app.now
            self.shelf.mark(self.app.rice.name, now.name if now else None, jump=True)
        else:
            from .panels.history import box_of
            boxes = [box_of(self, t) for t in self.changes()]
            self.shelf.fill([("", boxes)], [], centred=True)
            if not any(t.id == self.change_id for t in self.changes()):
                self.change_id = self.changes()[-1].id if self.changes() else ""
            self.shelf.mark(self.change_id, jump=True)

    def _pick(self, box: RiceBox) -> None:
        entry = self.app.library.find(box.key)
        if entry is None or self.busy:
            return
        if self.mix is not None:
            self.mix.use(entry)
            return
        if self.job is not None:
            self.cancel()
        self.app.choose(entry.data, box)

    def pour(self, source: Gtk.Widget | None, change: Callable[[], Any]) -> None:
        """Do ``change`` and let the new look spread over the window from where you clicked."""
        def do():
            self.just_applied = False
            change()
            self.app.apply_app_style()
            self._paint()
            self.refresh_panel()
        self.pourer.over(self, source, do)

    def rename(self) -> None:
        def go(name: str) -> None:
            self.app.rice.name = name[:64]
            self.app.touch("name")
        W.ask_name(self, "Name this rice", "Only the name changes.", "Rename", self.app.rice.name, go)

    # ---------------------------------------------------------- compare, review
    def compare(self) -> None:
        if self.page != "look":
            self.go("look")
        self.comparing = not self.comparing
        self.monitor.sweep(50 if self.comparing else 0)
        self.repaint()

    def review(self, job) -> None:
        """Show what will change. Applying starts from there."""
        if self.page != "look":
            self.go("look")
        self.job, self.app_id, self.comparing = job, None, self.app.now is not None and not self.app.is_on_desktop()
        self.refresh_panel()
        self.repaint()
        self.split.set_show_sidebar(True)
        if self.comparing:
            self.monitor.sweep(50, 520)

    def cancel(self) -> None:
        self.job, self.comparing = None, False
        self.monitor.sweep(0, 320)
        self.refresh_panel()
        self.repaint()

    def apply_key(self) -> None:
        """Ctrl Enter: apply; in a review: yes, now."""
        if self.job is not None:
            if not self.busy:
                self.app.carry_out(self.job)
        else:
            self.app.apply_rice()

    # ----------------------------------------------------------------- applying
    def working(self, title: str) -> None:
        if self.busy:
            return
        self.busy, self._said = True, f"Applying {title}…"
        self.set_cursor(Gdk.Cursor.new_from_name("progress"))
        self.panel.set_sensitive(False)
        self.foot.set_visible(False)
        self.monitor.busy = True
        if self.page == "look" and self.app.now is not None and not self.app.is_on_desktop():
            self.monitor.sweep(100, 260)
        self._paint_face(self.app.rice, self.app.now, False)

    def progress(self, part: float, text: str) -> None:
        if not self.busy:
            return
        self._said = text
        self.face.sub.set_text(text)
        if self.monitor.x > 0:
            self.monitor.sweep(max(0.5, 100 * (1 - part)), 240)

    def worked(self, ok: bool) -> None:
        def finish():
            self.busy = self.monitor.busy = False
            self.monitor.set_x(0)
            self.job, self.comparing, self.just_applied = None, False, ok
            self.panel.set_sensitive(True)
            self.set_cursor(None)
            self.refresh_panel()
            self.repaint()
        if self.monitor.x > 0 and live.moving() and ok:
            self.monitor.sweep(0, 300, finish)
        else:
            finish()

    def back(self, change: Callable[[], Any]) -> None:
        """An undo: the earlier look comes back over the monitor from the left."""
        now = self.app.now
        if self.page != "look" or now is None or not live.moving() or self.app.is_on_desktop():
            change()
            self.refresh_panel()
            return
        self.monitor.old.show(now)
        self.monitor.busy = True

        def done():
            self.monitor.busy = False
            change()
            self._paint()
            self.monitor.set_x(0)
            self.refresh_panel()
        self.monitor.sweep(100, 700, done)

    # ------------------------------------------------------------------ history
    def _paint_history(self) -> None:
        from .panels.history import what
        t = next((t for t in self.changes() if t.id == self.change_id), None)
        if t is None:
            self.face.show("Nothing yet", "Copies of your setup and everything you apply show up here.", False, [], "empty")
            return
        _before, after = self.app.engine.looks.of(t)
        rice = Rice()
        if after is not None:
            rice.load_dict(after, trusted=True)
            self.monitor.show(rice, None)
            self.logo.set_palette(rice.palette)
            self.shelf.bowl.set_palette(rice.palette)
        self.shelf.mark(self.change_id)
        self.monitor.set_opacity(1 if after is not None else 0.35)
        acts = []
        if t.kind == "snapshot":
            acts = [W.button("Go back to the original" if t.original else "Go back to this", lambda: self.app.confirm_rollback(t), "undo", "big")]
        elif after is not None:
            acts = [W.button("Go back to this", lambda: self._again(after), "undo", "big")]
        self.face.show(rice.name if after is not None else t.title, what(t), False, acts, ("history", t.id, t.restored))

    def _again(self, look: dict) -> None:
        """An earlier look on the counter, and what putting it back would change."""
        self.app.choose(look)
        self.go("look")
        self.app.apply_rice()

    # --------------------------------------------------- changed on their own
    def _drift(self) -> None:
        found = self.app.drifts
        shown = bool(found) and self.page in ("look", "history")
        if shown:
            n = len(found)
            names = ", ".join(d.text for d in found[:3]) + (f" and {n - 3} more" if n > 3 else "")
            text = Gtk.Label(xalign=0, wrap=True, lines=2, ellipsize=Pango.EllipsizeMode.END, hexpand=True, use_markup=True,  # “Which?” has them all
                             label=f"<b>{'One thing' if n == 1 else f'{n} things'} changed on {'its' if n == 1 else 'their'} own:</b> {GLib.markup_escape_text(names)}")
            self.notice_text = text
            self.notice.set_child(W.hbox(W.icon("info"), text, W.button("Which?", self.which), W.button("Put back", self.app.repair, "", "go"),
                                         W.button("Keep them" if n > 1 else "Keep it", self.app.keep_drifts), gap=10, css=["lr-notice"]))
        self.notice.set_reveal_child(shown)

    def which(self) -> None:
        from .dialogs import drifts
        drifts(self)

    # ------------------------------------------------------------------ closing
    def _on_close(self, *_a) -> bool:
        s = self.app.settings
        if s.get("remember_window"):
            w, h = self.get_default_size()
            s.set("window_maximized", self.is_maximized(), save=False)
            if not self.is_maximized():
                s.set("window_width", w, save=False)
                s.set("window_height", h, save=False)
            s.save()
        try:
            self.app.rice.save()
        except (OSError, RuntimeError):  # RuntimeError: the timer holds the rice file
            pass
        return False
