"""The reading room after closing. Somebody fell asleep over the book about the whale, and the whale has come out to look around.
In the morning the sun stands in the windows, the librarian is on the ladder, and one volume will not close properly."""

from __future__ import annotations

import math

import cairo

from .bits import cloud, rain, stars
from .ink import TAU, Ink, dice

STYLE = ("reading", "The reading room")
HOME, LATE = "Ex Libris", "Ex Libris (Light)"
SHADE, WALL, OAK, OAK2, OAK3, GILT, GOLD, SKY, SKY2, MOON, GREEN, LAMP, PAGE, FIG, FLOOR, FLOOR2 = (
    "#150d08", "#2a1b11", "#4a2e19", "#33200f", "#6b4526", "#c9a15e", "#ffd98a", "#16243a", "#3a5068", "#f6ecd0", "#2f8a5a", "#ffe2a0", "#f4ead3", "#1b110a", "#2b1a0f", "#4a2c18")
SPINES = ("#7d2f33", "#4d6a45", "#2f4a63", "#6f5688", "#8a5a2c", "#a63d33", "#3a2618", "#9a7a45", "#47706b")
OTHER = {"light": "day", SHADE: "#7a5636", WALL: "#ead9b8", OAK: "#a8733c", OAK2: "#8a5a2e", OAK3: "#c89355", SKY: "#8fc4de", SKY2: "#e4f0e8", MOON: "#fff6d8", FIG: "#3a2618", FLOOR: "#b98a55", FLOOR2: "#dcb582"}


def draw(k: Ink, w: int, h: int, seed: int = 0) -> None:
    roll, s, c = dice(1130 + seed * 9), min(w, h), k.c
    ground, gallery = h * 0.800, h * 0.395
    k.shade(cairo.LinearGradient(0, 0, 0, h), [(0, SHADE), (0.6, WALL), (1, WALL)])
    c.paint()
    k.shade(cairo.LinearGradient(0, ground, 0, h), [(0, FLOOR2), (1, FLOOR)])
    c.rectangle(0, ground, w, h - ground)
    c.fill()
    for i in range(1, 9):  # boards
        y = ground + (h - ground) * (i / 9) ** 1.6
        k.line(0, y, w, y).stroke(SHADE, s * 0.002, 0.35)
    wide = min(s * 0.36, w * 0.24)
    win = (w * 0.50 - wide / 2, w * 0.50 + wide / 2, h * 0.055, h * 0.640)
    _window(k, roll, *win, w, h, s)
    # bays of shelves, on two floors
    bay = s * 0.335
    for d in (-1, 1):
        x = win[1] + s * 0.050 if d > 0 else win[0] - s * 0.050
        n = 0
        while 0 < x < w and n < 9:
            a, b = (x, x + bay) if d > 0 else (x - bay, x)
            _shelves(k, roll, a, b, h * 0.050, gallery - s * 0.030, 4, s)
            _shelves(k, roll, a, b, gallery + s * 0.035, ground - s * 0.030, 5, s)
            _pillar(k, b + s * 0.017 if d > 0 else a - s * 0.017, h * 0.015, ground, s)
            x, n = x + d * (bay + s * 0.034), n + 1
        _pillar(k, win[1] + s * 0.033 if d > 0 else win[0] - s * 0.033, h * 0.015, ground, s)
        _gallery(k, win[1] + s * 0.012 if d > 0 else 0, w if d > 0 else win[0] - s * 0.012, gallery, s)
    k.box(0, ground - s * 0.030, w, s * 0.030).fill(OAK2)
    k.box(0, 0, w, h * 0.030).fill(OAK2)
    k.box(0, h * 0.030, w, s * 0.005).fill(GILT)
    if k.other:
        _sun(k, win, w, h, s, ground)
    else:
        k.shade(cairo.LinearGradient(0, 0, 0, h), [(0, SHADE, 0.72), (0.55, SHADE, 0.40), (1, SHADE, 0.10)])
        c.rectangle(0, 0, w, h)
        c.rectangle(win[0], win[2], win[1] - win[0], win[3] - win[2])
        c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        c.fill()
        c.set_fill_rule(cairo.FILL_RULE_WINDING)
        for d in (-1, 1):  # moonlight on the floor
            k.poly((win[0], ground), (win[1], ground), (win[1] + s * 0.10, h), (win[0] - s * 0.10, h)).fill(SKY2, 0.13)
    _globe(k, w * 0.095, ground + s * 0.090, s * 0.19)
    _ladder(k, w, s, gallery, ground)
    top = h * 0.865
    if not k.other:
        _whale(k, roll, w, h, s, top)
    _table(k, roll, w, h, s, top)
    k.shade(cairo.RadialGradient(w * 0.5, h * 0.52, h * 0.42, w * 0.5, h * 0.52, w * 0.70), [(0, SHADE, 0), (1, SHADE, 0.80 if not k.other else 0.30)])
    c.paint()


