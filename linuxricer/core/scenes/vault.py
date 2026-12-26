"""Hall 27. Rows and rows of boxes, and something large under a tarpaulin that is certainly a weather balloon. The guard has a torch
and no idea. In the morning the doors are open, the tarpaulin is on the floor, and there is a small dot in the sky."""

from __future__ import annotations

import math

import cairo

from .bits import cloud, ridge, words
from .ink import TAU, Ink, dice

STYLE = ("vault", "The warehouse that isn't there")
HOME, LATE = "Redacted", "Redacted (Light)"
DARK, HALL, HALL2, FLOOR, FLOOR2, STEEL, BOX, BOX2, BOX3, LABEL, RED, GLOW, TARP, TARP2, FIG, BEAM = (
    "#0c0d0c", "#1c1e1c", "#2b2e2b", "#161715", "#2a2b27", "#3b3f3c", "#8a6d42", "#6f5633", "#a5865a", "#d9d2bd", "#e81c1c", "#7fe0c8", "#4c5a52", "#2f3a35", "#080908", "#fff0c4")
LAMP, YELLOW = "#ffe9b8", "#c9a13c"
OTHER = {"light": "day", DARK: "#cbbf9f", HALL: "#ddd2b6", HALL2: "#efe7d0", FLOOR: "#c4b795", FLOOR2: "#e9dfc4", STEEL: "#7d7a6d", BOX: "#c39d63", BOX2: "#a98350", BOX3: "#dab980", LABEL: "#fffaf0", FIG: "#2b2a26", TARP: "#7f9185", TARP2: "#5b6b61", GLOW: "#5fb3ac"}


def draw(k: Ink, w: int, h: int, seed: int = 0) -> None:
    roll, s, c = dice(1027 + seed * 5), min(w, h), k.c
    vx, vy, f = w * 0.50, h * 0.400, s * 0.90
    side = w / s * 0.98  # how wide the hall is

    def at(x: float, y: float, z: float) -> tuple[float, float]:
        return vx + x * f / z, vy + y * f / z

    low, high, far = 1.0, -1.9, 7.0
    k.shade(cairo.LinearGradient(0, 0, 0, h), [(0, DARK), (0.4, HALL), (1, FLOOR)])
    c.paint()
    x0, y0 = at(-side * 1.4, high, far)
    x1, y1 = at(side * 1.4, low, far)
    # the floor
    k.poly(at(-side * 1.4, low, far), at(side * 1.4, low, far), (w * 1.4, h), (w * 1.4, h * 1.2), (-w * 0.4, h * 1.2), (-w * 0.4, h))
    k.shade(cairo.LinearGradient(0, y1, 0, h), [(0, FLOOR2), (1, FLOOR)])
    c.fill()
    for z in (1.25, 1.6, 2.1, 2.8, 3.8, 5.2):  # its joints
        k.line(*at(-side * 1.4, low, z), *at(side * 1.4, low, z)).stroke(DARK, s * 0.0022 / z ** 0.5, 0.45)
    for x in (-0.62, 0.62):  # where to walk
        k.poly(at(x - 0.022, low, 1.05), at(x + 0.022, low, 1.05), at(x + 0.022, low, far), at(x - 0.022, low, far)).fill(YELLOW, 0.8)
    _back(k, roll, w, h, s, x0, y0, x1, y1)
    # the roof
    for z in (6.0, 4.6, 3.5, 2.7, 2.05):
        a, b = at(-side * 1.4, high * 0.93, z), at(side * 1.4, high * 0.93, z)
        k.line(*a, *b).stroke(STEEL, s * 0.020 / z)
        k.line(a[0], a[1] + s * 0.10 / z, b[0], b[1] + s * 0.10 / z).stroke(STEEL, s * 0.012 / z)
        for i in range(24):
            p = a[0] + (b[0] - a[0]) * i / 24
            q = a[0] + (b[0] - a[0]) * (i + 1) / 24
            k.line(p, a[1] + (s * 0.10 / z if i % 2 else 0), q, a[1] + (0 if i % 2 else s * 0.10 / z)).stroke(STEEL, s * 0.007 / z)
    for z in (5.2, 3.6, 2.45):
        for x in (-0.95, 0.95) if z > 3 else (-0.72, 0.72):
            _light(k, *at(x, high * 0.80, z), s * 0.30 / z, at(x, low, z)[1], s)
    for d in (-1, 1):
        _racks(k, roll, at, d * side * 0.86, low, s, d)
    if not k.other:
        _thing(k, *at(0.0, low, 2.75), s * 0.88, s)
        _guard(k, w, h, s, at)
    else:
        _gone(k, *at(0.0, low, 2.75), s * 0.88, s)
        _sweeper(k, w * 0.300, h * 0.925, s * 0.40)
    k.shade(cairo.RadialGradient(vx, h * 0.52, h * 0.38, vx, h * 0.52, w * 0.68), [(0, DARK, 0), (1, DARK, 0.88 if not k.other else 0.38)])
    c.paint()


