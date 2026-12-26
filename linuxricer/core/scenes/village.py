"""Christmas Eve in a village under the snow: the tree is lit, somebody is on his way across the moon.
In a light palette it is the morning of the twenty-fifth, and the snowman has company."""

from __future__ import annotations

import math

import cairo

from .ink import Ink, dice

STYLE = ("village", "Christmas village")
HOME, LATE = "Christmas Night", "Christmas Night (Light)"
CREAM, GOLD, RED, PINE, WINE = "#fff4dc", "#f2c14e", "#dc535e", "#79b383", "#8f1f2a"
SKY = ((0, "#07191f"), (0.4, "#0f3338"), (0.72, "#2c5f55"), (1, "#8fae86"))
OTHER = {
    "light": "day", "#07191f": "#7fb3cf", "#0f3338": "#b3d3dd", "#2c5f55": "#f4e6cc", "#8fae86": "#ffd9a8", "#eaf4f0": "#ffffff", "#c8dcdc": "#eef4f8", "#a3c1c6": "#d5e4ee", "#7fa3ad": "#bdd3e2", "#5d8590": "#a3bfd3",
    "#143b30": "#3f7a58", "#0e2c25": "#2d6146", "#1c4f3d": "#4f8d66", "#0a211d": "#1f4a37", "#3d2418": "#6d4630", "#5b3524": "#96643f", "#26160f": "#4e3121", "#ffd98a": "#ffe9b8", "#fff6d8": "#fffdf4", "#f7e9c0": "#fff3cf",
    "#0b2529": "#5f8ea6"}


