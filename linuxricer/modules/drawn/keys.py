"""The buttons of a title bar: every look has a shape of its own.

A shape is a closed line around the middle of a box from -1 to 1. For something
wide, the path bar or a double button, it is cut in the middle and both halves
move apart, so a cat keeps its two ears and a ticket its four corners. GTK 4
gets them as pictures, GTK 3 the nearest thing a radius can say.
"""

from __future__ import annotations

import math
import re
from functools import lru_cache
from typing import Callable, Iterable

from ...core import color as C
from ...core.scenes.ink import Ink
from . import art
from .look import Key, Parts, Tones

Point = tuple[float, float]
TAU = 2 * math.pi
SIZE = 36  # of a button on the screen
END = 18  # how much of something wide is its end


# -------------------------------------------------------------------- lines
def _polar(r: Callable[[float], float], n: int = 180) -> list[Point]:
    """Starts at the top and goes round with the clock."""
    return [(r(a) * math.sin(a), -r(a) * math.cos(a)) for a in (i * TAU / n for i in range(n))]


def _box(tl: float, tr: float, br: float, bl: float) -> list[Point]:
    """A box with a radius for each corner. 1 is half its side."""
    out: list[Point] = []
    for x, y, r, start in ((1, -1, tr, 0), (1, 1, br, 1), (-1, 1, bl, 2), (-1, -1, tl, 3)):
        cx, cy = x * (1 - r), y * (1 - r)
        out += [(cx + r * math.sin(a), cy - r * math.cos(a)) for a in ((start + i / 12) * TAU / 4 for i in range(13))]
    return out


def _round(corners: Iterable[Point], r: float) -> list[Point]:
    """A convex shape, given with the clock, with every corner rounded by ``r``."""
    pts, out = list(corners), []
    for i, (x, y) in enumerate(pts):
        (ax, ay), (bx, by) = pts[i - 1], pts[(i + 1) % len(pts)]
        a0, a1 = math.atan2(y - ay, x - ax) - TAU / 4, math.atan2(by - y, bx - x) - TAU / 4
        while a1 < a0:
            a1 += TAU
        out += [(x + r * math.cos(a0 + (a1 - a0) * j / 10), y + r * math.sin(a0 + (a1 - a0) * j / 10)) for j in range(11)]
    return out


def _both(right: list[Point]) -> list[Point]:
    """The right half, from top to bottom, and the same on the left."""
    return right + [(-x, y) for x, y in reversed(right)]


def _heart(n: int = 90) -> list[Point]:
    pts = [(16 * math.sin(a) ** 3, -(13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a))) for a in (i * TAU / n for i in range(n))]
    return [(x / 16, (y - 2.5) / 14.5) for x, y in pts]


def _lily(a: float) -> float:
    off = abs((a - TAU * 0.13 + math.pi) % TAU - math.pi)  # a slit towards the upper right
    return 1.0 if off > 0.2 else 0.56 + 0.44 * (off / 0.2) ** 0.8


def _cloud(a: float) -> float:
    dx, dy, far = math.sin(a), -math.cos(a), 0.0
    for x, y, r in ((-0.55, 0.28, 0.45), (-0.3, -0.34, 0.5), (0.3, -0.42, 0.58), (0.56, 0.26, 0.44), (-0.18, 0.42, 0.42), (0.22, 0.42, 0.42)):
        on = x * dx + y * dy  # where the ray leaves this ball
        rest = r * r - (x * x + y * y - on * on)
        far = max(far, on + math.sqrt(rest)) if rest >= 0 else far
    return far


def _shell() -> list[Point]:
    fan = []
    for i in range(67):
        a = i * 1.98 / 66
        r = 0.86 + 0.14 * abs(math.cos(a * math.pi / 0.72)) ** 0.7  # one rib every 41 degrees, one of them at the top
        fan.append((r * math.sin(a), 0.02 - r * 1.02 * math.cos(a)))
    return _both(fan + [(0.36, 0.72), (0.56, 0.78), (0.5, 1.0)])


def _barrel() -> list[Point]:
    return _both([(0.42, -1), (0.42, -0.84), *((0.42 + 0.58 * math.sin(math.pi * i / 16) ** 0.6, -0.84 + 1.68 * i / 16) for i in range(1, 16)), (0.42, 0.84), (0.42, 1)])


def _cat() -> list[Point]:
    cheek = [(0.98 * math.cos(a), -0.12 + 1.08 * math.sin(a)) for a in (i * TAU / 4 / 14 for i in range(15))]
    return _both([(0.34, -0.72), (0.86, -1.0), *cheek])


