"""A moon somebody has just reached: the ship is down, its lights are on, and a planet with rings fills the sky.
In a light palette it is morning there, the pad is empty, and the four stripes lead up to where the ship is now."""

from __future__ import annotations

import math

import cairo

from .ink import Ink, dice

STYLE = ("landing", "Landing site")
HOME, LATE = "Starfield Void", "Starfield Bone"
NAVY, GOLD, ORANGE, CRIMSON = "#2e4e7e", "#d9b36a", "#e8722a", "#a53838"
FOUR = (NAVY, GOLD, ORANGE, CRIMSON)
BONE, STEEL, IRON, INK, GLASS = "#eceae5", "#aeb4bb", "#6d757e", "#171b1f", "#8fc3dd"
LAMP = "#ffe2a6"
OTHER = {
    "light": "day", "#07090d": "#8fb0d0", "#101722": "#b7cde0", "#24364f": "#dde4e6", "#7d5a48": "#f7ead2", "#d98a4e": "#fff3dc",
    "#2d3a4c": "#c2cbd3", "#1e2834": "#a3afba", "#26303c": "#b3ac9f", "#171e27": "#8f887c", "#3a3e45": "#e2d6c0", "#24282e": "#cbbca2", "#15181c": "#a8977c", "#0e1013": "#85765f", "#4a4e55": "#f2e9d8",
    "#0b0d10": "#4d463c", "#c89a62": "#e4d3b6", "#a06f45": "#d3bd9b", "#e6cfa0": "#f6ecd8", "#6e4a34": "#bda98c", "#3a2a24": "#a9adb0", LAMP: "#fff6e2"}


def draw(k: Ink, w: int, h: int, seed: int = 0) -> None:
    roll, s, c = dice(1961 + seed * 19), min(w, h), k.c
    hz = h * 0.70
    k.shade(cairo.LinearGradient(0, 0, 0, hz), [(0, "#07090d"), (0.42, "#101722"), (0.76, "#24364f"), (0.94, "#7d5a48"), (1, "#d98a4e")])
    c.paint()
    if not k.other:
        _stars(k, w, h, s, roll)
    px, py, pr = w * 0.70, h * 0.335, s * 0.215
    sx, sy = w * 0.285, h * 0.80
    # the way here, or the way on: four stripes, wide where they are near
    a, b, d, e = (sx - s * 0.02, sy - s * 0.02), (sx - s * 0.03, h * 0.22), (w * 0.42, h * 0.03), (w * 1.04, h * 0.10)
    # mountains, from the far ones to the near ones
    _peaks(k, w, hz + s * 0.025, s, 0.085, "#2d3a4c", "#1e2834", dice(4 + seed), 0.13)
    k.shade(cairo.LinearGradient(0, hz - s * 0.10, 0, hz + s * 0.03), [(0, "#d98a4e", 0), (1, "#d98a4e", 0.34)])
    k.box(0, hz - s * 0.10, w, s * 0.13)
    c.fill()
    _peaks(k, w, hz + s * 0.035, s, 0.13, "#26303c", "#171e27", dice(9 + seed), 0.27, skip=(0.12, 0.62))
    _ground(k, w, h, hz + s * 0.02, s, roll)
    _outpost(k, w * 0.845, h * 0.765, s)
    _pad(k, sx, sy, s)
    _stripes(k, (a, b, d, e), s)
    _planet(k, px, py, pr, s)
    _chart(k, px, py, pr, s, hz)
    if k.other:
        x, y, *_ = _curve((a, b, d, e), 0.60)
        for r, q in ((0.11, 0.9), (0.05, 1.0)):
            k.dot(x - s * 0.016, y + s * 0.004, s * r)
            k.shade(cairo.RadialGradient(x - s * 0.016, y + s * 0.004, 0, x - s * 0.016, y + s * 0.004, s * r), [(0, "#ffffff", q), (1, "#ffffff", 0)])
            c.fill()
        with k.at(x, y, s * 0.00036, turn=-0.24), k.at(240, 108):
            _ship(k, flying=True)
        _dust(k, sx, sy, s, roll)
        _rover(k, w * 0.60, h * 0.90, s * 0.00068)
    else:
        with k.at(sx, sy, s * 0.00118):
            _ship(k, flying=False)
    _astronaut(k, w * 0.505, h * 0.965, s * 0.00100)
    _stones(k, w, h, s, roll)


