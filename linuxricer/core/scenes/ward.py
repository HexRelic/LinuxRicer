"""The ambulance bay at three in the morning. The patient is a bear, he has lost a button eye, and he is holding on. At sunrise the
shift changes: he sits on the step of the ambulance with a bandage around his head, and somebody will not let go of him again.

No red cross on white anywhere: that emblem is protected. The ambulance wears a heart."""

from __future__ import annotations

import math

import cairo

from .bits import cloud, stars, words
from .ink import TAU, Ink, dice

STYLE = ("ward", "The ambulance bay")
HOME, LATE = "ER Shift", "ER Shift (Light)"
SKY, SKY2, TOWN, WALL, WALL2, GLASS, GROUND, GROUND2, LINE, TEAL, RED, BLUE, WHITE, SHADE, FIG = (
    "#0c161d", "#1f3a48", "#152530", "#24343c", "#1a272e", "#d8f6f4", "#1a2429", "#0e1519", "#58d7df", "#2fa9b2", "#ff5563", "#4f8dff", "#edf5f6", "#9fb4bc", "#0a1115")
LIT, FUR, FUR2, SNOUT, SCRUB, SCRUB2, COAT = "#ffd98a", "#b5793f", "#8a5828", "#e6c08c", "#2fa9b2", "#e8707a", "#f4fafb"
SKINS, HAIRS = ("#8a5a3a", "#e3ab82", "#c98f66", "#f0c39c"), ("#1c130e", "#5a3420", "#2a1c14", "#d9a24a")
OTHER = {"light": "day", SKY: "#8ec8dc", SKY2: "#ffe0b8", TOWN: "#a9bfc6", WALL: "#dfe8ea", WALL2: "#c3d1d5", GLASS: "#bfe6ea", GROUND: "#b9c6ca", GROUND2: "#96a6ac", FIG: "#3a4a52", LIT: "#fff3d0"}


def draw(k: Ink, w: int, h: int, seed: int = 0) -> None:
    roll, s, c = dice(1318 + seed * 5), min(w, h), k.c
    ground = h * 0.745
    k.shade(cairo.LinearGradient(0, 0, 0, ground), [(0, SKY), (1, SKY2)])
    c.paint()
    if not k.other:
        stars(k, roll, 120, w, ground * 0.7, s * 1.5, WHITE)
        with k.at(w * 0.455, h * 0.150, s * 0.036, turn=-0.3):
            k.svg("M.45 -.89C-.75 -1.20 -1.35 .20 -.55 .84C.05 1.25 .75 .95 .95 .35C.35 .70 -.25 .45 -.35 -.05C-.42 -.45 -.05 -.80 .45 -.89Z").fill(WHITE)
        _helicopter(k, w * 0.270, h * 0.170, s * 0.15)
    else:
        k.glow(w * 0.470, ground - s * 0.05, s * 0.55, "#fff0c8", 0.8)
        k.dot(w * 0.470, ground - s * 0.075, s * 0.062).fill("#fffaf0")
        for x, y, q in ((0.16, 0.20, 0.12), (0.40, 0.11, 0.09)):
            cloud(k, roll, w * x, h * y, s * q, "#ffffff", 0.9)
    _town(k, roll, w, h, s, ground)
    k.shade(cairo.LinearGradient(0, ground, 0, h), [(0, GROUND), (1, GROUND2)])
    c.rectangle(0, ground, w, h - ground)
    c.fill()
    _hospital(k, roll, w, h, s, ground)
    _bay(k, w, h, s, ground)
    if not k.other:
        _ambulance(k, w * 0.245, h * 0.855, s * 0.66, True)
        _team(k, w * 0.625, h * 0.905, s * 0.335)
    else:
        _ambulance(k, w * 0.275, h * 0.855, s * 0.66, False)
        _after(k, w, h, s)
    k.shade(cairo.RadialGradient(w * 0.55, h * 0.55, h * 0.42, w * 0.55, h * 0.55, w * 0.74), [(0, FIG, 0), (1, FIG, 0.78 if not k.other else 0.16)])
    c.paint()


