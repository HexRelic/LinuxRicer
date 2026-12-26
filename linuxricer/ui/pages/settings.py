"""Settings: day and night, this window, applying, safety, software, privacy, files, shortcuts, legal."""

from __future__ import annotations

import datetime as dt
import math
from typing import Any, Callable

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gtk  # noqa: E402

from ... import VERSION  # noqa: E402
from ...core import color as C  # noqa: E402
from ...core import fonts, legal, paths, schemes  # noqa: E402
from ...core import log as L  # noqa: E402
from ...core.palette import Palette  # noqa: E402
from ...core.state import Rice  # noqa: E402
from ...engine import daynight as DN  # noqa: E402
from .. import dialogs, style  # noqa: E402
from .. import pen as P  # noqa: E402
from .. import walls as WL  # noqa: E402
from .. import widgets as W  # noqa: E402
from ..counter import Tray  # noqa: E402

START_PAGES = (("overview", "Look"), ("wallpaper", "Look, wallpaper"), ("fonts", "Look, fonts"), ("themes", "Look, themes"), ("rices", "Rices"),
               ("cat:terminals", "Apps, terminals"), ("cat:desktop", "Apps, desktop"), ("backups", "History"))
KEYS = (("Ctrl K", "Find anything"), ("Ctrl Enter", "Apply"), ("Ctrl Z", "Undo the last change"), ("Ctrl ,", "Settings"), ("F5", "Look for apps again"),
        ("Ctrl Q", "Quit"))


