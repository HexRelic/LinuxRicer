"""The pen the scenes are drawn with: Cairo, with the words of someone who draws."""

from __future__ import annotations

import math
import re
from contextlib import contextmanager
from functools import lru_cache
from typing import Callable, Collection, Iterator, Sequence

import cairo

from .. import color as C
from ..palette import Palette

TAU = math.tau
ROLES = ("accent", "accent2", "selection", "cursor", "bg", "bg_alt", "surface", "border", "fg")


def dice(seed: int) -> Callable[[], float]:
    """Mulberry32: the same numbers on every computer and every Python."""
    state = [seed & 0xFFFFFFFF]

    def mul(a: int, b: int) -> int:
        return (a * b) & 0xFFFFFFFF

    def roll() -> float:
        state[0] = (state[0] + 0x6D2B79F5) & 0xFFFFFFFF
        t = state[0]
        t = mul(t ^ (t >> 15), 1 | t)
        t = ((t + mul(t ^ (t >> 7), 61 | t)) & 0xFFFFFFFF) ^ t
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296
    return roll


def _vivid(hls: tuple[float, float, float]) -> float:
    """What the eye sees of a hue: pale and dark colours have little of it, whatever their saturation says."""
    return hls[2] * (1 - abs(2 * hls[1] - 1))


class Tint:
    """A painted colour in another palette: as light as it was, with the hue of the roles it is close to."""

    def __init__(self, p: Palette, home: str) -> None:
        from ..schemes import find
        base = find(home)
        assert base is not None, home
        # a scene painted with the marker of its rice (yellow in Fumetti) needs one in every palette
        painted, dull = _vivid(C.to_hls(base.selection)) > 0.6, _vivid(C.to_hls(p.selection)) < 0.4
        mark = p.ansi[3] if painted and dull else p.selection
        pairs = [(getattr(base, k), getattr(p, k)) for k in ROLES] + list(zip(base.ansi, p.ansi)) + [(base.selection, mark)] * 2
        self.pairs = [(C.to_hls(a), C.to_hls(b)) for a, b in pairs]
        self.same = p.to_dict() == {**base.to_dict(), "name": p.name}
        self.of = lru_cache(maxsize=None)(self._of)

    def _of(self, hex_: str) -> str:
        if self.same:
            return hex_
        h, l, s = here = C.to_hls(hex_)
        v = _vivid(here)
        x = y = ratio = total = 0.0
        for a, (th, tl, ts) in self.pairs:
            turn = min(abs(a[0] - h), 1 - abs(a[0] - h)) * 2
            far = turn * min(1.0, v * 3) + abs(_vivid(a) - v) * 0.7 + abs(a[1] - l) * 0.35
            near = math.exp(-(far * 9) ** 2) + 1e-9  # several roles share a colour, so a gradient stays a gradient
            angle = (th + h - a[0]) * TAU
            x, y = x + near * ts * math.cos(angle), y + near * ts * math.sin(angle)
            ratio, total = ratio + near * min(1.6, ts / max(a[2], 0.05)), total + near
        return C.from_hls(math.atan2(y, x) / TAU, l, min(1.0, s * ratio / total))


@lru_cache(maxsize=256)
def _svg(d: str) -> tuple[tuple[str, tuple[float, ...]], ...]:
    """SVG path data with absolute M L C Q Z."""
    out = []
    for cmd, args in re.findall(r"([MLCQZ])([^MLCQZ]*)", d):
        nums = [float(x) for x in re.findall(r"-?\d*\.?\d+", args)]
        n = {"M": 2, "L": 2, "C": 6, "Q": 4, "Z": 0}[cmd]
        out += [("L" if cmd == "M" and i else cmd, tuple(nums[i:i + n])) for i in range(0, len(nums), n)] if n else [("Z", ())]
    return tuple(out)


