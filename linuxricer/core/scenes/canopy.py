"""A river town that grew instead of being built: towers of gardens, a glasshouse as big as a hill, and a boat going home
with its lantern lit. In a light palette it is market day, the sun does the work, and somebody small has the watering can."""

from __future__ import annotations

import math

import cairo

from .ink import TAU, Ink, dice

STYLE = ("canopy", "Canopy")
HOME, LATE = "Solarpunk Canopy", "Solarpunk Canopy (Light)"
SUN, TEAL, CLAY, ROSE, LILAC, CREAM = "#f1bd4f", "#83d9cf", "#f08a72", "#e58aa0", "#d1a7d8", "#f0f5e7"
CELL, CELL2, WOOD, WOOD2, SKIN = "#1f4e6b", "#2f7390", "#8a5a38", "#5e3a24", "#b9794f"
G1, G2, G3, DARK, LAMP, WALL, WALL2 = "#4c9a62", "#2f7450", "#1f523c", "#0a1f19", "#ffd982", "#a9c4b8", "#5b7f78"
KEEP = frozenset((WOOD, WOOD2, SKIN))
OTHER = {
    "light": "day", "#0a1a22": "#79c1d6", "#113639": "#b4dfdc", "#2b6b60": "#f2eecb", "#b98f52": "#ffdf98",
    "#27595a": "#bfdcc0", "#1d4a48": "#a3cda9", "#1a4139": "#7dba86", "#15352c": "#5fa56b", "#0f2922": "#458a57", DARK: "#1d5138",
    G1: "#94d47c", G2: "#5fa564", G3: "#3a8450", WALL: "#fffbee", WALL2: "#cfdccb", LAMP: "#ffe9ae",
    "#0f343c": "#5fb9c8", "#1d5a62": "#8ed4d6", "#4aa39c": "#dff5ec", "#123c44": "#6cc0cc"}


def draw(k: Ink, w: int, h: int, seed: int = 0) -> None:
    roll, s, c = dice(2140 + seed * 29), min(w, h), k.c
    hz = h * 0.625
    k.shade(cairo.LinearGradient(0, 0, 0, hz * 1.04), [(0, "#0a1a22"), (0.45, "#113639"), (0.84, "#2b6b60"), (1, "#b98f52")])
    c.paint()
    _sky(k, w, h, s, roll)
    # hills with terraces, far to near
    _terraces(k, w, h, hz - s * 0.02, s * 0.055, 2.1, 0.4, "#27595a", "#1d4a48", s, 5)
    for x, tall in ((0.40, 0.23), (0.465, 0.17), (0.555, 0.28), (0.885, 0.24), (0.965, 0.33), (0.045, 0.26), (0.125, 0.20)):
        _tower(k, w * x, hz + s * 0.02, s * tall, s, 2, roll)
    for x, tall, a in ((0.505, 0.20, 0.3), (0.605, 0.155, 1.2), (0.835, 0.21, 0.8), (0.18, 0.17, 1.7)):
        _mill(k, w * x, hz + s * 0.01, s * tall, a, s)
    _terraces(k, w, h, hz + s * 0.035, s * 0.032, 2.9, 2.2, "#1a4139", "#15352c", s, 6)
    for i in range(int(w / s * 26)):
        x = roll() * w
        _tree(k, x, hz + s * (0.035 + 0.03 * roll()), s * (0.014 + 0.018 * roll()), roll, 1)
    for x, size in ((0.075, 0.075), (0.165, 0.06), (0.425, 0.065), (0.50, 0.055), (0.93, 0.08)):
        _house(k, w * x, hz + s * 0.075, s * size, roll, s)
    _dome(k, w * 0.725, hz + s * 0.105, s * 0.245, s, roll)
    _tower(k, w * 0.27, hz + s * 0.125, s * 0.62, s, 0, dice(9 + seed))
    _river(k, w, h, hz + s * 0.07, s, roll)
    for i in range(int(w / s * 17)):  # bushes on both banks
        t = roll()
        y = hz + s * 0.10 + (h - hz) * 0.42 * t
        left, right = _banks(w, h, hz + s * 0.07, y)
        side = roll() < 0.5
        x = left - roll() * left if side else right + roll() * (w - right)
        if x < 0 or x > w or (abs(x - w * 0.725) < s * 0.26 and t < 0.25):
            continue
        _tree(k, x, y, s * (0.016 + 0.028 * t + 0.012 * roll()), roll, 0)
    _boat(k, w * 0.475, h * 0.842, s * 0.00092)
    _lilies(k, w, h, hz, s, roll)
    _jetty(k, w, h, s)
    _front(k, w, h, s, dice(3 + seed))
    if not k.other:
        for _ in range(int(w / s * 40)):  # fireflies
            x, y = roll() * w, h * (0.52 + 0.46 * roll())
            k.glow(x, y, s * 0.012, SUN, 0.75, light=True)
            k.dot(x, y, s * 0.0018).fill(LAMP)
    else:
        for x, y, col, t in ((0.375, 0.60, CLAY, 0.4), (0.60, 0.83, SUN, -0.5), (0.655, 0.80, LILAC, 0.3), (0.115, 0.66, ROSE, -0.3)):
            _butterfly(k, w * x, h * y, s * 0.017, col, t)


