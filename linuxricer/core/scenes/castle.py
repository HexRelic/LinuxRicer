"""The castle under a red moon: a river that is not water runs from its gate, and its master stands at the balustrade with
a glass. By day the shutters are closed, and he stands there all the same, under a parasol."""

from __future__ import annotations

import math

import cairo

from .bits import bat, bird, land, mist, ridge, stars, tree
from .ink import TAU, Ink, dice

STYLE = ("castle", "The castle by night")
HOME, LATE = "Sanguis", "Sanguis (Light)"
SKY, DUSK, GLOW, MOON, PALE, FAR, MID, ROCK, WALL, BLACK = "#14070b", "#3a0f16", "#7c1a1c", "#d8432f", "#f2a06a", "#33131a", "#240d13", "#17080c", "#1f0c11", "#0b0406"
RED, DEEP, SHINE, BONE, LAMP, LEAF = "#b81c1c", "#5e0f12", "#ff7a5c", "#efe0d0", "#ffc766", "#2f3a22"
OTHER = {"light": "day", SKY: "#cfd6cf", DUSK: "#e6dfcb", GLOW: "#f7ecd6", MOON: "#fffaf0", PALE: "#ffffff", FAR: "#cbbfa8", MID: "#b09d86", ROCK: "#7d6a5a", WALL: "#94806c", BLACK: "#3b2a26", LAMP: "#5a4438", LEAF: "#5d7044",
         SHINE: "#ffb8a6"}


def draw(k: Ink, w: int, h: int, seed: int = 0) -> None:
    roll, s, c = dice(1476 + seed * 17), min(w, h), k.c
    hz = h * 0.66
    k.shade(cairo.LinearGradient(0, 0, 0, hz), [(0, SKY), (0.55, DUSK), (1, GLOW)])
    c.paint()
    if not k.other:
        stars(k, roll, int(90 * w / h), w, h * 0.45, s, BONE)
    mx, my, mr = w * 0.60, h * 0.33, s * 0.25
    _moon(k, roll, mx, my, mr, s)
    for i in range(7):  # bars of cloud in front of it
        y = h * (0.12 + 0.07 * i) + roll() * s * 0.02
        x, far = w * (0.2 + roll() * 0.7), s * (0.25 + roll() * 0.5)
        k.oval(x, y, far, s * (0.006 + roll() * 0.010)).oval(x + far * 0.4, y + s * 0.012, far * 0.6, s * 0.007).fill(DUSK if i < 4 else GLOW, 0.75)
    land(k, ridge(roll, 0, w, h * 0.55, h * 0.50, s * 0.22), h).fill(FAR)
    mist(k, w * 0.3, h * 0.64, w * 0.5, s * 0.12, GLOW, 0.75)
    land(k, ridge(roll, 0, w, h * 0.60, h * 0.585, s * 0.12), h).fill(MID)
    mist(k, w * 0.75, h * 0.68, w * 0.4, s * 0.08, GLOW, 0.6)
    _castle(k, roll, mx - s * 0.05, h * 0.60, s)
    _river(k, roll, w, h, s, mx - s * 0.05)
    # the wood on both sides, nearer and nearer
    for x, far in ((0.03, 0.15), (0.13, 0.11), (0.215, 0.07), (0.93, 0.12), (0.985, 0.16), (0.86, 0.08)):
        tree(k, roll, w * x, h * 0.73, s * far, ROCK, s * 0.016 * far / 0.1)
    if k.other:
        for _ in range(9):
            bird(k, w * (0.2 + roll() * 0.7), h * (0.08 + roll() * 0.34), s * (0.008 + roll() * 0.012), BLACK, 0.2 + roll() * 0.4)
    else:
        for i in range(26):
            a, d = roll() * 2.6 + 3.3, 0.7 + roll() * 1.5
            bat(k, mx + math.cos(a) * mr * d * 1.5, my + mr * 0.5 + math.sin(a) * mr * d * 0.8, s * (0.008 + 0.028 * roll() ** 2), BLACK, (roll() - 0.5) * 0.9)
    _terrace(k, roll, w, h, s)
    # it runs down from the upper edge too
    x = 0.0
    k.c.move_to(0, 0)
    k.c.line_to(0, s * 0.008)
    while x < w:
        q, wide = s * (0.004 + roll() * 0.005), s * (0.02 + roll() * 0.055)
        far = s * (0.015 + 0.10 * roll() ** 3)
        x += wide
        k.c.curve_to(x - q * 2.4, s * 0.010, x - q, s * 0.010, x - q, far * 0.5)
        k.c.line_to(x - q, far)
        k.c.arc_negative(x, far, q, math.pi, 0)
        k.c.line_to(x + q, far * 0.5)
        k.c.curve_to(x + q, s * 0.010, x + q * 2.4, s * 0.010, x + q * 3.2, s * 0.008)
        x += q * 3.2
    k.c.line_to(x, 0)
    k.c.close_path()
    k.fill(RED)


