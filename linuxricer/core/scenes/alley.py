"""An alley, a lamp, a man in a hat, and somebody in the car. It rains. In the morning it has stopped: the lamp is out, the paper
has the story, the coffee is hot, and all that is left of him is an umbrella."""

from __future__ import annotations

import cairo

from .bits import LETTER, mist, rain
from .ink import Ink, dice

STYLE = ("alley", "The last street lamp")
HOME, LATE = "Rain Noir", "Rain Noir (Light)"
SKY, SKY2, FAR, WALL, WALL2, BRICK, STREET, STREET2, FIG, AMBER, LAMP, NEON, TEAL, STEEL, LIT, CHROME = (
    "#0d1420", "#263349", "#1a2436", "#121924", "#0c111a", "#1c2532", "#0b0f16", "#1b2432", "#05070b", "#f0a63c", "#ffe2a0", "#ff4d5e", "#56b8c8", "#2a3242", "#f2ce6b", "#98a2b3")
PAPER, WET, POST = "#e9e4d6", "#d9dee6", "#0a0d13"
OTHER = {"light": "day", SKY: "#c9d3dc", SKY2: "#f3e6d2", FAR: "#b3bfca", WALL: "#8793a0", WALL2: "#6d7986", BRICK: "#9aa5b0", STREET: "#8f9aa5", STREET2: "#c9d0d5", LAMP: "#dfe4e6", NEON: "#b0525c", STEEL: "#75818d", LIT: "#dfe6ea", FIG: "#2c343e", POST: "#3b454f"}


def draw(k: Ink, w: int, h: int, seed: int = 0) -> None:
    roll, s, c = dice(905 + seed * 13), min(w, h), k.c
    floor = h * 0.735
    k.shade(cairo.LinearGradient(0, 0, 0, floor), [(0, SKY), (1, SKY2)])
    c.paint()
    lamp = (w * 0.545, h * 0.235)
    _city(k, roll, w, h, s, floor)
    if k.other:  # the sun has found the end of the alley
        k.glow(w * 0.47, floor - s * 0.10, s * 0.42, "#fff3d0", 0.9)
        k.dot(w * 0.47, floor - s * 0.12, s * 0.055).fill("#fffaf0")
    mist(k, w * 0.5, floor, w * 0.34, h * 0.16, SKY2, 0.8)
    _street(k, roll, w, h, s, floor)
    _left(k, roll, w, h, s, floor)
    _right(k, roll, w, h, s, floor)
    if not k.other:
        rain(k, roll, int(150 * w / h), w, h, s, WET, 0.30)
        _cone(k, lamp, floor + s * 0.13, s)
        _car(k, w * 0.735, floor + s * 0.150, s * 0.46)
        _mirror(k, w, h, s, floor, lamp)
        _lamp(k, lamp, floor + s * 0.115, s)
        _man(k, w * 0.490, floor + s * 0.155, s * 0.455)
        rain(k, roll, int(150 * w / h), w, h, s * 1.7, WET, 0.34)
        for _ in range(60):  # where it lands
            x, y = roll() * w, floor + s * 0.03 + roll() * (h - floor)
            q = s * (0.004 + 0.012 * (y - floor) / (h - floor))
            k.oval(x, y, q, q * 0.3).stroke(WET, s * 0.0012, 0.5)
    else:
        _mirror(k, w, h, s, floor, lamp)
        _lamp(k, lamp, floor + s * 0.115, s)
        _pigeons(k, roll, w, h, s, floor, lamp)
        _umbrella(k, w * 0.655, floor + s * 0.150, s * 0.24)
        _breakfast(k, w, h, s)
    k.shade(cairo.RadialGradient(w * 0.52, h * 0.5, h * 0.35, w * 0.52, h * 0.5, w * 0.66), [(0, WALL2, 0), (1, WALL2, 0.72 if not k.other else 0.28)])
    c.paint()


