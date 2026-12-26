"""The window sill, the best place in the house. At night somebody sits there and looks at the moon, and the roofs of the town are
full of friends. By day the sun is on it, somebody has melted, and the flower pot is on the floor."""

from __future__ import annotations

import math

import cairo

from .bits import bird, cloud, stars
from .ink import Ink, dice

STYLE = ("sill", "The window sill")
HOME, LATE = "Orange Cats", "Orange Cats (Light)"
WALL, WALL2, WOOD, WOOD2, SKY, SKY2, GLOW, MOON, LAMP = "#3a2614", "#2e1d0f", "#6b4524", "#4a2e17", "#12233a", "#2f5566", "#e0905a", "#ffe2a8", "#ffc94a"
ROOF, ROOF2, HOUSE, GINGER, STRIPE, CREAM, PINK, INK, TEAL, CLOTH, LEAF, POT = "#1c1f2e", "#2a2c3e", "#232536", "#f2923f", "#c4581a", "#ffe9cc", "#f2938c", "#1c1108", "#5fc8be", "#8a3f2a", "#6f9a58", "#c0603a"
GREY, COAL, STAR = "#8b8892", "#15121a", "#fff4d8"
OTHER = {"light": "day", WALL: "#fbe3bd", WALL2: "#f0cf9c", WOOD: "#fff6e4", WOOD2: "#d9b98a", SKY: "#8fd0e8", SKY2: "#d6f0f0", GLOW: "#fff0c8", MOON: "#fff3c0", ROOF: "#c96a44", ROOF2: "#dc8a5c", HOUSE: "#f4dcb8", CLOTH: "#5fb8ae",
         GINGER: "#ff9e4a", STRIPE: "#dd6a1e", CREAM: "#fff1dc"}


def draw(k: Ink, w: int, h: int, seed: int = 0) -> None:
    roll, s, c = dice(810 + seed * 7), min(w, h), k.c
    sill = h * 0.735
    x0, x1, y0 = w * 0.13, w * 0.87, h * 0.055
    # the wall
    k.shade(cairo.LinearGradient(0, 0, 0, h), [(0, WALL), (1, WALL2)])
    c.paint()
    for i in range(int(w / (s * 0.075)) + 2):  # paper with paws on it, very discreet
        for j in range(int(h / (s * 0.075)) + 2):
            if (i + j) % 2 == 0:
                _print(k, i * s * 0.075, j * s * 0.075, s * 0.011, WALL2 if not k.other else WALL2, 0.75, (i * 7 + j * 3) % 5 * 0.2 - 0.4)
    # what is outside
    c.rectangle(x0, y0, x1 - x0, sill - y0)
    with k.inside():
        _outside(k, roll, w, h, s, x0, x1, y0, sill)
    _frame(k, x0, x1, y0, sill, w, h, s)
    if k.other:  # the light comes in
        with k.adding(True, cairo.OPERATOR_OVERLAY):
            c.save()
            for a, b, q in ((0.16, 0.46, 0.55), (0.53, 0.84, 0.55)):
                k.poly((w * a, sill), (w * b, sill), (w * (b + 0.16), h), (w * (a + 0.16), h)).fill("#ffffff", q)
            c.restore()
    _curtain(k, x0 - s * 0.045, y0 - s * 0.02, s, h, 1)
    _curtain(k, x1 + s * 0.045, y0 - s * 0.02, s, h, -1)
    k.box(x0 - s * 0.12, y0 - s * 0.035, x1 - x0 + s * 0.24, s * 0.014, s * 0.007).fill(WOOD2)
    # the sill itself
    k.box(x0 - s * 0.06, sill, x1 - x0 + s * 0.12, s * 0.042, s * 0.008).fill(WOOD)
    k.box(x0 - s * 0.06, sill + s * 0.030, x1 - x0 + s * 0.12, s * 0.012, s * 0.005).fill(WOOD2)
    k.shade(cairo.LinearGradient(0, sill + s * 0.042, 0, sill + s * 0.085), [(0, INK, 0.35), (1, INK, 0)])
    c.rectangle(x0 - s * 0.05, sill + s * 0.042, x1 - x0 + s * 0.10, s * 0.045)
    c.fill()
    if k.other:
        _day(k, roll, w, h, s, sill, x0, x1)
    else:
        _night(k, roll, w, h, s, sill, x0, x1)


