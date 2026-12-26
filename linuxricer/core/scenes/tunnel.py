"""The glass tunnel under the reef. At night the guard admires the whale shark, the penguins admire the guard, and the octopus has the
keys. In the light half the doors are open, a diver is feeding, and one of the visitors has not paid the full price."""

from __future__ import annotations

import math

import cairo

from .bits import branches, land, ridge, wave, words
from .ink import Ink, dice

STYLE = ("tunnel", "The glass tunnel")
HOME, LATE = "Sea Aquarium", "Sea Aquarium (Light)"
SURF, SEA, DEEP, FAR, MID, NEAR, FLOOR, SAND, SAND2, RIB, RIB2, WALK, WALK2, HAUL, HAUL2, BELLY = (
    "#2a93c4", "#0e5f90", "#06263d", "#0c4c73", "#0a3a58", "#0a2a40", "#0b3048", "#2c6378", "#184459", "#05131f", "#3f86a8", "#081c2b", "#123a52", "#1b4d70", "#123650", "#8fc4d8")
INK, WHITE, CORAL, ORANGE, YELLOW, VIOLET, PINK, GREEN, GREEN2, AQUA, GREY = (
    "#0b2536", "#f4fbff", "#ff6f61", "#ff9a3d", "#ffd35c", "#9a7bea", "#ff9ec4", "#58b978", "#2f8a5c", "#4fd0e0", "#8fa9ba")
OTHER = {"light": "day", SURF: "#d2f8ff", SEA: "#54c3ec", DEEP: "#1a86c6", FAR: "#3aa5d6", MID: "#2a86b4", NEAR: "#3f6d8c", FLOOR: "#e6cf9c", SAND: "#f7e6bd", SAND2: "#d9bd86", RIB: "#e9f3f9", RIB2: "#ffffff", WALK: "#7fa9c4", WALK2: "#c3dcea",
         HAUL: "#3d6f98", HAUL2: "#2c567a", BELLY: "#eef8fc"}
REEF = (CORAL, VIOLET, ORANGE, PINK, YELLOW, AQUA)


def draw(k: Ink, w: int, h: int, seed: int = 0) -> None:
    roll, s, c = dice(610 + seed * 7), min(w, h), k.c
    m, eye = w * 0.5, h * 0.62
    k.round()
    k.shade(cairo.LinearGradient(0, 0, 0, h), [(0, SURF), (0.30, SEA), (0.72, DEEP), (1, DEEP)])
    c.paint()
    k.glow(w * 0.44, -h * 0.06, h * 0.75, SURF, 0.75 if not k.other else 0.55, light=not k.other)
    for i in range(7):  # the surface, from below
        y = h * (0.006 + 0.016 * i)
        k.poly(*wave(0, w, y, s * 0.006, s * (0.16 + 0.05 * i), i * 1.7), close=False).stroke("#ffffff", s * 0.004 * (1 - i / 9), 0.42 - i * 0.05)
    with k.adding():
        for i in range(9):  # light, in columns
            x, lean, wide = w * (0.02 + 0.115 * i + 0.03 * roll()), (i / 8 - 0.42) * w * 0.40, s * (0.02 + 0.05 * roll())
            k.shade(cairo.LinearGradient(0, 0, 0, h * 0.70), [(0, SURF if not k.other else "#ffffff", 0.34), (1, SURF, 0)])
            k.poly((x - wide, 0), (x + wide, 0), (x + lean + wide * 2.6, h * 0.70), (x + lean - wide * 2.6, h * 0.70))
            c.fill()
    _school(k, roll, w * 0.775, h * 0.235, s * 0.21, 230)
    _manta(k, w * 0.088, h * 0.190, s * 0.0024, -0.34)
    _shark(k, roll, w * 0.468, h * 0.212, s * 0.0043, -0.05)
    # the reef: far, middle
    k.shade(cairo.LinearGradient(0, eye, 0, h), [(0, FAR), (0.35, FLOOR), (1, SAND2)])
    c.rectangle(0, eye + h * 0.012, w, h)
    c.fill()
    for a, b, amp, col in ((0.470, 0.625, 0.10, FAR), (0.575, 0.665, 0.09, MID)):
        for d in (0, 1):
            line = ridge(roll, 0, w * 0.47, h * a, h * b, h * amp)
            if d:
                line = [(w - x, y) for x, y in line][::-1]
            land(k, line, h * 0.72).fill(col)
            for i in range(9):
                x, y = line[int(roll() * (len(line) - 1))]
                _coral(k, roll, x, y + s * 0.012, s * (0.030 + 0.030 * roll()), int(roll() * 4), col, col)
    _turtle(k, w * 0.655, h * 0.455, s * 0.00125, 0.18)
    if k.other:
        _diver(k, roll, m + s * 0.660, h * 0.470, s * 0.0019)
    else:
        for x, y, z, col in ((0.055, 0.47, 1.0, PINK), (0.150, 0.55, 0.62, AQUA), (0.215, 0.40, 0.50, VIOLET), (0.945, 0.46, 0.85, VIOLET), (0.870, 0.57, 0.55, PINK), (0.835, 0.43, 0.38, AQUA)):
            _jelly(k, w * x, h * y, s * 0.0017 * z, col)
    _near(k, roll, w, h, s, m)
    _tunnel(k, roll, w, h, s, m, eye)
    if k.other:
        _day(k, w, h, s, m, eye)
    else:
        _night(k, w, h, s, m, eye)
    for _ in range(46):  # bubbles, from both reefs
        side, q = roll(), roll()
        x = w * (0.03 + 0.20 * side) if roll() < 0.5 else w * (0.97 - 0.20 * side)
        r = s * (0.0016 + 0.0050 * roll() ** 2)
        k.dot(x, h * (0.80 - 0.74 * q), r).stroke(WHITE, s * 0.0011, 0.55)
        k.dot(x - r * 0.35, h * (0.80 - 0.74 * q) - r * 0.35, r * 0.22).fill(WHITE, 0.7)
    k.shade(cairo.RadialGradient(m, h * 0.42, h * 0.45, m, h * 0.42, max(w, h) * 0.66), [(0, DEEP, 0), (1, INK, 0.60 if not k.other else 0.10)])
    c.paint()


