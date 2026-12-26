"""The mountain is awake, and somebody in a silver suit has come to take its temperature. By day it sleeps: the lake in
the crater is turquoise, moss grows on the old flows, and the same person is having lunch."""

from __future__ import annotations

import math

import cairo

from .bits import bird, cloud, land, mist, ridge, stars
from .ink import TAU, Ink, dice

STYLE = ("caldera", "The mountain is awake")
HOME, LATE = "Volcanic", "Volcanic (Light)"
SKY, HAZE, HEAT, PLUME, PLUME2, FAR, CONE, CONE2, BLACK = "#0d0a0c", "#33160f", "#8a2c10", "#2c2220", "#4c332a", "#2a1a15", "#1a1210", "#33211a", "#080605"
LAVA, CORE, EMBER, WATER, SUIT, SUIT2, SULFUR = "#ff5a1f", "#ffd76a", "#a82c0c", "#160d0b", "#c9cfd2", "#7d878c", "#f2b63b"
OTHER = {"light": "day", SKY: "#a9d3dc", HAZE: "#d9e8e2", HEAT: "#f8ecd2", PLUME: "#ffffff", PLUME2: "#f0eee6", FAR: "#a8bdb8", CONE: "#7b6d5e", CONE2: "#9c8b77", BLACK: "#40352c", WATER: "#35aeb0", LAVA: "#7f9a4c", CORE: "#a9c069", EMBER: "#5d7a3c"}


def draw(k: Ink, w: int, h: int, seed: int = 0) -> None:
    roll, s, c = dice(1902 + seed * 23), min(w, h), k.c
    hz = h * 0.64
    k.shade(cairo.LinearGradient(0, 0, 0, hz), [(0, SKY), (0.5, HAZE), (1, HEAT)])
    c.paint()
    vx, vy = w * 0.60, h * 0.30  # the mouth of the mountain
    if not k.other:
        stars(k, roll, int(120 * w / h), w * 0.42, h * 0.4, s, CORE)
        k.glow(vx, vy, s * 0.75, LAVA, 0.55, light=True)
    _plume(k, roll, vx, vy, s, w)
    land(k, ridge(roll, 0, w, h * 0.57, h * 0.56, s * 0.10), h).fill(FAR)
    mist(k, w * 0.2, hz, w * 0.45, s * 0.07, HEAT, 0.7)
    _mountain(k, roll, vx, vy, w, h, s, hz)
    _lake(k, roll, w, h, s, hz, vx)
    _columns(k, roll, w, h, s)
    _ledge(k, roll, w, h, s)
    if k.other:
        for _ in range(7):
            bird(k, w * (0.12 + roll() * 0.3), h * (0.14 + roll() * 0.2), s * (0.008 + roll() * 0.008), BLACK)
    else:
        for _ in range(int(260 * w / h)):  # what the mountain throws up comes down as sparks
            a, d = roll() * TAU, 0.25 + 0.75 * roll()
            x, y = vx + math.cos(a) * s * 0.95 * d * 1.5, vy + s * 0.18 + math.sin(a) * s * 0.62 * d
            k.dot(x, y, s * (0.0008 + 0.0026 * roll() ** 3)).fill(CORE if roll() < 0.4 else LAVA, 0.35 + 0.65 * roll())