def _moon(k: Ink, roll, x: float, y: float, r: float, s: float) -> None:
    k.glow(x, y, r * 2.6, MOON, 0.5, light=not k.other)
    k.glow(x, y, r * 1.5, MOON, 0.5, light=not k.other)
    k.dot(x, y, r)
    k.shade(cairo.RadialGradient(x - r * 0.3, y - r * 0.4, r * 0.1, x, y, r * 1.1), [(0, PALE), (0.5, MOON), (1, RED if not k.other else GLOW)])
    k.c.fill()
    k.dot(x, y, r)
    with k.inside():
        for _ in range(17):
            a, d, q = roll() * TAU, r * math.sqrt(roll()) * 0.95, r * (0.03 + 0.17 * roll() ** 2)
            k.oval(x + math.cos(a) * d, y + math.sin(a) * d, q * 1.2, q, roll()).fill(RED if not k.other else GLOW, 0.32 if not k.other else 0.8)
            k.oval(x + math.cos(a) * d - q * 0.15, y + math.sin(a) * d - q * 0.2, q, q * 0.8).fill(MOON, 0.35)


def _tower(k: Ink, x: float, y: float, wide: float, tall: float, col: str, roof: float, s: float, roll, lit: float = 0.5) -> None:
    k.poly((x - wide / 2, y), (x - wide / 2 * 0.92, y - tall), (x + wide / 2 * 0.92, y - tall), (x + wide / 2, y)).fill(col)
    k.poly((x + wide * 0.18, y), (x + wide * 0.16, y - tall), (x + wide / 2 * 0.92, y - tall), (x + wide / 2, y)).fill(BLACK, 0.35)
    e = wide * 0.64
    k.poly((x - e, y - tall), (x - e, y - tall - wide * 0.16), (x + e, y - tall - wide * 0.16), (x + e, y - tall), (x + wide * 0.45, y - tall + wide * 0.2), (x - wide * 0.45, y - tall + wide * 0.2)).fill(col)
    if roof:
        t = y - tall - wide * 0.16
        k.svg(f"M{x - e * 1.12} {t}Q{x - e * .3} {t - roof * .4} {x} {t - roof}Q{x + e * .3} {t - roof * .4} {x + e * 1.12} {t}Z").fill(BLACK)
        k.line(x, t - roof, x, t - roof - s * 0.022).stroke(BLACK, s * 0.0022)
        k.poly((x, t - roof - s * 0.021), (x + s * 0.02, t - roof - s * 0.016), (x, t - roof - s * 0.010)).fill(RED)
    else:
        for i in range(4):
            k.box(x - e + i * e * 0.58, y - tall - wide * 0.34, e * 0.3, wide * 0.2).fill(col)
    n = int(tall / (wide * 0.75))
    for i in range(n):
        if roll() < lit:
            _window(k, x + (roll() - 0.5) * wide * 0.4, y - tall + wide * (0.45 + i * 0.75), wide * 0.09, s)


def _window(k: Ink, x: float, y: float, q: float, s: float) -> None:
    if not k.other:
        k.glow(x, y, q * 7, LAMP, 0.4, light=True)
    k.svg(f"M{x - q} {y + q * 2}L{x - q} {y - q * .4}Q{x - q * .8} {y - q * 1.6} {x} {y - q * 2.2}Q{x + q * .8} {y - q * 1.6} {x + q} {y - q * .4}L{x + q} {y + q * 2}Z").fill(LAMP)
    k.line(x, y - q * 2, x, y + q * 2).stroke(BLACK, q * 0.35)


