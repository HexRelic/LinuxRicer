"""The monitor on the desk: your desktop in the rice you are working on, next to the one you have now."""

from __future__ import annotations

import math
from typing import Any, Callable

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, GLib, Gsk, Gtk  # noqa: E402

from ..core import color as C  # noqa: E402
from ..core.state import Rice  # noqa: E402
from . import live  # noqa: E402
from . import pen as P  # noqa: E402
from . import walls as WL  # noqa: E402
from . import widgets as W  # noqa: E402
from .scene import HEIGHT, WIDTH, Desktop  # noqa: E402
from .skin import Skin, pointer  # noqa: E402

HOT = (("wallpaper", "wallpaper"), ("bar", "top bar"), ("dock", "dock"), ("terminal", "terminal"), ("editor", "editor"), ("icons", "files and icons"))
BEZEL = 9


def animate(widget: Gtk.Widget, start: float, end: float, ms: int, step: Callable[[float], Any], done: Callable[[], Any] | None = None,
            easing=Adw.Easing.EASE_IN_OUT_CUBIC) -> Adw.TimedAnimation:
    """Runs step(value). When movement is off, GTK goes to the end at once."""
    a = Adw.TimedAnimation.new(widget, start, end, ms, Adw.CallbackAnimationTarget.new(step))
    a.set_easing(easing)
    if done:
        a.connect("done", lambda *_: done())
    a.play()
    return a


class View:
    """A rice as a desktop, with its wallpaper as soon as that is painted."""

    def __init__(self, app, owner: Gtk.Widget, on_wall: Callable[[Gdk.Texture], Any] | None = None, sharp: bool = True) -> None:
        self.app, self.owner, self.on_wall, self.sharp = app, owner, on_wall, sharp
        self.skin: Skin | None = None
        self.desk: Desktop | None = None
        self._src: tuple | None = None
        self._key = ""
        self._sharpen = 0
        self._flat, self._n = P.Flat(owner), 0  # n counts what was shown: a new desktop or wallpaper is a new picture
        self._wall_at, self._walls = P.Flat(owner, 0), 0  # the wallpaper at the size it is shown, so that it is scaled only once

    def show(self, rice: Rice) -> None:
        skin = Skin(rice, self.app)
        key = skin.key
        if key == self._key:
            return
        if self.skin is not None:
            skin.wall = self.skin.wall
        self._key, self.skin, self.desk = key, skin, Desktop(skin)
        self._n += 1
        src = WL.source(rice.to_dict())
        if src != self._src:
            self._src = src
            self._load(src)
        self.owner.queue_draw()

    def again(self) -> None:
        """Themes or apps changed: draw the same rice once more."""
        self._key = ""
        if self.skin is not None:
            self.show(self.skin.rice)

    def _load(self, src) -> None:
        if self._sharpen:
            GLib.source_remove(self._sharpen)
            self._sharpen = 0
        have = self.app.walls.ready(src, WL.BIG)
        if have is not None:
            return self._wall(src, have)
        if src is None:
            return self._wall(src, None)
        tex = self.app.walls.get(src, WL.MIDDLE, lambda t: self._wall(src, t))
        if tex is not None:
            self._wall(src, tex)
        if self.sharp:  # once the colours stop moving
            self._sharpen = GLib.timeout_add(350, self._finer, src)

    def _finer(self, src) -> bool:
        self._sharpen = 0
        tex = self.app.walls.get(src, WL.BIG, lambda t: t is not None and self._wall(src, t))
        if tex is not None:
            self._wall(src, tex)
        return False

    def _wall(self, src, tex) -> None:
        if src != self._src or self.skin is None:
            return
        self.skin.wall = tex
        self._n += 1
        self._walls += 1
        self.owner.queue_draw()
        if self.on_wall and tex is not None:
            self.on_wall(tex)

    def _still(self, w: float, h: float, wins: bool) -> tuple[Any, float, float, Callable[[P.Pen], None]]:
        """The desktop without what moves on it, for Flat."""
        skin, desk = self.skin, self.desk
        fit = skin.rice.modules.get("wallpaper", {}).get("mode", "zoom")

        def wall(p: P.Pen) -> None:
            p.fill(0, 0, w, h, skin.p.bg)
            p.picture(skin.wall, 0, 0, w, h, fit=fit)

        def still(p: P.Pen) -> None:
            self._wall_at.draw(p.s, (self._walls, fit, skin.p.bg if fit in ("scaled", "centered") or skin.wall is None else ""), w, h, wall)
            p.s.scale(w / WIDTH, h / HEIGHT)
            p.s.append_node(desk.base.node)
            if wins:
                p.s.append_node(desk.wins.node)
        return (self._n, wins), w, h, still

    def ready(self, w: float, h: float) -> None:
        """Paint it now, so that it is there at once when it is needed."""
        if self.desk is not None:
            self._flat.ready(*self._still(w, h, True))

    def beside(self, new: "View", pen: P.Pen, w: float, h: float, cut: float) -> None:
        """This desktop left of ``cut`` and the new one right of it."""
        self.ready(w, h)
        new.ready(w, h)
        self._flat.beside(new._flat, pen.s, cut, w, h)
        pen.s.save()
        pen.s.scale(w / WIDTH, h / HEIGHT)
        at = cut * WIDTH / w
        for view, a, b in ((self, 0, at), (new, at, WIDTH)):
            if view.desk is not None and b > a:
                live.paint(pen, view.desk.base.live + view.desk.wins.live + view.desk.over, a, b)
        pen.s.restore()

    def paint(self, pen: P.Pen, w: float, h: float, aside: float = 0) -> None:
        """``aside``: 0 with all windows, 1 with none, so that the wallpaper can be seen."""
        if self.skin is None or self.desk is None:
            return
        desk, s, wins = self.desk, pen.s, aside == 0
        self._flat.draw(s, *self._still(w, h, wins))
        s.save()
        s.scale(w / WIDTH, h / HEIGHT)
        live.paint(pen, desk.base.live)
        if wins:
            live.paint(pen, desk.wins.live)
        elif aside < 1:  # on their way out, or back in
            s.push_opacity(1 - aside)
            s.translate(P.point(WIDTH / 2, HEIGHT * 1.02))
            s.scale(1 - 0.88 * aside, 1 - 0.88 * aside)
            s.translate(P.point(-WIDTH / 2, -HEIGHT * 1.02))
            s.append_node(desk.wins.node)
            s.pop()
            s.restore()
            s.save()
            s.scale(w / WIDTH, h / HEIGHT)
        live.paint(pen, desk.over)
        s.restore()