def _city(k: Ink, roll, w: float, h: float, s: float, floor: float) -> None:
    for row, a in ((0, 0.55), (1, 1.0)):
        x = w * 0.22
        while x < w * 0.80:
            u, top = s * (0.05 + 0.07 * roll()), floor - s * (0.50 - row * 0.17) * (0.65 + 0.5 * roll())
            k.box(x, top, u, floor - top).fill(k.mix(SKY2, FAR, a))
            if roll() < 0.4:
                k.box(x + u * 0.3, top - s * 0.028, u * 0.4, s * 0.030).fill(k.mix(SKY2, FAR, a))
            if roll() < 0.25:  # a tank on legs
                k.box(x + u * 0.25, top - s * 0.045, u * 0.45, s * 0.030).fill(k.mix(SKY2, FAR, a))
                k.poly((x + u * 0.2, top - s * 0.045), (x + u * 0.475, top - s * 0.062), (x + u * 0.75, top - s * 0.045)).fill(k.mix(SKY2, FAR, a))
            if not k.other:
                for i in range(int(u / (s * 0.016))):
                    for j in range(int((floor - top) / (s * 0.026))):
                        if roll() < 0.17:
                            k.box(x + s * 0.005 + i * s * 0.016, top + s * 0.010 + j * s * 0.026, s * 0.006, s * 0.011).fill(LIT, 0.35 + 0.5 * roll())
            x += u + s * 0.003


def _bricks(k: Ink, roll, pts, s: float, x0: float, x1: float, y0: float, y1: float, n: int = 90) -> None:
    k.poly(*pts)
    with k.inside():
        for _ in range(n):
            q = int(roll() * (y1 - y0) / (s * 0.016))
            x, y = x0 + (int(roll() * (x1 - x0) / (s * 0.036)) + 0.5 * (q % 2)) * s * 0.036, y0 + q * s * 0.016
            k.box(x, y, s * 0.033, s * 0.0135).fill(BRICK, 0.30 + 0.5 * roll())


def _left(k: Ink, roll, w: float, h: float, s: float, floor: float) -> None:
    """The hotel nobody recommends."""
    x1, base = w * 0.285, floor + s * 0.105
    wall = ((0, 0), (x1, 0), (x1, floor + s * 0.035), (0, base + s * 0.06))
    k.poly(*wall)
    k.shade(cairo.LinearGradient(0, 0, x1, 0), [(0, WALL2), (1, WALL)])
    k.c.fill()
    _bricks(k, roll, wall, s, 0, x1, 0, floor, 120)
    for i in range(3):
        for j in range(3):
            x, y = w * (0.026 + i * 0.081), h * (0.055 + j * 0.205)
            u, v = w * 0.052, h * 0.130
            lit = (i, j) in ((1, 1), (2, 2)) and not k.other
            k.box(x - s * 0.006, y - s * 0.006, u + s * 0.012, v + s * 0.012).fill(STEEL)
            k.box(x, y, u, v).fill(AMBER if lit else WALL2 if not k.other else "#a9b6c2")
            if lit:
                k.glow(x + u / 2, y + v / 2, s * 0.17, AMBER, 0.42, light=True)
                if j == 1:  # somebody behind the blind
                    k.svg(f"M{x + u * .30} {y + v}C{x + u * .28} {y + v * .72} {x + u * .38} {y + v * .62} {x + u * .48} {y + v * .60}C{x + u * .36} {y + v * .46} {x + u * .42} {y + v * .26} {x + u * .58} {y + v * .26}C{x + u * .76} {y + v * .28} {x + u * .76} {y + v * .5} {x + u * .66} {y + v * .60}C{x + u * .82} {y + v * .66} {x + u * .88} {y + v * .8} {x + u * .88} {y + v}Z").fill(FIG)
                for q in range(9):
                    k.box(x, y + v * (q + 0.4) / 9, u, v * 0.052).fill(WALL2, 0.85)
            else:
                k.line(x + u / 2, y, x + u / 2, y + v).line(x, y + v * 0.45, x + u, y + v * 0.45).stroke(STEEL, s * 0.003)
            k.box(x - s * 0.010, y + v + s * 0.004, u + s * 0.020, s * 0.009).fill(STEEL)
    # the sign, one letter a floor; one of them is broken, naturally
    sx, sy, u, v = w * 0.302, h * 0.115, s * 0.060, s * 0.355
    for y in (sy + v * 0.12, sy + v * 0.88):
        k.line(x1, y, sx, y).stroke(POST, s * 0.006)
    if not k.other:
        k.glow(sx + u / 2, sy + v / 2, s * 0.36, NEON, 0.55, light=True)
    k.box(sx, sy, u, v, s * 0.008).fill(POST)
    k.box(sx + s * 0.005, sy + s * 0.005, u - s * 0.010, v - s * 0.010, s * 0.005).stroke(NEON if not k.other else STEEL, s * 0.0030)
    k.round()
    for i, ch in enumerate("HOTEL"):
        dead = i == 3 and not k.other
        with k.at(sx + u * 0.5 - s * 0.0135, sy + v * (0.065 + i * 0.182), s * 0.045):
            k.svg(LETTER[ch]).stroke(STEEL if dead else NEON, 0.15)
            if not dead and not k.other:
                k.svg(LETTER[ch]).stroke("#ffd9dc", 0.055)