def _town(k: Ink, roll, w: float, h: float, s: float, ground: float) -> None:
    x = -s * 0.02
    while x < w * 0.66:
        u, top = s * (0.06 + 0.07 * roll()), ground - s * (0.10 + 0.17 * roll())
        k.box(x, top, u, ground - top).fill(TOWN)
        if not k.other:
            for i in range(int(u / (s * 0.018))):
                for j in range(int((ground - top) / (s * 0.026))):
                    if roll() < 0.16:
                        k.box(x + s * 0.006 + i * s * 0.018, top + s * 0.012 + j * s * 0.026, s * 0.007, s * 0.010).fill(LIT, 0.8)
        x += u + s * 0.004


def _helicopter(k: Ink, x: float, y: float, u: float) -> None:
    """Somebody else's story."""
    with k.at(x, y, u, turn=0.07):
        k.poly((-0.30, 0.10), (-0.24, 0.12), (-0.55, 0.95), (-1.05, 0.90)).fill(WHITE, 0.10)
        k.svg("M-.46 .02C-.44 -.16 -.26 -.20 -.08 -.20L.14 -.17L.72 -.10L.78 -.26L.86 -.26L.86 -.02L.20 .06C.10 .15 -.06 .17 -.22 .16C-.38 .15 -.47 .10 -.46 .02Z").fill(TEAL)
        k.svg("M-.44 0C-.42 -.12 -.32 -.155 -.20 -.155L-.20 .03L-.44 .03Z").fill(GLASS)
        k.round()
        k.line(-0.10, -0.20, -0.10, -0.27).line(-0.34, 0.24, 0.16, 0.24).line(-0.24, 0.15, -0.26, 0.24).line(0.02, 0.15, 0.04, 0.24).stroke(SHADE, 0.022)
        k.oval(-0.10, -0.285, 0.62, 0.022).fill(WHITE, 0.45)
        k.dot(0.82, -0.14, 0.12).stroke(WHITE, 0.012, 0.5)
        k.glow(0.86, -0.26, 0.14, RED, 0.9, light=True)
        k.dot(0.86, -0.26, 0.022).fill(RED)


def _hospital(k: Ink, roll, w: float, h: float, s: float, ground: float) -> None:
    x0 = w * 0.585
    k.box(x0, h * 0.060, w - x0, ground - h * 0.060).fill(WALL)
    k.box(x0 - s * 0.012, h * 0.050, w - x0 + s * 0.02, s * 0.018).fill(WALL2)
    cols = max(3, int((w - x0) / (s * 0.112)))
    for j in range(2):
        for i in range(cols):
            x, y = x0 + s * 0.030 + i * s * 0.112, h * 0.095 + j * h * 0.110
            if x + s * 0.08 > w:
                break
            on = roll() < 0.52 and not k.other
            k.box(x, y, s * 0.080, h * 0.074, s * 0.004).fill(LIT if on else GLASS if k.other else FIG, 0.95 if on or k.other else 0.55)
            k.box(x + s * 0.039, y, s * 0.0030, h * 0.074).fill(WALL2)
            if on:
                k.glow(x + s * 0.04, y + h * 0.037, s * 0.075, LIT, 0.25, light=True)
                q = roll()
                if q < 0.30:  # somebody who cannot sleep
                    k.svg(f"M{x + s * .012} {y + h * .074}C{x + s * .012} {y + h * .050} {x + s * .034} {y + h * .050} {x + s * .034} {y + h * .074}Z").dot(x + s * 0.023, y + h * 0.041, s * 0.0085).fill(FIG)
                elif q < 0.55:
                    k.box(x, y, s * 0.080, h * 0.026).fill(WALL2, 0.7)
                elif q < 0.70:  # a drip
                    k.box(x + s * 0.058, y + h * 0.012, s * 0.0022, h * 0.062).box(x + s * 0.053, y + h * 0.012, s * 0.012, h * 0.018, s * 0.002).fill(FIG)
    text, long = words("H", s * 0.075)
    hx, hy = w * 0.945, h * 0.115
    if hx - s * 0.06 > x0:
        k.box(hx - s * 0.058, hy - s * 0.058, s * 0.116, s * 0.116, s * 0.016).fill(BLUE)
        with k.at(hx - long / 2, hy - s * 0.0375):
            k.round().svg(text).stroke(WHITE, s * 0.015)