class Mini(Gtk.Widget):
    """A small desktop, for the side panel."""

    def __init__(self, app, name: str = "Preview of the desktop") -> None:
        super().__init__(hexpand=True, accessible_role=Gtk.AccessibleRole.IMG)
        W.named(self, name)
        self.view = View(app, self, sharp=False)
        live.HEART.watch(self)

    def show(self, rice: Rice) -> None:
        self.view.show(rice)

    def do_get_request_mode(self):
        return Gtk.SizeRequestMode.HEIGHT_FOR_WIDTH

    def do_measure(self, way, for_size):
        if way == Gtk.Orientation.HORIZONTAL:
            return 120, 320, -1, -1
        h = round((for_size if for_size > 0 else 320) / 1.6)
        return h, h, -1, -1

    def do_snapshot(self, snapshot):
        w, h = self.get_width(), self.get_height()
        pen = P.Pen(snapshot)
        snapshot.push_rounded_clip(P.rounded(0, 0, w, h, 10))
        self.view.paint(pen, w, h)
        snapshot.pop()
        pen.line(0, 0, w, h, 1, W.ink(self, "c_line"), 10)


class Split(Gtk.Widget):
    """The handle on the line between now and new."""

    def __init__(self, monitor: "Monitor") -> None:
        super().__init__(focusable=True, accessible_role=Gtk.AccessibleRole.SLIDER, cursor=Gdk.Cursor.new_from_name("ew-resize"))
        self.monitor = monitor
        W.named(self, "Compare now and new")
        W.slide(self, monitor, lambda: setattr(self, "_from", monitor.x),
                lambda dx: monitor.set_x(self._from + dx / max(1, monitor.screen[2]) * 100))
        keys = Gtk.EventControllerKey()
        keys.connect("key-pressed", self._key)
        self.add_controller(keys)

    def _key(self, _c, key, _code, _mods) -> bool:
        step = {Gdk.KEY_Left: -4, Gdk.KEY_Right: 4, Gdk.KEY_Home: -100, Gdk.KEY_End: 100}.get(key)
        if step is None:
            return False
        self.monitor.set_x(self.monitor.x + step)
        return True

    def do_measure(self, way, _f):
        return (40, 40, -1, -1) if way == Gtk.Orientation.HORIZONTAL else (40, 40, -1, -1)

    def do_snapshot(self, snapshot):
        pen, w, h = P.Pen(snapshot), self.get_width(), self.get_height()
        c, ink = W.ink(self, "c_accent"), W.ink(self, "c_on")
        pen.fill(w / 2 - 1.5, 0, 3, h, c)
        pen.fill(w / 2 - 18, h / 2 - 18, 36, 36, c, 18)
        for side in (-1, 1):
            pen.shape(P.polygon([(w / 2 + side * 5, h / 2 - 6), (w / 2 + side * 11, h / 2), (w / 2 + side * 5, h / 2 + 6)]), ink)
        if self.has_visible_focus():
            pen.line(w / 2 - 22, h / 2 - 22, 44, 44, 2, W.ink(self, "c_ink"), 22)