# ------------------------------------------------------------------ who lives here
def _shark(k: Ink, roll, x: float, y: float, z: float, turn: float) -> None:
    """The largest fish there is. It eats what you cannot see."""
    body = "M-100 1C-99 -15 -72 -24 -36 -25C10 -27 52 -16 88 -4C98 -14 108 -31 121 -39C117 -20 113 -6 106 2C112 10 116 20 114 29C104 21 97 13 90 8C52 20 10 25 -36 25C-72 24 -99 16 -100 1Z"
    with k.at(x, y, z, turn=turn):
        k.svg("M-34 -22C-20 -34 -10 -40 0 -42C-2 -34 0 -28 6 -22Z").fill(HAUL2)
        k.svg("M24 -20C34 -34 44 -41 54 -42C51 -31 53 -22 60 -13Z").fill(HAUL2)
        k.svg("M66 9C70 17 76 21 82 22C80 16 81 11 84 7Z").fill(HAUL2)
        k.svg(body)
        with k.inside():
            k.shade(cairo.LinearGradient(0, -27, 0, 27), [(0, HAUL2), (0.45, HAUL), (1, HAUL)])
            k.c.paint()
            k.svg("M-100 8C-60 14 -20 15 30 9C56 5.500 76 3.500 94 4C70 22 20 32 -20 32L-100 30Z").fill(BELLY)
            for q in (-14, -5, 4):  # the ridges along its back
                k.svg(f"M-66 {q}C-20 {q - 3} 30 {q * .7:.1f} 92 {q * .15:.1f}").stroke(HAUL2, 1.2, 0.7)
            for i in range(27):  # and its own sky on it
                for j in range(5):
                    px = -92 + i * 7.0 + (j % 2) * 3.2
                    top = -23.5 * (1 - max(0.0, (px + 20) / 125) ** 1.6 * 0.86) * (1 if px > -60 else 0.72)
                    py = top + (j + 0.45) * (9 - top) / 5
                    k.dot(px, py + 0.8 * math.sin(i * 2.1), (1.15 + 0.55 * roll()) * (1 if px < 40 else 0.72)).fill(WHITE, 0.62)
            for i in range(5):
                k.svg(f"M{-57 + i * 4.4} -9C{-53.5 + i * 4.4} -2 {-54 + i * 4.4} 5 {-57 + i * 4.4} 10").stroke(INK, 1, 0.55)
            k.svg("M-100 0C-97 5 -88 7.500 -78 7").stroke(INK, 1.9, 0.75)
        k.dot(-82, 1.5, 2.1).fill(INK)
        k.dot(-82.600, 0.800, 0.7).fill(WHITE)
        k.svg("M-42 13C-36 34 -20 54 2 62C2 45 -4 29 -14 17Z").fill(HAUL)
        k.svg("M-42 13C-36 34 -20 54 2 62").stroke(BELLY, 1.1, 0.5)
        for i in range(7):
            k.dot(-32 + i * 4.4, 22 + i * 5.2, 1.0).fill(WHITE, 0.5)
        for a, b, q in ((-20, 38, 1), (6, 34, 0.8), (-46, 40, 0.7), (24, 44, 0.9)):  # people who travel with it for the food
            _fish(k, a, b, 9 * q, 0, YELLOW)


def _fish(k: Ink, x: float, y: float, r: float, turn: float, col: str, a: float = 1.0) -> None:
    with k.at(x, y, r, turn=turn):
        k.svg("M-.5 0Q-.1 -.34 .32 -.05L.6 -.24L.6 .24L.32 .05Q-.1 .34 -.5 0Z").fill(col, a)


def _school(k: Ink, roll, x: float, y: float, r: float, n: int) -> None:
    """A thousand of them and nobody leads."""
    for i in range(n):
        a, q = roll() * math.tau, 0.42 + 0.58 * roll() ** 0.6
        px, py = x + math.cos(a) * r * q * 1.25, y + math.sin(a) * r * q * 0.72 + math.cos(a) * r * 0.12
        lit = 0.5 - 0.5 * math.sin(a)
        _fish(k, px, py, r * (0.052 + 0.05 * roll()), math.atan2(math.cos(a) * 0.72, -math.sin(a) * 1.25) + math.pi + (roll() - 0.5) * 0.4, k.mix(BELLY, SEA, 0.10 + 0.55 * (1 - lit)), 0.95)


