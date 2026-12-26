"""A pond from above: koi, lily pads, and the town upside down in the water. At night its signs burn in there; in the
morning there is mist, and a heron the koi know about."""

from __future__ import annotations

import math

import cairo

from .bits import Point, mist
from .ink import TAU, Ink, dice

STYLE = ("pond", "Koi pond")
HOME, LATE = "Neon Koi Pond", "Neon Koi Pond (Light)"
DEEP, WATER, SHALLOW, PAD, PAD2, VEIN, TOWN, TOWN2, RIM = "#050c10", "#08181d", "#0e2a30", "#14503f", "#0d382f", "#2f8f6b", "#0a1418", "#0c1c22", "#35d0c5"
ORANGE, TEAL, PINK, GOLD, WHITE, BLACK, RED, BLUE = "#ff7a4d", "#35d0c5", "#ff8fb0", "#ffd166", "#f4f1ea", "#14181c", "#f2542d", "#5fb2e6"
OTHER = {"light": "day", DEEP: "#a9cbc6", WATER: "#cfe3df", SHALLOW: "#eaf4f1", PAD: "#5fa67c", PAD2: "#468a69", VEIN: "#a5d3b2", TOWN: "#a6c4bd", TOWN2: "#bcd4ce", RIM: "#ffffff"}
WIDTH = ((0, 0.012), (0.02, 0.040), (0.07, 0.074), (0.15, 0.098), (0.28, 0.112), (0.42, 0.108), (0.6, 0.080), (0.78, 0.044), (0.9, 0.028), (1, 0.024))
# what a koi is called says how it is coloured: ground, then patches (where, how long, which side, how wide, colour)
KOI = {
    "kohaku": (WHITE, ((0.13, 0.07, 0, 0.8, RED), (0.36, 0.11, 0.15, 1.1, RED), (0.62, 0.09, -0.2, 1.1, RED), (0.82, 0.04, 0.1, 1.0, RED))),
    "sanke": (WHITE, ((0.15, 0.08, 0, 0.9, RED), (0.42, 0.13, -0.2, 1.0, RED), (0.70, 0.06, 0.2, 1.0, RED), (0.30, 0.035, 0.6, 0.35, BLACK), (0.50, 0.04, -0.5, 0.4, BLACK), (0.62, 0.03, 0.5, 0.4, BLACK), (0.80, 0.03, 0, 0.6, BLACK))),
    "showa": (BLACK, ((0.10, 0.06, 0.3, 0.8, RED), (0.30, 0.08, -0.4, 0.8, WHITE), (0.40, 0.09, 0.35, 0.8, RED), (0.60, 0.07, -0.2, 0.9, WHITE), (0.74, 0.06, 0.2, 0.9, RED))),
    "ogon": ("#f0b93c", ((0.30, 0.22, 0.35, 0.35, "#ffe08a"), (0.62, 0.14, 0.3, 0.35, "#ffe08a"), (0.10, 0.05, 0, 0.5, "#ffe9ae"))),
    "tancho": (WHITE, ((0.105, 0.045, 0, 0.62, RED),)),
    "utsuri": (BLACK, ((0.12, 0.06, -0.4, 0.8, GOLD), (0.32, 0.07, 0.4, 0.8, GOLD), (0.48, 0.07, -0.4, 0.8, GOLD), (0.68, 0.07, 0.2, 0.9, GOLD), (0.86, 0.04, 0, 0.9, GOLD))),
    "asagi": ("#7fa8c4", ((0.40, 0.30, -0.95, 0.35, ORANGE), (0.40, 0.30, 0.95, 0.35, ORANGE), (0.09, 0.05, 0, 0.7, "#dbe8ee"))),
    "bekko": (WHITE, ((0.27, 0.05, 0.3, 0.5, BLACK), (0.40, 0.045, -0.4, 0.5, BLACK), (0.54, 0.05, 0.2, 0.6, BLACK), (0.70, 0.04, -0.2, 0.6, BLACK))),
    "midori": ("#7cc48a", ((0.36, 0.26, 0.3, 0.4, "#c4eab8"), (0.09, 0.05, 0, 0.6, "#d8f2cc"))),
    "shusui": ("#a9cfe0", ((0.45, 0.33, 0, 0.16, "#3a5f7c"), (0.36, 0.24, -0.9, 0.32, RED), (0.36, 0.24, 0.9, 0.32, RED))),
    "beni": ("#f2682e", ((0.34, 0.24, 0.3, 0.35, "#ff9d62"), (0.09, 0.05, 0, 0.6, "#ffb48a"))),
    "butterfly": ("#eef3f6", ((0.36, 0.26, 0.3, 0.35, "#ffffff"), (0.16, 0.04, 0, 0.5, "#c9d6de"))),
}


