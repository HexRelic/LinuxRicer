"""The counter in front of the monitor: the served bowl, every rice as a box, and what you can do with the one you picked."""

from __future__ import annotations

from typing import Any, Callable, Iterable

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gdk, Gsk, Gtk, Pango  # noqa: E402

from ..core.palette import Palette  # noqa: E402
from . import bowl, live  # noqa: E402
from . import pen as P  # noqa: E402
from . import walls as WL  # noqa: E402
from . import widgets as W  # noqa: E402
from .stage import animate  # noqa: E402

LIP = 88  # from the top of the shelf to the edge of the counter
HEIGHT = 152
EDGE = 7  # room around a box for its outline


class Tray(Gtk.Widget):
    """A rice as a flat box. ``on``: it is the one on the counter."""

    def __init__(self, app, rice: dict[str, Any], big: bool = False, tag: str = "") -> None:
        super().__init__(hexpand=big, accessible_role=Gtk.AccessibleRole.PRESENTATION, css_classes=["lr-tray"])
        self.rice, self.big, self.tag, self.on = rice, big, tag, False
        self.wall: Gdk.Texture | None = None
        src = WL.source(rice)
        if src is not None:
            self.wall = app.walls.get(src, WL.SMALL, self._ready)

    def _ready(self, tex) -> None:
        self.wall = tex
        self.queue_draw()

    def set_on(self, on: bool) -> None:
        if on != self.on:
            self.on = on
            self.queue_draw()

    def set_tag(self, tag: str) -> None:
        if tag != self.tag:
            self.tag = tag
            self.queue_draw()

    def do_measure(self, way, _f):
        if way == Gtk.Orientation.HORIZONTAL:
            return (170, 210, -1, -1) if self.big else (bowl.SMALL[0] + 2 * EDGE,) * 2 + (-1, -1)
        h = (bowl.BIG_H if self.big else bowl.SMALL[1]) + 2 * EDGE
        return h, h, -1, -1

    def do_snapshot(self, snapshot):
        pen, w, h = P.Pen(snapshot), self.get_width() - 2 * EDGE, self.get_height() - 2 * EDGE
        snapshot.translate(P.point(EDGE, EDGE))
        r = 4 + self.rice["style"]["radius"] * 0.55
        pen.soft(4, h * 0.5, w - 8, h * 0.5, r, 0.5, 5, 6)
        family = self.get_pango_context().get_font_description().get_family() or "sans-serif"
        bowl.box(pen, self.rice, self.wall, w, h, self.big, self.tag, family)
        button = self.get_ancestor(Gtk.Button)
        if button is not None and button.has_visible_focus():
            pen.line(-6, -6, w + 12, h + 12, 3, W.ink(self, "c_ink"), r + 6)
        elif self.on:
            pen.line(-6, -6, w + 12, h + 12, 3, W.ink(self, "c_accent"), r + 6)


class RiceBox(Gtk.Button):
    def __init__(self, app, key: Any, rice: dict[str, Any], on_pick: Callable[["RiceBox"], Any], big: bool = False, name: str = "", under: Gtk.Widget | None = None) -> None:
        super().__init__(css_classes=["lr-box", "big"] if big else ["lr-box"])
        self.key, self.rice = key, rice
        self.name = name or rice["name"]
        self.tray = Tray(app, rice, big)
        self.under = None if big else Gtk.Label(label=self.name, ellipsize=Pango.EllipsizeMode.END, max_width_chars=13, width_chars=13)
        self.set_child(W.vbox(self.tray, self.under, under, gap=0))
        self.set_tooltip_text(None if big else self.name)
        self.connect("clicked", lambda *_: on_pick(self))
        self.connect("state-flags-changed", lambda *_: self.tray.queue_draw())
        self.mark(False, False)

    def mark(self, on: bool, now: bool, now_words: str = "") -> None:
        """on: on the counter. now: on the desktop."""
        self.tray.set_on(on)
        self.tray.set_tag((now_words or ("On your desktop" if self.tray.big else "Now")) if now else "")
        (self.add_css_class if on else self.remove_css_class)("on")
        W.named(self, self.name + (", on the counter" if on else "") + (", on your desktop" if now else ""))