def _bay(k: Ink, w: float, h: float, s: float, ground: float) -> None:
    """The entrance. The doors have been open since 1962."""
    x0, x1, top, roof = w * 0.640, w * 0.900, h * 0.450, h * 0.365
    if not k.other:
        k.glow((x0 + x1) / 2, (top + ground) / 2, s * 0.52, GLASS, 0.42, light=True)
        with k.at((x0 + x1) / 2, ground + s * 0.03, 1, 0.24):
            k.glow(0, 0, s * 0.52, GLASS, 0.60, light=True)
    k.box(x0, top, x1 - x0, ground - top).fill(GLASS)
    k.shade(cairo.LinearGradient(0, top, 0, ground), [(0, TEAL, 0.10), (1, TEAL, 0.42)])
    k.c.rectangle(x0, top, x1 - x0, ground - top)
    k.c.fill()
    for i in range(3):  # lamps in the corridor
        a = 0.36 - i * 0.10
        m = (x0 + x1) / 2
        k.box(m - (x1 - x0) * a, top + s * (0.018 + i * 0.020), (x1 - x0) * a * 2, s * 0.007 - i * s * 0.0015).fill("#ffffff", 0.95)
    dx = (x1 - x0) * 0.20
    m = (x0 + x1) / 2
    k.box(m - dx * 0.75, top + s * 0.085, dx * 1.5, ground - top - s * 0.085).fill("#ffffff", 0.40)
    for d in (-1, 1):  # the open wings
        a = m + d * (x1 - x0) * 0.40
        k.box(a - (x1 - x0) * 0.10, top, (x1 - x0) * 0.20, ground - top).fill(GLASS, 0.55)
        k.box(a - (x1 - x0) * 0.10, top, (x1 - x0) * 0.20, ground - top).stroke(WALL2, s * 0.008)
        with k.at(a, top + (ground - top) * 0.42, s * 0.00085), k.at(-48, -53):
            k.svg("M48 78C28 62 22 53 25 42C28 31 42 31 48 42C54 31 68 31 71 42C74 53 68 62 48 78Z").fill(RED, 0.9)
    k.box(x0 - s * 0.012, top - s * 0.010, x1 - x0 + s * 0.024, s * 0.014).fill(WALL2)
    for x in (x0 - s * 0.050, x1 + s * 0.042):
        k.box(x, roof, s * 0.018, ground + s * 0.030 - roof).fill(SHADE)
        k.box(x - s * 0.006, ground + s * 0.012, s * 0.030, s * 0.022).fill(LIT)
    k.box(x0 - s * 0.085, roof - s * 0.052, x1 - x0 + s * 0.170, s * 0.082, s * 0.008).fill(RED)
    k.box(x0 - s * 0.085, roof + s * 0.020, x1 - x0 + s * 0.170, s * 0.010).fill(WHITE)
    text, long = words("EMERGENCY", s * 0.040, gap=0.36)
    if not k.other:
        k.glow(m, roof - s * 0.012, s * 0.34, RED, 0.45, light=True)
    with k.at(m - long / 2, roof - s * 0.036):
        k.round()
        k.svg(text).stroke("#ffffff", s * 0.0082)
    for i in range(7):  # where to stop
        x = w * 0.10 + i * s * 0.17
        k.poly((x, ground + s * 0.062), (x + s * 0.08, ground + s * 0.062), (x + s * 0.060, ground + s * 0.074), (x - s * 0.020, ground + s * 0.074)).fill(WHITE, 0.30 if not k.other else 0.75)


