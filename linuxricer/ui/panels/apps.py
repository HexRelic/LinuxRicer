"""Apps: the groups, how many get the rice, and the ones that are not on this computer."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk  # noqa: E402

from ... import modules as M  # noqa: E402
from .. import widgets as W  # noqa: E402
from . import fold  # noqa: E402


def apps(win) -> Gtk.Widget:
    app = win.app
    here = app.targets_here()
    on = [m for m in here if app.module_on(m)]
    groups = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1, css_classes=["lr-list"])
    first = None

    def line(cat: str, name: str, glyph: str, n: int | None) -> None:
        nonlocal first
        b = Gtk.ToggleButton(child=W.hbox(W.icon(glyph, 16), W.label(name, grow=True), W.label("" if n is None else str(n), "lr-num"), gap=11),
                             active=win.cat == cat, group=first)
        W.named(b, name)
        first = first or b
        b.connect("toggled", lambda w: w.get_active() and W.later(lambda: win.open_cat(cat)))
        groups.append(b)
    line("all", "Everything", "launcher", len(here))
    for c in M.CATEGORIES:
        line(c.id, c.title, c.icon, sum(1 for m in here if m.category == c.id))
    groups.append(W.vbox(css=["lr-bar"]))
    if not app.env_ready or app.env.desktop == "gnome" or "gnome" in app.env.desktops:
        line("@ext", "GNOME extensions", "puzzle", win.memory.get("extensions"))
    line("@flat", "Flatpak apps", "package", len(app.env.flatpaks) if app.env_ready and app.env.has_flatpak else None)

    title = f"{len(on)} of {len(here)} apps get this rice" if app.env_ready else "Looking for your apps…"
    body = W.vbox(W.h2(title), W.lead(f"These are your apps in {app.rice.name}. Click one to change it, or try another rice below and watch them all."), groups, gap=10)
    cat = next((c for c in M.CATEGORIES if c.id == win.cat), None)
    if cat is not None:
        def group() -> None:
            ids = [m.id for m in here if m.category == cat.id and app.module_on(m)]
            app.apply_targets(ids, cat.title) if ids else app.toast("Nothing here gets this rice.")
        body.append(W.Flow(W.button(f"Apply only {cat.title}", group)))
    body.append(W.Flow(W.button("Look for apps again", lambda: app.refresh_detection(full=True), "refresh")))
    if app.env_ready and not app.settings.get("only_installed"):
        ids = {m.id for m in here}
        gone = [m for m in M.all_modules() if m.id not in ids and (cat is None or m.category == cat.id)]
        near, far = [m for m in gone if app.relevant(m)], [m for m in gone if not app.relevant(m)]
        if near:
            body.append(W.h3("Not on this computer"))
            body.append(_links(win, near))
        if far:
            body.append(fold(win, "far", "For other desktops", lambda: _links(win, far), str(len(far))))
    return body


def _links(win, mods) -> Gtk.Widget:
    return W.Flow(*(W.link(m.name, lambda i=m.id: win.open_app(i), "", "quiet") for m in mods), gap=8, row_gap=2)
