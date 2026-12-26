"""Look: colours, wallpaper, fonts, windows and themes."""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any, Callable

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gio, GLib, Gtk, Pango  # noqa: E402

from ...core import archive, packages, runner, schemes, themes, wallgen  # noqa: E402
from ...core import color as C  # noqa: E402
from ...core import fonts as F  # noqa: E402
from ...core.state import DRAWN  # noqa: E402
from ...core.palette import ANSI_NAMES, SLOTS, Palette, derive_from_base  # noqa: E402
from ...core.paths import HOME, WALLPAPER_DIR  # noqa: E402
from ...engine import planner  # noqa: E402
from .. import bowl  # noqa: E402
from .. import pen as P  # noqa: E402
from .. import walls as WL  # noqa: E402
from .. import widgets as W  # noqa: E402
from ..library import CHARACTER, STYLES, wall_name  # noqa: E402
from ..skin import gtk_colours, pointer_picture, themed_icon  # noqa: E402
from . import command, fold, install_packages, only  # noqa: E402
from . import extras  # noqa: E402

NAMES = {"bg": "Background", "bg_alt": "Side panels", "surface": "Cards", "border": "Borders", "fg": "Text", "muted": "Quiet text", "accent": "Accent",
         "accent2": "Second accent", "cursor": "Cursor", "selection": "Selection"}
HELP = {k: h for k, _l, h in SLOTS}


def look(win) -> Gtk.Widget:
    from ..window import TABS
    tabs = Gtk.Box(css_classes=["lr-tabs"], homogeneous=False, accessible_role=Gtk.AccessibleRole.TAB_LIST)
    first = None
    for key, name, glyph in TABS:
        b = Gtk.ToggleButton(child=W.vbox(W.icon(glyph, 20), Gtk.Label(label=name), gap=6), hexpand=True, active=key == win.tab, group=first)
        W.named(b, name)
        first = first or b
        b.connect("toggled", lambda w, k=key: w.get_active() and W.later(lambda: win.show_tab(k)))
        tabs.append(b)
    make = {"colors": colours, "wallpaper": wallpaper, "fonts": fonts, "windows": windows, "themes": theme_lists}[win.tab]
    return W.vbox(tabs, make(win), gap=14)


# ------------------------------------------------------------------ colours
class Band(Gtk.Widget):
    """A gradient with a slider on it."""

    def __init__(self, name: str, on_change: Callable[[], Any]) -> None:
        super().__init__(layout_manager=Gtk.BinLayout(), hexpand=True)
        self.cols: list[tuple[float, str]] = [(0, "#000000"), (1, "#ffffff")]
        self.scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
        self.scale.set_draw_value(False)
        self.scale.add_css_class("lr-mix")
        self.scale.set_hexpand(True)
        W.no_wheel(self.scale)
        W.named(self.scale, name)
        self.scale.set_parent(self)
        self._id = self.scale.connect("value-changed", lambda *_: on_change())

    def get(self) -> float:
        return self.scale.get_value() / 100

    def set_quietly(self, v: float) -> None:
        self.scale.handler_block(self._id)
        self.scale.set_value(v * 100)
        self.scale.handler_unblock(self._id)

    def paint_with(self, cols: list[tuple[float, str]]) -> None:
        self.cols = cols
        self.queue_draw()

    def do_snapshot(self, snapshot):
        pen, w, h = P.Pen(snapshot), self.get_width(), self.get_height()
        pen.shade(4, h / 2 - 8, w - 8, 16, self.cols, 8)
        self.snapshot_child(self.scale, snapshot)

    def do_dispose(self):
        if self.scale.get_parent() is self:
            self.scale.unparent()
        Gtk.Widget.do_dispose(self)