def _print(k: Ink, x: float, y: float, r: float, col: str, a: float = 1.0, turn: float = 0.0) -> None:
    with k.at(x, y, r, turn=turn):
        for dx, dy in ((-0.85, -0.2), (-0.32, -0.85), (0.32, -0.85), (0.85, -0.2)):
            k.oval(dx, dy, 0.27, 0.38)
        k.svg("M0 -.15C.45 -.15 .85 .55 .7 .85C.55 1.1 .25 .85 0 .85C-.25 .85 -.55 1.1 -.7 .85C-.85 .55 -.45 -.15 0 -.15Z").fill(col, a)


def _outside(k: Ink, roll, w: float, h: float, s: float, x0: float, x1: float, y0: float, y1: float) -> None:
    c = k.c
    k.shade(cairo.LinearGradient(0, y0, 0, y1), [(0, SKY), (0.62, SKY2), (1, GLOW)])
    c.rectangle(x0, y0, x1 - x0, y1 - y0)
    c.fill()
    if not k.other:
        with k.at(x0, y0):
            stars(k, roll, 130, x1 - x0, (y1 - y0) * 0.75, s * 1.6, STAR)
        x, y, r = w * 0.335, h * 0.275, s * 0.115
        k.glow(x, y, r * 3.6, MOON, 0.42, light=True)
        k.dot(x, y, r).fill(MOON)
        k.dot(x, y, r)
        k.c.new_path()
        _print(k, x - r * 0.04, y - r * 0.02, r * 0.52, k.mix(MOON, GLOW, 0.55), 0.62, -0.2)  # everybody sees what they want to see
    else:
        x, y, r = w * 0.27, h * 0.20, s * 0.062
        k.dot(x, y, r * 2.6).fill(MOON, 0.35)
        k.dot(x, y, r * 1.7).fill(MOON, 0.5)
        k.dot(x, y, r).fill("#ffffff")
        for cx, cy, r in ((0.44, 0.18, 0.10), (0.69, 0.27, 0.13), (0.20, 0.36, 0.09)):
            cloud(k, roll, w * cx, h * cy, s * r, "#ffffff", 0.92)
    # the town, in two rows
    base = y1 + s * 0.02
    for row, (top, col, deep) in enumerate(((h * 0.50, ROOF2, HOUSE), (h * 0.60, ROOF, ROOF2))):
        x = x0 - s * 0.05 * (row + 1)
        while x < x1:
            u, tall = s * (0.11 + 0.08 * roll()), top + (roll() - 0.35) * s * 0.085
            body = k.mix(deep, GLOW, 0.16 * (1 - row)) if not k.other else deep if row == 0 else "#fbe9cb"
            k.box(x, tall, u, base - tall).fill(body)
            kind, lift = roll(), s * (0.035 + 0.04 * roll())
            if kind < 0.55:
                k.poly((x - s * 0.010, tall), (x + u * 0.5, tall - lift), (x + u + s * 0.010, tall)).fill(col)
                peak = (x + u * 0.5, tall - lift)
            else:
                k.poly((x - s * 0.008, tall), (x + u * 0.16, tall - lift * 0.7), (x + u * 0.84, tall - lift * 0.7), (x + u + s * 0.008, tall)).fill(col)
                peak = (x + u * 0.5, tall - lift * 0.7)
            q = roll()
            if q < 0.45:  # a chimney
                k.box(x + u * 0.70, tall - lift * 1.0, s * 0.016, lift).fill(col)
                if not k.other:
                    for i in range(4):
                        k.dot(x + u * 0.70 + s * 0.008 + s * 0.006 * i * i * 0.5, tall - lift * 1.1 - s * 0.018 * i, s * (0.006 + 0.004 * i)).fill(SKY2, 0.5 - i * 0.1)
            elif q < 0.88 and not k.other:
                _sitter(k, peak[0], peak[1] + s * 0.002, s * (0.034 + 0.010 * row), COAL, roll() < 0.5)
            n, m = max(2, int(u / (s * 0.034))), 5
            for i in range(n):
                for j in range(m):
                    if roll() < (0.42 if not k.other else 0.9):
                        wx, wy = x + (i + 0.5) * u / n - s * 0.007, tall + s * 0.022 + j * s * 0.036
                        k.box(wx, wy, s * 0.014, s * 0.019).fill(LAMP if not k.other else SKY, 0.92 if not k.other else 0.75)
            x += u + s * 0.004
    if k.other:  # birds on a wire
        k.c.move_to(x0, h * 0.40)
        k.quad(w * 0.5, h * 0.475, x1, h * 0.385).stroke(INK, s * 0.0022)
        for q in (0.60, 0.635, 0.665, 0.74):
            x = w * q
            y = h * (0.40 + 0.0) + (1 - abs(q - 0.5) * 2.2) * h * 0.030 - (q - 0.5) * h * 0.02
            with k.at(x, y - s * 0.008, s * 0.012, turn=0.2):
                k.oval(0, 0, 1.15, 0.8).dot(0.85, -0.7, 0.55).fill(INK)
                k.poly((1.35, -0.75), (1.95, -0.6), (1.35, -0.45)).fill(LAMP)
                k.poly((-0.9, -0.2), (-2.1, 0.5), (-0.9, 0.4)).fill(INK)
        bird(k, w * 0.38, h * 0.33, s * 0.018, INK)