class Monitor(Gtk.Widget):
    """``floor``: how much of the bottom belongs to the counter in front of it."""

    def __init__(self, app, on_part: Callable[[str], Any], on_wall: Callable[[Gdk.Texture], Any]) -> None:
        super().__init__(hexpand=True, vexpand=True, overflow=Gtk.Overflow.HIDDEN)
        self.app, self.floor = app, 162
        self.new, self.old = View(app, self, on_wall), View(app, self)
        self.x, self.aside, self.busy, self.touchable = 0.0, 0.0, False, True
        self.screen = (0.0, 0.0, 1.0, 1.0)
        self._anims: dict[str, Adw.TimedAnimation] = {}
        self._case: tuple[Any, Gsk.RenderNode | None] = (None, None)
        self.hot: dict[str, Gtk.Button] = {}
        for part, name in HOT:
            b = Gtk.Button(css_classes=["flat"], opacity=0, tooltip_text=None)
            W.named(b, f"Change {name}")
            b.name = name
            b.connect("clicked", lambda _b, p=part: on_part(p))
            b.connect("state-flags-changed", lambda *_: self.queue_draw())
            b.set_parent(self)
            self.hot[part] = b
        self.split = Split(self)
        self.split.set_parent(self)
        self.split.set_child_visible(False)
        live.HEART.watch(self)

    # ------------------------------------------------------------- what it shows
    def show(self, rice: Rice, now: Rice | None) -> None:
        self.new.show(rice)
        if now is not None:
            self.old.show(now)
        theme = self.new.skin.cursor() if self.new.skin else ""
        self.set_cursor(pointer(theme) if theme else None)
        self.queue_allocate()

    def set_x(self, x: float) -> None:
        """Left of the line: the desktop you have now. 0: only the new one."""
        self.x = max(0.0, min(100.0, x)) if self.old.skin is not None else 0.0
        self.split.update_property([Gtk.AccessibleProperty.VALUE_NOW], [self.x])
        self.queue_allocate()
        self.queue_draw()

    def sweep(self, to: float, ms: int = 420, done: Callable[[], Any] | None = None) -> None:
        self._run("x", self.x, to, ms, self.set_x, done)

    def step_aside(self, on: bool) -> None:
        if (self._anims.get("aside_to") or 0) != (goal := float(on)):
            self._anims["aside_to"] = goal  # type: ignore[assignment]

            def step(v):
                self.aside = v
                self.queue_allocate()
                self.queue_draw()
            self._run("aside", self.aside, goal, 300, step)

    def _run(self, name, start, end, ms, step, done=None) -> None:
        old = self._anims.get(name)
        if old is not None:
            old.pause()
        self._anims[name] = animate(self, start, end, ms, step, done)

    # ------------------------------------------------------------------ layout
    def do_measure(self, way, _f):
        return (240, 640, -1, -1) if way == Gtk.Orientation.HORIZONTAL else (150 + self.floor, 560, -1, -1)

    def do_size_allocate(self, w, h, _b):
        mw = max(160.0, min(w - 56, (h - self.floor - 22) * 1.6))
        mh = mw / 1.6
        x, y = (w - mw) / 2, h - self.floor - mh
        self.screen = tuple(map(round, (x + BEZEL, y + BEZEL, mw - 2 * BEZEL, mh - 2 * BEZEL)))  # on whole pixels it is sharp, and quick to paint
        sx, sy, sw, sh = self.screen
        places = {"wallpaper": (0, 0, WIDTH, HEIGHT), **(self.new.desk.hot if self.new.desk else {})}
        for part, b in self.hot.items():
            seen = part in places and self.touchable and self.x == 0 and not self.busy and (self.aside == 0 or part in ("wallpaper", "bar", "dock"))
            b.set_child_visible(seen)
            if not seen:
                continue
            px, py, pw, ph = places[part]
            least_w, least_h = b.measure(Gtk.Orientation.HORIZONTAL, -1)[0], b.measure(Gtk.Orientation.VERTICAL, -1)[0]
            _put(b, sx + px * sw / WIDTH, sy + py * sh / HEIGHT, max(least_w, pw * sw / WIDTH), max(least_h, ph * sh / HEIGHT))
        on = self.x > 0 and not self.busy
        self.split.set_child_visible(on)
        if on:
            _put(self.split, sx + sw * self.x / 100 - 20, sy, 40, sh)

    # ------------------------------------------------------------------ drawing
    def do_snapshot(self, snapshot):
        pen, (sx, sy, sw, sh) = P.Pen(snapshot), self.screen
        bezel, ink = W.ink(self, "c_bezel"), W.ink(self, "c_ink")
        key = (self.screen, self.floor, bezel.to_string(), ink.to_string())
        if key != self._case[0]:
            snap = Gtk.Snapshot()
            self._draw_case(P.Pen(snap), bezel, ink)
            self._case = key, snap.to_node()
        snapshot.append_node(self._case[1])
        # the screen: the new look, and the one from now on the left of the line
        cut = sw * self.x / 100
        snapshot.push_rounded_clip(P.rounded(sx, sy, sw, sh, 8))
        snapshot.save()
        snapshot.translate(P.point(sx, sy))
        if self.x > 0:
            self.old.beside(self.new, pen, sw, sh, cut)
        else:
            self.new.paint(pen, sw, sh, self.aside)
            self.old.ready(sw, sh)
        snapshot.restore()
        snapshot.pop()
        if self.x > 0 and not self.busy:
            self._tag(pen, "Now", sx + 12, sy + sh - 38, 0)
            self._tag(pen, "New", sx + sw - 12, sy + sh - 38, 1)
        elif self.busy and self.x > 0:
            pen.fill(sx + cut - 1.5, sy, 3, sh, W.ink(self, "c_accent"))
        for part, b in self.hot.items():
            if b.get_child_visible() and (b.get_state_flags() & (Gtk.StateFlags.PRELIGHT | Gtk.StateFlags.FOCUS_VISIBLE)):
                self._hot(pen, part, b)
        for b in self.hot.values():
            self.snapshot_child(b, snapshot)
        self.snapshot_child(self.split, snapshot)

    def _draw_case(self, pen: P.Pen, bezel: Gdk.RGBA, ink: Gdk.RGBA) -> None:
        """The monitor without its picture."""
        sx, sy, sw, sh = self.screen
        x, y, w, h = sx - BEZEL, sy - BEZEL, sw + 2 * BEZEL, sh + 2 * BEZEL
        # the neck, down to the counter
        nw, nh, cx = w * 0.15, self.floor - 60, x + w / 2
        neck = P.polygon([(cx - nw * 0.34, y + h - 2), (cx + nw * 0.34, y + h - 2), (cx + nw / 2, y + h + nh), (cx - nw / 2, y + h + nh)])
        pen.s.push_fill(neck, Gsk.FillRule.WINDING)
        dark, light = _blend(bezel, "#000000", 0.14), _blend(bezel, P.C.from_rgbf(ink.red, ink.green, ink.blue), 0.16)
        pen.shade(cx - nw / 2, y + h - 2, nw, nh + 2, [(0, dark), (0.4, light), (1, bezel)])
        pen.s.pop()
        pen.drop(x, y, w, h, 16, ("#000000", 0.5), 22, 44, -16)
        edge = ink.copy()
        edge.alpha = 0.14
        pen.fill(x - 1, y - 1, w + 2, h + 2, edge, 17)
        pen.fill(x, y, w, h, bezel, 16)

    def _words(self, text: str) -> tuple:
        fd = self.get_pango_context().get_font_description()
        return P.layout(text, fd.get_family() or "sans-serif", 13.5, 500)

    def _tag(self, pen, text, x, y, side) -> None:
        lay, w, h = self._words(text)
        x -= side * (w + 24)
        pen.fill(x, y, w + 24, 26, W.ink(self, "c_panel"), 13)
        pen.text(lay, x + 12, y + (26 - h) / 2, W.ink(self, "c_ink"))

    def _hot(self, pen, part, b) -> None:
        ok, r = b.compute_bounds(self)
        if not ok:
            return
        x, y, w, h = r.get_x(), r.get_y(), r.get_width(), r.get_height()
        c, whole = W.ink(self, "c_accent"), part == "wallpaper"
        d = -4 if whole else 4
        pen.line(x - d, y - d, w + 2 * d, h + 2 * d, 2, c, 9)
        lay, tw, th = self._words(f"Change {b.name}")
        tx = x + w * 0.17 - tw / 2 if whole else x + w / 2 - tw / 2
        ty = y + h * 0.92 - 28 if whole else y + h / 2 - 14
        tx = max(self.screen[0] + 18, min(self.screen[0] + self.screen[2] - tw - 18, tx))
        pen.fill(tx - 13, ty, tw + 26, 28, c, 14)
        pen.text(lay, tx, ty + (28 - th) / 2, W.ink(self, "c_on"))

    def do_dispose(self):
        for b in (*self.hot.values(), self.split):
            if b.get_parent() is self:
                b.unparent()
        Gtk.Widget.do_dispose(self)