def _castle(k: Ink, roll, x: float, y: float, s: float) -> None:
    """On a rock of its own, higher than is good for anybody."""
    k.poly((x - s * 0.34, y + s * 0.12), (x - s * 0.27, y + s * 0.02), (x - s * 0.23, y - s * 0.02), (x - s * 0.16, y - s * 0.115), (x - s * 0.07, y - s * 0.13), (x + s * 0.09, y - s * 0.135), (x + s * 0.17, y - s * 0.10),
           (x + s * 0.21, y - s * 0.02), (x + s * 0.29, y + s * 0.03), (x + s * 0.36, y + s * 0.12)).fill(ROCK)
    for i in range(22):
        a, b = x + (roll() - 0.5) * s * 0.42, y - s * 0.09 + roll() * s * 0.12
        k.poly((a, b), (a + s * 0.012, b + s * (0.03 + roll() * 0.03)), (a - s * 0.008, b + s * 0.05)).fill(BLACK, 0.4)
    y -= s * 0.115
    for dx, wide, tall, roof in ((-0.035, 0.040, 0.30, 0.10), (0.035, 0.030, 0.24, 0.085), (0.10, 0.034, 0.19, 0.075)):
        _tower(k, x + s * dx, y, s * wide, s * tall, MID, s * roof, s, roll, 0.35)
    k.box(x - s * 0.13, y - s * 0.105, s * 0.25, s * 0.125).fill(WALL)
    for i in range(13):
        k.box(x - s * 0.13 + i * s * 0.0196, y - s * 0.118, s * 0.011, s * 0.016).fill(WALL)
    for dx, wide, tall, roof in ((-0.135, 0.050, 0.17, 0.11), (0.0, 0.058, 0.215, 0.13), (0.128, 0.046, 0.145, 0.10), (-0.075, 0.034, 0.125, 0.0), (0.07, 0.034, 0.125, 0.0)):
        _tower(k, x + s * dx, y + s * 0.02, s * wide, s * tall, WALL, s * roof, s, roll, 0.75)
    for dx in (-0.105, -0.045, 0.04, 0.098):
        _window(k, x + s * dx, y - s * 0.05, s * 0.0052, s)
    # the bridge to nowhere good
    k.poly((x + s * 0.33, y + s * 0.25), (x + s * 0.345, y + s * 0.05), (x + s * 0.40, y + s * 0.03), (x + s * 0.47, y + s * 0.06), (x + s * 0.56, y + s * 0.13), (x + s * 0.66, y + s * 0.25)).fill(ROCK)
    k.svg(f"M{x + s * .13} {y + s * .02}L{x + s * .36} {y + s * .045}L{x + s * .36} {y + s * .065}Q{x + s * .32} {y + s * .06} {x + s * .30} {y + s * .115}L{x + s * .29} {y + s * .115}Q{x + s * .27} {y + s * .055} {x + s * .235} {y + s * .11}L{x + s * .225} {y + s * .11}"
          f"Q{x + s * .20} {y + s * .05} {x + s * .16} {y + s * .09}L{x + s * .13} {y + s * .06}Z").fill(WALL)


def _river(k: Ink, roll, w: float, h: float, s: float, x: float) -> None:
    """From the gate over the rock, and down to us."""
    top = h * 0.60 - s * 0.10
    for q, col in ((0.021, DEEP), (0.017, RED)):
        k.svg(f"M{x - s * q} {top}Q{x} {top - s * q * 1.6} {x + s * q} {top}L{x + s * q * 1.3} {h * .70}L{x - s * q * 1.3} {h * .70}Z").fill(col)
    for i in range(6):
        a = x + (i - 2.5) * s * 0.005
        k.line(a, top + s * 0.005 * abs(i - 2), a + (i - 2.5) * s * 0.0012, h * 0.69).stroke(SHINE, s * 0.0011, 0.55)
    land(k, ridge(roll, 0, w, h * 0.71, h * 0.71, s * 0.03), h).fill(ROCK)
    y0 = h * 0.692
    k.svg(f"M{x - s * .03} {y0}C{x - s * .12} {h * .73} {x + s * .22} {h * .74} {x + s * .02} {h * .79}C{x - s * .22} {h * .84} {x - s * .40} {h * .88} {x - s * .55} {h}"
          f"L{x + s * .42} {h}C{x + s * .30} {h * .90} {x + s * .42} {h * .83} {x + s * .34} {h * .78}C{x + s * .26} {h * .73} {x + s * .02} {h * .73} {x + s * .035} {y0}Z")
    with k.inside():
        k.shade(cairo.LinearGradient(0, y0, 0, h), [(0, RED), (0.5, RED), (1, DEEP)])
        k.c.paint()
        for i in range(46):  # the moon in it
            y = y0 + (h - y0) * (i / 46) ** 1.2
            far = s * (0.012 + 0.10 * (i / 46)) * (0.4 + roll())
            k.oval(x + s * 0.06 * math.sin(i * 0.9) * (i / 30) + s * 0.02, y, far, s * (0.0012 + 0.0035 * i / 46)).fill(SHINE if i % 3 else PALE, 0.5 if not k.other else 0.7)
    mist(k, x, h * 0.70, s * 0.35, s * 0.035, GLOW, 0.8)


