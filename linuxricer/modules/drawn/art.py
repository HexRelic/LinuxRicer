"""The small pictures inside the drawn themes: a frame in pen, lace, a frieze, a spark.

They go into the style sheets as data addresses, so there is no extra file to
install, to find from a Flatpak or to undo. Drawn at twice their size.
"""

from __future__ import annotations

import base64
import io
import math
from functools import lru_cache

import cairo

from ...core import color as C
from ...core.scenes.ink import Ink

TAU = math.tau


def _png(surf: cairo.ImageSurface) -> str:
    return address(png(surf))


def _paper(w: int, h: int, k: float = 1.0) -> tuple[cairo.ImageSurface, cairo.Context]:
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    cr = cairo.Context(surf)
    cr.scale(k, k)
    return surf, cr


def _use(cr: cairo.Context, col: str, a: float = 1.0) -> None:
    cr.set_source_rgba(*C.to_rgbf(col), a)


@lru_cache(maxsize=32)
def pen_frame(ink: str, paper: str) -> str:
    """A panel of a comic: a line by hand, a white gutter and a thin line around it. Slice 24, 12 px wide."""
    surf, cr = _paper(240, 240)
    _use(cr, ink)
    cr.rectangle(0, 0, 240, 240)
    cr.fill()
    _use(cr, paper)
    cr.rectangle(3, 3, 234, 234)
    cr.fill()
    _use(cr, ink)
    n = 60

    def side(i: int, seed: float, base: float) -> float:
        return base + math.sin(i / n * TAU * 2 + seed) * 0.8 + math.sin(i / n * TAU * 5 + seed * 2) * 0.5
    for seed, base, first in ((0.4, 13.0, True), (2.2, 22.5, False)):
        cr.new_sub_path()
        pts = [(x := base + (240 - 2 * base) * i / n, side(i, seed, base)) for i in range(n + 1)]
        ring = pts + [(240 - y, x) for x, y in pts] + [(240 - x, 240 - y) for x, y in pts] + [(y, 240 - x) for x, y in pts]
        for x, y in ring if first else reversed(ring):
            cr.line_to(x, y)
        cr.close_path()
    cr.fill()
    cr.set_operator(cairo.OPERATOR_CLEAR)
    cr.rectangle(24, 24, 192, 192)
    cr.fill()
    return _png(surf)


@lru_cache(maxsize=32)
def lace(card: str) -> str:
    """The edge of a paper theatre: scallops with cut-outs. Slice 40, 16 px wide, repeated."""
    surf, cr = _paper(120, 120, 2)
    _use(cr, card)
    for turn in range(4):
        cr.save()
        cr.translate(30, 30)
        cr.rotate(turn * math.pi / 2)
        cr.translate(-30, -30)
        cr.move_to(20, 21)
        cr.line_to(20, 10)
        cr.arc(30, 10, 10, math.pi, TAU)
        cr.line_to(40, 21)
        cr.close_path()
        cr.fill()
        cr.arc(11, 11, 11, 0, TAU)
        cr.fill()
        cr.restore()
    cr.rectangle(9, 9, 42, 42)
    cr.fill()
    cr.set_operator(cairo.OPERATOR_CLEAR)
    for turn in range(4):
        cr.save()
        cr.translate(30, 30)
        cr.rotate(turn * math.pi / 2)
        cr.translate(-30, -30)
        cr.move_to(30, 4.5)
        cr.curve_to(32.7, 7.5, 32.7, 10.5, 30, 13.5)
        cr.curve_to(27.3, 10.5, 27.3, 7.5, 30, 4.5)
        for x, y, r in ((24.5, 14.5, 1.4), (35.5, 14.5, 1.4), (10.5, 10.5, 4)):
            cr.new_sub_path()
            cr.arc(x, y, r, 0, TAU)
        cr.fill()
        cr.restore()
    return _png(surf)


@lru_cache(maxsize=32)
def frieze(card: str) -> str:
    """A strip of cut paper, 44 by 15 px: light painted under it shines through the leaves."""
    surf, cr = _paper(88, 30, 2)
    _use(cr, card)
    cr.paint()
    cr.set_operator(cairo.OPERATOR_CLEAR)

    def leaf(x0, y0, x1, y1, fat):
        dx, dy, mx, my = x1 - x0, y1 - y0, (x0 + x1) / 2, (y0 + y1) / 2
        cr.move_to(x0, y0)
        cr.curve_to(mx - dy * fat, my + dx * fat, mx - dy * fat, my + dx * fat, x1, y1)
        cr.curve_to(mx + dy * fat, my - dx * fat, mx + dy * fat, my - dx * fat, x0, y0)
    leaf(22, 2.5, 22, 12.5, 0.45)
    leaf(17.5, 11.5, 8, 6.5, 0.3)
    leaf(26.5, 11.5, 36, 6.5, 0.3)
    for x, y, r in ((0, 7.5, 2), (44, 7.5, 2), (12, 3.8, 1.1), (32, 3.8, 1.1)):
        cr.new_sub_path()
        cr.arc(x, y, r, 0, TAU)
    cr.fill()
    return _png(surf)