def _window(k: Ink, roll, x0: float, x1: float, y0: float, y1: float, w: float, h: float, s: float) -> None:
    c, m, r = k.c, (x0 + x1) / 2, (x1 - x0) / 2

    def arch(g: float) -> None:
        c.new_sub_path()
        c.move_to(x0 - g, y1 + g * 0.6)
        c.line_to(x0 - g, y0 + r)
        c.arc(m, y0 + r, r + g, math.pi, TAU)
        c.line_to(x1 + g, y1 + g * 0.6)
        c.close_path()
    arch(s * 0.020)
    k.fill(OAK3)
    arch(s * 0.012)
    k.fill(OAK)
    arch(0)
    with k.inside():
        k.shade(cairo.LinearGradient(0, y0, 0, y1), [(0, SKY), (1, SKY2)])
        c.paint()
        if not k.other:
            with k.at(x0, y0):
                stars(k, roll, 60, x1 - x0, (y1 - y0) * 0.7, s * 1.5, MOON)
            k.glow(m + r * 0.30, y0 + r * 0.95, r * 1.5, MOON, 0.45, light=True)
            k.dot(m + r * 0.30, y0 + r * 0.95, r * 0.24).fill(MOON)
            for x, y, q in ((-0.5, 1.45, 0.7), (0.55, 1.25, 0.5), (0.1, 1.9, 0.9)):
                cloud(k, roll, m + r * x, y0 + r * y, r * q, SKY, 0.72)
        else:
            for x, y, q in ((-0.35, 1.0, 0.55), (0.5, 1.5, 0.45)):
                cloud(k, roll, m + r * x, y0 + r * y, r * q, "#ffffff", 0.9)
        for x, top in ((-0.72, 0.42), (-0.30, 0.58), (0.35, 0.50), (0.80, 0.36)):  # roofs and a spire
            u = r * 0.36
            k.box(m + r * x - u / 2, y1 - (y1 - y0) * top * 0.42, u, h).fill(k.mix(SKY2, SHADE, 0.55 if not k.other else 0.32))
            k.poly((m + r * x - u * 0.6, y1 - (y1 - y0) * top * 0.42), (m + r * x, y1 - (y1 - y0) * top * 0.42 - u * (1.5 if x == 0.35 else 0.5)), (m + r * x + u * 0.6, y1 - (y1 - y0) * top * 0.42)).fill(k.mix(SKY2, SHADE, 0.68 if not k.other else 0.42))
        if not k.other:
            with k.at(x0, y0):
                rain(k, roll, 70, x1 - x0, y1 - y0, s * 1.2, MOON, 0.45)
    for i in (1, 2, 3):  # lead and wood
        x = x0 + (x1 - x0) * i / 4
        k.line(x, y1, x, y0 + r).stroke(OAK2, s * (0.011 if i == 2 else 0.006))
    for i in range(1, 5):
        y = y1 - (y1 - y0 - r) * i / 4
        k.line(x0, y, x1, y).stroke(OAK2, s * (0.011 if i == 4 else 0.006))
    for a in (0.25, 0.5, 0.75):
        k.line(m, y0 + r, m - math.cos(a * math.pi) * r, y0 + r - math.sin(a * math.pi) * r).stroke(OAK2, s * 0.007)
    c.new_sub_path()
    c.arc(m, y0 + r, r * 0.42, math.pi, TAU)
    k.stroke(OAK2, s * 0.007)
    c.new_sub_path()
    c.arc(m, y0 + r, r * 0.42, math.pi, TAU)
    c.close_path()
    k.fill(("#7d2f33" if not k.other else "#c9584f"), 0.55)
    k.box(x0 - s * 0.030, y1, x1 - x0 + s * 0.060, s * 0.016).fill(OAK3)
    k.box(x0 - s * 0.020, y1 + s * 0.016, x1 - x0 + s * 0.040, h * 0.800 - y1 - s * 0.016).fill(OAK)
    for i in range(2):
        k.box(x0 + (x1 - x0) * (0.04 + 0.50 * i), y1 + s * 0.036, (x1 - x0) * 0.42, h * 0.800 - y1 - s * 0.085).stroke(OAK3, s * 0.004)


