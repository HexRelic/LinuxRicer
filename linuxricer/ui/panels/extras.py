"""What a rice can do beyond the windows: snow or fireworks over the desktop, and the login screen."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk  # noqa: E402

from ... import modules as M  # noqa: E402
from ...modules import login  # noqa: E402
from .. import widgets as W  # noqa: E402

SKY = {"snow": ("Let it snow", "Snow falls over your windows and settles on them"),
       "fireworks": ("Light the fireworks", "Over your windows, and the countdown on New Year's Eve")}
KINDS = (("none", "Nothing"), ("snow", "Snow"), ("fireworks", "Fireworks"))


def _missing(win, name: str) -> Gtk.Widget | None:
    """Why this computer can't show it, or None."""
    app, m = win.app, M.get("sky")
    det = app.detections.get("sky")
    if det is None or det.installed:
        return None

    def install() -> None:
        from ..dialogs import how_to_install
        how_to_install(win, m)
    can = det.detail.startswith("needs")
    return W.hbox(W.vbox(W.label(name, wrap=True), W.label(f"Not yet: it {det.detail}" if can else det.detail, "lr-small", wrap=True), hexpand=True),
                  W.button("How to install", install, "download", "small") if can else None, gap=10, css=["lr-row"])


def _switched(win, what: str, on: bool) -> None:
    app = win.app
    app.set_module_on(M.get("sky"), on)
    win.monitor.new.again()
    win.repaint()
    now = app.now.style.get("sky") if app.now else "none"
    if on or now != "none":
        app.toast(f"{what} {'starts' if on else 'stops'} when you apply.", "Apply it", lambda: app.apply_targets(["sky"], "Snow and fireworks"), timeout=6)


def sky_switch(win) -> Gtk.Widget | None:
    """For a rice that has snow or fireworks."""
    kind = win.app.rice.style.get("sky")
    if kind not in SKY:
        return None
    name, sub = SKY[kind]
    return _missing(win, name) or W.Switch(name, win.app.module_on(M.get("sky")), lambda on: _switched(win, dict(KINDS)[kind], on), sub)


def sky_field(win) -> Gtk.Widget:
    """Any rice can have it."""
    app = win.app

    def put(kind: str) -> None:
        app.rice.style["sky"] = kind
        app.touch("style")
        if kind != "none" and not app.module_on(M.get("sky")):
            app.set_module_on(M.get("sky"), True)
        win.monitor.new.again()
        win.repaint()
    kind = app.rice.style.get("sky", "none")
    seen = kind if app.module_on(M.get("sky")) else "none"
    return _missing(win, "Snow and fireworks") or W.field(
        "Over the desktop", W.Seg(KINDS, seen, put, "Over the desktop"), "It falls in front of your windows, and clicks go through it")


def login_target(app):
    """The login screen this computer really shows, or None."""
    now = login.manager()
    return next((m for m in M.all_modules() if isinstance(m, login.Login) and login.MANAGERS.get(now) == m.service
                 and app.detections.get(m.id) and app.detections[m.id].installed), None)


def login_switch(win) -> Gtk.Widget | None:
    app, m = win.app, login_target(win.app)
    if m is None:
        return None
    on = app.module_on(m) and bool(app.settings.get("allow_system"))

    def flip(want: bool) -> None:
        if not want:
            app.set_module_on(m, False)
            app.toast("The login screen stays as it is now. To take its theme away, undo the change that brought it.", timeout=7)
            win.repaint()
            return

        def answer(r: str) -> None:
            if r != "yes":
                row.set_quietly(False)
                return
            app.settings.set("allow_system", True)
            app.set_module_on(m, True)
            win.repaint()
            app.toast("The login screen changes when you apply.", "Apply it", lambda: app.apply_targets([m.id], m.name), timeout=7)
        W.alert(win, "Theme the login screen too?",
                f"{m.service} shows it before anybody is logged in, so this changes files outside your own folder. You type your password when you apply, once for all of them. "
                "Nothing that came with your system is replaced, and Undo takes it away again. Everybody who uses this computer sees your wallpaper on it.",
                [("no", "Not now", None), ("yes", "Theme it", "suggested")], answer, "yes")
    row = W.Switch("The login screen too", on, flip, f"{m.service}, with your password")
    return row