def _ambulance(k: Ink, x: float, y: float, u: float, busy: bool) -> None:
    """Its nose to the left, its doors to the entrance."""
    if busy:
        for dx, col in ((-0.10, BLUE), (0.30, RED)):
            k.glow(x + u * dx, y - u * 0.66, u * 0.52, col, 0.75, light=True)
        with k.at(x, y + u * 0.02, 1, 0.16):
            k.glow(-u * 0.25, 0, u * 0.60, BLUE, 0.55, light=True)
            k.glow(u * 0.32, 0, u * 0.60, RED, 0.55, light=True)
    k.oval(x, y + u * 0.012, u * 0.60, u * 0.030).fill(FIG, 0.60 if not k.other else 0.28)
    with k.at(x, y, u):
        k.round()
        body = "M-.545 -.075L-.545 -.215Q-.54 -.255 -.50 -.265L-.415 -.290L-.330 -.435Q-.315 -.460 -.28 -.460L-.205 -.460L-.205 -.560Q-.205 -.590 -.175 -.590L.500 -.590Q.530 -.590 .530 -.560L.530 -.075Z"
        k.svg(body).fill(COAT)
        k.svg(body)
        with k.inside():
            k.box(-0.60, -0.245, 1.2, 0.085).fill(TEAL)
            for i in range(24):
                k.box(-0.55 + i * 0.048, -0.245 if i % 2 else -0.2025, 0.048, 0.0425).fill(LIT if not k.other else "#f2c14e")
            k.box(-0.60, -0.110, 1.2, 0.06).fill(SHADE)
            k.shade(cairo.LinearGradient(0, -0.59, 0, -0.05), [(0, FIG, 0), (0.6, FIG, 0.05), (1, FIG, 0.42)])
            k.c.paint()
        k.svg("M-.385 -.290L-.312 -.418Q-.304 -.430 -.285 -.430L-.225 -.430L-.225 -.290Z").fill("#2b4552")
        k.svg("M-.365 -.300L-.305 -.405L-.285 -.405L-.330 -.300Z").fill("#ffffff", 0.35)
        k.svg("M-.205 -.560L-.205 -.090M-.400 -.285L-.400 -.090").stroke(SHADE, 0.006)
        k.box(-0.265, -0.268, 0.034, 0.010, 0.004).fill(FIG)
        for a, b in ((-0.10, 0.11), (0.055, 0.11)):  # windows
            k.box(a, -0.515, b, 0.095, 0.012).fill(LIT if busy else "#bfe6ea")
            k.box(a, -0.515, b, 0.095, 0.012).stroke(SHADE, 0.006)
        with k.at(0.355, -0.415, 0.0034), k.at(-48, -53):
            k.svg("M48 78C28 62 22 53 25 42C28 31 42 31 48 42C54 31 68 31 71 42C74 53 68 62 48 78Z").fill(RED)
        k.svg("M.292 -.412L.330 -.412L.342 -.440L.360 -.385L.372 -.412L.415 -.412").stroke("#ffffff", 0.0095)
        for dx, col in ((-0.115, BLUE), (0.335, RED)):  # the lights
            k.box(dx - 0.012, -0.602, 0.124, 0.016, 0.004).fill(FIG)
            k.box(dx, -0.640, 0.100, 0.042, 0.014).fill(col)
            k.box(dx + 0.012, -0.633, 0.030, 0.014, 0.006).fill("#ffffff", 0.75)
            if busy:
                k.glow(dx + 0.05, -0.62, 0.15, col, 1.0, light=True)
                k.box(dx + 0.022, -0.630, 0.056, 0.022, 0.010).fill("#ffffff", 0.9)
        for a in (-0.375, 0.330):
            k.svg(f"M{a - .115} -.075C{a - .115} -.225 {a + .115} -.225 {a + .115} -.075Z").fill(FIG)
            k.dot(a, -0.070, 0.086).fill("#12191d")
            k.dot(a, -0.070, 0.046).fill(SHADE)
            for i in range(5):
                k.dot(a + math.cos(i * TAU / 5) * 0.027, -0.070 + math.sin(i * TAU / 5) * 0.027, 0.007).fill(FIG)
        k.svg("M-.545 -.215L-.505 -.225L-.505 -.180L-.545 -.175Z").fill(LIT if busy else "#ffffff")
        k.box(-0.575, -0.098, 0.13, 0.034, 0.012).fill(FIG)
        # the door at the back, wide open
        k.svg("M.530 -.565L.640 -.590L.640 -.090L.530 -.105Z").fill(COAT)
        k.svg("M.530 -.565L.640 -.590L.640 -.090L.530 -.105Z").stroke(SHADE, 0.007)
        k.svg("M.552 -.525L.618 -.540L.618 -.400L.552 -.395Z").fill("#2b4552")
        k.svg("M.530 -.245L.640 -.240L.640 -.155L.530 -.160Z").fill(TEAL)
        k.box(0.520, -0.088, 0.135, 0.022, 0.006).fill(FIG)
        if busy:
            with k.adding():
                k.poly((-0.545, -0.205), (-0.545, -0.180), (-1.25, 0.06), (-1.25, -0.24))
                k.shade(cairo.LinearGradient(-0.545, 0, -1.2, 0), [(0, LIT, 0.65), (1, LIT, 0)])
                k.c.fill()
            k.glow(-0.53, -0.195, 0.13, LIT, 0.95, light=True)