class Mixer:
    """The colour you are changing: hue, saturation and lightness, or its code."""

    def __init__(self, win) -> None:
        self.win, self.app = win, win.app
        self.slot = win.memory.get("slot", "accent")
        self.hls = (0.0, 0.0, 0.0)
        self.about = W.lead("")
        self.name = W.label("", "lr-h3", grow=True)
        self.name.set_margin_top(0)
        self.code = W.entry("", hint="#rrggbb", most=7, name="Hex value")
        self.code.set_hexpand(False)
        self.code.add_css_class("lr-hex")
        self.code.set_max_width_chars(8)
        self.code.set_width_chars(8)
        self._code_id = self.code.connect("changed", self._typed)
        self.hue, self.sat, self.light = Band("Hue", self._moved), Band("Saturation", self._moved), Band("Lightness", self._moved)
        self.hue.paint_with([(i / 6, c) for i, c in enumerate(("#ff0000", "#ffff00", "#00ff00", "#00ffff", "#0000ff", "#ff00ff", "#ff0000"))])
        self.slots: dict[str, Gtk.ToggleButton] = {}
        self.swatches: dict[str, W.Art] = {}
        self.checks = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)

    # ---- the palette
    def get(self, slot: str) -> str:
        p = self.app.rice.palette
        return p.ansi[int(slot[5:])] if slot.startswith("ansi.") else getattr(p, slot)

    def put(self, slot: str, c: str) -> None:
        p = self.app.rice.palette.copy()
        if slot.startswith("ansi."):
            p.ansi[int(slot[5:])] = c
        else:
            setattr(p, slot, c)
        self.app.rice.set_palette(p)
        self.sync(slot)

    # ---- what moves what
    def _moved(self) -> None:
        self.hls = (self.hue.get(), 0.02 + self.light.get() * 0.96, self.sat.get())
        c = C.from_hls(*self.hls)
        self._code(c)
        self._bands()
        self.put(self.slot, c)

    def _typed(self, e) -> None:
        text = e.get_text().strip()
        if C.is_hex(text if text.startswith("#") else "#" + text):
            c = C.norm(text)
            if c != self.get(self.slot):
                self.put(self.slot, c)
                self._from(c)

    def _code(self, c: str) -> None:
        self.code.handler_block(self._code_id)
        self.code.set_text(c)
        self.code.handler_unblock(self._code_id)

    def _from(self, c: str) -> None:
        h, l, s = C.to_hls(c)
        if s < 0.01 or l < 0.01 or l > 0.99:  # grey has no hue: keep the one that was there
            h = self.hls[0]
        self.hls = (h, l, s)
        self.hue.set_quietly(h)
        self.sat.set_quietly(s)
        self.light.set_quietly((l - 0.02) / 0.96)
        self._bands()

    def _bands(self) -> None:
        h, l, s = self.hls
        self.sat.paint_with([(0, C.from_hls(h, l, 0)), (1, C.from_hls(h, l, 1))])
        self.light.paint_with([(0, "#000000"), (0.5, C.from_hls(h, 0.5, s)), (1, "#ffffff")])

    def pick(self, slot: str) -> None:
        self.slot = self.win.memory["slot"] = slot
        ansi = slot.startswith("ansi.")
        self.name.set_text(ANSI_NAMES[int(slot[5:])].capitalize() if ansi else NAMES[slot])
        self.about.set_text("One of the 16 colours terminals and command-line tools use." if ansi else HELP[slot] + ".")
        c = self.get(slot)
        self._code(c)
        self._from(c)

    def sync(self, slot: str | None = None) -> None:
        for k, art in self.swatches.items():
            if slot in (None, k):
                art.queue_draw()
        W.clear(self.checks)
        for name, a, b, least, key in checks(self.app.rice.palette):
            ratio = C.contrast(a, b)
            sample = W.Art(lambda pen, w, h, a=a, b=b: _sample(self.checks, pen, w, h, a, b), 62, 28)
            row = W.hbox(sample, W.label(name, grow=True), W.label(f"{ratio:.1f} to 1", "lr-num"), gap=10)
            if ratio >= least:
                ok = W.icon("check", 15)
                ok.add_css_class("lr-ok")
                ok.set_size_request(44, -1)
                W.named(ok, "Good")
                row.append(ok)
            else:
                row.append(W.button("Fix", lambda k=key: self.fix(k), "", "go", "small", tip="Change it just enough to be read"))
            self.checks.append(row)

    def fix(self, key: str) -> None:
        p = self.app.rice.palette
        if key == "selection":
            to = "#000000" if C.luminance(p.fg) > 0.3 else "#ffffff"
            c = next((x for x in (C.mix(p.selection, to, i / 20) for i in range(21)) if C.contrast(p.fg, x) >= 4.6), to)
        else:
            on = {"fg": p.surface if C.contrast(p.fg, p.surface) < C.contrast(p.fg, p.bg) else p.bg}.get(key, p.bg)
            c = P.readable(getattr(p, key), on, 7 if key == "fg" else 4.5)
        self.put(key, c)
        if key == self.slot:
            self.pick(key)


def checks(p: Palette) -> list[tuple[str, str, str, float, str]]:
    """(name, text, background, least contrast, which colour to change)"""
    return [("Text", p.fg, p.bg, 4.5, "fg"), ("On cards", p.fg, p.surface, 4.5, "fg"), ("Quiet text", p.muted, p.bg, 3, "muted"),
            ("Accent", p.accent, p.bg, 3, "accent"), ("Selected", p.fg, p.selection, 4.5, "selection")]


def _sample(w: Gtk.Widget, pen: P.Pen, width: float, h: float, a: str, b: str) -> None:
    pen.fill(0, 0, width, h, b, 8)
    lay, tw, th = P.layout("Sample", w.get_pango_context().get_font_description().get_family() or "sans-serif", 13)
    pen.text(lay, (width - tw) / 2, (h - th) / 2, a)
    pen.line(0, 0, width, h, 1, W.ink(w, "c_line"), 8)


def strip(win, p: Palette, w: int = 104, h: int = 20) -> W.Art:
    return W.Art(lambda pen, ww, hh: bowl.strip(pen, p, 0, (hh - h) / 2, ww, h, W.ink(win, "c_line")), w, h, valign=Gtk.Align.CENTER)


