"""The things that move by themselves: music bars, a clock, typed commands, load graphs.

One heartbeat drives them all. It only beats while a widget with something
live in it is on screen, in a window you are using, and not at all when movement
is off. Without a graphics card every frame is painted by the processor, so
there it beats a third as often.
"""

from __future__ import annotations

import math
import random
import weakref
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk  # noqa: E402

from . import scene  # noqa: E402
from .pen import Live, Pen, layout, rect, rgba  # noqa: E402

COMMANDS = ("nvim rice.py", "git status", "btop", "make serve")
BEAT = 80  # milliseconds
EVERY = 1 if any(Path("/dev/dri").glob("renderD*")) else 3  # beats at once
ROOM = 8  # a caret or a wide clock can reach a little out of its place


class Heart:
    def __init__(self) -> None:
        self.n = 0
        self.typed, self._cmd, self._hold = "", 0, 0
        self.load = [0.35 + 0.2 * math.sin(i / 5) for i in range(60)]
        self._rnd = random.Random(7)
        self._widgets: weakref.WeakSet[Gtk.Widget] = weakref.WeakSet()
        self._id = 0
        self._minute = ""

    def watch(self, widget: Gtk.Widget) -> None:
        """Redraw this widget on every beat, for as long as it can be seen."""
        self._widgets.add(widget)
        widget.connect("map", lambda *_: self._start())
        if widget.get_mapped():
            self._start()

    def _start(self) -> None:
        if not self._id:
            self._id = GLib.timeout_add(BEAT * EVERY, self._beat)

    def _beat(self) -> bool:
        seen = [w for w in self._widgets if w.get_mapped()]
        if seen and all(isinstance(r := w.get_root(), Gtk.Window) and r.is_suspended() for w in seen):
            return True  # the window is minimised or covered: nobody would see it
        if not seen:
            self._id = 0
            return False
        if moving() and any(isinstance(r := w.get_root(), Gtk.Window) and r.is_active() for w in seen):
            for _ in range(EVERY):
                self._step()
        elif (now := scene.clock()) == self._minute:
            return True
        else:
            self._minute = now  # nothing moves, but the clock still tells the time
        for w in seen:
            w.queue_draw()
        return True

    def _step(self) -> None:
        self.n += 1
        if self.n % 2 == 0:
            cmd = COMMANDS[self._cmd]
            if self._hold:
                self._hold -= 1
            elif len(self.typed) < len(cmd):
                self.typed = cmd[:len(self.typed) + 1]
                self._hold = 22 if self.typed == cmd else 0
            else:
                self.typed, self._cmd, self._hold = "", (self._cmd + 1) % len(COMMANDS), 5
        if self.n % 5 == 0:
            self.load = self.load[1:] + [max(0.08, min(0.95, self.load[-1] + (self._rnd.random() - 0.5) * 0.26))]


HEART = Heart()


def moving() -> bool:
    gs = Gtk.Settings.get_default()
    return gs is None or gs.props.gtk_enable_animations


def paint(pen: Pen, places: list[Live], left: float = -math.inf, right: float = math.inf) -> None:
    """``left`` and ``right``: draw only what is between them."""
    for p in places:
        if p.x >= right or p.x + p.pw + ROOM <= left:
            continue
        cut = p.x < left or p.x + p.pw + ROOM > right
        if cut:  # each on its own, so that GTK sees how little has changed
            a, b = max(left, p.x - ROOM), min(right, p.x + p.pw + ROOM)
            pen.s.push_clip(rect(a, p.y - ROOM, b - a, p.ph + 2 * ROOM))
        _DRAW[p.kind](pen, p, HEART)
        if cut:
            pen.s.pop()


# ----------------------------------------------------------------- one each
_FLAKES = [(random.Random(i).random(), random.Random(i + 99).random(), 0.6 + random.Random(i + 7).random() * 1.6) for i in range(70)]


def _snow(pen: Pen, p: Live, h: Heart) -> None:
    """Snow as in data/effects, in small: it falls, and a little of it lies at the bottom."""
    t, k = h.n * BEAT / 1000, p.pw / 1000
    for i, (fx, fy, size) in enumerate(_FLAKES):
        r = size * max(1.0, 1.7 * k)
        y = (fy * p.ph + t * p.ph * (0.04 + size * 0.03)) % (p.ph + 8)
        x = (fx * p.pw + math.sin(t * 0.8 + i) * p.pw * 0.008 + t * p.pw * 0.006) % p.pw
        pen.fill(p.x + x, p.y + min(y, p.ph - r * 2), r * 2, r * 2, ("#ffffff", 0.55 + size * 0.18), r)
    if p.args.get("ground", True):
        for i in range(24):
            w = p.pw / 24
            top = p.ph * (0.008 + 0.007 * abs(math.sin(i * 1.7)))
            pen.fill(p.x + i * w - w * 0.3, p.y + p.ph - top, w * 1.6, top * 2.2, ("#eef5ff", 0.96), top)