def _stars(k: Ink, w: float, h: float, s: float, roll) -> None:
    # a band of dust from corner to corner
    for i in range(34):
        t = i / 33
        k.glow(w * t, h * (0.60 - 0.62 * t) + math.sin(t * 9) * s * 0.03, s * (0.14 + 0.05 * math.sin(i * 2.1)), "#24364f" if i % 3 else "#7d5a48", 0.13, light=True)
    for _ in range(int(330 * w / h / 1.7)):
        x, y = roll() * w, roll() ** 1.25 * h * 0.66
        near = abs(y - h * (0.60 - 0.62 * x / w)) < s * 0.13
        k.dot(x, y, s * (0.0005 + 0.0017 * roll() ** 4)).fill(BONE if roll() < 0.8 else GOLD, (0.35 + 0.6 * roll()) * (1 if near or roll() < 0.6 else 0.4))
    # charted ones, joined up by whoever flew here
    for ox, oy, pts, lines in ((0.055, 0.12, ((0, 0), (0.05, 0.045), (0.11, 0.03), (0.15, 0.10), (0.09, 0.135)), ((0, 1), (1, 2), (2, 3), (3, 4), (4, 1))),
                               (0.415, 0.33, ((0, 0), (0.035, -0.055), (0.085, -0.05), (0.12, 0.01), (0.07, 0.05)), ((0, 1), (1, 2), (2, 3), (3, 4)))):
        at = [(w * ox + s * x, h * oy + s * y) for x, y in pts]
        for i, j in lines:
            k.line(*at[i], *at[j]).stroke(STEEL, s * 0.0011, 0.42)
        for i, (x, y) in enumerate(at):
            k.dot(x, y, s * (0.0036 if i % 3 else 0.005)).fill(BONE)
            k.dot(x, y, s * 0.0085).stroke(GOLD, s * 0.0011, 0.6)


def _curve(q, t: float) -> tuple[float, float, float, float]:
    """Where a Bezier curve is at t, and where it is heading."""
    u = 1 - t
    f = (u ** 3, 3 * u * u * t, 3 * u * t * t, t ** 3)
    g = (-3 * u * u, 3 * u * u - 6 * u * t, 6 * u * t - 3 * t * t, 3 * t * t)
    x, y = (sum(m * p[i] for m, p in zip(f, q)) for i in (0, 1))
    dx, dy = (sum(m * p[i] for m, p in zip(g, q)) for i in (0, 1))
    n = math.hypot(dx, dy) or 1
    return x, y, dx / n, dy / n


def _stripes(k: Ink, q, s: float) -> None:
    begin, end = (0.0, 0.60) if k.other else (0.07, 1.0)  # at night they end behind the ship
    n = 90
    for band, col in enumerate(FOUR):
        near, far = [], []
        for i in range(n + 1):
            t = begin + (end - begin) * i / n
            x, y, dx, dy = _curve(q, t)
            wide = s * 0.128 * (1 - 0.80 * min(1, t / 0.9)) * (1 if not k.other else 1 - 0.75 * (t / end) ** 3)
            for out, edge in ((near, band - 2), (far, band - 1 - 0.06)):
                out.append((x - dy * wide * edge / 4, y + dx * wide * edge / 4))
        k.poly(*near, *reversed(far))
        x0, y0 = q[0]
        k.shade(cairo.LinearGradient(x0, y0, x0 + s * 0.5, y0 - s * 0.9), [(0, col), (1, k.mix(col, BONE, 0.10))])
        k.c.fill()