def _right(k: Ink, roll, w: float, h: float, s: float, floor: float) -> None:
    x0 = w * 0.765
    wall = ((x0, 0), (w, 0), (w, floor + s * 0.17), (x0, floor + s * 0.035))
    k.poly(*wall)
    k.shade(cairo.LinearGradient(x0, 0, w, 0), [(0, WALL), (1, WALL2)])
    k.c.fill()
    _bricks(k, roll, wall, s, x0, w, 0, floor + s * 0.1, 120)
    for i, y in enumerate((h * 0.120, h * 0.300, h * 0.480)):  # fire escape
        a, b = w * 0.800, w * 0.945
        k.box(a, y, b - a, s * 0.007).fill(POST)
        k.box(a, y - s * 0.052, b - a, s * 0.0035).fill(POST)
        for q in range(13):
            x = a + (b - a) * q / 12
            k.line(x, y, x, y - s * 0.052).stroke(POST, s * 0.0024)
        if i < 2:
            d = 1 if i % 2 else -1
            m, far = (a + b) / 2, s * 0.085
            for off in (0, s * 0.020):
                k.line(m - d * far + off, y, m + d * far + off, y + h * 0.18).stroke(POST, s * 0.004)
            for q in range(9):
                x, yy = m - d * far + 2 * d * far * q / 9, y + h * 0.18 * q / 9
                k.line(x, yy, x + s * 0.020, yy).stroke(POST, s * 0.003)
    # a bar with a green light
    dx, dy = w * 0.873, floor + s * 0.085
    if not k.other:
        k.glow(dx, dy - s * 0.26, s * 0.24, TEAL, 0.50, light=True)
    k.poly((dx - s * 0.055, dy - s * 0.012), (dx - s * 0.055, dy - s * 0.200), (dx + s * 0.055, dy - s * 0.200), (dx + s * 0.055, dy + s * 0.020)).fill(POST)
    k.box(dx - s * 0.022, dy - s * 0.170, s * 0.044, s * 0.050, s * 0.022).fill(AMBER if not k.other else STEEL)
    k.svg(f"M{dx - s * .085} {dy - s * .205}Q{dx} {dy - s * .262} {dx + s * .085} {dy - s * .205}Z").fill(WALL2)
    k.round()
    for i, ch in enumerate("BAR"):
        with k.at(dx - s * 0.058 + i * s * 0.044, dy - s * 0.310, s * 0.044):
            k.svg(LETTER[ch]).stroke(TEAL, 0.16)
            if not k.other:
                k.svg(LETTER[ch]).stroke("#e2fbff", 0.06)


def _street(k: Ink, roll, w: float, h: float, s: float, floor: float) -> None:
    k.shade(cairo.LinearGradient(0, floor, 0, h), [(0, STREET2), (0.35, STREET), (1, STREET)])
    k.c.rectangle(0, floor, w, h - floor)
    k.c.fill()
    for j in range(15):  # cobbles
        y = floor + (h - floor) * (j / 15) ** 1.5
        deep = (h - floor) * (((j + 1) / 15) ** 1.5 - (j / 15) ** 1.5)
        wide = s * 0.022 + deep * 1.7
        for i in range(int(w / wide) + 2):
            if roll() < 0.55:
                k.oval((i + 0.5 * (j % 2)) * wide, y + deep * 0.5, wide * 0.42, deep * 0.36).fill(STREET2, 0.20 + 0.35 * roll())


