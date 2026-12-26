"""Two cities, one on the shoulders of the other: brass and right angles up in the wind, neon and leaking pipes in the gap
below, and a bridge that both of them claim. In a light palette it is noon above, and somebody has company on the pipe."""

from __future__ import annotations

import math

import cairo

from .ink import TAU, Ink, dice

STYLE = ("cities", "Two cities")
HOME, LATE = "Arcane Rift", "Arcane Rift (Light)"
BRASS, SHINE, BRONZE, SHADE = "#d5b15d", "#f6e3a8", "#7a5a26", "#3d2c14"
GEM, GLOW, DEEP, PINK, ACID, VIOLET = "#23d9ed", "#d6fbff", "#0d5c70", "#ef4f91", "#79d878", "#c45df4"
VOID, LAMP = "#070a10", "#ffdf9a"
KEEP = frozenset((BRASS, SHINE, BRONZE, SHADE, LAMP, "#e2b08e"))
OTHER = {
    "light": "day", "#060a11": "#8fc0d8", "#0e2230": "#bcdbe3", "#1d4f5e": "#f0ead6", "#a07a45": "#ffe7b4",
    "#24444f": "#d3d3c6", "#1b333d": "#c2c3b7", "#31454e": "#f1e7d2", "#1a2830": "#cbbb9c", "#3c535d": "#fff8e8", "#121d24": "#b5a587",
    "#1a262d": "#b3a48c", "#0b1217": "#73695a", "#26353c": "#d2c5ab",
    "#172930": "#8ea39b", "#101d23": "#6d837e", "#0a1318": "#4b5e5c", "#21383f": "#a9bbb0", LAMP: "#fff2cc", VOID: "#22302f"}


def draw(k: Ink, w: int, h: int, seed: int = 0) -> None:
    roll, s, c = dice(1112 + seed * 23), min(w, h), k.c
    top = h * 0.55  # where the upper city stands
    k.shade(cairo.LinearGradient(0, 0, 0, top * 1.06), [(0, "#060a11"), (0.45, "#0e2230"), (0.84, "#1d4f5e"), (1, "#a07a45")])
    c.paint()
    gx, gy, gr = w * 0.735, h * 0.265, s * 0.128
    if not k.other:
        for _ in range(int(150 * w / h / 1.7)):
            k.dot(roll() * w, roll() ** 1.3 * top * 0.8, s * (0.0005 + 0.0015 * roll() ** 3)).fill(GLOW if roll() < 0.6 else SHINE, 0.3 + 0.6 * roll())
    _clouds(k, w, h, s, roll)
    _beam(k, gx, gy, gr, s)
    for x, y, u, turn in (((0.475, 0.155, 0.150, 1), (0.255, 0.085, 0.062, -1)) if not k.other else ((0.475, 0.155, 0.150, 1), (0.255, 0.085, 0.075, -1), (0.595, 0.055, 0.05, 1), (0.365, 0.285, 0.055, 1))):
        _airship(k, w * x, h * y, s * u, turn)
    # the upper city: haze, then stone, then stone with brass on it
    kinds = ("steps", "dome", "fan", "spire", "steps", "spire")
    for i in range(int(w / s * 13)):
        x = (i + roll()) * s / 13
        _tower(k, x, top + s * 0.02, s * (0.032 + 0.028 * roll()), s * (0.12 + 0.17 * roll()), 2, kinds[int(roll() * 6)], s, roll)
    k.shade(cairo.LinearGradient(0, top - s * 0.2, 0, top), [(0, "#a07a45", 0), (1, "#a07a45", 0.42)])
    k.box(0, top - s * 0.2, w, s * 0.22)
    c.fill()
    for x, wide, tall, kind in ((0.375, 0.05, 0.15, "dome"), (0.455, 0.042, 0.12, "steps"), (0.525, 0.055, 0.17, "spire"), (0.60, 0.05, 0.22, "fan"), (0.86, 0.06, 0.30, "steps"), (0.955, 0.055, 0.36, "spire"), (0.655, 0.05, 0.15, "dome"), (0.235, 0.055, 0.27, "fan"), (0.015, 0.06, 0.32, "steps")):
        _tower(k, w * x, top + s * 0.01, s * wide, s * tall, 1, kind, s, roll)
    _cliff(k, w, h, top, s, 0.0, 0.325, dice(31 + seed))
    _cliff(k, w, h, top - s * 0.015, s, 1.0, 0.600, dice(57 + seed))
    _gap(k, w, h, top, s, roll)
    _bridge(k, w * 0.300, w * 0.628, top + s * 0.005, s, h)
    for x, wide, tall, kind in ((0.055, 0.088, 0.40, "spire"), (0.135, 0.075, 0.27, "dome"), (0.195, 0.07, 0.345, "steps"), (0.268, 0.062, 0.215, "clock")):
        _tower(k, w * x, top + s * 0.012, s * wide, s * tall, 0, kind, s, roll)
    for x, wide, tall, kind in ((0.985, 0.09, 0.43, "fan"), (0.915, 0.075, 0.30, "clock"), (0.85, 0.066, 0.225, "dome"), (0.655, 0.05, 0.19, "steps")):
        _tower(k, w * x, top - s * 0.004, s * wide, s * tall, 0, kind, s, roll)
    _gate(k, gx, gy, gr, top - s * 0.004, s)
    _under(k, w, h, top, s, dice(77 + seed))
    _perch(k, w, h, s)