def _planet(k: Ink, x: float, y: float, r: float, s: float) -> None:
    c, tilt, flat = k.c, -0.36, 0.27
    k.glow(x, y, r * 2.1, "#c89a62", 0.30, light=True)

    def ring(front: bool) -> None:
        c.save()
        c.translate(x, y)
        c.rotate(tilt)
        c.save()
        c.scale(1, flat)
        for a, b, col, q in ((1.34, 1.47, "#a06f45", 0.55), (1.49, 1.72, "#e6cfa0", 0.92), (1.73, 1.80, "#c89a62", 0.8), (1.84, 1.98, "#e6cfa0", 0.7), (2.00, 2.03, "#c89a62", 0.7), (2.10, 2.13, "#e6cfa0", 0.45)):
            c.new_path()
            a0, a1 = (0, math.pi) if front else (math.pi, math.tau)
            c.arc(0, 0, r * b, a0, a1)
            c.arc_negative(0, 0, r * a, a1, a0)
            c.close_path()
            k.fill(col, q)
        if not front:  # the planet's own shadow
            c.new_path()
            c.arc(0, 0, r * 1.98, -1.22, -0.72)
            c.arc_negative(0, 0, r * 1.34, -0.40, -1.35)
            c.close_path()
            k.fill("#07090d", 0.6 if not k.other else 0.16)
        c.restore()
        c.restore()
    ring(False)
    k.dot(x, y, r)
    with k.inside():
        k.box(x - r, y - r, 2 * r, 2 * r).fill("#c89a62")
        c.save()
        c.translate(x, y)
        c.rotate(tilt)
        top = -r
        for wide, col in ((0.16, "#6e4a34"), (0.12, "#a06f45"), (0.18, "#c89a62"), (0.09, "#e6cfa0"), (0.20, "#c89a62"), (0.07, "#a06f45"), (0.26, "#e6cfa0"), (0.10, "#c89a62"), (0.08, "#6e4a34"), (0.20, "#a06f45"), (0.14, "#c89a62"), (0.12, "#e6cfa0"), (0.12, "#a06f45"), (0.3, "#6e4a34")):
            c.move_to(-r * 1.1, top)
            for i in range(41):
                u = -1.1 + 2.2 * i / 40
                c.line_to(u * r, top + r * (0.13 * (1 - u * u) + 0.014 * math.sin(u * 13 + top)))
            for i in range(41):
                u = 1.1 - 2.2 * i / 40
                c.line_to(u * r, top + wide * r + r * (0.15 * (1 - u * u) + 0.014 * math.sin(u * 11 + top * 2)))
            c.close_path()
            k.fill(col)
            top += wide * r
        # a storm that has been there for as long as anyone has looked
        k.oval(-r * 0.32, r * 0.40, r * 0.19, r * 0.085).fill("#6e4a34", 0.9)
        k.oval(-r * 0.32, r * 0.40, r * 0.145, r * 0.058).fill(ORANGE, 0.85)
        k.oval(-r * 0.33, r * 0.39, r * 0.08, r * 0.027).fill("#e6cfa0", 0.9)
        c.restore()
        # its night side, and the thin shadow of the rings
        k.shade(cairo.RadialGradient(x - r * 0.62, y + r * 0.30, r * 0.55, x - r * 0.40, y + r * 0.18, r * 1.52), [(0, "#07090d", 0), (0.55, "#07090d", 0.35 if not k.other else 0.05), (1, "#07090d", 0.93 if not k.other else 0.42)])
        k.dot(x, y, r)
        c.fill()
        c.save()
        c.translate(x, y)
        c.rotate(tilt)
        c.scale(1, flat)
        c.new_path()
        c.arc(0, -r * 0.42, r * 1.34, 0, math.pi)
        c.restore()
        k.stroke("#3a2a24", r * 0.05, 0.5)
    c.arc(x, y, r * 0.996, 1.2, 4.2)
    k.stroke("#e6cfa0", s * 0.0022, 0.9)
    ring(True)


def _chart(k: Ink, x: float, y: float, r: float, s: float, low: float) -> None:
    """What the ship's computer draws around it."""
    col, a = (BONE, 0.42) if not k.other else (INK, 0.38)
    for i in range(120):
        t = i / 120 * math.tau
        q0, q1 = 2.30, (2.35 if i % 10 else 2.42)
        if y + math.sin(t) * r * 2.42 > low - s * 0.06 or i % 60 in (28, 29, 30, 31, 32):
            continue
        k.line(x + math.cos(t) * r * q0, y + math.sin(t) * r * q0, x + math.cos(t) * r * q1, y + math.sin(t) * r * q1)
    k.stroke(col, s * 0.0012, a)
    for t, q, z, light in ((5.35, 2.30, 0.13, BONE), (2.95, 2.30, 0.075, GOLD)):  # two moons on their way round
        mx, my = x + math.cos(t) * r * q, y + math.sin(t) * r * q
        k.dot(mx, my, r * z)
        k.shade(cairo.RadialGradient(mx - r * z * 0.5, my + r * z * 0.3, 0, mx, my, r * z * 1.05), [(0, light if not k.other else "#ffffff"), (0.5, STEEL), (1, "#1e2834")])
        k.c.fill()
        k.dot(mx, my, r * (z + 0.045)).stroke(ORANGE, s * 0.0016, 0.9)