def _sitter(k: Ink, x: float, y: float, u: float, col: str, left: bool = True) -> None:
    """Somebody on a roof, far away."""
    with k.at(x, y, -u if left else u, u):
        k.svg("M-.34 0C-.42 -.40 -.22 -.62 -.12 -.80L-.20 -1.22L-.02 -1.04L.14 -1.04L.30 -1.24L.28 -.84C.28 -.70 .20 -.64 .14 -.60C.30 -.40 .30 -.20 .28 0Z").fill(col)
        k.round()
        k.svg("M-.26 -.06C-.70 0 -.74 -.34 -.58 -.52").stroke(col, 0.13)


def _frame(k: Ink, x0: float, x1: float, y0: float, y1: float, w: float, h: float, s: float) -> None:
    b, mid = s * 0.022, (x0 + x1) / 2
    k.box(x0 - b, y0 - b, x1 - x0 + 2 * b, y1 - y0 + b).box(x0, y0, x1 - x0, y1 - y0)
    k.c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    k.fill(WOOD)
    k.c.set_fill_rule(cairo.FILL_RULE_WINDING)
    k.box(mid - b * 0.6, y0, b * 1.2, y1 - y0).box(x0, y0 + (y1 - y0) * 0.235, x1 - x0, b * 0.75).fill(WOOD)
    for x in (x0, mid + b * 0.6):
        k.box(x, y0, s * 0.004, y1 - y0).fill(WOOD2, 0.8)
    k.box(x0, y0, x1 - x0, s * 0.004).fill(WOOD2, 0.8)
    for a in (x0 + (x1 - x0) * 0.10, mid + (x1 - x0) * 0.24):  # the glass
        k.poly((a, y1), (a + s * 0.05, y1), (a + s * 0.27, y0), (a + s * 0.22, y0)).fill("#ffffff", 0.045 if not k.other else 0.20)


def _curtain(k: Ink, x: float, y: float, s: float, h: float, side: int) -> None:
    far = h * 0.86
    with k.at(x, y, side, 1):
        k.svg(f"M{-s * .075} 0L{s * .150} 0C{s * .145} {far * .25} {s * .110} {far * .42} {s * .015} {far * .56}C{s * .045} {far * .72} {s * .060} {far * .86} {s * .070} {far}L{-s * .075} {far}Z").fill(CLOTH, keep=True)
        with k.inside():
            for i in range(6):
                a = -0.06 + i * 0.036
                k.svg(f"M{s * a} 0C{s * a} {far * .3} {s * (a * .55 - .012)} {far * .45} {s * (a * .25 - .022)} {far * .56}C{s * (a * .5 - .01)} {far * .75} {s * (a * .72)} {far * .9} {s * (a * .75)} {far}").stroke(INK, s * 0.012, 0.13)
            if not k.other:
                k.shade(cairo.LinearGradient(-s * 0.08, 0, s * 0.15, 0), [(0, INK, 0.55), (0.6, INK, 0.12), (1, MOON, 0.16)])
                k.c.paint()
            for i in range(3):  # somebody climbed here
                k.svg(f"M{s * (.01 + i * .012)} {far * .20}L{s * (.004 + i * .012)} {far * .30}").stroke(WALL2, s * 0.0035)
        k.svg(f"M{-s * .076} {far * .545}Q{-s * .02} {far * .585} {s * .022} {far * .548}L{s * .018} {far * .575}Q{-s * .02} {far * .612} {-s * .076} {far * .572}Z").fill(LAMP)