def _clouds(k: Ink, w: float, h: float, s: float, roll) -> None:
    """In flat bands, as on an old travel poster."""
    for y, long, x, col, a in ((0.13, 0.34, 0.02, "#0e2230", 0.8), (0.165, 0.20, 0.14, "#1d4f5e", 0.5), (0.245, 0.42, 0.24, "#1d4f5e", 0.38), (0.30, 0.30, 0.02, "#1d4f5e", 0.55), (0.37, 0.5, 0.33, "#a07a45", 0.22), (0.075, 0.25, 0.80, "#1d4f5e", 0.4), (0.43, 0.3, 0.72, "#a07a45", 0.26)):
        if k.other:
            col, a = "#ffffff", a * 0.9
        for i in range(4):
            q = long * (1 - i * 0.2)
            k.box(w * x + s * 0.05 * i + roll() * s * 0.03, h * y - i * s * 0.013, s * q, s * 0.0135, s * 0.0067).fill(col, a)


def _airship(k: Ink, x: float, y: float, u: float, way: int) -> None:
    c = k.c
    c.save()
    c.translate(x, y)
    c.scale(way * u / 100, u / 100)
    k.svg("M-92 -22 L-118 -40 L-104 0 L-118 40 L-92 22 L-74 0Z").fill(BRONZE)
    k.svg("M-96 0 L-122 -5 L-122 5Z").fill(BRASS)
    k.oval(0, 0, 100, 31)
    k.shade(cairo.LinearGradient(0, -31, 0, 31), [(0, SHINE), (0.3, BRASS), (0.72, BRONZE), (1, SHADE)])
    c.fill()
    for q in (0.9, 0.62, 0.3, 0.0, -0.3, -0.62, -0.9):  # ribs
        high = 31 * math.sqrt(1 - q * q)
        c.move_to(q * 100, -high)
        k.quad(q * 100 + 9 * q, 0, q * 100, high)
    k.stroke(SHADE, 1.5, 0.7)
    k.box(-97, -3, 194, 3.4).fill(SHADE, 0.6)
    k.svg("M80 -18 Q104 0 80 18 Q92 0 80 -18Z").fill(GEM, 0.95)
    for a in (-34, 34):
        k.line(a, 27, a * 0.8, 40)
    k.stroke(SHADE, 2)
    k.svg("M-46 38 L48 38 L38 52 L-36 52Z").fill(SHADE)
    k.box(-46, 36, 94, 4).fill(BRASS)
    for i in range(6):
        k.box(-36 + i * 13, 42, 7, 5).fill(LAMP)
    c.restore()
    if not k.other:
        k.glow(x, y + u * 0.45, u * 0.5, LAMP, 0.5, light=True)
        k.glow(x + way * u * 0.9, y, u * 0.35, GEM, 0.7, light=True)