def _manta(k: Ink, x: float, y: float, z: float, turn: float) -> None:
    with k.at(x, y, z, turn=turn):
        k.svg("M1 24Q4 44 -3 66").stroke(HAUL2, 1.8)
        k.svg("M-8 -22Q-14 -34 -9 -38Q-4 -32 -3 -24ZM8 -22Q14 -34 9 -38Q4 -32 3 -24Z").fill(HAUL2)
        k.svg("M0 -26C9 -26 14 -20 18 -13C34 -11 52 -2 66 14C68 18 66 20 62 18C46 8 30 10 18 18C10 24 4 26 0 26C-4 26 -10 24 -18 18C-30 10 -46 8 -62 18C-66 20 -68 18 -66 14C-52 -2 -34 -11 -18 -13C-14 -20 -9 -26 0 -26Z").fill(HAUL2)
        k.svg("M0 -20C8 -20 12 -14 16 -8C30 -6 44 0 54 9C40 3 26 6 16 13C10 18 4 20 0 20C-4 20 -10 18 -16 13C-26 6 -40 3 -54 9C-44 0 -30 -6 -16 -8C-12 -14 -8 -20 0 -20Z").fill(BELLY, 0.85)
        for i in range(4):
            for d in (-1, 1):
                k.line(d * (5 + i * 0.6), -6 + i * 3.4, d * (11 + i * 0.4), -7.5 + i * 3.4).stroke(HAUL, 1.1, 0.8)
        k.svg("M-6 -16Q0 -12 6 -16").stroke(INK, 1.5, 0.8)
        for a, b, r in ((-8, 12, 1.6), (6, 14, 1.2), (12, 7, 1.8), (-15, 5, 1.1)):
            k.dot(a, b, r).fill(HAUL, 0.8)


def _turtle(k: Ink, x: float, y: float, z: float, turn: float) -> None:
    with k.at(x, y, z, turn=turn):
        skin = k.mix(GREEN, SEA, 0.25 if not k.other else 0.05)
        shell = k.mix(GREEN2, DEEP, 0.30 if not k.other else 0.0)
        k.svg("M-24 8C-40 28 -58 44 -84 48C-76 28 -58 6 -36 -6ZM30 14C40 24 52 30 64 28C60 18 50 8 38 4Z").fill(skin)
        k.svg("M-22 -12C-32 -34 -48 -50 -70 -58C-68 -38 -56 -16 -38 -4Z").fill(k.mix(skin, INK, 0.25))
        k.svg("M-38 -10C-52 -20 -72 -18 -76 -4C-74 8 -56 10 -38 6Z").fill(skin)
        k.dot(-64, -7, 2.8).fill(INK)
        k.svg("M-76 -1Q-70 2 -64 1").stroke(INK, 1.5)
        k.svg("M-44 2C-38 -24 -10 -34 14 -28C36 -22 50 -6 54 8C34 20 -20 24 -44 2Z").fill(shell)
        k.svg("M-44 2C-20 24 34 20 54 8C40 24 -24 32 -44 2Z").fill(SAND)
        k.svg("M-24 -20L-12 -8L-20 8M-12 -8L10 -8L22 -23M10 -8L20 8M30 -18L24 -2L46 0").stroke(k.mix(YELLOW, GREEN2, 0.4), 2.2, 0.85)


def _jelly(k: Ink, x: float, y: float, z: float, col: str) -> None:
    k.glow(x, y - 4 * z, z * 110, col, 0.42, light=True)
    with k.at(x, y, z):
        for i in range(9):
            a = -28 + i * 7
            k.svg(f"M{a} 10C{a - 10} 34 {a + 10} 56 {a - 2} {84 + 26 * math.sin(i * 1.9):.1f}").stroke(col, 1.5 if i % 2 else 3.6, 0.60 if i % 2 else 0.42)
        k.svg("M-38 12C-42 -26 -20 -42 0 -42C20 -42 42 -26 38 12Q30 20 24 12Q16 20 9 12Q0 20 -9 12Q-16 20 -24 12Q-30 20 -38 12Z")
        k.shade(cairo.RadialGradient(0, -8, 4, 0, -6, 46), [(0, WHITE, 0.75), (0.5, col, 0.70), (1, col, 0.45)])
        k.c.fill_preserve()
        k.stroke(WHITE, 1.4, 0.7)
        for d in (-1, 1):
            k.svg(f"M{d * 4} -4C{d * 20} -12 {d * 20} -28 {d * 4} -26").stroke(WHITE, 2.2, 0.6)


def _coral(k: Ink, roll, x: float, y: float, r: float, kind: int, col: str, dark: str) -> None:
    """Branch, brain, fan or pipes. ``dark`` is what the shade is made of."""
    if kind == 0:
        for x0, y0, x1, y1, wide in branches(roll, x, y, r * 1.05, -math.pi / 2, r * 0.30, 5):
            k.line(x0, y0, x1, y1).stroke(col, max(wide, r * 0.10))
    elif kind == 1:
        k.svg(f"M{x - r} {y}C{x - r} {y - r * 1.15} {x + r} {y - r * 1.15} {x + r} {y}Z").fill(col)
        if col != dark:
            for i in range(4):
                q = 1 - i * 0.24
                k.poly(*[(x + math.cos(a) * r * q * 0.90 + math.sin(a * 9 + i) * r * 0.05, y - r * 0.05 + math.sin(a) * r * q * 0.76) for a in (math.pi + math.pi * j / 26 for j in range(27))], close=False).stroke(k.mix(col, INK, 0.34), r * 0.055)
    elif kind == 2:
        for a in range(-4, 5):
            t = -math.pi / 2 + a * 0.23
            k.svg(f"M{x} {y}Q{x + math.cos(t) * r * .5:.2f} {y + math.sin(t) * r * .9:.2f} {x + math.cos(t) * r * 1.35:.2f} {y + math.sin(t) * r * 1.35:.2f}").stroke(col, r * 0.085)
        for q in (0.55, 0.85, 1.12):
            k.c.new_sub_path()
            k.c.arc(x, y, r * q, -math.pi / 2 - 0.9, -math.pi / 2 + 0.9)
            k.stroke(col, r * 0.05)
    else:
        for i, tall in enumerate((0.8, 1.35, 1.0, 0.6)):
            px, wide = x + (i - 1.5) * r * 0.42, r * 0.36
            k.line(px, y, px, y - r * tall).stroke(col, wide)
            if col != dark:
                k.oval(px, y - r * tall - wide * 0.18, wide * 0.36, wide * 0.20).fill(k.mix(col, INK, 0.6))
                k.line(px - wide * 0.24, y - r * 0.1, px - wide * 0.24, y - r * tall * 0.9).stroke("#ffffff", wide * 0.10, 0.35)