def colours(win) -> Gtk.Widget:
    app, m = win.app, Mixer(win)
    p = app.rice.palette

    # the ten colours
    grid = Gtk.Grid(column_homogeneous=True, column_spacing=6, row_spacing=2, css_classes=["lr-slots"])
    first = None
    for i, (key, _l, _h) in enumerate(SLOTS):
        dot = W.Art(lambda pen, w, h, k=key: (pen.fill(1, 1, w - 2, h - 2, m.get(k), 99), pen.line(0, 0, w, h, 1.5, ("#808080", 0.45), 99)), 30, 30)
        b = Gtk.ToggleButton(child=W.hbox(dot, W.label(NAMES[key], wrap=True), gap=10), active=key == m.slot, group=first)
        W.named(b, NAMES[key])
        first = first or b
        b.connect("toggled", lambda w, k=key: w.get_active() and m.pick(k))
        m.slots[key], m.swatches[key] = b, dot
        grid.attach(b, i % 2, i // 2, 1, 1)
    # and the sixteen of the terminal
    ansi = Gtk.Grid(column_homogeneous=True, css_classes=["lr-swatches"], overflow=Gtk.Overflow.HIDDEN)
    for i in range(16):
        key = f"ansi.{i}"
        art = W.Art(lambda pen, w, h, k=key: _cell(pen, w, h, m, k), 10, 28, hexpand=True)
        b = Gtk.ToggleButton(child=art, active=key == m.slot, group=first, tooltip_text=ANSI_NAMES[i].capitalize())
        W.named(b, ANSI_NAMES[i])
        b.connect("toggled", lambda w, k=key, a=art: (w.get_active() and m.pick(k), a.queue_draw()))
        m.slots[key], m.swatches[key] = b, art
        ansi.attach(b, i % 8, i // 8, 1, 1)
    m.pick(m.slot)
    m.sync()
    win.mixer = m

    def swap() -> None:
        q = app.rice.palette.copy()
        q.accent, q.accent2 = q.accent2, q.accent
        app.rice.set_palette(q)
        win.refresh_panel()

    def derive() -> None:
        q = app.rice.palette
        app.rice.set_palette(derive_from_base(q.name, q.bg, q.fg, q.accent, q.ansi, q.variant, q.accent2))
        app.toast("Cards, borders, quiet text and selection follow your background and accent.")
        win.refresh_panel()

    palettes = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1, css_classes=["lr-list"])
    lead = None
    for s in schemes.BUILTIN:
        b = Gtk.ToggleButton(child=W.hbox(strip(win, s), W.label(s.name, ellipsize=True), gap=12), active=s.name == p.name, group=lead)
        W.named(b, s.name)
        lead = lead or b

        def choose(_b, s=s):
            app.rice.set_palette(s.copy())
            win.refresh_panel()
        b.connect("clicked", choose)
        palettes.append(b)
    return W.vbox(
        grid, W.vbox(css=["lr-bar"]), m.about, W.hbox(m.name, m.code, gap=10), m.hue, m.sat, m.light,
        W.h3("Terminal colours"), ansi, W.h3("Can you read it?"), m.checks,
        W.Flow(W.button("Swap accents", swap), W.button("Work out the rest", derive, "sparkle", tip="Cards, borders and quiet text from background, text and accent")),
        W.h3("Take colours from"),
        W.Flow(W.button("This wallpaper", lambda: extract(win), "wand"),
               W.button("A picture…", lambda: W.choose_file(win, "Take colours from a picture", "Pictures", ["image/*"], lambda f: extract(win, f)), "image")),
        fold(win, "palette", "Name, light or dark, files", lambda: _palette_more(win)),
        W.h3("Another palette, same rice"), palettes, gap=10)


def _cell(pen: P.Pen, w: float, h: float, m: Mixer, key: str) -> None:
    c = m.get(key)
    pen.fill(0, 0, w, h, c)
    if m.slot == key:
        pen.line(0, 0, w, h, 2, P.on(c))


def _palette_more(win) -> Gtk.Widget:
    app = win.app

    def rename(text: str) -> None:
        if text.strip() and text.strip() != app.rice.palette.name:
            app.rice.palette.name = text
            app.touch("name")

    def variant(v: str) -> None:
        q = app.rice.palette.copy()
        q.variant = v
        app.rice.set_palette(q)

    def load(path: Path) -> None:
        try:
            if path.stat().st_size > 64 * 1024:
                raise ValueError("The file is too large.")
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.get("format") == "linuxricer-rice":
                data = data.get("palette", {})
            pal = Palette.from_dict(data)
        except (OSError, ValueError, TypeError) as e:
            W.alert(win, "These are not colours", str(e), [("ok", "OK", None)])
            return
        app.rice.set_palette(pal)
        app.toast(f"Colours from {pal.name}")
        win.refresh_panel()

    def save(path: Path) -> None:
        try:
            path.write_text(json.dumps(app.rice.palette.to_dict(), indent=2), encoding="utf-8")
            app.toast(f"Saved as {path.name}")
        except OSError as e:
            app.toast(f"Could not save: {e}")
    p = app.rice.palette
    return W.vbox(
        W.field("Name of these colours", W.entry(p.name, rename, most=64, name="Name of these colours")),
        W.field("These colours are", W.Seg((("dark", "Dark"), ("light", "Light")), p.variant, variant, "These colours are")),
        W.Flow(W.button("Open colours…", lambda: W.choose_file(win, "Open colours", "Colours or rices (JSON)", ["*.json"], load), "upload"),
               W.button("Save colours…", lambda: W.save_file(win, "Save colours", f"{p.name.replace(' ', '-').lower()}.json", save), "download")), gap=4)


def extract(win, path: Path | None = None) -> None:
    """Colours from the wallpaper, or from any picture."""
    from ...core.extract import palette_from_image
    app, rice = win.app, win.app.rice.copy()

    def work() -> Palette:
        f = path
        if f is None and wallgen.painted(rice):
            f = wallgen.render(rice.wallpaper_style, rice.palette, 640, 400, wallgen.seed_of(rice))
        f = Path(f or rice.wallpaper or "")
        if not f.is_file():
            raise ValueError("there is no wallpaper yet")
        name = wall_name(rice.to_dict()) if path is None else f.stem
        return palette_from_image(str(f), name=f"{Path(name).stem[:24]} palette")

    def done(pal) -> None:
        if isinstance(pal, Exception):
            app.toast(f"That picture could not be read: {pal}")
            return
        app.rice.set_palette(pal)
        app.toast("These colours come from your wallpaper." if path is None else f"These colours come from {path.name}.")
        win.refresh_panel()
    app.run_bg(work, done)


# ---------------------------------------------------------------- wallpaper
MODES = (("zoom", "Fill"), ("scaled", "Fit"), ("centered", "Centre"), ("stretched", "Stretch"), ("spanned", "Across all screens"))
PICTURES = {".png", ".jpg", ".jpeg", ".webp", ".svg", ".bmp"}


class Thumb(Gtk.Widget):
    """A small wallpaper, 16 to 10."""

    def __init__(self, app, src, wide: int = 130, on: bool = False, fixed: bool = False, later: bool = False) -> None:
        super().__init__(hexpand=not fixed, valign=Gtk.Align.CENTER, accessible_role=Gtk.AccessibleRole.PRESENTATION)
        self.wide, self.on, self.fixed = wide, on, fixed
        self.tex = app.walls.get(src, WL.SMALL, self._ready, later) if src else None

    def _ready(self, tex) -> None:
        self.tex = tex
        self.queue_draw()

    def do_get_request_mode(self):
        return Gtk.SizeRequestMode.CONSTANT_SIZE if self.fixed else Gtk.SizeRequestMode.HEIGHT_FOR_WIDTH

    def do_measure(self, way, for_size):
        if way == Gtk.Orientation.HORIZONTAL:
            return self.wide if self.fixed else 60, self.wide, -1, -1
        h = round((for_size if for_size > 0 and not self.fixed else self.wide) / 1.6)
        return h, h, -1, -1

    def do_snapshot(self, snapshot):
        pen, w, h = P.Pen(snapshot), self.get_width(), self.get_height()
        pen.fill(0, 0, w, h, W.ink(self, "c_ctl"), 8)
        pen.picture(self.tex, 0, 0, w, h, 8)
        if self.on:
            pen.line(-3, -3, w + 6, h + 6, 3, W.ink(self, "c_accent"), 10)


def _picture_grid(items: list[tuple[Any, str, bool, Callable[[], Any]]], app) -> Gtk.Widget:
    grid = Gtk.Grid(column_homogeneous=True, column_spacing=6, row_spacing=6)
    first = None
    for i, (src, name, on, do) in enumerate(items):
        b = Gtk.ToggleButton(child=W.vbox(Thumb(app, src, on=on, later=src[0] == "file"), W.label(name, "lr-small", ellipsize=True), gap=6), css_classes=["lr-pic"], active=on, group=first,
                             tooltip_text=name)
        W.named(b, name)
        first = first or b
        b.connect("clicked", lambda _b, do=do: do())
        grid.attach(b, i % 2, i // 2, 1, 1)
    return grid


def scan_pictures(limit: int = 80) -> list[Path]:
    roots = [HOME / "Pictures/Wallpapers", HOME / "Pictures/wallpapers", HOME / "Pictures", HOME / ".local/share/backgrounds",
             Path("/usr/share/backgrounds"), Path("/usr/share/wallpapers")]
    out: list[Path] = []
    seen: set[Path] = set()
    for root in roots:
        if not root.is_dir():
            continue
        try:
            for p in sorted(root.rglob("*")):
                if len(out) >= limit:
                    return out
                if len(p.relative_to(root).parts) > 3 or p in seen or p.parent == WALLPAPER_DIR:
                    continue
                if p.suffix.lower() in PICTURES and p.is_file() and p.stat().st_size < 60 * 1024 * 1024:
                    seen.add(p)
                    out.append(p)
        except OSError:
            continue
    return out


def wallpaper(win) -> Gtk.Widget:
    app, rice = win.app, win.app.rice
    data = rice.to_dict()
    painted = wallgen.painted(rice)

    def changed() -> None:
        app.touch("wallpaper")
        win.refresh_panel()

    def paint(style: str) -> None:
        rice.wallpaper_style, rice.wallpaper = style, ""
        changed()

    def use(path: Path) -> None:
        rice.wallpaper, rice.wallpaper_style = str(path), ""
        changed()

    def reroll() -> None:
        if not painted:
            rice.wallpaper_style, rice.wallpaper = "gradient", ""
        rice.module_opts("wallpaper")["seed"] = random.randint(1, 9_999_999)
        changed()

    def mode(v: str) -> None:
        rice.module_opts("wallpaper")["mode"] = v
        app.touch("wallpaper")
    where = "Painted in this rice's colours" if painted else str(Path(rice.wallpaper).parent) if rice.wallpaper else "Pick one below"
    now = Thumb(app, WL.source(data), 96, fixed=True)
    words = W.vbox(W.label(wall_name(data), ellipsize=True), W.label(where, "lr-small", ellipsize=True), hexpand=True, valign=Gtk.Align.CENTER)
    styles = list(STYLES.items()) if rice.wallpaper_style == "cyber_city" else wallgen.STYLES
    pics = win.memory.get("pictures")
    holder = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)

    def show(found) -> None:
        W.clear(holder)
        if isinstance(found, Exception) or not found:
            holder.append(W.lead("No pictures were found there."))
            return
        holder.append(_picture_grid([(("file", str(f)), f.name, rice.wallpaper == str(f), lambda f=f: use(f)) for f in found], app))

    def scan(again: bool = False) -> None:
        def done(found) -> None:
            win.memory["pictures"] = [] if isinstance(found, Exception) else found
            show(win.memory["pictures"])
            if again:
                app.toast(f"{len(win.memory['pictures'])} pictures found.")
        app.run_bg(scan_pictures, done)
    show(pics) if pics is not None else (holder.append(W.lead("Looking for pictures…")), scan())
    return W.vbox(
        W.hbox(now, words, gap=14),
        W.Flow(W.button("Paint another", reroll, "dice", tip="The same style, painted differently"),
               W.button("Use a picture…", lambda: W.choose_file(win, "Use a picture as wallpaper", "Pictures", ["image/*"], use), "image"),
               W.button("Take its colours", lambda: extract(win), "wand")),
        W.field("How it fills the screen", W.pick(MODES, rice.modules.get("wallpaper", {}).get("mode", "zoom"), mode, "How it fills the screen")),
        extras.sky_field(win), extras.login_switch(win),
        W.h3("Painted in your colours"), W.lead("Change a colour and the picture follows."),
        _picture_grid([(WL.of_style(data, k), n, painted and rice.wallpaper_style == k, lambda k=k: paint(k)) for k, n in styles], app),
        W.h3("Your pictures"), W.lead("From your Pictures folder and the system backgrounds."), holder,
        W.Flow(W.button("Look again", lambda: scan(True), "refresh")),
        only("Apply only the wallpaper", lambda: app.apply_targets([planner.WALLPAPER], "Wallpaper")), gap=10)


# -------------------------------------------------------------------- fonts
FONT_SLOTS = (("ui", "Menus"), ("doc", "Documents"), ("mono", "Terminal"), ("title", "Titles"))
SAMPLE = {"ui": "Settings, Files, Save", "doc": "Typography is what language looks like.", "mono": "fn rice() => {0O il1}", "title": "Home, Downloads, rice.py"}
FIRST = {"ui": ("Inter", "Ubuntu Sans", "Cantarell", "Lato", "URW Gothic", "Noto Sans", "DejaVu Sans"),
         "doc": ("Inter", "Noto Serif", "P052", "C059", "Lato", "Ubuntu Sans", "DejaVu Serif"),
         "mono": ("JetBrains Mono", "JetBrainsMono Nerd Font", "Fira Code", "Iosevka", "Ubuntu Sans Mono", "Ubuntu Mono", "DejaVu Sans Mono"),
         "title": ("Inter", "Ubuntu Sans", "URW Gothic", "Cantarell", "Lato", "DejaVu Sans")}
KEEP = ("", "Leave as it is")


def fonts(win) -> Gtk.Widget:
    app, rice = win.app, win.app.rice
    slot = win.memory.get("font", "ui")
    f, d = rice.fonts, rice.desktop
    every: list[str] = []
    listing = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, css_classes=["lr-list", "soft"])

    def use(family: str) -> None:
        app.fonts.picked(slot)
        f[slot] = family
        app.touch("fonts")
        win.refresh_panel()

    def fill(q: str = "") -> None:
        W.clear(listing)
        win.memory["find_font"] = q
        every[:] = [n for n, mono in W.families() if slot != "mono" or mono]
        q = q.strip().lower()
        have = {n.lower(): n for n in every}
        names = [n for n in every if q in n.lower()][:30] if q else \
            list(dict.fromkeys([f[slot], *(have[n.lower()] for n in FIRST[slot] if n.lower() in have)]))[:7]
        if not names and not F.search(q, slot == "mono"):
            listing.append(W.lead("No font on this computer has that name, and no free one LinuxRicer can get."))
        first = None
        for n in names:
            sample = W.label(SAMPLE[slot], ellipsize=True)
            attrs = Pango.AttrList()
            attrs.insert(Pango.attr_family_new(n))
            attrs.insert(Pango.attr_scale_new(1.22))
            attrs.insert(Pango.attr_fallback_new(True))
            sample.set_attributes(attrs)
            text = n if n.lower() in have else f"{n}, not on this computer"
            b = Gtk.ToggleButton(child=W.vbox(sample, W.label(text, "lr-small", ellipsize=True)), active=n == f[slot], group=first)
            W.named(b, text)
            first = first or b
            b.connect("clicked", lambda _b, n=n: use(n))
            listing.append(b)
        for n in F.search(q, slot == "mono") if q else ():
            if n.lower() not in have:
                listing.append(_to_get(app, n, lambda n=n: app.fonts.put(slot, n)))

    def slot_to(k: str) -> None:
        win.memory["font"] = k
        W.later(win.refresh_panel)

    def size(v) -> None:
        f[f"{slot}_size"] = v
        app.touch("fonts")

    def desk(key: str) -> Callable[[Any], None]:
        def put(v) -> None:
            d[key] = v
            app.touch("desktop")
        return put
    fill(win.memory.get("find_font", ""))
    find = W.search_entry(win.memory["find_font"], f"Search {len(every)} fonts here, and free ones", fill)
    win.fonts_again = lambda: fill(find.get_text()) if find.get_text() else win.refresh_panel()  # what you are typing stays
    return W.vbox(
        W.Seg(FONT_SLOTS, slot, slot_to, "Which font"),
        W.Range("Size", f[f"{slot}_size"], 6, 48, 1, size, " pt"),
        find, listing,
        W.Range("Text size everywhere", d.get("text_scale", 1.0), 0.5, 3, 0.05, desk("text_scale"), "%"),
        fold(win, "render", "How letters are drawn", lambda: W.vbox(
            W.field("Smooth edges", W.pick((KEEP, ("none", "None"), ("grayscale", "Grey"), ("rgba", "Subpixel (RGB)")), d.get("antialias", ""), desk("antialias"), "Smooth edges")),
            W.field("Hinting", W.pick((KEEP, ("none", "None"), ("slight", "Slight"), ("medium", "Medium"), ("full", "Full")), d.get("hinting", ""), desk("hinting"), "Hinting")))),
        fold(win, "getfonts", "Get more fonts", lambda: _more_fonts(win)),
        only("Apply only the fonts", lambda: app.apply_targets([planner.APPEARANCE], "Fonts", {"fonts", "rendering"})), gap=8)


