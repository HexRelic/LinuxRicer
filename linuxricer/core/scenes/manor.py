"""The house at the end of the road, and three children who have dared each other to ring. By day it is only an old house:
the ghosts hang on the washing line, and the cat has the pumpkins to itself."""

from __future__ import annotations

import math

import cairo

from .bits import bat, bird, cloud, land, mist, ridge, stars, tree
from .ink import TAU, Ink, dice

STYLE = ("manor", "Trick or treat")
HOME, LATE = "Halloween", "Halloween (Light)"
SKY, DUSK, LOW, MOON, HALO, FAR, HILL, GROUND, WOOD, WOOD2, ROOF, BLACK = "#17101f", "#352347", "#7a4260", "#ffe3a0", "#f7a24c", "#2b1d3a", "#20152c", "#150e1d", "#4a3658", "#382845", "#1c1226", "#0f0a16"
LAMP, PUMPKIN, RIND, PATH, LEAF, LEAF2, GRASS = "#ffc452", "#f78c3c", "#c9621c", "#4b3550", "#d8743a", "#e8a94a", "#2b2036"
WHITE, SKIN, GREEN, VIOLET, RED, SLIME = "#fbf6ee", "#e8b48c", "#6f9c4a", "#8f6fc9", "#d8484c", "#9ac25a"
OTHER = {"light": "day", SKY: "#b9d7dc", DUSK: "#dfe8dc", LOW: "#fbead0", MOON: "#fffdf4", HALO: "#ffe9b8", FAR: "#c9b49a", HILL: "#c39a63", GROUND: "#a98148", WOOD: "#a892a8", WOOD2: "#8c778f", ROOF: "#5d4a63", BLACK: "#40303f",
         LAMP: "#5e7f8a", PATH: "#e3d0ab", GRASS: "#c8a55f"}