def _shelves(k: Ink, roll, x0: float, x1: float, y0: float, y1: float, rows: int, s: float) -> None:
    k.box(x0, y0, x1 - x0, y1 - y0).fill(OAK2)
    step = (y1 - y0) / rows
    for j in range(rows):
        top, foot = y0 + step * j, y0 + step * (j + 1) - s * 0.006
        k.box(x0, top, x1 - x0, step).fill(SHADE, 0.45 if not k.other else 0.30)
        x, high = x0 + s * 0.004, step - s * 0.012
        while x < x1 - s * 0.008:
            q = roll()
            wide = min(s * (0.007 + 0.011 * roll()), x1 - x - s * 0.003)
            if q < 0.05:  # a gap, and somebody leaning into it
                x += wide * 1.4
                continue
            tall = high * (0.66 + 0.30 * roll())
            col = SPINES[int(roll() * len(SPINES))]
            if q > 0.94 and x < x1 - s * 0.05:
                for i in range(3):  # lying down
                    k.box(x, foot - s * 0.010 * (i + 1), s * (0.044 - i * 0.004), s * 0.0088).fill(SPINES[(i * 4 + j) % 9])
                x += s * 0.048
                continue
            k.box(x, foot - tall, wide, tall).fill(col)
            k.box(x, foot - tall, wide * 0.25, tall).fill("#ffffff", 0.10)
            if roll() < 0.75:
                for y in (0.14, 0.20, 0.82):
                    k.box(x, foot - tall * (1 - y), wide, s * 0.0014).fill(GILT, 0.85)
            x += wide + s * 0.0006
        k.box(x0, foot, x1 - x0, s * 0.006).fill(OAK3)


def _pillar(k: Ink, x: float, y0: float, y1: float, s: float) -> None:
    u = s * 0.017
    k.box(x - u, y0, 2 * u, y1 - y0).fill(OAK)
    k.box(x - u * 0.45, y0, u * 0.18, y1 - y0).box(x + u * 0.25, y0, u * 0.18, y1 - y0).fill(OAK3)
    k.box(x - u, y0, u * 0.3, y1 - y0).fill(OAK2)
    for y in (y0 + s * 0.030, y1 - s * 0.055):
        k.box(x - u * 1.35, y, u * 2.7, s * 0.014).fill(OAK3)
        k.box(x - u * 1.35, y + s * 0.014, u * 2.7, s * 0.003).fill(GILT)