def _balloon() -> list[Point]:
    pts = [((1 + 0.02 * math.sin(3 * a + 1)) * math.sin(a), -0.13 - (0.86 + 0.02 * math.sin(2 * a)) * math.cos(a)) for a in (i * TAU / 90 for i in range(90))]
    tail = [(-0.22, 0.7), (-0.74, 1.0), (-0.6, 0.55)]
    return _splice(pts, tail)


def _splice(pts: list[Point], tail: list[Point]) -> list[Point]:
    """Puts ``tail`` in place of what lies between its ends, at the bottom."""
    inside = [i for i, (x, y) in enumerate(pts) if y > 0 and tail[-1][0] < x < tail[0][0]]
    return pts[:inside[0]] + tail + pts[inside[-1] + 1:]


SHAPES: dict[str, Callable[[], list[Point]]] = {
    "disc": lambda: _polar(lambda a: 1),
    "seal": lambda: _polar(lambda a: 0.93 + 0.04 * math.sin(5 * a + 1) + 0.03 * math.sin(8 * a + 2)),
    "cookie": lambda: _polar(lambda a: 0.9 + 0.1 * abs(math.cos(6 * a)), 240),
    "cloud": lambda: _polar(_cloud, 240),
    "knob": lambda: _polar(lambda a: 0.965 + 0.035 * max(-1.0, min(1.0, 4 * math.cos(20 * a))), 480),
    "burst": lambda: [(r * math.sin(a), -r * math.cos(a)) for i in range(28) for a, r in ((i * TAU / 28, 0.83 if i % 2 else 1.0),)],
    "blossom": lambda: _polar(lambda a: 0.76 + 0.24 * abs(math.cos(2.5 * a)) ** 0.55 - 0.1 * math.exp(-(((a + TAU / 10) % (TAU / 5) - TAU / 10) / 0.09) ** 2), 300),
    "lily": lambda: _polar(_lily, 240),
    "hex": lambda: _round([(-0.5, -0.84), (0.5, -0.84), (0.9, 0), (0.5, 0.84), (-0.5, 0.84), (-0.9, 0)], 0.1),
    "octagon": lambda: _both([(0.46, -1), (1, -0.46), (1, 0.46), (0.46, 1)]),
    "chamfer": lambda: [(-0.42, -1), (1, -1), (1, 0.42), (0.42, 1), (-1, 1), (-1, -0.42)],
    "slant": lambda: _round([(-0.6, -0.86), (0.9, -0.86), (0.6, 0.86), (-0.9, 0.86)], 0.1),
    "leaf": lambda: _box(1.35, 0.06, 1.35, 0.06),
    "tomb": lambda: _both([(0.86 * math.sin(a), -0.14 - 0.86 * math.cos(a)) for a in (i * TAU / 4 / 14 for i in range(15))] + [(0.86, 0.7), (1, 0.7), (1, 1)]),
    "drop": lambda: _both([(0, -1), *((0.85 * math.cos(a), 0.15 + 0.85 * math.sin(a)) for a in (-0.83 + i * (0.83 + TAU / 4) / 20 for i in range(21)))]),
    "heart": _heart,
    "plectrum": lambda: _round([(-0.58, -0.56), (0.58, -0.56), (0, 0.6)], 0.4),
    "cat": _cat,
    "lantern": _barrel,
    "badge": lambda: _both([(0, -1), (0.36, -0.78), (0.74, -0.96), (0.98, -0.56), (0.86, -0.2), (0.93, 0.2), (0.72, 0.6), (0.34, 0.86), (0, 1)]),
    "rock": lambda: [(-0.5, -0.94), (0.36, -1), (0.94, -0.52), (1, 0.3), (0.52, 0.93), (-0.46, 1), (-1, 0.46), (-0.93, -0.42)],
    "ticket": lambda: _both([(0.62, -1), *((1 - 0.38 * math.cos(a), -1 + 0.38 * math.sin(a)) for a in (i * TAU / 4 / 8 for i in range(1, 8))), (1, -0.62),
                             (1, 0.62), *((1 - 0.38 * math.sin(a), 1 - 0.38 * math.cos(a)) for a in (i * TAU / 4 / 8 for i in range(1, 8))), (0.62, 1)]),
    "stairs": lambda: _both([(0.4, -1), (0.4, -0.7), (0.7, -0.7), (0.7, -0.4), (1, -0.4), (1, 0.4), (0.7, 0.4), (0.7, 0.7), (0.4, 0.7), (0.4, 1)]),
    "shell": _shell,
    "balloon": _balloon,
    "box": lambda: _box(0, 0, 0, 0),
    "soft": lambda: _box(0.4, 0.4, 0.4, 0.4),
    "wobble": lambda: _round([(-0.88, -0.8), (0.9, -0.9), (0.84, 0.88), (-0.92, 0.8)], 0.08),
    "ribbon": lambda: [(-1, -0.86), (1, -0.86), (0.66, 0), (1, 0.86), (-1, 0.86), (-0.66, 0)],
    "sign": lambda: [(-1, -0.86), (0.5, -0.86), (1, 0), (0.5, 0.86), (-1, 0.86)],
    "waves": lambda: _both([(0.6, -0.86), *((0.88 + 0.12 * math.sin(i * TAU / 16), -0.86 + 1.72 * i / 32) for i in range(33)), (0.6, 0.86)]),
}
# the nearest thing without pictures
RADIUS = {"slant": "3px", "leaf": "17px 3px 17px 3px", "tomb": "17px 17px 3px 3px", "drop": "17px 3px 17px 17px", "heart": "14px 14px 19px 19px", "plectrum": "9px 9px 19px 19px",
          "cat": "7px 7px 17px 17px", "lantern": "13px / 17px", "badge": "6px 6px 18px 18px", "rock": "9px 5px 12px 6px", "ticket": "0", "stairs": "5px", "box": "0", "soft": "8px",
          "octagon": "9px", "hex": "10px / 17px", "chamfer": "9px 0 9px 0", "shell": "17px 17px 8px 8px", "balloon": "17px 17px 17px 4px", "ribbon": "0", "sign": "3px 14px 14px 3px",
          "wobble": "3px", "waves": "8px"}