def _to_get(app, family: str, on_click: Callable[[], Any]) -> Gtk.Widget:
    """A free font that is not here yet, in the list of fonts."""
    busy = app.fonts.fetching(family)
    sub = "On its way…" if busy else f"Free. Get it and use it, {F.megabytes(family):.1f} MB"
    b = Gtk.Button(child=W.hbox(W.vbox(W.label(family, ellipsize=True), W.label(sub, "lr-small", ellipsize=True), hexpand=True), W.icon("download", 14), gap=10), sensitive=not busy)
    W.named(b, f"{family}, free to get")
    b.connect("clicked", lambda *_: on_click())
    return b


def _more_fonts(win) -> Gtk.Widget:
    app, env = win.app, win.app.env
    have = {n.lower() for n, _m in W.families()}

    def install(files: list[Path]) -> None:
        def work():
            got = archive.install_fonts(files)
            runner.run(["fc-cache", "-f"], timeout=180, quiet=True)
            return got

        def done(res) -> None:
            if isinstance(res, Exception):
                W.alert(win, "These fonts could not be installed", str(res), [("ok", "OK", None)])
                return
            new, skipped = res
            W.fonts_changed()
            app.toast(f"{len(new)} font file{'s' if len(new) != 1 else ''} installed" + (f", {len(skipped)} left out" if skipped else ""))
            win.refresh_panel()
        app.run_bg(work, done)

    def use(family: str, kind: str) -> None:
        slot = "mono" if "Mono" in kind or "Icon" in kind else "ui" if kind == "Interface" else None
        if slot is None:
            app.toast(f"{family} is used on its own when it is needed.")
            return
        app.fonts.picked(slot)
        app.rice.fonts[slot] = win.memory["font_used"] = family
        win.memory["font"] = slot
        app.touch("fonts")
        win.refresh_panel()
    rows = [W.lead("Fonts go into your own folder. No password, and nothing in them is run."),
            W.Flow(W.button("Install font files…", lambda: W.choose_file(win, "Install fonts", "Fonts and archives", [
                "*.ttf", "*.otf", "*.ttc", "*.TTF", "*.OTF", "*.zip", "*.tar.gz", "*.tar.xz", "*.tgz"], install, many=True), "download"))]
    for f in packages.RECOMMENDED_FONTS:
        here, free = f["family"].lower() in have, F.free(f["family"])
        pk = f["pkgs"].get(env.family, [])
        cmd = packages.display_command(env, pk) if pk and not free else None
        tail = W.button("Use", lambda f=f: use(f["family"], f["kind"]), "", "small") if here else \
            W.label("On its way…", "lr-small") if free and app.fonts.fetching(free) else \
            W.button("Get it", lambda n=free: app.fonts.get([n], asked=True), "download", "small") if free else \
            None if cmd else W.label("Not packaged for your system", "lr-small")
        rows.append(W.hbox(W.vbox(W.label(f["name"]), W.label(f["kind"], "lr-small"), hexpand=True), tail, gap=10, css=["lr-row"]))
        if not here and cmd:
            rows.append(command(win, cmd, lambda pk=pk, n=f["name"]: install_packages(win, n, lambda: packages.run_install(env, pk), win.refresh_panel)))
    return W.vbox(*rows, gap=6)