def _cone(k: Ink, lamp: tuple[float, float], y: float, s: float) -> None:
    x, y0 = lamp
    with k.adding():
        for far, a in ((0.30, 0.26), (0.22, 0.22)):
            k.poly((x - s * 0.018, y0 + s * 0.02), (x + s * 0.018, y0 + s * 0.02), (x + s * far, y), (x - s * far, y))
            k.shade(cairo.LinearGradient(0, y0, 0, y), [(0, LAMP, a * 2.6), (0.5, AMBER, a * 1.2), (1, AMBER, a * 0.55)])
            k.c.fill()
        with k.at(x, y, 1, 0.20):
            k.glow(0, 0, s * 0.42, AMBER, 0.75)
    k.glow(x, y0, s * 0.20, LAMP, 0.85, light=True)


def _lamp(k: Ink, lamp: tuple[float, float], y: float, s: float) -> None:
    x, y0 = lamp
    px = x + s * 0.085
    k.svg(f"M{px - s * .006} {y0 - s * .02}L{px + s * .006} {y0 - s * .02}L{px + s * .010} {y}L{px - s * .010} {y}Z").fill(POST)
    k.box(px - s * 0.020, y - s * 0.055, s * 0.040, s * 0.055, s * 0.006).box(px - s * 0.028, y - s * 0.012, s * 0.056, s * 0.014, s * 0.004).box(px - s * 0.013, y - s * 0.20, s * 0.026, s * 0.010).fill(POST)
    k.round()
    k.svg(f"M{px} {y0 - s * .015}C{px} {y0 - s * .075} {x} {y0 - s * .085} {x} {y0 - s * .020}").stroke(POST, s * 0.009)
    k.svg(f"M{px} {y0 + s * .020}Q{x + s * .050} {y0 + s * .010} {x + s * .052} {y0 - s * .050}").stroke(POST, s * 0.004)
    k.svg(f"M{x - s * .046} {y0 + s * .008}C{x - s * .040} {y0 - s * .034} {x + s * .040} {y0 - s * .034} {x + s * .046} {y0 + s * .008}Z").fill(POST)
    k.oval(x, y0 + s * 0.010, s * 0.030, s * 0.012).fill(LAMP)


def _man(k: Ink, x: float, y: float, u: float) -> None:
    """Hat, coat, collar up, one cigarette. He was told to wait here."""
    with k.at(x, y, u):
        k.round()
        k.svg("M-.115 -.24L-.125 -.02L-.17 .005L-.02 .005L-.015 -.24ZM.015 -.24L.035 -.015L.165 .010L.165 -.01L.105 -.035L.105 -.24Z").fill(FIG)
        coat = "M-.10 -.775C-.21 -.75 -.235 -.68 -.235 -.60L-.245 -.38C-.24 -.30 -.225 -.20 -.225 -.135Q-.05 -.11 .165 -.135C.165 -.22 .175 -.30 .185 -.38L.200 -.60C.200 -.69 .17 -.75 .09 -.775Z"
        k.svg(coat).fill(FIG)
        k.svg("M-.115 -.80L-.085 -.70L.005 -.735L.085 -.70L.125 -.80L.055 -.845L-.055 -.845Z").fill(FIG)
        k.svg("M-.075 -.82C-.085 -.90 -.06 -.945 .0 -.95C.07 -.945 .085 -.90 .082 -.87L.105 -.845L.082 -.835L.075 -.80L-.05 -.79Z").fill(FIG)
        k.svg("M-.185 -.895C-.12 -.875 .10 -.875 .185 -.915C.155 -.94 .11 -.935 .098 -.94C.095 -1.0 .075 -1.045 .035 -1.04C.01 -1.035 -.01 -1.035 -.035 -1.045C-.08 -1.05 -.10 -1.0 -.105 -.94C-.12 -.93 -.16 -.92 -.185 -.895Z").fill(FIG)
        # the lamp is behind him, to the right
        k.svg("M.185 -.915C.155 -.94 .11 -.935 .098 -.94C.095 -1.0 .075 -1.045 .035 -1.04M.125 -.80L.09 -.775C.17 -.75 .200 -.69 .200 -.60L.185 -.38C.175 -.30 .165 -.22 .165 -.135M.082 -.87L.105 -.845L.082 -.835").stroke(AMBER, 0.0085, 0.95)
        k.svg("M-.015 -.70L-.02 -.14M-.235 -.455Q-.03 -.42 .188 -.455").stroke(STEEL, 0.008, 0.9)
        k.svg("M-.045 -.445L.02 -.445L.02 -.415L-.045 -.415Z").stroke(CHROME, 0.007, 0.8)
        k.line(0.10, -0.835, 0.165, -0.822).stroke(PAPER, 0.012)
        k.glow(0.17, -0.82, 0.055, NEON, 0.95, light=True)
        k.dot(0.170, -0.821, 0.009).fill("#ffb08a")
        k.svg("M.18 -.84C.23 -.90 .17 -.96 .23 -1.02C.29 -1.08 .22 -1.14 .27 -1.22C.30 -1.28 .27 -1.32 .30 -1.38").stroke(WET, 0.016, 0.32)
        k.svg("M.18 -.84C.23 -.90 .17 -.96 .23 -1.02C.29 -1.08 .22 -1.14 .27 -1.22").stroke(WET, 0.007, 0.6)