def _gallery(k: Ink, x0: float, x1: float, y: float, s: float) -> None:
    k.box(x0, y - s * 0.004, x1 - x0, s * 0.028).fill(OAK)
    k.box(x0, y + s * 0.024, x1 - x0, s * 0.006).fill(GILT)
    k.box(x0, y - s * 0.075, x1 - x0, s * 0.008).fill(OAK3)
    n = max(2, int((x1 - x0) / (s * 0.022)))
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        if i % 8 == 0:
            k.box(x - s * 0.005, y - s * 0.088, s * 0.010, s * 0.086).fill(OAK3)
        else:
            k.oval(x, y - s * 0.034, s * 0.0036, s * 0.017).fill(GILT, 0.9)
            k.box(x - s * 0.0010, y - s * 0.068, s * 0.0020, s * 0.066).fill(GILT, 0.9)


def _globe(k: Ink, x: float, y: float, u: float) -> None:
    with k.at(x, y, u):
        k.round()
        k.oval(0, 0, 0.42, 0.035).fill(SHADE, 0.55)
        k.svg("M0 -.42L0 -.12M0 -.12L-.28 0M0 -.12L.28 0M0 -.12L0 0").stroke(OAK3, 0.05)
        k.dot(0, -0.80, 0.36).fill("#2f4a63")
        k.dot(0, -0.80, 0.36)
        with k.inside():
            k.svg("M-.30 -1.02C-.18 -1.12 -.02 -1.08 -.04 -.96C-.06 -.86 -.20 -.88 -.18 -.76C-.16 -.60 -.26 -.58 -.32 -.70C-.38 -.84 -.36 -.96 -.30 -1.02ZM.06 -.92C.18 -1.0 .34 -.92 .34 -.78C.32 -.64 .22 -.52 .14 -.58C.08 -.66 .14 -.74 .06 -.78C0 -.82 0 -.88 .06 -.92Z").fill("#9a7a45")
            k.shade(cairo.RadialGradient(-0.12, -0.95, 0.05, 0, -0.80, 0.42), [(0, "#ffffff", 0.22), (0.5, "#ffffff", 0), (1, SHADE, 0.6)])
            k.c.paint()
        k.c.new_sub_path()
        k.c.arc(0, -0.80, 0.42, -1.9, 1.45)
        k.stroke(GILT, 0.035)


def _ladder(k: Ink, w: float, s: float, gallery: float, ground: float) -> None:
    x0, x1, y0, y1 = w * 0.880, w * 0.838, gallery + s * 0.050, ground + s * 0.020
    k.round()
    k.line(0.70 * w, y0 + s * 0.012, w, y0 + s * 0.012).stroke(GILT, s * 0.006)
    for off in (0, s * 0.070):
        k.line(x0 + off, y0, x1 + off, y1).stroke(OAK3 if not k.other else OAK2, s * 0.011)
    for i in range(1, 9):
        q = i / 9
        x, y = x0 + (x1 - x0) * q, y0 + (y1 - y0) * q
        k.line(x, y, x + s * 0.070, y).stroke(OAK3 if not k.other else OAK2, s * 0.008)
    if not k.other:
        return
    q = 0.62  # she knows where everything belongs
    with k.at(x0 + (x1 - x0) * q + s * 0.034, y0 + (y1 - y0) * q, s * 0.265):
        skirt, blouse, skin = "#2f4a63", "#f0e4cc", "#a9714b"
        k.svg("M-.045 -.10L-.06 0M.055 -.10L.05 -.035").stroke(skin, 0.045)
        k.svg("M-.10 0L-.02 0M.02 -.03L.095 -.03").stroke(FIG, 0.040)
        k.svg("M-.10 -.52L.09 -.52C.13 -.38 .14 -.22 .15 -.09L-.14 -.09C-.13 -.24 -.12 -.38 -.10 -.52Z").fill(skirt)
        k.svg("M-.10 -.50C-.11 -.62 -.10 -.70 -.07 -.74L.07 -.74C.10 -.70 .10 -.60 .09 -.50Z").fill(blouse)
        k.line(0.055, -0.70, 0.16, -0.80).line(0.16, -0.80, 0.20, -0.95).stroke(blouse, 0.052)
        k.dot(0.205, -0.97, 0.030).fill(skin)
        k.line(-0.07, -0.70, -0.14, -0.58).line(-0.14, -0.58, -0.07, -0.50).stroke(blouse, 0.050)
        k.dot(0.0, -0.84, 0.072).fill(skin)
        k.svg("M-.078 -.83C-.10 -.94 .05 -.96 .07 -.87C.02 -.89 -.02 -.87 -.03 -.80C-.05 -.77 -.07 -.79 -.078 -.83Z").fill(FIG)
        k.dot(-0.055, -0.925, 0.040).fill(FIG)
        k.dot(0.045, -0.845, 0.022).stroke(GILT, 0.008)
        with k.at(0.215, -1.05, turn=0.10):  # this one is wet
            k.svg("M.05 -.02C.12 -.06 .17 -.02 .20 .05C.21 .00 .26 -.06 .32 -.07C.30 .00 .27 .05 .22 .07C.26 .10 .29 .15 .29 .19C.23 .18 .19 .14 .18 .10C.13 .11 .08 .10 .05 .07Z").fill("#47706b")
            k.box(-0.055, -0.11, 0.12, 0.23, 0.01).fill("#7d2f33")
            k.box(-0.055, -0.09, 0.12, 0.012).box(-0.055, 0.085, 0.12, 0.012).fill(GILT)
        for dx, dy in ((0.30, -0.90), (0.42, -0.93), (0.36, -0.84), (0.24, -0.86)):
            k.svg(f"M{dx} {dy - .03}Q{dx + .016} {dy} {dx} {dy + .008}Q{dx - .016} {dy} {dx} {dy - .03}Z").fill("#5f9fc4")


