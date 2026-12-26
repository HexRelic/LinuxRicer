"""What will change, line by line: files with their new text, settings, commands."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk  # noqa: E402

from .. import widgets as W  # noqa: E402

GLYPH = {"file": "note", "system": "shield", "setting": "sliders", "command": "terminal", "error": "warning"}


def count(items) -> str:
    """"3 files, 2 settings, 1 command\""""
    n = {k: sum(1 for i in items if i.kind in kinds) for k, kinds in (("file", ("file", "system")), ("setting", ("setting",)), ("command", ("command",)))}
    return ", ".join(f"{v} {k}{'s' if v != 1 else ''}" for k, v in n.items())


def short(target: str) -> str:
    return target.removeprefix("gsettings ").replace("org.gnome.", "", 1).replace("shell.extensions.", "")


def plan_list(win, notes: list[str], items: list) -> Gtk.Widget:
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
    for n in notes:
        box.append(W.note(n))
    for it in items:
        glyph = W.icon(GLYPH.get(it.kind, "note"), 14)
        glyph.add_css_class("lr-lead")
        glyph.set_valign(Gtk.Align.START)
        glyph.set_margin_top(3)
        if it.kind in ("file", "system"):
            body = _file(win, it)
        elif it.kind == "setting":
            same = it.before == it.after
            sub = f"{it.after}, as it is now" if same else f"{it.before or '(not set)'} → {it.after}"
            body = _two(short(it.target), sub)
        elif it.kind == "command":
            body = _two(it.after or it.target, it.target)
        else:
            body = _two(it.target, it.after or "")
        box.append(W.hbox(glyph, body, gap=10, css=["lr-row"]))
    if not items and not notes:
        box.append(W.lead("Nothing to change here right now."))
    return box


def _two(title: str, sub: str) -> Gtk.Widget:
    return W.vbox(W.label(title, wrap=True), W.label(sub, "lr-small", wrap=True, lines=4, ellipsize=True), hexpand=True)


def _file(win, it) -> Gtk.Widget:
    new, same = it.before is None, it.before == it.after
    if it.binary:
        state = "Picture or data"
    elif new:
        state = "New file"
    elif same:
        state = "Stays the same"
    else:
        old = set(it.before.splitlines())
        n = sum(1 for ln in (it.after or "").splitlines() if ln not in old)
        state = f"{n} line{'s' if n != 1 else ''} change"
    if it.kind == "system":
        state = "Needs your password. " + state
    head = _two(it.target, state)
    if it.binary or not win.app.settings.get("show_diff"):
        return head
    whole = W.code_view(it.after or "", 340)
    stack = Gtk.Stack(vhomogeneous=False)
    stack.add_named(whole, "new")
    seg = None
    if not new and not same:
        stack.add_named(W.diff_view(it.before, it.after, 340), "diff")
        stack.set_visible_child_name("diff")
        seg = W.Seg((("diff", "Changes"), ("new", "Whole file")), "diff", stack.set_visible_child_name, "Show")
    tools = W.Flow(seg, W.button("Copy", lambda: (W.copy_text(win, it.after or ""), win.app.toast("Copied")), "copy", "small"))
    inside = Gtk.Revealer(child=W.vbox(tools, stack, gap=8, margin_top=8))
    b = Gtk.ToggleButton(child=head, css_classes=["lr-link", "quiet"], hexpand=True)
    W.named(b, f"{it.target}: {state}")
    b.connect("toggled", lambda w: inside.set_reveal_child(w.get_active()))
    return W.vbox(b, inside, hexpand=True)
