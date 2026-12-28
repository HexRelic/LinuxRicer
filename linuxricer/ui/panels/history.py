"""History: copies of your setup and everything you applied, each as the look it left."""

from __future__ import annotations

import time
from typing import Any

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk  # noqa: E402

from ...core import appsettings, history, paths  # noqa: E402
from ...core.palette import Palette  # noqa: E402
from ...core.schemes import by_name  # noqa: E402
from ...core.state import Rice  # noqa: E402
from .. import widgets as W  # noqa: E402
from . import fold  # noqa: E402
from .look import strip  # noqa: E402


def what(t: history.Transaction) -> str:
    kind = "Your setup before LinuxRicer" if t.original else {"snapshot": "A copy of your setup", "auto": "Changed by day and night"}.get(t.kind, "A change you applied")
    return f"{kind}, {time.strftime('%-d %b %Y, %H:%M', time.localtime(t.created))}" + (", undone" if t.restored else "")


def box_of(win, t: history.Transaction):
    """A change as a box on the counter."""
    from ..counter import RiceBox
    _before, look = win.app.engine.looks.of(t)
    if look is None:  # nothing says how it looked: a plain box
        plain = Rice()
        plain.palette = by_name("Adwaita Dark") or Palette()
        look = plain.to_dict()
        name = t.title
    else:
        name = look["name"]
    when = time.strftime("%-d %b", time.localtime(t.created))
    glyph = "shield" if t.original else "layers" if t.kind == "snapshot" else "undo" if t.restored else "moon" if t.kind == "auto" else "check"
    under = W.hbox(W.icon(glyph, 11), Gtk.Label(label=when), gap=5, halign=Gtk.Align.CENTER, css=["lr-small"])
    b = RiceBox(win.app, t.id, look, lambda box: win.show_change(box.key), name=name, under=under)
    b.set_tooltip_text(f"{t.title}\n{what(t)}")
    if t.restored:
        b.tray.set_opacity(0.5)
    return b


def change(win) -> Gtk.Widget:
    app = win.app
    save = W.button("Save a copy now", lambda: app.take_snapshot(title="Saved by hand"), "plus", "small")
    save.set_hexpand(True)
    save.set_halign(Gtk.Align.START)
    top = W.hbox(save, W.round_button("folder", "Open the folder with the copies", lambda: W.open_folder(win, paths.BACKUP_DIR)))
    t = next((t for t in win.changes() if t.id == win.change_id), None)
    if t is None:
        return W.vbox(top, W.lead("Nothing here yet. A copy of your setup is saved when LinuxRicer opens, and every change you apply shows up here."), gap=12)
    _before, look = app.engine.looks.of(t)
    snap, keep = t.kind == "snapshot", app.settings.get("snapshot_keep" if t.kind == "snapshot" else "backup_keep")
    files = sum(1 for f in t.files if f.get("existed")) if snap else len(t.files)
    rows = [("What", what(t).split(",")[0]), ("When", time.strftime("%a %-d %b %Y, %H:%M", time.localtime(t.created))),
            ("Inside", f"{files} file{'s' if files != 1 else ''}, {len(t.settings)} setting{'s' if len(t.settings) != 1 else ''}")]
    if look is not None:
        rows.append(("Fonts", f"{look['fonts']['ui']}, {look['fonts']['mono']}"))
    band: Any = None
    if look is not None:
        band = strip(win, Palette.from_dict(look["palette"]), 200, 20)
        band.set_hexpand(True)
    body = W.vbox(top, W.h2(look["name"] if look is not None else t.title), W.lead(t.title), band, W.facts(rows), gap=12)
    if t.restored and not snap:
        body.append(W.hbox(W.icon("check"), W.lead("Undone. Everything it changed is back as it was."), gap=8))
    if t.original:
        body.append(W.note("Always kept. This is where “Go back to the original setup” takes you."))
    else:
        def pin(on: bool) -> None:
            history.set_pinned(t, on)
            win.memory.pop("changes", None)
            W.later(win.refresh_panel)
        body.append(W.Switch("Keep this one for good", t.pinned, pin, f"The newest {keep} {'copies' if snap else 'changes'} are kept anyway"))
    acts = W.Flow()
    if not snap and not t.restored:
        acts.append(W.button("Undo only this", lambda: W.ask(
            win, f"Undo “{t.title}”?", "The files and settings it changed go back to how they were. Files you edited since then are kept beside them.", "Undo it",
            lambda: app.undo(t.id)), "undo"))
    if snap and not t.original:
        acts.append(W.button("Use as my original", lambda: _original(win, t)))
    if not t.pinned and not t.original:
        acts.append(W.button("Delete", lambda: W.ask(win, "Delete this one?", "You won't be able to go back to it.", "Delete",
                                                     lambda: (history.delete(t), app.emit("backups")), danger=True), "trash"))
    acts.append(W.button("Its folder", lambda: W.open_folder(win, t.dir), "folder"))
    body.append(acts)
    body.append(fold(win, "inside", "Files and settings in it", lambda: _inside(t)))
    return body


def _original(win, t) -> None:
    def go() -> None:
        history.set_original(t)
        win.app.emit("backups")
        win.app.toast("This is your original setup now.")
    W.ask(win, "Use this copy as your original?", "“Go back to the original setup” will bring you here from now on. The first one stays, kept for good.", "Use it", go)


def _inside(t: history.Transaction) -> Gtk.Widget:
    snap = t.kind == "snapshot"
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)

    def line(glyph: str, title: str, sub: str = "") -> None:
        i = W.icon(glyph, 14)
        i.set_valign(Gtk.Align.START)
        i.set_margin_top(3)
        box.append(W.hbox(i, W.vbox(W.label(title, wrap=True), W.label(sub, "lr-small", wrap=True, lines=3, ellipsize=True) if sub else None, hexpand=True), gap=10, css=["lr-row"]))
    for f in t.files[:300]:
        if not snap or f.get("existed"):
            line("note", paths.home_rel(f["path"]), "saved" if snap else "changed" if f.get("existed") else "made")
    for f in t.system[:50]:
        line("shield", f["path"], "changed" if f.get("existed") else "made")
    for s in t.settings[:300]:
        if s.get("kind") == "app":
            line("sliders", f"{appsettings.NAMES.get(s['app'], s['app'])} settings", appsettings.words(s["old"]) if snap else "changed")
            continue
        where = (s.get("schema") or s.get("channel") or "dconf").removeprefix("org.gnome.")
        line("sliders", f"{where} {s.get('key') or s.get('prop')}", f"{'' if snap else 'was '}{s.get('old') or '(not set)'}")
    for w in t.warnings[:20]:
        line("warning", w)
    return box