def _tower(k: Ink, x: float, y: float, wide: float, tall: float, far: int, kind: str, s: float, roll) -> None:
    """``far``: 2 is a shape in the haze, 0 stands in front."""
    c = k.c
    if far == 2:
        col = "#24444f" if roll() < 0.5 else "#1b333d"
        k.box(x - wide / 2, y - tall, wide, tall)
        if kind in ("steps", "fan", "clock"):
            k.box(x - wide * 0.33, y - tall * 1.10, wide * 0.66, tall * 0.12).box(x - wide * 0.16, y - tall * 1.18, wide * 0.32, tall * 0.1)
        elif kind == "dome":
            k.oval(x, y - tall, wide * 0.44, wide * 0.5)
        k.poly((x - wide * 0.05, y - tall), (x, y - tall * 1.36), (x + wide * 0.05, y - tall)).fill(col)
        for _ in range(4):
            k.box(x + (roll() - 0.5) * wide * 0.7, y - tall * (0.2 + 0.7 * roll()), s * 0.0026, s * 0.005).fill(LAMP, 0.75 if not k.other else 0.0)
        return
    lit, mid, dark = ("#3c535d", "#31454e", "#1a2830") if not far else ("#31454e", "#1a2830", "#121d24")
    trim = max(1.0, s * (0.0028 if not far else 0.0018))

    def block(cx: float, base: float, a: float, b: float) -> None:
        k.box(cx - a / 2, base - b, a, b)
        k.shade(cairo.LinearGradient(cx - a / 2, 0, cx + a / 2, 0), [(0, lit), (0.34, mid), (0.66, mid), (1, dark)])
        c.fill()
        n = max(3, round(a / (s * 0.0115)))
        step = a / n
        for i in range(n + 1):  # ribs from top to bottom
            k.box(cx - a / 2 + i * step - trim * 0.3, base - b, trim * 0.6, b)
        k.fill(dark if not far else "#121d24", 0.8)
        rows = max(1, int(b / (s * 0.016)))
        for j in range(rows):
            for i in range(n):
                if roll() < (0.62 if not k.other else 0.9):
                    col, q = (LAMP, 0.95) if roll() < 0.8 or far else (GEM, 0.9)
                    if k.other:
                        col, q = DEEP, 0.55
                    k.box(cx - a / 2 + (i + 0.27) * step, base - b + (j + 0.38) * b / rows, step * 0.46, b / rows * 0.52).fill(col, q * (0.7 + 0.3 * roll()))
        k.box(cx - a / 2 - trim, base - b - trim, a + 2 * trim, trim * 2)
        k.shade(cairo.LinearGradient(cx - a / 2, 0, cx + a / 2, 0), [(0, SHINE), (0.4, BRASS), (1, BRONZE)])
        c.fill()
    body = tall * (0.62 if kind != "clock" else 0.7)
    block(x, y, wide, body)
    t = y - body
    brass = [(0, SHINE), (0.35, BRASS), (1, BRONZE)]
    if kind == "steps":
        block(x, t, wide * 0.72, tall * 0.18)
        block(x, t - tall * 0.18, wide * 0.44, tall * 0.13)
        t -= tall * 0.31
        k.poly((x - wide * 0.22, t), (x, t - wide * 0.55), (x + wide * 0.22, t))
        k.shade(cairo.LinearGradient(x - wide * 0.22, 0, x + wide * 0.22, 0), brass)
        c.fill()
        k.line(x, t - wide * 0.4, x, t - wide * 1.1).stroke(BRASS, trim)
        k.dot(x, t - wide * 1.12, trim * 1.5).fill(GEM)
    elif kind == "spire":
        block(x, t, wide * 0.68, tall * 0.13)
        t -= tall * 0.13
        k.poly((x - wide * 0.34, t), (x - wide * 0.10, t - tall * 0.13), (x, t - tall * 0.34), (x + wide * 0.10, t - tall * 0.13), (x + wide * 0.34, t))
        k.shade(cairo.LinearGradient(x - wide * 0.34, 0, x + wide * 0.34, 0), brass)
        c.fill()
        for q in (-0.17, 0.0, 0.17):
            k.line(x + wide * q, t, x + wide * q * 0.2, t - tall * 0.18)
        k.stroke(SHADE, trim * 0.6, 0.8)
        for side in (-1, 1):
            k.poly((x + side * wide * 0.5, y - body), (x + side * wide * 0.42, y - body - wide * 0.42), (x + side * wide * 0.34, y - body)).fill(BRASS)
        k.dot(x, t - tall * 0.34, trim * 1.7).fill(GEM)
    elif kind == "dome":
        block(x, t, wide * 0.78, tall * 0.07)
        t -= tall * 0.07
        c.move_to(x - wide * 0.38, t)
        c.curve_to(x - wide * 0.42, t - wide * 0.62, x + wide * 0.42, t - wide * 0.62, x + wide * 0.38, t)
        c.close_path()
        k.shade(cairo.LinearGradient(x - wide * 0.38, 0, x + wide * 0.38, 0), [(0, "#7fc4b8"), (0.4, "#3f8f8a"), (1, DEEP)])
        c.fill()
        for q in (-0.22, 0, 0.22):
            c.move_to(x + wide * q, t)
            k.quad(x + wide * q * 1.05, t - wide * 0.34, x + wide * q * 0.12, t - wide * 0.47)
        k.stroke(BRASS, trim * 0.7)
        k.box(x - wide * 0.08, t - wide * 0.62, wide * 0.16, wide * 0.16).fill(BRASS)
        k.line(x, t - wide * 0.6, x, t - wide * 1.0).stroke(BRASS, trim)
    elif kind == "fan":  # half a sun
        r = wide * 0.52
        k.box(x - wide * 0.36, t - tall * 0.08, wide * 0.72, tall * 0.08).fill(mid)
        t -= tall * 0.08
        for i in range(9):
            a0, a1 = math.pi + math.pi * i / 9, math.pi + math.pi * (i + 1) / 9
            q = r * (1.18 if i % 2 else 0.92) * (1.35 if i == 4 else 1)
            k.poly((x, t), (x + math.cos(a0) * q, t + math.sin(a0) * q), (x + math.cos(a1) * q, t + math.sin(a1) * q)).fill(BRASS if i % 2 else BRONZE if i > 4 else SHINE)
        k.dot(x, t, r * 0.34).fill(SHADE)
        k.dot(x, t, r * 0.25).fill(GEM)
        k.box(x - r * 1.2, t - trim, r * 2.4, trim * 2.4).fill(BRASS)
    else:  # it has a clock, and it is right
        r = wide * 0.40
        k.poly((x - wide * 0.5, t), (x - wide * 0.5, t - wide * 0.5), (x, t - wide * 1.02), (x + wide * 0.5, t - wide * 0.5), (x + wide * 0.5, t)).fill(mid, keep=True)
        k.stroke(BRASS, trim)
        k.dot(x, t - wide * 0.42, r).fill(BRASS)
        k.dot(x, t - wide * 0.42, r * 0.84).fill(LAMP)
        for i in range(12):
            a = i / 12 * TAU
            k.line(x + math.cos(a) * r * 0.62, t - wide * 0.42 + math.sin(a) * r * 0.62, x + math.cos(a) * r * 0.76, t - wide * 0.42 + math.sin(a) * r * 0.76)
        k.line(x, t - wide * 0.42, x + r * 0.05, t - wide * 0.42 - r * 0.62).line(x, t - wide * 0.42, x - r * 0.36, t - wide * 0.42 - r * 0.20)
        k.stroke(SHADE, trim)
        k.line(x, t - wide, x, t - wide * 1.5).stroke(BRASS, trim)


def _cliff(k: Ink, w: float, h: float, top: float, s: float, edge: float, inner: float, roll) -> None:
    """Rock that somebody has built a wall in front of."""
    way = 1 if edge < inner else -1
    x0, x1, pts, y = w * edge, w * inner, [], top
    n = 7
    for i in range(n + 1):
        x = x1 - way * s * (0.012 * i + 0.03 * roll()) + (way * s * 0.04 * math.sin(i * 1.3))
        pts.append((x, y))
        y += (h - top) / n
        pts.append((x - way * s * 0.012, y))
    k.poly((x0, top), (x1 + way * s * 0.012, top), *pts, (x0, h))
    k.shade(cairo.LinearGradient(0, top, 0, h * 0.95), [(0, "#26353c"), (0.25, "#1a262d"), (1, "#0b1217")])
    k.c.fill()
    for i in range(12):  # courses and cracks
        yy = top + s * (0.022 + 0.033 * i)
        k.line(x0, yy, x1 - way * s * (0.03 + 0.05 * roll()), yy)
    k.stroke("#0b1217", s * 0.0016, 0.55)
    for i in range(6):  # buttresses with an arch between them
        x = x1 - way * s * (0.055 + 0.10 * i)
        k.box(x - s * 0.007, top, s * 0.014, s * 0.20).fill("#26353c")
        k.box(x - s * 0.010, top + s * 0.012, s * 0.020, s * 0.008).fill(BRASS, 0.9)
    k.box(min(x0, x1 + way * s * 0.018), top - s * 0.006, abs(x1 + way * s * 0.018 - x0), s * 0.013)
    k.shade(cairo.LinearGradient(0, top - s * 0.006, 0, top + s * 0.007), [(0, SHINE), (0.5, BRASS), (1, BRONZE)])
    k.c.fill()