def _blend(c: Gdk.RGBA, to: str, t: float) -> str:
    return C.mix(C.from_rgbf(c.red, c.green, c.blue), to, t)


def _put(w: Gtk.Widget, x: float, y: float, width: float, height: float) -> None:
    r = Gdk.Rectangle()
    r.x, r.y, r.width, r.height = round(x), round(y), max(0, round(width)), max(0, round(height))
    w.size_allocate(r, -1)


class Glow(Gtk.Widget):
    """The wall of the room, in the light of the wallpaper."""

    def __init__(self) -> None:
        super().__init__(can_target=False, accessible_role=Gtk.AccessibleRole.PRESENTATION)
        self.tex: Gdk.Texture | None = None
        self.strength, self._id = 0.62, 0

    def set_wall(self, tex: Gdk.Texture) -> None:
        """Soon: while a colour is being dragged there is a new wallpaper many times a second."""
        if self._id:
            GLib.source_remove(self._id)

        def go() -> bool:
            self._id = 0
            self.tex = WL.glow(tex)
            self.queue_draw()
            return False
        self._id = GLib.timeout_add(180 if self.tex is not None else 1, go)

    def set_strength(self, v: float) -> None:
        if v != self.strength:
            self.strength = v
            self.queue_draw()

    def do_snapshot(self, snapshot):
        if self.tex is None:
            return
        w, h = self.get_width(), self.get_height()
        snapshot.push_opacity(self.strength)
        snapshot.push_clip(P.rect(0, 0, w, h))
        snapshot.append_texture(self.tex, P.rect(-w * 0.08, -h * 0.12, w * 1.16, h * 1.3))
        snapshot.pop()
        snapshot.pop()