def _sky(k: Ink, w: float, h: float, s: float, roll) -> None:
    c = k.c
    if not k.other:
        for _ in range(int(240 * w / h / 1.7)):
            k.dot(roll() * w, roll() ** 1.3 * h * 0.55, s * (0.0005 + 0.0017 * roll() ** 3)).fill(CREAM, 0.25 + 0.7 * roll())
        for n, (y, col, a) in enumerate(((0.20, TEAL, 0.10), (0.27, "#94d47c", 0.085), (0.14, LILAC, 0.06))):  # northern lights
            with k.adding():
                for i in range(130):
                    t = i / 130
                    x = w * (0.30 + 0.75 * t)
                    top = h * (y - 0.10 + 0.05 * math.sin(t * 6 + n * 2) + 0.02 * math.sin(t * 17 + n))
                    k.shade(cairo.LinearGradient(0, top, 0, top + h * 0.22), [(0, col, 0), (0.55, col, a * (1.4 + math.sin(t * 23 + n * 3)) * math.sin(t * math.pi)), (1, col, 0)])
                    k.box(x, top, w * 0.0125, h * 0.22)
                    c.fill()
        x, y, r = w * 0.485, h * 0.165, s * 0.052
        k.glow(x, y, r * 4, CREAM, 0.30, light=True)
        c.new_path()
        c.arc(x, y, r, 0.456, 4.672)
        c.arc_negative(x + r * 0.46, y - r * 0.30, r * 0.86, 4.091, 1.036)
        c.close_path()
        k.fill(CREAM)
    else:
        x, y, r = w * 0.485, h * 0.30, s * 0.155
        for i in range(32):  # the sun, as on a tile
            a0 = i / 32 * TAU
            q = r * (1.75 if i % 2 else 1.42)
            k.poly((x + math.cos(a0 - 0.045) * r * 1.16, y + math.sin(a0 - 0.045) * r * 1.16), (x + math.cos(a0) * q, y + math.sin(a0) * q), (x + math.cos(a0 + 0.045) * r * 1.16, y + math.sin(a0 + 0.045) * r * 1.16)).fill("#ffe9ae", 0.95)
        k.dot(x, y, r * 1.09).fill("#fff6d8")
        k.dot(x, y, r)
        k.shade(cairo.RadialGradient(x, y - r * 0.4, 0, x, y, r), [(0, "#ffe6a0"), (1, SUN)])
        c.fill()
        for yy, x0, long in ((0.12, 0.62, 0.30), (0.21, 0.03, 0.26), (0.36, 0.66, 0.24), (0.44, 0.36, 0.20)):
            _cloud(k, w * x0, h * yy, s * long)
        for i, (bx, by) in enumerate(((0.35, 0.13), (0.375, 0.108), (0.40, 0.125), (0.425, 0.15), (0.445, 0.178))):  # cranes
            k.round()
            c.move_to(w * bx - s * 0.02, h * by - s * 0.008)
            k.quad(w * bx - s * 0.008, h * by - s * 0.012, w * bx, h * by)
            k.quad(w * bx + s * 0.008, h * by - s * 0.012, w * bx + s * 0.02, h * by - s * 0.006 + (i % 2) * s * 0.004)
            k.stroke("#1d5138", s * 0.0030, 0.8)
    _glider(k, w * 0.60, h * 0.115 if not k.other else h * 0.17, s * 0.00072)


def _cloud(k: Ink, x: float, y: float, u: float) -> None:
    for dx, dy, r in ((0.18, 0, 0.11), (0.34, -0.07, 0.15), (0.54, -0.04, 0.13), (0.72, 0.01, 0.10), (0.84, 0.03, 0.07), (0.08, 0.04, 0.065)):
        k.dot(x + dx * u, y + dy * u, r * u)
    k.box(x + 0.02 * u, y + 0.0 * u, 0.88 * u, 0.105 * u, 0.052 * u).fill("#ffffff", 0.62)


def _glider(k: Ink, x: float, y: float, q: float) -> None:
    """Its wings are its engine."""
    with k.at(x, y, q, turn=-0.10):
        k.svg("M-150 -6 Q-60 -44 0 -12 Q60 -44 150 -6 Q70 -18 8 10 L-8 10 Q-70 -18 -150 -6Z").fill(CELL2)
        for i in range(-6, 7):
            if i:
                k.line(i * 20, -26 + abs(i) * 2.6, i * 18, -8 + abs(i) * 0.4)
        k.stroke(TEAL, 1.6, 0.8)
        k.svg("M-150 -6 Q-60 -44 0 -12 Q60 -44 150 -6").stroke(CREAM, 3.4)
        k.svg("M-20 8 Q0 -4 22 8 Q26 22 0 24 Q-24 22 -20 8Z").fill(CREAM)
        k.svg("M2 6 Q18 6 20 14 L4 14Z").fill(CELL)
        k.svg("M-22 14 L-70 20 L-84 8 L-78 26 L-22 20Z").fill(CREAM)
    if not k.other:
        k.glow(x, y + 16 * q, 40 * q, LAMP, 0.9, light=True)


def _terraces(k: Ink, w: float, h: float, y: float, amp: float, f: float, ph: float, hi: str, lo: str, s: float, n: int) -> None:
    """Every step of the hill is a field."""
    for j in range(n):
        k.c.move_to(0, h)
        for i in range(121):
            x = w * i / 120
            k.c.line_to(x, y + j * s * 0.0135 * (1 + j * 0.16) - amp * (1 - j * 0.10) * (math.sin(x / s * f + ph + j * 0.10) + 0.5 * math.sin(x / s * f * 2.3 + ph * 2 + j * 0.16)))
        k.c.line_to(w, h)
        k.c.close_path()
        k.fill(hi if j % 2 == 0 else lo)


def _tree(k: Ink, x: float, y: float, r: float, roll, far: int) -> None:
    cols = (G1, G2, G3) if not far else ("#2f7450", "#1f523c", "#15352c")
    k.box(x - r * 0.10, y - r * 0.9, r * 0.2, r * 0.95).fill(WOOD2)
    for dx, dy, q, i in ((-0.55, -1.0, 0.62, 2), (0.55, -0.95, 0.60, 2), (0, -1.35, 0.80, 1), (-0.18, -1.55, 0.48, 0), (-0.55, -1.15, 0.30, 1), (0.42, -1.10, 0.26, 1)):
        k.dot(x + dx * r, y + dy * r, q * r).fill(cols[i])
    if not far and roll() < 0.45:
        col = (CLAY, SUN, ROSE)[int(roll() * 3)]
        for _ in range(6):
            k.dot(x + (roll() - 0.5) * 1.4 * r, y - r * (0.85 + 0.9 * roll()), r * 0.095).fill(col)


def _mill(k: Ink, x: float, y: float, tall: float, a: float, s: float) -> None:
    """Three leaves on a stalk."""
    top = y - tall
    k.poly((x - s * 0.0032, y), (x - s * 0.0014, top), (x + s * 0.0014, top), (x + s * 0.0032, y)).fill(WALL)
    for i in range(3):
        with k.at(x, top, tall * 0.0046, turn=a + i * TAU / 3):
            k.svg("M0 0 C-7 -22 -11 -58 0 -96 C10 -66 9 -26 0 0Z").fill(WALL)
            k.svg("M0 0 C9 -26 10 -66 0 -96Z").fill(WALL2)
    k.dot(x, top, s * 0.0045).fill(SUN)