class SettingsPage:
    def __init__(self, win) -> None:
        self.win, self.app, self.s = win, win.app, win.app.settings
        self.widget = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
        self.sections: dict[str, Gtk.Widget] = {}
        self.fill()
        self.app.on("settings", lambda k: k == "*" and self.fill())
        self.app.on("undone", self.fill)  # undo also takes back the day and night timer

    def shown(self) -> None:
        self.day.queue_draw()

    def fill(self) -> None:
        at = self.widget.get_vadjustment().get_value()
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, css_classes=["lr-set", "lr-wall"])
        for key, make in (("day", self._day), ("window", self._window), ("applying", self._applying), ("safety", self._safety), ("software", self._software),
                          ("privacy", self._privacy), ("files", self._files), ("keys", self._keys), ("about", self._about), ("legal", self._legal)):
            self.sections[key] = section = make()
            body.append(section)
        body.set_margin_top(28)
        body.set_margin_start(28)
        body.set_margin_end(28)
        body.set_margin_bottom(40)
        self.widget.set_child(Adw.Clamp(maximum_size=860, child=body))
        if at:
            W.later(lambda: self.widget.get_vadjustment().set_value(at))

    def jump(self, key: str) -> None:
        ok, r = self.sections[key].compute_bounds(self.sections["day"].get_parent())
        if ok:
            from ..stage import animate
            adj = self.widget.get_vadjustment()
            animate(self.widget, adj.get_value(), max(0, min(r.get_y() + 14, adj.get_upper() - adj.get_page_size())), 380, adj.set_value)

    # ------------------------------------------------------------- short words
    def _switch(self, key: str, name: str, sub: str = "", also: Callable[[bool], Any] | None = None) -> Gtk.Widget:
        return W.Switch(name, bool(self.s.get(key)), lambda v: (self.s.set(key, v), also and also(v)), sub)

    def _seg(self, key: str, name: str, choices, sub: str = "") -> Gtk.Widget:
        return W.field(name, W.Seg(choices, self.s.get(key), lambda v: self.s.set(key, v), name), sub)

    def _number(self, key: str, name: str, least: int, most: int, step: int, sub: str = "") -> Gtk.Widget:
        spin = Gtk.SpinButton.new_with_range(least, most, step)
        spin.set_value(float(self.s.get(key)))
        spin.set_valign(Gtk.Align.CENTER)
        spin.add_css_class("lr-field")
        W.named(spin, name)
        W.no_wheel(spin)
        spin.connect("value-changed", lambda w: self.s.set(key, int(w.get_value())))
        return W.hbox(W.vbox(W.label(name, wrap=True), W.label(sub, "lr-small", wrap=True) if sub else None, hexpand=True, gap=2), spin, gap=14, css=["lr-row"])

    @staticmethod
    def _line(name: str, sub: str, *tail: Gtk.Widget) -> Gtk.Widget:
        for t in tail:
            W.whole(t)
        if len(tail) > 1:
            tail = (W.Flow(*tail, valign=Gtk.Align.CENTER),)
        return W.hbox(W.vbox(W.label(name, wrap=True), W.label(sub, "lr-small", wrap=True) if sub else None, hexpand=True, gap=2, valign=Gtk.Align.CENTER), *tail, gap=8,
                      css=["lr-row"])

    # ---------------------------------------------------------- day and night
    def _day(self) -> Gtk.Widget:
        self.day = DayNight(self)
        return self.day

    # ------------------------------------------------------------- this window
    def _window(self) -> Gtk.Widget:
        s = self.s
        looks = [("rice", "Wear the rice"), ("default", "LinuxRicer's own"), ("system", "Like my system theme"), ("wildstyle", "Wildstyle (graffiti)")]
        looks += [(f"custom:{p.name}", f"Yours: {p.stem}") for p in style.custom_themes()]
        own = s.get("app_accent")
        colour = W.color_button(own if C.is_hex(own) else self.app.rice.palette.accent2, lambda c: s.set("app_accent", c), "My own accent colour")
        colour.set_visible(C.is_hex(own))

        def accent(v: str) -> None:
            colour.set_visible(v == "custom")
            c = colour.get_rgba()
            s.set("app_accent", C.from_rgbf(c.red, c.green, c.blue) if v == "custom" else v)

        def new() -> None:
            paths.ensure_app_dirs()
            dest, n = paths.APP_THEMES_DIR / "my-theme.css", 2
            while dest.exists():
                dest, n = paths.APP_THEMES_DIR / f"my-theme-{n}.css", n + 1
            dest.write_text((paths.DATA_ROOT / "app-theme-template.css").read_text(encoding="utf-8"), encoding="utf-8")
            self.fill()
            self.app.toast(f"{dest.name} is made from the template.", "Open folder", folder)

        def folder() -> None:
            paths.ensure_app_dirs()
            W.open_folder(self.win, paths.APP_THEMES_DIR)

        def reload() -> None:
            self.app.apply_app_style()
            self.fill()
            self.app.toast("Your window themes are read again.")
        seg = W.Seg((("system", "From those colours"), ("rice", "From my rice"), ("custom", "My own")), "custom" if C.is_hex(own) else own, accent, "Accent colour")
        seg.set_hexpand(True)
        return W.vbox(
            W.h2("This window"),
            W.field("Colours of LinuxRicer itself", W.pick(looks, s.get("app_theme"), lambda v: s.set("app_theme", v), "Colours of LinuxRicer itself")),
            self._seg("color_mode", "Light or dark", (("system", "Like the system"), ("light", "Light"), ("dark", "Dark")), "The rice decides while the window wears it"),
            W.field("Accent colour", W.hbox(seg, colour, gap=8)),
            self._seg("corner_style", "Corners", (("subtle", "Small"), ("rounded", "Round"), ("extra", "Very round"))),
            self._seg("density", "Spacing", (("comfortable", "Roomy"), ("compact", "Compact"))),
            self._seg("animations", "Movement", (("system", "Like the system"), ("on", "On"), ("off", "Off"))),
            self._switch("sidebar_palette", "Show the bowl on the counter"),
            self._line("Your own window themes", f"Plain CSS in {paths.home_rel(paths.APP_THEMES_DIR)}. Never run", W.button("New", new, "plus", "small"),
                       W.button("Open", folder, "folder", "small"), W.button("Reload", reload, "refresh", "small")))

    # ---------------------------------------------------------------- applying
    def _applying(self) -> Gtk.Widget:
        start = self.s.get("start_page")
        return W.vbox(
            W.h2("Starting and applying"),
            W.field("Open on", W.pick(START_PAGES, "overview" if start == "colors" else start, lambda v: self.s.set("start_page", v), "Open on")),
            self._switch("remember_window", "Remember the window's size"), self._switch("only_installed", "Hide apps I don't have"),
            self._switch("review_before_apply", "Show me what will change first", "Every file, setting and command. Recommended"),
            self._switch("show_diff", "With the lines that change"),
            self._switch("reload_apps", "Refresh open apps after applying", "Kitty, tmux, Waybar, Hyprland and others change at once"))

    # ------------------------------------------------------------------ safety
    def _safety(self) -> Gtk.Widget:
        def warn(on: bool) -> None:
            if not on:
                self.app.toast("Without copies, Undo can only remove new files and reset settings.")
        return W.vbox(
            W.h2("Safety"), self._switch("backups", "Keep a copy of every file before changing it", "Needed to undo everything", warn),
            self._number("backup_keep", "Changes to keep", 5, 500, 5),
            self._switch("snapshot_on_start", "Copy my whole setup when LinuxRicer opens", "Only when something is different from last time"),
            self._number("snapshot_keep", "Copies to keep", 1, 100, 1, "Your original setup is always kept"),
            self._seg("repair", "When something else changes my rice", (("ask", "Ask me"), ("auto", "Put it back"), ("off", "Leave it")),
                      "Checked when LinuxRicer opens. Right after you apply, changes are always put back once"),
            self._switch("allow_system", "Allow changes outside my own folder",
                         "The login screen, and the boot menu and splash if you tick them. You type your password each time, once per app"))

    def _software(self) -> Gtk.Widget:
        return W.vbox(
            W.h2("Software and fonts"), W.lead("Software only ever comes from your system's own store or Flathub."),
            self._seg("package_mode", "For things you don't have", (("show", "Show the command"), ("pkexec", "Install it, with my password"))),
            self._seg("flatpak_scope", "Flatpak apps and permissions", (("user", "Only for me"), ("system", "For everyone here"))),
            self._seg("get_fonts", "When a rice uses a font I don't have", (("auto", "Get it for me"), ("ask", "Ask me first"), ("off", "Keep my own font")),
                      "Free fonts only, from GitHub. Every file is checked before it is used, and nothing about you is sent"))

    # ----------------------------------------------------------------- privacy
    def _privacy(self) -> Gtk.Widget:
        def view() -> None:
            dialogs.sheet(self.win, "Log", W.code_view(L.read_tail() or "(empty)", 2000), 760)

        def clear() -> None:
            L.clear()
            self.app.toast("The log is empty.")
        told = (("eye", "Nothing is collected, ever", "No account, no statistics, no crash reports, no update checks."),
                ("shield", "Online only for what you pick", "The free fonts of a rice you choose (you can switch that off above), the tmux plugins, and software "
                 "through your package manager. Links open only when you click them."),
                ("terminal", "Code from the internet: off", "Only TPM and tmux-autoreload, at fixed and checked versions, if you switch them on."))
        return W.vbox(
            W.h2("Privacy"), *(W.hbox(W.icon(g, 18), W.vbox(W.label(t, wrap=True), W.label(d, "lr-small", wrap=True), hexpand=True, gap=2), gap=14, css=["lr-row"]) for g, t, d in told),
            self._switch("log_to_file", "Keep a log on this computer", paths.home_rel(paths.LOG_FILE)), self._switch("debug", "With more detail"),
            self._line("The log", "", W.button("Read it", view, "note", "small"), W.button("Empty it", clear, "trash", "small")))

    # ------------------------------------------------------------------- files
    def _files(self) -> Gtk.Widget:
        def folder(p) -> Gtk.Widget:
            return W.button("Open", lambda: W.open_folder(self.win, p), "folder", "small")

        def reset() -> None:
            self.s.reset()
            self.app.toast("Settings are as they came.")

        def fresh() -> None:
            self.app.previous = self.app.rice.to_dict()
            new = Rice()
            fit = self.app.fit(new)
            self.app.rice.load_dict(new.to_dict(), trusted=True)
            self.app.touch("rice")
            self.app.fonts.expect(fit)
            self.win.go("look")
            self.app.toast("A fresh rice.")
        return W.vbox(
            W.h2("Your files"), self._line("Settings", paths.home_rel(paths.APP_CONFIG), folder(paths.APP_CONFIG)),
            self._line("Your rices and wallpapers", paths.home_rel(paths.APP_DATA), folder(paths.APP_DATA)),
            self._line("Copies for undo", paths.home_rel(paths.BACKUP_DIR), folder(paths.BACKUP_DIR)),
            self._line("Fonts LinuxRicer got", paths.home_rel(fonts.FOLDER), folder(fonts.FOLDER)) if fonts.FOLDER.is_dir() else None,
            self._line("Start these settings over", "Your rice and copies stay", W.button("Reset settings", lambda: W.ask(
                self.win, "Start these settings over?", "LinuxRicer's own settings go back to how they came. Your rice and copies stay.", "Reset", reset, danger=True), "", "small")),
            self._line("Start a fresh rice", "Only in this window. Your desktop doesn't change", W.button("Start fresh", lambda: W.ask(
                self.win, "Start a fresh rice?", "Colours, fonts and choices in this window start over. Nothing on your desktop changes.", "Start fresh", fresh, danger=True), "", "small")))

    def _keys(self) -> Gtk.Widget:
        return W.vbox(W.h2("Shortcuts"), *(self._line(what, "", W.label(key, "lr-key")) for key, what in KEYS))

    def _about(self) -> Gtk.Widget:
        return W.vbox(W.h2("About"), self._line(f"LinuxRicer {VERSION}", "Free software by HexRelic, GNU GPL 3 or later",
                                                W.button("About", self.app.show_about, "info", "small")))

    def _legal(self) -> Gtk.Widget:
        lst = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, css_classes=["lr-list", "soft"])
        for name, sub, do in (
                (legal.DOCS["privacy"][0], "What stays on this computer, and your rights", lambda: dialogs.legal_doc(self.win, "privacy")),
                (legal.DOCS["terms"][0], "Warranty, liability and your responsibilities", lambda: dialogs.legal_doc(self.win, "terms")),
                (legal.DOCS["notice"][0], "Owner, copyright and contact", lambda: dialogs.legal_doc(self.win, "notice")),
                ("License", "GNU General Public License, version 3 or later", lambda: dialogs.licence(self.win)),
                ("Open source credits", "Themes, colour ports and the font that come with LinuxRicer", lambda: dialogs.credits(self.win))):
            b = Gtk.Button(child=W.hbox(W.vbox(W.label(name), W.label(sub, "lr-small", wrap=True), hexpand=True), W.icon("go-next", 14), gap=10))
            W.named(b, name)
            b.connect("clicked", lambda _b, do=do: do())
            lst.append(b)
        self.legal_list = lst
        return W.vbox(W.h2("Legal"), W.lead("In English and Italian."), lst, gap=6)