def _face(k: Ink, x: float, y: float, r: float, skin: str, hair: str, look: int, style: int) -> None:
    """Head of a colleague; ``look`` is where to."""
    with k.at(x, y, r * look, r):
        if style == 1:
            k.svg("M-.95 -.30C-1.25 .10 -1.35 .60 -1.10 1.0C-.80 1.05 -.60 .70 -.55 .30Z").fill(hair)
        k.dot(0, 0, 1).fill(skin)
        k.svg("M-1.06 .22C-1.20 -.80 -.40 -1.22 .15 -1.16C.80 -1.10 1.10 -.60 .96 -.20C.60 -.62 -.10 -.62 -.42 -.42C-.60 -.20 -.55 .10 -.70 .34C-.85 .42 -1.0 .36 -1.06 .22Z").fill(hair)
        if style == 2:
            k.dot(-0.55, -1.10, 0.46).fill(hair)
        k.dot(0.52, 0.02, 0.12).fill(FIG if not k.other else "#22303a")
        k.round()
        k.svg("M.36 .52Q.56 .62 .74 .46").stroke("#22303a", 0.11)
        if style == 3:
            k.svg("M.10 .20L1.0 .14L.96 .72Q.60 1.05 .16 .74Z").fill("#bfe9ec")


def _team(k: Ink, x: float, y: float, u: float) -> None:
    """Three professionals, one bear, and next of kin."""
    k.oval(x, y + u * 0.02, u * 1.30, u * 0.075).fill(FIG, 0.55)
    with k.at(x, y, u):
        k.round()
        # the one who pushes, behind
        k.svg("M-.78 -.60L-.90 -.30L-1.02 -.02M-.72 -.60L-.66 -.32L-.62 -.02").stroke(SCRUB, 0.125)
        k.svg("M-1.06 .0L-.94 .0M-.66 .0L-.53 .0").stroke(WHITE, 0.070)
        k.svg("M-.90 -1.12C-.92 -.94 -.92 -.76 -.88 -.56L-.62 -.56C-.60 -.76 -.58 -.96 -.60 -1.10Q-.74 -1.20 -.90 -1.12Z").fill(SCRUB)
        k.line(-0.68, -1.04, -0.50, -0.84).line(-0.50, -0.84, -0.34, -0.74).stroke(SCRUB, 0.10)
        k.dot(-0.33, -0.735, 0.055).fill(SKINS[0])
        _face(k, -0.72, -1.30, 0.155, SKINS[0], HAIRS[0], 1, 2)
        # the stretcher
        k.box(-0.42, -0.66, 1.42, 0.10, 0.04).fill(WHITE)
        k.box(-0.42, -0.585, 1.42, 0.045, 0.02).fill(SHADE)
        k.line(-0.30, -0.56, 0.72, -0.12).line(0.88, -0.56, -0.12, -0.12).stroke(SHADE, 0.035)
        k.line(-0.44, -0.72, -0.30, -0.60).line(0.90, -0.60, 1.04, -0.78).stroke(SHADE, 0.040)
        for a in (-0.18, 0.78):
            k.dot(a, -0.060, 0.062).fill("#12191d")
            k.dot(a, -0.060, 0.025).fill(SHADE)
        k.svg("M.46 -.64L1.02 -.70L.94 -.90L.62 -.94Z").fill(WHITE)
        _bear(k, 0.30, -0.66, 0.60, True)
        # the one with the drip
        k.svg("M.98 -.60L.94 -.30L.84 -.02M1.06 -.60L1.16 -.30L1.26 -.03").stroke(SCRUB2, 0.125)
        k.svg("M.84 .0L.98 .0M1.26 .0L1.40 -.01").stroke(WHITE, 0.070)
        k.svg("M.92 -1.12C.90 -.94 .90 -.76 .92 -.56L1.18 -.56C1.22 -.76 1.24 -.96 1.20 -1.12Q1.06 -1.20 .92 -1.12Z").fill(SCRUB2)
        k.line(0.98, -1.05, 0.80, -1.00).line(0.80, -1.00, 0.76, -1.17).stroke(SCRUB2, 0.095)
        k.dot(0.76, -1.21, 0.052).fill(SKINS[1])
        _face(k, 1.08, -1.31, 0.155, SKINS[1], HAIRS[1], -1, 3)
        k.box(0.685, -1.50, 0.15, 0.235, 0.03).fill(GLASS)
        k.box(0.685, -1.40, 0.15, 0.135, 0.03).fill(LIT)  # honey
        k.svg("M.76 -1.26C.74 -1.14 .60 -1.20 .62 -1.06C.64 -.98 .58 -.92 .50 -.90").stroke(GLASS, 0.014, 0.9)
        # and the owner
        k.svg("M1.62 -.42L1.58 -.02M1.74 -.42L1.80 -.03").stroke("#4a5a9a", 0.105)
        k.svg("M1.55 .0L1.62 .0M1.80 .0L1.88 .0").stroke(RED, 0.070)
        k.svg("M1.56 -.76C1.52 -.62 1.50 -.50 1.50 -.38L1.86 -.38C1.86 -.50 1.84 -.62 1.80 -.76Q1.68 -.82 1.56 -.76Z").fill(LIT)
        k.line(1.58, -0.70, 1.40, -0.72).line(1.40, -0.72, 1.24, -0.80).stroke(LIT, 0.085)
        k.dot(1.22, -0.81, 0.045).fill(SKINS[2])
        _face(k, 1.68, -0.95, 0.165, SKINS[2], HAIRS[2], -1, 1)