def _pot(k: Ink, x: float, y: float, u: float) -> None:
    with k.at(x, y, u):
        k.round()
        for a, far in ((-2.5, 0.85), (-2.1, 1.05), (-1.75, 1.2), (-1.35, 1.2), (-1.0, 1.05), (-0.6, 0.85)):
            ex, ey = math.cos(a) * far, -0.62 + math.sin(a) * far * 0.9
            k.c.move_to(0, -0.6)
            k.quad(math.cos(a) * far * 0.3, -0.62 + math.sin(a) * far * 0.8, ex, ey).stroke(LEAF, 0.045)
            for q in (0.45, 0.7, 1.0):
                for d in (-0.8, 0.8):
                    k.oval(ex * q + math.cos(a + d) * 0.12, -0.62 + (ey + 0.62) * q + math.sin(a + d) * 0.12, 0.16, 0.062, a + d).fill(LEAF)
        k.poly((-0.36, -0.62), (0.36, -0.62), (0.27, 0), (-0.27, 0)).fill(POT)
        k.box(-0.42, -0.72, 0.84, 0.17, 0.03).fill(k.mix(POT, CREAM, 0.15))
        k.poly((0.12, -0.55), (0.36, -0.55), (0.27, 0), (0.08, 0)).fill(INK, 0.18)


def _tail(k: Ink, d: str, wide: float, rings: float = 0.10) -> None:
    c = k.c
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    k.svg(d).stroke(GINGER, wide)
    c.set_dash([rings * 0.42, rings])
    c.set_line_cap(cairo.LINE_CAP_BUTT)
    k.svg(d).stroke(STRIPE, wide)
    c.set_dash([])
    k.round()


def _night(k: Ink, roll, w: float, h: float, s: float, sill: float, x0: float, x1: float) -> None:
    _pot(k, x1 - s * 0.10, sill, s * 0.155)
    x, u = w * 0.605, s * 0.60
    with k.at(x, sill + s * 0.012, u):  # the back of a large cat
        k.round()
        body = "M-.27 0C-.39 -.14 -.35 -.36 -.22 -.50C-.16 -.57 -.13 -.62 -.12 -.68L.12 -.68C.13 -.62 .16 -.57 .22 -.50C.36 -.36 .41 -.14 .29 0Z"
        head = "M-.205 -.70C-.215 -.76 -.21 -.80 -.20 -.84L-.215 -1.02L-.085 -.905Q0 -.935 .085 -.905L.205 -1.03L.195 -.82C.235 -.70 .17 -.555 0 -.555C-.12 -.555 -.19 -.61 -.205 -.70Z"
        k.oval(0.02, 0.0, 0.42, 0.030).fill(INK, 0.35)
        _tail(k, "M.10 -.042C.34 -.05 .43 .02 .38 .11C.33 .19 .21 .20 .22 .29C.23 .36 .33 .355 .33 .29", 0.072)
        for d in (body, head):
            k.svg(d).fill(GINGER, keep=True)
            with k.inside():
                if d is body:
                    for i in range(6):
                        y = -0.49 + i * 0.080
                        far = 0.20 + 0.035 * i
                        for q in (-1, 1):
                            k.svg(f"M{q * (far + .10)} {y - .03}Q{q * far * .8} {y + .05} {q * (.075 + .01 * i)} {y + .028}Q{q * far * .8} {y + .012} {q * (far + .10)} {y - .07}Z").fill(STRIPE)
                    k.svg("M-.018 -.60L.018 -.60L.024 0L-.024 0Z").fill(STRIPE)
                else:
                    for q in (-0.072, 0, 0.072):
                        k.svg(f"M{q - .017} -.95L{q + .017} -.95L{q * .75 + .006} -.755L{q * .75 - .006} -.755Z").fill(STRIPE)
                    for q in (-1, 1):
                        k.svg(f"M{q * .23} -.735Q{q * .16} -.70 {q * .10} -.715Q{q * .16} -.685 {q * .23} -.70ZM{q * .23} -.665Q{q * .15} -.625 {q * .09} -.65Q{q * .15} -.605 {q * .22} -.63Z").fill(STRIPE)
                # the moon on one side, the dark room on the other
                k.shade(cairo.LinearGradient(-0.40, 0, 0.42, 0), [(0, MOON, 0.42), (0.22, MOON, 0.05), (0.45, INK, 0.06), (1, INK, 0.52)])
                k.c.paint()
        k.svg("M-.195 -.86L-.205 -.985L-.115 -.905ZM.185 -.86L.195 -.985L.11 -.905Z").fill(STRIPE)
        k.svg("M-.205 -.70C-.215 -.76 -.21 -.80 -.20 -.84L-.215 -1.02M-.27 0C-.39 -.14 -.35 -.36 -.22 -.50C-.18 -.54 -.155 -.57 -.145 -.60").stroke(MOON, 0.007, 0.85)
        for y, z in ((-0.695, -0.735), (-0.675, -0.68), (-0.655, -0.625)):  # whiskers, seen past the cheek
            k.line(-0.20, y, -0.33, z).stroke(CREAM, 0.004, 0.75)
    # a mug, very near the edge
    mx, my, m = w * 0.300, sill, s * 0.055
    with k.at(mx, my, m):
        k.dot(0.62, -0.55, 0.30).stroke(TEAL, 0.15)
        k.box(-0.5, -1.1, 1.05, 1.1, 0.12).fill(TEAL)
        _print(k, 0.0, -0.52, 0.27, CREAM)
        k.svg("M-.2 -1.25C-.4 -1.5 0 -1.65 -.15 -1.95M.2 -1.25C0 -1.5 .4 -1.65 .25 -1.95").round().stroke(CREAM, 0.07, 0.4)
    # and the small one, who has seen something under the radiator
    _kitten(k, w * 0.400, sill + s * 0.010, s * 0.185)
    for i in range(int((x1 - x0) / (s * 0.045))):  # lights along the window
        q = i / ((x1 - x0) / (s * 0.045))
        x = x0 + (x1 - x0) * q
        y = h * 0.055 + math.sin((q * 5 % 1) * math.pi) * s * 0.034
        k.glow(x, y, s * 0.030, LAMP, 0.55, light=True)
        k.dot(x, y, s * 0.0055).fill((LAMP, GLOW, CREAM)[i % 3])