@lru_cache(maxsize=32)
def invitation(gold: str, card: str) -> str:
    """The edge of a New Year's invitation: two gold lines that step in at the corners. Slice 32, 9 px wide."""
    surf, cr = _paper(128, 128)

    def ring(inset: float, step: float) -> None:
        a, b = inset, 128 - inset
        s = step
        pts = ((a + s, a), (b - s, a), (b - s, a + s), (b, a + s), (b, b - s), (b - s, b - s), (b - s, b), (a + s, b), (a + s, b - s), (a, b - s),
               (a, a + s), (a + s, a + s))
        cr.move_to(*pts[0])
        for p in pts[1:]:
            cr.line_to(*p)
        cr.close_path()
    ring(0, 14)
    _use(cr, card)
    cr.fill()
    cr.set_line_join(cairo.LINE_JOIN_MITER)
    for inset, step, width, a in ((2, 14, 4, 1.0), (13, 14, 2, 0.55)):
        ring(inset, step)
        _use(cr, gold, a)
        cr.set_line_width(width)
        cr.stroke()
    cr.set_operator(cairo.OPERATOR_CLEAR)
    cr.rectangle(32, 32, 64, 64)
    cr.fill()
    return _png(surf)


@lru_cache(maxsize=32)
def cord(gold: str, dark: str) -> str:
    """A piece of fuse, 8 by 24 px, to repeat along a bar: the cord runs through the middle."""
    surf, cr = _paper(16, 48, 2)
    _use(cr, dark)
    cr.rectangle(0, 10.5, 8, 3)
    cr.fill()
    _use(cr, gold)
    for x in (-8, 0, 8):
        cr.move_to(x, 13.5)
        cr.line_to(x + 2.6, 10.5)
        cr.line_to(x + 7, 10.5)
        cr.line_to(x + 4.4, 13.5)
        cr.close_path()
    cr.fill()
    return _png(surf)


@lru_cache(maxsize=64)
def burst(col: str, core: str, size: int = 26, rays: int = 12) -> str:
    """A small firework, ``size`` px square."""
    surf, cr = _paper(size * 2, size * 2, 2)
    c = size / 2
    glow = cairo.RadialGradient(c, c, 0, c, c, c)
    glow.add_color_stop_rgba(0, *C.to_rgbf(col), 0.75)
    glow.add_color_stop_rgba(1, *C.to_rgbf(col), 0)
    cr.set_source(glow)
    cr.paint()
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(rays):
        a, far = i / rays * TAU + 0.13, c * (0.86 if i % 2 else 0.58)
        x, y = math.cos(a), math.sin(a)
        _use(cr, col)
        cr.set_line_width(size / 20)
        cr.move_to(c + x * c * 0.2, c + y * c * 0.2)
        cr.line_to(c + x * far * 0.86, c + y * far * 0.86)
        cr.stroke()
        _use(cr, core)
        cr.arc(c + x * far, c + y * far, size / 26, 0, TAU)
        cr.fill()
    _use(cr, core)
    cr.arc(c, c, size / 9, 0, TAU)
    cr.fill()
    return _png(surf)


# ----------------------------------------------- pictures of the looks' own making
class _As:
    """These are drawn in the colours of the palette already: nothing to move."""

    @staticmethod
    def of(col: str) -> str:
        return col


def sheet(w: float, h: float, k: float = 2.0) -> tuple[cairo.ImageSurface, Ink]:
    """Something to draw on, ``w`` by ``h`` as it will be shown and ``k`` times as many pixels, and the pen of the wallpapers."""
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, round(w * k), round(h * k))
    cr = cairo.Context(surf)
    cr.scale(k, k)
    return surf, Ink(cr, _As())  # type: ignore[arg-type]


def png(surf: cairo.ImageSurface) -> bytes:
    buf = io.BytesIO()
    surf.write_to_png(buf)
    return buf.getvalue()


def address(data: bytes) -> str:
    """A picture inside a style sheet."""
    return 'url("data:image/png;base64,' + base64.b64encode(data).decode() + '")'


def hole(k: Ink, x: float, y: float, w: float, h: float) -> None:
    """The middle of a frame, where the window is."""
    k.c.save()
    k.c.set_operator(cairo.OPERATOR_CLEAR)
    k.c.rectangle(x, y, w, h)
    k.c.fill()
    k.c.restore()