def draw(k: Ink, w: int, h: int, seed: int = 0) -> None:
    roll, s, c = dice(1225 + seed * 17), min(w, h), k.c
    base = h * 0.70
    k.shade(cairo.LinearGradient(0, 0, 0, base), SKY)
    c.paint()
    if not k.other:
        for _ in range(190):
            y = roll() ** 1.4 * h * 0.55
            k.dot(roll() * w, y, s * (0.0006 + 0.0019 * roll() ** 3)).fill("#fff6d8", 0.25 + roll() * 0.7)
    mx, my, mr = (w * 0.27, h * 0.24, s * 0.105) if not k.other else (w * 0.14, h * 0.44, s * 0.07)
    for r, a in ((4.2, 0.28), (2.2, 0.4)):
        k.glow(mx, my, mr * r, "#f7e9c0", a, light=True)
    k.dot(mx, my, mr)
    k.shade(cairo.RadialGradient(mx - mr * 0.3, my - mr * 0.3, mr * 0.1, mx, my, mr), [(0, "#fffdf4"), (1, "#f7e9c0")])
    c.fill()
    if not k.other:
        for dx, dy, r in ((-0.35, 0.2, 0.2), (0.3, -0.35, 0.14), (0.25, 0.4, 0.24), (-0.1, -0.5, 0.1)):
            k.dot(mx + dx * mr, my + dy * mr, mr * r).fill("#dcc890", 0.32)
        _sleigh(k, mx + mr * 0.15, my + mr * 0.05, s)

    def hill(y: float, amp: float, f: float, ph: float, hi: str, lo: str, deep: float) -> None:
        c.move_to(0, h)
        for i in range(121):
            x = w * i / 120
            c.line_to(x, y - amp * (math.sin(x / s * f + ph) + 0.45 * math.sin(x / s * f * 2.1 + ph * 2)))
        c.line_to(w, h)
        k.shade(cairo.LinearGradient(0, y - amp * 1.4, 0, y + deep), [(0, hi), (1, lo)])
        c.fill()

    def height(x: float, y: float, amp: float, f: float, ph: float) -> float:
        return y - amp * (math.sin(x / s * f + ph) + 0.45 * math.sin(x / s * f * 2.1 + ph * 2))
    hill(h * 0.60, s * 0.045, 2.3, 0.6, "#7fa3ad", "#5d8590", s * 0.2)
    for _ in range(int(w / s * 46)):  # far woods
        x = roll() * w
        _fir(k, x, height(x, h * 0.60, s * 0.045, 2.3, 0.6) + s * 0.012, s * (0.035 + roll() * 0.035), "#1c4f3d", roll() < 0.6, "#a3c1c6")
    hill(h * 0.685, s * 0.03, 2.9, 2.0, "#a3c1c6", "#7fa3ad", s * 0.22)
    row = (h * 0.685, s * 0.03, 2.9, 2.0)
    _church(k, w * 0.545, height(w * 0.545, *row) + s * 0.012, s * 0.30)
    for x, size, col, kind in ((0.055, 0.115, RED, 0), (0.165, 0.13, GOLD, 1), (0.30, 0.105, PINE, 0), (0.41, 0.125, RED, 1), (0.655, 0.11, GOLD, 0), (0.93, 0.12, RED, 1)):
        _cottage(k, w * x, height(w * x, *row) + s * 0.02, s * size, col, kind, roll)
    for _ in range(int(w / s * 15)):
        x = roll() * w
        _fir(k, x, height(x, *row) + s * 0.03, s * (0.05 + roll() * 0.05), "#143b30", True, "#c8dcdc")
    hill(h * 0.80, s * 0.026, 2.2, 0.4, "#c8dcdc", "#a3c1c6", s * 0.2)
    # a path up to the tree, and the light on it
    tx, ty = w * 0.785, h * 0.875
    k.glow(tx, ty - s * 0.02, s * 0.42, GOLD, 0.45 if not k.other else 0.12, light=True)
    _tree(k, tx, ty, s * 0.66, dice(6 + seed))
    hill(h * 0.93, s * 0.02, 1.8, 2.6, "#eaf4f0", "#c8dcdc", s * 0.16)
    _presents(k, tx, h * 0.915, s)
    _snowman(k, w * 0.60, h * 0.952, s * 0.19)
    if k.other:
        _child(k, w * 0.545, h * 0.962, s * 0.12, RED, 1)
        _child(k, w * 0.668, h * 0.958, s * 0.105, "#5c8fc0", -1)
    _lamp(k, w * 0.365, h * 0.965, s * 0.30)
    for i in range(9):  # two came by before you
        t = i / 8
        x, y = w * (0.05 + 0.25 * t), h * (0.985 - 0.045 * t + 0.008 * (i % 2))
        k.oval(x, y, s * 0.007 * (1.4 - t * 0.6), s * 0.0036 * (1.4 - t * 0.6), -0.2).fill("#7fa3ad", 0.6)
    _garland(k, w, h, s)
    for _ in range(int(230 * w / h / 1.6) if not k.other else 40):
        z = roll()
        k.dot(roll() * w, roll() * h, s * (0.0009 + 0.0042 * z ** 3)).fill("#ffffff", 0.35 + 0.6 * roll())


def _fir(k: Ink, x: float, y: float, high: float, col: str, snowy: bool, snow: str) -> None:
    k.box(x - high * 0.035, y - high * 0.12, high * 0.07, high * 0.12).fill("#26160f")
    for i in range(3):
        top, wide = y - high * (0.46 + i * 0.27), high * (0.31 - i * 0.075)
        low = top + high * 0.36
        k.poly((x, top - high * 0.02), (x + wide, low), (x + wide * 0.45, low - high * 0.03), (x, low), (x - wide * 0.45, low - high * 0.03), (x - wide, low)).fill(col)
        if snowy:
            k.poly((x, top - high * 0.02), (x + wide * 0.62, top + high * 0.21), (x + wide * 0.3, top + high * 0.17), (x + wide * 0.05, top + high * 0.24), (x - wide * 0.3, top + high * 0.16), (x - wide * 0.62, top + high * 0.21)).fill(snow, 0.85)