def _kitten(k: Ink, x: float, y: float, u: float) -> None:
    with k.at(x, y, u):
        k.round()
        k.svg("M-.36 -.08C-.62 -.06 -.70 -.30 -.56 -.42").stroke(GREY, 0.10)
        k.svg("M-.40 0C-.46 -.26 -.24 -.42 0 -.42C.20 -.42 .34 -.26 .32 0Z").fill(GREY)
        k.svg("M-.12 0C-.12 -.16 .12 -.18 .16 0Z").fill(CREAM)
        k.svg("M-.10 -.42C-.16 -.52 -.14 -.62 -.12 -.68L-.10 -.92L.06 -.79Q.17 -.82 .28 -.79L.44 -.92L.46 -.68C.52 -.48 .38 -.32 .17 -.32C.04 -.32 -.05 -.36 -.10 -.42Z").fill(GREY)
        k.poly((-0.07, -0.74), (-0.06, -0.85), (0.02, -0.785)).poly((0.41, -0.74), (0.40, -0.85), (0.32, -0.785)).fill(PINK)
        for d in (-1, 1):
            k.dot(0.17 + d * 0.125, -0.58, 0.072).fill(LAMP)
            k.dot(0.17 + d * 0.125, -0.575, 0.052).fill(INK)
            k.dot(0.19 + d * 0.125, -0.605, 0.017).fill("#ffffff")
            for q in (-0.02, 0.03):
                k.line(0.17 + d * 0.15, -0.46 + q, 0.17 + d * 0.36, -0.48 + q * 2).stroke(CREAM, 0.010, 0.8)
        k.poly((0.14, -0.495), (0.20, -0.495), (0.17, -0.46)).fill(PINK)
        for a in (-0.02, 0.18):
            k.oval(a, -0.01, 0.075, 0.045).fill(CREAM)