def _sparks(pen: Pen, p: Live, h: Heart) -> None:
    """Three shells, one after the other: up, open, out."""
    t, small = h.n * BEAT / 1000, min(p.pw, p.ph)
    for i, c in enumerate(p.args["colours"]):
        turn, at = divmod(t / 4.2 + i / len(p.args["colours"]), 1)
        rnd = random.Random(int(turn) * 31 + i)
        x, top, big = p.x + p.pw * (0.12 + rnd.random() * 0.76), p.y + p.ph * (0.16 + rnd.random() * 0.26), small * (0.13 + rnd.random() * 0.07)
        if at < 0.25:
            y = p.y + p.ph - (p.y + p.ph - top) * (1 - (1 - at / 0.25) ** 2)
            pen.fill(x - small * 0.003, y, small * 0.006, small * 0.045, (p.args["colours"][0], 0.8), 2)
            continue
        age = (at - 0.25) / 0.45
        if age >= 1:
            continue
        reach, fall, alpha = big * (1 - math.exp(-4 * age)), big * 0.5 * age * age, 1 - age ** 2.4
        for ring, n in ((1.0, 22), (0.62, 14), (0.28, 7)):
            for j in range(n):
                a = j / n * math.tau + ring * 3 + i
                r = max(1.0, small * 0.0042)
                pen.fill(x + math.cos(a) * reach * ring - r, top + math.sin(a) * reach * ring + fall - r, 2 * r, 2 * r, (c, alpha), r)


def _bars(pen: Pen, p: Live, h: Heart) -> None:
    n, gap, (red, yellow, green) = p.args["n"], p.args["gap"], p.args["colours"]
    w = (p.pw - gap * (n - 1)) / n
    if w <= 0:
        return
    for i in range(n):
        v = 0.12 + 0.8 * abs(math.sin(h.n / 7 + i * 0.55) * math.sin(h.n / 17 + i * 0.21))
        bh = p.ph * v
        pen.shade(p.x + i * (w + gap), p.y + p.ph - bh, w, bh, [(0, red), (0.4, yellow), (1, green)], down=True)


def _clock(pen: Pen, p: Live, _h: Heart) -> None:
    a = p.args
    lay, w, th = layout(scene.clock(a.get("date", False)), a["font"], a["px"], a.get("weight", 400))
    pen.text(lay, p.x + (p.pw - w) / 2, p.y + (p.ph - th) / 2, a["c"])


def _caret_at(pen: Pen, x: float, y: float, px: float, shape: str, c, h: Heart) -> None:
    if moving() and h.n % 14 >= 7:
        return
    w = px * (0.13 if shape == "beam" else 0.6)
    if shape == "underline":
        pen.fill(x, y + px * 1.0, w, px * 0.14, c)
    else:
        pen.fill(x, y, w, px * 1.15, c)


def _caret(pen: Pen, p: Live, h: Heart) -> None:
    _caret_at(pen, p.x, p.y, p.ph / 1.15, p.args["shape"], p.args["c"], h)


def _type(pen: Pen, p: Live, h: Heart) -> None:
    a, w = p.args, 0.0
    if h.typed:
        lay, w, th = layout(h.typed, a["font"], a["px"])
        pen.text(lay, p.x, p.y + (p.ph - th) / 2, a["c"])
    _caret_at(pen, p.x + w + a["px"] * 0.1, p.y + (p.ph - a["px"] * 1.15) / 2, a["px"], a["shape"], a["cur"], h)


def _load(pen: Pen, p: Live, h: Heart) -> None:
    v = 0.14 + 0.7 * abs(math.sin(h.n / 40 + p.args["i"] * 1.7))
    pen.fill(p.x, p.y, p.pw, p.ph, p.args["bg"])
    pen.shade(p.x, p.y, p.pw * v, p.ph, [(0, p.args["colours"][0]), (1, p.args["colours"][1])])


def _graph(pen: Pen, p: Live, h: Heart) -> None:
    n, steps = len(h.load), 12
    w, hh = p.pw / n, p.ph / steps
    cols = [rgba(c) for c in p.args["colours"]]
    for i, v in enumerate(h.load):
        for j in range(round(v * steps)):
            pen.fill(p.x + i * w, p.y + p.ph - (j + 1) * hh + 1, w - 1, hh - 1.6, cols[0 if j < 5 else 1 if j < 9 else 2])


_DRAW = {"snow": _snow, "sparks": _sparks, "bars": _bars, "clock": _clock, "caret": _caret, "type": _type, "load": _load, "graph": _graph}