def _sun(k: Ink, win: tuple[float, float, float, float], w: float, h: float, s: float, ground: float) -> None:
    c = k.c
    x0, x1, y0, y1 = win
    with k.adding(True, cairo.OPERATOR_OVERLAY):
        for i in range(4):
            a, b = x0 + (x1 - x0) * (i + 0.06) / 4, x0 + (x1 - x0) * (i + 0.94) / 4
            off = -s * 0.46
            k.poly((a, y0 + s * 0.12), (b, y0 + s * 0.12), (b + off, h), (a + off, h))
            k.shade(cairo.LinearGradient(0, y0 + s * 0.12, 0, h), [(0, "#ffffff", 0), (0.35, "#ffffff", 0.60), (1, "#ffffff", 0.30)])
            c.fill()
    roll = dice(5)
    for _ in range(70):
        q = roll()
        k.dot(x0 + (x1 - x0) * roll() - s * 0.46 * q, y0 + (h - y0) * q, s * (0.0010 + 0.0020 * roll())).fill("#ffffff", 0.85)


def _lamp(k: Ink, x: float, y: float, u: float) -> None:
    lit = not k.other
    if lit:
        k.glow(x, y - u * 0.50, u * 2.4, LAMP, 0.42, light=True)
        with k.at(x, y, 1, 0.16):
            k.glow(0, 0, u * 2.0, LAMP, 0.85, light=True)
    with k.at(x, y, u):
        k.box(-0.24, -0.06, 0.48, 0.07, 0.03).fill(GILT)
        k.box(-0.025, -0.80, 0.05, 0.76).fill(GILT)
        if lit:
            k.poly((-0.44, -0.68), (0.44, -0.68), (0.62, 0), (-0.62, 0)).fill(LAMP, 0.22)
        k.svg("M-.50 -.68C-.48 -.92 -.26 -1.0 0 -1.0C.26 -1.0 .48 -.92 .50 -.68Z").fill(GREEN)
        k.svg("M-.40 -.78C-.36 -.90 -.20 -.94 -.06 -.945").round().stroke("#c8f0d2", 0.035, 0.85)
        k.box(-0.50, -0.70, 1.0, 0.035).fill(GILT)
        if lit:
            k.box(-0.44, -0.665, 0.88, 0.028).fill("#fff6d8")
        k.line(0.12, -0.66, 0.12, -0.44).stroke(GILT, 0.012)
        k.dot(0.12, -0.43, 0.022).fill(GILT)