@lru_cache(maxsize=None)
def _line(shape: str) -> tuple[Point, ...]:
    return tuple(SHAPES[shape]())


def outline(shape: str, w: float, h: float, inset: float) -> list[Point]:
    """The line of a shape in a box of ``w`` by ``h``, ``inset`` pixels in from where it would touch."""
    r, apart = h / 2 - inset, (w - h) / 2
    pts = _line(shape)
    if apart <= 0:
        return [(w / 2 + x * r, h / 2 + y * r) for x, y in pts]
    out: list[Point] = []
    for i, (x, y) in enumerate(pts):
        before = pts[i - 1]
        if x and before[0] and (x > 0) != (before[0] > 0):  # over the middle: both halves get a point there
            mid = before[1] + (y - before[1]) * before[0] / (before[0] - x)
            out += [(w / 2 + math.copysign(apart, before[0]), h / 2 + mid * r), (w / 2 + math.copysign(apart, x), h / 2 + mid * r)]
        if x:
            out.append((w / 2 + x * r + math.copysign(apart, x), h / 2 + y * r))
        else:  # on it
            after = pts[(i + 1) % len(pts)][0]
            a, b = math.copysign(apart, before[0] or -after), math.copysign(apart, after or -before[0])
            out += [(w / 2 + a, h / 2 + y * r), (w / 2 + b, h / 2 + y * r)]
    return out


# ------------------------------------------------------------------- details
def _along(pts: list[Point], step: float) -> list[Point]:
    """Points at the same distance from each other along a closed line."""
    legs = [math.dist(a, b) for a, b in zip(pts, pts[1:] + pts[:1])]
    whole = sum(legs)
    n = max(3, round(whole / step))
    out, at, i = [], 0.0, 0
    for j in range(n):
        want = whole * j / n
        while at + legs[i] < want:
            at += legs[i]
            i += 1
        (ax, ay), (bx, by) = pts[i], pts[(i + 1) % len(pts)]
        f = (want - at) / legs[i] if legs[i] else 0
        out.append((ax + (bx - ax) * f, ay + (by - ay) * f))
    return out


