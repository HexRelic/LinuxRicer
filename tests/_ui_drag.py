"""Handles dragged with a real pointer, for test_ui.py: the line between now and
new, and the ends of the day. A test that only calls the function behind a
handle doesn't see it when the handle runs away from the pointer."""

import _ui_drive as D  # first: a throw-away HOME, no desktop session

from gi.repository import Gdk, Graphene, Gtk

from linuxricer.engine import daynight
from linuxricer.ui.pages.settings import Arc

out = D.out
D.pretend(("kitty",))


def drag(ptr, win, still, x, y: float, by: int, seen: list):
    """Drags from the place ``x()`` on ``still`` in steps of 4 pixels, and notes where the handle is after each."""
    start = x()
    at = still.compute_point(win, Graphene.Point().init(start, y))[1]
    ox, oy = win.get_surface_transform()
    ptr.move(at.x + ox, at.y + oy)
    yield 0.2
    ptr.press(True)
    yield 0.1
    for i in range(1, by // 4 + 1):
        ptr.move(at.x + ox + 4 * i, at.y + oy)
        yield 0.03
        seen.append(round(x() - start))
    yield 0.4  # on a busy computer the last step comes later
    out.setdefault("at rest", []).append(round(x() - start))


def picture(win, widget) -> bytes:
    w, h = widget.get_width(), widget.get_height()
    snap = Gtk.Snapshot()
    widget.do_snapshot(snap)
    tex = win.get_renderer().render_texture(snap.to_node(), Graphene.Rect().init(0, 0, w, h))
    return Gdk.TextureDownloader.new(tex).download_bytes()[0].get_data()


def steps(app):
    yield lambda: app.env_ready and app.window and not app.snapshot_busy
    try:
        ptr = D.Pointer()
    except OSError:
        out["skip"] = "no libXtst"
        return
    win, m = app.window, app.window.monitor
    app.choose(app.library.find("Sea Aquarium").data)
    m.set_x(20)
    yield lambda: m.old._flat._strips and m.new._flat._strips
    yield 0.3
    yield lambda: m.old._flat._strips and m.new._flat._strips  # on a busy computer the wallpaper comes later, and both are painted once more

    # both desktops in strips look the same as painted in one go
    strips = m.old._flat._strips, m.new._flat._strips
    quick = picture(win, m)
    m.old._flat._strips, m.new._flat._strips = [], []
    whole = picture(win, m)
    m.old._flat._strips, m.new._flat._strips = strips
    out["strips"] = [len(strips[0]), sum(abs(a - b) > 6 for a, b in zip(quick, whole)) / len(whole)]

    line: list = []
    out["line"] = line
    yield from drag(ptr, win, m, lambda: m.screen[0] + m.screen[2] * m.x / 100, m.screen[1] + m.screen[3] / 2, 240, line)
    ptr.press(False)
    yield 0.1

    win.go("settings")
    yield 0.5
    arc = next(w for w in D.inside(win) if isinstance(w, Arc))
    sun: list = []
    out["sun"] = sun
    saved: list = []
    real, daynight.save = daynight.save, lambda st: (saved.append(st["light_at"]), real(st))
    yield from drag(ptr, win, arc, lambda: arc.x(arc.span[0]), Arc.GROUND, 80, sun)
    out["meanwhile"] = list(saved)
    ptr.press(False)
    yield 0.2
    out["saved"] = saved
    out["quarter"] = [arc.span[0] * 4 % 1, daynight.load()["light_at"]]


D.run(steps)
