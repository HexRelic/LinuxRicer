"""The net, from the inside: a plain of data under a red sun, fortresses on it, and one chair with somebody in it who
is not supposed to be here. In a light palette the same place is a clean room, white and just as guarded."""

from __future__ import annotations

import math

import cairo

from .ink import TAU, Ink, dice

STYLE = ("net", "Inside the net")
HOME, LATE = "CyberNetrunner", "CyberNetrunner Day"
RED, CYAN, YELLOW, WHITE = "#ff4056", "#68e4ed", "#ffe15a", "#eaf2f4"
VOID, DEEP, ICE, ICE2, ICE3 = "#07080d", "#160a14", "#0d1119", "#181f2c", "#05060a"
OTHER = {"light": "day", VOID: "#eef1f0", DEEP: "#e3dcdc", "#2a0c18": "#f0d3d2", "#5a1224": "#f4b9b6", ICE: "#d5dcde", ICE2: "#ffffff", ICE3: "#b4bfc3", "#8a1a30": "#f09a98", "#020305": "#10161d", "#26303f": "#93a2a8"}


def draw(k: Ink, w: int, h: int, seed: int = 0) -> None:
    roll, s, c = dice(2077 + seed * 13), min(w, h), k.c
    hz = h * 0.60
    k.shade(cairo.LinearGradient(0, 0, 0, hz), [(0, VOID), (0.45, DEEP), (0.8, "#2a0c18"), (1, "#5a1224")])
    c.paint()
    # what falls through the sky are addresses
    for _ in range(int(120 * w / h)):
        x, y, n = round(roll() * w / (s * 0.012)) * s * 0.012, roll() * hz * 0.95, 3 + int(roll() * 14)
        col, a = (RED, 0.5) if roll() < 0.7 else (CYAN, 0.6)
        for i in range(n):
            if roll() < 0.7:
                k.box(x, y + i * s * 0.0085, s * (0.0045 if roll() < 0.6 else 0.002), s * 0.0052).fill(col, a * (i + 1) / n * (0.35 + 0.65 * y / hz))
    sx, sr = w * 0.655, s * 0.285
    sy = hz - sr * 0.63
    _sun(k, sx, sy, sr, s)
    for _ in range(9):  # lines that nobody should follow
        x = w * roll()
        y = h * (0.05 + 0.2 * roll())
        pts = [(x, 0), (x, y)]
        for _ in range(3):
            d = s * (0.05 + roll() * 0.12) * (1 if roll() < 0.5 else -1)
            x, y = x + d, y + abs(d)
            pts += [(x, y), (x, y + s * roll() * 0.06)]
            y = pts[-1][1]
        k.poly(*pts, close=False).stroke(RED, s * 0.0015, 0.42)
        k.dot(*pts[-1], s * 0.0042).fill(RED if roll() < 0.6 else CYAN, 0.9)
    _floor(k, w, h, hz, s, sx)
    # the fortresses, from the far ones to the near ones
    for x, y, wide, tall, far in ((0.02, 0.625, 0.10, 0.23, 2), (0.115, 0.63, 0.07, 0.32, 2), (0.36, 0.625, 0.08, 0.20, 2), (0.45, 0.622, 0.055, 0.12, 2), (0.875, 0.63, 0.09, 0.26, 2), (0.975, 0.625, 0.08, 0.38, 2),
                                  (0.21, 0.68, 0.14, 0.44, 1), (0.93, 0.70, 0.15, 0.36, 1), (0.03, 0.75, 0.20, 0.52, 0)):
        _fort(k, w * x, h * y, s * wide, s * tall, far, s, dice(int(x * 1000) + seed), sx)
    _walls(k, sx, hz, s)
    _runner(k, w * 0.475, h * 0.955, s * 0.50)
    for i in range(int(w / s * 26)):  # sparks in the air
        x, y, q = roll() * w, h * (0.3 + 0.7 * roll()), s * (0.0012 + 0.0042 * roll() ** 3)
        k.box(x, y, q, q).fill((RED, CYAN, YELLOW, RED)[i % 4], 0.35 + roll() * 0.6)
    # hazard tape at the bottom, and the marks of the frame
    y = h - s * 0.016
    k.box(0, y, w, s * 0.016).fill("#020305")
    step = s * 0.034
    for i in range(int(w / step) + 2):
        k.poly((i * step - step, h), (i * step - step * 0.5, h), (i * step, y), (i * step - step * 0.5, y)).fill(RED if (i // 9) % 3 else YELLOW, 0.9)
    m, q = s * 0.03, s * 0.055
    for x, yy, a, b in ((m, m, 1, 1), (w - m, m, -1, 1)):
        k.poly((x + a * q, yy), (x, yy), (x, yy + b * q), close=False).stroke(CYAN, s * 0.004, 0.9)


def _sun(k: Ink, x: float, y: float, r: float, s: float) -> None:
    """It is cut in slices, and two of them have slipped."""
    c = k.c
    k.glow(x, y, r * 2.4, RED, 0.5, light=True)
    k.glow(x, y, r * 1.35, RED, 0.45, light=True)
    n = 15
    for i in range(n):
        y0 = y - r + 2 * r * i / n
        gap = 2 * r / n * max(0.0, (i - 5) / 14)
        off = {4: 0.075, 8: -0.11, 9: 0.045}.get(i, 0.0) * r
        c.save()
        c.rectangle(x - 2 * r, y0, 4 * r, 2 * r / n - gap)
        c.clip()
        if off:
            k.dot(x + off * 1.6, y, r).fill(CYAN, 0.7)
        k.dot(x + off, y, r)
        k.shade(cairo.LinearGradient(0, y - r, 0, y + r), [(0, "#ff8a6a"), (0.35, RED), (1, "#8a1a30")])
        c.fill()
        c.restore()
    for q, a, d in ((1.09, 0.9, (0.2, 1.5)), (1.15, 0.5, (3.3, 5.4)), (1.15, 0.5, (5.7, 6.2))):
        c.arc(x, y, r * q, *d)
        k.stroke(RED, s * 0.0022, a)
    for i in range(72):
        a = i / 72 * TAU
        q = 1.20 if i % 6 else 1.235
        k.line(x + math.cos(a) * r * 1.18, y + math.sin(a) * r * 1.18, x + math.cos(a) * r * q, y + math.sin(a) * r * q)
    k.stroke(RED, s * 0.0014, 0.55)


def _floor(k: Ink, w: float, h: float, hz: float, s: float, sx: float) -> None:
    c = k.c
    k.shade(cairo.LinearGradient(0, hz, 0, h), [(0, "#5a1224"), (0.10, "#2a0c18"), (0.45, DEEP), (1, VOID)])
    k.box(0, hz, w, h - hz)
    c.fill()
    deep = h - hz
    for i in range(-70, 71):
        k.line(sx + i * s * 0.022, hz, sx + i * s * 0.30, h + deep * 0.1)
    k.stroke(RED, s * 0.0014, 0.42)
    for i in range(1, 26):
        y = hz + deep * (i / 25) ** 2.2
        k.line(0, y, w, y).stroke(RED, s * (0.0008 + 0.0018 * i / 25), 0.24 + 0.3 * i / 25)
    # the light of the sun on it
    for i in range(24):
        t = (i / 24) ** 1.5
        y, wide = hz + deep * 0.85 * t + s * 0.002, s * (0.25 - 0.16 * t) * (0.6 + 0.4 * math.sin(i * 2.7))
        k.box(sx - wide, y, 2 * wide, s * (0.0016 + 0.005 * t)).fill(RED, 0.6 * (1 - t))
    roll = dice(12)
    for _ in range(int(w / s * 24)):  # packets on their way
        i, t = int(roll() * 60) - 30, roll()
        a, b = (sx + i * s * 0.022, hz), (sx + i * s * 0.30, h + deep * 0.1)
        t0 = t ** 2
        t1 = min(1, t0 + 0.03 + 0.05 * t)
        k.line(a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0, a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1).stroke(CYAN if roll() < 0.5 else YELLOW, s * (0.0014 + 0.0035 * t0), 0.95)


def _fort(k: Ink, x: float, y: float, wide: float, tall: float, far: int, s: float, roll, sx: float) -> None:
    """A block of ice: a front, the side that sees the sun, and the lines of what goes on inside."""
    c = k.c
    side = wide * 0.42 * (1 if sx > x else -1)
    left, right = x - wide / 2, x + wide / 2
    edge = right if side > 0 else left
    up = wide * 0.13
    k.poly((edge, y), (edge + side, y - up), (edge + side, y - tall - up * 0.6), (edge, y - tall))
    k.shade(cairo.LinearGradient(edge, 0, edge + side, 0), [(0, "#2a0c18"), (1, "#8a1a30")])
    c.fill()
    k.poly((left, y - tall), (right, y - tall), (right + side, y - tall - up * 0.6), (left + side, y - tall - up * 0.6)).fill(ICE2)
    k.box(left, y - tall, wide, tall)
    k.shade(cairo.LinearGradient(0, y - tall, 0, y), [(0, ICE2), (0.4, ICE), (1, ICE3)])
    c.fill()
    k.box(left, y - tall, wide, tall)
    c.save()
    c.clip()
    cell = s * (0.0125, 0.0095, 0.007)[far]
    rows, cols = int(tall / cell), int(wide / cell)
    for j in range(1, rows):
        i = 1
        while i < cols:
            n = 1 + int(roll() * 5)
            if roll() < 0.34:
                hot = roll()
                k.box(left + i * cell, y - tall + j * cell, n * cell * 0.86, cell * 0.36).fill(RED if hot < 0.72 else CYAN if hot < 0.9 else YELLOW, (0.85, 0.65, 0.5)[far] * (0.35 + 0.65 * roll()))
            i += n + 1
    if far < 2:  # its sign
        q = wide * 0.27
        cx, cy = x, y - tall + wide * 0.45
        k.box(cx - q * 1.25, cy - q * 1.25, q * 2.5, q * 2.5).fill(ICE)
        if far == 0:
            k.poly((cx, cy - q), (cx + q * 0.9, cy + q * 0.62), (cx - q * 0.9, cy + q * 0.62)).stroke(RED, s * 0.0055)
            k.line(cx, cy - q * 0.34, cx, cy + q * 0.12).stroke(RED, s * 0.0065)
            k.box(cx - s * 0.0032, cy + q * 0.27, s * 0.0064, s * 0.0064).fill(RED)
        else:
            k.dot(cx, cy, q * 0.85).stroke(CYAN, s * 0.004)
            k.dot(cx, cy, q * 0.42).stroke(CYAN, s * 0.003)
            k.line(cx - q * 1.1, cy, cx + q * 1.1, cy).line(cx, cy - q * 1.1, cx, cy + q * 1.1).stroke(CYAN, s * 0.002)
    c.restore()
    k.poly((left, y), (left, y - tall), (right, y - tall), (right, y), close=False).stroke(RED, s * 0.0018, 0.55)
    k.line(edge, y, edge, y - tall).stroke("#ff8a6a", s * 0.003, 0.95)
    k.line(edge, y - tall, edge + side, y - tall - up * 0.6).stroke("#ff8a6a", s * 0.0022, 0.8)
    k.oval(x, y, wide * 0.7, s * 0.007).fill(RED, 0.22)
    if far < 2:
        px = left + wide * 0.8
        k.line(px, y - tall, px, y - tall - s * 0.07).stroke(ICE2, s * 0.004)
        k.dot(px, y - tall - s * 0.072, s * 0.005).fill(RED)
        k.glow(px, y - tall - s * 0.072, s * 0.035, RED, 0.8, light=True)


def _walls(k: Ink, x: float, hz: float, s: float) -> None:
    """The gate in front of the sun: rings that are never all open at once."""
    y = hz + s * 0.085
    for r, a0, a1, wide, col in ((0.30, 0.1, 2.5, 0.010, RED), (0.30, 2.8, 4.4, 0.010, RED), (0.36, 3.5, 6.0, 0.004, CYAN), (0.40, 0.4, 1.9, 0.014, RED), (0.40, 2.2, 3.4, 0.006, RED), (0.45, 5.0, 7.4, 0.003, YELLOW)):
        k.c.save()
        k.c.translate(x, y)
        k.c.scale(1, 0.16)
        k.c.new_sub_path()
        k.c.arc(0, 0, r * s, a0, a1)
        k.c.restore()
        k.stroke(col, s * wide, 0.8)



def _runner(k: Ink, x: float, y: float, u: float) -> None:
    """Seen from behind: a chair, cables, and the edge that the sun draws on both."""
    dark, q = "#020305", u / 420
    k.oval(x, y + u * 0.012, u * 0.36, u * 0.032).fill(dark, 0.55)
    k.round()
    # cables run from the chair over the floor
    for bx, by, d, col, wide in ((-300, 24, -90, RED, 3.4), (-420, 6, -60, CYAN, 2.4), (330, 30, 100, RED, 3.4), (450, 12, 60, YELLOW, 2.2), (-190, 40, -40, dark, 7), (230, 42, 60, dark, 7)):
        k.c.move_to(x + d * 0.35 * q, y - 34 * q)
        k.c.curve_to(x + d * q, y + 26 * q, x + bx * 0.55 * q, y - 14 * q, x + bx * q, y + by * q)
        k.stroke(col, wide * q, 0.95)
    with k.at(x, y, q):
        k.svg("M-14 -8 L-10 -70 L10 -70 L14 -8Z").fill(dark)
        k.svg("M-86 0 Q-84 -12 -60 -14 L60 -14 Q84 -12 86 0 L70 4 L-70 4Z").fill(dark)
        k.svg("M-88 -66 Q-90 -86 -66 -86 L66 -86 Q90 -86 88 -66 L78 -56 L-78 -56Z").fill(dark)  # the seat
        k.svg("M-72 -76 L-82 -250 Q-82 -284 -52 -288 L52 -288 Q82 -284 82 -250 L72 -76Z").fill(dark)  # its back
        k.svg("M-104 -150 L-78 -156 L-74 -66 L-90 -60 Z M104 -150 L78 -156 L74 -66 L90 -60Z").fill(dark)
        k.svg("M-112 -162 Q-114 -172 -104 -172 L-70 -174 L-70 -154 L-106 -150Z M112 -162 Q114 -172 104 -172 L70 -174 L70 -154 L106 -150Z").fill(dark)
        k.svg("M-46 -282 Q-78 -276 -86 -240 L-94 -176 L-74 -172 L-60 -236 L60 -236 L74 -172 L94 -176 L86 -240 Q78 -276 46 -282Z").fill(dark)  # shoulders, arms
        k.svg("M-16 -276 L-16 -300 L16 -300 L16 -276Z").fill(dark)
        k.svg("M-35 -336 Q-37 -386 0 -388 Q37 -386 35 -336 Q33 -298 0 -294 Q-33 -298 -35 -336Z").fill(dark)
        k.svg("M-41 -346 L41 -346 L39 -322 L-39 -322Z").fill("#26303f", keep=True)  # the band of the headset
        k.stroke(dark, 3)
        for px, col in ((-9, RED), (0, CYAN), (9, YELLOW)):  # plugged in
            k.dot(px, -312, 3.6).fill(col)
            k.c.move_to(px, -309)
            k.c.curve_to(px * 1.6, -286, px * 3.4, -262, px * 2.6, -214)
            k.c.curve_to(px * 2, -160, px * 5, -120, px * 3.6, -72)
            k.stroke(col, 2.7)
        for yy in (-250, -222, -194, -166, -138, -110):
            k.box(-9, yy, 18, 9, 2).fill("#26303f")
        k.box(-60, -272, 26, 5).fill(RED)
        k.box(-60, -262, 16, 3).fill(RED, 0.7)
        # what the sun touches
        for d, a in (("M35 -334 Q38 -384 4 -388 M48 -283 Q80 -276 88 -240 L96 -178 M84 -250 L74 -78 M113 -166 L105 -152", 1), ("M-20 -384 Q-6 -390 4 -388", 0.7), ("M88 -68 L78 -58 M62 -13 Q84 -11 87 0", 0.8)):
            k.svg(d).stroke("#ff8a6a", 3.4, a)
        k.svg("M-35 -334 Q-38 -372 -22 -383 M-48 -283 Q-80 -276 -88 -240 L-96 -178").stroke(CYAN, 2.4, 0.75)

