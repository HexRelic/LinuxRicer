"""What GNOME's bar, dock and menus are painted on, in the drawn looks.

The shell's style sheets know one plain outline. Its way to anything better is a
picture with a border that keeps its corners and stretches in between, so each
look gets two: ``plate.svg`` for menus and notices, ``bar.svg`` for the top bar
and the dock. They are drawn at the size they are shown.
"""

from __future__ import annotations

from . import tones
from .looks import LOOKS
from .shapes import N


def files(look: str, c: dict[str, str], dark: bool, paper: str, bar: str) -> dict[str, bytes]:
    t = tones(look, c, dark)
    return {name: f'<svg xmlns="http://www.w3.org/2000/svg" width="{N}" height="{N}" viewBox="0 0 {N} {N}">{LOOKS[look].plate(t, fill, name == "bar.svg")}</svg>'.encode()
            for name, fill in (("plate.svg", paper), ("bar.svg", bar))}


def use(look: str, name: str) -> str:
    """The declarations that put a picture behind something in the shell.

    The shell reads the four numbers as CSS says, top, right, bottom, left, and
    then paints with them in another order: st_border_image_get_borders() gives
    them back as top, right, bottom, left, and st_theme_node_paint_sliced_border_image()
    takes them for left, right, top, bottom. That is so in every version from 42
    to 50.3 and in main (December 2026). So they are written down the way it
    paints: what should end up at the left comes first."""
    top, right, bottom, left = LOOKS[look].cuts[name == "bar.svg"].slices
    return f'border-image: url("{name}") {left} {right} {top} {bottom}; background-color: transparent; border: none; box-shadow: none;'


def padding(look: str) -> str:
    return " ".join(f"{x}px" for x in LOOKS[look].cuts[0].pad)