def _car(k: Ink, x: float, y: float, u: float) -> None:
    """A sedan from the year the story takes place, its nose to us at an angle, motor running."""
    with k.at(x, y, u):
        k.oval(0, 0.0, 0.62, 0.035).fill(FIG, 0.8)
        k.svg("M-.56 -.06C-.60 -.16 -.56 -.24 -.46 -.265L-.28 -.285C-.22 -.40 -.14 -.455 -.02 -.46L.18 -.46C.32 -.455 .40 -.38 .45 -.28C.54 -.26 .59 -.20 .59 -.10L.575 -.05Z").fill(FIG)
        k.svg("M-.23 -.285C-.18 -.375 -.12 -.42 -.03 -.425L.055 -.425L.055 -.285ZM.085 -.425L.18 -.425C.28 -.42 .34 -.36 .385 -.285L.085 -.285Z").fill(STEEL, 0.75)
        k.svg("M.13 -.285C.12 -.34 .15 -.375 .19 -.375C.23 -.375 .25 -.345 .24 -.285Z").fill(FIG)  # the driver, in a hat too
        k.svg("M.105 -.365L.275 -.37L.235 -.38L.225 -.41L.155 -.41L.145 -.38Z").fill(FIG)
        k.round()
        k.svg("M-.46 -.265L-.28 -.285C-.22 -.40 -.14 -.455 -.02 -.46L.18 -.46C.32 -.455 .40 -.38 .45 -.28").stroke(AMBER, 0.007, 0.85)
        k.svg("M-.56 -.155L.585 -.155M-.10 -.27L-.10 -.08M.30 -.27L.30 -.08").stroke(CHROME, 0.006, 0.55)
        k.svg("M-.12 -.215L-.055 -.215M.325 -.215L.39 -.215").stroke(CHROME, 0.010, 0.8)
        for a in (-0.355, 0.375):
            k.dot(a, -0.055, 0.092).fill(FIG)
            k.dot(a, -0.055, 0.050).stroke(CHROME, 0.012, 0.7)
            k.dot(a, -0.055, 0.016).fill(CHROME, 0.8)
            k.svg(f"M{a - .135} -.055C{a - .13} -.17 {a + .13} -.17 {a + .135} -.055").stroke(STEEL, 0.012)
        k.box(-0.625, -0.095, 0.10, 0.028, 0.012).box(0.53, -0.095, 0.10, 0.028, 0.012).fill(CHROME, 0.85)
        k.dot(0.57, -0.175, 0.022).fill(NEON)
        k.glow(0.58, -0.175, 0.11, NEON, 0.9, light=True)
        # what it shines on
        with k.adding():
            k.poly((-0.56, -0.205), (-0.56, -0.165), (-1.65, 0.075), (-1.65, -0.215))
            k.shade(cairo.LinearGradient(-0.56, 0, -1.65, 0), [(0, LAMP, 0.60), (0.4, LAMP, 0.18), (1, LAMP, 0)])
            k.c.fill()
        k.glow(-0.55, -0.185, 0.20, LAMP, 0.95, light=True)
        k.oval(-0.548, -0.185, 0.024, 0.036).fill("#fffbe8")