class Fish:
    """A koi seen from above, one long, bent. Its middle is at 0, 0 and its nose points to the right."""

    def __init__(self, bend: float, n: int = 48) -> None:
        self.n, pts, x, y = n, [], 0.0, 0.0
        for i in range(n + 1):
            t = i / n
            a = bend * (1.9 * (t - 0.35) + 0.35 * math.sin(t * math.pi * 1.6))
            pts.append((x, y, a))
            x, y = x - math.cos(a) / n, y - math.sin(a) / n
        mx, my, _a = pts[int(n * 0.42)]
        self.pts = [(px - mx, py - my, a) for px, py, a in pts]

    def at(self, t: float, side: float, fat: float = 1.0) -> Point:
        """``side``: -1 is the edge on its left, 1 the one on its right."""
        t = max(0.0, min(1.0, t))
        i = min(self.n - 1, int(t * self.n))
        f = t * self.n - i
        (x0, y0, a0), (x1, y1, a1) = self.pts[i], self.pts[i + 1]
        a, x, y = a0 + (a1 - a0) * f, x0 + (x1 - x0) * f, y0 + (y1 - y0) * f
        (t0, w0), (t1, w1) = next((p, q) for p, q in zip(WIDTH, WIDTH[1:]) if q[0] >= t)
        d = (w0 + (w1 - w0) * (t - t0) / (t1 - t0)) * side * fat
        return x - math.sin(a) * d, y + math.cos(a) * d

    def body(self, fat: float = 1.0) -> list[Point]:
        q = [i / 36 for i in range(37)]
        return [self.at(t, -1, fat) for t in q] + [self.at(t, 1, fat) for t in reversed(q)]

    def patch(self, t: float, long: float, side: float, wide: float, edge: float = 0.97) -> list[Point]:
        out = []
        for i in range(26):
            u = i / 26 * TAU
            wob = 1 + 0.16 * math.sin(u * 3 + t * 40)
            out.append(self.at(t + long * math.cos(u) * wob, max(-edge, min(edge, side + wide * math.sin(u) * wob))))
        return out

    def fin(self, t: float, side: int, long: float, wide: float, back: float) -> list[Point]:
        """A fin that begins at the edge of the body and points backwards."""
        x, y = self.at(t, side * 0.8)
        a = self.pts[int(t * self.n)][2] + math.pi + side * -back
        n = a - side * math.pi / 2
        return [(x, y), (x + math.cos(a) * long * 0.55 + math.cos(n) * wide * -0.55, y + math.sin(a) * long * 0.55 + math.sin(n) * wide * -0.55), (x + math.cos(a) * long, y + math.sin(a) * long),
                (x + math.cos(a) * long * 0.75 + math.cos(n) * wide * 0.5, y + math.sin(a) * long * 0.75 + math.sin(n) * wide * 0.5), self.at(t + 0.07, side * 0.8)]

    def tail(self, much: float = 1.0) -> list[Point]:
        x, y, a = self.pts[-1]
        a += math.pi

        def p(d: float, s: float) -> Point:
            return x + math.cos(a) * d * much - math.sin(a) * s * much, y + math.sin(a) * d * much + math.cos(a) * s * much
        return [p(-0.03, -0.022), p(0.10, -0.085), p(0.235, -0.105), p(0.175, -0.045), p(0.13, 0.0), p(0.165, 0.055), p(0.215, 0.11), p(0.09, 0.08), p(-0.03, 0.022)]