def draw(k: Ink, w: int, h: int, seed: int = 0) -> None:
    roll, s, c = dice(1031 + seed * 13), min(w, h), k.c
    hz = h * 0.66
    k.shade(cairo.LinearGradient(0, 0, 0, hz), [(0, SKY), (0.5, DUSK), (1, LOW)])
    c.paint()
    mx, my, mr = w * 0.40, h * 0.34, s * (0.24 if not k.other else 0.10)
    if not k.other:
        stars(k, roll, int(130 * w / h), w, h * 0.5, s, MOON)
    k.glow(mx, my, mr * 2.8, HALO, 0.5, light=not k.other)
    k.dot(mx, my, mr)
    k.shade(cairo.RadialGradient(mx - mr * 0.3, my - mr * 0.3, mr * 0.1, mx, my, mr), [(0, "#fff6d8"), (0.7, MOON), (1, HALO)])
    k.c.fill()
    if not k.other:
        for dx, dy, q in ((-0.4, -0.25, 0.2), (0.25, 0.1, 0.27), (-0.1, 0.5, 0.16), (0.5, -0.4, 0.12), (-0.55, 0.25, 0.1), (0.1, -0.6, 0.09)):
            k.dot(mx + mr * dx, my + mr * dy, mr * q).fill(HALO, 0.28)
    for i in range(6):
        cloud(k, roll, w * (0.05 + 0.19 * i + roll() * 0.06), h * (0.13 + roll() * 0.26), s * (0.10 + roll() * 0.13), DUSK if not k.other else WHITE, 0.55 if not k.other else 0.85, 0.26)
    land(k, ridge(roll, 0, w, h * 0.58, h * 0.55, s * 0.12), h).fill(FAR)
    mist(k, w * 0.25, h * 0.63, w * 0.4, s * 0.07, LOW, 0.7)
    hx, hy = w * 0.70, h * 0.565  # the house on its hill
    k.svg(f"M0 {h * .70}Q{w * .25} {h * .66} {w * .42} {h * .67}Q{w * .55} {hy} {hx} {hy}Q{w * .86} {hy} {w} {h * .68}L{w} {h}L0 {h}Z").fill(HILL)
    _crooked(k, roll, w * 0.93, h * 0.68, s * 0.115, s)
    _house(k, hx, hy + s * 0.012, s * 0.62)
    _path(k, w, h, s, hx, hy)
    k.svg(f"M0 {h * .84}Q{w * .20} {h * .80} {w * .40} {h * .86}Q{w * .62} {h * .95} {w} {h * .84}L{w} {h}L0 {h}Z").fill(GROUND)
    _path_near(k, w, h, s)
    _fence(k, roll, w, h, s)
    _crooked(k, roll, w * 0.055, h * 0.88, s * 0.165, s)
    if k.other:
        _washing(k, w, h, s)
        for _ in range(6):
            bird(k, w * (0.45 + roll() * 0.45), h * (0.08 + roll() * 0.14), s * (0.008 + roll() * 0.008), BLACK)
        for _ in range(int(46 * w / h)):
            _leaf(k, roll, roll() * w, h * (0.15 + 0.85 * roll()), s * (0.006 + roll() * 0.007))
    else:
        for _ in range(20):
            a, d = roll() * TAU, mr * (0.5 + roll() * 1.7)
            bat(k, mx + math.cos(a) * d * 1.4, my + math.sin(a) * d * 0.75, s * (0.010 + 0.026 * roll() ** 2), BLACK, (roll() - 0.5) * 0.9)
        x = w * 0.355
        _child(k, x, h * 0.925, s * 0.215, "ghost")
        _child(k, x + s * 0.155, h * 0.945, s * 0.235, "witch")
        _child(k, x + s * 0.30, h * 0.93, s * 0.185, "pumpkin")
    for x, y, r, lit, mood in ((0.885, 0.93, 0.085, True, 0), (0.965, 0.955, 0.065, True, 1), (0.80, 0.965, 0.052, True, 2), (0.735, 0.985, 0.036, False, 0), (0.135, 0.955, 0.060, True, 1), (0.205, 0.975, 0.040, False, 2), (0.045, 0.975, 0.046, False, 1)):
        _pumpkin(k, w * x, h * y, s * r, lit and not k.other, mood)
    if k.other:
        _cat(k, w * 0.885, h * 0.93 - s * 0.063, s * 0.17)
    mist(k, w * 0.3, h * 0.98, w * 0.5, s * 0.06, LOW if not k.other else WHITE, 0.30)


def _leaf(k: Ink, roll, x: float, y: float, r: float) -> None:
    with k.at(x, y, r, turn=roll() * TAU):
        k.svg("M-1 0Q-.3 -.8 1 0Q-.3 .8 -1 0Z").fill((LEAF, LEAF2, RED)[int(roll() * 3)], 0.95)
        k.line(-1.3, 0, 0.7, 0).stroke(RIND, 0.12)


def _crooked(k: Ink, roll, x: float, y: float, far: float, s: float) -> None:
    ends = tree(k, roll, x, y, far, BLACK, far * 0.22, -math.pi / 2 + (roll() - 0.5) * 0.3)
    with k.at(x, y - far * 0.55, far * 0.13):  # it has a face
        k.svg("M-.9 -.6L-.1 -.1L-.8 .1ZM.9 -.6L.1 -.1L.8 .1ZM-.7 .9Q0 .4 .7 .9Q0 1.7 -.7 .9Z").fill(LAMP if not k.other else GROUND, 0.9)
    if k.other:
        for a, b in ends:
            for _ in range(2):
                _leaf(k, roll, a + (roll() - 0.5) * s * 0.03, b + (roll() - 0.5) * s * 0.03, s * (0.006 + roll() * 0.006))