def _tower(k: Ink, x: float, y: float, tall: float, s: float, far: int, roll) -> None:
    """Gardens on plates, one above the other, with a sail of solar glass on top."""
    c = k.c
    if far:
        col = "#27595a" if roll() < 0.5 else "#1d4a48"
        k.poly((x - tall * 0.075, y), (x - tall * 0.03, y - tall), (x + tall * 0.03, y - tall), (x + tall * 0.075, y)).fill(col)
        for i in range(6):
            t = i / 6
            yy, r = y - tall * (0.12 + 0.86 * t), tall * (0.17 - 0.10 * t)
            k.oval(x, yy, r, r * 0.16).fill(col)
            for j in range(5):
                k.dot(x + r * (-0.8 + 0.4 * j), yy - r * 0.10, r * (0.16 + 0.10 * roll())).fill(col)
            if not k.other:
                k.box(x - r * 0.4, yy + r * 0.24, r * 0.8, s * 0.003).fill(LAMP, 0.7)
        k.poly((x, y - tall * 1.22), (x + tall * 0.045, y - tall * 1.02), (x, y - tall * 0.95), (x - tall * 0.045, y - tall * 1.02)).fill(col)
        return
    n = 8

    def half(t: float) -> float:
        return tall * (0.098 - 0.050 * t + 0.018 * math.sin(t * 5))
    # the trunk
    left = [(x - half(i / 20), y - tall * i / 20 * 0.9) for i in range(21)]
    right = [(x + half(i / 20), y - tall * i / 20 * 0.9) for i in reversed(range(21))]
    k.poly(*left, *right)
    k.shade(cairo.LinearGradient(x - tall * 0.1, 0, x + tall * 0.1, 0), [(0, WALL), (0.5, WALL), (1, WALL2)])
    c.fill()
    k.poly(*left, *right)
    with k.inside():
        for i in range(n * 3):  # windows, round ones
            yy = y - tall * 0.9 * (i + 0.6) / (n * 3)
            q = half((i + 0.6) / (n * 3))
            if i % 3 == 0:
                continue
            for j in range(-2, 3):
                on = roll() < 0.68
                k.oval(x + j * q * 0.40, yy, q * 0.125, tall * 0.0105).fill((LAMP if on else "#1a4139") if not k.other else CELL2, 1 if not k.other else 0.8)
        for i in range(4):  # ivy
            px = x + tall * (-0.09 + 0.055 * i)
            for j in range(26):
                k.oval(px + math.sin(j * 0.9 + i) * tall * 0.010, y - tall * 0.012 * j * (0.6 + 0.2 * i), tall * 0.009, tall * 0.006, roll() * 3).fill(G2 if j % 2 else G1)
    for i in range(n):
        t = i / (n - 1)
        yy, r = y - tall * (0.085 + 0.80 * t), tall * (0.215 - 0.125 * t) * (1.06 if i % 2 else 0.94)
        off = tall * 0.022 * (1 if i % 2 else -1)
        cx = x + off
        # the shadow of the plate on the trunk, vines under it, the plate, what grows on it
        k.oval(cx, yy + r * 0.13, r * 0.62, r * 0.10).fill(DARK, 0.35)
        k.round()
        for j in range(11):
            u = -0.94 + 1.88 * j / 10
            long = r * (0.16 + 0.36 * roll())
            px, py = cx + u * r, yy + r * 0.13 * math.sqrt(max(0, 1 - u * u)) + r * 0.03
            k.line(px, py, px + r * 0.02, py + long).stroke(G2 if j % 2 else G1, r * 0.036)
            k.dot(px + r * 0.02, py + long, r * 0.034).fill((ROSE, G1, SUN)[j % 3])
        k.oval(cx, yy + r * 0.045, r, r * 0.155).fill(WALL2)
        k.oval(cx, yy, r, r * 0.155).fill(WALL)
        k.oval(cx, yy - r * 0.005, r * 0.93, r * 0.125).fill(WOOD2)
        if not k.other:
            c.save()
            c.translate(cx, yy + r * 0.045)
            c.scale(1, 0.155)
            c.new_sub_path()
            c.arc(0, 0, r * 0.99, 0.12, math.pi - 0.12)
            c.restore()
            k.stroke(LAMP, s * 0.0024, 0.95)
        for j in range(13):
            u = -0.90 + 1.80 * j / 12
            q = r * (0.10 + 0.085 * roll()) * (1.2 if abs(u) > 0.55 else 0.85)
            if abs(u) < 0.34 and i < n - 1:
                q *= 0.55
            k.dot(cx + u * r, yy - q * 0.6 - r * 0.02, q).fill((G1, G2, G3, G2)[j % 4])
            k.dot(cx + u * r - q * 0.25, yy - q * 0.95 - r * 0.02, q * 0.5).fill(G1, 0.9)
            if roll() < 0.42:
                k.dot(cx + u * r + q * 0.2, yy - q * 1.0, q * 0.20).fill((SUN, ROSE, CREAM, LILAC)[int(roll() * 4)])
        for u in ((-0.70,) if i % 2 else (0.72,)):  # a small tree
            _tree(k, cx + u * r, yy - r * 0.02, r * 0.19, roll, 0)
    # the crown: a flower that turns to the sun
    ty = y - tall * 0.93
    k.box(x - tall * 0.010, ty - tall * 0.02, tall * 0.02, tall * 0.06).fill(WALL)
    for i in (-2, 2, -1, 1, 0):
        with k.at(x, ty, tall * 0.00115, turn=i * 0.50):
            k.svg("M0 0 C-34 -34 -36 -92 0 -138 C36 -92 34 -34 0 0Z").fill(CELL if i % 2 else CELL2)
            for j in range(1, 6):
                k.line(-24 + abs(j - 3) * 4, -22 * j, 24 - abs(j - 3) * 4, -22 * j)
            k.line(0, -4, 0, -134)
            k.stroke(TEAL, 1.7, 0.75)
            k.svg("M0 0 C-34 -34 -36 -92 0 -138 C36 -92 34 -34 0 0Z").stroke(CREAM, 3)
    k.dot(x, ty, tall * 0.018).fill(SUN)
    if not k.other:
        k.glow(x, ty, tall * 0.10, SUN, 0.8, light=True)