def _peaks(k: Ink, w: float, base: float, s: float, high: float, light: str, dark: str, roll, step: float, skip: tuple[float, float] | None = None) -> None:
    """Every mountain has a side in the light and a side in the dark."""
    x = -s * 0.1
    every = []
    while x < w + s * 0.2:
        every.append((x, high * (0.45 + 0.75 * roll()), 0.8 + 0.6 * roll()))
        x += s * step * (0.45 + 0.7 * roll())
    for x, up, fat in sorted(every, key=lambda m: -m[1]):
        if skip and skip[0] < x / w < skip[1]:
            up *= 0.42
        up, half = up * s, up * s * fat * 1.25
        rough = [(roll() - 0.5) * 0.12 for _ in range(12)]
        left = [(x - half * (1 - t) + half * rough[i] * (0 < i < 4), base - up * t) for i, t in enumerate((0, 0.32, 0.55, 0.78, 1))]
        right = [(x + half * t + half * rough[i + 5] * (0 < i < 4), base - up * (1 - t)) for i, t in enumerate((0, 0.25, 0.48, 0.74, 1))]
        k.poly(*left, *right)
        k.shade(cairo.LinearGradient(0, base - up, 0, base), [(0, dark), (1, k.mix(dark, light, 0.45))])
        k.c.fill()
        ridge = [(x + half * (0.10 * t + rough[i + 7] * 0.9), base - up * (1 - t)) for i, t in enumerate((0, 0.24, 0.5, 0.75, 1))]
        ridge[0] = (x, base - up)
        k.poly(*left, *ridge[1:], close=True)
        k.shade(cairo.LinearGradient(0, base - up, 0, base), [(0, k.mix(light, BONE, 0.16)), (1, light)])
        k.c.fill()


def _ground(k: Ink, w: float, h: float, y0: float, s: float, roll) -> None:
    c = k.c
    k.box(0, y0, w, h - y0)
    k.shade(cairo.LinearGradient(0, y0, 0, h), [(0, "#4a4e55"), (0.12, "#3a3e45"), (0.6, "#24282e"), (1, "#15181c")])
    c.fill()
    deep = h - y0
    for _ in range(int(w / s * 34)):  # craters, flat with distance
        t = roll() ** 1.5
        x, y, r = roll() * w, y0 + deep * (0.06 + 0.9 * t), s * (0.008 + 0.05 * t * roll() + 0.012 * t)
        k.oval(x, y, r, r * 0.27).fill("#15181c", 0.62)
        k.oval(x + r * 0.10, y + r * 0.055, r * 0.86, r * 0.20).fill("#24282e", 0.9)
        c.save()
        c.translate(x, y)
        c.scale(1, 0.27)
        c.new_sub_path()
        c.arc(0, 0, r, 0.3, 2.6)
        c.restore()
        k.stroke("#4a4e55", s * 0.0018, 0.8)
    for _ in range(int(w / s * 70)):
        t = roll()
        x, y = roll() * w, y0 + deep * (0.03 + 0.95 * t)
        k.line(x, y, x + s * (0.01 + 0.04 * roll()) * (0.4 + t), y).stroke("#4a4e55" if roll() < 0.5 else "#15181c", s * 0.0012 * (0.5 + t), 0.5)


def _stones(k: Ink, w: float, h: float, s: float, roll) -> None:
    """In front of everything, and in the dark."""
    for x, y, r in ((0.00, 1.02, 0.15), (0.095, 1.035, 0.075), (0.985, 1.02, 0.16), (0.885, 1.04, 0.09), (0.70, 1.02, 0.032), (0.405, 1.025, 0.036)):
        n, pts = 9, []
        for i in range(n):
            a = math.pi + math.pi * i / (n - 1)
            q = s * r * (0.78 + 0.34 * roll())
            pts.append((w * x + math.cos(a) * q * 1.25, h * y + math.sin(a) * q * 0.72))
        k.poly(*pts).fill("#0e1013")
        for i in range(1, 4):
            k.poly(pts[i], pts[i + 1], (w * x + (pts[i][0] - w * x) * 0.45, h * y - s * r * 0.18)).fill("#24282e", 0.75 - i * 0.12)