def _gap(k: Ink, w: float, h: float, top: float, s: float, roll) -> None:
    """What you see between the cliffs: far below, and on fire in three colours."""
    c = k.c
    k.poly((w * 0.325, top), (w * 0.60, top), (w * 0.605, h), (w * 0.32, h))
    k.shade(cairo.LinearGradient(0, top, 0, h), [(0, "#a07a45", 0.0), (0.12, "#101d23", 0.8), (0.5, "#0a1318", 1), (1, "#0a1318")])
    c.fill()
    for x, y, r, col, a in ((0.40, 0.84, 0.26, ACID, 0.42), (0.53, 0.80, 0.24, PINK, 0.38), (0.47, 0.70, 0.20, VIOLET, 0.32)):
        k.glow(w * x, h * y, s * r, col, a if not k.other else a * 0.3, light=True)


def _bridge(k: Ink, x0: float, x1: float, y: float, s: float, h: float) -> None:
    c, wide = k.c, x1 - x0
    steel = [(0, "#3c535d"), (0.5, "#31454e"), (1, "#1a2830")]
    # the great arch under the road, and its struts
    deep = s * 0.125
    for off, col, pen in ((0.0, "#1a2830", 0.020), (0.0, BRASS, 0.0055)):
        c.move_to(x0 + s * 0.03, y + deep * 1.2)
        c.curve_to(x0 + wide * 0.25, y - deep * 0.18, x1 - wide * 0.25, y - deep * 0.18, x1 - s * 0.03, y + deep * 1.2)
        k.stroke(col, s * pen)
    n = 18
    for i in range(1, n):
        t = i / n
        u = 1 - t
        ax = u ** 3 * (x0 + s * 0.03) + 3 * u * u * t * (x0 + wide * 0.25) + 3 * u * t * t * (x1 - wide * 0.25) + t ** 3 * (x1 - s * 0.03)
        ay = (u ** 3 + t ** 3) * (y + deep * 1.2) + 3 * u * t * (y - deep * 0.18)
        k.line(ax, ay, ax, y).stroke("#31454e", s * 0.0048)
    k.box(x0, y - s * 0.006, wide, s * 0.030)
    k.shade(cairo.LinearGradient(0, y - s * 0.006, 0, y + s * 0.024), steel)
    c.fill()
    k.box(x0, y - s * 0.010, wide, s * 0.006).fill(BRASS)
    k.box(x0, y + s * 0.020, wide, s * 0.004).fill(BRASS)
    m = 26
    for i in range(m):
        q = x0 + wide * (i + 0.5) / m
        k.poly((q, y + s * 0.001), (q + s * 0.006, y + s * 0.009), (q, y + s * 0.017), (q - s * 0.006, y + s * 0.009)).fill(GEM if i % 3 == 1 else BRONZE)
    for i in range(9):  # lamps, and the people who are out late
        q = x0 + wide * (i + 0.5) / 9
        k.line(q, y - s * 0.008, q, y - s * 0.042).stroke(BRONZE, s * 0.0028)
        k.box(q - s * 0.005, y - s * 0.050, s * 0.010, s * 0.011, s * 0.002).fill(LAMP)
        if not k.other:
            k.glow(q, y - s * 0.045, s * 0.034, LAMP, 0.8, light=True)
    for t, col in ((0.12, VOID), (0.31, VOID), (0.335, VOID), (0.58, VOID), (0.76, VOID), (0.90, VOID)):
        q = x0 + wide * t
        k.dot(q, y - s * 0.0255, s * 0.0032).box(q - s * 0.003, y - s * 0.023, s * 0.006, s * 0.014, s * 0.002).fill(col)
    for q, way in ((x0 + s * 0.012, 1), (x1 - s * 0.012, -1)):  # the gatehouses
        k.box(q - s * 0.022, y - s * 0.085, s * 0.044, s * 0.23)
        k.shade(cairo.LinearGradient(q - s * 0.022, 0, q + s * 0.022, 0), steel)
        c.fill()
        k.box(q - s * 0.027, y - s * 0.090, s * 0.054, s * 0.008).fill(BRASS)
        k.box(q - s * 0.017, y - s * 0.112, s * 0.034, s * 0.022).fill("#31454e")
        k.poly((q - s * 0.021, y - s * 0.112), (q, y - s * 0.150), (q + s * 0.021, y - s * 0.112)).fill(BRASS)
        k.poly((q, y - s * 0.066), (q + s * 0.010, y - s * 0.050), (q, y - s * 0.034), (q - s * 0.010, y - s * 0.050)).fill(GEM)
        for i in range(3):
            k.box(q - s * 0.0145 + i * s * 0.0108, y + s * 0.04, s * 0.0072, s * 0.075).fill("#0b1217", 0.6)


def _beam(k: Ink, x: float, y: float, r: float, s: float) -> None:
    if k.other:
        return
    c = k.c
    with k.adding():
        for q, a in ((0.55, 0.22), (0.26, 0.38), (0.07, 0.95)):
            k.shade(cairo.LinearGradient(x - r * q, 0, x + r * q, 0), [(0, GEM, 0), (0.5, GLOW if q < 0.1 else GEM, a), (1, GEM, 0)])
            c.rectangle(x - r * q, 0, 2 * r * q, y)
            c.fill()
    for i in range(4):  # rings that climb up in it
        k.oval(x, y - r * (1.25 + 0.36 * i), r * (0.42 - 0.07 * i), r * (0.075 - 0.012 * i)).stroke(GLOW, s * 0.002, 0.8 - 0.16 * i)