def _house(k: Ink, x: float, y: float, u: float, roll, s: float) -> None:
    """Round, white, with grass on top."""
    c = k.c
    c.move_to(x - u * 0.72, y)
    c.curve_to(x - u * 0.78, y - u * 0.86, x + u * 0.78, y - u * 0.86, x + u * 0.72, y)
    c.close_path()
    k.shade(cairo.LinearGradient(x - u, 0, x + u, 0), [(0, WALL), (0.55, WALL), (1, WALL2)])
    c.fill()
    c.move_to(x - u * 0.84, y - u * 0.36)
    c.curve_to(x - u * 0.72, y - u * 1.02, x + u * 0.72, y - u * 1.02, x + u * 0.84, y - u * 0.36)
    c.curve_to(x + u * 0.5, y - u * 0.62, x - u * 0.5, y - u * 0.62, x - u * 0.84, y - u * 0.36)
    k.fill(G2)
    for i in range(9):
        q = -0.72 + 0.18 * i
        k.dot(x + q * u, y - u * (0.82 - 0.62 * q * q), u * (0.06 + 0.05 * roll())).fill(G1 if i % 2 else G3)
    for q in (-0.38, 0.38):
        if not k.other:
            k.glow(x + q * u, y - u * 0.27, u * 0.34, LAMP, 0.7, light=True)
        k.dot(x + q * u, y - u * 0.27, u * 0.135).fill(WOOD)
        k.dot(x + q * u, y - u * 0.27, u * 0.10).fill(LAMP if not k.other else CELL2)
        k.line(x + q * u - u * 0.1, y - u * 0.27, x + q * u + u * 0.1, y - u * 0.27).line(x + q * u, y - u * 0.37, x + q * u, y - u * 0.17).stroke(WOOD, u * 0.022)
    k.box(x - u * 0.12, y - u * 0.38, u * 0.24, u * 0.38, u * 0.10).fill((CLAY, TEAL, SUN)[int(roll() * 3)])
    k.oval(x, y + u * 0.01, u * 0.8, u * 0.05).fill(DARK, 0.25)


def _dome(k: Ink, x: float, y: float, r: float, s: float, roll) -> None:
    """The glasshouse. At night the whole valley reads by it."""
    c, flat = k.c, 0.92

    def arch() -> None:
        c.new_path()
        c.move_to(x - r, y)
        c.curve_to(x - r * 1.02, y - r * 1.32 * flat, x + r * 1.02, y - r * 1.32 * flat, x + r, y)
        c.close_path()
    if not k.other:
        k.glow(x, y - r * 0.4, r * 2.1, SUN, 0.36, light=True)
    arch()
    with k.inside():
        glass = [(0, "#4aa39c"), (0.45, "#6fae7c"), (1, LAMP)] if not k.other else [(0, "#e8faf6"), (0.6, "#bfe8df"), (1, "#e9f5cf")]
        k.shade(cairo.LinearGradient(0, y - r, 0, y), glass)
        c.paint()
        # a jungle in it
        for i in range(24):
            k.dot(x + (roll() * 2 - 1) * r, y - r * 0.10 * roll(), r * (0.07 + 0.09 * roll())).fill((G2, G3)[i % 2])
        k.round()
        for px, tall, lean in ((-0.55, 0.46, -0.06), (-0.22, 0.68, 0.05), (0.16, 0.55, -0.05), (0.50, 0.44, 0.07)):  # palms
            bx, by, tx, ty = x + px * r, y, x + (px + lean) * r, y - tall * r
            c.move_to(bx, by)
            k.quad(bx + lean * r * 0.2, (by + ty) / 2, tx, ty)
            k.stroke(WOOD2, r * 0.034)
            for i in range(9):
                a = -math.pi * (0.02 + 0.96 * i / 8)
                ex, ey = tx + math.cos(a) * r * 0.24, ty + math.sin(a) * r * 0.15 + r * 0.05
                c.move_to(tx, ty)
                k.quad(tx + math.cos(a) * r * 0.16, ty + math.sin(a) * r * 0.24 - r * 0.02, ex, ey)
                k.quad(tx + math.cos(a) * r * 0.10, ty + math.sin(a) * r * 0.12, tx, ty)
                k.fill((G1, G2, G3)[i % 3])
        for i in range(16):
            _leaf(k, x + (roll() * 2 - 1) * r * 0.92, y, r * (0.10 + 0.13 * roll()), (roll() - 0.5) * 1.5, (G1, G2)[i % 2])
        for i in range(12):
            k.dot(x + (roll() * 2 - 1) * r * 0.9, y - r * (0.05 + 0.18 * roll()), r * 0.018).fill((CLAY, SUN, ROSE)[i % 3])
        # triangles of glass
        rows = 6
        pts = []
        for j in range(rows + 1):
            t = j / rows
            yy, half = y - r * 0.99 * flat * math.sin(t * math.pi / 2), r * 1.0 * math.cos(t * math.pi / 2)
            m = max(1, 8 - j)
            pts.append([(x + half * math.sin((i / m - 0.5) * math.pi), yy + (0.10 * half * math.cos((i / m - 0.5) * math.pi))) for i in range(m + 1)])
        for j in range(rows):
            low, up = pts[j], pts[j + 1]
            for i in range(len(low) - 1):
                k.line(*low[i], *low[i + 1])
                if i < len(up):
                    k.line(*low[i], *up[i]).line(*low[i + 1], *up[i])
        k.stroke(CREAM, r * 0.0125, 0.9 if k.other else 0.8)
        for j, i, a in ((1, 1, 0.5), (2, 1, 0.32), (3, 1, 0.4), (1, 5, 0.25), (3, 3, 0.25), (0, 2, 0.25)):  # some of them catch the light
            k.poly(pts[j][i], pts[j][i + 1], pts[j + 1][i]).fill("#ffffff", a * (0.55 if not k.other else 1))
    arch()
    k.stroke(WALL, r * 0.035)
    k.box(x - r * 1.05, y - r * 0.03, r * 2.1, r * 0.09, r * 0.03).fill(WALL)
    k.box(x - r * 1.05, y + r * 0.035, r * 2.1, r * 0.03).fill(WALL2)
    # its door, and a lantern of glass on top
    c.move_to(x - r * 0.13, y + r * 0.03)
    c.curve_to(x - r * 0.14, y - r * 0.36, x + r * 0.14, y - r * 0.36, x + r * 0.13, y + r * 0.03)
    k.fill(WALL, keep=True)
    c.new_path()
    c.move_to(x - r * 0.095, y + r * 0.03)
    c.curve_to(x - r * 0.10, y - r * 0.29, x + r * 0.10, y - r * 0.29, x + r * 0.095, y + r * 0.03)
    k.fill(LAMP if not k.other else CELL2)
    k.line(x, y - r * 0.20, x, y + r * 0.03).stroke(WALL, r * 0.012)
    top = y - r * 0.985 * flat
    k.box(x - r * 0.10, top - r * 0.09, r * 0.20, r * 0.10, r * 0.02).fill(WALL)
    k.box(x - r * 0.075, top - r * 0.07, r * 0.15, r * 0.055).fill(LAMP if not k.other else CELL2)
    k.poly((x - r * 0.13, top - r * 0.09), (x, top - r * 0.20), (x + r * 0.13, top - r * 0.09)).fill(CELL2)
    k.line(x, top - r * 0.19, x, top - r * 0.30).stroke(WALL, r * 0.012)
    k.dot(x, top - r * 0.31, r * 0.018).fill(SUN)