def _near(k: Ink, roll, w: float, h: float, s: float, m: float) -> None:
    """The reef on both sides of the glass."""
    dim = 0.0 if k.other else 0.30
    for d in (0, 1):
        line = ridge(roll, -w * 0.01, w * 0.40, h * 0.700, h * 0.870, h * 0.06)
        if d:
            line = [(w - x, y) for x, y in line][::-1]
        spots = sorted(((line[int((i + 0.2 + 0.6 * roll()) / 17 * (len(line) - 1))], roll()) for i in range(17)), key=lambda q: q[0][1])
        for i, ((x, y), q) in enumerate(spots):  # behind the rock
            col = k.mix(REEF[(i * 5 + d * 2) % 6], DEEP, dim + 0.10)
            _coral(k, roll, x, y + s * 0.016, s * (0.042 + 0.045 * q), (i + d) % 4, col, NEAR)
        for i in range(5):  # weed, all of it in the same current
            x = (0.015 + 0.036 * i) * w if not d else w - (0.02 + 0.036 * i) * w
            tall, y0 = h * (0.20 + 0.12 * roll()), h * 0.82
            pts = [(x + math.sin(q * 5 + i) * s * 0.018 * q + s * 0.03 * q, y0 - tall * q) for q in (j / 16 for j in range(17))]
            leaf = k.mix(GREEN2 if i % 2 else GREEN, DEEP, dim + 0.1)
            k.poly(*pts, close=False).stroke(leaf, s * 0.006)
            for j in range(2, 17):
                a = (1 if j % 2 else -1) * 0.7 - math.pi / 2
                k.oval(pts[j][0] + math.cos(a) * s * 0.012, pts[j][1] + math.sin(a) * s * 0.012, s * 0.015, s * 0.0045, a).fill(leaf)
        land(k, line, h * 1.02)
        k.shade(cairo.LinearGradient(0, h * 0.70, 0, h), [(0, k.mix(NEAR, SAND, 0.18)), (0.6, NEAR), (1, SAND2)])
        k.c.fill()
        for i in range(12):  # in front of it
            q = (i + roll() * 0.8) / 12
            x, y = line[int(q * (len(line) - 1))]
            y += h * (0.035 + 0.13 * roll())
            col = k.mix(REEF[(i * 5 + 3 + d) % 6], DEEP, dim)
            _coral(k, roll, x, y, s * (0.030 + 0.030 * roll()), (i * 3 + d) % 4, col, NEAR)
        ax, ay = (w * 0.135, h * 0.830) if not d else (w * 0.880, h * 0.850)  # an anemone, and who lives in it
        for layer in range(2):
            for i in range(19):
                t = -math.pi / 2 + (i - 9) * 0.135 + 0.06 * layer
                far = s * (0.075 - 0.012 * layer) * (1 - 0.028 * abs(i - 9))
                ex, ey = ax + math.cos(t) * far, ay + math.sin(t) * far
                k.svg(f"M{ax + (i - 9) * s * .0026:.2f} {ay}Q{ax + math.cos(t) * far * .5:.2f} {ay + math.sin(t) * far * .8:.2f} {ex:.2f} {ey:.2f}").stroke(k.mix((VIOLET, PINK)[layer], DEEP, dim * 0.6), s * 0.0062)
                k.dot(ex, ey, s * 0.0046).fill(k.mix("#ffffff", (PINK, YELLOW)[layer], 0.4))
            if not layer:
                _clown(k, ax - s * 0.030, ay - s * 0.080, s * 0.030, 1)
                _clown(k, ax + s * 0.050, ay - s * 0.060, s * 0.022, -1)


def _clown(k: Ink, x: float, y: float, r: float, d: int) -> None:
    with k.at(x, y, r * d, r):
        k.svg("M.72 0L1.15 -.36Q1.25 0 1.15 .36Z").fill(ORANGE)
        k.svg("M-.3 -.5Q.1 -.86 .5 -.4ZM-.2 .5Q.1 .8 .4 .42Z").fill(ORANGE)
        k.svg("M-1 0C-.8 -.46 -.3 -.62 .1 -.58C.5 -.54 .74 -.22 .8 0C.74 .22 .5 .54 .1 .58C-.3 .62 -.8 .46 -1 0Z")
        with k.inside():
            k.c.paint_with_alpha(0)
            k.use(ORANGE)
            k.c.paint()
            for a in (-0.42, 0.22, 0.74):
                k.line(a, -0.8, a + 0.02, 0.8).stroke(INK, 0.32)
                k.line(a, -0.8, a + 0.02, 0.8).stroke("#ffffff", 0.21)
        k.dot(-0.70, -0.10, 0.11).fill(INK)