def _gate(k: Ink, x: float, y: float, r: float, base: float, s: float) -> None:
    """A wheel of brass with a crystal in it. Nobody down in the gap was asked."""
    c = k.c
    brass = [(0, SHINE), (0.4, BRASS), (1, BRONZE)]
    # what it stands on
    k.poly((x - r * 0.62, base), (x - r * 0.30, y + r * 1.02), (x + r * 0.30, y + r * 1.02), (x + r * 0.62, base))
    k.shade(cairo.LinearGradient(x - r * 0.6, 0, x + r * 0.6, 0), [(0, "#3c535d"), (0.45, "#31454e"), (1, "#1a2830")])
    c.fill()
    for i in range(-3, 4):
        k.line(x + i * r * 0.17, base, x + i * r * 0.082, y + r * 1.04)
    k.stroke("#121d24", s * 0.002, 0.85)
    for t in (0.28, 0.56, 0.86):
        yy, q = y + r * 1.02 + (base - y - r * 1.02) * t, r * (0.32 + 0.30 * t)
        k.box(x - q, yy, 2 * q, s * 0.0065)
        k.shade(cairo.LinearGradient(x - q, 0, x + q, 0), brass)
        c.fill()
    k.box(x - r * 0.10, base - s * 0.05, r * 0.2, s * 0.05, s * 0.006).fill(LAMP)
    if not k.other:
        k.glow(x, y, r * 3.0, GEM, 0.42, light=True)
        k.glow(x, y, r * 1.7, GEM, 0.55, light=True)
    # the wheel: teeth, rim, bolts, gems
    for i in range(24):
        a = i / 24 * TAU
        with k.at(x, y, 1, turn=a):
            k.poly((r * 1.02, -r * 0.055), (r * 1.13, -r * 0.034), (r * 1.13, r * 0.034), (r * 1.02, r * 0.055)).fill(BRASS if i % 2 else BRONZE)
    k.dot(x, y, r * 0.93)
    k.shade(cairo.LinearGradient(x - r, y - r, x + r, y + r), [(0, SHINE), (0.35, BRASS), (0.7, BRONZE), (1, BRASS)])
    c.set_line_width(r * 0.22)
    c.stroke()
    for q in (1.035, 0.825):
        k.dot(x, y, r * q).stroke(SHADE, s * 0.0024)
    for i in range(16):
        a = (i + 0.5) / 16 * TAU
        px, py = x + math.cos(a) * r * 0.93, y + math.sin(a) * r * 0.93
        if i % 2:
            with k.at(px, py, 1, turn=a):
                k.poly((-r * 0.07, 0), (0, -r * 0.10), (r * 0.07, 0), (0, r * 0.10)).fill(GEM, keep=True)
                k.stroke(SHADE, s * 0.0018)
                k.poly((-r * 0.07, 0), (0, -r * 0.10), (0, 0)).fill(GLOW)
        else:
            k.dot(px, py, r * 0.030).fill(SHADE)
    # two smaller wheels that turn the other way
    for flat, turn, pen in ((0.36, 0.5, 0.045), (0.36, -0.55, 0.045)):
        k.oval(x, y, r * 0.76, r * 0.76 * flat, turn).stroke(BRONZE, r * pen * 1.7)
        k.oval(x, y, r * 0.76, r * 0.76 * flat, turn).stroke(SHINE, r * pen * 0.7)
    # and the crystal
    q = r * 0.40
    top, low, a, b, m, n = (x, y - q * 1.45), (x, y + q * 1.45), (x - q * 0.78, y - q * 0.25), (x + q * 0.78, y - q * 0.25), (x - q * 0.16, y + q * 0.10), (x + q * 0.3, y - q * 0.42)
    for pts, col, t in (((top, a, m), GLOW, 0.75), ((top, m, b), GEM, 0.2), ((top, n, b), GLOW, 0.35), ((low, a, m), GEM, 0.35), ((low, m, b), DEEP, 0.35)):
        k.poly(*pts).fill(k.mix(col, GLOW, t * 0.5) if col != GEM else k.mix(GEM, GLOW, t))
    k.poly(top, b, low, a).stroke(GLOW, s * 0.0024)
    if not k.other:
        k.glow(x, y, q * 1.9, GLOW, 0.75, light=True)


def _sign(k: Ink, x: float, y: float, u: float, kind: int, col: str, s: float) -> None:
    """Bent glass. Some of it still works."""
    shapes = ("M-20 0 Q0 -22 20 0 Q0 22 -20 0Z M-6 0 L6 0 M0 -6 L0 6",  # an eye
              "M-22 4 Q-4 -18 14 0 L24 -10 L24 12 L14 2 Q-4 18 -22 4Z M-13 1 L-12 1",  # fish
              "M-8 -22 L8 -22 M-5 -22 L-5 -8 L-16 16 Q-17 22 -10 22 L10 22 Q17 22 16 16 L5 -8 L5 -22 M-11 7 L11 7",  # a flask
              "M-18 -16 L18 -16 L0 10Z M0 10 L0 24 M-10 24 L10 24 M-8 -8 L8 -8",  # a glass
              "M6 -24 L-14 4 L0 4 L-6 24 L14 -4 L0 -4Z",  # current
              "M-16 -18 Q-20 14 0 22 Q20 14 16 -18 Q0 -26 -16 -18Z M-9 -4 L-3 -4 M3 -4 L9 -4 M-7 8 Q0 14 7 8")  # a mask
    if not k.other:
        k.glow(x, y, u * 1.7, col, 0.62, light=True)
    with k.at(x, y, u / 24):
        k.round()
        if k.other:
            k.svg(shapes[kind]).stroke("#0a1318", 5.5)
            k.svg(shapes[kind]).stroke(col, 3.2)
        else:
            k.svg(shapes[kind]).stroke(col, 4.6)
            k.svg(shapes[kind]).stroke("#ffffff", 1.5, 0.85)


