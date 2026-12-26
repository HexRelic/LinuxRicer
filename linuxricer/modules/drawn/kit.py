"""What most looks do the same way, so that a new one only says what is its own."""

from __future__ import annotations

from typing import Callable

import cairo

from ...core import color as C
from .look import Lock, Parts, Tones
from .signs import SIGN, SOLID, notes
from .stamp import S, is_tile, put, surface


def dress(small: str = "9px", big: str = "14px", edge: str = "1px solid $line", **own: str) -> Parts:
    """The parts of a window with one outline, two radii and one colour for what is chosen. The tones it needs are
    line, hot, on_hot and well. ``own`` replaces a part; one that begins with "+" is added to it."""
    p = {
        "header": "background: $bg_alt; color: $fg; border: none; box-shadow: none;",
        "side": f"background: $bg_alt; color: $fg; border-right: {edge};",
        "side_header": "background: none; border-color: transparent;",
        "row_hover": f"background: alpha($hot, 0.14); border-radius: {small};",
        "row_on": f"background: $hot; color: $on_hot; font-weight: 700; border-radius: {small};",
        "button": f"background: $surface; color: $fg; border: {edge}; border-radius: {small}; box-shadow: none;",
        "button_hover": "background: $pick; color: $fg;",
        "button_down": "background: $hot; color: $on_hot;",
        "main": "background: $hot; color: $on_hot; font-weight: 700;",
        "danger": "background: $red; color: $red_fg;",
        "entry": f"background: $well; color: $fg; border: {edge}; border-radius: {small}; box-shadow: none; outline: none;",
        "entry_focus": "border-color: $hot; box-shadow: 0 0 0 1px $hot;",
        "menu": f"background: $bg_alt; color: $fg; border: {edge}; border-radius: {big}; box-shadow: 0 8px 22px alpha($night, 0.5); padding: 8px;",
        "item": f"border-radius: {small};",
        "item_hover": f"background: $hot; color: $on_hot; font-weight: 700; border-radius: {small};",
        "rule": "background: $line; min-height: 1px;",
        "card": f"background: $surface; color: $fg; border: {edge}; border-radius: {big}; box-shadow: none;",
        "tab_on": f"background: $surface; color: $fg; font-weight: 700; box-shadow: inset 0 -3px 0 $hot; border-radius: {small} {small} 0 0;",
        "thing_hover": f"background: alpha($hot, 0.1); border-radius: {big};",
        "thing_on": f"background: $pick; color: $fg; box-shadow: inset 0 0 0 2px $hot; border-radius: {big};",
        "mark": f"background: $well; border: {edge}; box-shadow: none;",
        "mark_on": f"background: $hot; color: $on_hot; border: {edge}; box-shadow: none;",
        "switch": f"background: $well; border: {edge}; box-shadow: none;",
        "switch_on": "background: $hot;",
        "knob": "background: $fg; box-shadow: none; outline: none;",
        "trough": "background: $well; box-shadow: inset 0 0 0 1px $line; border-radius: 99px;",
        "fill": "background: $hot; border-radius: 99px;",
        "tip": f"background: $fg; color: $bg; border: none; border-radius: {small}; box-shadow: none; font-weight: 700;",
        "toast": f"background: $bg_alt; color: $fg; border: 2px solid $hot; border-radius: {big}; box-shadow: none;",
        "control": "border: none; border-radius: 50%; box-shadow: none; background: none; color: transparent;",
        "bar": f"background: $bg_alt; color: $fg; border: {edge}; border-radius: {small}; box-shadow: none;",
    }
    for k, v in own.items():
        p[k] = f"{p[k]} {v[1:].strip()}" if v.startswith("+") else v
    return p


# ---------------------------------------------------------------------- icons
def sign(what: str, col: str, wide: float = 4.6, cap: str = "round") -> str:
    """The sign of a place or a file, complete with its dots, in the middle of a folder (48, 55)."""
    d, solid = SIGN.get(what, ""), what in SOLID
    more = {"music": notes(col), "pictures": f'<circle cx="60" cy="45" r="4" fill="{col}"/>',
            "public": "".join(f'<circle cx="{x}" cy="{y}" r="5.500" fill="{col}"/>' for x, y in ((37, 55), (59, 45), (59, 65)))}.get(what, "")
    join = "round" if cap == "round" else "miter"
    return (f'<path d="{d}" fill="{col if solid else "none"}" stroke="{col}" stroke-width="{2 if solid else wide}" stroke-linecap="{cap}" stroke-linejoin="{join}"/>' if d else "") + more


def moved(body: str, x: float = 0, y: float = 0, k: float = 1.0, turn: float = 0.0) -> str:
    """A drawing around 48, 55 somewhere else, in another size."""
    return f'<g transform="translate({48 + x:g} {55 + y:g})' + (f" rotate({turn:g})" if turn else "") + (f" scale({k:g})" if k != 1 else "") + f' translate(-48 -55)">{body}</g>'


# ------------------------------------------------------------------ app icons
def fit(s: cairo.ImageSurface, tile: float = 96, free: float = 112, cy: float = S / 2, cx: float = S / 2) -> tuple[cairo.ImageSurface, float, float]:
    """The logo in the size it is shown, and where it goes. One that is a square already gets smaller, with rounder corners."""
    square = is_tile(s)
    n = round(tile if square else free)
    flat, f = surface(n, n)
    if square:
        r = n * 0.2
        f.new_sub_path()
        for x, y, a in ((n - r, r, -1), (n - r, n - r, 0), (r, n - r, 1), (r, r, 2)):
            f.arc(x, y, r, a * 1.5707963, (a + 1) * 1.5707963)
        f.close_path()
        f.clip()
    f.scale(n / s.get_width(), n / s.get_height())
    put(f, s, 0, 0)
    return flat, cx - n / 2, cy - n / 2


# --------------------------------------------------------------- other places
def locked(k: Lock, head: str, hot: str, paper: str, rounding: int, say: str = "", thick: int = 2) -> list[str]:
    """A card with the time, the day and the field for the password, and something to read above it."""
    t, c = k.t, k.c
    out = [k.shape(600, 330, 0, 40, k.rgb(paper, 0.92), k.rgb(t["line"]), rounding, thick=thick), k.label("$TIME", 118, k.rgb(C.ensure_contrast(c["fg"], paper, 4.5)), 0, 100, font=k.title),
           k.label(k.day, 20, k.rgb(C.ensure_contrast(hot, paper, 4.5)), 0, 8, font=k.ui), k.field(0, -70, 350, 54, rounding=rounding, outer=k.rgb(hot), inner=k.rgb(t["well"], 0.95), font=k.ui)]
    return [*out, k.label(say, 16, k.rgb(C.ensure_contrast(head, paper, 4.5)), 0, 184, font=k.ui)] if say else out


Paint = Callable[[str], str]
__all__ = ["Paint", "Tones", "dress", "fit", "locked", "moved", "sign"]