class Edges(Gtk.Widget):
    """Lets its child fade out at the left and right."""

    def __init__(self, child: Gtk.Widget, left: int = 26, right: int = 44) -> None:
        super().__init__(layout_manager=Gtk.BinLayout(), hexpand=True)
        self.left, self.right = left, right
        self.child = child
        child.set_parent(self)

    def do_snapshot(self, snapshot):
        w, h = self.get_width(), self.get_height()
        if w <= 0:
            return
        snapshot.push_mask(Gsk.MaskMode.ALPHA)
        P.Pen(snapshot).shade(0, 0, w, h, [(0, ("#000000", 0)), (self.left / w, "#000000"), (1 - self.right / w, "#000000"), (1, ("#000000", 0))])
        snapshot.pop()
        self.snapshot_child(self.child, snapshot)
        snapshot.pop()

    def do_dispose(self):
        if self.child.get_parent() is self:
            self.child.unparent()
        Gtk.Widget.do_dispose(self)


class Rail(Gtk.Widget):
    """All rices as one strip of colour, to travel along the counter."""

    def __init__(self, adj: Gtk.Adjustment, on_grab: Callable[[], Any]) -> None:
        super().__init__(hexpand=True, cursor=Gdk.Cursor.new_from_name("ew-resize"), accessible_role=Gtk.AccessibleRole.PRESENTATION)
        self.adj, self.groups = adj, []
        adj.connect("value-changed", lambda *_: self.queue_draw())
        adj.connect("changed", lambda *_: self.queue_draw())
        drag = Gtk.GestureDrag()
        drag.connect("drag-begin", lambda _g, x, _y: (on_grab(), self._to(x)))
        drag.connect("drag-update", lambda g, dx, _dy: self._to(g.get_start_point()[1] + dx))
        self.add_controller(drag)

    def show(self, groups: list[list[str]]) -> None:
        self.groups = groups
        self.queue_draw()

    def _to(self, x: float) -> None:
        a = self.adj
        a.set_value(x / max(1, self.get_width()) * (a.get_upper() - a.get_lower()) - a.get_page_size() / 2)

    def do_measure(self, way, _f):
        return (80, 80, -1, -1) if way == Gtk.Orientation.HORIZONTAL else (25, 25, -1, -1)

    def do_snapshot(self, snapshot):
        n, pen, w = sum(map(len, self.groups)), P.Pen(snapshot), self.get_width()
        if not n:
            return
        y, h, gap = 8, 9, 4
        each = (w - gap * (len(self.groups) - 1)) / n
        x, edge = 0.0, W.ink(self, "c_ink").copy()
        edge.alpha = 0.24
        for g in self.groups:
            gw = each * len(g)
            snapshot.push_rounded_clip(P.rounded(x, y, gw, h, h / 2))
            for i, c in enumerate(g):
                pen.fill(x + i * each, y, each + 1, h, c)
            snapshot.pop()
            pen.line(x - 1, y - 1, gw + 2, h + 2, 1, edge, h / 2 + 1)
            x += gw + gap
        a, full = self.adj, max(1.0, self.adj.get_upper() - self.adj.get_lower())
        if a.get_page_size() < full:
            bw = max(18.0, a.get_page_size() / full * w)
            pen.line(min(w - bw, a.get_value() / full * w), y - 4, bw, h + 8, 2, W.ink(self, "c_ink"), 9)


class Bowl(Gtk.Widget):
    """The rice you are working on, served."""

    def __init__(self, width: int, steam: bool = True) -> None:
        super().__init__(can_target=False, accessible_role=Gtk.AccessibleRole.PRESENTATION, valign=Gtk.Align.CENTER)
        self.w, self.steam = width, steam
        self.palette = Palette()
        self._flat = P.Flat(self, 60)
        if steam:
            live.HEART.watch(self)

    def set_palette(self, p: Palette) -> None:
        self.palette = p.copy()
        self.queue_draw()

    def do_measure(self, way, _f):
        n = self.w if way == Gtk.Orientation.HORIZONTAL else round(self.w * bowl.H / bowl.W) + (round(self.w * 0.24) if self.steam else 0)
        return n, n, -1, -1

    def do_snapshot(self, snapshot):
        pen, k = P.Pen(snapshot), self.w / bowl.W
        y = self.get_height() - bowl.H * k
        accent = W.ink(self, "c_accent")
        tip = P.C.from_rgbf(accent.red, accent.green, accent.blue) if self.steam else ""

        def still(p: P.Pen) -> None:
            if self.steam:
                p.drop(self.w * 0.3, y + bowl.H * k - 3, self.w * 0.4, 0.5, 0, ("#000000", 0.5), 0, 5, 3)
            bowl.draw(p, self.palette, 0, y, self.w, tip)
        room = 8  # the shadow reaches a little further down
        self._flat.draw(snapshot, (str(self.palette.to_dict()), tip), self.w + 20, self.get_height() + room, still)
        if self.steam:
            ink = W.ink(self, "c_ink")
            bowl.steam(pen, 0, y, self.w, P.C.from_rgbf(ink.red, ink.green, ink.blue), live.HEART.n * live.BEAT / 1000)