def _mirror(k: Ink, w: float, h: float, s: float, floor: float, lamp: tuple[float, float]) -> None:
    """Everything that shines, once more, upside down and in pieces."""
    roll, day = dice(77), k.other
    with k.adding(not day):
        for x, col, y0, far, wide, a in ((lamp[0], AMBER, 0.135, 0.27, 0.036, 0.80), (w * 0.302 + s * 0.030, NEON, 0.055, 0.28, 0.030, 0.75), (w * 0.873, TEAL, 0.115, 0.20, 0.030, 0.60), (w * 0.475, LAMP, 0.205, 0.10, 0.030, 0.45)):
            if day and col != AMBER:
                continue
            y = floor + s * y0
            while y < floor + s * (y0 + far) and y < h:
                q = (y - floor - s * y0) / (s * far)
                k.oval(x + (roll() - 0.5) * s * 0.022, y, s * wide * (0.6 + roll() * 0.9) * (0.7 + q), s * 0.0030 * (1 + q * 1.6)).fill(col if not day else "#fff6e0", a * (1 - q * 0.85))
                y += s * (0.0075 + 0.006 * q)
    for x, y, u in ((0.20, 0.90, 0.13), (0.62, 0.93, 0.17), (0.40, 0.845, 0.07)):  # puddles
        k.oval(w * x, h * y, s * u, s * u * 0.16).fill(SKY2, 0.45 if not day else 0.75)
        k.oval(w * x + s * u * 0.1, h * y - s * u * 0.02, s * u * 0.72, s * u * 0.085).fill(SKY if not day else "#e8eef0", 0.6)


def _pigeons(k: Ink, roll, w: float, h: float, s: float, floor: float, lamp: tuple[float, float]) -> None:
    def pigeon(x: float, y: float, u: float, down: bool) -> None:
        with k.at(x, y, u):
            k.svg("M-.95 -.25C-.60 -.62 -.10 -.72 .22 -.62C.42 -.55 .44 -.28 .22 -.12C-.05 0 -.40 -.02 -.95 -.25Z").fill(STEEL)
            k.svg("M-.70 -.32C-.40 -.55 -.05 -.58 .12 -.44C-.05 -.24 -.38 -.20 -.70 -.32Z").fill(FAR)
            if down:
                k.svg("M.10 -.55C.34 -.58 .52 -.40 .62 -.16L.44 -.10C.36 -.24 .24 -.28 .12 -.26Z").fill(TEAL)
                k.dot(0.56, -0.12, 0.14).fill(STEEL)
                k.poly((0.60, -0.04), (0.72, 0.04), (0.68, -0.10)).fill(AMBER)
            else:
                k.svg("M.02 -.58C.14 -.72 .16 -.86 .20 -.98L.44 -.92C.44 -.72 .44 -.52 .30 -.34Z").fill(TEAL)
                k.dot(0.32, -0.98, 0.15).fill(STEEL)
                k.dot(0.37, -1.0, 0.035).fill(AMBER)
                k.poly((0.45, -1.02), (0.62, -0.95), (0.45, -0.92)).fill(FIG)
            k.round()
            k.line(-0.06, -0.10, -0.06, 0.06).line(0.10, -0.12, 0.10, 0.06).stroke(NEON, 0.05)
    x, y = lamp
    pigeon(x - s * 0.004, y - s * 0.024, s * 0.034, False)
    pigeon(x + s * 0.060, y - s * 0.066, s * 0.030, False)
    for q, d, down in ((0.452, 0.115, True), (0.425, 0.150, False), (0.487, 0.165, True), (0.395, 0.105, True)):
        pigeon(w * q, floor + s * d, s * 0.040, down)


