"""One app: is it here, does it get the rice, its options, and what applying would change."""

from __future__ import annotations

import hashlib
import json
import shutil
import time
from typing import Any, Callable

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk  # noqa: E402

from ... import modules as M  # noqa: E402
from ...core import actions, paths  # noqa: E402
from ...modules.base import Context, Option  # noqa: E402
from .. import live  # noqa: E402
from .. import pen as P  # noqa: E402
from .. import widgets as W  # noqa: E402
from ..scene import Kit  # noqa: E402
from ..scene import kit as scene_kit  # noqa: E402
from ..skin import Skin  # noqa: E402
from . import fold  # noqa: E402
from .plan_view import plan_list  # noqa: E402

# module id -> (kind of preview, extra argument, programs it needs, height): drawn by the real program
REAL = {"tmux": ("tmux", "", ("tmux",), 24), "ohmyzsh": ("prompt", "", ("zsh",), 70), "gtk_theme": ("gtk3", "both", (), 190),
        "sourceview": ("gtk3", "mousepad", (), 220)}
# choices you can see: each one drawn instead of named
DRAWN: dict[tuple[str, str], Callable[[Kit, str], Any]] = {
    ("tmux", "layout"): lambda k, v: k.tmux(v), ("starship", "preset"): lambda k, v: k.prompt(v, "ls", caret=False),
    ("ohmyzsh", "style"): lambda k, v: k.prompt(v, "ls", caret=False), ("ohmyposh", "style"): lambda k, v: k.prompt(v, "ls", caret=False),
    ("bash", "style"): lambda k, v: k.prompt(v, "ls", caret=False)}
PLACES = {"xfce": "Xfce", "kde": "KDE Plasma", "x11": "X11", "gnome": "GNOME", "ubuntu": "Ubuntu", "cosmic": "COSMIC"}


def one_app(win, mid: str) -> Gtk.Widget:
    app, m = win.app, M.get(mid)
    det = app.detections.get(mid)
    here = bool(det and det.installed)
    fits = app.relevant(m)
    status = W.hbox(W.icon("check" if here else "info", 15), W.label(
        "Looking for it…" if det is None else (f"On this computer: {det.label}" + (f", {det.detail}" if det.detail else "")) if here else "Not on this computer",
        "lr-lead", wrap=True), gap=8)

    def install() -> None:
        from ..dialogs import how_to_install
        how_to_install(win, m)
    body = W.vbox(W.link("All apps" if win.page == "apps" else "Whole look", win.close_app, "go-next", "lr-flip"), W.h2(m.name), W.lead(m.description), status, gap=8)
    if app.env_ready and not fits:
        places = ", ".join(PLACES.get(d, d.capitalize()) for d in sorted((m.desktops or set()) | (m.sessions or set())))
        body.append(W.note(f"Made for {places}. You are on {app.env.desktop_label} ({app.env.session})."))
    if det is not None and not here:
        body.append(W.Flow(W.button("How to install", install, "download", "go")))
        body.append(W.note("You can set it up now. The files are ready when you install it."))
    if m.apply_note:
        body.append(W.note(m.apply_note))

    # ---- the tick
    if m.boot:
        body.append(W.note("A mistake here can stop the computer from starting. It is never ticked for you: apply it from here, or tick it yourself in “What will change”."))
    else:
        def tick(on: bool) -> None:
            app.set_module_on(m, on)
            win.refresh_page()
            win.monitor.new.again()
            win.repaint()
        body.append(W.Switch("Gets this rice", app.module_on(m), tick, "Together with the rest, when you apply"))

    # ---- options
    plan = _Plan(win, m)

    def put(key: str, value: Any, again: bool) -> None:
        app.rice.module_opts(mid)[key] = value
        app.touch("modules")
        plan.soon()
        if again:
            W.later(win.refresh_panel)
    ctx = Context(app.rice, app.env, m, app.settings)
    names = list(dict.fromkeys(o.group for o in m.options))
    for g in names:
        if len(names) > 1:
            body.append(W.h3(g))
        for o in m.options:
            if o.group == g:
                body.append(_option(win, m, o, ctx.o[o.key], put))

    def reset() -> None:
        app.rice.modules.pop(mid, None)
        app.touch("modules")
        app.toast("Its options are as the rice wants them.")
        win.refresh_panel()
    apply = W.button("Apply only this", lambda: app.apply_targets([mid], m.name), "", *(("go",) if here and fits else ()))
    body.append(W.Flow(apply, W.button("Reset", reset, "undo", tip="Back to what the rice asks for") if m.options else None, margin_top=8))
    body.append(fold(win, "plan", "What will change", plan.widget))
    kind = REAL.get(mid)
    if kind and all(shutil.which(b) for b in kind[2]):
        body.append(fold(win, "real", "Drawn by the real program", lambda: _real(win, m, kind)))
    past = [t for t in reversed(win.changes()) if mid in t.modules][:5]
    if past:
        body.append(fold(win, "past", "Earlier changes", lambda: W.vbox(*(_past(app, t) for t in past))))
    return body