# ------------------------------------------------------------ day and night
def hours(text: str, default: str) -> float:
    t = DN._hm(text, default)
    return t.hour + t.minute / 60


def words(t: float) -> str:
    m = round(t * 60) % 1440
    return f"{m // 60:02d}:{m % 60:02d}"


class Arc(Gtk.Widget):
    """The day as an arc, with both ends to drag: the sun where it starts, the moon where night does.

    ``span`` is where the handles are, ``times`` what they stand for: a dragged
    handle follows the pointer, its time goes in quarters of an hour."""
    KINDS = (("light_at", "Day starts", 3, 12, "sun"), ("dark_at", "Night starts", 13, 23.98, "moon"))
    GROUND = 178

    def __init__(self, on_change: Callable[[str, float], Any]) -> None:
        super().__init__(hexpand=True)
        self.on_change = on_change
        self.span = self.times = (7.5, 19.5)
        self.fixed = True
        self.grips = []
        for i, (key, name, _a, _b, icon) in enumerate(self.KINDS):
            g = Grip(self, i, key, name, icon)
            g.set_parent(self)
            self.grips.append(g)

    def set(self, start: float, end: float, fixed: bool) -> None:
        self.fixed = fixed
        for g in self.grips:
            g.set_sensitive(fixed)
            g.set_focusable(fixed)
        for i, v in enumerate((start, end)):
            self.place(i, v, v)

    def place(self, i: int, at: float, time: float) -> None:
        """Puts a handle somewhere. ``time``: the one it shows there."""
        self.span = (at, self.span[1]) if i == 0 else (self.span[0], at)
        self.times = (time, self.times[1]) if i == 0 else (self.times[0], time)
        self.grips[i].update_property([Gtk.AccessibleProperty.VALUE_NOW, Gtk.AccessibleProperty.VALUE_TEXT], [time, words(time)])
        self.grips[i].queue_draw()
        self.queue_allocate()
        self.queue_draw()

    def x(self, t: float) -> float:
        return 26 + t / 24 * (self.get_width() - 52)

    def at(self, x: float) -> float:
        return (x - 26) / max(1, self.get_width() - 52) * 24

    def y(self, t: float) -> float:
        a, b = self.span
        k = (t - a) / (b - a) if b > a else 0
        return self.GROUND - math.sin(max(0.0, min(1.0, k)) * math.pi) * 128

    def do_measure(self, way, _f):
        return (260, 700, -1, -1) if way == Gtk.Orientation.HORIZONTAL else (212, 212, -1, -1)

    def do_size_allocate(self, _w, _h, _b):
        for g, t in zip(self.grips, self.span):
            r = Gdk.Rectangle()
            r.x, r.y, r.width, r.height = round(self.x(t)) - 30, self.GROUND - 48, 60, 72
            g.size_allocate(r, -1)

    def do_snapshot(self, snapshot):
        pen, (a, b) = P.Pen(snapshot), self.span
        accent, mute = W.ink(self, "c_accent"), W.ink(self, "c_mute")
        family = self.get_pango_context().get_font_description().get_family() or "sans-serif"

        def path(points, close=False):
            q = P.Gsk.PathBuilder.new()
            q.move_to(*points[0])
            for p in points[1:]:
                q.line_to(*p)
            if close:
                q.close()
            return q.to_path()
        pts = [(self.x(a + (b - a) * i / 48), self.y(a + (b - a) * i / 48)) for i in range(49)]
        soft = accent.copy()
        soft.alpha = 0.14
        pen.shape(path(pts, True), soft)
        for p, q in ((0, a), (b, 24)):
            if q > p:
                pen.stroke(path([(self.x(p), self.GROUND), (self.x(q), self.GROUND)]), mute, 3, (1, 9))
        pen.stroke(path(pts), accent, 4)
        for t in (0, 6, 12, 18, 24):
            lay, w, _h = P.layout(str(t), family, 12.5)
            pen.text(lay, self.x(t) - w / 2, 192, mute)
        now = dt.datetime.now()
        t = now.hour + now.minute / 60
        x, y = self.x(t), self.y(t) if a <= t < b else self.GROUND
        if min(abs(x - self.x(p)) for p in self.span) > 26:  # where a handle is, its time says enough
            pen.fill(x - 9, y - 9, 18, 18, accent, 9)
            pen.fill(x - 5, y - 5, 10, 10, W.ink(self, "c_wall"), 5)
            lay, w, h = P.layout("Now", family, 12.5, 600)
            if y < self.GROUND - 40 or min(abs(x - self.x(p)) for p in self.span) > 56:
                pen.text(lay, x - w / 2, y - 14 - h, mute)
        for g in self.grips:
            self.snapshot_child(g, snapshot)

    def do_dispose(self):
        for g in self.grips:
            if g.get_parent() is self:
                g.unparent()
        Gtk.Widget.do_dispose(self)