def _outpost(k: Ink, x: float, y: float, s: float) -> None:
    """Three houses that came in boxes, and a mast that says where they are."""
    q, c = s * 0.00125, k.c
    k.glow(x + 20 * q, y - 14 * q, 130 * q, LAMP, 0.42 if not k.other else 0.0, light=True)
    with k.at(x, y, q):
        k.oval(0, 5, 190, 11).fill("#0b0d10", 0.5)
        # solar panels
        for i in range(4):
            a = -178 + i * 30
            k.line(a + 9, 2, a + 9, -14).stroke("#0b0d10", 3)
            k.poly((a, -8), (a + 22, -8), (a + 30, -30), (a + 8, -30)).fill(NAVY, keep=True)
            k.stroke(STEEL, 1.6)
            k.line(a + 4, -19, a + 26, -19).line(a + 11, -8, a + 19, -30).stroke(STEEL, 0.9, 0.8)
        # the dome
        c.move_to(-52, 0)
        c.curve_to(-52, -78, 44, -78, 44, 0)
        c.close_path()
        with k.inside():
            k.shade(cairo.LinearGradient(-52, 0, 44, 0), [(0, BONE), (0.45, STEEL), (1, IRON)])
            c.paint()
            for i in range(-3, 4):
                c.move_to(-4 + i * 4, -62)
                c.curve_to(-4 + i * 13, -50, -4 + i * 17, -24, -4 + i * 17.5, 0)
            k.stroke("#0b0d10", 1.1, 0.5)
            k.box(-60, -22, 120, 5).fill(ORANGE)
            k.box(-60, -17, 120, 3).fill(NAVY)
        for a in (-37, -19, 13, 28):
            k.box(a, -42 if a in (-19, 13) else -36, 9, 11, 3).fill(LAMP if not k.other else GLASS, keep=True)
            k.stroke("#0b0d10", 1.4)
        k.box(-9, -20, 16, 20, 4).fill("#0b0d10")
        k.box(-6, -17, 10, 17, 2).fill(LAMP)
        # a round house and a long one
        k.box(44, -13, 26, 8).fill(IRON)
        for a, wide, tall in ((66, 58, 40), (128, 74, 30)):
            k.box(a, -tall, wide, tall, 7)
            k.shade(cairo.LinearGradient(0, -tall, 0, 0), [(0, BONE), (0.55, STEEL), (1, IRON)])
            c.fill()
            k.box(a, -tall + 8, wide, 3).fill(CRIMSON)
            k.box(a, -tall + 11, wide, 2.6).fill(GOLD)
            for j in range(int(wide // 16)):
                k.box(a + 7 + j * 16, -tall + 18, 8, 8, 2).fill(LAMP if not k.other else GLASS, keep=True)
                k.stroke("#0b0d10", 1.2)
        k.box(122, -11, 8, 7).fill(IRON)
        # the mast and the dish
        k.line(-78, 2, -78, -146).stroke(IRON, 3.4)
        for i in range(6):
            k.line(-84 + i * 0.7, -i * 22, -72 - i * 0.7, -22 - i * 22).line(-72 - i * 0.7, -i * 22, -84 + i * 0.7, -22 - i * 22)
        k.stroke(IRON, 1.2)
        k.dot(-78, -149, 4).fill(ORANGE)
        with k.at(-78, -104, 1, turn=-0.75):
            c.move_to(-21, 0)
            c.curve_to(-15, 16, 15, 16, 21, 0)
            c.close_path()
            k.fill(BONE)
            k.oval(0, 0, 21, 4).fill(IRON)
            k.line(0, 0, 0, -14).stroke(BONE, 2)
            k.dot(0, -15, 2.4).fill(ORANGE)
    if not k.other:
        k.glow(x - 78 * q, y - 149 * q, 34 * q, ORANGE, 0.9, light=True)


def _pad(k: Ink, x: float, y: float, s: float) -> None:
    c = k.c

    def disc(r: float, col: str, a: float = 1.0) -> None:
        k.oval(x, y + s * 0.012, s * r, s * r * 0.19).fill(col, a)
    disc(0.375, "#0b0d10", 0.45)
    c.save()
    c.translate(0, s * 0.012)
    disc(0.352, "#0b0d10")
    c.restore()
    disc(0.352, IRON)
    disc(0.338, "#4a4e55")
    disc(0.300, GOLD)
    disc(0.288, "#3a3e45")
    disc(0.17, BONE, 0.8)
    disc(0.158, "#3a3e45")
    for i in range(16):
        a = i / 16 * math.tau
        px, py = x + math.cos(a) * s * 0.345, y + s * 0.012 + math.sin(a) * s * 0.345 * 0.19
        col = LAMP if i % 4 else ORANGE
        if not k.other:
            k.glow(px, py, s * 0.022, col, 0.9, light=True)
        k.oval(px, py, s * 0.0052, s * 0.0036).fill(col)


def _ship(k: Ink, flying: bool) -> None:
    """From the side, nose to the right. 460 long, and it stands on y = 0."""
    c, dark = k.c, "#0b0d10"
    lift = -58
    if not flying:
        k.oval(0, 8, 250, 20).fill(dark, 0.6)
        for a in (-150, -30, 116):  # legs
            k.poly((a - 16, lift + 4), (a + 16, lift + 4), (a + 9, -26), (a - 9, -26)).fill(IRON)
            k.line(a - 20, lift + 6, a + 2, -14).stroke(STEEL, 5)
            k.box(a - 6, -30, 12, 22).fill(STEEL)
            k.poly((a - 26, 2), (a - 17, -10), (a + 17, -10), (a + 26, 2)).fill(BONE)
            k.box(a - 26, 0, 52, 5, 2).fill(dark)
        # the ramp is out, and there is light in the door
        k.poly((22, lift + 2), (62, lift + 2), (104, 6), (52, 6)).fill(LAMP, 0.9)
        k.poly((28, lift + 2), (32, lift + 2), (62, 6), (54, 6)).fill(IRON)
        k.poly((56, lift + 2), (61, lift + 2), (104, 6), (96, 6)).fill(IRON)
        for i in range(6):
            t = i / 6
            k.line(30 + 28 * t, lift + 6 + 58 * t, 60 + 40 * t, lift + 6 + 58 * t).stroke(IRON, 2)
    with k.at(0, lift):
        # engines
        for y, r in ((-74, 25), (-26, 27)):
            k.poly((-214, y - r * 0.62), (-214, y + r * 0.62), (-250, y + r), (-250, y - r))
            k.shade(cairo.LinearGradient(0, y - r, 0, y + r), [(0, STEEL), (0.5, IRON), (1, INK)])
            c.fill()
            k.oval(-250, y, 6, r).fill("#0b0d10" if not flying else "#ffffff")
            k.oval(-250, y, 3.5, r * 0.72).fill(ORANGE if not flying else LAMP)
            for i in range(3):
                k.line(-222 - i * 9, y - r * (0.70 + 0.10 * i), -222 - i * 9, y + r * (0.70 + 0.10 * i))
            k.stroke(INK, 1.6, 0.6)
            if flying:
                k.poly((-252, y - r * 0.8), (-430, y - 3), (-252, y + r * 0.8)).fill(LAMP, 0.95)
        k.box(-216, -104, 46, 106, 6)
        k.shade(cairo.LinearGradient(0, -104, 0, 2), [(0, STEEL), (0.6, IRON), (1, INK)])
        c.fill()
        # fin
        k.svg("M-206 -102 L-176 -102 L-150 -152 L-186 -152Z").fill(NAVY)
        k.svg("M-186 -152 L-150 -152 L-153.500 -146 L-189 -146Z").fill(ORANGE)
        # the long hull
        k.svg("M-172 -110 L96 -110 L122 -92 L122 -14 L96 4 L-172 4Z")
        k.shade(cairo.LinearGradient(0, -110, 0, 4), [(0, "#ffffff"), (0.16, BONE), (0.62, STEEL), (1, IRON)])
        c.fill()
        for i, col in enumerate(FOUR):
            k.box(-160 + i * 11, -110, 11, 114).fill(col)
        # the upper deck
        k.svg("M-92 -110 L-84 -140 L52 -140 L70 -110Z")
        k.shade(cairo.LinearGradient(0, -140, 0, -110), [(0, BONE), (1, STEEL)])
        c.fill()
        for i in range(5):
            k.box(-70 + i * 23, -131, 14, 11, 3).fill(LAMP if not k.other else GLASS, keep=True)
            k.stroke(INK, 1.8)
        # the nose, mostly window
        k.svg("M122 -96 L158 -92 Q206 -78 222 -42 L222 -22 Q200 -6 160 -4 L122 -10Z")
        k.shade(cairo.LinearGradient(0, -96, 0, -4), [(0, "#ffffff"), (0.4, BONE), (1, IRON)])
        c.fill()
        k.svg("M136 -88 L158 -85 Q192 -74 208 -48 L136 -48Z").fill(INK)
        k.svg("M140 -84 L157 -81 Q186 -72 201 -52 L140 -52Z")
        k.shade(cairo.LinearGradient(140, -84, 190, -48), [(0, LAMP if not k.other else "#ffffff"), (0.5, GLASS), (1, NAVY)])
        c.fill()
        k.line(160, -86, 160, -48).line(182, -76, 182, -48).stroke(INK, 3.6)
        k.svg("M126 -40 L221 -40 L222 -32 L126 -32Z").fill(ORANGE)
        # plates, screws, hatches
        for a in (-104, -52, 0, 52):
            k.line(a, -110, a, 4)
        k.line(-116, -60, 122, -60).line(-116, -24, 122, -24)
        k.stroke(INK, 1.3, 0.38)
        for a, b, wide, tall in ((-96, -100, 34, 30), (-44, -100, 34, 30), (60, -50, 40, 18)):
            k.box(a, b, wide, tall, 3).fill(IRON, 0.35, keep=True)
            k.stroke(INK, 1.2, 0.5)
        for i in range(4):
            k.box(-92 + i * 7, -96, 3.4, 22).fill(INK, 0.55)
        k.dot(28, -80, 12).fill(INK)
        k.dot(28, -80, 8.6).fill(LAMP if not k.other else GLASS)
        k.dot(80, -80, 12).fill(INK)
        k.dot(80, -80, 8.6).fill(LAMP if not k.other else GLASS)
        k.box(-40, -52, 78, 20, 2).fill(ORANGE)
        for i in range(6):
            k.poly((-36 + i * 13, -32), (-30 + i * 13, -32), (-22 + i * 13, -52), (-28 + i * 13, -52)).fill(INK, 0.85)
        k.box(10, -20, 58, 25, 3).fill(INK)
        k.box(14, -16, 50, 21, 2).fill(LAMP if not flying else IRON)
        k.box(-172, 0, 268, 8, 3).fill(INK, 0.8)
        # antennas
        k.line(20, -140, 20, -174).line(34, -140, 40, -160).stroke(STEEL, 2.4)
        k.dot(20, -176, 3.6).fill(ORANGE)
        k.oval(-36, -148, 20, 6).fill(BONE)
        k.line(-36, -148, -36, -138).stroke(IRON, 4)
    if not flying:
        for a, b, r, col in ((40, lift - 6, 120, LAMP), (178, lift - 66, 60, GLASS), (20, lift - 176, 26, ORANGE)):
            k.glow(a, b, r, col, 0.55, light=True)


def _dust(k: Ink, x: float, y: float, s: float, roll) -> None:
    """The ship was still here a minute ago."""
    for _ in range(60):
        a, q, r = roll() * math.tau, 0.12 + 0.30 * roll(), s * (0.03 + 0.06 * roll())
        px, py = x + math.cos(a) * s * q * 1.15, y + s * 0.006 + math.sin(a) * s * q * 0.17 - s * 0.03 * roll()
        k.dot(px, py, r)
        k.shade(cairo.RadialGradient(px, py, 0, px, py, r), [(0, "#ffffff", 0.34), (1, "#ffffff", 0)])
        k.c.fill()


def _rover(k: Ink, x: float, y: float, q: float) -> None:
    c = k.c
    with k.at(x, y, q):
        k.oval(0, 6, 150, 13).fill("#4d463c", 0.45)
        k.line(-190, 8, -540, 26).line(-178, 16, -500, 38).stroke("#a8977c", 5, 0.6)  # where it came from
        k.svg("M-120 -34 L-108 -62 L96 -62 L124 -40 L124 -28 L-120 -28Z")
        k.shade(cairo.LinearGradient(0, -62, 0, -28), [(0, "#ffffff"), (1, STEEL)])
        c.fill()
        for i, col in enumerate(FOUR):
            k.box(-100 + i * 9, -62, 9, 34).fill(col)
        k.svg("M-10 -62 L2 -104 L62 -104 L90 -62Z").fill(BONE)
        k.svg("M4 -66 L12 -98 L58 -98 L78 -66Z")
        k.shade(cairo.LinearGradient(0, -98, 60, -60), [(0, "#ffffff"), (0.4, GLASS), (1, NAVY)])
        c.fill()
        k.line(36, -98, 36, -66).stroke(INK, 3)
        k.line(-70, -62, -70, -128).stroke(IRON, 3.4)
        k.oval(-70, -130, 20, 6, -0.35).fill(BONE)
        k.dot(-70, -134, 3.4).fill(ORANGE)
        k.box(-58, -78, 40, 16, 3).fill(ORANGE)
        for a in (-88, 0, 88):
            k.line(a, -36, a, -20).stroke(IRON, 9)
            k.dot(a, -16, 23).fill("#4d463c")
            k.dot(a, -16, 14).fill(STEEL)
            k.dot(a, -16, 5).fill(ORANGE)
            for i in range(10):
                t = i / 10 * math.tau
                k.line(a + math.cos(t) * 15, -16 + math.sin(t) * 15, a + math.cos(t) * 22, -16 + math.sin(t) * 22)
            k.stroke(IRON, 2.4)


def _astronaut(k: Ink, x: float, y: float, q: float) -> None:
    """Seen from behind, a case in one hand, looking up."""
    c, dark = k.c, "#0b0d10"
    lit, mid = BONE, STEEL
    k.oval(x + 26 * q, y + 4 * q, 86 * q, 11 * q).fill(dark, 0.5)
    with k.at(x, y, q):
        k.round()
        # legs, boots
        for m, a in ((-1, 0), (1, 7)):
            k.svg(f"M{m * 4} -108 L{m * 40} -108 Q{m * 44} -60 {m * 37} -20 L{m * 11} -20 Q{m * 8} -60 {m * 4} -108Z").fill(mid if m > 0 else lit)
            k.svg(f"M{m * 10} -30 L{m * 38} -30 L{m * 43} 0 L{m * 7} 0Z").fill(IRON)
            k.box(min(m * 6, m * 44), -5, 38, 7, 2).fill(dark)
            k.box(min(m * 9, m * 41), -66, 32, 6).fill(ORANGE)
        # arms: one hangs and carries, one is up against the glare
        k.svg("M-46 -206 Q-68 -198 -70 -160 L-74 -112 Q-66 -102 -54 -110 L-46 -160Z").fill(lit)
        k.svg("M-76 -124 L-52 -122 L-53 -112 L-75 -114Z").fill(NAVY)
        k.box(-80, -112, 30, 18, 8).fill(IRON)
        k.box(-98, -96, 62, 46, 6).fill(GOLD, keep=True)  # the case
        k.stroke(dark, 3)
        k.box(-80, -106, 26, 12, 4).stroke(dark, 4)
        k.box(-98, -78, 62, 6).fill(dark, 0.6)
        # body and pack
        k.svg("M-50 -210 Q0 -226 50 -210 L48 -100 L-48 -100Z").fill(lit)
        k.svg("M-48 -110 L48 -110 L46 -96 L-46 -96Z").fill(IRON)
        k.box(-42, -226, 84, 108, 12)
        k.shade(cairo.LinearGradient(-42, 0, 42, 0), [(0, "#ffffff"), (0.4, BONE), (1, STEEL)])
        c.fill()
        for i, col in enumerate(FOUR):
            k.box(-42, -194 + i * 7, 84, 7).fill(col)
        k.box(-28, -156, 56, 28, 4).fill(IRON)
        for a in (-17, -1, 15):
            k.dot(a, -142, 5).fill(dark)
        k.dot(-17, -142, 2.8).fill("#729e86")
        k.dot(-1, -142, 2.8).fill(GOLD)
        k.dot(15, -142, 2.8).fill(ORANGE)
        k.box(-46, -220, 8, 82, 4).fill(IRON)
        k.box(38, -220, 8, 82, 4).fill(IRON)
        # helmet
        k.box(-28, -234, 56, 14, 5).fill(IRON)
        k.dot(0, -264, 38)
        k.shade(cairo.RadialGradient(-13, -278, 4, 0, -264, 40), [(0, "#ffffff"), (0.55, BONE), (1, STEEL)])
        c.fill()
        k.svg("M-37 -272 Q0 -290 37 -272 L38 -262 Q0 -280 -38 -262Z").fill(ORANGE)
        k.box(-43, -276, 11, 26, 4).fill(IRON)
        for col, wide in ((dark, 31), (mid, 25)):
            k.poly((46, -196), (96, -222), (54, -276), close=False).stroke(col, wide, 0.35 if col == dark else 1)
        k.line(78, -245, 69, -257).stroke(NAVY, 25)
        k.svg("M66 -272 Q62 -296 40 -294 L26 -290 L28 -278 L44 -270 L52 -258Z").fill(IRON)
        k.line(-38, -276, -44, -316).stroke(STEEL, 3)
        k.dot(-44, -318, 3.6).fill(ORANGE)
        # the light of the planet runs down one side
        k.svg("M51 -180 L49 -112 M41 -100 Q45 -60 38 -30").stroke(LAMP, 3.4, 0.95)