def _past(app, t) -> Gtk.Widget:
    when = time.strftime("%-d %b %Y, %H:%M", time.localtime(t.created))
    n = f"{t.count} change{'s' if t.count != 1 else ''}"
    return W.hbox(W.vbox(W.label(t.title, wrap=True), W.label(f"{when}, {n}" + (", undone" if t.restored else ""), "lr-small"), hexpand=True),
                  None if t.restored else W.button("Undo", lambda: app.undo(t.id), "undo", "small"), gap=10, css=["lr-row"])


def _option(win, m, o: Option, value: Any, put: Callable[[str, Any, bool], None]) -> Gtk.Widget:
    if o.kind == "bool":
        return W.Switch(o.label, bool(value), lambda v: put(o.key, v, False), o.subtitle)
    if o.kind in ("int", "float"):
        part = o.kind == "float" and o.max <= 1
        v = value if value is not None else o.min
        return W.Range(o.label, v, o.min, o.max, o.step, lambda x: put(o.key, int(x) if o.kind == "int" else round(float(x), max(1, o.digits)), False),
                       "%" if part else "", 0 if o.kind == "int" else max(1, o.digits), o.subtitle)
    if o.kind == "font":
        have = [n for n, mono in W.families() if mono]
        choices = [(n, n) for n in dict.fromkeys([str(value), *have])]
        return W.field(o.label, W.pick(choices, value, lambda v: put(o.key, v, False), o.label), o.subtitle)
    if o.kind == "color":
        return W.hbox(W.label(o.label, grow=True, wrap=True), W.color_button(str(value), lambda v: put(o.key, v, False), o.label), gap=10, css=["lr-row"])
    if o.kind == "text":
        return W.field(o.label, W.entry(str(value or ""), lambda v: put(o.key, v[:200], False), name=o.label), o.subtitle)
    choices = o.choices or []
    if (m.id, o.key) in DRAWN:
        return _drawn(win, m, o, value, put)
    if len(choices) <= 4 and sum(len(n) for _v, n in choices) < 34:
        return W.field(o.label, W.Seg(choices, value, lambda v: put(o.key, v, False), o.label), o.subtitle)
    return W.field(o.label, W.pick(choices, value, lambda v: put(o.key, v, False), o.label), o.subtitle)


def _drawn(win, m, o: Option, value: Any, put) -> Gtk.Widget:
    """Every choice as a small picture of itself, in the colours of the rice."""
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, css_classes=["lr-list"])
    kit = scene_kit(Skin(win.app.rice, win.app), 9.5, 0.8)
    first = None
    for v, name in o.choices or []:
        node = DRAWN[(m.id, o.key)](kit, v)
        art = Choice(node, kit.k.p.bg)
        b = Gtk.ToggleButton(child=W.vbox(art, W.label(name, "lr-small", ellipsize=True), gap=5), active=v == value, group=first, css_classes=["tall", "look"])
        W.named(b, name)
        first = first or b
        b.connect("toggled", lambda w, v=v: w.get_active() and put(o.key, v, False))
        box.append(b)
    return W.vbox(W.label(o.label), W.label(o.subtitle, "lr-small", wrap=True) if o.subtitle else None, box, gap=5, css=["lr-row"])