def _cottage(k: Ink, x: float, y: float, u: float, col: str, kind: int, roll) -> None:
    c = k.c
    wide, tall = u * 0.95, u * 0.5
    k.box(x - wide / 2, y - tall, wide, tall)
    k.shade(cairo.LinearGradient(0, y - tall, 0, y), [(0, "#26160f"), (0.2, "#5b3524"), (1, "#3d2418")])
    c.fill()
    for i in range(1, 7):  # logs
        k.line(x - wide / 2, y - tall * i / 7, x + wide / 2, y - tall * i / 7).stroke("#26160f", u * 0.008, 0.6)
    cx = x + wide * (0.24 if kind else -0.26)
    k.box(cx - u * 0.05, y - tall - u * 0.5, u * 0.1, u * 0.4).fill("#3d2418")
    k.box(cx - u * 0.065, y - tall - u * 0.53, u * 0.13, u * 0.05, u * 0.02).fill("#eaf4f0")
    k.round()
    for i in range(6):  # smoke
        t = i / 5
        k.oval(cx + math.sin(t * 4 + kind) * u * 0.07 + t * u * 0.12, y - tall - u * (0.62 + t * 0.62), u * (0.045 + t * 0.075), u * (0.04 + t * 0.055)).fill("#c8dcdc", 0.34 * (1 - t * 0.8))
    # a roof with a foot of snow on it
    k.poly((x - wide * 0.62, y - tall * 0.94), (x, y - tall - u * 0.46), (x + wide * 0.62, y - tall * 0.94)).fill("#26160f")
    c.move_to(x - wide * 0.66, y - tall * 0.93)
    k.quad(x - wide * 0.68, y - tall * 1.08, x - wide * 0.56, y - tall * 1.12)
    c.line_to(x - wide * 0.05, y - tall - u * 0.5)
    k.quad(x, y - tall - u * 0.545, x + wide * 0.05, y - tall - u * 0.5)
    c.line_to(x + wide * 0.56, y - tall * 1.12)
    k.quad(x + wide * 0.68, y - tall * 1.08, x + wide * 0.66, y - tall * 0.93)
    for i in range(5):
        a = x + wide * (0.66 - i * 0.12)
        k.quad(a - wide * 0.03, y - tall * (0.80 + 0.06 * (i % 2)), a - wide * 0.12, y - tall * 0.93 - u * 0.075 * (i + 1) * 0.92)
    c.line_to(x, y - tall - u * 0.37)
    for i in range(5):
        a = x - wide * (0.06 + i * 0.12)
        k.quad(a - wide * 0.09, y - tall - u * (0.24 - i * 0.075), a - wide * 0.12, y - tall * 0.93 - u * 0.075 * (4 - i) * 0.92)
    c.close_path()
    k.shade(cairo.LinearGradient(0, y - tall - u * 0.5, 0, y - tall * 0.8), [(0, "#eaf4f0"), (1, "#a3c1c6")])
    c.fill()
    # windows, a door, a wreath
    for wx in ((-0.29, 0.27) if kind else (-0.30, 0.02)):
        px, py, q = x + wide * wx, y - tall * 0.6, u * 0.085
        k.glow(px, py + q, u * 0.34, GOLD, 0.7 if not k.other else 0.0, light=True)
        k.box(px - q, py - q * 0.2, 2 * q, q * 2.1, q * 0.15).fill("#ffd98a")
        k.line(px, py - q * 0.2, px, py + q * 1.9).line(px - q, py + q * 0.8, px + q, py + q * 0.8).stroke("#26160f", u * 0.017)
        k.box(px - q * 1.25, py + q * 1.8, q * 2.5, q * 0.35, q * 0.17).fill("#eaf4f0")
    dx = x + wide * (0.0 if kind else 0.31)
    k.box(dx - u * 0.075, y - tall * 0.66, u * 0.15, tall * 0.66, u * 0.03).fill(col)
    k.dot(dx, y - tall * 0.44, u * 0.043).stroke("#1c4f3d", u * 0.024)
    k.dot(dx, y - tall * 0.44 + u * 0.04, u * 0.012).fill(RED)
    k.oval(x, y + u * 0.02, wide * 0.72, u * 0.055).fill("#a3c1c6")
    k.oval(x, y + u * 0.035, wide * 0.7, u * 0.05).fill("#c8dcdc")