class Shelf(Gtk.Overlay):
    """The row of boxes on the edge of the counter."""

    def __init__(self, app) -> None:
        super().__init__(css_classes=["lr-shelf"], height_request=HEIGHT)
        self.app = app
        self.boxes: list[RiceBox] = []
        self.row = Gtk.Box(valign=Gtk.Align.START)
        self.scroller = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.EXTERNAL, vscrollbar_policy=Gtk.PolicyType.NEVER, child=self.row, hexpand=True, valign=Gtk.Align.START)
        self.adj = self.scroller.get_hadjustment()
        self._anim = None
        self._on: Any = None  # the box that is marked
        self._aim: tuple[RiceBox, bool] | None = None  # a box that has to come into sight, as soon as it has a place
        self._ticks = 0
        self.row.connect("map", lambda *_: self._bring())
        wheel = Gtk.EventControllerScroll(flags=Gtk.EventControllerScrollFlags.BOTH_AXES)
        wheel.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        wheel.connect("scroll", self._wheel)
        self.scroller.add_controller(wheel)
        self.set_child(W.Art(self._counter, 0, HEIGHT, can_target=False))
        self.edges = Edges(self.scroller)
        self.edges.set_valign(Gtk.Align.START)
        self.edges.set_margin_top(0)
        self.add_overlay(self.edges)
        self.bowl = Bowl(124)
        self.bowl.set_halign(Gtk.Align.START)
        self.bowl.set_valign(Gtk.Align.START)
        self.add_overlay(self.bowl)
        self.rail = Rail(self.adj, self._halt)
        self.rail.set_valign(Gtk.Align.END)
        self.rail.set_margin_bottom(1)
        self.rail.set_margin_end(40)
        self.add_overlay(self.rail)
        self.nudges = []
        for side, css, tip, step in ((Gtk.Align.START, "lr-flip", "Scroll back", -520), (Gtk.Align.END, "lr-ahead", "Scroll on", 520)):
            b = W.round_button("go-next", tip, lambda s=step: self.glide(self.adj.get_value() + s), "lr-nudge", css)
            b.set_halign(side)
            b.set_valign(Gtk.Align.START)
            b.set_margin_top(30)
            b.set_margin_end(10)
            self.add_overlay(b)
            self.nudges.append(b)
        self.set_bowl(True, 124)

    def set_bowl(self, on: bool, width: int) -> None:
        self.bowl.set_visible(on)
        self.bowl.w = width
        room = width + 34 if on else 0
        self.bowl.set_margin_start(24 if width > 100 else 14)
        self.bowl.set_margin_top(max(0, LIP + 2 - round(width * bowl.H / bowl.W) - round(width * 0.24)))
        self.edges.set_margin_start(room)
        self.rail.set_margin_start(room + 26)
        self.nudges[0].set_margin_start(room + 4)
        self.bowl.queue_resize()

    def _counter(self, pen: P.Pen, w: float, h: float) -> None:
        lip, face = W.ink(self, "c_lip"), W.ink(self, "c_face")
        pen.fill(0, LIP, w, h - LIP, face)
        half = lip.copy()
        half.alpha *= 0.45
        pen.fill(0, LIP, w, h - LIP, half)
        pen.fill(0, LIP, w, 4, lip)

    def _wheel(self, c, dx, dy) -> bool:
        step = dx or dy
        if c.get_unit() == Gdk.ScrollUnit.WHEEL:
            step *= 60
        self._halt()
        self.adj.set_value(self.adj.get_value() + step)
        return True

    # ------------------------------------------------------------------ boxes
    def fill(self, groups: Iterable[tuple[str, list[RiceBox]]], strips: list[list[str]], centred: bool = False) -> None:
        """groups: (sign, boxes); strips: the colours of the rail."""
        W.clear(self.row)
        self.boxes = []
        for sign, boxes in groups:
            if sign:
                s = W.label(sign, "lr-sign")
                s.set_valign(Gtk.Align.START)
                s.set_yalign(1.0)
                s.set_size_request(-1, 58)
                self.row.append(s)
            for b in boxes:
                self.row.append(b)
                self.boxes.append(b)
        self.row.set_margin_start(26)
        self.row.set_margin_end(44)
        self.row.set_halign(Gtk.Align.CENTER if centred else Gtk.Align.FILL)
        self.rail.set_visible(bool(strips))
        self.rail.show(strips)

    def mark(self, on: Any, now: Any = None, jump: bool = False) -> None:
        for b in self.boxes:
            b.mark(b.key == on, now is not None and b.key == now)
        if on == self._on and not jump:
            return  # painted once more, for a font that arrived or a colour: the row stays where you scrolled it
        self._on = on
        chosen = next((b for b in self.boxes if b.key == on), None)
        self._aim = (chosen, jump) if chosen is not None else None
        self._bring()

    def _bring(self) -> None:
        """Bring the box into sight. One that was just made has no place yet: that comes a frame later."""
        if self._aim is None or self._ticks or not self.row.get_mapped():
            return

        def look(*_a) -> bool:
            if self._aim is not None and self.row.get_mapped():
                b, jump = self._aim
                here = b.get_parent() is self.row
                if here and b.get_width() <= 0:
                    return True
                self._aim = None
                if here:
                    self._show(b, jump)
            self._ticks = 0
            return False
        self._ticks = self.row.add_tick_callback(look)

    def _halt(self) -> None:
        """Your hand is on the row: it goes nowhere else by itself."""
        self._aim = None
        if self._anim is not None:
            self._anim.pause()
            self._anim = None

    def _show(self, b: RiceBox, jump: bool) -> None:
        ok, r = b.compute_bounds(self.row)
        if not ok:
            return
        page, x = self.adj.get_page_size(), r.get_x() + 26
        if jump or not (self.adj.get_value() + 40 < x < self.adj.get_value() + page - 170):
            goal = x + r.get_width() / 2 - page / 2
            if jump or abs(goal - self.adj.get_value()) > 1500:
                self._halt()
                self.adj.set_value(goal)
            else:
                self.glide(goal)

    def glide(self, to: float) -> None:
        to = max(self.adj.get_lower(), min(self.adj.get_upper() - self.adj.get_page_size(), to))
        if self._anim is not None:
            self._anim.pause()
        self._anim = animate(self, self.adj.get_value(), to, 380, self.adj.set_value)