def _under(k: Ink, w: float, h: float, top: float, s: float, roll) -> None:
    """Houses on houses. The rows below are nearer, and darker."""
    c = k.c
    colours = (PINK, ACID, VIOLET, GEM, "#ffb35c")
    signs = []
    for row, (y, wall, roof, size, a) in enumerate(((0.755, "#21383f", "#172930", 0.075, 0.55), (0.875, "#172930", "#101d23", 0.098, 0.75), (1.01, "#101d23", "#0a1318", 0.128, 0.95))):
        x = -s * 0.05
        while x < w + s * 0.05:
            wide = s * size * (0.75 + 0.7 * roll())
            middle = 0.30 < x / w < 0.62
            tall = s * size * (0.85 + 1.0 * roll()) * (0.62 if middle and row < 2 else 1) * (0.55 if row == 2 and 0.24 < x / w < 0.55 else 1)
            lean, yy = (roll() - 0.5) * wide * 0.10, h * y
            tl, tr = (x + lean, yy - tall), (x + wide + lean, yy - tall)
            k.poly((x, yy + s * 0.16), tl, tr, (x + wide, yy + s * 0.16))
            k.shade(cairo.LinearGradient(0, yy - tall, 0, yy + s * 0.05), [(0, wall), (1, roof)])
            c.fill()
            kind = int(roll() * 4)
            if kind == 0:
                k.poly((tl[0] - wide * 0.08, tl[1]), (tl[0] + wide * 0.5, tl[1] - wide * 0.34), (tr[0] + wide * 0.08, tr[1])).fill(roof)
            elif kind == 1:
                k.poly((tl[0] - wide * 0.06, tl[1]), (tl[0], tl[1] - wide * 0.12), (tr[0], tr[1] - wide * 0.30), (tr[0] + wide * 0.06, tr[1])).fill(roof)
            elif kind == 2:  # a tank
                k.box(tl[0] + wide * 0.2, tl[1] - wide * 0.34, wide * 0.42, wide * 0.36, wide * 0.05).fill(roof)
                k.box(tl[0] + wide * 0.17, tl[1] - wide * 0.24, wide * 0.48, wide * 0.035).fill(BRONZE)
                k.box(tl[0] + wide * 0.17, tl[1] - wide * 0.10, wide * 0.48, wide * 0.035).fill(BRONZE)
            else:
                k.box(tl[0] - wide * 0.05, tl[1] - wide * 0.05, wide * 1.1, wide * 0.07).fill(roof)
            if roll() < 0.6:  # a chimney that bends
                px = tl[0] + wide * (0.15 + 0.6 * roll())
                k.poly((px, tl[1] + wide * 0.1), (px, tl[1] - wide * 0.45), (px + wide * 0.16, tl[1] - wide * 0.55), close=False).stroke(roof, wide * 0.10)
                k.line(px - wide * 0.06, tl[1] - wide * 0.30, px + wide * 0.06, tl[1] - wide * 0.30).stroke(BRONZE, wide * 0.035)
                if roll() < 0.7:
                    for i in range(4):
                        k.glow(px + wide * (0.2 + 0.14 * i), tl[1] - wide * (0.62 + 0.24 * i), wide * (0.13 + 0.07 * i), ACID if not k.other else "#ffffff", (0.5 - 0.1 * i) * a if not k.other else 0.0, light=True)
            q = s * size * 0.13
            for j in range(int(tall / (q * 2.1))):
                for i in range(int(wide / (q * 1.9))):
                    if roll() < 0.42:
                        col = LAMP if roll() < 0.55 else colours[int(roll() * 4)]
                        wx, wy = tl[0] + q * (0.7 + 1.9 * i), tl[1] + q * (0.9 + 2.1 * j)
                        if wx + q < tr[0]:
                            k.box(wx, wy, q, q * 1.15, q * 0.15).fill(col if not k.other else k.mix(col, "#0a1318", 0.35), a)
                            k.line(wx + q / 2, wy, wx + q / 2, wy + q * 1.15).stroke(roof, q * 0.14)
            if roll() < (0.5, 0.45, 0.3)[row]:
                signs.append((x + wide * 0.5, yy - tall * 0.42, s * size * 0.24, int(roll() * 6), colours[int(roll() * 3)]))
            x += wide * (0.86 + 0.25 * roll())
        if row < 2:  # what hangs in the air between the rows
            k.shade(cairo.LinearGradient(0, h * y - s * 0.03, 0, h * y + s * 0.09), [(0, ACID, 0), (1, ACID, 0.20 if not k.other else 0.10)])
            k.box(0, h * y - s * 0.03, w, s * 0.12)
            c.fill()
    chalk = ((0.085, 0.70, 0.13), (0.925, 0.83, 0.12), (0.335, 0.70, 0.16), (0.47, 0.885, 0.09), (0.44, 0.75, 0.13), (0.61, 0.95, 0.07))
    for x, y, u, kind, col in signs:
        if all(math.hypot(x - w * a, y - h * b) > s * r for a, b, r in chalk):  # nobody writes over a sign that is on
            _sign(k, x, y, u, kind, col, s)
    # lanterns on a wire, from one cliff to the other
    k.round()
    for y, sag, n, x0, x1 in ((0.665, 0.075, 17, 0.20, 0.72), (0.79, 0.055, 21, -0.02, 0.60)):
        c.move_to(w * x0, h * y)
        k.quad(w * (x0 + x1) / 2, h * y + 2 * s * sag, w * x1, h * y - s * 0.02)
        k.stroke("#0a1318", s * 0.0022)
        for i in range(1, n):
            t = i / n
            px = w * (x0 + (x1 - x0) * t)
            py = (1 - t) ** 2 * h * y + 2 * t * (1 - t) * (h * y + 2 * s * sag) + t * t * (h * y - s * 0.02)
            col = colours[i % 5]
            if not k.other:
                k.glow(px, py + s * 0.010, s * 0.028, col, 0.75, light=True)
            k.oval(px, py + s * 0.010, s * 0.0052, s * 0.0066).fill(col)
            k.box(px - s * 0.0028, py + s * 0.002, s * 0.0056, s * 0.003).fill("#0a1318")
    # drains from the city above
    for x, y, long in ((0.262, 0.645, 0.11), (0.705, 0.635, 0.15)):
        px, py = w * x, h * y
        with k.adding(not k.other):
            k.shade(cairo.LinearGradient(0, py, 0, py + s * long), [(0, ACID, 0.95), (1, ACID, 0)])
            k.poly((px - s * 0.011, py), (px + s * 0.011, py), (px + s * 0.015, py + s * long), (px - s * 0.008, py + s * long))
            c.fill()
        k.oval(px, py, s * 0.024, s * 0.021).fill(BRONZE)
        k.oval(px, py, s * 0.017, s * 0.0145).fill(VOID)
        k.oval(px, py + s * 0.006, s * 0.0145, s * 0.0085).fill(ACID)