def _church(k: Ink, x: float, y: float, u: float) -> None:
    k.box(x - u * 0.12, y - u * 0.36, u * 0.52, u * 0.36).fill("#5d8590")
    k.poly((x - u * 0.15, y - u * 0.34), (x + u * 0.13, y - u * 0.60), (x + u * 0.43, y - u * 0.34)).fill("#c8dcdc")
    k.box(x - u * 0.28, y - u * 0.68, u * 0.2, u * 0.68).fill("#7fa3ad")
    k.poly((x - u * 0.31, y - u * 0.67), (x - u * 0.18, y - u * 1.12), (x - u * 0.05, y - u * 0.67)).fill("#eaf4f0")
    k.line(x - u * 0.18, y - u * 1.1, x - u * 0.18, y - u * 1.2).line(x - u * 0.21, y - u * 1.165, x - u * 0.15, y - u * 1.165).stroke(GOLD, u * 0.012)
    for wx, wy, q in ((-0.18, 0.5, 0.035), (-0.02, 0.2, 0.032), (0.12, 0.2, 0.032), (0.26, 0.2, 0.032)):
        px, py = x + u * wx, y - u * wy
        k.glow(px, py, u * 0.16, GOLD, 0.6 if not k.other else 0, light=True)
        k.c.move_to(px - u * q, py + u * 0.05)
        k.c.line_to(px - u * q, py - u * 0.02)
        k.quad(px - u * q, py - u * 0.07, px, py - u * 0.085)
        k.quad(px + u * q, py - u * 0.07, px + u * q, py - u * 0.02)
        k.c.line_to(px + u * q, py + u * 0.05)
        k.c.close_path()
        k.fill("#ffd98a")
    k.box(x - u * 0.215, y - u * 0.15, u * 0.075, u * 0.15, u * 0.03).fill("#26160f")