class Face(Gtk.Box):
    """The front of the counter: the name of the rice, a line about it, and the actions."""

    def __init__(self, on_rename: Callable[[], Any]) -> None:
        super().__init__(spacing=20, css_classes=["lr-face"])
        self.title = W.label("", "lr-h1", ellipsize=True)
        self.pencil = W.round_button("edit", "Rename this rice", on_rename, "lr-quiet")
        self.sub = W.label("", "lr-lead", wrap=True, lines=2, ellipsize=True)
        self.words = W.vbox(W.hbox(self.title, self.pencil, gap=4), self.sub, hexpand=True, valign=Gtk.Align.CENTER)
        self.append(self.words)
        self.actions = Gtk.Box(spacing=10, valign=Gtk.Align.CENTER)
        self.append(self.actions)
        self._sig: Any = None

    def stack(self, on: bool) -> None:
        """In a very narrow window the buttons are under the words."""
        self.set_orientation(Gtk.Orientation.VERTICAL if on else Gtk.Orientation.HORIZONTAL)
        self.set_spacing(8 if on else 20)
        self.actions.set_homogeneous(on)

    def show(self, title: str, sub: str, rename: bool, actions: list[Gtk.Widget], sig: Any = None) -> None:
        """``sig``: the buttons are only made again when this changes."""
        self.title.set_text(title)
        self.title.set_tooltip_text(title)
        self.sub.set_text(sub)
        self.sub.set_visible(bool(sub))
        self.pencil.set_visible(rename)
        if sig is None or sig != self._sig:
            self._sig = sig
            W.clear(self.actions)
            for a in actions:
                self.actions.append(a)