def soft(pts: list[Point]) -> str:
    """A closed line through the middles of these points, as SVG, without corners."""
    mid = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(pts, [*pts[1:], pts[0]])]
    return f"M{mid[-1][0]:.3f} {mid[-1][1]:.3f}" + "".join(f"Q{p[0]:.3f} {p[1]:.3f} {m[0]:.3f} {m[1]:.3f}" for p, m in zip(pts, mid)) + "Z"


def koi(k: Ink, x: float, y: float, size: float, turn: float, bend: float, kind: str, glow: float = 0.0) -> None:
    ground, patches = KOI[kind]
    f, big = Fish(bend), 1.7 if kind == "butterfly" else 1.0
    with k.at(x + size * 0.05, y + size * 0.09, size, turn=turn):  # its shadow on the ground of the pond
        k.svg(soft(f.body(1.05))).fill(DEEP, 0.55)
    if glow:
        k.glow(x, y, size * 0.6, ground if ground not in (BLACK, WHITE) else ORANGE, glow, light=True)
    with k.at(x, y, size, turn=turn):
        veil = k.mix(ground, WHITE, 0.45) if ground != BLACK else k.mix(BLACK, WHITE, 0.4)
        for side in (-1, 1):
            k.svg(soft(f.fin(0.17, side, 0.17 * big, 0.085 * big, 0.95))).fill(veil, 0.8)
            k.svg(soft(f.fin(0.55, side, 0.10 * big, 0.05 * big, 0.6))).fill(veil, 0.7)
        k.svg(soft(f.tail(big))).fill(veil, 0.85)
        x0, y0, a = f.pts[-1]
        for d in (-0.35, -0.12, 0.15, 0.4):
            k.line(x0, y0, x0 - math.cos(a + d) * 0.16 * big, y0 - math.sin(a + d) * 0.16 * big).stroke(ground, 0.006, 0.6)
        k.svg(soft(f.body())).fill(ground)
        for t, long, side, wide, col in patches:
            k.svg(soft(f.patch(t, long, side, wide))).fill(col)
        for i in range(7):  # scales, where the light catches them
            t = 0.26 + i * 0.075
            for s in (-0.45, 0.0, 0.45):
                a0, b0 = f.at(t, s)
                k.oval(a0, b0, 0.013, 0.010).fill(WHITE, 0.16)
        k.poly(*(f.at(0.26 + i * 0.05, 0.05) for i in range(9)), close=False).round().stroke(veil, 0.013, 0.75)
        for s in (-0.72, 0.72):
            a0, b0 = f.at(0.055, s)
            k.dot(a0, b0, 0.011).fill(BLACK)
        for s in (-1, 1):
            a0, b0 = f.at(0.012, s * 0.8)
            k.line(a0, b0, a0 + 0.022, b0 + s * 0.022).stroke(veil, 0.006)


def pad(k: Ink, x: float, y: float, r: float, turn: float, lit: float = 0.5) -> None:
    """A lily pad: round, with a cut to its heart."""
    with k.at(x + r * 0.08, y + r * 0.14, r, turn=turn):
        k.c.move_to(0, 0)
        k.c.arc(0, 0, 1, 0.24, TAU - 0.10)
        k.c.close_path()
        k.fill(DEEP, 0.5)
    with k.at(x, y, r, turn=turn):
        k.c.move_to(0, 0)
        k.c.arc(0, 0, 1, 0.24, TAU - 0.10)
        k.c.close_path()
        k.shade(cairo.RadialGradient(-0.2, -0.3, 0.1, 0, 0, 1), [(0, k.mix(PAD, VEIN, 0.35)), (1, PAD2 if lit < 0.5 else PAD)])
        k.c.fill_preserve()
        k.stroke(RIM, 0.030, 0.75 if lit >= 0.5 else 0.35)
        for i in range(9):
            a = 0.55 + i * 0.63
            k.line(math.cos(a) * 0.08, math.sin(a) * 0.08, math.cos(a) * 0.86, math.sin(a) * 0.86).stroke(VEIN, 0.026, 0.6)