def _pane(k: Ink, x: float, y: float, a: float, b: float, lit: bool = True, who: str = "") -> None:
    """A window with a round top; now and then with somebody in it."""
    if lit and not k.other:
        k.glow(x, y, b * 2.6, LAMP, 0.45, light=True)
    k.svg(f"M{x - a} {y + b}L{x - a} {y - b * .3}Q{x - a} {y - b} {x} {y - b}Q{x + a} {y - b} {x + a} {y - b * .3}L{x + a} {y + b}Z").fill(LAMP if lit else ROOF, keep=True)
    if who and not k.other:
        with k.inside():
            if who == "witch":
                k.svg(f"M{x - a * .7} {y + b}Q{x - a * .5} {y} {x} {y}Q{x + a * .5} {y} {x + a * .7} {y + b}ZM{x - a * .75} {y - b * .05}L{x + a * .1} {y - b * .95}L{x + a * .75} {y - b * .05}Z").fill(BLACK)
            else:
                k.dot(x, y + b * 0.1, a * 0.5).box(x - a * 0.7, y + b * 0.45, a * 1.4, b).fill(BLACK)
                for d in (-1, 1):
                    k.dot(x + d * a * 0.2, y + b * 0.05, a * 0.1).fill(LAMP)
        k.svg(f"M{x - a} {y + b}L{x - a} {y - b * .3}Q{x - a} {y - b} {x} {y - b}Q{x + a} {y - b} {x + a} {y - b * .3}L{x + a} {y + b}Z")
    k.stroke(ROOF, a * 0.26)
    k.line(x, y - b, x, y + b).line(x - a, y + b * 0.1, x + a, y + b * 0.1).stroke(ROOF, a * 0.17)


def _house(k: Ink, x: float, y: float, u: float) -> None:
    """It leans, as its owners do."""
    with k.at(x, y, u):
        k.round()
        # the tower on the left
        k.poly((-0.345, 0), (-0.375, -0.50), (-0.195, -0.51), (-0.175, 0)).fill(WOOD2)
        k.svg("M-.415 -.485L-.295 -.80Q-.285 -.86 -.30 -.90Q-.265 -.86 -.265 -.80L-.155 -.50Z").fill(ROOF)
        # the body, and the gable
        k.poly((-0.20, 0), (-0.215, -0.40), (0.235, -0.40), (0.225, 0)).fill(WOOD)
        k.poly((-0.255, -0.385), (0.01, -0.66), (0.275, -0.385)).fill(ROOF)
        k.poly((-0.155, -0.39), (0.01, -0.575), (0.175, -0.39)).fill(WOOD2)
        # the wing on the right, sinking
        k.poly((0.215, 0), (0.22, -0.265), (0.425, -0.245), (0.41, 0)).fill(WOOD2)
        k.poly((0.185, -0.245), (0.25, -0.385), (0.385, -0.37), (0.455, -0.225)).fill(ROOF)
        k.poly((0.105, -0.50), (0.105, -0.70), (0.165, -0.695), (0.165, -0.45)).fill(WOOD2)
        k.poly((0.092, -0.70), (0.098, -0.735), (0.175, -0.725), (0.178, -0.69)).fill(ROOF)
        for i in range(11):  # boards
            b = -0.035 * i
            k.line(-0.203, b, 0.226, b).line(-0.35 - 0.002 * i, b, -0.18, b).stroke(WOOD2 if i % 2 else ROOF, 0.0035, 0.45)
        if not k.other:
            for i in range(9):
                k.dot(0.14 + math.sin(i * 0.9) * 0.02 + i * 0.012, -0.76 - i * 0.035, 0.016 + i * 0.006).fill(DUSK, 0.6 - i * 0.05)
        _pane(k, 0.01, -0.475, 0.038, 0.045, True, "witch")
        _pane(k, -0.285, -0.41, 0.036, 0.055)
        _pane(k, -0.268, -0.22, 0.034, 0.050, True, "who")
        for a, b, who in ((-0.12, -0.29, ""), (0.14, -0.29, "who"), (0.32, -0.145, "")):
            _pane(k, a, b, 0.040, 0.055, True, who)
        _pane(k, 0.012, -0.30, 0.030, 0.045, False)
        for a, b in ((-0.175, -0.29), (-0.066, -0.29), (0.085, -0.29), (0.195, -0.29)):  # shutters, one of them loose
            with k.at(a, b, 1, turn=0.16 if a > 0.19 else 0):
                k.box(-0.012, -0.055, 0.024, 0.11).fill(ROOF)
        # porch
        k.poly((-0.225, -0.155), (-0.175, -0.205), (0.195, -0.205), (0.245, -0.155)).fill(ROOF)
        for a in (-0.20, -0.075, 0.095, 0.22):
            k.box(a - 0.007, -0.16, 0.014, 0.16).fill(ROOF)
        for i in range(17):
            a = -0.195 + i * 0.0255
            if not -0.075 < a < 0.09:
                k.box(a, -0.055, 0.005, 0.055).fill(ROOF)
        k.box(-0.20, -0.06, 0.125, 0.007).box(0.095, -0.06, 0.125, 0.007).fill(ROOF)
        if not k.other:
            k.glow(0.01, -0.07, 0.20, LAMP, 0.7, light=True)
        k.svg("M-.035 0L-.035 -.105Q-.035 -.14 .01 -.14Q.055 -.14 .055 -.105L.055 0Z").fill(LAMP if not k.other else RED, keep=True)
        k.stroke(ROOF, 0.010)
        if not k.other:
            k.svg("M-.012 0L-.012 -.055Q-.018 -.085 .008 -.09Q.032 -.085 .028 -.055L.030 0Z").fill(BLACK)
        k.poly((-0.06, 0.0), (0.08, 0.0), (0.10, 0.018), (-0.08, 0.018)).fill(WOOD2)
        for a in (-0.305, -0.265, 0.10, 0.30):  # weather, where slates are missing
            k.box(a, -0.60 + abs(a) * 0.95, 0.022, 0.010).fill(WOOD2, 0.6)
        k.line(-0.30, -0.89, -0.30, -0.97).stroke(ROOF, 0.007)
        bat(k, -0.30, -0.95, 0.045, ROOF)