def _bear(k: Ink, x: float, y: float, u: float, hurt: bool) -> None:
    """Sits. ``hurt``: on the way in; otherwise on the way out."""
    with k.at(x, y, u):
        k.round()
        k.svg("M-.40 0C-.52 -.30 -.40 -.62 0 -.64C.40 -.62 .52 -.30 .40 0Z").fill(FUR)
        k.oval(0, -0.26, 0.25, 0.25).fill(SNOUT)
        for d in (-1, 1):
            k.oval(d * 0.42, -0.02, 0.20, 0.16).fill(FUR)
            k.oval(d * 0.47, -0.01, 0.105, 0.105).fill(SNOUT)
            k.oval(d * 0.44, -0.42, 0.115, 0.24, d * -0.45).fill(FUR)
            k.dot(d * 0.32, -1.22, 0.150).fill(FUR)
            k.dot(d * 0.32, -1.22, 0.080).fill(SNOUT)
        k.oval(0, -0.94, 0.42, 0.37).fill(FUR)
        k.oval(0, -0.83, 0.20, 0.155).fill(SNOUT)
        k.oval(0, -0.90, 0.070, 0.050).fill("#2a1a10")
        k.svg("M0 -.86L0 -.79").stroke("#2a1a10", 0.022)
        k.svg("M-.08 -.76Q0 -.82 .08 -.76" if hurt else "M-.10 -.80Q0 -.70 .10 -.80").stroke("#2a1a10", 0.026)
        k.dot(-0.16, -1.0, 0.045).fill("#2a1a10")
        k.dot(-0.145, -1.015, 0.014).fill("#ffffff")
        if hurt:  # the other one is in a bag, on ice
            k.line(0.12, -1.04, 0.20, -0.96).line(0.20, -1.04, 0.12, -0.96).stroke("#2a1a10", 0.026)
            k.line(0.18, -0.97, 0.26, -0.84).stroke("#2a1a10", 0.012)
            for a, b in ((-0.36, -0.56), (-0.45, -0.46), (0.40, -0.10)):  # stuffing
                k.dot(a, b, 0.055).dot(a - 0.05, b + 0.03, 0.040).dot(a + 0.04, b + 0.04, 0.038).fill(WHITE)
            with k.at(0.02, -0.40, turn=0.6):
                k.box(-0.14, -0.05, 0.28, 0.10, 0.05).fill("#f3d9c1")
        else:
            k.dot(0.16, -1.0, 0.060).fill("#4f8dff")
            k.dot(0.16, -1.0, 0.060).stroke("#2a1a10", 0.014)
            for a, b in ((-0.018, -0.018), (0.018, 0.018), (0.018, -0.018), (-0.018, 0.018)):
                k.dot(0.16 + a, -1.0 + b, 0.009).fill("#2a1a10")
            k.svg("M-.41 -1.06C-.30 -1.18 .30 -1.30 .38 -1.10L.40 -1.0C.30 -1.16 -.26 -1.06 -.42 -.94Z").fill("#ffffff")
            k.svg("M-.40 -1.02C-.26 -1.12 .28 -1.22 .39 -1.05").stroke("#c3d1d5", 0.014)
            k.svg("M-.52 -.30L-.30 -.24L-.34 -.10L-.54 -.14Z").fill("#ffffff")