def lotus(k: Ink, x: float, y: float, r: float, turn: float = 0.0, col: str = PINK) -> None:
    k.glow(x, y, r * 2.6, col, 0.5, light=not k.other)
    for n, far, wide, mix in ((9, 1.0, 0.30, 0.0), (8, 0.74, 0.26, 0.3), (6, 0.46, 0.20, 0.6)):
        for i in range(n):
            a = turn + (i + mix) / n * TAU
            with k.at(x, y, r, turn=a):
                k.svg(f"M0 0Q{far * .45} {-wide} {far} 0Q{far * .45} {wide} 0 0Z")
                k.shade(cairo.LinearGradient(0, 0, far, 0), [(0, k.mix(col, WHITE, 0.75)), (1, k.mix(col, WHITE, mix * 0.5))])
                k.c.fill()
    k.dot(x, y, r * 0.17).fill(GOLD)


def ring(k: Ink, x: float, y: float, r: float, s: float, n: int = 3, a: float = 0.5) -> None:
    for i in range(n):
        k.oval(x, y, r * (1 + i * 0.55), r * (1 + i * 0.55) * 0.92).stroke(RIM, s * 0.0017, a * (1 - i / n))


def draw(k: Ink, w: int, h: int, seed: int = 0) -> None:
    roll, s, c = dice(808 + seed * 19), min(w, h), k.c
    k.shade(cairo.LinearGradient(0, 0, 0, h), [(0, SHALLOW), (0.4, WATER), (1, DEEP if not k.other else WATER)])
    c.paint()
    for _ in range(int(60 * w / h)):  # stones on the ground
        x, y, r = roll() * w, h * (0.25 + 0.75 * roll()), s * (0.01 + 0.035 * roll())
        k.oval(x, y, r * 1.3, r, roll() * 3).fill(DEEP, 0.22)
    _town(k, roll, w, h, s)
    for _ in range(int(80 * w / h)):  # the skin of the water
        x, y, far = roll() * w, h * roll(), s * (0.02 + 0.09 * roll())
        k.c.move_to(x - far, y)
        k.quad(x, y - s * 0.008, x + far, y).round().stroke(RIM, s * 0.0016, 0.10 + 0.14 * roll())
    fish = ((0.555, 0.545, 0.44, 2.75, 0.75, "kohaku"), (0.36, 0.66, 0.34, -0.55, -0.7, "ogon"), (0.745, 0.76, 0.33, 0.25, 0.6, "showa"), (0.46, 0.885, 0.25, 0.1, -0.5, "tancho"), (0.80, 0.43, 0.24, 1.9, -0.8, "asagi"),
            (0.29, 0.40, 0.21, 2.5, 0.6, "beni"), (0.655, 0.965, 0.20, -0.4, 0.5, "butterfly"), (0.135, 0.60, 0.19, -1.1, 0.7, "utsuri"), (0.93, 0.62, 0.20, -2.4, 0.5, "sanke"), (0.42, 0.30, 0.13, 0.5, 0.5, "bekko"), (0.69, 0.27, 0.12, 2.9, -0.6, "kohaku"))
    for x, y, size, turn, bend, kind in fish:
        if k.other and x < 0.33:
            continue  # they know better
        koi(k, w * x, h * y, s * size, turn, bend, kind, 0.0 if k.other else 0.30)
    for x, y, r in ((0.31, 0.30, 0.03), (0.61, 0.32, 0.022), (0.87, 0.80, 0.03), (0.50, 0.73, 0.02), (0.22, 0.80, 0.028)):
        ring(k, w * x, h * y, s * r, s)
    pads = ((0.02, 0.84, 0.115, 0.4), (0.105, 0.965, 0.10, 2.2), (0.115, 0.76, 0.058, 4.0), (0.205, 0.93, 0.066, 5.2), (0.0, 0.62, 0.05, 1.0), (0.985, 0.93, 0.125, 3.6), (0.895, 0.995, 0.085, 5.6), (0.90, 0.86, 0.05, 1.2), (0.975, 0.73, 0.06, 2.6),
            (0.965, 0.20, 0.07, 0.6), (0.90, 0.13, 0.045, 3.0), (0.035, 0.30, 0.055, 5.0), (0.565, 0.83, 0.040, 0.8), (0.615, 0.79, 0.026, 4.4), (0.40, 0.49, 0.030, 2.0))
    for i, (x, y, r, turn) in enumerate(pads):
        pad(k, w * x, h * y, s * r, turn, 0.8 if i % 3 else 0.3)
        for _ in range(2):
            a, d = roll() * TAU, s * r * 0.6 * roll()
            k.dot(w * x + math.cos(a) * d, h * y + math.sin(a) * d, s * 0.0035).fill(WHITE, 0.6)
    for x, y, r, col in ((0.055, 0.885, 0.050, PINK), (0.945, 0.875, 0.058, PINK), (0.175, 0.985, 0.034, WHITE), (0.955, 0.175, 0.030, PINK), (0.585, 0.815, 0.020, WHITE)):
        lotus(k, w * x, h * y, s * r, roll() * 2, col)
    for _ in range(int(20 * w / h)):  # petals from a tree nobody sees
        x, y, q = roll() * w, roll() * h, s * (0.004 + 0.004 * roll())
        k.oval(x, y, q * 1.5, q * 0.8, roll() * 3).fill(PINK, 0.85)
    if k.other:
        mist(k, w * 0.3, h * 0.18, w * 0.55, h * 0.16, "#ffffff", 0.75)
        mist(k, w * 0.85, h * 0.34, w * 0.4, h * 0.09, "#ffffff", 0.6)
        _heron(k, w * 0.215, h * 0.70, s)
    else:
        for _ in range(16):  # fireflies
            x, y = roll() * w, roll() * h
            k.glow(x, y, s * 0.018, GOLD, 0.8, light=True)
            k.dot(x, y, s * 0.0022).fill(WHITE)