def _banks(w: float, h: float, y0: float, y: float) -> tuple[float, float]:
    """Where the river is at this height."""
    t = max(0.0, min(1.0, (y - y0) / (h - y0)))
    middle = w * (0.545 - 0.055 * math.sin(t * 2.8) + 0.10 * t * t)
    half = w * (0.010 + 0.085 * t + 0.22 * t * t)
    return middle - half, middle + half


def _river(k: Ink, w: float, h: float, y0: float, s: float, roll) -> None:
    c = k.c
    # the meadow it runs through
    c.move_to(0, h)
    for i in range(61):
        x = w * i / 60
        c.line_to(x, y0 + s * 0.030 - s * 0.022 * math.sin(x / s * 2.3 + 0.8) + s * 0.055 * (abs(x / w - 0.52) * 2) ** 2)
    c.line_to(w, h)
    k.shade(cairo.LinearGradient(0, y0, 0, h), [(0, "#1a4139"), (0.35, "#15352c"), (1, "#0f2922")])
    c.fill()
    for i in range(int(w / s * 130)):  # grass
        t = roll()
        x, y = roll() * w, y0 + s * 0.07 + (h - y0) * t
        a = s * (0.004 + 0.010 * t)
        k.line(x, y, x - a * 0.4, y - a).line(x, y, x + a * 0.4, y - a * 1.1)
    k.stroke("#1f523c", s * 0.0016, 0.85)
    ys = [y0 + s * 0.012 + (h - y0 + 4) * i / 40 for i in range(41)]
    left, right = [], []
    for y in ys:
        a, b = _banks(w, h, y0, y)
        left.append((a, y))
        right.append((b, y))
    for grow, col in ((0.010, WOOD2), (0.006, SUN), (0.0, "")):
        k.poly(*[(a - s * grow * (0.3 + 1.6 * i / 40), y) for i, (a, y) in enumerate(left)], *[(b + s * grow * (0.3 + 1.6 * i / 40), y) for i, (b, y) in reversed(list(enumerate(right)))])
        if col:
            k.fill(col, 1 if grow > 0.008 else 0.35)
    k.shade(cairo.LinearGradient(0, y0, 0, h), [(0, "#4aa39c"), (0.22, "#1d5a62"), (1, "#0f343c")])
    c.fill_preserve()
    with k.inside():
        for i in range(26):  # the light of the glasshouse and the tower, broken by the water
            t = i / 26
            y = y0 + (h - y0) * (0.05 + 0.75 * t)
            a, b = _banks(w, h, y0, y)
            wide = (b - a) * (0.26 - 0.16 * t) * (0.7 + 0.3 * math.sin(i * 2.4))
            k.box(b - (b - a) * 0.30 - wide / 2, y, wide, s * (0.0022 + 0.006 * t), s * 0.001).fill(LAMP if not k.other else "#ffffff", (0.75 if not k.other else 0.7) * (1 - t))
        for _ in range(64):
            t = roll()
            y = y0 + (h - y0) * t
            a, b = _banks(w, h, y0, y)
            x, long = a + (b - a) * roll(), s * (0.01 + 0.07 * t)
            c.move_to(x, y)
            k.quad(x + long / 2, y - s * 0.004 * (0.4 + t), x + long, y)
            k.stroke("#4aa39c", s * (0.0012 + 0.0022 * t), 0.6)


def _leaf(k: Ink, x: float, y: float, long: float, turn: float, col: str, fat: float = 0.34) -> None:
    with k.at(x, y, long, turn=turn):
        k.c.move_to(0, 0)
        k.c.curve_to(-fat * 1.45, -0.3, -fat * 1.2, -0.72, 0, -1)
        k.c.curve_to(fat * 1.2, -0.72, fat * 1.45, -0.3, 0, 0)
        k.fill(col)
        k.line(0, -0.02, 0, -0.88).stroke(DARK, 0.03, 0.35)