def _after(k: Ink, w: float, h: float, s: float) -> None:
    """07:04."""
    x, y, u = w * 0.505, h * 0.915, s * 0.330
    k.oval(x + u * 0.3, y + u * 0.02, u * 1.0, u * 0.06).fill(FIG, 0.22)
    with k.at(x, y, u):  # a bench
        k.round()
        k.box(-0.62, -0.44, 1.86, 0.075, 0.02).box(-0.62, -0.82, 1.86, 0.065, 0.02).box(-0.62, -0.68, 1.86, 0.065, 0.02).fill("#c08a52")
        for a in (-0.50, 1.10):
            k.box(a, -0.84, 0.055, 0.85, 0.02).fill(FIG)
        # the night shift, with the first coffee of the day off
        k.svg("M-.22 -.46L.02 -.44L.05 -.02M-.10 -.46L.16 -.42L.24 -.02").stroke(SCRUB, 0.125)
        k.svg("M.06 0L.17 0M.25 0L.36 0").stroke(WHITE, 0.070)
        k.svg("M-.34 -.98C-.38 -.80 -.38 -.60 -.34 -.40L-.04 -.40C-.02 -.60 -.02 -.80 -.06 -.96Q-.20 -1.06 -.34 -.98Z").fill(SCRUB)
        k.line(-0.12, -0.90, 0.06, -0.70).line(0.06, -0.70, 0.10, -0.86).stroke(SCRUB, 0.095)
        k.dot(0.10, -0.89, 0.050).fill(SKINS[0])
        k.svg("M.045 -1.06L.165 -1.06L.150 -.86L.060 -.86Z").fill("#ffffff")
        k.box(0.045, -1.00, 0.118, 0.06).fill(RED)
        k.svg("M.08 -1.12C.04 -1.20 .12 -1.24 .08 -1.33M.14 -1.12C.10 -1.20 .18 -1.24 .14 -1.31").stroke("#ffffff", 0.016, 0.9)
        with k.at(-0.18, -1.16, turn=-0.12):
            _face(k, 0, 0, 0.155, SKINS[0], HAIRS[0], 1, 2)
        # him, and the owner, asleep on him
        _bear(k, 0.62, -0.44, 0.62, False)
        k.svg("M1.02 -.44L.98 -.30L1.0 -.16M1.12 -.44L1.12 -.28L1.14 -.14").stroke("#4a5a9a", 0.095)
        k.svg("M.98 -.12L1.06 -.12M1.13 -.10L1.21 -.10").stroke(RED, 0.062)
        k.svg("M.98 -.80C.96 -.66 .96 -.52 .98 -.40L1.22 -.40C1.24 -.56 1.22 -.70 1.16 -.80Z").fill(LIT if not k.other else "#f2c14e")
        k.line(1.04, -0.70, 0.86, -0.62).line(0.86, -0.62, 0.68, -0.64).stroke("#f2c14e", 0.080)
        k.dot(0.66, -0.64, 0.042).fill(SKINS[2])
        with k.at(1.00, -0.95, turn=-0.42):
            _face(k, 0, 0, 0.150, SKINS[2], HAIRS[2], -1, 1)
    # and the early shift, who is already late
    with k.at(w * 0.860, h * 0.880, s * 0.300):
        k.oval(0, 0.02, 0.42, 0.045).fill(FIG, 0.22)
        k.svg("M-.04 -.58L-.22 -.32L-.34 -.06M.06 -.58L.14 -.30L.34 -.14").stroke("#3a5a78", 0.120)
        k.svg("M-.38 -.01L-.26 .0M.34 -.10L.44 -.16").stroke(WHITE, 0.066)
        k.svg("M-.14 -1.12C-.20 -.94 -.22 -.70 -.20 -.44L.20 -.44C.20 -.70 .18 -.94 .14 -1.12Q0 -1.20 -.14 -1.12Z").fill(COAT)
        k.svg("M-.14 -1.12C-.20 -.94 -.22 -.70 -.20 -.44L.20 -.44C.20 -.70 .18 -.94 .14 -1.12").stroke(SHADE, 0.012)
        k.line(0.10, -1.02, 0.30, -0.84).line(0.30, -0.84, 0.42, -1.00).line(-0.10, -1.02, -0.30, -0.86).line(-0.30, -0.86, -0.22, -0.68).stroke(COAT, 0.090)
        k.dot(0.44, -1.03, 0.048).dot(-0.21, -0.66, 0.048).fill(SKINS[3])
        k.svg("M-.06 -1.12C-.06 -.94 .06 -.94 .06 -1.12M0 -.98L0 -.84").stroke("#22303a", 0.022)
        k.dot(0, -0.82, 0.030).fill(TEAL)
        _face(k, 0.03, -1.31, 0.150, SKINS[3], HAIRS[3], 1, 0)
    for dx, dy, a in ((0.935, 0.625, 0.4), (0.960, 0.680, -0.6), (0.915, 0.700, 1.2)):  # there go the papers
        with k.at(w * dx, h * dy, s * 0.030, turn=a):
            k.box(-0.5, -0.65, 1.0, 1.3).fill("#ffffff")
            for i in range(3):
                k.line(-0.3, -0.35 + i * 0.3, 0.3, -0.35 + i * 0.3).stroke(SHADE, 0.08)