def _path(k: Ink, w: float, h: float, s: float, x: float, y: float) -> None:
    x += s * 0.006
    k.svg(f"M{x - s * .035} {y + s * .02}C{x - s * .10} {h * .66} {x + s * .16} {h * .70} {x - s * .06} {h * .77}C{x - s * .24} {h * .82} {x - s * .34} {h * .84} {x - s * .42} {h * .93}"
          f"L{x - s * .02} {h * .95}C{x - s * .02} {h * .86} {x + s * .10} {h * .82} {x + s * .16} {h * .76}C{x + s * .24} {h * .67} {x} {h * .65} {x + s * .042} {y + s * .02}Z").fill(PATH, 0.9)


def _path_near(k: Ink, w: float, h: float, s: float) -> None:
    x = w * 0.70 + s * 0.006
    k.svg(f"M{x - s * .30} {h * .855}C{x - s * .42} {h * .90} {x - s * .60} {h * .95} {x - s * .74} {h}L{x + s * .10} {h}C{x + s * .0} {h * .95} {x - s * .02} {h * .92} {x + s * .02} {h * .873}Z").fill(PATH, 0.9)
    for i in range(16):
        q = i / 16
        k.oval(x - s * (0.12 + 0.17 * q) + math.sin(i * 2.7) * s * (0.08 + 0.12 * q), h * (0.88 + 0.12 * q), s * (0.012 + 0.012 * q), s * 0.005).fill(GROUND, 0.35)