def _chalk(k: Ink, d: str, col: str, wide: float) -> None:
    k.svg(d).stroke(VOID if not k.other else "#22302f", wide * 1.9, 0.55)
    k.svg(d).stroke(col, wide)


def _perch(k: Ink, w: float, h: float, s: float) -> None:
    """A pipe in front of it all, somebody on it, and what they have drawn."""
    c, y = k.c, h * 0.925
    r = s * 0.034
    x1 = w * 0.585
    k.box(-s * 0.05, y - r, x1 + s * 0.05, 2 * r)
    k.shade(cairo.LinearGradient(0, y - r, 0, y + r), [(0, SHINE), (0.12, BRASS), (0.5, BRONZE), (1, SHADE)])
    c.fill()
    for x in (0.07, 0.22, 0.43):
        k.box(w * x, y - r * 1.16, s * 0.026, r * 2.32, s * 0.004)
        k.shade(cairo.LinearGradient(0, y - r * 1.16, 0, y + r * 1.16), [(0, SHINE), (0.3, BRASS), (1, SHADE)])
        c.fill()
        for i in (-1, 0, 1):
            k.dot(w * x + s * 0.013, y + i * r * 0.72, s * 0.0036).fill(SHADE)
    # its open end, and what comes out of it
    k.box(x1 - s * 0.016, y - r * 1.22, s * 0.022, r * 2.44, s * 0.004)
    k.shade(cairo.LinearGradient(0, y - r * 1.22, 0, y + r * 1.22), [(0, SHINE), (0.3, BRASS), (1, SHADE)])
    c.fill()
    with k.adding(not k.other):
        k.shade(cairo.LinearGradient(0, y, 0, h), [(0, ACID, 0.95), (1, ACID, 0.35)])
        c.move_to(x1 + s * 0.004, y + r * 0.35)
        c.curve_to(x1 + s * 0.030, y + r * 0.5, x1 + s * 0.034, y + r * 1.3, x1 + s * 0.036, h + 4)
        c.line_to(x1 + s * 0.006, h + 4)
        c.curve_to(x1 + s * 0.008, y + r * 1.5, x1 + s * 0.004, y + r * 1.2, x1 - s * 0.002, y + r * 0.95)
        c.close_path()
        c.fill()
    k.oval(x1 + s * 0.006, y, s * 0.013, r * 1.12).fill(BRASS)
    k.oval(x1 + s * 0.007, y, s * 0.0095, r * 0.90).fill(VOID)
    k.oval(x1 + s * 0.007, y + r * 0.52, s * 0.0078, r * 0.38).fill(ACID)
    if not k.other:
        k.glow(x1 + s * 0.02, y + r * 0.8, s * 0.09, ACID, 0.6, light=True)
    fx, u = w * 0.335, s * 0.00102
    if k.other:
        _somebody(k, fx + s * 0.135, y - r * 0.8, u * 1.12, 1)
    _somebody(k, fx, y - r * 0.8, u, 0)
    k.round()
    with k.at(fx, y - r - s * 0.245, s * 0.00098):
        _chalk(k, "M-44 14 L-52 -34 L-24 -8 L-2 -46 L18 -8 L46 -38 L42 12 M-46 24 Q0 14 46 22", PINK, 5)
        _chalk(k, "M-98 60 L-74 44 L-90 40 L-66 22 M92 58 L70 46 L84 38 L64 24", GEM, 4.4)
    with k.at(w * 0.085, h * 0.70, s * 0.00105):
        _chalk(k, "M-52 -34 L-28 -10 M-28 -36 L-52 -8 M24 -36 L50 -10 M50 -36 L24 -8", PINK, 5.4)
        _chalk(k, "M-62 18 Q0 52 60 14 M-62 18 L-46 34 L-32 24 L-14 42 L2 30 L20 42 L32 24 L46 30 L60 14", PINK, 5)
        _chalk(k, "M-70 -70 Q-34 -92 -6 -78 M20 -80 Q46 -92 74 -72", GEM, 4.4)
    with k.at(w * 0.925, h * 0.83, s * 0.00095):
        _chalk(k, "M0 34 C-60 -6 -40 -50 -12 -38 Q-2 -34 0 -20 Q4 -40 20 -42 C52 -42 54 0 0 34Z M-20 -8 L20 -8", PINK, 5)
        _chalk(k, "M-78 -44 L-58 -30 M-86 -4 L-64 -4 M76 -46 L58 -30 M86 -4 L64 -4", ACID, 4.4)
    with k.at(w * 0.47, h * 0.885, s * 0.0009):
        _chalk(k, "M-60 -10 L-40 -34 L-22 -8 L-4 -36 L14 -8 L32 -36 L52 -10", ACID, 5)


