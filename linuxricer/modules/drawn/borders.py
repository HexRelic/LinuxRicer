"""Xfwm4 title bar buttons in the drawn looks."""

from __future__ import annotations

import math
from typing import Callable

import cairo

from ...core import color as C
from . import tones
from .looks import LOOKS


def frame(look: str, c: dict[str, str], dark: bool) -> tuple[int, str, str]:
    """Width and colour of the border, and the colour of the title bar."""
    t, k = tones(look, c, dark), LOOKS[look]
    return min(4, k.shape["wide"] + 1), t[k.shape["line"]], t[k.head or k.shape["bar"]]


class Button:
    """One button: its middle, its radius, and the few things a look does with it."""

    def __init__(self, cr: cairo.Context, t: dict[str, str], name: str, dim: bool, w: float, h: float, glyph: Callable) -> None:
        self.cr, self.t, self.name, self.dim, self.glyph = cr, t, name, dim, glyph
        self.x, self.y, self.r, self.h = w / 2, h / 2, h * 0.31, h

    def use(self, col: str, a: float = 1.0) -> None:
        self.cr.set_source_rgba(*C.to_rgbf(self.t.get(col, col)), a * (0.45 if self.dim else 1))

    def disc(self, col: str, r: float | None = None) -> None:
        self.use(col)
        self.cr.arc(self.x, self.y, self.r if r is None else r, 0, math.tau)
        self.cr.fill()

    def sign(self, col: str, width: float) -> None:
        self.use(col)
        self.cr.set_line_width(width)
        self.glyph(self.cr, self.name, self.x, self.y, self.h * 0.13)


def button(cr: cairo.Context, look: str, c: dict[str, str], dark: bool, name: str, state: str, w: float, h: float,
           glyph: Callable[[cairo.Context, str, float, float, float], None]) -> None:
    LOOKS[look].xfwm(Button(cr, tones(look, c, dark), name, state == "inactive", w, h, glyph), name, state == "prelight", state == "pressed")