def _umbrella(k: Ink, x: float, y: float, u: float) -> None:
    """His."""
    with k.at(x, y, u, turn=-0.42):
        k.round()
        k.line(0, -0.62, 0, 0.18).stroke(FIG, 0.026)
        k.svg("M0 .18C0 .29 .13 .29 .13 .20").stroke(AMBER, 0.036)
        k.svg("M-.62 -.30C-.58 -.72 -.24 -.90 0 -.90C.24 -.90 .58 -.72 .62 -.30Q.52 -.38 .41 -.30Q.31 -.40 .21 -.30Q.10 -.40 0 -.30Q-.10 -.40 -.21 -.30Q-.31 -.40 -.41 -.30Q-.52 -.38 -.62 -.30Z").fill(FIG)
        for q in (-0.41, -0.21, 0, 0.21, 0.41):
            k.c.move_to(0, -0.90)
            k.quad(q * 1.1, -0.72, q, -0.30).stroke(STEEL, 0.010)
        k.line(0, -0.90, 0, -0.98).stroke(FIG, 0.03)
    k.oval(x + u * 0.12, y + u * 0.18, u * 0.55, u * 0.05).fill(FIG, 0.25)


def _breakfast(k: Ink, w: float, h: float, s: float) -> None:
    """On the sill of whoever is telling this: the paper, a coffee, his hat."""
    y = h * 0.945
    k.box(0, y, w, h - y).fill(PAPER)
    k.box(0, y, w, s * 0.006).fill("#ffffff")
    k.box(0, y + s * 0.030, w, h).fill(CHROME)
    # the paper
    with k.at(w * 0.185, y + s * 0.012, s * 0.30):
        k.svg("M-.62 0L-.52 -.40L.42 -.44L.52 -.04L.10 .02Z").fill(FIG, 0.22)
        k.svg("M-.60 -.02L-.51 -.43L.40 -.47L.50 -.06L.10 -.005Z").fill("#f6f2e6")
        k.svg("M-.60 -.02L.10 -.005L.50 -.06L.503 -.045L.10 .012L-.605 -.005Z").fill(CHROME)
        k.svg("M-.455 -.395L.36 -.43L.375 -.375L-.47 -.335Z").fill(FIG)
        for i in range(3):
            k.line(-0.44 + i * 0.27, -0.365 - i * 0.012, -0.26 + i * 0.27, -0.373 - i * 0.012).stroke("#f6f2e6", 0.022)
        k.svg("M-.475 -.305L-.17 -.318L-.19 -.115L-.525 -.10Z").fill(STEEL)
        k.svg("M-.40 -.105C-.40 -.18 -.37 -.21 -.345 -.215C-.375 -.25 -.35 -.285 -.32 -.285C-.29 -.285 -.275 -.25 -.295 -.217C-.265 -.21 -.24 -.18 -.245 -.112Z").fill(FIG)
        k.svg("M-.40 -.262L-.24 -.27L-.275 -.28L-.285 -.305L-.345 -.303L-.36 -.275Z").fill(FIG)
        for i in range(7):
            for a, b in ((-0.12, 0.10), (0.14, 0.36)):
                off = i * 0.010
                k.line(a + off, -0.300 + i * 0.034 - a * 0.04, b + off - (0.08 if i == 6 else 0), -0.300 + i * 0.034 - b * 0.04).stroke(CHROME, 0.010)
    # the coffee
    with k.at(w * 0.335, y + s * 0.012, s * 0.115):
        k.oval(0, 0, 0.95, 0.13).fill(FIG, 0.22)
        k.oval(0, -0.05, 0.86, 0.12).fill("#ffffff")
        k.dot(0.60, -0.42, 0.22).stroke("#ffffff", 0.10)
        k.svg("M-.52 -.80L.52 -.80C.52 -.30 .38 -.06 .22 -.05L-.22 -.05C-.38 -.06 -.52 -.30 -.52 -.80Z").fill("#ffffff")
        k.svg("M.22 -.80L.52 -.80C.52 -.30 .38 -.06 .22 -.05L.06 -.05C.20 -.20 .24 -.50 .22 -.80Z").fill(CHROME, 0.35)
        k.oval(0, -0.80, 0.52, 0.10).fill("#3a2114")
        k.oval(0, -0.80, 0.52, 0.10).stroke("#ffffff", 0.05)
        k.round()
        k.svg("M-.14 -.98C-.36 -1.25 .06 -1.42 -.14 -1.80M.16 -.98C-.04 -1.25 .36 -1.42 .18 -1.72").stroke("#ffffff", 0.06, 0.85)