def _fence(k: Ink, roll, w: float, h: float, s: float) -> None:
    for x0, x1, y0, y1 in ((-0.02, 0.30, 0.86, 0.875), (0.70, 1.02, 0.895, 0.87)):
        n = int((x1 - x0) * w / (s * 0.032))
        for i in range(n + 1):
            q = i / n
            x, y, tall = w * (x0 + (x1 - x0) * q), h * (y0 + (y1 - y0) * q), s * (0.075 + 0.012 * (i % 2))
            lean = (roll() - 0.5) * s * 0.008
            k.line(x, y + s * 0.015, x + lean, y - tall).stroke(BLACK, s * 0.0042)
            k.poly((x + lean - s * 0.005, y - tall), (x + lean, y - tall - s * 0.014), (x + lean + s * 0.005, y - tall)).fill(BLACK)
        for d in (0.018, 0.058):
            k.line(w * x0, h * y0 - s * d, w * x1, h * y1 - s * d).stroke(BLACK, s * 0.0036)
    for x, y in ((0.305, 0.875), (0.695, 0.895)):  # the gate has pillars, and the pillars have lamps
        a, b = w * x, h * y
        k.box(a - s * 0.017, b - s * 0.115, s * 0.034, s * 0.135).fill(BLACK)
        k.box(a - s * 0.022, b - s * 0.122, s * 0.044, s * 0.010).fill(BLACK)
        if not k.other:
            k.glow(a, b - s * 0.142, s * 0.10, LAMP, 0.7, light=True)
        k.dot(a, b - s * 0.142, s * 0.018).fill(LAMP if not k.other else WHITE)


def _pumpkin(k: Ink, x: float, y: float, r: float, lit: bool, mood: int) -> None:
    if lit:
        k.glow(x, y, r * 2.6, PUMPKIN, 0.55, light=True)
    k.oval(x, y + r * 0.74, r * 1.05, r * 0.14).fill(BLACK, 0.4)
    k.svg(f"M{x - r * .12} {y - r * .62}L{x - r * .10} {y - r * 1.0}L{x + r * .16} {y - r * 1.06}L{x + r * .12} {y - r * .62}Z").fill(GREEN)
    for d, rx, f in ((-0.62, 0.42, 0.90), (0.62, 0.42, 0.90), (-0.32, 0.44, 0.97), (0.32, 0.44, 0.97), (0, 0.44, 1.0)):
        k.oval(x + r * d, y, r * rx, r * 0.76 * f)
        k.shade(cairo.RadialGradient(x + r * d - r * 0.1, y - r * 0.4, r * 0.05, x + r * d, y, r * 0.95), [(0, k.mix(PUMPKIN, "#ffffff", 0.22)), (0.6, PUMPKIN), (1, RIND)])
        k.c.fill_preserve()
        k.stroke(RIND, r * 0.03, 0.8)
    if k.other and mood != 0:
        return
    col = "#ffe27a" if lit else RIND if k.other else BLACK
    with k.at(x, y, r):
        if mood == 0:
            k.svg("M-.58 -.06L-.36 -.40L-.14 -.06ZM.14 -.06L.36 -.40L.58 -.06ZM-.08 .12L0 -.02L.08 .12Z").fill(col)
            k.svg("M-.66 .16L-.42 .24L-.36 .16L-.26 .27L-.08 .30L-.03 .22L.06 .22L.10 .30L.28 .26L.36 .16L.44 .24L.66 .16Q.50 .60 0 .60Q-.50 .60 -.66 .16Z").fill(col)
        elif mood == 1:
            k.dot(-0.32, -0.16, 0.15).dot(0.32, -0.16, 0.15).oval(0, 0.32, 0.18, 0.21).fill(col)
        else:
            k.svg("M-.54 -.30L-.16 -.12Q-.24 .04 -.40 .0Q-.54 -.06 -.54 -.30ZM.54 -.30L.16 -.12Q.24 .04 .40 .0Q.54 -.06 .54 -.30Z").fill(col)
            k.svg("M-.50 .22Q0 .40 .50 .22Q.36 .54 0 .54Q-.36 .54 -.50 .22Z").fill(col)


