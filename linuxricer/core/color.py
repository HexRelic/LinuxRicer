"""Small, dependency-free colour utilities.

All colours are handled as ``#RRGGBB`` strings at module boundaries. Helpers
convert to floats/ints for generators that need other notations.
"""

from __future__ import annotations

import colorsys
import re
from collections.abc import Iterator
from functools import lru_cache

HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


def is_hex(value: object) -> bool:
    return isinstance(value, str) and bool(HEX_RE.match(value))


def norm(value: str) -> str:
    """Normalise ``#abc``/``abc``/``#AABBCC``/``#AABBCCDD`` to ``#aabbcc``."""
    v = value.strip().lstrip("#")
    if len(v) == 3:
        v = "".join(c * 2 for c in v)
    if len(v) == 8:
        v = v[:6]
    if len(v) != 6 or not re.fullmatch(r"[0-9a-fA-F]{6}", v):
        raise ValueError(f"invalid colour: {value!r}")
    return "#" + v.lower()


def to_rgb(hex_: str) -> tuple[int, int, int]:
    h = norm(hex_)
    return int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)


def to_rgbf(hex_: str) -> tuple[float, float, float]:
    r, g, b = to_rgb(hex_)
    return r / 255.0, g / 255.0, b / 255.0


def from_rgb(r: float, g: float, b: float) -> str:
    def c(x: float) -> int:
        return max(0, min(255, int(round(x))))

    return f"#{c(r):02x}{c(g):02x}{c(b):02x}"


def from_rgbf(r: float, g: float, b: float) -> str:
    return from_rgb(r * 255, g * 255, b * 255)


def mix(a: str, b: str, t: float) -> str:
    """Linear blend: t=0 -> a, t=1 -> b."""
    ar, ag, ab = to_rgb(a)
    br, bg, bb = to_rgb(b)
    return from_rgb(ar + (br - ar) * t, ag + (bg - ag) * t, ab + (bb - ab) * t)


def near_hue(a: str, b: str, turn: float = 0.11) -> bool:
    """The same sort of colour, or one of them is as good as grey. Two others mix to mud: green and red give brown."""
    if any(max(c) - min(c) < 0.05 for c in (to_rgbf(a), to_rgbf(b))):
        return True
    d = abs(to_hls(a)[0] - to_hls(b)[0])
    return min(d, 1 - d) <= turn


def raised(bg: str, card: str, fg: str, t: float) -> str:
    """A surface between the page and a card: towards the card, or lighter in the page's own hue if the card is another colour."""
    return mix(bg, card if near_hue(bg, card) else mix(bg, fg, 0.1), t)


def to_hls(hex_: str) -> tuple[float, float, float]:
    return colorsys.rgb_to_hls(*to_rgbf(hex_))


def from_hls(h: float, l: float, s: float) -> str:
    return from_rgbf(*colorsys.hls_to_rgb(h % 1.0, max(0.0, min(1.0, l)), max(0.0, min(1.0, s))))


def lighten(hex_: str, amount: float) -> str:
    h, l, s = to_hls(hex_)
    return from_hls(h, l + amount, s)


def darken(hex_: str, amount: float) -> str:
    return lighten(hex_, -amount)


def saturate(hex_: str, amount: float) -> str:
    h, l, s = to_hls(hex_)
    return from_hls(h, l, s + amount)


def shift(hex_: str, amount: float, dark: bool) -> str:
    """Move a colour away from the background direction (lighter on dark themes)."""
    return lighten(hex_, amount if dark else -amount)


def _lin(c: float) -> float:
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def luminance(hex_: str) -> float:
    r, g, b = to_rgbf(hex_)
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def contrast(a: str, b: str) -> float:
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def is_dark(hex_: str) -> bool:
    return luminance(hex_) < 0.22


def best_fg(bg: str, light: str = "#ffffff", dark: str = "#000000") -> str:
    return light if contrast(bg, light) >= contrast(bg, dark) else dark