def _details(k: Ink, key: Key, shape: str, w: float, h: float, fill: str, line: str) -> None:
    """What makes it that thing and not just its outline. All of it stays out of the middle, where the symbol is."""
    trim, wide, soft = key.trim, w > h, C.mix(fill, line, 0.45)
    cx, cy = w / 2, h / 2
    if trim == "ring":
        k.poly(*outline(shape, w, h, 3.6)).stroke(line, 0.8, 0.55)
    elif trim == "typed":  # the metal ring around the key of a typewriter
        k.poly(*outline(shape, w, h, 3.8)).stroke(soft, 1.1)
        if not wide:
            k.c.arc(cx, cy, h / 2 - 5.6, 0.5, 2.6)
            k.stroke(C.mix(fill, "#000000", 0.35), 1.4, 0.6)
    elif trim in ("icing", "beads"):
        for x, y in _along(outline(shape, w, h, 3.7), 3.6 if trim == "icing" else 2.9):
            if not wide or not END - 1 < x < w - END + 1:  # what is between the ends gets stretched
                k.dot(x, y, 0.95 if trim == "icing" else 0.75).fill(line, 0.95)
    elif trim == "neon":  # the glass of the tube, and its light
        k.poly(*outline(shape, w, h, 2.6)).stroke(line, 4.2, 0.22)
    elif trim == "shine":
        k.c.arc(END, h / 2, h / 2 - 4.6, 3.45, 4.35)
        k.stroke("#ffffff", 1.7, 0.6)
    elif trim == "edge":
        k.poly((1, h * 0.31), (4, h * 0.22), (4, h - 1), (1, h - 1)).fill(line)
    elif trim == "drips":
        for x, d in ((h * 0.27, 3.2), (h * 0.41, 1.2), (w - h * 0.36, 2.3)):
            k.c.move_to(x, h - 5)
            k.c.line_to(x, h - 4.4 + d)
            k.c.set_line_cap(1)
            k.stroke(line, 2.2)
            k.c.set_line_cap(0)
    if wide:
        return
    if trim == "vein":
        k.poly((5, h - 5), (cx - 7, cy + 7), close=False).stroke(line, 1.2, 0.8)
        k.poly((w - 5, 5), (cx + 7, cy - 7), close=False).stroke(line, 1.2, 0.8)
    elif trim == "rays":  # from the stalk of a lily pad
        for a in (1.7, 2.35, 3.0, 3.65, 4.3, 4.95, 5.6):
            k.poly((cx + 10 * math.cos(a - 0.9), cy + 10 * math.sin(a - 0.9)), (cx + 14.5 * math.cos(a - 0.9), cy + 14.5 * math.sin(a - 0.9)), close=False).stroke(line, 0.9, 0.7)
    elif trim == "ribs":
        for a in (-1.8, -1.08, -0.36, 0.36, 1.08, 1.8):  # between the ribs
            k.poly((cx + 10.2 * math.sin(a), cy - 10.2 * math.cos(a)), (cx + 14.4 * math.sin(a), cy - 14.6 * math.cos(a)), close=False).stroke(line, 1.1, 0.9)
    elif trim == "bands":  # bamboo of a paper lantern
        for y in (-9.6, 9.6):
            k.poly((cx - 11.4, cy + y), (cx + 11.4, cy + y), close=False).stroke(line, 0.9, 0.7)
    elif trim == "tick":  # where the knob points
        k.poly((cx, 3), (cx, 7), close=False).stroke(line, 2)
    elif trim == "crack":
        k.poly((w - 9, 1.5), (w - 8.4, 5), (w - 5.4, 6.6), (w - 4.8, 10), close=False).stroke(line, 1.2, 0.9)
        k.poly((4, h - 11), (7, h - 8), (7.4, h - 4), close=False).stroke(line, 1.2, 0.9)
    elif trim == "ears":
        for d in (-1, 1):
            k.poly((cx + d * 13.2, 4.2), (cx + d * 8.2, 6.4), (cx + d * 13.4, 9.6)).fill(line, 0.55)


# ------------------------------------------------------------------ pictures
def draw(key: Key, t: Tones, fill: str, line: str, wide: bool = False, down: bool = False) -> bytes:
    """One button, or the two ends of something wide and what is between them."""
    w, h, shape = 2 * END + 8 if wide else SIZE, SIZE, key.wide or key.shape if wide else key.shape
    surf, k = art.sheet(w, h)
    rim = key.weight / 2 + 0.4
    drop = 0.0
    if key.shadow:  # it lies above its shadow, and goes down when you press it
        drop = 2.6
        with k.at(drop if key.trim == "drips" else 0, drop):
            k.poly(*outline(shape, w, h, rim + drop / 2)).fill(t[key.shadow])
        k.c.translate(0, drop * 0.4 if down else -drop * 0.1)
        rim += drop / 2
    if key.trim == "neon":
        rim += 1.2
    k.poly(*outline(shape, w, h, rim)).fill(fill)
    if key.trim != "brackets":
        _details(k, key, shape, w, h, fill, line)
        if key.weight:
            k.poly(*outline(shape, w, h, rim)).stroke(line, key.weight)
    else:  # [ ]
        for x, d in ((2, 1), (w - 2, -1)):
            k.poly((x + d * 5, 2), (x, 2), (x, h - 2), (x + d * 5, h - 2), close=False).stroke(line, key.weight)
    return art.png(surf)


_ALPHA = re.compile(r"alpha\((#[0-9a-fA-F]{6}), ([\d.]+)\)")