def _boat(k: Ink, x: float, y: float, q: float) -> None:
    c = k.c
    with k.at(x, y, q):
        k.oval(10, 12, 236, 17).fill("#0f343c", 0.55)
        # the sail is a leaf of solar glass
        k.line(8, -30, 8, -330).stroke(WOOD2, 8)
        for col, big in ((CREAM, 1.05), (CELL, 1.0)):
            with k.at(8, -72, big):
                k.svg("M0 0 C96 -34 138 -146 14 -262 C-6 -180 -4 -80 0 0Z").fill(col)
        k.svg("M8 -72 C72 -96 126 -200 22 -334 C40 -230 30 -140 8 -72Z").fill(CELL2, 0.9)
        for i in range(1, 8):
            yy = -72 - i * 31
            k.line(9 + i * 1.2, yy, 9 + 86 * math.sin(min(1, i / 7.6) * math.pi) ** 0.8, yy - 22)
        k.svg("M8 -72 C50 -130 60 -230 22 -334").stroke(TEAL, 2.6, 0.9)
        k.stroke(TEAL, 2.0, 0.65)
        k.svg("M8 -300 L58 -322 L8 -336Z").fill(CLAY)
        # what it carries
        for a, b, r, col in ((-86, -48, 25, G2), (-62, -62, 23, G1), (-104, -60, 19, G1), (92, -46, 23, G2), (116, -58, 21, G1), (70, -56, 18, G1)):
            k.dot(a, b, r).fill(col)
        for a, b, col in ((-98, -66, CLAY), (-78, -54, CLAY), (-60, -72, CLAY), (-70, -40, SUN), (-108, -48, SUN), (-50, -52, CLAY)):
            k.dot(a, b, 6.5).fill(col)
        for a, b in ((78, -86), (102, -98), (124, -84)):
            k.line(a, b, a + 3, -40).stroke(G2, 4)
            for i in range(10):
                t = i / 10 * TAU
                k.oval(a + math.cos(t) * 11, b + math.sin(t) * 11, 7, 3.6, t).fill(SUN)
            k.dot(a, b, 7).fill(WOOD2)
        for a in (-122, 56):
            k.box(a, -42, 76, 32, 3).fill(WOOD)
            for i in range(3):
                k.box(a, -38 + i * 10, 76, 3.4).fill(WOOD2, 0.6)
        # hull
        k.svg("M-226 -46 Q-206 -34 -176 -22 L166 -22 Q206 -34 236 -62 Q226 -6 176 12 L-156 12 Q-208 0 -226 -46Z")
        k.shade(cairo.LinearGradient(0, -50, 0, 12), [(0, WOOD), (1, WOOD2)])
        c.fill()
        k.svg("M-226 -46 Q-206 -34 -176 -22 L166 -22 Q206 -34 236 -62").stroke(SUN, 5)
        k.svg("M-206 -18 Q-190 -6 -160 -4 L176 -4 Q206 -10 222 -34").stroke(TEAL, 3.4, 0.9)
        # whoever steers
        px = -166
        k.round()
        k.line(px - 74, 34, px + 40, -214).stroke(WOOD2, 6)
        k.svg("M-186 -24 L-182 -72 L-150 -72 L-146 -24Z").fill("#2c4a5e")
        k.svg("M-192 -66 Q-190 -128 -166 -132 Q-142 -128 -140 -66 Q-166 -56 -192 -66Z").fill(CLAY)
        k.svg("M-166 -132 Q-142 -128 -140 -66 Q-150 -60 -160 -60 Q-152 -100 -166 -132Z").fill(WOOD2, 0.25)
        for d, col, wide in (("M-184 -116 Q-206 -92 -196 -66 M-148 -118 Q-126 -122 -136 -164", WOOD2, 17), ("M-184 -116 Q-206 -92 -196 -66 M-148 -118 Q-126 -122 -136 -162", CLAY, 13)):
            k.svg(d).stroke(col, wide)
        k.dot(-196, -62, 7).fill(SKIN)
        k.dot(-137, -168, 7).fill(SKIN)
        k.dot(-166, -150, 16).fill(SKIN)
        k.svg("M-206 -152 Q-166 -140 -126 -152 Q-140 -164 -148 -166 Q-150 -184 -166 -184 Q-182 -184 -184 -166 Q-192 -164 -206 -152Z").fill("#e2c477")
        k.svg("M-184 -166 Q-166 -158 -148 -166 L-148 -161 Q-166 -153 -184 -161Z").fill(TEAL)
        # the lantern at the bow
        k.svg("M206 -44 Q236 -96 214 -122 Q206 -130 196 -122").stroke(WOOD2, 5)
        k.line(196, -122, 196, -108).stroke(WOOD2, 2.4)
        k.oval(196, -90, 15, 19).fill(LAMP)
        k.line(186, -90, 206, -90).line(188, -99, 204, -99).line(188, -81, 204, -81).stroke(SUN, 2)
        k.box(188, -112, 16, 5, 2).fill(WOOD2)
        k.box(188, -73, 16, 5, 2).fill(WOOD2)
    if not k.other:
        k.glow(x + 196 * q, y - 90 * q, 150 * q, LAMP, 0.85, light=True)
        for i in range(7):  # and once more in the water
            t = i / 7
            k.oval(x + (196 + 6 * math.sin(i * 2)) * q, y + (26 + 14 * i) * q, (26 - 14 * t) * q, 4 * q).fill(LAMP, 0.6 * (1 - t))


def _lilies(k: Ink, w: float, h: float, hz: float, s: float, roll) -> None:
    for x, y, r, bloom in ((0.355, 0.955, 0.050, 1), (0.42, 0.978, 0.036, 0), (0.715, 0.93, 0.040, 1), (0.655, 0.972, 0.048, 0), (0.60, 0.90, 0.024, 0), (0.395, 0.905, 0.022, 0), (0.625, 0.845, 0.017, 1), (0.545, 0.965, 0.030, 1)):
        px, py, q = w * x, h * y, s * r
        k.oval(px, py + q * 0.05, q, q * 0.32).fill(DARK, 0.4)
        for big, col in ((1.0, G2), (0.84, G1)):  # a piece is missing, as in all of them
            with k.at(px, py, q * big, q * big * 0.31):
                k.c.move_to(0.05, 0)
                k.c.arc(0, 0, 1, 0.30, TAU - 0.35)
                k.c.close_path()
            k.fill(col)
        if bloom:
            if not k.other:
                k.glow(px - q * 0.1, py - q * 0.2, q * 1.5, ROSE, 0.75, light=True)
            for i, a in enumerate((-1.25, 1.25, -0.8, 0.8, -0.38, 0.38, 0)):
                _leaf(k, px - q * 0.1, py - q * 0.02, q * 0.62, a, ROSE if i < 4 else "#f4b9c6", 0.30)
            k.dot(px - q * 0.1, py - q * 0.14, q * 0.09).fill(SUN)