# ------------------------------------------------------------------ windows
BUTTONS = (("", "Leave as they are"), (":minimize,maximize,close", "Right: all three"), ("close,minimize,maximize:", "Left: all three"),
           (":close", "Right: close only"), ("appmenu:close", "Menu and close"))
WINDOW_TARGETS = ("xfwm", "hyprland", "picom", "i3sway", "cosmic", "gnome_shell", "openbar")


def windows(win) -> Gtk.Widget:
    app, rice = win.app, win.app.rice
    s, d = rice.style, rice.desktop

    def put(key: str) -> Callable[[Any], None]:
        def go(v) -> None:
            s[key] = v
            app.touch("style")
        return go

    def desk(key: str) -> Callable[[Any], None]:
        def go(v) -> None:
            d[key] = v
            app.touch("desktop")
        return go
    layout = d.get("button_layout", "")
    buttons = BUTTONS if layout in dict(BUTTONS) else (*BUTTONS, (layout, layout))
    found = [m.id for m in app.targets_here() if m.id in WINDOW_TARGETS and app.module_on(m)]
    accent = W.hbox(W.vbox(W.label("GNOME's own accent colour", wrap=True), W.label("Set it to the one closest to yours", "lr-small", wrap=True), hexpand=True),
                    W.button("Match it", lambda: app.apply_targets([planner.APPEARANCE], "Accent colour", {"accent"}), "", "small"), gap=10, css=["lr-row"])
    return W.vbox(
        W.Range("Corners", s["radius"], 0, 32, 1, put("radius"), " px"), W.Range("Gaps", s["gap"], 0, 48, 1, put("gap"), " px"),
        W.Range("Border", s["border"], 0, 8, 1, put("border"), " px"), W.Range("Solid", s["opacity"], 0.3, 1, 0.01, put("opacity"), "%"),
        W.Range("Room inside", s["padding"], 0, 48, 1, put("padding"), " px"),
        W.Switch("Blur what is behind", s["blur"], put("blur"), "Where the desktop can do it"), W.Switch("Shadows", s["shadows"], put("shadows")),
        W.field("Character", W.pick(CHARACTER.items(), s["flavor"], put("flavor"), "Character"),
                "Picks matching layouts for bars, launchers and prompts. The last five also draw windows, menus and folders"),
        W.Switch("Symbols in bars and prompts", s["nerd_font"], put("nerd_font"), "Needs a Nerd Font. One comes with LinuxRicer"),
        W.field("Title bar buttons", W.pick(buttons, layout, desk("button_layout"), "Title bar buttons")),
        W.field("Tell apps to be", W.Seg((("auto", "Like the rice"), ("prefer-dark", "Dark"), ("prefer-light", "Light"), ("default", "Default")),
                                         d.get("color_scheme", "auto"), desk("color_scheme"), "Tell apps to be"), "For GTK 4 apps, and web pages that ask"),
        accent, only("Apply only the window style", lambda: app.apply_targets([planner.APPEARANCE, *found], "Window style", {"scheme", "buttons"})), gap=2)


