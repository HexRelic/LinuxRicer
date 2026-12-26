"""The drawn looks: Fumetti, Cartoon, Anime, Shadow puppets, Fireworks and the ones after them.

A look is one class (look.py says what is in it, looks/ has them all). The
other modules here know a toolkit each and put a look on it: css.py the style
sheets of GTK, Firefox, Obsidian, Waybar, Wofi and GNOME Shell, plates.py the
pictures behind the shell's menus, lines.py prompts and the tmux bar, icons.py
folders and files, apps.py app icons, borders.py Xfwm4, screens.py launchers
and lock screens. art.py, stamp.py, shapes.py and signs.py are drawing tools.

Every colour comes from the palette, so a look works with any rice.
"""

from __future__ import annotations

from string import Template
from typing import Any, Callable

from ...core import color as C
from ...core.state import DRAWN
from ..base import Option, by_flavor
from .look import Look, Parts
from .looks import LOOKS

CHOICES = [(k, LOOKS[k].name) for k in DRAWN]


def by_look(default: Any, **others: Any) -> Callable:
    """Default of an option that has a choice for each drawn look; the other characters as in by_flavor()."""
    return by_flavor(default, **{k: k for k in DRAWN}, **others)


def by_trait(trait: str, default: Any, **others: Any) -> Callable:
    """Default of an option whose value every drawn look names itself (``Look.tabs``, ``Look.motion``)."""
    return by_flavor(default, **{k: getattr(LOOKS[k], trait) for k in DRAWN}, **others)


def look_option(subtitle: str) -> Option:
    return Option("look", "Drawn look", "choice", by_look("none"), choices=[("none", "None"), *CHOICES], subtitle=subtitle)


def _vivid(col: str) -> bool:
    _h, l, s = C.to_hls(col)
    return s * (1 - abs(2 * l - 1)) > 0.45


def tones(look: str, c: dict[str, str], dark: bool) -> dict[str, str]:
    """The colours a look is drawn with, by what they are in the picture."""
    marker = c["pick"] if _vivid(c["pick"]) else C.ensure_contrast(c["yellow"], c["bg"], 1.6)
    t = {k: c[k] for k in ("bg", "bg_alt", "surface", "border", "fg", "muted", "accent", "accent_fg", "accent2", "accent2_fg", "red", "green",
                           "yellow", "blue", "magenta", "cyan", "bg_deep")}
    t.update(marker=marker, on_marker=C.best_fg(marker, "#ffffff", "#000000" if dark else c["fg"]), red_fg=C.best_fg(c["red"]), night=C.mix(c["bg_alt"], "#000000", 0.35),
             pick=c["pick"])
    LOOKS[look].tones(t, c, dark)
    return t


def parts(look: str, c: dict[str, str], dark: bool, pictures: bool = True) -> Parts:
    """How each part of a window is drawn in this look, ready to put behind a selector. ``pictures``: also with what
    needs pictures inside the style sheet."""
    k, t = LOOKS[look], tones(look, c, dark)
    t.update(k.pictures(t))
    own = {**k.parts, **{n: f"{k.parts.get(n, '')} {v}" for n, v in k.parts4.items()}} if pictures else k.parts
    return {n: Template(" ".join(v.split())).substitute(t) for n, v in own.items()}


__all__ = ["CHOICES", "DRAWN", "LOOKS", "Look", "Parts", "by_look", "look_option", "parts", "tones"]