def _jetty(k: Ink, w: float, h: float, s: float) -> None:
    c = k.c
    x, y = w * 0.785, h * 0.868
    for a in (0, 0.055, 0.115):
        k.box(x - s * 0.012 + s * a * 1.6 - s * 0.055, y, s * 0.014, s * 0.085).fill(WOOD2)
    k.poly((x - s * 0.085, y), (x + s * 0.30, y - s * 0.010), (x + s * 0.34, y + s * 0.026), (x - s * 0.10, y + s * 0.030)).fill(WOOD)
    k.poly((x - s * 0.10, y + s * 0.030), (x + s * 0.34, y + s * 0.026), (x + s * 0.34, y + s * 0.040), (x - s * 0.10, y + s * 0.044)).fill(WOOD2)
    for i in range(12):
        t = i / 12
        k.line(x - s * 0.085 + s * 0.385 * t, y - s * 0.010 * t, x - s * 0.10 + s * 0.44 * t, y + s * 0.030)
    k.stroke(WOOD2, s * 0.0018, 0.8)
    # a lamp that is a flower
    lx, ly = x - s * 0.055, y + s * 0.008
    k.round()
    c.move_to(lx, ly)
    c.curve_to(lx - s * 0.006, ly - s * 0.10, lx - s * 0.010, ly - s * 0.20, lx + s * 0.030, ly - s * 0.205)
    k.stroke(G2, s * 0.0062)
    if not k.other:
        k.glow(lx + s * 0.038, ly - s * 0.185, s * 0.13, LAMP, 0.9, light=True)
    for a in (-0.5, 0.5, -0.2, 0.2):
        with k.at(lx + s * 0.034, ly - s * 0.206, s * 0.045, turn=math.pi + a):
            k.svg("M0 0 C-0.3 -0.3 -0.3 -0.8 0 -1 C0.3 -0.8 0.3 -0.3 0 0Z").fill(ROSE if abs(a) > 0.3 else CLAY)
    k.dot(lx + s * 0.034, ly - s * 0.168, s * 0.0085).fill(LAMP)
    _leaf(k, lx - s * 0.004, ly - s * 0.07, s * 0.045, -0.9, G1)
    _leaf(k, lx - s * 0.005, ly - s * 0.10, s * 0.040, 0.9, G2)
    for a, r in ((0.20, 0.036), (0.27, 0.044)):  # pots
        px, py = x + s * a, y + s * 0.012
        for i, t in enumerate((-0.9, 0.9, -0.5, 0.5, 0)):
            _leaf(k, px, py - s * r * 0.8, s * r * 1.9, t, (G2, G2, G1, G1, G1)[i])
        k.poly((px - s * r * 0.62, py - s * r), (px + s * r * 0.62, py - s * r), (px + s * r * 0.44, py), (px - s * r * 0.44, py)).fill("#c9724b")
        k.box(px - s * r * 0.70, py - s * r * 1.08, s * r * 1.4, s * r * 0.26, s * 0.002).fill("#98502f")
        for i in range(4):
            k.dot(px + s * r * (-0.7 + 0.45 * i), py - s * r * (1.5 + 0.5 * (i % 2)), s * r * 0.17).fill(CLAY)
    if k.other:
        _child(k, x + s * 0.085, y + s * 0.018, s * 0.00086)
    else:
        _cat(k, x + s * 0.085, y + s * 0.016, s * 0.00090)


def _child(k: Ink, x: float, y: float, q: float) -> None:
    """The can is nearly as big as they are."""
    dark = "#23382f"
    with k.at(x, y, q):
        k.round()
        k.oval(0, 2, 40, 6).fill(DARK, 0.3)
        for a in (-9, 11):
            k.box(a - 6, -34, 12, 30, 3).fill("#2c4a5e")
            k.box(a - 8, -9, 19, 10, 4).fill(SUN)
        k.svg("M-22 -32 Q-22 -88 0 -92 Q22 -88 22 -32 Q0 -24 -22 -32Z").fill(TEAL)
        k.svg("M-13 -86 L-10 -32 M13 -86 L10 -32").stroke("#2c4a5e", 5)
        k.box(-15, -58, 30, 28, 4).fill("#2c4a5e")
        # watering can and its rain
        k.svg("M44 -72 L84 -72 L80 -34 L48 -34Z").fill(CLAY)
        k.svg("M80 -44 L112 -78 L118 -73 L84 -36Z").fill(CLAY)
        k.svg("M106 -86 L128 -70 L122 -62 L102 -78Z").fill("#98502f")
        k.svg("M48 -72 Q64 -98 80 -72").stroke("#98502f", 5)
        for i in range(7):
            a, b = 122 + i * 6.5, -58 + (i % 3) * 7
            k.line(a, b, a + 4, b + 13 + (i % 2) * 6)
        k.stroke("#5fb9c8", 3)
        k.svg("M12 -80 Q36 -74 56 -88").stroke(TEAL, 11)
        k.dot(59, -89, 6).fill(SKIN)
        k.svg("M-14 -80 Q8 -58 44 -60").stroke(TEAL, 11)
        k.dot(47, -60, 6).fill(SKIN)
        k.dot(2, -112, 22).fill(SKIN)
        k.svg("M-22 -112 Q-24 -138 2 -138 Q26 -138 24 -116 Q12 -128 -4 -122 Q-10 -108 -22 -112Z").fill(dark)
        k.dot(-20, -128, 9).fill(dark)
        k.dot(22, -132, 9).fill(dark)
        k.dot(13, -110, 2.6).fill(dark)
        k.svg("M7 -101 Q13 -97 18 -101").stroke(dark, 2.2)
        k.dot(6, -104, 3).fill(CLAY, 0.6)


def _cat(k: Ink, x: float, y: float, q: float) -> None:
    """It is waiting for the boat. It would never say so."""
    col = "#0a1512"
    with k.at(x, y, -q, q):
        k.round()
        k.oval(0, 1, 34, 5).fill(DARK, 0.5)
        k.svg("M-24 0 Q-32 -44 -6 -62 Q18 -60 22 -26 L24 0Z").fill(col)
        k.svg("M22 -4 Q58 -2 54 -34 Q52 -46 60 -50").stroke(col, 9)
        k.dot(-10, -72, 18).fill(col)
        k.poly((-27, -76), (-26, -102), (-12, -86)).poly((7, -76), (8, -101), (-6, -86)).fill(col)
        k.svg("M-25 -8 Q-33 -44 -20 -58 M-28 -72 Q-27 -86 -18 -89").stroke(LAMP, 2.6, 0.9)
        k.box(-21, -56, 24, 5, 2).fill(CLAY)
        k.dot(-9, -50, 3.6).fill(SUN)