def _plume(k: Ink, roll, x: float, y: float, s: float, w: float) -> None:
    if k.other:  # only breath
        for i in range(9):
            cloud(k, roll, x + s * (0.02 + i * 0.045), y - s * (0.015 + i * 0.022), s * (0.03 + i * 0.012), PLUME, 0.75 - i * 0.055)
        for i in range(4):
            cloud(k, roll, w * (0.1 + i * 0.26), s * (0.12 + roll() * 0.12), s * (0.10 + roll() * 0.1), PLUME, 0.8)
        return
    puffs = []
    for i in range(120):
        q = i / 119
        far = s * (0.03 + 0.30 * q ** 1.5)
        puffs.append((x + (roll() - 0.45) * far * 2.0 + s * 0.16 * q * q, y - s * 0.34 * q + (roll() - 0.5) * s * 0.03, s * (0.022 + 0.085 * q) * (0.7 + roll() * 0.6), q))
    for a, b, r, q in puffs:
        k.dot(a, b, r).fill(BLACK, 0.25)
        k.dot(a - r * 0.05, b - r * 0.05, r * 0.96)
        g = [(0, k.mix(PLUME2, LAVA, 0.75 * (1 - q) ** 2)), (0.6, k.mix(PLUME, LAVA, 0.35 * (1 - q) ** 2)), (1, PLUME)]
        k.shade(cairo.RadialGradient(a - r * 0.1, b + r * 0.45, r * 0.05, a, b, r), g)
        k.c.fill()
    for x0, y0, x1, y1, deep in ((0.02, -0.12, 0.20, -0.02, 5), (0.06, -0.24, -0.12, -0.10, 5), (0.20, -0.29, 0.38, -0.12, 6), (0.02, -0.10, -0.16, 0.05, 5)):
        pts = _bolt(roll, (x + s * x0, y + s * y0), (x + s * x1, y + s * y1), s * 0.05, deep)
        mid = pts[len(pts) // 3]
        side = _bolt(roll, mid, (mid[0] + (x1 - x0) * s * 0.5 + s * 0.04, mid[1] + s * 0.10), s * 0.03, 4)
        for line, f in ((pts, 1.0), (side, 0.55)):
            for wide, a, col in ((0.014, 0.14, "#bcd0ff"), (0.006, 0.35, "#bcd0ff"), (0.0021, 1, "#f6f8ff")):
                k.poly(*line, close=False).stroke(col, s * wide * f, a)


def _bolt(roll, a, b, amp: float, deep: int) -> list[tuple[float, float]]:
    pts = [a, b]
    for _ in range(deep):
        out = []
        for p, q in zip(pts, pts[1:]):
            out += [p, ((p[0] + q[0]) / 2 + (roll() - 0.5) * amp, (p[1] + q[1]) / 2 + (roll() - 0.5) * amp)]
        pts, amp = [*out, pts[-1]], amp * 0.55
    return pts


def _mountain(k: Ink, roll, x: float, y: float, w: float, h: float, s: float, hz: float) -> None:
    left, right = [], []
    for i in range(41):
        q = i / 40
        far = s * (0.055 + 0.12 * q + 0.62 * q ** 2.1)
        left.append((x - far * 1.06 + (roll() - 0.5) * s * 0.012, y + (hz - y + s * 0.02) * q))
        right.append((x + far + (roll() - 0.5) * s * 0.012, y + s * 0.012 + (hz - y + s * 0.008) * q))
    k.poly((x, y + s * 0.02), *left[0:1], *left, *reversed(right)).fill(CONE)
    k.poly((x + s * 0.01, y + s * 0.03), *right, (x + s * 0.18, hz + s * 0.02), (x + s * 0.09, y + s * 0.16), (x + s * 0.05, y + s * 0.09)).fill(BLACK, 0.42)
    for i in range(60):  # gullies
        q, side = 0.12 + roll() * 0.8, -1 if i % 3 else 1
        far = s * (0.055 + 0.12 * q + 0.62 * q ** 2.1) * roll() * 0.92 * side
        a, b, d = x + far, y + (hz - y) * q, s * (0.03 + roll() * 0.06)
        slope = 0.35 + 1.1 * q
        k.poly((a, b), (a + side * d * slope * 0.9, b + d), (a + side * d * slope * 0.9 - side * s * 0.010, b + d)).fill(CONE2 if side < 0 else BLACK, 0.5)
    # the crater's edge, then what runs over it
    k.oval(x, y + s * 0.010, s * 0.058, s * 0.013).fill(BLACK)
    k.oval(x, y + s * 0.011, s * 0.050, s * 0.009).fill(WATER if k.other else CORE)
    if not k.other:
        for i in range(26):  # a fountain
            a = -math.pi / 2 + (roll() - 0.5) * 1.25
            d = s * (0.05 + 0.15 * roll())
            x1, y1 = x + math.cos(a) * d, y + math.sin(a) * d
            k.c.move_to(x + (roll() - 0.5) * s * 0.05, y + s * 0.01)
            k.quad(x + math.cos(a) * d * 0.4, y - d * 0.9, x1, y1 + d * 0.15).round().stroke(CORE if i % 3 else LAVA, s * (0.0018 + 0.003 * roll()), 0.9)
        k.glow(x, y, s * 0.14, CORE, 0.8, light=True)
    for a0, a1, long, wide in ((-0.030, -0.42, 1.0, 1.0), (-0.012, -0.10, 1.0, 1.25), (0.020, 0.16, 0.86, 0.9), (0.036, 0.36, 0.72, 0.7), (-0.022, -0.24, 0.62, 0.7)):
        pts, n = [], 26
        for i in range(n + 1):
            q = i / n * long
            spread = a0 + (a1 - a0) * q ** 1.7
            pts.append((x + s * spread + math.sin(q * 16 + a1 * 40) * s * 0.010 * (0.3 + q) + (roll() - 0.5) * s * 0.006, y + s * 0.012 + (hz - y) * q))
        for col, r, a in (((EMBER, 4.4, 0.5), (LAVA, 2.4, 1), (CORE, 0.9, 1)) if not k.other else ((EMBER, 3.6, 0.8), (LAVA, 2.2, 0.9))):
            for i in range(n):
                k.round()
                k.line(*pts[i], *pts[i + 1]).stroke(col, s * 0.0035 * r * wide * (0.5 + 1.3 * i / n), a)


def _lake(k: Ink, roll, w: float, h: float, s: float, hz: float, x: float) -> None:
    k.shade(cairo.LinearGradient(0, hz, 0, h), [(0, k.mix(WATER, HEAT, 0.35)), (0.3, WATER), (1, WATER if k.other else BLACK)])
    k.c.rectangle(0, hz, w, h - hz)
    k.c.fill()
    for i in range(130):
        q = (i / 130) ** 1.3
        y = hz + (h * 0.95 - hz) * q
        spot = x + s * ((-0.42, -0.10, 0.10, 0.0)[i % 4]) * (1 - q * 0.3) + (roll() - 0.5) * s * (0.12 + 0.5 * q)
        far = s * (0.012 + 0.055 * q) * (0.4 + roll())
        k.oval(spot, y, far, s * (0.0009 + 0.0028 * q)).fill((LAVA, CORE, LAVA, EMBER)[(i // 4) % 4] if not k.other else ("#ffffff", "#8fdcd6", "#d6f4ef")[i % 3], (0.75 - 0.35 * q) if not k.other else 0.5)
    for i in range(16):  # plates of crust, or stepping stones
        q = 0.15 + 0.8 * roll()
        a, b, r = roll() * w, hz + (h - hz) * q * 0.8, s * (0.02 + 0.05 * q)
        k.poly(*((a + math.cos(j / 7 * TAU) * r * (0.7 + roll() * 0.5), b + math.sin(j / 7 * TAU) * r * 0.22 * (0.7 + roll() * 0.5)) for j in range(7)))
        k.fill(BLACK if not k.other else CONE, 0.95, keep=True)
        k.stroke(LAVA if not k.other else "#8fdcd6", s * 0.0018, 0.8)
    mist(k, w * 0.5, hz, w * 0.6, s * 0.03, HEAT, 0.55)


def _columns(k: Ink, roll, w: float, h: float, s: float) -> None:
    """Basalt at the right, like a broken organ."""
    q = s * 0.036
    for row in range(3):
        n = 9 - row
        for i in range(n):
            x = w + q * 0.6 - i * q * 1.0 - row * q * 0.5
            tall = s * (0.40 - 0.036 * i - 0.085 * row + (roll() - 0.5) * 0.07)
            if tall < s * 0.03:
                continue
            y = h - tall
            k.box(x - q / 2, y, q * 0.34, tall).fill(k.mix(CONE2, LAVA, 0.24 if not k.other else 0.0))
            k.box(x - q / 2 + q * 0.34, y, q * 0.38, tall).fill(CONE)
            k.box(x - q / 2 + q * 0.72, y, q * 0.28, tall).fill(BLACK)
            k.poly((x - q / 2, y), (x - q * 0.16, y + q * 0.17), (x + q * 0.22, y + q * 0.17), (x + q / 2, y), (x + q * 0.22, y - q * 0.17), (x - q * 0.16, y - q * 0.17)).fill(k.mix(CONE2, HEAT, 0.35))
            for _ in range(3):
                b = y + roll() * tall
                k.line(x - q / 2, b, x + q / 2, b + q * 0.05).stroke(BLACK, s * 0.0015, 0.6)


def _ledge(k: Ink, roll, w: float, h: float, s: float) -> None:
    pts = [(0, h * 0.80), (s * 0.12, h * 0.795), (s * 0.20, h * 0.815), (s * 0.42, h * 0.82), (s * 0.60, h * 0.832), (s * 0.70, h * 0.855), (s * 0.74, h * 0.895), (s * 0.86, h * 0.93), (s * 0.98, h * 0.985), (s * 1.02, h)]
    k.poly((0, h), *pts).fill(BLACK)
    k.poly(*pts, close=False).round().stroke(LAVA if not k.other else CORE, s * 0.004, 0.85)
    if k.other:
        for x0, r in ((0.05, 0.03), (0.17, 0.02), (0.55, 0.024), (0.66, 0.018)):
            k.oval(s * x0, h * 0.815, s * r * 1.6, s * r * 0.55).fill(LAVA)
    for _ in range(14):
        a, b = roll() * s * 0.8, h * (0.86 + roll() * 0.12)
        k.poly((a, b), (a + s * 0.03, b - s * 0.012), (a + s * 0.05, b + s * 0.004), (a + s * 0.02, b + s * 0.014)).fill(CONE, 0.55)
    _box(k, s * 0.17, h * 0.812, s)
    (_lunch if k.other else _measure)(k, s * 0.47, h * 0.822, s * 0.30)


def _box(k: Ink, x: float, y: float, s: float) -> None:
    """The instrument on its three legs, listening."""
    k.round()
    for d in (-0.045, 0.004, 0.05):
        k.line(x, y - s * 0.12, x + s * d, y + s * 0.004).stroke(SUIT2, s * 0.005)
    k.box(x - s * 0.042, y - s * 0.175, s * 0.084, s * 0.062, s * 0.008).fill(SULFUR)
    k.box(x - s * 0.034, y - s * 0.167, s * 0.050, s * 0.034, s * 0.004).fill("#14211f")
    pts = [(x - s * 0.032 + s * 0.046 * i / 12, y - s * 0.150 + math.sin(i * 2.1) * s * (0.004 + (0.009 if 4 < i < 9 and not k.other else 0))) for i in range(13)]
    k.poly(*pts, close=False).stroke("#7fe08a", s * 0.002)
    k.dot(x + s * 0.028, y - s * 0.156, s * 0.006).fill("#ff4438" if not k.other else "#7fe08a")
    k.dot(x + s * 0.028, y - s * 0.137, s * 0.004).fill("#14211f")
    k.line(x + s * 0.03, y - s * 0.175, x + s * 0.045, y - s * 0.225).stroke(SUIT2, s * 0.003)
    k.dot(x + s * 0.045, y - s * 0.225, s * 0.004).fill("#ff4438")


def _measure(k: Ink, x: float, y: float, u: float) -> None:
    """In the silver suit, with the long rod, leaning back a little."""
    with k.at(x, y, u):
        k.round()
        k.line(0.10, -0.50, 0.98, 0.02).stroke(SUIT2, 0.018)
        k.glow(0.98, 0.02, 0.16, LAVA, 0.9, light=True)
        k.dot(0.98, 0.02, 0.028).fill(CORE)
        for x0, x1, col in ((0.02, 0.10, SUIT2), (-0.07, -0.13, SUIT)):
            k.line(x0, -0.34, x1, -0.03).stroke(col, 0.115)
            k.oval(x1 + 0.03, -0.02, 0.085, 0.038).fill(BLACK)
            k.oval(x1 + 0.03, -0.03, 0.075, 0.03).fill(SUIT2)
        k.svg("M-.17 -.30C-.19 -.50 -.17 -.66 -.09 -.70L.08 -.70C.15 -.64 .14 -.45 .12 -.30Q-.02 -.25 -.17 -.30Z").fill(SUIT)
        k.svg("M.03 -.70L.08 -.70C.15 -.64 .14 -.45 .12 -.30L.05 -.28C.07 -.45 .08 -.6 .03 -.70Z").fill(LAVA, 0.55)
        k.line(-0.16, -0.44, 0.12, -0.43).stroke(SUIT2, 0.022)
        k.box(-0.27, -0.66, 0.12, 0.28, 0.04).fill(SUIT2)  # air
        k.line(0.05, -0.62, 0.15, -0.46).stroke(SUIT, 0.085)
        k.line(0.15, -0.46, 0.26, -0.42).stroke(SUIT, 0.075)
        k.dot(0.27, -0.41, 0.042).fill(BLACK)
        k.svg("M-.15 -.72C-.17 -.92 -.08 -1.0 .02 -1.0C.12 -1.0 .17 -.90 .15 -.74Q0 -.66 -.15 -.72Z").fill(SUIT)
        k.svg("M-.01 -.92C.06 -.95 .13 -.92 .14 -.85L.14 -.78C.08 -.75 .02 -.76 -.02 -.79Z").fill("#e0902a")
        k.svg("M.03 -.91L.09 -.92L.05 -.79L.01 -.80Z").fill(CORE, 0.8)


def _lunch(k: Ink, x: float, y: float, u: float) -> None:
    """The helmet is off. There is a thermos, and a sandwich."""
    with k.at(x, y, u):
        k.round()
        k.svg("M-.52 .01L.62 .01L.54 -.02L-.46 -.02Z").fill("#c8443a")
        for i in range(6):
            k.poly((-0.44 + i * 0.17, 0.01), (-0.36 + i * 0.17, 0.01), (-0.34 + i * 0.16, -0.02), (-0.41 + i * 0.16, -0.02)).fill("#ffffff", 0.8)
        k.line(-0.10, -0.10, 0.22, -0.20).stroke(SUIT2, 0.12)
        k.line(0.22, -0.20, 0.36, -0.03).stroke(SUIT2, 0.10)
        k.line(-0.10, -0.08, 0.14, -0.24).stroke(SUIT, 0.12)
        k.line(0.14, -0.24, 0.24, -0.03).stroke(SUIT, 0.10)
        k.oval(0.29, -0.03, 0.08, 0.034).fill(SUIT2)
        k.svg("M-.24 -.03C-.27 -.25 -.24 -.42 -.16 -.46L-.03 -.46C.04 -.38 .03 -.18 .02 -.04Q-.10 0 -.24 -.03Z").fill(SUIT)
        k.line(-0.05, -0.39, 0.09, -0.32).stroke(SUIT, 0.075)
        k.line(0.09, -0.32, 0.07, -0.44).stroke(SUIT, 0.065)
        k.dot(-0.07, -0.57, 0.105).fill("#c98d62")
        k.svg("M-.19 -.54C-.21 -.70 -.10 -.74 -.02 -.70C.03 -.68 .05 -.64 .04 -.61Q-.06 -.63 -.10 -.57L-.12 -.46Q-.18 -.48 -.19 -.54Z").fill("#3a2418")
        k.svg("M.04 -.50L.14 -.52L.13 -.45L.05 -.44Z").fill("#e6c98f")
        k.line(0.05, -0.475, 0.135, -0.485).stroke("#7ea04a", 0.014)
        k.svg("M-.50 -.02C-.52 -.18 -.44 -.24 -.36 -.24C-.27 -.24 -.22 -.16 -.24 -.04Q-.37 .02 -.50 -.02Z").fill(SUIT2)
        k.svg("M-.38 -.18C-.31 -.20 -.26 -.17 -.25 -.12L-.25 -.07C-.30 -.05 -.36 -.06 -.39 -.08Z").fill("#e0902a")
        k.box(0.46, -0.19, 0.075, 0.18, 0.015).fill("#2f7d8c")
        k.box(0.468, -0.235, 0.058, 0.05, 0.012).fill(SULFUR)