# ------------------------------------------------------------------ the tunnel
def _foot(s: float, eye: float, q: float) -> float:
    return eye + s * 0.172 * q


def _arch(k: Ink, m: float, s: float, eye: float, q: float) -> None:
    a, foot, top = s * 0.50 * q, _foot(s, eye, q), eye - s * 0.440 * q
    k.c.move_to(m - a, foot)
    k.c.curve_to(m - a * 1.13, foot - (foot - top) * 0.62, m - a * 0.66, top, m, top)
    k.c.curve_to(m + a * 0.66, top, m + a * 1.13, foot - (foot - top) * 0.62, m + a, foot)


def _tunnel(k: Ink, roll, w: float, h: float, s: float, m: float, eye: float) -> None:
    c, near, far = k.c, 3.4, 0.17
    # the last door
    _arch(k, m, s, eye, far)
    c.close_path()
    k.shade(cairo.LinearGradient(0, eye - s * 0.07, 0, eye + s * 0.03), [(0, WALK2 if not k.other else "#fff3d0"), (1, WALK if not k.other else "#ffd98f")])
    c.fill()
    # the floor, and what the water does on it
    k.poly((m - s * 0.5 * far, _foot(s, eye, far)), (m + s * 0.5 * far, _foot(s, eye, far)), (m + s * 0.5 * near, _foot(s, eye, near)), (m - s * 0.5 * near, _foot(s, eye, near)))
    with k.inside():
        k.shade(cairo.LinearGradient(0, _foot(s, eye, far), 0, h), [(0, WALK2), (0.5, WALK), (1, WALK)])
        c.paint()
        k.glow(m, _foot(s, eye, 0.7), s * 0.36, SURF, 0.40 if not k.other else 0.30, light=not k.other)
        q = 0.20
        while q < 2.5:
            y, half = _foot(s, eye, q), s * 0.5 * q
            for j in range(6):  # loops of light, as every pool has them
                x0, a, high = m + half * (-1 + j / 3 + 0.12 * roll()), roll() * math.tau, s * 0.013 * q
                pts = [(x0 + half * (t / 3 + 0.010 * math.sin(t * math.tau * 2 + a)), y + high * math.sin(t * math.tau + a) + high * 0.5 * math.sin(t * math.tau * 3 + a * 2)) for t in (i / 26 for i in range(27))]
                k.poly(*pts, close=False).stroke(SURF if not k.other else "#ffffff", s * 0.0046 * q * (0.6 + 0.8 * roll()), 0.20 if not k.other else 0.50)
            q *= 1.19
    # the edge of the walk on both sides, with a line of light in it
    for d in (-1, 1):
        fx, fy, nx, ny = m + d * s * 0.5 * far, _foot(s, eye, far), m + d * s * 0.5 * near, _foot(s, eye, near)
        rise = 0.052
        k.poly((fx, fy), (nx, ny), (nx + d * s * 0.02 * near, ny - s * rise * near), (fx + d * s * 0.02 * far, fy - s * rise * far)).fill(RIB if not k.other else "#8fb6cf")
        k.poly((fx, fy - s * 0.010 * far), (nx, ny - s * 0.010 * near), (nx, ny - s * 0.017 * near), (fx, fy - s * 0.017 * far)).fill(AQUA if not k.other else ORANGE)
        if not k.other:
            for q in (0.3, 0.45, 0.68, 1.0, 1.5):
                k.glow(m + d * s * 0.5 * q, _foot(s, eye, q) - s * 0.012 * q, s * 0.12 * q, AQUA, 0.38, light=True)
        hx, hy, gx, gy = m + d * s * 0.468 * far, fy - s * 0.115 * far, m + d * s * 0.468 * near, ny - s * 0.115 * near  # a rail
        k.poly((hx, hy), (gx, gy), (gx, gy + s * 0.012 * near), (hx, hy + s * 0.012 * far)).fill(RIB2, 0.9)
        for q in (0.22, 0.32, 0.47, 0.68, 1.0, 1.5):
            k.line(m + d * s * 0.468 * q, _foot(s, eye, q) - s * 0.112 * q, m + d * s * 0.474 * q, _foot(s, eye, q)).stroke(RIB2, s * 0.007 * q, 0.9)
    # the ribs, from there to here, and the shine of the glass between them
    for q in (0.17, 0.23, 0.32, 0.46, 0.68, 1.0, 1.52):
        _arch(k, m, s, eye, q)
        k.stroke(RIB if not k.other else "#7fa6c0", s * 0.034 * q)
        _arch(k, m, s, eye, q)
        k.stroke(RIB2 if k.other else "#0f3a55", s * 0.022 * q)
        with k.at(s * 0.004 * q, s * 0.004 * q):
            _arch(k, m, s, eye, q)
            k.stroke("#ffffff" if k.other else RIB2, s * 0.0045 * q, 0.9)
        if q > 0.3:
            for i in range(7):  # bolts
                t = (i + 0.5) / 7 * math.pi
                x, y = m - math.cos(t) * s * 0.503 * q * (1 - 0.02 * math.sin(t)), eye - s * 0.440 * q * math.sin(t) ** 0.72
                if i not in (0, 6):
                    k.dot(x, y + s * 0.004 * q, s * 0.0038 * q).fill(RIB if not k.other else "#8fb0c4")
    for q0, q1, a0, a1 in ((0.72, 0.95, 0.64, 0.80), (1.07, 1.44, 0.62, 0.76), (0.50, 0.65, 0.66, 0.82), (1.07, 1.44, 0.16, 0.20), (0.72, 0.95, 0.17, 0.215)):
        pts = []
        for q, order in ((q0, 1), (q1, -1)):
            row = [(m - math.cos(t * math.pi) * s * 0.49 * q, eye - s * 0.43 * q * math.sin(t * math.pi) ** 0.8) for t in (a0 + (a1 - a0) * i / 8 for i in range(9))]
            pts += row[::order]
        k.poly(*pts).fill("#ffffff", 0.10 if not k.other else 0.24)
    # the sign over the last door
    path, long = words("EXIT", s * 0.0125)
    y = eye - s * 0.095
    k.box(m - long / 2 - s * 0.008, y - s * 0.007, long + s * 0.016, s * 0.027, s * 0.003).fill(GREEN2)
    if not k.other:
        k.glow(m, y + s * 0.006, s * 0.075, GREEN, 0.70, light=True)
    with k.at(m - long / 2, y):
        k.svg(path).stroke("#ffffff", s * 0.0021)
    _octopus(k, m + s * (0.452 if not k.other else -0.462), eye - s * (0.215 if not k.other else 0.150), s * 0.00108)


