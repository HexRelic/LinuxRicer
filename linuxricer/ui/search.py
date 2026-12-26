"""Find anything: pages, apps, rices, settings and things to do."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gtk  # noqa: E402

from .. import modules as M  # noqa: E402
from . import widgets as W  # noqa: E402

MOST = 9


@dataclass
class Hit:
    name: str
    where: str
    do: Callable[[], Any]
    glyph: str = ""
    colours: tuple[str, str, str] | None = None  # a rice: background and accents
    words: str = ""


def everything(win) -> list[Hit]:
    from .panels.settings import SECTIONS
    from .window import MENU, TABS
    app = win.app
    out = [Hit(name, "Look", lambda k=key: win.show_tab(k), glyph) for key, name, glyph in TABS]
    out += [Hit(name, "Settings", lambda k=key: win.settings_at(k), glyph) for key, name, glyph in SECTIONS]
    out += [Hit("GNOME extensions", "Apps", lambda: win.open_cat("@ext"), "puzzle"), Hit("Flatpak apps", "Apps", lambda: win.open_cat("@flat"), "package"),
            Hit("History", "Undo and earlier looks", lambda: win.go("history"), "history", words="backups snapshots undo copies")]
    out += [Hit(c.title, "Apps", lambda i=c.id: win.open_cat(i), c.icon, words=c.subtitle) for c in M.CATEGORIES]
    out += [Hit(name.rstrip("…"), "Do it", lambda w=what: win.menu[w].emit("clicked"), glyph) for what, name, glyph, _key in MENU if what != "quit"]
    here = app.targets_here()
    found = {m.id for m in here}
    for m in here + [m for m in M.all_modules() if m.id not in found]:
        options = ", ".join(o.label for o in m.options[:3])
        out.append(Hit(m.name, (options or "App") if m.id in found else "Not on this computer", lambda i=m.id: win.open_app(i), m.icon,
                       words=f"{m.description} {m.keywords} {m.id}"))
    for e in app.library.all():
        p = e.data["palette"]
        out.append(Hit(e.name, "Your rice" if e.path else "Rice", lambda e=e: app.choose(e.data), colours=(p["bg"], p["accent"], p["accent2"]), words=e.words()))
    return out


def find(hits: list[Hit], q: str) -> list[Hit]:
    q = q.strip().lower()
    if not q:
        return hits[:MOST]

    def rank(h: Hit) -> int:
        name = h.name.lower()
        if name.startswith(q):
            return 0
        if q in name:
            return 1
        text = f"{name} {h.where} {h.words}".lower()
        return 2 if all(w in text for w in q.split()) else 9
    return sorted((h for h in hits if rank(h) < 9), key=rank)[:MOST]


class SearchDialog:
    def __init__(self, win) -> None:
        self.win, self.hits = win, everything(win)
        self.dlg = Adw.Dialog(title="Find anything", content_width=560)
        self.entry = Gtk.Entry(placeholder_text="Find an app, a rice or a setting", hexpand=True)
        W.named(self.entry, "Find anything")
        self.list = Gtk.ListBox(selection_mode=Gtk.SelectionMode.BROWSE, css_classes=["lr-hits"], activate_on_single_click=True)
        self.list.connect("row-activated", lambda _l, row: self._go(row))
        self.entry.connect("changed", lambda e: self.show(e.get_text()))
        self.entry.connect("activate", lambda _e: self._go(self.list.get_selected_row()))
        keys = Gtk.EventControllerKey()
        keys.connect("key-pressed", self._key)
        self.entry.add_controller(keys)
        box = W.vbox(self.entry, self.list, gap=6, css=["lr-search"], margin_top=12, margin_bottom=12, margin_start=12, margin_end=12)
        self.dlg.set_child(box)
        self.dlg.set_focus(self.entry)
        self.show("")
        self.dlg.present(win)
        self.entry.grab_focus()

    def show(self, q: str) -> None:
        self.list.remove_all()
        self.found = find(self.hits, q)
        for h in self.found:
            if h.colours:
                bg, a, b = h.colours
                art: Gtk.Widget = W.Art(lambda pen, w, hh, c=(bg, a, b): (pen.fill(0, 0, w, hh, c[0], 6), pen.fill(6, 7, 8, 8, c[1], 9), pen.fill(16, 7, 8, 8, c[2], 9),
                                                                         pen.line(0, 0, w, hh, 1, ("#808080", 0.4), 6)), 30, 22, valign=Gtk.Align.CENTER)
            else:
                art = W.icon(h.glyph, 18)
                art.set_size_request(30, -1)
            line = W.hbox(art, W.label(h.name, ellipsize=True), W.label(h.where, "lr-small", ellipsize=True, xalign=1.0, grow=True), gap=13)
            row = Gtk.ListBoxRow(child=line)
            W.named(row, f"{h.name}, {h.where}")
            self.list.append(row)
        if self.found:
            self.list.select_row(self.list.get_row_at_index(0))
        else:
            self.list.append(Gtk.ListBoxRow(child=W.lead("Nothing with that name. Try “dock” or “font”."), selectable=False, activatable=False))

    def _key(self, _c, key, _code, _mods) -> bool:
        step = {Gdk.KEY_Down: 1, Gdk.KEY_Up: -1}.get(key)
        row = self.list.get_selected_row()
        if step is None or row is None:
            return False
        self.list.select_row(self.list.get_row_at_index((row.get_index() + step) % len(self.found)))
        return True

    def _go(self, row) -> None:
        if row is None or not self.found:
            return
        h = self.found[row.get_index()]
        self.dlg.close()
        W.later(h.do)
