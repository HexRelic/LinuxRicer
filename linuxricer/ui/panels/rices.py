"""Rices: finding one, keeping your own, and taking only parts of one."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk  # noqa: E402

from ... import modules as M  # noqa: E402
from ...core import color as C  # noqa: E402
from ...core import fonts as F  # noqa: E402
from ...core import state as S  # noqa: E402
from .. import library as L  # noqa: E402
from .. import widgets as W  # noqa: E402
from ..getfonts import Fit  # noqa: E402
from ..stage import Mini  # noqa: E402
from . import extras  # noqa: E402
from .look import NAMES, strip  # noqa: E402


class About(Gtk.Box):
    """The small desktop: the rice on the counter, or the one you point at."""

    def __init__(self, win) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.win = win
        self.mini = Mini(win.app)
        self.title, self.line, self.warn = W.h2(""), W.lead(""), W.note("")
        self.band = Gtk.Box()
        for w in (self.mini, self.title, self.line, self.band, self.warn):
            self.append(w)
        self.show(win.app.rice.to_dict())

    def show(self, data: dict[str, Any]) -> None:
        self.data = data
        rice = S.Rice()
        rice.load_dict(data, trusted=True)
        self.mini.show(rice)
        self.title.set_text(rice.name)
        self.line.set_text(L.about(data))
        W.clear(self.band)
        s = strip(self.win, rice.palette, 200, 20)
        s.set_hexpand(True)
        self.band.append(s)
        text = fonts_line(self.win.app, rice)
        self.warn.set_text(text)
        self.warn.set_visible(bool(text))


def fonts_line(app, rice: S.Rice) -> str:
    """What happens to the fonts of a rice that are not on this computer."""
    have, get, gone = {n.lower() for n, _m in W.families()}, set(), set()
    for k, _n in FONTS[:4]:
        got = F.look(rice.fonts[k], have)
        if got is None:
            gone.add(rice.fonts[k])
        elif got.get:
            get.add(got.name)
    if gone or get and app.settings.get("get_fonts") == "off":
        return f"{W.and_(sorted(gone | get))} {'is' if len(gone | get) == 1 else 'are'} not on this computer, so your own {'font stays' if len(gone | get) == 1 else 'fonts stay'}."
    return f"Uses the free font{'s' if len(get) > 1 else ''} {W.and_(sorted(get))}. LinuxRicer gets {'it' if len(get) == 1 else 'them'} for you." if get else ""


def find(win) -> Gtk.Widget:
    app, memory = win.app, win.memory
    win.about = About(win)

    def narrow(key: str):
        def go(v) -> None:
            memory[key] = v
            win.refresh_page()
        return go
    kinds = [("all", "Any character"), *L.CHARACTER.items()]
    return W.vbox(
        win.about,
        W.Flow(W.button("Put it on the desk", lambda: win.go("look"), "", "go"), W.button("Take only parts…", lambda: start_mix(win), "split")),
        extras.sky_switch(win), extras.login_switch(win),
        W.h3("Find one"), W.search_entry(memory.get("find", ""), "Name, font, wallpaper, character", narrow("find")),
        W.Seg((("all", "All"), ("dark", "Dark"), ("light", "Light")), memory.get("shade", "all"), narrow("shade"), "Dark or light"),
        W.pick(kinds, memory.get("char", "all"), narrow("char"), "Character"),
        W.h3("Your own"),
        W.Flow(W.button("Save this look…", lambda: save(win), "plus"), W.button("Save as a file…", lambda: send(win), "download"),
               W.button("Open a file…", lambda: open_file(win), "upload")),
        W.note("A rice file holds colours, fonts and choices. It can't run anything."), gap=10)


# ------------------------------------------------------------------ your own
def save(win) -> None:
    app = win.app

    def go(name: str) -> None:
        app.rice.name = name[:64]
        S.save_profile(app.rice, app.rice.name)
        app.library.reload()
        app.touch("name")
        app.emit("library")
        app.toast(f"“{app.rice.name}” is saved.")
    W.ask_name(win, "Save this look", "It joins your own rices, on this computer.", "Save", app.rice.name, go)


def delete(win, entry: L.Entry) -> None:
    from gi.repository import Gio, GLib

    def go() -> None:
        try:
            Gio.File.new_for_path(str(entry.path)).trash(None)
            win.app.toast("It is in the trash.")
        except GLib.Error as e:
            win.app.toast(f"Could not delete it: {e.message}")
        win.app.library.reload()
        win.app.emit("library")
    W.ask(win, f"Delete “{entry.name}”?", "The file goes to the trash.", "Delete", go, danger=True)


def send(win) -> None:
    """Export: with the wallpaper, or as plain text."""
    from ..dialogs import send_rice
    slug = win.app.rice.name.replace(" ", "-").replace("/", "-").lower()
    send_rice(win, lambda: W.save_file(win, "Save the rice", f"{slug}.lrpack", lambda p: export(win, p)),
              lambda: W.save_file(win, "Save the rice", f"{slug}.json", lambda p: export(win, p)))


def export(win, out: Path) -> None:
    app = win.app
    try:
        if out.suffix == ".json":
            S.export_rice(app.rice, out)
            app.toast("Saved as plain text, without the wallpaper.")
        else:
            from ...core import wallgen
            from ...core.pack import export_pack
            rice = app.rice.copy()
            if wallgen.painted(rice):
                wallgen.follow(rice)
            notes = export_pack(rice, out)
            app.toast("Saved with the wallpaper and the list of fonts" + (f". {notes[0]}" if notes else "."), timeout=6)
    except OSError as e:
        app.toast(f"Could not save: {e}")


def open_file(win) -> None:
    W.choose_file(win, "Open a rice", "Rice packs and rice files", ["*.lrpack", "*.json"], lambda p: load(win, p))


def load(win, path: Path) -> None:
    from ...core.paths import WALLPAPER_DIR
    try:
        if path.suffix == ".json":
            data = S.read_import(path)
        else:
            from ...core.pack import import_pack
            data, _fonts = import_pack(path)  # the rice names them too
    except Exception as e:  # noqa: BLE001 - a broken zip raises several kinds
        W.alert(win, "This is not a rice", str(e), [("ok", "OK", None)])
        return
    # Everything was cleaned as coming from a stranger. Only a wallpaper the pack brought, in LinuxRicer's own folder, may be a path.
    if not str(data.get("wallpaper", "")).startswith(f"{WALLPAPER_DIR}/"):
        data["wallpaper"] = ""
    win.app.choose(data)


# ----------------------------------------------------------------- only parts
PARTS = (("palette", "Colours"), ("fonts", "Fonts"), ("style", "Shapes and sizes"), ("wallpaper", "Wallpaper"), ("modules", "App options"), ("desktop", "Themes and icons"))
FONTS = (("ui", "Menus"), ("doc", "Documents"), ("mono", "Terminal"), ("title", "Titles"), ("ui_size", "Menu size"), ("mono_size", "Terminal size"))
STYLE = (("radius", "Corners"), ("gap", "Gaps"), ("border", "Border"), ("padding", "Room inside"), ("opacity", "Solid"), ("blur", "Blur"), ("shadows", "Shadows"),
         ("flavor", "Character"), ("sky", "Over the desktop"), ("dock_icons", "Dock icons"), ("panel_icons", "Panel icons"), ("launcher_icons", "Launcher icons"))
DESKTOP = (("icon_theme", "Icons"), ("cursor_theme", "Pointer"), ("gtk_theme", "Apps"), ("color_scheme", "Tell apps to be"))


class Mix:
    """Start from one rice and take what you like from another."""

    def __init__(self, win, mine: dict[str, Any], other: L.Entry) -> None:
        self.win, self.app, self.mine = win, win.app, mine
        self.other, self.take = other, set[str]()

    def use(self, entry: L.Entry) -> None:
        self.other = entry
        self.take = {k for k in self.take if self.rows(k)}
        self.win.refresh_panel()

    def rows(self, part: str) -> list[tuple[str, Any, Any]]:
        """What differs in one part: (name, mine, theirs)."""
        a, b = self.mine, self.other.data
        if part == "palette":
            all_ = [(NAMES[k], a["palette"][k], b["palette"][k]) for k in NAMES]
            all_ += [("Terminal colours", "", "other ones")] if a["palette"]["ansi"] != b["palette"]["ansi"] else []
        elif part == "fonts":
            all_ = [(n, a["fonts"][k], b["fonts"][k]) for k, n in FONTS]
        elif part == "style":
            all_ = [(n, a["style"][k], b["style"][k]) for k, n in STYLE]
        elif part == "wallpaper":
            all_ = [("Picture", L.wall_name(a), L.wall_name(b))]
        elif part == "modules":
            def say(o: dict) -> str:
                return ", ".join(f"{k} {v}" for k, v in sorted(o.items())) or "as it comes"
            ids = sorted({k for k, v in {**a["modules"], **b["modules"]}.items() if v and k != "wallpaper"})
            all_ = [(M.get(i).name if M.get(i) else i, say(a["modules"].get(i, {})), say(b["modules"].get(i, {}))) for i in ids]
        else:  # a rice that says nothing about a theme leaves yours alone
            all_ = [(n, a["desktop"].get(k) or "as it is", b["desktop"][k]) for k, n in DESKTOP if b["desktop"].get(k)]
        return [r for r in all_ if r[1] != r[2]]

    def mixed(self) -> tuple[S.Rice, Fit]:
        r, b = S.Rice(), S.Rice()
        r.load_dict(self.mine, trusted=True)
        b.load_dict(self.other.data, trusted=True)
        fit = self.app.fit(b) if "fonts" in self.take else Fit()
        if "palette" in self.take:
            r.palette = b.palette
        if "fonts" in self.take:
            r.fonts = b.fonts
        if "style" in self.take:
            r.style = b.style
        if "wallpaper" in self.take:
            r.wallpaper, r.wallpaper_style = b.wallpaper, b.wallpaper_style
            r.modules["wallpaper"] = dict(b.modules.get("wallpaper", {}))
        if "modules" in self.take:
            r.modules.update({k: dict(v) for k, v in b.modules.items() if k != "wallpaper"})
        if "desktop" in self.take:
            r.desktop.update({k: self.other.data["desktop"][k] for k, _n in DESKTOP if self.other.data["desktop"].get(k)})
        if self.take and not r.name.endswith(" mix"):
            r.name = f"{r.name[:60]} mix"
        return r, fit

    def panel(self) -> Gtk.Widget:
        self.mini = Mini(self.app)
        self.mini.show(self.mixed()[0])
        entries = [e for e in self.app.library.all() if e.name != self.mine["name"]]
        names = [(e, ("Yours: " if e.path else "") + e.name) for e in entries]
        self.go = W.button("", self.done, "", "go")
        body = W.vbox(W.link("All rices", self.stop, "go-next", "lr-flip"), self.mini, W.h2("Only parts of a rice"),
                      W.lead(f"Start from {self.mine['name']} and take what you like from"),
                      W.pick(names, self.other, lambda e: W.later(lambda: self.use(e)), "Take parts from"), gap=10)
        lines = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.checks: dict[str, Gtk.CheckButton] = {}
        for part, name in PARTS:
            rows = self.rows(part)
            c = Gtk.CheckButton(active=part in self.take, sensitive=bool(rows), css_classes=["lr-check"], valign=Gtk.Align.CENTER)
            W.named(c, f"Take {name.lower()}")
            c.connect("toggled", lambda w, p=part: self._tick(p, w.get_active()))
            self.checks[part] = c
            hint = "The same" if not rows else f"{len(rows)} differ" if len(rows) > 1 else "1 differs"
            lines.append(W.Fold(name, lambda rows=rows: self._table(rows), hint, lead_widget=c))
        body.append(lines)
        body.append(W.Flow(self.go))
        self._label()
        return body

    def _table(self, rows) -> Gtk.Widget:
        grid = Gtk.Grid(column_spacing=10, row_spacing=6, column_homogeneous=True)
        for x, text in ((1, self.mine["name"]), (2, self.other.name)):
            grid.attach(W.label(text, "lr-small", ellipsize=True), x, 0, 1, 1)
        for y, (name, a, b) in enumerate(rows, 1):
            grid.attach(W.label(name, "lr-small", wrap=True), 0, y, 1, 1)
            for x, v in ((1, a), (2, b)):
                if C.is_hex(v):
                    w: Gtk.Widget = W.Art(lambda pen, ww, h, v=v: (pen.fill(0, 0, ww, h, v, 5), pen.line(0, 0, ww, h, 1, ("#808080", 0.4), 5)), 34, 16, name=v,
                                          halign=Gtk.Align.START, valign=Gtk.Align.CENTER)
                else:
                    w = W.label("on" if v is True else "off" if v is False else str(v), wrap=True)
                grid.attach(w, x, y, 1, 1)
        return grid

    def _tick(self, part: str, on: bool) -> None:
        (self.take.add if on else self.take.discard)(part)
        self.mini.show(self.mixed()[0])
        self._label()

    def _label(self) -> None:
        n = len(self.take)
        W.fill_button(self.go, "Tick the parts you want" if not n else "Take this part" if n == 1 else f"Take these {n} parts")
        self.go.set_sensitive(bool(n))

    def stop(self) -> None:
        self.win.mix = None
        self.win.refresh_panel()

    def done(self) -> None:
        rice, fit = self.mixed()
        what = ", ".join(n.lower() for k, n in PARTS if k in self.take)
        app, other = self.app, self.other.name
        self.win.mix = None
        app.previous = app.rice.to_dict()
        app.rice.load_dict(rice.to_dict(), trusted=True)
        app.touch("rice")
        self.win.go("look")
        app.fonts.expect(fit)
        app.toast(f"Took {what} from {other}.", "Apply", app.apply_rice, timeout=8)


def start_mix(win) -> None:
    """From the rice you had before (or the one on your desktop), with the one you just picked."""
    app = win.app
    here = app.library.find(app.rice.name)
    now = app.engine.looks.now
    mine = next((d for d in (app.previous, now) if d and d["name"] != app.rice.name), None) if here else None
    if mine is None or here is None:  # your own changes: take parts of something else into them
        mine = app.rice.to_dict()
        here = next(e for e in app.library.all() if e.name != mine["name"])
    win.mix = Mix(win, mine, here)
    if win.page != "rices":
        win.go("rices")
    else:
        win.refresh_panel()