def _octopus(k: Ink, x: float, y: float, z: float) -> None:
    """On the outside of the glass. That is what it says in the book."""
    with k.at(x, y, z, turn=0.12):
        for a, b, e, f in ((-20, 24, -62, 40), (-14, 32, -44, 74), (-4, 34, -10, 84), (8, 34, 26, 80), (16, 30, 58, 62), (22, 20, 70, 26), (-24, 12, -70, 2)):
            k.svg(f"M{a} {b}C{a + (e - a) * .2:.1f} {b + (f - b) * .8:.1f} {a + (e - a) * .8:.1f} {b + (f - b) * .5:.1f} {e} {f}").stroke(k.mix(CORAL, INK, 0.28), 15)
            k.svg(f"M{a} {b}C{a + (e - a) * .2:.1f} {b + (f - b) * .8:.1f} {a + (e - a) * .8:.1f} {b + (f - b) * .5:.1f} {e} {f}").stroke(CORAL, 11)
            for q in (0.45, 0.65, 0.85, 1.0):
                k.dot(a + (e - a) * q, b + (f - b) * (q * 0.94), 2.3).fill(PINK)
        k.svg("M0 -52C30 -52 40 -28 32 -4C30 12 34 24 24 34C10 44 -10 44 -24 34C-34 24 -30 12 -32 -4C-40 -28 -30 -52 0 -52Z").fill(CORAL)
        k.svg("M-24 -26Q-20 -42 -4 -45").stroke(PINK, 5)
        for d in (-1, 1):
            k.oval(d * 12, 14, 8, 9.5).fill("#ffffff")
            k.dot(d * 12 - 3, 15, 4.6).fill(INK)
        k.svg("M-6 28Q0 33 7 28").stroke(INK, 2.4)
        if not k.other:  # the whole ring of them
            k.dot(-72, 12, 13).stroke(YELLOW, 3.4)
            for i, t in enumerate((0.9, 1.45, 2.0, 2.6)):
                with k.at(-72 + math.cos(t) * 13, 12 + math.sin(t) * 13, turn=t - math.pi / 2):
                    k.line(0, 0, 0, 24).stroke((YELLOW, GREY, ORANGE, GREY)[i], 4)
                    k.line(0, 23, 6, 23).line(0, 17, 5, 17).stroke((YELLOW, GREY, ORANGE, GREY)[i], 3.4)
                    k.dot(0, 0, 4.4).fill((YELLOW, GREY, ORANGE, GREY)[i])


# ------------------------------------------------------------------ who came to see them
def _person(k: Ink, x: float, foot: float, z: float, coat: str, legs: str, hair: str, skin: str, left: tuple[float, float], right: tuple[float, float], long_: bool = False) -> None:
    """Somebody from behind, 100 high. ``left`` and ``right``: where the hands are, from the middle of the shoulders."""
    with k.at(x, foot, z):
        k.oval(0, 0, 24, 5).fill(INK, 0.35)
        k.line(-6.5, -46, -8, -3).line(6.5, -46, 8, -3).stroke(legs, 10.5)
        k.line(-8, -1, -10.5, -1).line(8, -1, 10.5, -1).stroke(INK, 7)
        for d, (a, b) in ((-1, left), (1, right)):
            ex, ey = d * 12 + (a - d * 12) * 0.5 + d * 3.5, -73 + (b + 1) * 0.5 + 3
            k.poly((d * 11, -73), (ex, ey), (a, -74 + b), close=False).stroke(coat, 7.6)
            k.dot(a, -74 + b, 3.9).fill(skin)
        k.svg("M-14 -76Q0 -83 14 -76L15 -44Q0 -39 -15 -44Z").fill(coat)
        k.line(0, -78, 0, -84).stroke(skin, 7)
        k.dot(0, -92, 10.2).fill(hair)
        if long_:
            k.svg("M-10 -92Q-13 -74 -8 -68Q0 -65 8 -68Q13 -74 10 -92Z").fill(hair)
        else:
            k.oval(-10, -91, 2, 3).oval(10, -91, 2, 3).fill(skin)