# ------------------------------------------------------------------- themes
KINDS = (("icons", "Icons"), ("cursor", "Pointer"), ("gtk", "Apps"), ("shell", "Shell"), ("xfwm", "Borders"))
FIELD = {"icons": "icon_theme", "cursor": "cursor_theme", "gtk": "gtk_theme", "shell": "shell_theme"}
NOTE = {"icons": "Folder and app icons.", "cursor": "Point at the monitor to try it.", "gtk": "Ready-made themes for older GTK apps.",
        "shell": "Top bar, menus and overview. Needs the User Themes extension.", "xfwm": "Window borders on Xfce. Picking one applies it."}
NONE = {"icons": "Keep the icons I have", "cursor": "Keep the pointer I have", "gtk": "Made from this rice", "shell": "Made from this rice"}
OWNER = {"icons": "icon_recolor", "cursor": "cursor_theme_gen", "gtk": "gtk_theme", "shell": "gnome_shell"}  # the target that would overrule the choice
SAMPLES = ("folder", "user-home", "web-browser", "utilities-terminal", "text-x-generic", "preferences-system")
SIZES = (("dock_icons", "Dock icons", 16, 128), ("panel_icons", "Xfce panel icons", 12, 64), ("launcher_icons", "Launcher icons", 12, 96),
         ("desktop_icons", "Icons on the desktop", 16, 256))