def _child(k: Ink, x: float, y: float, u: float, who: str) -> None:
    """Seen from behind, nearly: they look at the house."""
    k.oval(x, y, u * 0.32, u * 0.05).fill(BLACK, 0.45)
    with k.at(x, y, u):
        k.round()
        if who == "ghost":
            k.line(-0.09, -0.12, -0.10, -0.02).line(0.09, -0.12, 0.10, -0.02).stroke(RED, 0.085)
            k.svg("M-.26 -.13C-.28 -.50 -.26 -.86 0 -.86C.26 -.86 .28 -.50 .26 -.13L.17 -.18L.09 -.11L0 -.17L-.09 -.11L-.17 -.18Z").fill(WHITE)
            k.svg("M.10 -.83C.25 -.76 .28 -.46 .26 -.13L.17 -.18L.12 -.13C.16 -.40 .18 -.65 .10 -.83Z").fill("#cfc4dc", 0.8)
            k.oval(0.05, -0.64, 0.035, 0.055).oval(0.17, -0.64, 0.030, 0.050).fill(BLACK)
            k.line(-0.20, -0.42, -0.34, -0.30).stroke(WHITE, 0.09)
            _pail(k, -0.36, -0.22, 0.10)
        elif who == "witch":
            k.line(-0.07, -0.16, -0.08, -0.02).line(0.07, -0.16, 0.08, -0.02).stroke(SLIME, 0.06)
            k.svg("M-.23 -.12C-.18 -.36 -.14 -.50 -.10 -.56L.10 -.56C.14 -.50 .18 -.36 .23 -.12Q0 -.04 -.23 -.12Z").fill(VIOLET)
            k.line(0.10, -0.50, 0.24, -0.36).stroke(VIOLET, 0.07)
            k.line(0.24, -0.02, 0.27, -0.74).stroke("#7a5238", 0.028)
            k.svg("M.17 .0L.21 -.16L.28 -.16L.31 .0Z").fill(LEAF2)
            k.dot(0.0, -0.65, 0.115).fill(SKIN)
            k.svg("M-.13 -.66Q-.17 -.46 -.10 -.42Q0 -.38 .08 -.42Q.02 -.56 .05 -.70Z").fill(LEAF)
            k.oval(0, -0.735, 0.22, 0.042).fill("#5a4585")
            k.svg("M-.125 -.74Q-.06 -.92 -.10 -1.10Q.06 -.98 .125 -.74Z").fill("#5a4585")
            k.svg("M-.127 -.745Q0 -.70 .127 -.745L.115 -.80Q0 -.755 -.113 -.80Z").fill(SLIME)
        else:
            k.line(-0.08, -0.12, -0.09, -0.02).line(0.08, -0.12, 0.09, -0.02).stroke(BLACK, 0.075)
            for d, rx in ((-0.17, 0.13), (0.17, 0.13), (0, 0.16)):
                k.oval(d, -0.34, rx, 0.25).fill(PUMPKIN, keep=True)
                k.stroke(RIND, 0.018)
            k.line(0.25, -0.42, 0.38, -0.34).stroke(GREEN, 0.07)
            k.line(-0.25, -0.42, -0.35, -0.55).stroke(GREEN, 0.07)
            _pail(k, 0.40, -0.26, 0.09)
            k.dot(0, -0.68, 0.135).fill(SKIN)
            k.svg("M-.16 -.66Q-.17 -.86 0 -.86Q.17 -.86 .16 -.66Q.10 -.74 0 -.74Q-.10 -.74 -.16 -.66Z").fill(GREEN)
            k.line(0, -0.85, 0.03, -0.94).stroke(GREEN, 0.045)