def _town(k: Ink, roll, w: float, h: float, s: float) -> None:
    """Upside down: it stands above the upper edge of the picture, and we see it in the water."""
    x = -s * 0.02
    while x < w:
        wide, tall = s * (0.06 + roll() * 0.10), s * (0.10 + roll() * 0.24)
        k.box(x, 0, wide, tall).fill(TOWN if roll() < 0.5 else TOWN2, 0.9)
        if not k.other:
            for _ in range(int(tall / s * 40)):
                k.box(x + wide * (0.12 + 0.7 * roll()), tall * roll() * 0.92, s * 0.007, s * 0.005).fill(GOLD if roll() < 0.7 else TEAL, 0.4 + 0.4 * roll())
        x += wide * (0.8 + roll() * 0.5)
    cx, top = w * 0.52, h * 0.235  # a gate, on its head
    gate = k.mix(RED, WATER, 0.18 if not k.other else 0.35)
    for d in (-0.085, 0.085):
        k.poly((cx + s * d * 1.15, 0), (cx + s * d * 1.15 + s * 0.017, 0), (cx + s * d + s * 0.014, top), (cx + s * d, top)).fill(gate)
    k.box(cx - s * 0.105, top - s * 0.075, s * 0.22, s * 0.014).fill(gate)
    k.svg(f"M{cx - s * .155} {top + s * .020}Q{cx + s * .008} {top - s * .010} {cx + s * .17} {top + s * .020}L{cx + s * .155} {top - s * .012}Q{cx + s * .008} {top - s * .036} {cx - s * .14} {top - s * .012}Z").fill(gate)
    if k.other:
        return
    signs = ((0.075, 0.05, 0.030, 0.19, ORANGE), (0.175, 0.02, 0.024, 0.13, TEAL), (0.265, 0.06, 0.034, 0.12, PINK), (0.375, 0.0, 0.022, 0.17, BLUE), (0.665, 0.03, 0.030, 0.20, TEAL), (0.76, 0.02, 0.026, 0.12, ORANGE), (0.845, 0.05, 0.036, 0.15, PINK), (0.945, 0.0, 0.026, 0.20, GOLD))
    for x, y, wide, tall, col in signs:
        a, b, p, q = w * x, h * y, s * wide, s * tall
        k.glow(a + p / 2, b + q / 2, q * 1.2, col, 0.5, light=True)
        for i in range(24):  # waves cut it into slices
            f = i / 24
            off = math.sin(i * 1.3 + x * 60) * s * 0.004 * (0.4 + f)
            k.box(a + off, b + q * f, p, q / 24 * 0.72).fill(col, 0.95 - 0.25 * f)
            if i % 4 != 0:
                k.box(a + off + p * 0.28, b + q * f, p * 0.44, q / 24 * 0.72).fill(TOWN, 0.8)
        for i in range(34):  # and draws it out towards us
            f = i / 34
            y0 = b + q + h * 0.34 * f
            far = p * (0.6 + 1.5 * f) * (0.5 + roll())
            k.oval(a + p / 2 + math.sin(i * 1.7) * p * 0.45 * f, y0, far, s * 0.0024).fill(col, 0.50 * (1 - f) ** 1.3)


