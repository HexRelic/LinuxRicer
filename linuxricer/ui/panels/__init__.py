"""The side panel: whatever you are changing, for the page and the app that are open."""

from __future__ import annotations

from typing import Any, Callable

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk  # noqa: E402

from .. import widgets as W  # noqa: E402


def build(win) -> tuple[Gtk.Widget, Gtk.Widget | None]:
    """(content, foot that stays at the bottom)"""
    page = win.page
    if win.job is not None:
        from .review import review
        return review(win)
    if win.mix is not None and page == "rices":
        return win.mix.panel(), None
    if win.app_id and page in ("look", "apps"):
        from .one_app import one_app
        return one_app(win, win.app_id), None
    if page == "look":
        from .look import look
        return look(win), None
    if page == "apps":
        from .apps import apps
        return apps(win), None
    if page == "rices":
        from .rices import find
        return find(win), None
    if page == "history":
        from .history import change
        return change(win), None
    from .settings import contents
    return contents(win), None


# ------------------------------------------------- pieces several panels use
def fold(win, key: str, title: str, make: Callable[[], Gtk.Widget], hint: str = "") -> W.Fold:
    """A line that opens, and is still open the next time you come by."""
    def remember(on: bool) -> None:
        (win.folds.add if on else win.folds.discard)(key)
    return W.Fold(title, make, hint, key in win.folds, remember)


def only(text: str, do: Callable[[], Any]) -> Gtk.Widget:
    """Apply just this, not the whole rice."""
    b = W.button(text, do)
    b.set_hexpand(True)
    return W.hbox(b, css=["lr-only"])


def command(win, cmd: str, install: Callable[[], Any] | None = None) -> Gtk.Widget:
    """A command to copy, and a button that runs it when Settings allow that."""
    words = W.label(cmd, "lr-cmd", wrap=True, select=True)
    row = W.Flow(words, W.button("Copy", lambda: (W.copy_text(win, cmd), win.app.toast("Command copied")), "copy", "small"))
    if install is not None and win.app.settings.get("package_mode") == "pkexec":
        row.append(W.button("Install", install, "download", "small", "go"))
    return row


def install_packages(win, name: str, run: Callable[[], Any], then: Callable[[], Any] | None = None) -> None:
    """Runs a package manager in the background; it asks for the password itself."""
    app = win.app
    app.toast(f"Asking for your password, then installing {name}…")

    def done(res) -> None:
        if isinstance(res, Exception) or not res.ok:
            text = str(res) if isinstance(res, Exception) else (res.err or res.out or "Unknown error").strip()[-800:]
            W.alert(win, f"{name} was not installed", text, [("ok", "Close", None)])
            return
        app.toast(f"{name} is installed.")
        app.refresh_detection(full=True)
        if then:
            then()
    app.run_bg(run, done)