def _pile(k: Ink, x: float, y: float, u: float, cols: tuple[int, ...]) -> None:
    for i, q in enumerate(cols):
        wide, off = u * (1 - i * 0.07), u * (0.05 if i % 2 else -0.03)
        k.box(x - wide / 2 + off, y - u * 0.17 * (i + 1), wide, u * 0.165, u * 0.02).fill(SPINES[q])
        k.box(x + wide / 2 + off - u * 0.06, y - u * 0.17 * (i + 1) + u * 0.022, u * 0.06, u * 0.12).fill(PAGE)
        for d in (0.12, 0.17):
            k.box(x - wide / 2 + off + u * d, y - u * 0.17 * (i + 1), u * 0.018, u * 0.165).fill(GILT)


def _table(k: Ink, roll, w: float, h: float, s: float, top: float) -> None:
    c = k.c
    k.box(0, top, w, s * 0.026).fill(OAK3)
    k.box(0, top, w, s * 0.004).fill(GILT, 0.7)
    k.box(0, top + s * 0.026, w, h - top).fill(OAK2)
    for i in range(int(w / (s * 0.30)) + 1):
        k.box(i * s * 0.30 + s * 0.02, top + s * 0.046, s * 0.26, h - top - s * 0.066).stroke(OAK3, s * 0.0035, 0.7)
    _pile(k, w * 0.215, top, s * 0.150, (0, 2, 4, 1))
    _pile(k, w * 0.700, top, s * 0.165, (3, 5, 8))
    _pile(k, w * 0.790, top, s * 0.130, (2, 7, 0, 6, 1))
    _lamp(k, w * 0.290, top, s * 0.165)
    _lamp(k, w * 0.625, top, s * 0.165)
    x = w * 0.455
    if k.other:  # the chair is empty, the tea is fresh
        _open(k, x, top, s * 0.135)
        with k.at(w * 0.545, top, s * 0.050):
            k.oval(0, -0.04, 0.85, 0.10).fill(PAGE)
            k.svg("M-.48 -.70L.48 -.70C.46 -.26 .30 -.06 0 -.06C-.30 -.06 -.46 -.26 -.48 -.70Z").fill(PAGE)
            k.dot(0.54, -0.44, 0.17).stroke(PAGE, 0.09)
            k.box(-0.47, -0.56, 0.94, 0.07).fill("#a63d33")
            k.round().svg("M-.10 -.90C-.30 -1.15 .10 -1.35 -.10 -1.65M.18 -.90C-.02 -1.15 .38 -1.35 .18 -1.60").stroke("#ffffff", 0.06, 0.8)
        return
    with k.at(w * 0.395, top, s * 0.235):  # asleep since chapter 41
        k.round()
        jumper, skin = "#8a3a34", "#b98a62"
        k.svg("M-.52 .02C-.56 -.30 -.40 -.50 -.18 -.50C.02 -.50 .16 -.38 .20 -.22L.22 .02Z").fill(jumper)
        k.svg("M-.40 -.10C-.38 -.24 -.30 -.32 -.20 -.36").stroke(FIG, 0.016, 0.5)
        k.dot(0.10, -0.29, 0.165).fill(skin)
        k.svg("M-.075 -.26C-.10 -.50 .10 -.56 .22 -.46C.29 -.41 .28 -.33 .26 -.31C.20 -.40 .08 -.40 .04 -.30C.02 -.22 -.02 -.16 -.05 -.17Z").fill(FIG)
        k.svg("M.14 -.265Q.17 -.24 .205 -.262").stroke(FIG, 0.014)
        k.svg("M-.30 -.02C-.20 -.13 .10 -.15 .34 -.10C.40 -.08 .40 0 .34 .01L-.28 .02Z").fill(jumper)
        k.oval(0.38, -0.045, 0.055, 0.038).fill(skin)
        k.dot(0.175, -0.265, 0.052).stroke(GILT, 0.012)
    _open(k, w * 0.500, top, s * 0.125)


