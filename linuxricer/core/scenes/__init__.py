"""Drawn wallpapers: one scene for each drawn rice, made of plain Cairo paths.

The colours in the scenes are written down as they were painted. ``Tint``
moves them to another palette: a colour keeps its lightness and takes the hue
of the role it is closest to, so in its own rice a scene looks exactly as it
was drawn, and every other palette gets the same picture in its own colours.

Light is another matter: a recoloured night is not a day. So each scene is
painted twice, for a dark and for a light palette, as the same place at another
hour: ``other`` says which colours change, and the scene adds what else is
there then (stars, rain, a moon with a nightcap).
"""

from __future__ import annotations

from ..palette import Palette
from ..schemes import find
from . import alley, caldera, canopy, cartoon, castle, cities, ferry, fireworks, fumetti, lagoon, landing, manor, net, party, pond, reading, shadow, sill, tasogare, terminals, tunnel, valley, vault, village, ward, yard
from .ink import Ink, Tint

# Each says what it is called (STYLE: id and name), which palettes it was painted in (HOME and, at the other hour, LATE)
# and, if there is something like brass in it, which colours are the same in every palette (KEEP)
DRAWN = (fumetti, cartoon, tasogare, shadow, fireworks, yard, village, net, landing, cities, canopy, lagoon, castle, caldera, pond, manor, ferry, sill, alley, vault, reading, terminals, ward, party, tunnel, valley)
STYLES = [s.STYLE for s in DRAWN]
SCENES = {s.STYLE[0]: (s, s.HOME, s.LATE) for s in DRAWN}


def draw(ctx, style: str, p: Palette, w: int, h: int, seed: int = 0) -> None:
    scene, home, late = SCENES[style]
    base = find(home)
    assert base is not None, home
    other = p.dark != base.dark
    scene.draw(Ink(ctx, Tint(p, late if other else home), scene.OTHER if other else None, getattr(scene, "KEEP", ())), w, h, seed)


def stamp(style: str) -> str:
    """What a picture depends on besides colours, seed and size: the fireworks have a year in them."""
    return str(fireworks.year()) if style == "fireworks" else ""