def _light(k: Ink, x: float, y: float, u: float, ground: float, s: float) -> None:
    k.line(x, 0, x, y).stroke(STEEL, u * 0.05)
    if not k.other:
        with k.adding():
            k.poly((x - u * 0.26, y), (x + u * 0.26, y), (x + u * 1.6, ground), (x - u * 1.6, ground))
            k.shade(cairo.LinearGradient(0, y, 0, ground), [(0, LAMP, 0.34), (1, LAMP, 0.02)])
            k.c.fill()
            with k.at(x, ground, 1, 0.20):
                k.glow(0, 0, u * 1.9, LAMP, 0.30)
        k.glow(x, y + u * 0.08, u * 0.9, LAMP, 0.7, light=True)
    k.svg(f"M{x - u * .08} {y - u * .30}L{x + u * .08} {y - u * .30}C{x + u * .12} {y - u * .14} {x + u * .30} {y - u * .10} {x + u * .34} {y + u * .04}L{x - u * .34} {y + u * .04}C{x - u * .30} {y - u * .10} {x - u * .12} {y - u * .14} {x - u * .08} {y - u * .30}Z").fill(STEEL)
    k.oval(x, y + u * 0.05, u * 0.24, u * 0.06).fill(LAMP if not k.other else LABEL)


def _racks(k: Ink, roll, at, x: float, low: float, s: float, d: int) -> None:
    """A wall of boxes, from the far end to the near one."""
    n, levels = 17, 6
    zs = [6.9 - 5.9 * (i / n) ** 0.80 for i in range(n + 1)]
    top = -1.55
    for i in range(n):
        z0, z1 = zs[i], zs[i + 1]
        near = i / n
        if z1 < 0.72:
            break
        k.poly(at(x, top, z0), at(x, top, z1), at(x, low, z1), at(x, low, z0)).fill(DARK)
        for j in range(levels):
            y0 = top + (low - top) * j / levels
            y1 = top + (low - top) * (j + 1) / levels
            cells = 2
            for q in range(cells):
                if roll() < 0.10:
                    continue
                a, b = z0 + (z1 - z0) * (q + 0.07) / cells, z0 + (z1 - z0) * (q + 0.93) / cells
                tall = y0 + (y1 - y0) * (0.16 + 0.30 * roll() ** 2)
                foot = y1 - (y1 - y0) * 0.07
                col = k.mix((BOX, BOX2, BOX3, BOX, BOX2)[int(roll() * 5)], DARK, (0.78 - near * 0.42 + 0.10 * roll()) if not k.other else 0.26 - near * 0.2)
                k.poly(at(x, tall, a), at(x, tall, b), at(x, foot, b), at(x, foot, a)).fill(col)
                lid = tall + (foot - tall) * 0.20
                k.line(*at(x, lid, a), *at(x, lid, b)).stroke(DARK, s * 0.0016, 0.5)
                m0, m1 = a + (b - a) * 0.28, a + (b - a) * 0.72
                t0, t1 = tall + (foot - tall) * 0.40, tall + (foot - tall) * 0.74
                what = roll()
                k.poly(at(x, t0, m0), at(x, t0, m1), at(x, t1, m1), at(x, t1, m0)).fill(k.mix(LABEL, DARK, 0.62 - near * 0.40 if not k.other else 0.1))
                e0, e1 = t0 + (t1 - t0) * 0.30, t0 + (t1 - t0) * 0.68
                k.poly(at(x, e0, m0 + (m1 - m0) * 0.12), at(x, e0, m1 - (m1 - m0) * 0.2), at(x, e1, m1 - (m1 - m0) * 0.2), at(x, e1, m0 + (m1 - m0) * 0.12)).fill(RED if what < 0.10 else FIG, 0.9)
            k.line(*at(x, y1, z0), *at(x, y1, z1)).stroke(STEEL, s * 0.010 / z1)
        k.line(*at(x, top - 0.05, z1), *at(x, low, z1)).stroke(STEEL, s * 0.016 / z1)
        if i % 4 == 1 and i > 2:  # aisle signs
            px, py = at(x - d * 0.02, top + 0.10, z1)
            u = s * 0.12 / z1
            k.box(px - d * u * 0.9 - u * 0.75, py - u, u * 1.5, u * 1.3).fill(STEEL)
            k.box(px - d * u * 0.9 - u * 0.66, py - u * 0.91, u * 1.32, u * 1.12).stroke(YELLOW, u * 0.05)
            path, long = words("ABCDEFG"[i // 4 % 7] + str(1 + (i // 4) * 2 + (d > 0)), u * 0.62)
            with k.at(px - d * u * 0.9 - long / 2, py - u * 0.66):
                k.round().svg(path).stroke(LABEL, u * 0.11)


def _back(k: Ink, roll, w: float, h: float, s: float, x0: float, y0: float, x1: float, y1: float) -> None:
    c = k.c
    k.box(x0, y0, x1 - x0, y1 - y0).fill(HALL2)
    n = 34
    for i in range(n):
        x = x0 + (x1 - x0) * i / n
        k.line(x, y0, x, y1).stroke(HALL, s * 0.0016)
    dx0, dx1, dy = w * 0.5 - s * 0.155, w * 0.5 + s * 0.155, y1 - s * 0.205
    if k.other:
        c.rectangle(dx0, dy, dx1 - dx0, y1 - dy)
        with k.inside():
            k.shade(cairo.LinearGradient(0, dy, 0, y1), [(0, "#8fc7e0"), (0.75, "#e6f1ea"), (1, "#f6e9c6")])
            c.paint()
            cloud(k, roll, dx0 + s * 0.07, dy + s * 0.055, s * 0.050, "#ffffff", 0.95)
            line = ridge(roll, dx0, dx1, y1 - s * 0.030, y1 - s * 0.042, s * 0.03)
            k.poly((dx0, y1), *line, (dx1, y1)).fill("#c98f5c")
            _saucer(k, dx0 + s * 0.225, dy + s * 0.060, s * 0.030)
            for i in range(5):  # it left in a hurry
                k.dot(dx0 + s * (0.205 - i * 0.020), dy + s * (0.072 + i * 0.014), s * 0.0024).fill("#ffffff", 0.9 - i * 0.14)
        for a, b in ((dx0 - s * 0.085, dx0), (dx1, dx1 + s * 0.085)):
            k.box(a, dy, b - a, y1 - dy).fill(STEEL)
            for i in range(4):
                k.box(a + s * 0.006, dy + s * 0.008 + i * (y1 - dy) / 4, b - a - s * 0.012, (y1 - dy) / 4 - s * 0.012).stroke(HALL, s * 0.002)
    else:
        k.box(dx0, dy, dx1 - dx0, y1 - dy).fill(STEEL)
        for i in range(-3, 9):  # do not
            u = (dx1 - dx0) / 8
            k.box(dx0, y1 - s * 0.028, dx1 - dx0, s * 0.028)
            with k.inside():
                k.poly((dx0 + i * u, y1), (dx0 + i * u + u * 0.5, y1), (dx0 + i * u + u, y1 - s * 0.028), (dx0 + i * u + u * 0.5, y1 - s * 0.028)).fill(YELLOW)
        k.line((dx0 + dx1) / 2, dy, (dx0 + dx1) / 2, y1 - s * 0.028).stroke(DARK, s * 0.003)
        for i in range(1, 4):
            k.line(dx0, dy + (y1 - dy) * i / 4.6, dx1, dy + (y1 - dy) * i / 4.6).stroke(DARK, s * 0.0014, 0.6)
    text, long = words("HALL 27", s * 0.034)
    with k.at(w * 0.5 - long / 2, dy - s * 0.060):
        k.round().svg(text).stroke(LABEL if not k.other else FIG, s * 0.0056, 0.9)
    if not k.other:
        for x in (dx0 - s * 0.020, dx1 + s * 0.020):
            k.glow(x, dy - s * 0.010, s * 0.050, RED, 0.8, light=True)
            k.dot(x, dy - s * 0.010, s * 0.006).fill(RED)


def _saucer(k: Ink, x: float, y: float, u: float, turn: float = -0.22) -> None:
    with k.at(x, y, u, turn=turn):
        k.svg("M-.34 -.10C-.32 -.52 .32 -.52 .34 -.10Z").fill(GLOW)
        k.svg("M-1 0C-.7 -.20 .7 -.20 1 0C.7 .22 -.7 .22 -1 0Z").fill(STEEL)
        for q in (-0.55, -0.2, 0.2, 0.55):
            k.dot(q, 0.06, 0.055).fill(LAMP)


def _tarp(u: float) -> str:
    """Whatever it is, it is wide, it is round, and it has something on top."""
    return ("M-1.02 -.40C-.98 -.52 -.66 -.57 -.44 -.60C-.38 -.80 -.22 -.90 0 -.90C.22 -.90 .38 -.80 .44 -.60C.66 -.57 .98 -.52 1.02 -.40C1.05 -.32 1.02 -.24 1.04 -.13"
            "Q.95 -.19 .86 -.10Q.76 -.17 .66 -.075Q.54 -.15 .42 -.06Q.30 -.13 .16 -.05Q.02 -.12 -.12 -.05Q-.26 -.13 -.40 -.06Q-.53 -.15 -.65 -.075Q-.76 -.17 -.86 -.10Q-.95 -.19 -1.04 -.13C-1.02 -.24 -1.05 -.32 -1.02 -.40Z")


def _thing(k: Ink, x: float, y: float, u: float, s: float) -> None:
    u *= 0.40
    with k.at(x, y, 1, 0.24):  # it shines on the floor. Balloons do that.
        k.glow(0, 0, u * 1.75, GLOW, 0.95, light=True)
    with k.at(x, y, u):
        k.round()
        for q in (-0.62, 0.62):  # what it stands on
            k.poly((q - 0.10, -0.10), (q + 0.10, -0.10), (q + 0.16, 0.05), (q - 0.16, 0.05)).fill(FIG)
        for i in range(13):
            q = -0.90 + i * 0.15
            k.glow(q, -0.09, 0.13, GLOW, 0.9, light=True)
            k.dot(q, -0.09 + 0.02 * math.cos(q * 2), 0.024).fill("#effff9")
        d = _tarp(u)
        k.svg(d).fill(TARP)
        k.svg(d)
        with k.inside():
            k.shade(cairo.LinearGradient(-1, 0, 1, 0), [(0, TARP2, 0.95), (0.30, TARP2, 0), (0.62, TARP2, 0.10), (1, DARK, 0.85)])
            k.c.paint()
            for a, b, e in ((-0.36, -0.62, -0.10), (-0.20, -0.30, -0.06), (0.02, 0.03, -0.05), (0.22, 0.34, -0.06), (0.38, 0.64, -0.10), (-0.44, -0.90, -0.12), (0.44, 0.92, -0.12)):
                k.svg(f"M{a} -.62C{a * 1.1} -.50 {b} -.40 {b} {e}L{b + .055} {e - .02}C{b + .03} -.40 {a * 1.1 + .02} -.50 {a + .015} -.62Z").fill(DARK, 0.42)
            k.svg("M-.44 -.60C-.20 -.52 .20 -.52 .44 -.60").stroke(DARK, 0.022, 0.55)
            k.shade(cairo.LinearGradient(0, -0.26, 0, -0.04), [(0, GLOW, 0), (1, GLOW, 0.55)])
            k.c.paint()
        for a, b in ((-0.52, -0.545), (0.52, -0.545)):  # ropes
            k.svg(f"M{a} {b}Q{a * 1.5} -.42 {a * 1.62} .04").stroke(BOX3, 0.018)
        with k.at(0.02, -0.36, turn=-0.03):  # it says so here
            k.box(-0.27, -0.085, 0.54, 0.17).fill(LABEL)
            text, long = words("BALLOON", 0.074, gap=0.30)
            with k.at(-long / 2, -0.037):
                k.svg(text).stroke(RED, 0.015)


def _guard(k: Ink, w: float, h: float, s: float, at) -> None:
    """Night shift."""
    x, y, u = w * 0.225, h * 0.955, s * 0.46
    hx, hy = x + u * 0.265, y - u * 0.555
    tx, ty = w * 0.470, h * 0.560
    a, r = math.atan2(ty - hy, tx - hx), s * 0.115
    px, py = -math.sin(a) * r, math.cos(a) * r
    with k.adding():
        k.c.push_group()  # the beam and its spot are one light
        k.poly((hx, hy - s * 0.006), (hx, hy + s * 0.006), (tx + px, ty + py), (tx - px, ty - py))
        k.shade(cairo.LinearGradient(hx, hy, tx, ty), [(0, BEAM, 0.62), (1, BEAM, 0.14)])
        k.c.fill()
        k.oval(tx, ty, s * 0.092, s * 0.122, a)
        k.shade(cairo.RadialGradient(tx, ty, 0, tx, ty, s * 0.125), [(0, BEAM, 0.62), (0.75, BEAM, 0.40), (1, BEAM, 0.12)])
        k.c.set_operator(cairo.OPERATOR_SOURCE)
        k.c.fill()
        k.c.pop_group_to_source()
        k.c.paint()
    k.oval(x - u * 0.06, y, u * 0.30, u * 0.030).fill(DARK, 0.8)
    with k.at(x, y, u):
        k.round()
        k.svg("M-.115 -.42L-.13 -.02L-.17 0L-.04 0L-.015 -.40ZM.0 -.42L.03 -.02L.0 0L.13 0L.095 -.42Z").fill(FIG)
        k.svg("M-.13 -.74C-.16 -.66 -.15 -.50 -.135 -.38L.115 -.38C.13 -.52 .13 -.66 .09 -.74Q-.02 -.79 -.13 -.74Z").fill(FIG)
        k.line(0.05, -0.70, 0.13, -0.57).line(0.13, -0.57, 0.235, -0.555).stroke(FIG, 0.062)
        k.line(-0.10, -0.70, -0.165, -0.55).line(-0.165, -0.55, -0.14, -0.42).stroke(FIG, 0.060)
        k.dot(-0.01, -0.855, 0.075).fill(FIG)
        k.svg("M-.095 -.875C-.09 -.955 .06 -.96 .075 -.885L.135 -.862L.07 -.858Z").fill(FIG)
        k.box(0.215, -0.578, 0.060, 0.040, 0.008).fill(STEEL)
        k.svg("M.075 -.885L.135 -.862M.066 -.86C.07 -.82 .05 -.79 .03 -.782M.09 -.74C.125 -.68 .13 -.60 .12 -.50M.05 -.735L.115 -.60L.20 -.59").stroke(BEAM, 0.007, 0.75)
        k.box(-0.13, -0.43, 0.24, 0.026).fill(STEEL)
        k.svg("M-.10 -.42C-.12 -.36 -.08 -.33 -.06 -.37").stroke(YELLOW, 0.010)
    k.glow(hx + s * 0.004, hy, s * 0.045, BEAM, 0.95, light=True)


def _gone(k: Ink, x: float, y: float, u: float, s: float) -> None:
    """The stand, the tarpaulin, the label, a ring of soot. Nobody is to mention it."""
    u *= 0.40
    with k.at(x, y - s * 0.004, 1, 0.20):
        k.glow(0, 0, u * 1.25, FIG, 0.40)
        k.dot(0, 0, u * 0.86).stroke(FIG, u * 0.05, 0.42)
    with k.at(x, y, u):
        k.round()
        for q in (-0.62, 0.62):
            k.poly((q - 0.10, -0.12), (q + 0.10, -0.12), (q + 0.16, 0.05), (q - 0.16, 0.05)).fill(STEEL)
            k.box(q - 0.12, -0.16, 0.24, 0.045).fill(FIG)
        d = "M.10 .16C.02 .02 .22 -.08 .36 -.04C.40 -.18 .62 -.22 .74 -.10C.92 -.16 1.14 -.06 1.16 .06C1.34 .08 1.44 .18 1.36 .25C1.10 .31 .40 .32 .10 .25C.02 .23 .04 .19 .10 .16Z"
        k.svg(d).fill(TARP, keep=True)
        with k.inside():
            for a in ("M.36 -.04C.44 .06 .40 .16 .30 .28", "M.74 -.10C.70 .04 .82 .14 .76 .30", "M1.16 .06C1.04 .10 1.06 .22 1.12 .30", "M.52 -.14C.58 .02 .52 .10 .56 .20"):
                k.svg(a).stroke(TARP2, 0.055)
        with k.at(0.62, 0.17, turn=0.16):
            k.box(-0.24, -0.07, 0.48, 0.14).fill(LABEL)
            text, long = words("BALLOON", 0.064, gap=0.30)
            with k.at(-long / 2, -0.032):
                k.svg(text).stroke(RED, 0.013)
        for q, z in ((-0.62, 0.04), (0.10, 0.30)):
            k.svg(f"M{q} {z}C{q + .10} {z + .10} {q - .22} {z + .08} {q - .20} {z + .16}").stroke(BOX3, 0.022)


def _sweeper(k: Ink, x: float, y: float, u: float) -> None:
    """Somebody has to."""
    k.oval(x + u * 0.05, y, u * 0.34, u * 0.028).fill(FIG, 0.25)
    with k.at(x, y, u):
        k.round()
        k.line(0.075, -0.80, 0.33, -0.05).stroke(BOX2, 0.022)
        k.svg("M.27 -.075L.38 -.095L.44 0L.27 .005Z").fill(YELLOW)
        for i in range(4):
            k.line(0.305 + i * 0.028, -0.05, 0.31 + i * 0.034, 0).stroke(BOX2, 0.007)
        coat = "#4d6b7a"
        k.svg("M-.12 -.42L-.13 -.02L-.15 0L-.02 0L-.01 -.40ZM0 -.42L.045 -.02L.04 0L.165 0L.10 -.42Z").fill(coat)
        k.svg("M-.14 -.74C-.17 -.64 -.16 -.50 -.145 -.38L.115 -.38C.13 -.52 .13 -.66 .09 -.74Q-.02 -.79 -.14 -.74Z").fill(coat)
        k.line(0.05, -0.70, 0.17, -0.62).line(-0.09, -0.68, -0.04, -0.52).line(-0.04, -0.52, 0.18, -0.50).stroke(coat, 0.062)
        k.line(-0.10, -0.60, 0.0, -0.58).stroke(LABEL, 0.012, 0.6)
        for a, b in ((0.155, -0.625), (0.195, -0.505)):
            k.dot(a, b, 0.032).fill("#b98a62")
        k.dot(-0.01, -0.855, 0.078).fill("#b98a62")
        k.svg("M-.10 -.875C-.10 -.96 .06 -.97 .075 -.885L.14 -.865L.07 -.858Z").fill(RED)
        k.line(0.025, -0.80, 0.055, -0.80).stroke(FIG, 0.010)
        k.dot(0.035, -0.855, 0.010).fill(FIG)
    for i in range(9):  # what falls off a balloon
        a = 0.40 + (i * 0.37) % 0.30
        k.poly((x + u * a, y + u * (0.01 - (i % 3) * 0.02)), (x + u * (a + 0.012), y - u * 0.012 * (i % 3)), (x + u * (a + 0.020), y + u * 0.012)).fill(GLOW)
    for r in (0, TAU / 2):
        k.dot(x + u * 0.52 + math.cos(r) * u * 0.03, y - u * 0.06, u * 0.006).fill(LABEL)