def _penguin(k: Ink, x: float, foot: float, z: float, turn: float = 0.0, look: int = 0, hush: bool = False) -> None:
    """60 high. ``look``: to the left, to the right, or at you."""
    with k.at(x, foot, z, turn=turn):
        k.oval(0, 0, 18, 4).fill(INK, 0.35)
        k.oval(-8, -1.500, 7, 3).oval(8, -1.500, 7, 3).fill(ORANGE)
        if hush:
            k.svg("M-15 -36C-24 -28 -26 -18 -24 -12C-19 -14 -16 -20 -14 -26Z").fill(INK)
        else:
            k.svg("M-15 -36C-26 -32 -31 -24 -32 -18C-25 -18 -18 -22 -14 -26ZM15 -36C26 -32 31 -24 32 -18C25 -18 18 -22 14 -26Z").fill(INK)
        k.svg("M0 -62C13 -62 17 -52 17 -42C21 -32 21 -20 17 -10C12 -2 -12 -2 -17 -10C-21 -20 -21 -32 -17 -42C-17 -52 -13 -62 0 -62Z").fill(INK)
        k.svg("M0 -62C13 -62 17 -52 17 -42C21 -32 21 -20 17 -10C12 -2 -12 -2 -17 -10C-21 -20 -21 -32 -17 -42C-17 -52 -13 -62 0 -62Z").stroke(RIB2 if not k.other else INK, 1.3, 0.8)
        o = look * 4
        k.svg(f"M{o} -43C{o - 5} -53 {o - 13} -50 {o - 12} -42C{o - 11} -36 -14 -30 -14 -20C-13 -8 -6 -5 0 -5C6 -5 13 -8 14 -20C14 -30 {o + 11} -36 {o + 12} -42C{o + 13} -50 {o + 5} -53 {o} -43Z").fill("#ffffff")
        for d in (-1, 1):
            k.dot(o + d * 6 + look, -45, 2.1).fill(INK)
        k.svg(f"M{o - 4 + look * 3} -41L{o + 4 + look * 3} -41L{o + look * 7} -36Z").fill(ORANGE)
        if hush:
            k.svg("M16 -33C28 -30 27 -37 17 -39C10 -40 5 -38 1 -33C7 -32 10 -30 15 -25Z").fill(INK)
            k.svg("M16 -33C28 -30 27 -37 17 -39C10 -40 5 -38 1 -33C7 -32 10 -30 15 -25").stroke(RIB2, 1.1)


def _night(k: Ink, w: float, h: float, s: float, m: float, eye: float) -> None:
    q = 0.92
    x, foot, z = m - s * 0.165, _foot(s, eye, q), s * 0.00230
    hx, hy = x + 25 * z, foot - 94 * z
    with k.adding():  # the torch finds somebody
        tx, ty = w * 0.36, h * 0.235
        a, far, half = math.atan2(ty - hy, tx - hx), math.hypot(tx - hx, ty - hy) * 1.02, 0.16
        k.shade(cairo.RadialGradient(hx, hy, 0, hx, hy, far), [(0, YELLOW, 0.75), (0.5, YELLOW, 0.26), (1, YELLOW, 0.10)])
        k.c.move_to(hx, hy)
        k.c.arc(hx, hy, far, a - half, a + half)
        k.c.fill()
    _person(k, x, foot, z, "#2f5fa8", "#1c2f55", "#4a3426", "#e9b48c", (-18, 26), (25, -20))
    with k.at(x, foot, z):  # a cap, a belt, a word on the back
        k.svg("M-12 -95Q-12 -108 0 -108Q12 -108 12 -95Z").fill("#1c2f55")
        k.line(-12.5, -95, 12.5, -95).stroke(YELLOW, 2)
        k.line(-14.500, -46, 14.500, -46).stroke(INK, 4)
        path, long = words("GUARD", 5.2)
        with k.at(-long / 2, -68):
            k.svg(path).stroke(WHITE, 1.1)
        k.dot(11, -42, 3).stroke(GREY, 1.2)  # where the keys were
        k.line(23, -91, 26, -99).stroke(INK, 5.5)
        k.line(25, -97, 27.5, -103).stroke(GREY, 7)
    k.glow(hx, hy - 6 * z, s * 0.05, "#fff3c0", 0.95, light=True)
    for px, q2, size, turn, look, hush in ((0.075, 0.80, 0.0016, -0.10, -1, False), (0.175, 0.95, 0.00185, 0.10, -1, False), (0.300, 1.16, 0.00230, 0.0, 0, True)):
        _penguin(k, m + s * px, _foot(s, eye, q2), s * size, turn, look, hush)