class Grip(Gtk.Widget):
    def __init__(self, arc: Arc, i: int, key: str, name: str, icon: str) -> None:
        super().__init__(focusable=True, accessible_role=Gtk.AccessibleRole.SLIDER, cursor=Gdk.Cursor.new_from_name("ew-resize"), tooltip_text=f"{name}. Shift and the arrow keys move it by one minute")
        self.arc, self.i, self.key, self.icon = arc, i, key, icon
        W.named(self, name)
        W.slide(self, arc, lambda: setattr(self, "_from", arc.x(arc.span[i])), lambda dx: self._follow(arc.at(self._from + dx)),
                lambda: self.move(arc.times[i]))
        keys = Gtk.EventControllerKey()
        keys.connect("key-pressed", self._pressed)
        self.add_controller(keys)

    def _pressed(self, _c, key, _code, mods) -> bool:
        way = {Gdk.KEY_Left: -1, Gdk.KEY_Down: -1, Gdk.KEY_Right: 1, Gdk.KEY_Up: 1}.get(key)
        if way is None:
            return False
        self.move(self.arc.times[self.i] + way * (1 / 60 if mods & Gdk.ModifierType.SHIFT_MASK else 0.25))
        return True

    def _within(self, t: float) -> float:
        return max(Arc.KINDS[self.i][2], min(Arc.KINDS[self.i][3], t))

    def _follow(self, t: float) -> None:
        """Under the pointer. Nothing is saved before it is let go."""
        self.arc.place(self.i, self._within(t), self._within(round(t * 4) / 4))

    def move(self, t: float) -> None:
        t = self._within(t)
        self.arc.place(self.i, t, t)
        self.arc.on_change(self.key, t)

    def do_measure(self, way, _f):
        return (60, 60, -1, -1) if way == Gtk.Orientation.HORIZONTAL else (72, 72, -1, -1)

    def do_snapshot(self, snapshot):
        pen, w = P.Pen(snapshot), self.get_width()
        r, size = 17, 20
        wall, ink = W.ink(self, "c_wall"), W.ink(self, "c_ink")
        pen.fill(w / 2 - r - 4, 48 - r - 4, 2 * r + 8, 2 * r + 8, wall, r + 4)
        if self.arc.fixed:
            pen.fill(w / 2 - r, 48 - r, 2 * r, 2 * r, ink, r)
        pen.icon(self.icon, (w - size) / 2, 48 - size / 2, size, wall if self.arc.fixed else ink)
        if self.has_visible_focus():
            pen.line(w / 2 - r - 6, 48 - r - 6, 2 * r + 12, 2 * r + 12, 2, W.ink(self, "c_accent"), r + 6)
        family = self.get_pango_context().get_font_description().get_family() or "sans-serif"
        lay, tw, _h = P.layout(words(self.arc.times[self.i]), family, 14.5, 700)
        pen.text(lay, (w - tw) / 2, 2, ink)