def _heron(k: Ink, x: float, y: float, s: float) -> None:
    grey, dark = "#8fa3ad", "#33464f"
    ring(k, x, y, s * 0.035, s, 3, 0.9)
    with k.at(x, y, s * 0.46):
        k.round()
        with k.at(0, 0, 1, -0.55):  # the water has one as well
            k.svg("M-.30 -.50C-.22 -.70 0 -.74 .12 -.64C.10 -.50 -.10 -.40 -.30 -.50Z").fill(grey, 0.28)
        k.line(0.0, 0.0, -0.005, -0.44).stroke(dark, 0.013)
        k.line(0.045, 0.0, 0.06, -0.22).line(0.06, -0.22, 0.02, -0.42).stroke(dark, 0.013)
        k.svg("M-.34 -.40C-.28 -.60 -.08 -.72 .08 -.66C.16 -.60 .12 -.46 .02 -.42C-.10 -.38 -.20 -.38 -.34 -.40Z").fill(grey)
        k.svg("M-.40 -.36C-.30 -.52 -.14 -.60 0 -.56C-.02 -.46 -.18 -.38 -.40 -.36Z").fill(dark)
        k.svg("M.02 -.62C.16 -.64 .19 -.74 .12 -.84C.06 -.92 .08 -1.02 .17 -1.05L.20 -1.0C.13 -.98 .13 -.92 .18 -.85C.27 -.72 .20 -.55 .06 -.50Z").fill("#f6fafb", keep=True)
        k.stroke(grey, 0.010)
        k.svg("M.15 -1.06C.20 -1.09 .27 -1.07 .29 -1.03L.50 -.985L.28 -.985C.22 -.96 .15 -.99 .15 -1.06Z").fill("#f6fafb", keep=True)
        k.stroke(grey, 0.010)
        k.svg("M.28 -1.035L.51 -.985L.27 -.985Z").fill("#f0a33c")
        k.svg("M.27 -1.05C.18 -1.10 .10 -1.08 -.02 -1.02C.08 -1.05 .16 -1.04 .24 -1.03Z").fill(dark)
        k.dot(0.235, -1.025, 0.012).fill("#10181c")
        for d in (0.0, 0.03):
            k.line(0.06 + d, -0.50, 0.04 + d, -0.34).stroke("#eef3f5", 0.010)