SIZE_TARGETS = ("rofi", "wofi", "xfce_panel", "dash_to_dock", "plank")


def theme_lists(win) -> Gtk.Widget:
    app, rice = win.app, win.app.rice
    kind = win.memory.get("kind", "icons")
    listing = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, css_classes=["lr-list", "soft"])

    def to(k: str) -> None:
        win.memory["kind"] = k
        W.later(win.refresh_panel)

    def show(got) -> None:
        if listing.get_root() is None and win.memory.get("kind", "icons") != kind:
            return
        W.clear(listing)
        _fill_themes(win, kind, listing, got)
    got = win.memory.get("themes")
    if got is None:
        listing.append(W.lead("Looking for themes…"))

        def done(res) -> None:
            if not isinstance(res, Exception):
                win.memory["themes"] = res
                show(res)
        app.run_bg(lambda: (themes.scan_themes(), *themes.scan_icons()), done)
    else:
        show(got)

    from ... import modules as M
    owner = M.get(OWNER.get(kind, ""))
    drawn = None
    if kind in ("icons", "cursor") and owner is not None:
        def tick(on: bool) -> None:
            app.set_module_on(owner, on)
            app.touch("modules")
            win.monitor.new.again()
        drawn = W.Switch("Folders in the accent colour" if kind == "icons" else "Pointer in the palette", app.module_on(owner), tick)
        if kind == "icons" and rice.style["flavor"] in DRAWN:
            def own(on: bool) -> None:
                app.set_module_on(M.get("drawn_icons"), on)
                app.touch("modules")
                win.monitor.new.again()
            drawn = W.vbox(W.Switch("Icons drawn by this rice", app.module_on(M.get("drawn_icons")), own, "Folders, files and your apps. Off: the theme below"), drawn)

    def install(path: Path) -> None:
        def fin(rep) -> None:
            if isinstance(rep, Exception):
                W.alert(win, "This theme could not be installed", str(rep), [("ok", "OK", None)])
                return
            names = ", ".join(f"{n} ({k})" for k, n, _p in rep.installed)
            extra = f"\n\n{len(rep.skipped)} entries were unsafe or not needed, and were left out." if rep.skipped else ""
            W.alert(win, "Theme installed", f"{names}{extra}", [("ok", "OK", None)])
            app.emit("themes")
        app.run_bg(lambda: archive.install_theme_archive(path), fin)
    parts = {"gtk", "icons", "cursor", "shell"}
    return W.vbox(
        W.Seg(KINDS, kind, to, "Kind of theme"), W.lead(NOTE[kind]), drawn, listing,
        W.Flow(W.button("Install a theme from a file…", lambda: W.choose_file(win, "Install a theme", "Theme archives", [
            "*.zip", "*.tar.gz", "*.tgz", "*.tar.xz", "*.txz", "*.tar.bz2", "*.tar"], install), "download")),
        fold(win, "sizes", "Sizes", lambda: _sizes(win)),
        fold(win, "getthemes", "More themes from your system's store", lambda: _more_themes(win)),
        only("Apply only the themes", lambda: app.apply_targets([planner.APPEARANCE], "Themes", parts)), gap=10)