class Choice(Gtk.Widget):
    def __init__(self, node: P.Node, bg: str) -> None:
        super().__init__(hexpand=True, accessible_role=Gtk.AccessibleRole.PRESENTATION)
        self.node, self.bg = node, bg
        self.made: P.Drawing | None = None

    def do_measure(self, way, _f):
        n = 80 if way == Gtk.Orientation.HORIZONTAL else round(self.node.h + 12)
        return n, n, -1, -1

    def do_snapshot(self, snapshot):
        w, h = self.get_width(), self.get_height()
        if self.made is None or self.made.w != w - 16:
            self.made = P.Drawing(self.node, w - 16)
        pen = P.Pen(snapshot)
        snapshot.push_rounded_clip(P.rounded(0, 0, w, h, 7))
        pen.fill(0, 0, w, h, self.bg)
        snapshot.translate(P.point(8, 6))
        if self.made.node is not None:
            snapshot.append_node(self.made.node)
        live.paint(pen, self.made.live)
        snapshot.pop()


class _Plan:
    """The files, settings and commands of one app, worked out by the engine again when an option changes."""

    def __init__(self, win, m) -> None:
        self.win, self.m = win, m
        self.box: Gtk.Box | None = None
        self._id, self._run = 0, 0

    def widget(self) -> Gtk.Widget:
        self.box = W.vbox(W.lead("Working it out…"))
        self.soon(0)
        return self.box

    def soon(self, delay: int = 400) -> None:
        if self.box is None:
            return
        if self._id:
            GLib.source_remove(self._id)
        self._id = GLib.timeout_add(delay, self._go)

    def _go(self) -> bool:
        self._id = 0
        self._run += 1
        run, app, m = self._run, self.win.app, self.m
        rice, env, settings = app.rice.copy(), app.env, app.settings
        also = frozenset(x.id for x in app.targets_here() if app.module_on(x)) | {m.id}

        def work():
            plan = m.build(rice, env, settings, also)
            return plan.notes, actions.preview([plan])

        def done(got) -> None:
            if run != self._run or self.box is None or self.box.get_root() is None:
                return
            W.clear(self.box)
            self.box.append(W.note(f"This could not be worked out: {got}") if isinstance(got, Exception) else plan_list(self.win, *got))
        app.run_bg(work, done)
        return False


def _real(win, m, kind) -> Gtk.Widget:
    """A picture made by the real program (tmux, zsh, GTK 3) from what applying would write, in a throw-away folder."""
    app = win.app
    data = app.rice.to_dict()
    key = hashlib.sha1(json.dumps({**data, "saved": 0}, sort_keys=True).encode()).hexdigest()[:10]
    out = paths.APP_CACHE / f"preview-{m.id}-{key}.png"
    say = W.lead("Drawing…")
    pic = Gtk.Picture(can_shrink=True, content_fit=Gtk.ContentFit.CONTAIN, height_request=kind[3])
    W.named(pic, f"{m.name} in this rice")

    def work() -> bool:
        from ... import preview
        paths.APP_CACHE.mkdir(parents=True, exist_ok=True)
        for old in paths.APP_CACHE.glob(f"preview-{m.id}-*.png"):
            if old != out:
                old.unlink(missing_ok=True)
        return out.is_file() or preview.render(kind[0], data, out, kind[1])

    def done(ok) -> None:
        if ok is True:
            pic.set_filename(str(out))
            say.set_text("Made in a throw-away folder. Nothing on your computer was changed.")
        else:
            say.set_text("The real program could not draw this.")
    app.run_bg(work, done)
    return W.vbox(pic, say, gap=6)