def _colour(css: str, prop: str, under: str, which: int = 0) -> str:
    """The first colour a declaration mentions (or another one), on what lies under it."""
    m = re.search(rf"(?:^|;)\s*{prop}: ([^;]+);", css)
    if not m:
        return ""
    see = _ALPHA.search(m.group(1))
    if see:
        return C.mix(under, see.group(1), float(see.group(2)))
    hits = re.findall(r"#[0-9a-fA-F]{6}", m.group(1))
    return hits[which] if hits else ""


def faces(key: Key, p: Parts, t: Tones) -> dict[str, tuple[str, str]]:
    """(fill, line) of a button that waits, that is under the pointer and that is pressed, and of a field. They are the
    colours the look gives its plain buttons, so the words on them can be read on these too."""
    under = t["bg_alt"]
    fill = _colour(p["button"], "background", under, key.face) or t["surface"]
    line = t[key.line] if key.line else _colour(p["button"], "border", under) or t["border"]
    over = _colour(p["button_hover"], "background", under, key.face) or fill
    down = _colour(p["button_down"], "background", under, key.face) or over
    lit = _colour(p["button_hover"], "border-color", under) or (_colour(p["button_hover"], "color", under) if over == fill else "") or line
    pressed = t["accent"] if C.contrast(down, fill) < 1.25 else C.ensure_contrast(line, down, 1.6)
    seen = lambda col, least: C.ensure_contrast(col, under, least) if key.weight else col  # the shape is the point: it has to be seen
    return {"": (fill, seen(line, 2.4)), "hover": (over, seen(lit, 2.4)), "down": (down, pressed),
            "field": (t[key.field] if key.field else _colour(p["entry"], "background", under) or t["bg"], seen(_colour(p["entry"], "border", under) or line, 1.7))}


# --------------------------------------------------------------- style sheets
_ONE = "headerbar button.image-button:not(.star):not(.minimize):not(.maximize):not(.close)", "headerbar menubutton > button"
_WIDE = "headerbar splitbutton"
_FIELD = "headerbar .nautilus-pathbar, headerbar .nautilus-query-editor"


def gtk4(key: Key, p: Parts, t: Tones) -> str:
    f, out = faces(key, p, t), []
    x, y = key.nudge
    out.append(f"{', '.join(_ONE)} {{ border: none; border-radius: 0; box-shadow: none; margin: 0 1px; min-width: {SIZE - 10}px; min-height: {SIZE - 10}px; "
               f"padding: {5 + y}px {5 - x}px {5 - y}px {5 + x}px; }}")
    for state, when in (("", ("",)), ("hover", (":hover",)), ("down", (":active", ":checked"))):
        where = ", ".join(s + ("" if s.startswith("headerbar button") else ":not(.x)") + w for s in _ONE for w in when)
        out.append(f"{where} {{ background: {art.address(draw(key, t, *f[state], down=state == 'down'))} 50% 50% / {SIZE}px {SIZE}px no-repeat; box-shadow: none; }}")
        out.append(f"{', '.join(_WIDE + w for w in when)} {{ {_stretched(draw(key, t, *f[state], wide=True))} }}")
    words = C.ensure_contrast(_colour(p["entry"], "color", t["bg_alt"]) or t["fg"], f["field"][0], 7)
    out.append(f"{_FIELD} {{ {_stretched(draw(key, t, *f['field'], wide=True))} padding: 0 4px; color: {words}; }}")
    # Inside a double button both halves are plain, and so is what the path bar holds.
    plain = ":not(.x)" * 8
    out.append(f"headerbar splitbutton > button{plain}, headerbar splitbutton > menubutton > button{plain}, headerbar .nautilus-pathbar button{plain}, "
               f"headerbar .nautilus-query-editor button{plain} {{ background: none; margin: 0; }}")
    return "\n".join(out)


def _stretched(png: bytes) -> str:
    """GTK never paints the middle of a border image, so there is none: the upper half and the lower half meet."""
    return (f"background: none; border: 1px solid transparent; border-image: {art.address(png)} {SIZE} {2 * END} {SIZE} {2 * END} / 50% {END}px 50% {END}px stretch; "
            f"border-radius: 0; box-shadow: none; margin: 0 1px; min-height: {SIZE - 2}px;")


def radius(key: Key) -> str:
    return RADIUS.get(key.shape, "99px")


def shell(key: Key, t: Tones, fill: str, line: str, on: str) -> dict[str, bytes]:
    """The round buttons of the quick settings in GNOME."""
    line = C.ensure_contrast(line, fill, 2.4) if key.weight else line
    return {"key.png": draw(key, t, fill, line), "key-on.png": draw(key, t, on, C.ensure_contrast(line, on, 1.6))}