class DayNight(Gtk.Box):
    """Light colours by day and dark ones at night, by a timer that also works while this window is closed."""

    def __init__(self, page: SettingsPage) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.page, self.app, self.win = page, page.app, page.win
        self.st = DN.load()
        st = self.st
        self.append(W.h2("Day and night"))
        self.switch = W.Switch("Change colours by day and night", bool(st["enabled"]), self._toggle, "Your rice stays, only its colours change. Works even when this window is closed")
        self.append(self.switch)
        self.how = W.Seg((("times", "At times I set"), ("sun", "With the sun")), "sun" if st["schedule"] == "sun" else "times", self._how, "When")
        self.how.set_halign(Gtk.Align.START)
        self.append(self.how)
        self.lat = W.entry(str(st["lat"] or ""), lambda t: self._place("lat", t, 90), "45.46", 12, name="Latitude")
        self.lon = W.entry(str(st["lon"] or ""), lambda t: self._place("lon", t, 180), "9.19", 12, name="Longitude")
        self.place = W.vbox(W.hbox(W.vbox(W.label("Latitude", "lr-small"), self.lat, gap=4, hexpand=True), W.vbox(W.label("Longitude", "lr-small"), self.lon, gap=4, hexpand=True), gap=10),
                            W.label("Type where you are. Worked out on this computer, never looked up online. West is negative.", "lr-small", wrap=True), gap=6, css=["lr-row"])
        self.append(self.place)
        self.arc = Arc(self._moved)
        self.append(self.arc)
        halves = W.Flow(gap=24, row_gap=14, halign=Gtk.Align.CENTER, margin_bottom=8)
        self.trays: dict[str, Gtk.Box] = {}
        for mode, name in (("light", "By day"), ("dark", "At night")):
            box = self.trays[mode] = Gtk.Box()
            self._tray(mode)
            pals = self._palettes(mode)
            now = self._palette(mode).name
            dd = W.pick([(n, n) for n in pals], now, lambda n, m=mode, ps=pals: self._pick(m, ps[n]), f"{name} colours")
            dd.set_size_request(172, -1)
            setattr(self, f"pick_{mode}", dd)
            halves.append(W.Flow(box, W.vbox(W.label(name, "lr-h3"), dd, gap=6, valign=Gtk.Align.CENTER), gap=12))
        self.append(halves)
        self.status = W.label("", "lr-small", wrap=True)
        self.append(W.hbox(W.vbox(W.label("Change now"), self.status, hexpand=True, gap=2), W.button("Day", lambda: self._now("light"), "sun", "small"),
                           W.button("Night", lambda: self._now("dark"), "moon", "small"), gap=8, css=["lr-row"]))
        self._sync()

    # ------------------------------------------------------------- the colours
    def _palettes(self, mode: str) -> dict[str, Palette]:
        """Every light or dark palette there is: well-known ones, then those of the rices."""
        first = self._palette(mode)
        out = {first.name: first}
        for p in [*schemes.BUILTIN, *(Palette.from_dict(e.data["palette"]) for e in self.app.library.all())]:
            if (p.variant == "light") == (mode == "light"):
                out.setdefault(p.name, p)
        return out

    def _palette(self, mode: str) -> Palette:
        if isinstance(self.st.get(mode), dict):
            return Palette.from_dict(self.st[mode])
        p = self.app.rice.palette
        return p.copy() if p.dark == (mode == "dark") else DN.counterpart(p)

    def _pick(self, mode: str, p: Palette) -> None:
        self.st[mode] = p.to_dict()
        self._tray(mode)
        self._save()

    def _tray(self, mode: str) -> None:
        W.clear(self.trays[mode])
        data = {**self.app.rice.to_dict(), "palette": self._palette(mode).to_dict()}
        if data["wallpaper_style"] and WL.source(data)[0] == "paint":
            data["wallpaper"] = ""
        self.trays[mode].append(Tray(self.app, data))

    def _both(self) -> None:
        for mode in ("light", "dark"):
            self.st[mode] = self._palette(mode).to_dict()

    # ----------------------------------------------------------------- the times
    def _sync(self) -> None:
        st = self.st
        sun = st["schedule"] == "sun"
        self.place.set_visible(sun)
        if sun:
            got = DN.sun_times(float(st["lat"]), float(st["lon"]), dt.date.today())
            span = tuple(t.hour + t.minute / 60 for t in got) if got else (6.0, 18.0)
        else:
            span = hours(st["light_at"], "07:30"), hours(st["dark_at"], "19:30")
        self.arc.set(*span, not sun)
        self.arc.set_opacity(1 if st["enabled"] else 0.45)
        self.status.set_text((now := DN.next_change(st))[0].upper() + now[1:] + "." if st["enabled"] else "The timer is off, this still works.")

    def _save(self) -> None:
        DN.save(self.st)
        self._sync()

    def _how(self, v: str) -> None:
        self.st["schedule"] = v
        self._save()

    def _place(self, key: str, text: str, most: float) -> None:
        try:
            self.st[key] = max(-most, min(most, float(text.replace(",", "."))))
        except ValueError:
            return
        self._save()

    def _moved(self, key: str, t: float) -> None:
        if words(t) != self.st[key]:
            self.st[key] = words(t)
            self._save()

    # ------------------------------------------------------------------- the timer
    def _toggle(self, on: bool) -> None:
        from ...core.actions import Plan
        self.st["enabled"] = on
        if on:
            self._both()
            self.st["last"] = ""
        self._sync()
        self.app.apply_plans([Plan("Day and night", DN.unit_actions(self.st))], f"Changing by day and night: {'on' if on else 'off'}")

    def _now(self, mode: str) -> None:
        self._both()
        DN.save(self.st)
        self.app.rice.save()
        name = self._palette(mode).name

        def done(out) -> None:  # the rice file changed: the app follows it by itself (_watch_rice_file)
            self.app.emit("backups")
            if isinstance(out, Exception):
                self.app.toast(f"Could not change: {out}")
            elif out is None:
                self.app.toast("Could not change: there are no colours for it yet.")
            else:
                tid = out.result.txn_id
                self.app.toast(f"Changed to {name}, on your desktop too.", "Undo" if tid else None, (lambda: self.app.undo(tid)) if tid else None)
        self.app.toast(f"Changing to {name}…")
        self.app.run_bg(lambda: DN.apply_mode(mode, self.st, self.app.engine), done)