def _day(k: Ink, roll, w: float, h: float, s: float, sill: float, x0: float, x1: float) -> None:
    c = k.c
    # melted: on its back, four white socks, one tail over the edge
    x, u = w * 0.545, s * 0.66
    with k.at(x, sill + s * 0.008, u):
        k.round()
        k.oval(0.0, 0.0, 0.62, 0.026).fill(INK, 0.22)
        _tail(k, "M.50 -.05C.66 -.04 .66 .08 .62 .16C.58 .24 .62 .33 .70 .31", 0.066)
        k.svg("M.24 -.18C.34 -.34 .46 -.36 .52 -.30").stroke(GINGER, 0.085)
        k.dot(0.525, -0.30, 0.052).fill(CREAM)
        body = "M-.44 0C-.52 -.10 -.40 -.24 -.24 -.25C-.10 -.30 .16 -.31 .34 -.24C.50 -.18 .58 -.06 .52 0Z"
        k.svg(body).fill(GINGER, keep=True)
        with k.inside():
            for i in range(8):
                a = -0.30 + i * 0.105
                k.svg(f"M{a - .03} 0Q{a - .045} -.07 {a} -.125Q{a - .005} -.06 {a + .028} 0Z").fill(STRIPE)
            k.svg("M-.36 -.17C-.20 -.31 .20 -.35 .42 -.20C.24 -.13 -.14 -.10 -.36 -.17Z").fill(CREAM)
            k.shade(cairo.LinearGradient(0, -0.32, 0, 0), [(0, "#ffffff", 0.28), (0.5, "#ffffff", 0), (1, STRIPE, 0.25)])
            c.paint()
        k.svg("M.14 -.20C.10 -.36 .20 -.42 .27 -.40").stroke(GINGER, 0.085)
        k.dot(0.275, -0.40, 0.052).fill(CREAM)
        k.svg("M-.28 -.18C-.34 -.34 -.46 -.40 -.55 -.36").stroke(GINGER, 0.078)
        k.dot(-0.555, -0.36, 0.048).fill(CREAM)
        k.svg("M-.18 -.20C-.18 -.33 -.12 -.36 -.07 -.33").stroke(GINGER, 0.074)
        k.dot(-0.062, -0.33, 0.046).fill(CREAM)
        for bx, by in ((0.275, -0.40), (0.525, -0.30), (-0.555, -0.36), (-0.062, -0.33)):
            _print(k, bx, by, 0.024, PINK)
        with k.at(-0.50, -0.125, 1, turn=-0.35):  # the head, upside down more or less
            k.svg("M-.165 -.02C-.175 -.06 -.17 -.09 -.165 -.12L-.18 -.25L-.07 -.165Q0 -.185 .07 -.165L.17 -.25L.165 -.11C.20 .03 .13 .125 0 .125C-.12 .125 -.155 .06 -.165 -.02Z").fill(GINGER)
            k.poly((-0.15, -0.14), (-0.155, -0.21), (-0.09, -0.158)).poly((0.145, -0.14), (0.15, -0.21), (0.09, -0.158)).fill(PINK)
            for q in (-0.05, 0, 0.05):
                k.line(q, -0.168, q * 0.8, -0.105).stroke(STRIPE, 0.020)
            k.oval(-0.042, 0.055, 0.056, 0.046).oval(0.042, 0.055, 0.056, 0.046).fill(CREAM)
            k.poly((-0.022, 0.012), (0.022, 0.012), (0, 0.036)).fill(PINK)
            k.svg("M-.040 .065Q-.018 .088 0 .060Q.018 .088 .040 .065M-.115 -.030Q-.075 .010 -.035 -.030M.035 -.030Q.075 .010 .115 -.030").stroke(INK, 0.013)
            for d in (-1, 1):
                for q in (0.03, 0.06):
                    k.line(d * 0.09, q, d * 0.24, q * 1.7 - 0.03).stroke("#ffffff", 0.006)
                    k.line(d * 0.16, q - 0.05, d * 0.125, q - 0.045).stroke(STRIPE, 0.013)
    # the small one has work to do: birds
    _kitten(k, w * 0.815, sill + s * 0.006, s * 0.20)
    # and this was nobody
    px, py = w * 0.255, h * 0.945
    k.oval(px, py + s * 0.012, s * 0.15, s * 0.016).fill(INK, 0.18)
    k.svg(f"M{px - s * .11} {py + s * .012}Q{px - s * .03} {py - s * .05} {px + s * .06} {py + s * .006}Q{px} {py + s * .022} {px - s * .11} {py + s * .012}Z").fill("#7a4a2c")
    with k.at(px + s * 0.055, py - s * 0.012, s * 0.115, turn=1.35):
        _pot(k, 0, 0.3, 1.0)
    for dx, dy, a, z in ((-0.10, -0.004, 0.3, 0.030), (-0.055, 0.016, 1.8, 0.024), (0.0, 0.020, 2.9, 0.020), (-0.135, 0.012, 0.9, 0.018)):
        with k.at(px + s * dx, py + s * dy, s * z, turn=a):
            k.poly((-1, 0.4), (-0.3, -0.7), (0.8, -0.3), (0.5, 0.6)).fill(POT)
    for i in range(5):  # the way they went
        _print(k, px + s * (0.22 + i * 0.075), py + s * (0.018 if i % 2 else -0.004), s * 0.011, "#7a4a2c", 0.75 - i * 0.12, 1.5)
    for _ in range(26):  # dust in the sun
        k.dot(w * (0.2 + 0.7 * roll()), h * (0.25 + 0.7 * roll()), s * (0.0012 + 0.0022 * roll())).fill("#ffffff", 0.7)