def _butterfly(k: Ink, x: float, y: float, u: float, col: str, turn: float) -> None:
    with k.at(x, y, u, turn=turn):
        for m in (-1, 1):
            k.svg(f"M0 0 C{m * 0.4} -1 {m * 1.3} -1 {m * 1.05} -0.2 C{m} 0.1 {m * 0.4} 0.1 0 0 C{m * 0.5} 0.1 {m * 0.95} 0.4 {m * 0.6} 0.8 C{m * 0.4} 1 {m * 0.1} 0.5 0 0Z").fill(col)
            k.dot(m * 0.75, -0.42, 0.17).fill(CREAM)
        k.line(0, -0.42, 0, 0.5).stroke("#1d5138", 0.13)


def _monstera(k: Ink, x: float, y: float, u: float, turn: float, col: str) -> None:
    """Fingers on both sides of a rib, and holes near it."""
    c = k.c
    fingers = ((-0.02, 0.44, 0.16), (-0.24, 0.64, 0.10), (-0.48, 0.68, -0.02), (-0.72, 0.60, -0.16), (-0.94, 0.42, -0.30))  # where on the rib, how long, how far it droops
    with k.at(x, y, u, turn=turn):
        for m in (-1, 1):
            c.move_to(0, 0.10)
            for i, (at, long, drop) in enumerate(fingers):
                low, high = at + 0.115 + (0.06 if i == 0 else 0), at - 0.115
                c.line_to(m * 0.17, low - 0.012)
                c.curve_to(m * long * 0.55, low + drop * 0.4 + 0.03, m * long * 0.95, low + drop + 0.03, m * long, at + drop)
                c.curve_to(m * long * 0.98, high + drop - 0.02, m * long * 0.55, high + drop * 0.4 - 0.01, m * 0.17, high + 0.012)
            c.line_to(0, -1.42)
            c.close_path()
        k.fill(col)
        for m in (-1, 1):
            for at, long, drop in fingers:
                c.move_to(0, at + 0.05)
                k.quad(m * long * 0.5, at + drop * 0.3 + 0.02, m * long * 0.86, at + drop * 0.9)
        k.line(0, 0.10, 0, -1.30)
        k.stroke("#1a4139", 0.020, 0.9)
        k.line(0, 0.08, 0, 1.2).stroke(col, 0.05)


def _front(k: Ink, w: float, h: float, s: float, roll) -> None:
    """You are looking out from under the leaves."""
    for x, y, u, t, col in ((-0.01, 0.83, 0.17, 0.75, "#15352c"), (0.035, 0.99, 0.20, 0.50, "#0f2922"), (0.125, 1.06, 0.19, 0.30, DARK), (-0.01, 1.03, 0.22, 0.05, DARK), (1.015, 0.88, 0.12, -0.8, "#15352c"), (1.005, 1.02, 0.16, -0.50, "#0f2922"), (0.955, 1.09, 0.15, -0.2, DARK)):
        _monstera(k, w * x, h * y, s * u, t, col)
    k.round()
    for x0, y0, x1, y1, bend in ((-0.02, 0.02, 0.19, 0.175, -0.05), (-0.01, -0.03, 0.115, 0.30, 0.03), (1.01, -0.02, 0.86, 0.17, 0.04), (1.02, 0.04, 0.925, 0.33, -0.03)):  # ferns hang in from above
        ax, ay, bx, by = w * x0, h * y0, w * x1, h * y1
        mx, my = (ax + bx) / 2 + s * bend, (ay + by) / 2 - s * 0.06
        n = 22
        for i in range(2, n):
            t = i / n
            px, py = (1 - t) ** 2 * ax + 2 * t * (1 - t) * mx + t * t * bx, (1 - t) ** 2 * ay + 2 * t * (1 - t) * my + t * t * by
            dx, dy = 2 * (1 - t) * (mx - ax) + 2 * t * (bx - mx), 2 * (1 - t) * (my - ay) + 2 * t * (by - my)
            a = math.atan2(dy, dx) + math.pi / 2
            long = s * 0.062 * math.sin(math.pi * (0.12 + 0.86 * t)) + s * 0.008
            for m in (-1, 1):
                _leaf(k, px, py, long, a + m * 1.05, DARK if i % 2 else "#0f2922", 0.17)
        k.c.move_to(ax, ay)
        k.quad(mx, my, bx, by)
        k.stroke(DARK, s * 0.0042)
    if not k.other:  # mushrooms and bells that keep a little of the day
        for x, y, u, col in ((0.215, 0.955, 0.050, TEAL), (0.248, 0.975, 0.034, TEAL), (0.185, 0.985, 0.040, LILAC), (0.885, 0.985, 0.046, TEAL), (0.855, 0.995, 0.030, LILAC), (0.115, 0.80, 0.026, LILAC), (0.135, 0.815, 0.036, TEAL)):
            px, py, q = w * x, h * y, s * u
            k.glow(px, py - q * 0.9, q * 1.5, col, 0.55, light=True)
            k.box(px - q * 0.10, py - q * 0.8, q * 0.2, q * 0.85, q * 0.08).fill(CREAM, 0.9)
            k.c.move_to(px - q * 0.62, py - q * 0.66)
            k.c.curve_to(px - q * 0.52, py - q * 1.42, px + q * 0.52, py - q * 1.42, px + q * 0.62, py - q * 0.66)
            k.quad(px, py - q * 0.50, px - q * 0.62, py - q * 0.66)
            k.fill(col)
            for dx, dy, r in ((-0.26, -0.86, 0.09), (0.10, -1.02, 0.11), (0.34, -0.80, 0.07)):
                k.dot(px + q * dx, py + q * dy, q * r).fill(CREAM, 0.9)
    else:
        for x, y, u, col in ((0.215, 0.965, 0.060, SUN), (0.255, 0.985, 0.045, ROSE), (0.18, 0.99, 0.050, LILAC), (0.882, 0.985, 0.055, SUN), (0.848, 0.998, 0.040, ROSE)):
            px, py, q = w * x, h * y, s * u
            k.line(px, py, px, py + s * 0.08).stroke("#3a8450", s * 0.005)
            for i in range(12):
                a = i / 12 * TAU
                k.oval(px + math.cos(a) * q * 0.40, py + math.sin(a) * q * 0.40, q * 0.30, q * 0.13, a).fill(col)
            k.dot(px, py, q * 0.22).fill(WOOD2)
