"""How a part of a window looks, read from what the style sheets say about it.

The drawn looks describe buttons, rows and fields once, as declarations for GTK
(``Look.parts``). The small desktop in the window isn't made of widgets, so it
reads the same declarations: what you see there is what the programs get. It
knows the words the looks use: colours, alpha() and rgba(), gradients, borders, corners and
shadows without a blur. Anything else is left out.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache

from .pen import Box, Colour, Node, Pen, rounded

SIDES = ("top", "right", "bottom", "left")
_COLOUR = re.compile(r"alpha\(\s*(#[0-9a-fA-F]{6})\s*,\s*([\d.]+)\s*\)|(#[0-9a-fA-F]{6})\b|rgba\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*([\d.]+)\s*\)")


def _colour(text: str) -> Colour | None:
    m = _COLOUR.search(text)
    if m is None or m[3]:
        return m and m[3]
    return (m[1], float(m[2])) if m[1] else ("#{:02x}{:02x}{:02x}".format(*map(int, m.group(4, 5, 6))), float(m[7]))


def _split(text: str) -> list[str]:
    """At the commas that are not inside brackets."""
    return [x.strip() for x in re.split(r",(?![^(]*\))", text)]


def _px(text: str) -> list[float]:
    return [float(x) for x in re.findall(r"(?<![\w#.])(-?[\d.]+)(?:px)?(?![\w.%])", text)]


def corners(text: str) -> tuple[float, float, float, float]:
    """Top left, top right, bottom right, bottom left."""
    r = (_px(text.partition("/")[0]) or [0.0])[:4]
    return tuple(r[i] if i < len(r) else r[i - 2] if len(r) > 2 or i > 1 and len(r) == 2 else r[0] for i in range(4))  # type: ignore[return-value]


def _paint(text: str) -> tuple[Colour | list[tuple[float, Colour]] | None, bool]:
    """(a colour or the stops of a gradient, whether it goes down)"""
    m = re.match(r"(linear|radial)-gradient\((.*)\)$", text)
    if not m:
        return _colour(text), False
    items = _split(m[2])
    way = items.pop(0) if _colour(items[0]) is None else "180deg"
    found = [(c, re.search(r"([\d.]+)(%|px)", _COLOUR.sub("", x))) for x in items if (c := _colour(x)) is not None]
    if m[1] == "radial" or any(at and at[2] == "px" for _c, at in found):
        return found[-1][0], False  # a cut corner or a light on a ball: too small to see here
    last = len(found) - 1
    return [(float(at[1]) / 100 if at else i / last, c) for i, (c, at) in enumerate(found)], way == "180deg"


@dataclass
class Face:
    bg: Colour | list[tuple[float, Colour]] | None = None
    down: bool = False
    fg: str = ""
    r: tuple[float, float, float, float] | None = None  # pixels, like every number here
    line: tuple[float, Colour] | None = None
    edges: dict[str, tuple[float, Colour]] = field(default_factory=dict)
    rings: list[tuple[float, float, Colour]] = field(default_factory=list)  # how far in, how wide
    bands: dict[str, tuple[float, Colour]] = field(default_factory=dict)  # along one side, inside the corners
    under: list[tuple[float, float, float, Colour]] = field(default_factory=list)  # right, down, how much larger

    def put(self, b: Box, q: float) -> Box:
        """Dresses a box. ``q``: how large a pixel is here."""
        b.bg, b.down = self.bg, self.down
        if self.r is not None:
            b.r = tuple(x * q for x in self.r)
        b.line = (max(0.7, self.line[0] * q), self.line[1]) if self.line else None
        b.edges = {side: (max(0.7, w * q), c) for side, (w, c) in self.edges.items()}
        if self.under:
            b.shadow = lambda pen, box: self._under(pen, box, q)
        if self.rings or self.bands:
            b.over = [*b.over, (_Inlay(b, self, q), 0, 0)]
        return b

    def _under(self, pen: Pen, b: Box, q: float) -> None:
        for dx, dy, more, c in reversed(self.under):
            m = more * q
            pen.fill(b.x + dx * q - m, b.y + dy * q - m, b.pw + 2 * m, b.ph + 2 * m, c, _grown(b.r, m))


def _grown(r, by: float):
    return max(0.0, r + by) if isinstance(r, (int, float)) else tuple(max(0.0, x + by) if x else 0.0 for x in r)


class _Inlay(Node):
    """Lines inside a box, on top of what is in it."""

    def __init__(self, box: Box, face: Face, q: float) -> None:
        self.box, self.face, self.q = box, face, q

    def paint(self, pen: Pen) -> None:
        b, q = self.box, self.q
        own = b.line[0] if b.line else 0.0
        if self.face.bands:
            pen.s.push_rounded_clip(rounded(b.x + own, b.y + own, b.pw - 2 * own, b.ph - 2 * own, _grown(b.r, -own)))
            for side, (wide, c) in self.face.bands.items():
                w = own + max(0.7, wide * q)
                pen.fill(b.x + b.pw - w if side == "right" else b.x, b.y + b.ph - w if side == "bottom" else b.y,
                         w if side in ("left", "right") else b.pw, b.ph if side in ("left", "right") else w, c)
            pen.s.pop()
        for far, wide, c in self.face.rings:
            d = own + far * q
            pen.line(b.x + d, b.y + d, b.pw - 2 * d, b.ph - 2 * d, max(0.6, wide * q), c, _grown(b.r, -d))


@lru_cache(maxsize=600)
def read(css: str) -> Face:
    out, first = Face(), {}
    for line in css.split(";"):
        name, _, value = line.partition(":")
        if value:
            first[name.strip()] = value.strip()  # said twice: the last one counts, as in a style sheet
    if "background" in first:
        out.bg, out.down = _paint(_split(first["background"])[0])
    fg = _colour(first.get("color", ""))
    out.fg = fg if isinstance(fg, str) else fg[0] if fg else ""
    if "border-radius" in first:
        out.r = corners(first["border-radius"])
    for name in ("border", *(f"border-{s}" for s in SIDES)):
        c = _colour(first.get(name, ""))
        if c is not None:
            wide = (_px(_COLOUR.sub("", first[name])) or [1.0])[0]
            if name == "border":
                out.line = (wide, c)
            else:
                out.edges[name[7:]] = (wide, c)
    far = 0.0
    for item in _split(first.get("box-shadow", "")):
        c = _colour(item)
        if c is None:
            continue
        x, y, blur, more = (_px(_COLOUR.sub("", item)) + [0.0] * 4)[:4]
        if blur:
            continue
        if "inset" not in item:
            out.under.append((x, y, more, c))
        elif not x and not y:
            if more > far:
                out.rings.append((far, more - far, c))
                far = more
        else:
            wide = abs(x or y) + more
            if wide > 0:
                out.bands["left" if x > 0 else "right" if x < 0 else "top" if y > 0 else "bottom"] = (wide, c)
    return out