def ensure_contrast(fg: str, bg: str, ratio: float = 4.5) -> str:
    """Nudge ``fg`` lighter/darker until it reaches ``ratio`` against ``bg``."""
    out = fg
    direction = 1 if is_dark(bg) else -1
    for _ in range(40):
        if contrast(out, bg) >= ratio:
            return out
        out = lighten(out, 0.025 * direction)
    return out


# What is picked has to be seen: 3 is what WCAG asks between a part of a screen and what lies next to it (1.4.11).
SEEN = 3.0


def _marker(hex_: str, bg: str) -> bool:
    """A highlighter on paper: hardly darker than the page, and nobody misses it."""
    _h, l, s = to_hls(hex_)
    return not is_dark(bg) and s * (1 - abs(2 * l - 1)) > 0.45 and contrast(hex_, bg) >= 1.25


def seen(hex_: str, bg: str) -> bool:
    """Does a patch of this colour stand out from the ground it lies on?"""
    return contrast(hex_, bg) >= SEEN or _marker(hex_, bg)


def _away(hex_: str, bg: str) -> Iterator[str]:
    """The colour itself, then ever further away from the ground, in its own hue."""
    step = 0.01 if is_dark(bg) else -0.01
    return (lighten(hex_, i * step) for i in range(100))


@lru_cache(maxsize=512)
def picked(ground: str, bg: str, fg: str, accent: str) -> tuple[str, str]:
    """What lies behind selected words, and the words. ``ground`` is the wish of a palette: it is kept if it can be seen,
    or gets stronger until it can. Where the words of the palette can't be read on that, it is the accent."""
    for x in _away(ground, bg):
        if seen(x, bg):
            if contrast(fg, x) >= 4.5:
                return x, fg
            break
    for x in _away(accent, bg):
        if seen(x, bg):
            words = next((w for w in (bg, fg, "#ffffff", "#000000") if contrast(w, x) >= 4.5), None)
            if words:
                return x, words
    return fg, bg


@lru_cache(maxsize=512)
def tinted(ground: str, bg: str, fg: str) -> str:
    """What lies behind words that keep the colours they have, such as code in an editor: as strong as they allow."""
    goal, least = (2.2 if is_dark(bg) else 1.6), min(4.5, 0.62 * contrast(fg, bg))
    out = ground
    for x in _away(ground, bg):
        if contrast(fg, x) < least and contrast(x, bg) > contrast(out, bg):
            break
        out = x
        if contrast(x, bg) >= goal or _marker(x, bg):
            break
    return out


def firmer(hex_: str, tint: str, bg: str) -> str:
    """Of two grounds the one that is further away from the background; the first if they are as good as each other."""
    return hex_ if contrast(hex_, bg) >= contrast(tint, bg) - 0.05 else tint


def rgba(hex_: str, alpha: float) -> str:
    r, g, b = to_rgb(hex_)
    return f"rgba({r}, {g}, {b}, {alpha:.2f})"


def hex_alpha(hex_: str, alpha: float) -> str:
    """``#rrggbbaa`` notation."""
    return norm(hex_) + f"{max(0, min(255, int(round(alpha * 255)))):02x}"


def bare(hex_: str) -> str:
    return norm(hex_)[1:]


def distance(a: str, b: str) -> float:
    ar, ag, ab = to_rgb(a)
    br, bg, bb = to_rgb(b)
    # "redmean" perceptual approximation
    rm = (ar + br) / 2
    return (((512 + rm) * (ar - br) ** 2) / 256 + 4 * (ag - bg) ** 2 + ((767 - rm) * (ab - bb) ** 2) / 256) ** 0.5


def nearest_index(target: str, options: list[str]) -> int:
    best, best_d = 0, float("inf")
    for i, o in enumerate(options):
        d = distance(target, o)
        if d < best_d:
            best, best_d = i, d
    return best


def lit(col: str, light: float, most: float = 1.0) -> str:
    """The same hue, this light, and no more colourful than ``most``."""
    h, _l, s = to_hls(col)
    return from_hls(h, light, min(s, most))