def _pail(k: Ink, x: float, y: float, r: float) -> None:
    k.oval(x, y - r * 0.7, r * 0.7, r * 0.8).stroke(BLACK, r * 0.12)
    k.svg(f"M{x - r} {y - r * .5}L{x + r} {y - r * .5}Q{x + r * .95} {y + r} {x} {y + r}Q{x - r * .95} {y + r} {x - r} {y - r * .5}Z").fill(PUMPKIN)
    k.poly((x - r * 0.6, y + r * 0.1), (x - r * 0.35, y - r * 0.3), (x - r * 0.1, y + r * 0.1)).poly((x + r * 0.1, y + r * 0.1), (x + r * 0.35, y - r * 0.3), (x + r * 0.6, y + r * 0.1)).fill(BLACK)


def _washing(k: Ink, w: float, h: float, s: float) -> None:
    """The ghosts are clean."""
    x0, y0, x1, y1 = w * 0.115, h * 0.64, w * 0.50, h * 0.66
    k.line(x1, y1 - s * 0.01, x1, h * 0.89).stroke(BLACK, s * 0.008)
    k.c.move_to(x0, y0)
    k.quad((x0 + x1) / 2, h * 0.72, x1, y1).stroke(BLACK, s * 0.0028)
    for i, (q, u, look) in enumerate(((0.24, 0.20, 0.0), (0.47, 0.17, 0.5), (0.70, 0.20, 1.0))):
        x = x0 + (x1 - x0) * q
        y = (1 - q) ** 2 * y0 + 2 * q * (1 - q) * h * 0.72 + q * q * y1
        with k.at(x, y, s * u, turn=0.05 * (i - 1)):
            k.svg("M-.36 -.02Q0 .05 .36 -.02C.40 .30 .44 .60 .48 .86L.34 .78L.20 .92L.05 .80L-.10 .92L-.24 .79L-.40 .88C-.36 .60 -.36 .30 -.36 -.02Z").fill(WHITE, keep=True)
            k.stroke("#cfc0b8", 0.014)
            k.svg("M.14 .01C.18 .30 .20 .60 .20 .92L.34 .78L.48 .86C.44 .60 .40 .30 .36 -.02Z").fill("#d8cbd6", 0.7)
            for d in (-0.13, 0.05):
                if look == 0.5:
                    k.c.move_to(d - 0.05, 0.30)
                    k.quad(d, 0.35, d + 0.05, 0.30).round().stroke(BLACK, 0.025)
                else:
                    k.oval(d, 0.30, 0.036, 0.055).fill(BLACK)
            k.oval(-0.04, 0.45, 0.030, 0.040 if look else 0.02).fill(BLACK)
            for d in (-0.30, 0.30):
                k.box(d - 0.018, -0.07, 0.036, 0.11, 0.01).fill(LEAF)


def _cat(k: Ink, x: float, y: float, u: float) -> None:
    """Asleep on the best pumpkin."""
    with k.at(x, y, u):
        k.svg("M-.42 .02C-.46 -.22 -.20 -.34 .06 -.32C.34 -.30 .46 -.14 .42 .02Q0 .10 -.42 .02Z").fill(BLACK)
        k.svg("M-.46 -.04C-.48 -.20 -.38 -.27 -.28 -.27C-.16 -.27 -.10 -.18 -.12 -.06Q-.28 .06 -.46 -.04Z").fill(BLACK)
        k.poly((-0.43, -0.18), (-0.45, -0.36), (-0.32, -0.25)).poly((-0.24, -0.25), (-0.13, -0.36), (-0.12, -0.16)).fill(BLACK)
        k.svg("M.36 -.10C.56 -.04 .52 .16 .34 .14C.20 .13 .06 .10 -.04 .10L-.04 .03C.10 .03 .22 .06 .34 .07C.42 .06 .42 -.02 .33 -.04Z").fill(BLACK)
        for d in (-0.36, -0.22):
            k.c.move_to(d - 0.035, -0.10)
            k.quad(d, -0.065, d + 0.035, -0.10).round().stroke(LEAF2, 0.014)