class Ink:
    def __init__(self, ctx: cairo.Context, tint: Tint, other: dict[str, str] | None = None, keep: Collection[str] = ()) -> None:
        """``other``: this is the scene at its other hour, with these colours instead of the ones written down.
        ``keep``: what these are made of stays what it is in every palette, brass for example."""
        self.c, self.tint, self.other, self.swap, self.keep = ctx, tint, other is not None, other or {}, keep
        self.by_day = self.other and self.swap.get("light") == "day"

    # ------------------------------------------------------------- colours
    def now(self, col: str) -> str:
        """The colour of a thing at this hour."""
        return self.swap.get(col, col)

    def mix(self, a: str, b: str, t: float) -> str:
        return C.mix(self.now(a), self.now(b), t)

    def rgb(self, col: str) -> tuple[float, float, float]:
        return C.to_rgbf(self.now(col) if col in self.keep else self.tint.of(self.now(col)))

    def use(self, col: str, a: float = 1.0) -> None:
        self.c.set_source_rgba(*self.rgb(col), a)

    def fill(self, col: str, a: float = 1.0, keep: bool = False) -> None:
        self.use(col, a)
        self.c.fill_preserve() if keep else self.c.fill()

    def stroke(self, col: str, width: float, a: float = 1.0, keep: bool = False) -> None:
        self.use(col, a)
        self.c.set_line_width(width)
        self.c.stroke_preserve() if keep else self.c.stroke()

    def shade(self, pattern: cairo.Gradient, stops: Sequence[tuple]) -> cairo.Gradient:
        """Stops: (where, colour) or (where, colour, how much)."""
        for at, col, *a in stops:
            pattern.add_color_stop_rgba(at, *self.rgb(col), a[0] if a else 1.0)
        self.c.set_source(pattern)
        return pattern

    def glow(self, x: float, y: float, r: float, col: str, a: float, light: bool = False) -> None:
        """A soft light. ``light``: it adds to what is there, as real light does. On a bright sky it colours it instead."""
        with self.adding(light, cairo.OPERATOR_MULTIPLY):
            self.shade(cairo.RadialGradient(x, y, 0, x, y, r), [(0, col, a), (1, col, 0)])
            self.c.arc(x, y, r, 0, TAU)
            self.c.fill()

    @contextmanager
    def adding(self, on: bool = True, by_day: cairo.Operator = cairo.OPERATOR_OVER) -> Iterator[None]:
        before = self.c.get_operator()
        if on:
            self.c.set_operator(by_day if self.by_day else cairo.OPERATOR_SCREEN)
        yield
        self.c.set_operator(before)

    # --------------------------------------------------------------- places
    @contextmanager
    def at(self, x: float, y: float, k: float = 1.0, ky: float | None = None, turn: float = 0.0) -> Iterator[None]:
        self.c.save()
        self.c.translate(x, y)
        if turn:
            self.c.rotate(turn)
        self.c.scale(k, k if ky is None else ky)
        yield
        self.c.restore()

    @contextmanager
    def inside(self) -> Iterator[None]:
        """Only within the path that is there now."""
        self.c.save()
        self.c.clip()
        yield
        self.c.restore()

    # ---------------------------------------------------------------- shapes
    def poly(self, *pts: tuple[float, float], close: bool = True) -> "Ink":
        self.c.move_to(*pts[0])
        for p in pts[1:]:
            self.c.line_to(*p)
        if close:
            self.c.close_path()
        return self

    def quad(self, x1: float, y1: float, x: float, y: float) -> "Ink":
        x0, y0 = self.c.get_current_point()
        self.c.curve_to(x0 + (x1 - x0) * 2 / 3, y0 + (y1 - y0) * 2 / 3, x + (x1 - x) * 2 / 3, y + (y1 - y) * 2 / 3, x, y)
        return self

    def dot(self, x: float, y: float, r: float) -> "Ink":
        self.c.new_sub_path()
        self.c.arc(x, y, max(0.0, r), 0, TAU)
        return self

    def oval(self, x: float, y: float, rx: float, ry: float, turn: float = 0.0) -> "Ink":
        self.c.new_sub_path()
        self.c.save()
        self.c.translate(x, y)
        self.c.rotate(turn)
        self.c.scale(max(1e-6, rx), max(1e-6, ry))
        self.c.arc(0, 0, 1, 0, TAU)
        self.c.restore()
        return self

    def box(self, x: float, y: float, w: float, h: float, r: float = 0.0) -> "Ink":
        if not r:
            self.c.rectangle(x, y, w, h)
            return self
        self.c.new_sub_path()
        for cx, cy, a in ((x + w - r, y + r, -1), (x + w - r, y + h - r, 0), (x + r, y + h - r, 1), (x + r, y + r, 2)):
            self.c.arc(cx, cy, r, a * math.pi / 2, (a + 1) * math.pi / 2)
        self.c.close_path()
        return self

    def svg(self, d: str) -> "Ink":
        for cmd, n in _svg(d):
            if cmd == "M":
                self.c.move_to(*n)
            elif cmd == "L":
                self.c.line_to(*n)
            elif cmd == "C":
                self.c.curve_to(*n)
            elif cmd == "Q":
                self.quad(*n)
            else:
                self.c.close_path()
        return self

    def line(self, x0: float, y0: float, x1: float, y1: float) -> "Ink":
        self.c.move_to(x0, y0)
        self.c.line_to(x1, y1)
        return self

    def round(self) -> "Ink":
        self.c.set_line_cap(cairo.LINE_CAP_ROUND)
        self.c.set_line_join(cairo.LINE_JOIN_ROUND)
        return self