class Pour(Gtk.Widget):
    """The new look pours out of the box you picked: the window as it was stays on top, with a growing hole in it."""

    def __init__(self) -> None:
        super().__init__(can_target=False, accessible_role=Gtk.AccessibleRole.PRESENTATION)
        self.was: Gdk.Paintable | None = None
        self.at, self.k = (0.0, 0.0), 1.0
        self._anim: Adw.TimedAnimation | None = None

    def over(self, window: Gtk.Widget, source: Gtk.Widget | None, change: Callable[[], Any]) -> None:
        if not live.moving() or not window.get_mapped() or window.get_width() < 2:
            change()
            return
        if self._anim is not None:
            self._anim.skip()
        self.was = Gtk.WidgetPaintable.new(window).get_current_image()
        w, h = window.get_width(), window.get_height()
        self.at = (w / 2, h * 0.9)
        if source is not None and source.get_mapped():
            ok, r = source.compute_bounds(window)
            if ok:
                self.at = (r.get_x() + r.get_width() / 2, r.get_y() + r.get_height() * 0.35)
        self.k = 0.0
        self.queue_draw()
        change()
        self._anim = animate(self, 0, 1, 620, self._step, self._end)

    def _step(self, v: float) -> None:
        self.k = v
        self.queue_draw()

    def _end(self) -> None:
        self.was, self._anim = None, None
        self.queue_draw()

    def do_snapshot(self, snapshot):
        if self.was is None:
            return
        w, h, (x, y) = self.get_width(), self.get_height(), self.at
        r = self.k * math.hypot(max(x, w - x), max(y, h - y))
        snapshot.push_mask(Gsk.MaskMode.INVERTED_ALPHA)
        if r > 0:
            snapshot.push_rounded_clip(P.rounded(x - r, y - r, 2 * r, 2 * r, r))
            snapshot.append_color(P.rgba("#ffffff"), P.rect(x - r, y - r, 2 * r, 2 * r))
            snapshot.pop()
        snapshot.pop()
        self.was.snapshot(snapshot, w, h)
        snapshot.pop()