def _fill_themes(win, kind: str, listing: Gtk.Box, got) -> None:
    app, rice = win.app, win.app.rice
    gtk_themes, icon_themes, cursor_themes = got
    items = {"icons": icon_themes, "cursor": cursor_themes, "gtk": [t for t in gtk_themes if t.kinds & {"gtk3", "gtk4"}],
             "shell": [t for t in gtk_themes if t.kinds & {"gnome-shell", "cinnamon"}], "xfwm": [t for t in gtk_themes if "xfwm4" in t.kinds]}[kind]
    key = FIELD.get(kind)
    current = rice.desktop.get(key, "") if key else None
    if kind in ("gtk", "shell"):  # LinuxRicer's own is the first line, "Made from this rice"
        items, current = [t for t in items if not themes.ours(t.name)], "" if themes.ours(current or "") else current

    def use(name: str) -> None:
        if key is None:
            from ...core.actions import Plan, Xfconf
            app.apply_plans([Plan("Window borders", [Xfconf("xfwm4", "/general/theme", [("string", name)])])], f"Window borders: {name}")
            return
        rice.desktop[key] = name
        from ... import modules as M
        owner = M.get(OWNER[kind])
        if name and owner is not None and app.module_on(owner):
            app.set_module_on(owner, False)
        app.touch("desktop")
        win.monitor.new.again()
        win.refresh_panel()

    def trash(t) -> None:
        def go() -> None:
            try:
                Gio.File.new_for_path(str(t.path)).trash(None)
                app.toast(f"{t.name} is in the trash.")
            except GLib.Error as e:
                app.toast(f"Could not remove it: {e.message}")
                return
            if key and rice.desktop.get(key) == t.name:
                rice.desktop[key] = ""
                app.touch("desktop")
            app.emit("themes")
        W.ask(win, f"Remove {t.name}?", f"{t.path}\n\nIt goes to the trash, so you can get it back.", "Move to trash", go, danger=True)
    first = None
    if key:
        first = Gtk.ToggleButton(child=W.label(NONE[kind]), active=not current, css_classes=["tall"])
        first.connect("clicked", lambda *_: use(""))
        listing.append(first)
    if not items:
        listing.append(W.lead("None on this computer."))
    waiting: list[Callable[[], Any]] = []
    for t in items:
        sample = Gtk.Box(spacing=3, valign=Gtk.Align.CENTER)
        b = Gtk.ToggleButton(child=W.hbox(sample, W.label(t.name, ellipsize=True, grow=True), gap=12), active=t.name == current, group=first, hexpand=True, css_classes=["tall"])
        W.named(b, t.name)
        first = first or b
        b.connect("clicked", lambda _b, n=t.name: use(n))
        listing.append(W.hbox(b, W.round_button("trash", f"Move {t.name} to the trash", lambda t=t: trash(t)) if t.user else None))
        waiting.append(lambda t=t, s=sample: _sample_theme(kind, t.name, s, rice.palette.dark))

    def next_one() -> bool:
        if not waiting or listing.get_root() is None:
            return False
        waiting.pop(0)()
        return bool(waiting)
    GLib.idle_add(next_one)


def _sample_theme(kind: str, name: str, box: Gtk.Box, dark: bool) -> None:
    if kind == "icons":
        for n in SAMPLES:
            img = Gtk.Image.new_from_paintable(themed_icon(name, n, 32))
            img.set_pixel_size(24)
            box.append(img)
    elif kind == "cursor":
        tex = pointer_picture(name)
        img = Gtk.Image.new_from_paintable(tex) if tex else W.icon("sparkle")
        img.set_pixel_size(30)
        box.append(img)
    else:
        c = gtk_colours(name, dark or "dark" in name.lower()) or {"bg": "#fafafa", "bg2": "#ebebeb", "fg": "#2e3436", "ac": "#3584e4"}
        box.append(W.Art(lambda pen, w, h: _tiny_window(pen, w, h, c, kind), 58, 38))


def _tiny_window(pen: P.Pen, w: float, h: float, c: dict[str, str], kind: str) -> None:
    if kind == "shell":
        pen.shade(0, 0, w, h, [(0, c["ac"]), (0.7, c["bg"])], 6)
        pen.fill(0, 0, w, 7, c["bg2"], (6, 6, 0, 0))
    elif kind == "xfwm":
        pen.fill(0, 0, w, h, c["bg2"], 6)
        pen.fill(3, 10, w - 6, h - 13, c["bg"])
    else:
        pen.fill(0, 0, w, h, c["bg"], 6)
        pen.fill(0, 0, w, 10, c["bg2"], (6, 6, 0, 0))
        pen.fill(6, 16, 20, 4, c["fg"], 2)
        pen.fill(w - 28, 16, 22, 10, c["ac"], 4)
    pen.line(0, 0, w, h, 1, ("#808080", 0.4), 6)


def _sizes(win) -> Gtk.Widget:
    app, rice = win.app, win.app.rice
    s, d = rice.style, rice.desktop

    def put(key: str) -> Callable[[Any], None]:
        def go(v) -> None:
            s[key] = v
            app.touch("style")
        return go

    def pointer(v) -> None:
        d["cursor_size"] = v
        app.touch("desktop")

    def apply() -> None:
        ids = [m.id for m in app.targets_here() if m.id in SIZE_TARGETS]
        app.apply_targets([planner.APPEARANCE, *ids], "Icon sizes", {"iconsizes", "cursor"})
    return W.vbox(
        W.Range("Pointer", d["cursor_size"], 16, 96, 4, pointer, " px"), *(W.Range(n, s[k], lo, hi, 2, put(k), " px") for k, n, lo, hi in SIZES),
        W.field("Icons in the file manager", W.Seg((("small", "Small"), ("medium", "Medium"), ("large", "Large"), ("huge", "Huge")), s["files_icons"], put("files_icons"),
                                                   "Icons in the file manager")),
        only("Apply only the sizes", apply))


def _more_themes(win) -> Gtk.Widget:
    env = win.app.env
    got = win.memory.get("themes") or ((), (), ())
    have = {t.name for lst in got for t in lst}
    rows: list[Gtk.Widget] = []
    for r in packages.RECOMMENDED_THEMES:
        pk = r["pkgs"].get(env.family, [])
        cmd = packages.display_command(env, pk) if pk else None
        if not pk:
            continue
        here = r["id"] in have
        rows.append(W.hbox(W.vbox(W.label(r["name"]), W.label(str(r["kind"]).capitalize(), "lr-small"), hexpand=True),
                           W.label("Installed", "lr-small") if here else None, gap=10, css=["lr-row"]))
        if cmd and not here:
            rows.append(command(win, cmd, lambda pk=pk, n=r["name"]: install_packages(win, n, lambda: packages.run_install(env, pk), lambda: win.app.emit("themes"))))
    return W.vbox(*(rows or [W.lead("None are packaged for your system.")]), gap=4)