def _tree(k: Ink, x: float, y: float, u: float, roll) -> None:
    c = k.c
    k.box(x - u * 0.03, y - u * 0.09, u * 0.06, u * 0.12).fill("#26160f")
    tiers = []
    for i in range(6):
        top, wide = y - u * (0.27 + i * 0.133), u * (0.31 - i * 0.045)
        low = top + u * 0.215
        n = 8
        c.move_to(x, top - u * 0.03)
        k.quad(x + wide * 0.42, top + (low - top) * 0.55, x + wide, low)
        for j in range(n):  # the hem of a branch
            a, b = x + wide * (1 - 2 * j / n), x + wide * (1 - 2 * (j + 1) / n)
            k.quad((a + b) / 2, low + u * (0.034 if j % 2 == 0 else 0.022), b, low - (u * 0.008 if j < n - 1 else 0))
        k.quad(x - wide * 0.42, top + (low - top) * 0.55, x, top - u * 0.03)
        k.shade(cairo.LinearGradient(x - wide, 0, x + wide, 0), [(0, "#0a211d"), (0.38, "#1c4f3d"), (0.6, "#143b30"), (1, "#0e2c25")])
        c.fill()
        for q in range(26):  # needles catch the light
            a = (roll() - 0.5) * 1.5
            yy = low - roll() * u * 0.075
            k.line(x + wide * a * 0.92, yy, x + wide * a * 0.98, yy + u * 0.016).stroke("#4f8d66" if k.other else "#3b7a5a", u * 0.0036, 0.55)
        for side in (-1, 1):  # snow on the tips
            k.svg(f"M{x + side * wide} {low + u * .002} Q{x + side * wide * .8} {low - u * .05} {x + side * wide * .5} {low - u * .075} Q{x + side * wide * .62} {low - u * .015} {x + side * wide} {low + u * .002}Z").fill("#eaf4f0", 0.92)
        tiers.append((low, wide))
    k.round()
    for i, (low, wide) in enumerate(tiers):  # lights along the hem, and baubles
        n = 11 - i
        pts = [(x + wide * 0.93 * math.cos(math.pi * (j + 0.5) / n), low - u * 0.028 + u * 0.034 * math.sin(math.pi * (j + 0.5) / n)) for j in range(n)]
        k.poly(*pts, close=False).stroke(GOLD, u * 0.0035, 0.55)
        for j, (px, py) in enumerate(pts):
            col = (GOLD, RED, "#7fc4e8", PINE, CREAM)[(j + i * 2) % 5]
            k.glow(px, py, u * 0.036, col, 0.8 if not k.other else 0.0, light=True)
            k.dot(px, py, u * 0.0085).fill(k.mix(col, "#ffffff", 0.45))
        for j in range(5 - i // 2):
            px, py, r = x + wide * (roll() - 0.5) * 1.35, low - u * (0.055 + roll() * 0.05), u * (0.013 + roll() * 0.006)
            col = (RED, GOLD, CREAM, WINE)[int(roll() * 4)]
            k.dot(px, py, r)
            k.shade(cairo.RadialGradient(px - r * 0.4, py - r * 0.4, r * 0.1, px, py, r), [(0, k.mix(col, "#ffffff", 0.6)), (0.5, col), (1, k.mix(col, "#200808", 0.45))])
            c.fill()
    top = y - u * 0.985
    k.glow(x, top, u * 0.15, "#fff6d8", 0.75 if not k.other else 0.3, light=True)
    k.poly(*((x + math.sin(i * math.pi / 5) * u * (0.055 if i % 2 == 0 else 0.024), top - math.cos(i * math.pi / 5) * u * (0.055 if i % 2 == 0 else 0.024)) for i in range(10))).fill(GOLD, keep=True)
    k.stroke("#fff6d8", u * 0.005)


def _presents(k: Ink, x: float, y: float, s: float) -> None:
    for dx, wide, tall, col, rib in ((-0.165, 0.075, 0.06, RED, CREAM), (-0.095, 0.055, 0.085, "#3f6f8f", GOLD), (0.06, 0.09, 0.055, GOLD, RED), (0.135, 0.06, 0.075, PINE, CREAM), (-0.03, 0.05, 0.045, CREAM, WINE)):
        px, a, b = x + s * dx, s * wide, s * tall
        k.oval(px + a / 2, y + s * 0.002, a * 0.62, s * 0.009).fill("#5d8590", 0.5)
        k.box(px, y - b, a, b).fill(col)
        k.box(px + a * 0.62, y - b, a * 0.38, b).fill("#200808", 0.16)
        k.box(px + a * 0.42, y - b, a * 0.16, b).fill(rib)
        k.box(px - a * 0.04, y - b - s * 0.012, a * 1.08, s * 0.014).fill(k.mix(col, "#ffffff", 0.16))
        k.box(px + a * 0.42, y - b - s * 0.012, a * 0.16, s * 0.014).fill(rib)
        cx, cy, q = px + a / 2, y - b - s * 0.012, a * 0.2
        k.svg(f"M{cx} {cy} C{cx - q * .6} {cy - q * 1.6} {cx - q * 1.9} {cy - q * 1.4} {cx - q * 1.6} {cy - q * .3} C{cx - q * 1.4} {cy + q * .2} {cx - q * .5} {cy + q * .1} {cx} {cy}Z"
              f"M{cx} {cy} C{cx + q * .6} {cy - q * 1.6} {cx + q * 1.9} {cy - q * 1.4} {cx + q * 1.6} {cy - q * .3} C{cx + q * 1.4} {cy + q * .2} {cx + q * .5} {cy + q * .1} {cx} {cy}Z").fill(rib)


def _snowman(k: Ink, x: float, y: float, u: float) -> None:
    c = k.c
    k.oval(x + u * 0.08, y, u * 0.42, u * 0.05).fill("#5d8590", 0.45)
    for cy, r in ((0.25, 0.28), (0.62, 0.205), (0.915, 0.145)):
        k.dot(x, y - u * cy, u * r)
        k.shade(cairo.RadialGradient(x + u * r * 0.4, y - u * (cy + r * 0.4), u * r * 0.1, x, y - u * cy, u * r), [(0, "#ffffff"), (0.6, "#eaf4f0"), (1, "#a3c1c6")])
        c.fill()
    k.round()
    for side, d in ((-1, "M0 0 L-46 -26 L-64 -20 M-46 -26 L-58 -46"), (1, "M0 0 L44 -34 L62 -30 M44 -34 L50 -54")):
        with k.at(x + side * u * 0.17, y - u * 0.66, u / 200):
            k.svg(d).stroke("#3d2418", 5)
    k.box(x - u * 0.15, y - u * 0.815, u * 0.3, u * 0.065, u * 0.03).fill(RED)
    k.poly((x + u * 0.05, y - u * 0.79), (x + u * 0.125, y - u * 0.79), (x + u * 0.15, y - u * 0.55), (x + u * 0.075, y - u * 0.55)).fill(WINE)
    for dx, dy, r in ((-0.05, 0.95, 0.016), (0.05, 0.95, 0.016), (0, 0.70, 0.016), (0, 0.61, 0.016), (0, 0.52, 0.016)):
        k.dot(x + u * dx, y - u * dy, u * r).fill("#26160f")
    k.poly((x - u * 0.01, y - u * 0.93), (x - u * 0.13, y - u * 0.895), (x - u * 0.005, y - u * 0.885)).fill("#ff8a2b" if not k.other else "#f08030")
    k.box(x - u * 0.165, y - u * 1.05, u * 0.33, u * 0.03, u * 0.012).fill("#26160f")
    k.box(x - u * 0.105, y - u * 1.25, u * 0.21, u * 0.21, u * 0.02).fill("#26160f")
    k.box(x - u * 0.105, y - u * 1.095, u * 0.21, u * 0.045).fill(RED)


def _child(k: Ink, x: float, y: float, u: float, coat: str, way: int) -> None:
    with k.at(x, y, u / 100 * way, u / 100):
        k.round()
        k.svg("M-12 0 L-10 -30 M12 0 L10 -30").stroke("#26160f", 13)
        k.svg("M-24 -26 L-18 -66 Q0 -76 18 -66 L24 -26 Q0 -18 -24 -26Z").fill(coat)
        k.svg("M14 -60 Q34 -58 44 -72").stroke(coat, 12)
        k.svg("M-14 -60 Q-30 -46 -26 -34").stroke(coat, 12)
        k.dot(46, -75, 7).fill("#1c4f3d")
        k.dot(0, -82, 16).fill("#f4cfa8")
        k.svg("M-18 -84 Q-18 -106 0 -106 Q18 -106 18 -84Z").fill(CREAM)
        k.dot(0, -108, 6).fill(coat)
        k.box(-18, -72, 36, 9, 4).fill(CREAM)
        k.dot(6, -80, 1.8).fill("#26160f")


def _lamp(k: Ink, x: float, y: float, u: float) -> None:
    k.glow(x, y - u * 0.88, u * 0.85, GOLD, 0.6 if not k.other else 0.0, light=True)
    k.box(x - u * 0.014, y - u * 0.8, u * 0.028, u * 0.8).fill("#0a211d")
    k.box(x - u * 0.045, y - u * 0.06, u * 0.09, u * 0.06, u * 0.01).fill("#0a211d")
    k.poly((x - u * 0.05, y - u * 0.8), (x + u * 0.05, y - u * 0.8), (x + u * 0.075, y - u * 0.95), (x - u * 0.075, y - u * 0.95)).fill("#ffd98a", keep=True)
    k.stroke("#0a211d", u * 0.014)
    k.line(x, y - u * 0.8, x, y - u * 0.95).stroke("#0a211d", u * 0.01)
    k.poly((x - u * 0.095, y - u * 0.945), (x, y - u * 1.03), (x + u * 0.095, y - u * 0.945)).fill("#0a211d")
    k.svg(f"M{x - u * .1} {y - u * .945} Q{x - u * .05} {y - u * 1.03} {x} {y - u * 1.055} Q{x + u * .05} {y - u * 1.03} {x + u * .1} {y - u * .945} Q{x + u * .05} {y - u * .965} {x} {y - u * .955} Q{x - u * .05} {y - u * .968} {x - u * .1} {y - u * .945}Z").fill("#eaf4f0")
    q = u * 0.06  # a bow
    k.svg(f"M{x} {y - u * .7} C{x - q} {y - u * .7 - q * 1.2} {x - q * 2} {y - u * .7 - q * .6} {x - q * 1.5} {y - u * .7 + q * .4} C{x - q} {y - u * .7 + q * .6} {x - q * .4} {y - u * .7 + q * .3} {x} {y - u * .7}Z"
          f"M{x} {y - u * .7} C{x + q} {y - u * .7 - q * 1.2} {x + q * 2} {y - u * .7 - q * .6} {x + q * 1.5} {y - u * .7 + q * .4} C{x + q} {y - u * .7 + q * .6} {x + q * .4} {y - u * .7 + q * .3} {x} {y - u * .7}Z").fill(RED)
    k.poly((x, y - u * 0.7), (x - q * 0.9, y - u * 0.56), (x - q * 0.2, y - u * 0.6)).fill(WINE)
    k.poly((x, y - u * 0.7), (x + q * 0.9, y - u * 0.56), (x + q * 0.2, y - u * 0.6)).fill(WINE)


def _sleigh(k: Ink, x: float, y: float, s: float) -> None:
    dark, u = "#0b2529", s / 1500
    with k.at(x, y, u, turn=-0.13):
        k.round()
        for i in range(4):
            with k.at(38 + i * 52, -8 - i * 4):
                k.oval(0, 0, 15, 7.5).fill(dark)
                k.svg("M12 -3 L20 -16 L28 -17 L29 -12 L21 -9 L16 3Z").fill(dark)
                k.svg("M21 -16 Q18 -27 24 -33 M21 -16 Q28 -24 33 -31 M20 -25 L15 -30 M27 -23 L25 -30").stroke(dark, 1.9)
                k.svg("M10 4 L21 13 L28 10 M7 5 L14 18 M-10 4 L-21 14 M-12 3 L-15 18").stroke(dark, 2.7)
        k.svg("M-40 2 L230 -26").stroke(dark, 1.4)
        k.svg("M-96 -18 Q-98 10 -76 12 L-40 12 Q-30 10 -26 -6 L-40 -4 Q-52 -8 -58 -4 L-84 -4 Q-90 -8 -96 -18Z").fill(dark)
        k.svg("M-100 24 L-40 24 Q-20 24 -18 10 M-84 12 L-86 24 M-48 12 L-46 24").stroke(dark, 3)
        k.svg("M-92 -8 Q-104 -34 -82 -40 Q-62 -38 -66 -8Z").fill(dark)  # the sack
        k.svg("M-62 -4 Q-64 -24 -52 -26 Q-40 -24 -42 -4Z").fill(dark)
        k.dot(-51, -31, 6.5).fill(dark)
        k.svg("M-57 -34 Q-54 -46 -40 -42 L-46 -34Z").fill(dark)
        k.svg("M-46 -20 L-30 -14").stroke(dark, 4)


def _garland(k: Ink, w: float, h: float, s: float) -> None:
    """Hung across the top of the picture, from house to house."""
    k.round()
    n = max(2, round(w / s * 1.7))
    span = w / n
    for i in range(n):
        x0, y0, y1 = i * span, h * (0.012 + 0.01 * (i % 2)), h * (0.022 - 0.01 * (i % 2))
        sag = s * 0.115
        k.c.move_to(x0, y0)
        k.quad(x0 + span / 2, y0 + sag, x0 + span, y1)
        k.stroke("#0a211d", s * 0.0042)
        for j in range(9):
            t = (j + 0.5) / 9
            x, y = x0 + span * t, (1 - t) ** 2 * y0 + 2 * t * (1 - t) * (y0 + sag) + t * t * y1
            col = (RED, GOLD, "#7fc4e8", PINE)[(j + i) % 4]
            r = s * 0.0088
            k.glow(x, y + r * 2, r * 6, col, 0.75 if not k.other else 0.12, light=True)
            k.box(x - r * 0.45, y - r * 0.3, r * 0.9, r * 0.9).fill("#0a211d")
            k.svg(f"M{x} {y + r * .4} C{x + r * 1.5} {y + r * .7} {x + r * 1.2} {y + r * 2.6} {x} {y + r * 3.5} C{x - r * 1.2} {y + r * 2.6} {x - r * 1.5} {y + r * .7} {x} {y + r * .4}Z").fill(col)
            k.oval(x - r * 0.4, y + r * 1.4, r * 0.24, r * 0.55, 0.3).fill("#ffffff", 0.85)