def _day(k: Ink, w: float, h: float, s: float, m: float, eye: float) -> None:
    def at(q: float) -> float:
        return _foot(s, eye, q)
    # a class, far away
    for i, (x, col) in enumerate(((-0.040, CORAL), (-0.012, YELLOW), (0.018, GREEN), (0.044, VIOLET))):
        _person(k, m + s * x, at(0.40 + 0.03 * (i % 2)), s * 0.00072, col, "#3b5f80", ("#4a3426", "#1d1a18", "#c98a3c")[i % 3], "#e9b48c", (-18, 28), (18, 28 if i % 2 else -20), i % 2 == 0)
    # one parent, one child on top
    x, foot, z = m - s * 0.150, at(0.90), s * 0.00235
    _person(k, x, foot, z, "#e05a4a", "#2c4a6e", "#3a2a22", "#c98d64", (-10, -10), (10, -10))
    with k.at(x, foot, z):
        k.line(-7, -82, -8, -66).line(7, -82, 8, -66).stroke("#3f9d6a", 7)
        k.svg("M-9.500 -84Q0 -81 9.500 -84L8.500 -106Q0 -110 -8.500 -106Z").fill(YELLOW)
        k.poly((7, -104), (17, -112), (19, -128), close=False).stroke(YELLOW, 5.4)
        k.poly((-7, -104), (-14, -98), (-9, -92), close=False).stroke(YELLOW, 5.4)
        k.dot(19, -130, 3).fill("#c98d64")
        k.dot(0, -117, 8.6).fill("#3a2a22")
        for d in (-1, 1):
            k.dot(d * 9, -122, 4).fill("#3a2a22")
            k.dot(d * 7, -120.500, 1.500).fill(CORAL)
    # a photograph for the family
    x, foot, z = m + s * 0.080, at(0.80), s * 0.00200
    _person(k, x, foot, z, "#ffffff", "#5b6f9a", "#c98a3c", "#f0c39c", (-7, -30), (9, -30), True)
    with k.at(x, foot, z):
        k.box(-12, -121, 26, 15, 2).fill(INK)
        k.box(-10.500, -119.500, 23, 12, 1).fill("#54c3ec")
        k.svg("M-8 -113C-6 -117 4 -117 10 -113L12 -116L12 -110L10 -113C4 -109.500 -6 -109.500 -8 -113Z").fill(HAUL)
    # and somebody in a coat, who is definitely a person
    x, foot, z = m + s * 0.270, at(1.10), s * 0.00245
    _penguin(k, x, foot, z, look=-1)
    with k.at(x, foot, z):
        k.svg("M-18 -36Q0 -31 18 -36L22 -9Q0 -4 -22 -9Z").fill("#c9975b")
        k.line(0, -33, 0, -7).stroke("#9a6d3a", 1.5)
        for q in (-28, -20, -12):
            k.dot(-4, q, 1.3).fill(INK)
        k.svg("M-17 -37Q0 -30 17 -37L15 -32Q0 -26 -15 -32Z").fill(CORAL)
        k.svg("M15 -34C27 -32 31 -25 30 -18L24 -17C22 -22 18 -25 14 -26Z").fill("#b98548")
        with k.at(28, -16, turn=0.25):
            k.box(-6, -5, 14, 9, 1).fill(WHITE)
            k.line(-3, -2, 5, -2).line(-3, 1, 3, 1).stroke(CORAL, 1)
        k.oval(0, -60, 20, 4).fill("#7a5230")
        k.svg("M-12 -60C-13 -74 -6 -74 0 -71C6 -74 13 -74 12 -60Z").fill("#8f6238")
        k.svg("M-12.500 -63Q0 -59 12.500 -63L12.300 -60Q0 -56.500 -12.300 -60Z").fill(CORAL)


def _diver(k: Ink, roll, x: float, y: float, z: float) -> None:
    """Lunch is at eleven."""
    with k.at(x, y, z, turn=-0.16):
        k.svg("M40 6C56 4 70 10 84 20M40 10C54 16 64 24 74 40").stroke(INK, 10)
        k.svg("M80 14L112 20L108 34L80 24ZM68 36L88 62L74 66L64 42Z").fill(YELLOW)
        k.box(-8, -22, 44, 13, 6).fill(ORANGE)
        k.line(-8, -15, -16, -10).stroke(GREY, 4)
        k.svg("M-22 -6C-10 -14 24 -12 44 2C46 8 42 14 36 14C14 16 -10 14 -22 8Z").fill(INK)
        k.svg("M-14 8Q10 12 34 10").stroke(AQUA, 3)
        k.poly((-16, -4), (-34, -22), (-30, -44), close=False).stroke(INK, 8.5)
        k.poly((-14, 6), (-30, 20), (-48, 22), close=False).stroke(INK, 8.5)
        k.dot(-29, -47, 5).fill("#e9b48c")
        k.dot(-52, 22, 5).fill("#e9b48c")
        k.dot(-34, 1, 13).fill(INK)
        k.svg("M-48 -5Q-46 -9 -36 -8L-35 6Q-44 8 -48 5Z").fill(YELLOW)
        k.svg("M-46.500 -4Q-45 -6.500 -38 -6L-37.500 4Q-43 5.500 -46.500 3.500Z").fill("#d2f8ff")
        k.dot(-42, 11, 4.5).fill(GREY)
        k.svg("M-40 13C-30 24 -14 4 -6 -10").stroke(GREY, 2.6)
        for i, (bx, by, r) in enumerate(((-46, -10, 3), (-50, -22, 4.4), (-44, -36, 5.6), (-52, -52, 7), (-46, -70, 5), (-54, -84, 8), (-48, -104, 6))):
            k.dot(bx, by, r).stroke("#ffffff", 1.6, 0.9)
        k.svg("M-66 18L-48 18L-50 34L-64 34Z").fill(CORAL)  # the bucket
        k.svg("M-65 18Q-57 6 -49 18").stroke(GREY, 1.8)
        for _ in range(17):
            a, r = 1.4 + roll() * 3.4, 20 + roll() * 46
            _fish(k, -58 + math.cos(a) * r, 20 + math.sin(a) * r * 0.9, 9 + roll() * 6, a + (roll() - 0.5) * 0.6, (YELLOW, ORANGE, PINK, "#ffffff")[int(roll() * 4)])
