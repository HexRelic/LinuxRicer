"""The rice bowl, and how a rice looks in a list: a flat box of its own colours."""

from __future__ import annotations

import math

from ..core import color as C
from ..core.palette import Palette
from . import pen as P
from .pen import Pen, Text, row
from .skin import five

W, H = 128, 100  # the bowl is drawn in these units
_GRAINS = ((52, 22, 18), (66, 19, -32), (79, 25, 40), (42, 31, -48), (57, 31, 62), (70, 31, 8), (86, 35, -24), (35, 41, 12),
           (49, 41, -14), (63, 42, 48), (77, 42, -52), (92, 43, 30))
_BANDS = (50, 60, 69, 77, 84, 92)
_CLAY, _CLAY_DARK = "#c98a4b", "#a96d36"
_paths: dict[str, P.Gsk.Path] = {}


def _path(svg: str) -> P.Gsk.Path:
    if svg not in _paths:
        _paths[svg] = P.Gsk.Path.parse(svg)
    return _paths[svg]


def _grains() -> str:
    out = []
    for x, y, deg in _GRAINS:
        dx, dy = 3.4 * math.cos(math.radians(deg)), 3.4 * math.sin(math.radians(deg))
        out.append(f"M{x - dx:.3f} {y - dy:.3f}A3.4 1.6 {deg} 1 0 {x + dx:.3f} {y + dy:.3f}A3.4 1.6 {deg} 1 0 {x - dx:.3f} {y - dy:.3f}Z")
    return "".join(out)


def draw(pen: Pen, p: Palette, x: float, y: float, w: float, accent: str = "") -> None:
    """The bowl, ``w`` wide. With an accent colour it has chopsticks, tipped in that colour."""
    s, dark, bands = pen.s, p.dark, five(p)
    s.save()
    s.translate(P.point(x, y))
    s.scale(w / W, w / W)
    if accent:
        for d, c, width in (("M46 44L108-6", _CLAY, 5), ("M54 47L117 3", _CLAY_DARK, 5), ("M100 .4L108-6", accent, 5),
                            ("M109 8.6L117 3", accent, 5)):
            pen.stroke(_path(d), c, width)
    pen.shape(_path("M25 51C25 28 42 12 64 12S103 28 103 51Z"), C.mix(p.bg, p.fg, 0.10) if dark else C.mix(p.bg, "#ffffff", 0.6))
    pen.shape(_path(_grains()), C.mix(p.bg, p.fg, 0.62 if dark else 0.22))
    s.push_fill(_path("M18 50H110C110 76 91 92 64 92S18 76 18 50Z"), P.Gsk.FillRule.WINDING)
    for i, c in enumerate(bands):
        pen.fill(16, _BANDS[i], 96, _BANDS[i + 1] - _BANDS[i] + 1, c)
    pen.shade(16, 50, 96, 44, [(0, ("#ffffff", 0.18)), (0.3, ("#ffffff", 0)), (0.31, ("#000000", 0)), (0.55, ("#000000", 0)),
                               (1, ("#000000", 0.34))])
    s.pop()
    pen.fill(15, 47, 98, 6.4, C.mix(p.fg, p.bg, 0.12) if dark else C.mix(p.fg, p.bg, 0.78), 3.2)
    pen.shape(_path("M49 91H79L76 98H52Z"), C.mix(bands[4], "#000000", 0.35))
    s.restore()


def steam(pen: Pen, x: float, y: float, w: float, c: str, t: float) -> None:
    """Three wisps above the bowl. ``t``: seconds."""
    pen.s.save()
    pen.s.translate(P.point(x, y))
    pen.s.scale(w / W, w / W)
    for i, d in enumerate(("M42 6C35 -2 49 -6 42 -15", "M58 1C51 -7 65 -12 58 -22", "M74 5C67 -3 81 -7 74 -16")):
        k = ((t / 4.2) + i / 3) % 1
        pen.stroke(_path(d), (c, 0.34), 3, (26, 60), 26 - 86 * k)
    pen.s.restore()


def strip(pen: Pen, p: Palette, x: float, y: float, w: float, h: float, edge: str) -> None:
    """A palette as one band: background, surface, the five colours of the bowl, text."""
    cols = [p.bg, p.surface, *five(p), p.fg]
    pen.s.push_rounded_clip(P.rounded(x, y, w, h, h / 2))
    for i, c in enumerate(cols):
        pen.fill(x + i * w / len(cols), y, w / len(cols) + 1, h, c)
    pen.s.pop()
    pen.line(x, y, w, h, 1, edge, h / 2)


# ------------------------------------------------------------------- the box
SMALL = (116, 72)
BIG_H = 148


def box(pen: Pen, rice: dict, wall, w: float, h: float, big: bool, tag: str = "", ui: str = "") -> None:
    """A rice in a list: its wallpaper, its text and its accents, flat, in about the proportions you will really see."""
    p = rice["palette"]
    bg, fg, ac, ac2, r = p["bg"], p["fg"], p["accent"], p["accent2"], rice["style"]["radius"]
    outer, inner = 4 + r * 0.55, 1 + r * 0.32
    font = rice["fonts"]["ui"]
    pen.s.push_rounded_clip(P.rounded(0, 0, w, h, outer))
    pen.fill(0, 0, w, h, bg)
    if big:
        pen.fill(10, 10, w - 91, 78, C.mix(bg, ac, 0.25), inner)
        pen.picture(wall, 10, 10, w - 91, 78, inner)
        pen.fill(w - 74, 10, 64, 44, ac, inner)
        pen.fill(w - 74, 61, 64, 27, ac2, inner)
        _put(pen, rice["name"], 13, 95, w - 26, 24, fg, 17, font, 600)
        n, x, each = 6, 13.0, (w - 26 - 5 * 5) / 6
        for i in range(n):
            pen.fill(x + i * (each + 5), h - 17, each, 7, p["ansi"][i + 1], 4)
    else:
        pen.fill(6, 6, 58, h - 12, C.mix(bg, ac, 0.25), inner)
        pen.picture(wall, 6, 6, 58, h - 12, inner)
        each = (w - 6 - 58 - 5 - 6 - 5) / 2
        _put(pen, "Aa", 72, 6, w - 78, 35, fg, 20, font, 600)
        pen.fill(69, h - 26, each, 20, ac, inner)
        pen.fill(69 + each + 5, h - 26, each, 20, ac2, inner)
    if tag:
        px = 11.5 if big else 11
        lay, tw, _th = P.layout(tag, ui or font, px, 600)
        x, y, pad = (10, 10, 9) if big else (6, 6, 7)
        pen.fill(x, y, tw + 2 * pad, 20 if big else 18, fg, (inner, 0, 8, 0))
        pen.text(lay, x + pad, y + ((20 if big else 18) - _th) / 2, bg)
    pen.s.pop()
    pen.line(0, 0, w, h, 1, C.mix(bg, fg, 0.26), outer)


def _put(pen: Pen, text: str, x: float, y: float, w: float, h: float, c: str, px: float, font: str, weight: int) -> None:
    node = Text(text, c, px, font, weight)
    node.place(x, y, w, h)
    node.paint(pen)


def as_node(p: Palette, w: float) -> P.Art:
    return P.Art(w, w * H / W, lambda pen, x, y, _w, _h: draw(pen, p, x, y, w))


def tag(text: str, bg: str, fg: str, px: float, font: str) -> P.Box:
    return row(Text(text, fg, px, font, 600, lh=1.2), pad=(px * 0.35, px * 0.8), bg=bg, r=px)