def _open(k: Ink, x: float, y: float, u: float) -> None:
    with k.at(x, y, u):
        k.svg("M-1 -.02L-.98 -.10L0 -.05L.98 -.10L1 -.02L0 .02Z").fill("#7d2f33")
        for d in (-1, 1):
            k.svg(f"M0 -.05C{d * .20} -.22 {d * .60} -.24 {d * .92} -.12L{d * .92} -.08C{d * .60} -.17 {d * .20} -.14 0 -.02Z").fill(PAGE)
            for i in range(3):
                k.svg(f"M{d * .14} {-.135 - i * .004}C{d * .30} {-.20 - i * .002} {d * .55} -.205 {d * .80} -.14").stroke(FIG, 0.008, 0.4)


def _whale(k: Ink, roll, w: float, h: float, s: float, top: float) -> None:
    """Gold, and made of what was on the page."""
    c = k.c
    bx, by = w * 0.500, top - s * 0.014
    k.glow(bx, by, s * 0.30, GOLD, 0.95, light=True)
    with k.adding():
        k.svg(f"M{bx - s * .08} {by}C{bx - s * .10} {h * .66} {w * .36} {h * .60} {w * .33} {h * .42}L{w * .72} {h * .34}C{w * .70} {h * .58} {bx + s * .14} {h * .66} {bx + s * .08} {by}Z")
        k.shade(cairo.LinearGradient(0, by, 0, h * 0.34), [(0, GOLD, 0.55), (0.5, GOLD, 0.14), (1, GOLD, 0)])
        c.fill()
    # the sea comes first
    k.round()
    for j, (y, far) in enumerate(((0.665, 0.10), (0.615, 0.17), (0.560, 0.23))):
        c.new_path()
        for i in range(61):
            q = i / 60 * 2 - 1
            x = bx + q * s * far * 1.25 + (j - 1) * s * 0.02
            yy = h * y + math.sin(q * 9 + j * 1.3) * s * 0.010 + q * q * s * 0.02
            (c.line_to if i else c.move_to)(x, yy)
        k.stroke(GOLD, s * 0.0032, 0.75 - j * 0.12)
    x, y, u = w * 0.545, h * 0.330, s * 0.50
    k.glow(x, y, u * 0.95, GOLD, 0.42, light=True)
    with k.at(x, y, u, turn=-0.20):
        k.round()
        body = "M-.50 .00C-.34 -.17 .00 -.29 .30 -.23C.50 -.19 .60 -.07 .57 .03C.52 .14 .28 .20 .06 .175C-.16 .15 -.36 .09 -.50 .00Z"
        fluke = "M-.47 .005C-.56 -.05 -.63 -.17 -.79 -.19C-.78 -.09 -.71 -.02 -.63 .015C-.71 .05 -.77 .13 -.755 .22C-.63 .20 -.53 .10 -.45 .035Z"
        fin = "M.20 .13C.17 .26 .06 .36 -.06 .38C-.05 .27 .02 .17 .10 .125Z"
        for d in (fluke, fin, body):
            k.svg(d).fill("#1c2c40", 0.62)
            k.svg(d)
            k.shade(cairo.LinearGradient(0, -0.26, 0, 0.22), [(0, GOLD, 0.62), (0.55, GOLD, 0.20), (1, GOLD, 0.50)])
            c.fill()
            k.svg(d).stroke(GOLD, 0.0085)
        k.svg("M.565 .05C.44 .055 .30 .05 .20 .00").stroke(GOLD, 0.008)
        for i in range(6):  # grooves
            k.svg(f"M{.52 - i * .012} {.075 + i * .017}C{.36 - i * .02} {.10 + i * .016} {.20 - i * .02} {.095 + i * .015} {.08 - i * .03} {.075 + i * .015}").stroke(GOLD, 0.0045, 0.8)
        k.dot(0.265, -0.035, 0.016).fill("#fffbe8")
        k.svg("M.225 -.062Q.265 -.085 .305 -.060").stroke(GOLD, 0.006)
        k.svg("M-.06 -.245C-.10 -.31 -.16 -.33 -.20 -.32C-.18 -.28 -.18 -.24 -.17 -.215Z").fill(GOLD, 0.75)
        pts = [(-0.40, -0.03), (-0.26, -0.11), (-0.10, -0.13), (0.05, -0.18), (0.20, -0.14), (0.36, -0.17), (0.47, -0.08), (-0.14, 0.04), (0.02, 0.06)]
        for a, b in ((0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (1, 7), (7, 8), (8, 4)):  # one of the constellations
            k.line(*pts[a], *pts[b]).stroke("#fffbe8", 0.0032, 0.55)
        for px, py in pts:
            k.glow(px, py, 0.036, "#fffbe8", 0.8, light=True)
            k.dot(px, py, 0.0075).fill("#fffbe8")
        for i, (a, far) in enumerate(((-2.2, 0.17), (-1.85, 0.21), (-1.5, 0.22), (-1.15, 0.20), (-0.8, 0.15))):  # it breathes
            k.svg(f"M.33 -.235Q{.33 + math.cos(a) * far * .4} {-.24 - far * 1.05} {.33 + math.cos(a) * far * 1.15} {-.235 - far * (.72 + .06 * (i % 2))}").stroke(GOLD, 0.0075, 0.9)
            k.dot(0.33 + math.cos(a) * far * 1.2, -0.215 - far * 0.66, 0.0085).fill(GOLD)
    with k.at(w * 0.392, h * 0.598, s * 0.100, turn=0.10):  # they are still looking for it
        k.svg("M-.62 .10L.66 .06C.60 .30 .42 .40 .20 .40L-.30 .40C-.48 .38 -.58 .26 -.62 .10Z").fill(GOLD, 0.92)
        for mx, high in ((-0.28, 0.74), (0.12, 0.92), (0.44, 0.62)):
            k.line(mx, 0.08, mx, -high).stroke(GOLD, 0.028)
            for q in range(3):
                a, b = high * (0.10 + q * 0.29), high * (0.34 + q * 0.29)
                wide = 0.20 - q * 0.035
                k.svg(f"M{mx - wide} {-a}Q{mx + .02} {-a - .05} {mx + wide} {-a}Q{mx + wide * 1.25} {-(a + b) / 2} {mx + wide * .85} {-b}L{mx - wide * .85} {-b}Q{mx - wide * .55} {-(a + b) / 2} {mx - wide} {-a}Z").fill("#fff1c8", 0.82)
            k.poly((mx, -high), (mx + 0.16, -high + 0.045), (mx, -high + 0.09)).fill(GOLD)
        k.svg("M.62 .08L.94 -.10").stroke(GOLD, 0.028)
    letters = "M0 0L-.3 1M0 0L.3 1M-.18 .6L.18 .6"
    for i in range(84):  # everything that is left of the text
        q = roll()
        a = q * 5.2 + roll() * 0.7
        r = s * (0.02 + 0.30 * q) * (0.7 + 0.5 * roll())
        px, py = bx + math.cos(a) * r + (w * 0.03) * q, by - s * 0.02 - q * h * 0.60 + math.sin(a) * r * 0.25
        z = s * (0.009 + 0.012 * roll())
        if i % 3 == 0:
            with k.at(px, py, z, turn=(roll() - 0.5) * 2):
                k.svg(letters if i % 2 else "M-.3 0L.3 0M0 0L0 1M-.2 .5L.2 .5").stroke(GOLD, 0.16, 0.9 - 0.5 * q)
        else:
            k.dot(px, py, z * 0.20).fill("#fff6d8", 0.95 - 0.4 * q)