def _terrace(k: Ink, roll, w: float, h: float, s: float) -> None:
    """The balustrade we look over, roses on it, and the master of the house."""
    top = h * 0.895
    k.box(0, h * 0.975, w, h * 0.03).fill(BLACK)
    step = s * 0.052
    for i in range(int(w / step) + 2):
        x = i * step
        k.svg(f"M{x - s * .009} {h * .98}Q{x - s * .010} {h * .965} {x - s * .004} {h * .955}Q{x - s * .017} {h * .94} {x - s * .004} {top + s * .022}L{x + s * .004} {top + s * .022}Q{x + s * .017} {h * .94} {x + s * .004} {h * .955}Q{x + s * .010} {h * .965} {x + s * .009} {h * .98}Z").fill(BLACK)
    k.box(0, top, w, s * 0.024).fill(BLACK)
    k.box(0, top, w, s * 0.004).fill(GLOW, 0.8)
    _count(k, w * 0.225, top + s * 0.004, s)
    x = w * 0.30
    k.svg(f"M{x - s * .012} {top}L{x + s * .012} {top}L{x + s * .003} {top - s * .005}L{x + s * .003} {top - s * .022}Q{x + s * .017} {top - s * .028} {x + s * .015} {top - s * .052}L{x - s * .015} {top - s * .052}Q{x - s * .017} {top - s * .028} {x - s * .003} {top - s * .022}L{x - s * .003} {top - s * .005}Z").fill(BONE, 0.55)
    k.svg(f"M{x - s * .014} {top - s * .042}L{x + s * .014} {top - s * .042}Q{x + s * .013} {top - s * .027} {x} {top - s * .024}Q{x - s * .013} {top - s * .027} {x - s * .014} {top - s * .042}Z").fill(RED)
    for x0, n in ((-0.01, 30), (0.80, 34)):  # roses climb in from both ends
        for i in range(n):
            q = roll()
            x = w * x0 + s * 0.42 * q if x0 < 0.5 else w * 1.01 - s * 0.42 * q
            y = h - (1 - q) * s * (0.03 + roll() * 0.21)
            r = s * (0.008 + roll() * 0.013)
            for a in (roll() * 6, roll() * 6):
                k.oval(x + math.cos(a) * r * 1.5, y + math.sin(a) * r * 1.5, r * 0.95, r * 0.5, a).fill(LEAF)
            k.dot(x, y, r).fill(DEEP)
            k.dot(x - r * 0.12, y - r * 0.12, r * 0.86).fill(RED)
            for j in range(3):
                k.c.new_sub_path()
                k.c.arc(x, y, r * (0.62 - j * 0.2), j * 2.0 + q * 6, j * 2.0 + q * 6 + 4)
                k.stroke(DEEP if j % 2 == 0 else SHINE, r * 0.12, 0.9)


def _count(k: Ink, x: float, y: float, s: float) -> None:
    with k.at(x, y, s * 0.30):
        if k.other:  # nobody has to turn to ash for a view
            k.line(0.21, -0.45, 0.30, -1.02).round().stroke(BLACK, 0.014)
            with k.at(0.30, -1.0, 1, turn=0.12):
                k.svg("M-.46 .10Q-.40 -.22 0 -.27Q.40 -.22 .46 .10Q.38 .04 .30 .10Q.22 .03 .14 .09Q.07 .02 0 .08Q-.07 .02 -.14 .09Q-.22 .03 -.30 .10Q-.38 .04 -.46 .10Z").fill(BLACK)
                k.svg("M-.14 .09Q-.13 -.14 0 -.27Q.13 -.14 .14 .09Q.07 .02 0 .08Q-.07 .02 -.14 .09Z").fill(RED)
        k.svg("M-.20 0C-.24 -.30 -.20 -.50 -.12 -.60L.12 -.60C.20 -.50 .25 -.30 .21 0Z").fill(BLACK)  # the cape
        k.svg("M.02 -.58C.10 -.50 .15 -.25 .14 0L.05 0C.07 -.25 .05 -.45 .02 -.58Z").fill(RED)
        k.svg("M-.17 -.68L-.05 -.52L.02 -.50L.09 -.52L.19 -.68L.13 -.55L.12 -.46L-.11 -.46L-.12 -.55Z").fill(BLACK)  # its collar
        k.svg("M-.13 -.63L-.05 -.53L.02 -.51L.02 -.56Z").fill(RED)
        k.oval(0.015, -0.70, 0.068, 0.088).fill(BLACK)
        k.oval(0.055, -0.685, 0.036, 0.062).fill(BONE, 0.95)
        k.svg("M-.06 -.70Q-.055 -.81 .03 -.80Q.09 -.80 .092 -.72Q.06 -.76 .035 -.70Q.02 -.65 -.03 -.63Z").fill(BLACK)
        k.svg("M.06 -.44Q.20 -.40 .24 -.50L.27 -.48Q.24 -.32 .06 -.36Z").fill(BLACK)
        k.oval(0.262, -0.505, 0.020, 0.026).fill(BONE)
        if not k.other:
            k.svg("M.235 -.62L.305 -.62Q.305 -.56 .275 -.55L.275 -.50L.262 -.50L.262 -.55Q.235 -.56 .235 -.62Z").fill(BONE, 0.7)
            k.svg("M.238 -.60L.302 -.60Q.30 -.56 .27 -.555Q.24 -.56 .238 -.60Z").fill(RED)