def _somebody(k: Ink, x: float, y: float, q: float, who: int) -> None:
    """From behind, on the edge of the world, legs over the side."""
    c, dark, coat, hair = k.c, "#070d12", ("#8a2f55", "#2c4a66")[who], (GEM, PINK)[who]
    lamp = GLOW if not k.other else "#fffdf2"
    with k.at(x, y, q * (1 if not who else -1), q):
        k.round()
        k.oval(0, 6, 62, 9).fill(dark, 0.45)
        # legs hang down in front of the pipe
        for a, b in ((-24, -30), (22, 34)):
            k.poly((a, -4), (a + (b - a) * 0.3, 34), (b, 86), close=False).stroke(dark, 25)
            k.poly((a, -4), (a + (b - a) * 0.3, 34), (b, 80), close=False).stroke("#2b3440", 19)
            k.svg(f"M{b - 13} 74 L{b + 11} 74 L{b + 14} 100 Q{b + 12} 106 {b - 12} 106 L{b - 18} 100Z").fill(dark)
            k.line(b - 11, 84, b + 10, 84).stroke((PINK, GEM)[who], 3.6)
        # coat
        k.svg("M-36 -104 Q0 -120 36 -104 Q52 -60 54 2 Q28 16 0 10 Q-28 16 -54 2 Q-52 -60 -36 -104Z").fill(coat, keep=True)
        k.stroke(dark, 4)
        k.svg("M4 -110 Q28 -112 36 -104 Q52 -60 54 2 Q36 11 18 11 Q26 -50 4 -110Z").fill(dark, 0.30)
        k.svg("M0 -110 L0 8").stroke(dark, 2.6, 0.7)
        k.svg("M-40 -22 Q0 -12 46 -22").stroke(BRASS, 6.5)
        k.box(-7, -23, 14, 11, 2).fill(SHINE)
        # one arm behind, on the pipe; the other holds up what they found
        k.svg("M-34 -92 Q-64 -60 -60 -18 L-58 4").stroke(dark, 25)
        k.svg("M-34 -92 Q-64 -60 -60 -18 L-58 2").stroke(coat, 18)
        k.dot(-58, 4, 9).fill("#e2b08e")
        if who:
            k.svg("M36 -92 Q62 -64 56 -20 L52 2").stroke(dark, 25)
            k.svg("M36 -92 Q62 -64 56 -20 L52 0").stroke(coat, 18)
            k.dot(52, 2, 9).fill("#e2b08e")
        else:
            k.svg("M34 -94 Q62 -96 74 -124").stroke(dark, 24)
            k.svg("M34 -94 Q62 -96 74 -122").stroke(coat, 17)
            k.dot(76, -132, 9.5).fill("#e2b08e")
            k.poly((78, -176), (92, -160), (84, -138), (70, -138), (62, -160)).fill(GEM, keep=True)
            k.stroke(dark, 3.4)
            k.poly((78, -176), (62, -160), (76, -156)).fill(GLOW)
            k.poly((76, -156), (84, -138), (70, -138)).fill(DEEP, 0.6)
        # scarf, head, hair in a knot, goggles
        k.svg("M-28 -110 Q0 -96 28 -110 L26 -124 Q0 -112 -26 -124Z").fill((ACID, BRASS)[who])
        k.svg("M-20 -108 Q-36 -84 -32 -58 L-18 -62 Q-20 -84 -8 -106Z").fill((ACID, BRASS)[who])
        k.svg("M-34 -146 Q-38 -186 0 -190 Q38 -186 34 -146 Q32 -116 0 -112 Q-32 -116 -34 -146Z").fill(dark)
        k.svg("M-30 -146 Q-34 -182 0 -186 Q34 -182 30 -146 Q29 -128 18 -118 L12 -132 L4 -115 L-5 -131 L-13 -116 L-22 -126 Q-29 -134 -30 -146Z").fill(hair)
        k.svg("M4 -186 Q34 -182 30 -146 Q29 -128 18 -118 L12 -132 Q24 -156 4 -186Z").fill(dark, 0.25)
        if who:
            k.svg("M-30 -150 Q-46 -110 -34 -78 L-20 -72 Q-26 -108 -14 -140Z").fill(hair, keep=True)
            k.stroke(dark, 3)
        else:
            k.dot(-3, -196, 16).fill(dark)
            k.dot(-3, -196, 12).fill(hair)
            k.svg("M-10 -200 Q-2 -190 6 -200").stroke(dark, 2, 0.5)
        k.svg("M-33 -158 Q0 -146 33 -158").stroke(dark, 9)
        k.svg("M-33 -158 Q0 -146 33 -158").stroke(BRASS, 4)
        # the light from above on one side
        k.svg("M31 -146 Q33 -172 16 -182 M50 -40 Q46 -84 36 -102").stroke(lamp, 3.2, 0.9)
    if not who and not k.other:
        k.glow(x + 77 * q, y - 157 * q, 78 * q, GEM, 0.9, light=True)
