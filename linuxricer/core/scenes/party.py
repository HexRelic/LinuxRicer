"""They have closed the street with speakers, and nobody minds. By morning the lights are off, the broom has arrived, and one person
has not noticed yet, because the headphones are still on."""

from __future__ import annotations

import math

import cairo

from .bits import cloud, stars, words
from .ink import Ink, dice

STYLE = ("party", "The street party")
HOME, LATE = "Neon Riot", "Neon Riot (Light)"
SKY, SKY2, WALL, WALL2, WALL3, ROAD, ROAD2, CASE, CASE2, CASE3, CONE, FIG, STEEL = (
    "#060b1c", "#1a1f52", "#101a35", "#0b1328", "#1a2850", "#0a1024", "#151d3f", "#18213c", "#0e1529", "#2b3a63", "#070c1a", "#04070f", "#8fa2c8")
CYAN, BLUE, VIOLET, PINK, LIME, SUN, ORANGE, WHITE = "#08c7ff", "#257bff", "#8a6bff", "#ff4db8", "#79e981", "#ffe14d", "#ff8a3d", "#f4f8ff"
OTHER = {"light": "day", SKY: "#8fd3f2", SKY2: "#ffe9cf", WALL: "#e9c9a6", WALL2: "#d5ab86", WALL3: "#f6e2c8", ROAD: "#c3c9d6", ROAD2: "#dde2ea", CASE: "#38435f", CASE2: "#2a334b", CASE3: "#56648a", CONE: "#1a2033", FIG: "#2a334b"}
GLOW = (CYAN, PINK, VIOLET, LIME, SUN, ORANGE)


def draw(k: Ink, w: int, h: int, seed: int = 0) -> None:
    roll, s, c = dice(1420 + seed * 5), min(w, h), k.c
    ground, m = h * 0.720, w * 0.52
    k.shade(cairo.LinearGradient(0, 0, 0, ground), [(0, SKY), (1, SKY2)])
    c.paint()
    if not k.other:
        stars(k, roll, 90, w, h * 0.4, s * 1.4, WHITE)
        k.glow(m, h * 0.40, s * 0.62, VIOLET, 0.60, light=True)
        k.glow(m, h * 0.46, s * 0.36, PINK, 0.55, light=True)
    else:
        k.dot(w * 0.60, h * 0.20, s * 0.055).fill("#ffffff")
        k.glow(w * 0.60, h * 0.20, s * 0.30, "#fff6d8", 0.75)
        for x, y, q in ((0.42, 0.13, 0.10), (0.68, 0.30, 0.08)):
            cloud(k, roll, w * x, h * y, s * q, "#ffffff", 0.92)
    k.shade(cairo.LinearGradient(0, ground, 0, h), [(0, ROAD2), (1, ROAD)])
    c.rectangle(0, ground, w, h - ground)
    c.fill()
    _houses(k, roll, w, h, s, ground, m)
    _lines(k, roll, w, h, s)
    if not k.other:
        _lasers(k, roll, m, h * 0.205, w, h, s)
    # the sound system: a pyramid
    u = s * 0.150
    rows = ((0, 7, ground + s * 0.045), (1, 5, ground + s * 0.045 - u * 1.02), (2, 3, ground + s * 0.045 - u * 2.04))
    n = 0
    for row, many, foot in rows:
        for i in range(many):
            x = m + (i - many / 2) * u * 1.04 + u * 0.02
            _speaker(k, x, foot - u, u, GLOW[(n * 5 + row) % 6], (n + row) % 4, roll)
            n += 1
    _booth(k, m, ground + s * 0.045 - u * 3.06, s)
    if not k.other:
        _night(k, roll, w, h, s, ground, m)
    else:
        _morning(k, roll, w, h, s, ground, m)
    k.shade(cairo.RadialGradient(m, h * 0.45, h * 0.44, m, h * 0.45, w * 0.70), [(0, SKY, 0), (1, FIG, 0.62 if not k.other else 0.14)])
    c.paint()


def _houses(k: Ink, roll, w: float, h: float, s: float, ground: float, m: float) -> None:
    """Two rows of houses that run towards the middle."""
    for d in (-1, 1):
        edge = 0 if d < 0 else w
        far = m + d * s * 0.36
        steps = 3
        for i in reversed(range(steps)):
            a, b = i / steps, (i + 1) / steps
            xa, xb = edge + (far - edge) * a ** 0.85, edge + (far - edge) * b ** 0.85
            ta, tb = h * (-0.16 + 0.46 * a ** 0.8 + 0.03 * (i % 2)), h * (-0.16 + 0.46 * b ** 0.8 + 0.03 * (i % 2))
            fa, fb = ground + (h * 1.0 - ground) * (1 - a) ** 1.4 * 0.62, ground + (h * 1.0 - ground) * (1 - b) ** 1.4 * 0.62
            k.poly((xa, ta), (xb, tb), (xb, fb), (xa, fa))
            k.shade(cairo.LinearGradient(xa, 0, xb, 0), [(0, (WALL2, WALL, WALL3)[i]), (1, (WALL, WALL3, WALL)[i])])
            k.c.fill()

            def at(p: float, q: float) -> tuple[float, float]:
                return xa + (xb - xa) * p, (ta + (tb - ta) * p) * (1 - q) + (fa + (fb - fa) * p) * q
            cols, floors = (3, 2, 2)[i], 5
            for q in range(1, floors):
                for p in range(cols):
                    p0, p1 = (p + 0.24) / cols, (p + 0.76) / cols
                    y0, y1 = 0.02 + (q + 0.16) / (floors + 0.9), 0.02 + (q + 0.80) / (floors + 0.9)
                    on = roll() < 0.55 and not k.other
                    col = (SUN, CYAN, PINK, ORANGE, SUN)[int(roll() * 5)]
                    k.poly(at(p0, y0), at(p1, y0), at(p1, y1), at(p0, y1)).fill(col if on else CONE if not k.other else "#8fb4c9", 0.80 if on else 0.75)
                    mid = (p0 + p1) / 2
                    k.line(*at(mid, y0), *at(mid, y1)).line(*at(p0, (y0 + y1) / 2), *at(p1, (y0 + y1) / 2)).stroke((WALL2, WALL, WALL3)[i], s * 0.0035)
                    k.line(*at(p0 - 0.03, y1 + 0.006), *at(p1 + 0.03, y1 + 0.006)).stroke(WALL3 if i != 2 else WALL2, s * 0.006)
                    if on and roll() < 0.45:  # they are dancing up there as well
                        hx, hy = at(mid + 0.04, y0 * 0.35 + y1 * 0.65)
                        r = abs(xb - xa) / cols * 0.080
                        k.dot(hx, hy - r * 1.9, r).fill(FIG)
                        k.round()
                        k.line(hx, hy, hx, hy + r * 1.6).stroke(FIG, r * 1.7)
                        k.line(hx - r, hy, hx - r * 2, hy - r * 2.6).line(hx + r, hy, hx + r * 2.1, hy - r * 2.2).stroke(FIG, r * 0.7)
                    elif k.other and roll() < 0.3:  # geraniums
                        for g in range(4):
                            gx, gy = at(p0 + (p1 - p0) * (g + 0.5) / 4, y1)
                            k.dot(gx, gy, s * 0.0085).fill((PINK, ORANGE)[g % 2])
        # a sign on each side
        text, col = (("LOUD", PINK), ("OPEN", CYAN))[d > 0]
        x, y, z = edge - d * s * 0.255, h * 0.185, s * 0.046
        on = not k.other
        if on:
            k.glow(x, y + z * 2.6, s * 0.30, col, 0.55, light=True)
        k.box(x - z * 0.80, y - z * 0.55, z * 1.60, z * 5.95, z * 0.22).fill(CONE)
        k.round()
        k.box(x - z * 0.66, y - z * 0.41, z * 1.32, z * 5.67, z * 0.16).stroke(SUN if on else STEEL, z * 0.075)
        for i, ch in enumerate(text):
            path, long = words(ch, z)
            with k.at(x - long / 2, y + i * z * 1.32):
                if on:
                    k.svg(path).stroke(col, z * 0.42, 0.25)
                k.svg(path).stroke(col, z * 0.19, 1 if on else 0.75)
                if on:
                    k.svg(path).stroke("#ffffff", z * 0.07, 0.9)


def _lines(k: Ink, roll, w: float, h: float, s: float) -> None:
    """Bunting from house to house."""
    for y0, y1, sag, n in ((0.085, 0.125, 0.115, 30), (0.245, 0.200, 0.085, 26)):
        pts = []
        for i in range(n + 1):
            q = i / n
            pts.append((w * (0.10 + 0.82 * q), h * (y0 + (y1 - y0) * q) + math.sin(q * math.pi) * h * sag))
        k.poly(*pts, close=False).stroke(FIG if not k.other else STEEL, s * 0.0022)
        for i in range(n):
            x, y = (pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2
            col = GLOW[(i * 5 + n) % 6]
            if k.other or n == 30:
                a = (roll() - 0.5) * 0.3
                k.poly((pts[i][0] + s * 0.002, pts[i][1]), (pts[i + 1][0] - s * 0.002, pts[i + 1][1]), (x + a * s * 0.02, y + s * 0.032)).fill(col, 0.9 if k.other else 0.70)
            else:
                k.glow(x, y + s * 0.010, s * 0.026, col, 0.75, light=True)
                k.dot(x, y + s * 0.010, s * 0.0058).fill(k.mix(col, "#ffffff", 0.45))


def _lasers(k: Ink, roll, x: float, y: float, w: float, h: float, s: float) -> None:
    with k.adding():
        for i in range(11):
            a = -math.pi * (0.045 + 0.91 * i / 10)
            col = (CYAN, PINK, LIME)[i % 3]
            ex, ey = x + math.cos(a) * w, y + math.sin(a) * w
            k.shade(cairo.LinearGradient(x, y, x + math.cos(a) * s * 0.95, y + math.sin(a) * s * 0.95), [(0, col, 0.55), (1, col, 0)])
            k.poly((x, y), (ex - math.sin(a) * s * 0.055, ey + math.cos(a) * s * 0.055), (ex + math.sin(a) * s * 0.055, ey - math.cos(a) * s * 0.055))
            k.c.fill()
            k.line(x, y, ex, ey).stroke(col, s * 0.0022, 0.70)


def _speaker(k: Ink, x: float, y: float, u: float, col: str, kind: int, roll) -> None:
    on = not k.other
    k.box(x, y, u, u, u * 0.05).fill(CASE)
    k.box(x, y, u, u * 0.035, u * 0.02).fill(CASE3)
    k.box(x + u * 0.03, y + u * 0.03, u * 0.94, u * 0.94, u * 0.04).stroke(CASE2, u * 0.03)

    def cone(cx: float, cy: float, r: float, lit: str) -> None:
        if on:
            k.glow(cx, cy, r * 1.9, lit, 0.45, light=True)
        k.dot(cx, cy, r).fill(CONE)
        k.dot(cx, cy, r * 0.72).fill(CASE2)
        k.dot(cx, cy, r * 0.30).fill(CASE3)
        if on:
            for wide, a, white in ((0.34, 0.28, 0), (0.14, 1, 0), (0.05, 1, 0.75)):
                k.dot(cx, cy, r * 0.94).stroke(k.mix(lit, "#ffffff", white) if white else lit, r * wide, a)
        else:
            k.dot(cx, cy, r * 0.94).stroke(STEEL, r * 0.09)
            k.dot(cx - r * 0.1, cy - r * 0.1, r * 0.13).fill(STEEL)
    if kind == 0:
        cone(x + u * 0.5, y + u * 0.56, u * 0.36, col)
        for q in (0.16, 0.84):
            k.dot(x + u * q, y + u * 0.15, u * 0.06).fill(CASE3)
    elif kind == 1:
        cone(x + u * 0.5, y + u * 0.68, u * 0.25, col)
        for q in (0.26, 0.74):
            cone(x + u * q, y + u * 0.26, u * 0.15, col)
    elif kind == 2:
        for q in (0.27, 0.73):
            for z in (0.27, 0.73):
                cone(x + u * q, y + u * z, u * 0.19, col)
    else:  # a horn
        k.poly((x + u * 0.10, y + u * 0.14), (x + u * 0.90, y + u * 0.14), (x + u * 0.70, y + u * 0.34), (x + u * 0.30, y + u * 0.34)).fill(CONE)
        k.poly((x + u * 0.30, y + u * 0.34), (x + u * 0.70, y + u * 0.34), (x + u * 0.90, y + u * 0.50), (x + u * 0.10, y + u * 0.50)).fill(CASE3)
        if on:
            k.poly((x + u * 0.10, y + u * 0.14), (x + u * 0.90, y + u * 0.14), (x + u * 0.90, y + u * 0.50), (x + u * 0.10, y + u * 0.50)).stroke(col, u * 0.028)
        for q in (0.28, 0.72):
            cone(x + u * q, y + u * 0.75, u * 0.17, col)
    if roll() < 0.42:  # everybody leaves a sticker
        with k.at(x + u * (0.12 + 0.7 * roll()), y + u * (0.88 if kind != 3 else 0.58), turn=(roll() - 0.5) * 0.7):
            k.box(-u * 0.08, -u * 0.045, u * 0.16, u * 0.09, u * 0.012).fill((SUN, PINK, LIME, WHITE)[int(roll() * 4)])
            k.box(-u * 0.055, -u * 0.012, u * 0.11, u * 0.024).fill(FIG)


def _booth(k: Ink, x: float, y: float, s: float) -> None:
    """Two decks on top of it all."""
    if not k.other:
        with k.at(x, y, s * 0.235):
            k.round()
            k.svg("M-.26 0L-.24 -.40C-.23 -.52 -.14 -.57 0 -.57C.14 -.57 .23 -.52 .24 -.40L.26 0Z").fill(FIG)
            k.line(-0.20, -0.48, -0.36, -0.70).line(-0.36, -0.70, -0.30, -0.98).stroke(FIG, 0.090)  # one hand in the air
            k.line(0.20, -0.46, 0.34, -0.26).line(0.34, -0.26, 0.22, -0.12).stroke(FIG, 0.085)
            k.dot(-0.295, -1.02, 0.052).fill(FIG)
            k.dot(0, -0.735, 0.145).fill(FIG)
            k.svg("M-.155 -.72C-.17 -.95 .17 -.95 .155 -.72").stroke(SUN, 0.035)
            k.box(-0.195, -0.79, 0.065, 0.14, 0.03).box(0.13, -0.79, 0.065, 0.14, 0.03).fill(SUN)
            k.svg("M-.255 -.02L-.24 -.40C-.23 -.50 -.16 -.55 -.06 -.565M-.24 -.51L-.375 -.70L-.325 -.96M-.14 -.70C-.14 -.80 -.09 -.86 -.02 -.875").stroke(CYAN, 0.016)
            k.svg("M.255 -.02L.245 -.36M.23 -.46L.365 -.27M.14 -.70C.14 -.79 .10 -.85 .04 -.87").stroke(PINK, 0.016)
    k.box(x - s * 0.150, y - s * 0.034, s * 0.300, s * 0.036, s * 0.004).fill(CASE3)
    for d in (-1, 1):
        k.oval(x + d * s * 0.090, y - s * 0.036, s * 0.048, s * 0.010).fill(CONE)
        k.oval(x + d * s * 0.090, y - s * 0.036, s * 0.015, s * 0.0034).fill(PINK if d < 0 else LIME)
    for i in range(7):
        k.box(x - s * 0.030 + i * s * 0.0095, y - s * (0.022 + 0.006 * (i % 3)), s * 0.0048, s * 0.012).fill(GLOW[i % 6] if not k.other else STEEL)
    if not k.other:
        k.box(x - s * 0.150, y - s * 0.002, s * 0.300, s * 0.0042).fill(CYAN)
        k.glow(x, y, s * 0.18, CYAN, 0.45, light=True)


def _dancer(k: Ink, x: float, y: float, u: float, pose: int, one: str, two: str, hair: int) -> None:
    """Somebody from the back, from the hips up, lit from both sides."""
    arms = (((-0.22, -0.60, -0.40, -0.86, -0.32, -1.24), (0.22, -0.60, 0.42, -0.84, 0.34, -1.20)), ((-0.22, -0.60, -0.42, -0.44, -0.28, -0.22), (0.22, -0.60, 0.38, -0.92, 0.26, -1.26)),
            ((-0.22, -0.60, -0.30, -0.94, -0.10, -1.24), (0.22, -0.60, 0.30, -0.94, 0.12, -1.26)), ((-0.22, -0.60, -0.46, -0.72, -0.62, -1.00), (0.22, -0.60, 0.44, -0.46, 0.60, -0.62)))[pose % 4]
    with k.at(x, y, u):
        k.round()
        body = "M-.24 .10C-.22 -.10 -.20 -.24 -.24 -.44C-.26 -.58 -.18 -.66 -.06 -.68L.06 -.68C.18 -.66 .26 -.58 .24 -.44C.20 -.24 .22 -.10 .24 .10Z"
        for a in arms:
            k.svg(f"M{a[0]} {a[1]}L{a[2]} {a[3]}L{a[4]} {a[5]}").stroke(FIG, 0.105)
            k.dot(a[4], a[5] - 0.02, 0.060).fill(FIG)
        k.svg(body).fill(FIG)
        k.dot(0, -0.84, 0.150).fill(FIG)
        if hair == 1:
            k.svg("M-.15 -.88C-.20 -.62 -.16 -.52 -.20 -.44L.20 -.44C.16 -.52 .20 -.62 .15 -.88Z").fill(FIG)
        elif hair == 2:
            for i in range(7):
                k.dot(math.cos(math.pi + i * math.pi / 6) * 0.145, -0.88 + math.sin(math.pi + i * math.pi / 6) * 0.130, 0.080).fill(FIG)
        elif hair == 3:
            k.svg("M-.06 -.96L-.10 -1.12L-.02 -1.06L.02 -1.18L.06 -1.06L.14 -1.10L.08 -.94Z").fill(FIG)
        elif hair == 4:
            k.svg("M-.17 -.86C-.17 -1.06 .17 -1.06 .17 -.86Z").fill(FIG)
            k.svg("M.10 -.88L.30 -.86").stroke(FIG, 0.05)
        for d, col in ((-1, one), (1, two)):
            a = arms[0 if d < 0 else 1]
            k.svg(f"M{d * .245} .08C{d * .225} -.10 {d * .205} -.24 {d * .245} -.44M{a[0] + d * .045} {a[1] + .02}L{a[2] + d * .048} {a[3] + .01}L{a[4] + d * .048} {a[5] + .02}").stroke(col, 0.018, 0.95)
            if hair != 2:
                k.c.new_path()
                k.c.arc(0, -0.84, 0.150, *((2.35, 3.9) if d < 0 else (-0.75, 0.8)))
                k.stroke(col, 0.018, 0.95)


def _night(k: Ink, roll, w: float, h: float, s: float, ground: float, m: float) -> None:
    for x, col in ((m - s * 0.42, CYAN), (m, PINK), (m + s * 0.42, VIOLET)):
        with k.at(x, ground + s * 0.075, 1, 0.22):
            k.glow(0, 0, s * 0.46, col, 0.70, light=True)
    for i in range(9):  # somebody has brought a fog machine
        with k.at(w * (0.08 + 0.105 * i), ground + s * (0.030 + 0.025 * (i % 2)), 1, 0.30):
            k.glow(0, 0, s * (0.14 + 0.06 * roll()), (CYAN, VIOLET, PINK)[i % 3], 0.30, light=True)
    n = 0
    for y, u, step, off in ((h * 0.885, s * 0.150, s * 0.118, 0.3), (h * 1.010, s * 0.225, s * 0.185, 0.0)):
        x = -s * 0.02 + step * off
        while x < w + s * 0.04:
            _dancer(k, x + (roll() - 0.5) * step * 0.25, y + (roll() - 0.5) * s * 0.026, u * (0.92 + 0.16 * roll()), int(roll() * 4), CYAN, PINK, (n * 3 + int(roll() * 2)) % 5)
            x += step * (0.92 + 0.2 * roll())
            n += 1
    for _ in range(130):  # confetti
        x, y, z = roll() * w, roll() * h * 0.92, s * (0.0035 + 0.0045 * roll())
        with k.at(x, y, z, turn=roll() * 6):
            k.box(-1, -0.5, 2, 1).fill(GLOW[int(roll() * 6)], 0.55 + 0.45 * roll())


def _morning(k: Ink, roll, w: float, h: float, s: float, ground: float, m: float) -> None:
    for _ in range(330):  # it is everywhere
        q = roll()
        y = ground + s * 0.055 + (h - ground - s * 0.055) * q
        z = s * (0.0030 + 0.0060 * q)
        with k.at(roll() * w, y, z, z * 0.6, turn=roll() * 6):
            k.box(-1, -0.5, 2, 1).fill(GLOW[int(roll() * 6)], 0.95)
    for x, y, col in ((0.20, 0.935, CYAN), (0.235, 0.955, PINK), (0.80, 0.965, LIME)):  # cups
        with k.at(w * x, h * y, s * 0.026, turn=1.5 if col != PINK else 0):
            k.svg("M-.5 -1L.5 -1L.36 0L-.36 0Z").fill(col)
            k.oval(0, -1, 0.5, 0.12).fill("#ffffff")
    # the broom does not hurry
    with k.at(w * 0.185, h * 0.915, s * 0.335):
        k.round()
        vest, skin = "#ff8a3d", "#a9714b"
        k.oval(0.08, 0.02, 0.40, 0.035).fill(FIG, 0.22)
        k.line(0.09, -0.86, 0.42, -0.06).stroke("#a9793f", 0.024)
        k.svg("M.35 -.085L.48 -.105L.56 0L.34 .01Z").fill(LIME)
        k.svg("M-.12 -.48L-.13 -.03M.03 -.48L.08 -.03").stroke("#3a4a78", 0.125)
        k.svg("M-.15 0L-.03 0M.06 0L.18 0").stroke(FIG, 0.070)
        k.svg("M-.19 -.86C-.23 -.72 -.22 -.56 -.19 -.42L.12 -.42C.15 -.56 .15 -.74 .10 -.86Q-.04 -.93 -.19 -.86Z").fill(vest)
        k.svg("M-.215 -.62L.135 -.62M-.205 -.54L.13 -.54").stroke("#ffffff", 0.030)
        k.line(0.06, -0.80, 0.18, -0.68).line(-0.12, -0.78, -0.02, -0.58).line(-0.02, -0.58, 0.20, -0.56).stroke(vest, 0.078)
        k.dot(0.17, -0.675, 0.038).dot(0.225, -0.555, 0.038).fill(skin)
        k.dot(-0.02, -1.02, 0.105).fill(skin)
        k.svg("M-.14 -1.04C-.14 -1.17 .08 -1.18 .10 -1.06L.18 -1.035L.09 -1.022Z").fill(vest)
        k.dot(0.045, -1.02, 0.013).fill(FIG)
        k.svg("M.03 -.965Q.06 -.955 .08 -.970").stroke(FIG, 0.012)
    for i in range(16):
        with k.at(w * 0.185 + s * (0.19 + 0.07 * roll()), h * 0.915 - s * 0.030 * roll(), s * 0.008, turn=roll() * 6):
            k.box(-1, -0.5, 2, 1).fill(GLOW[i % 6])
    # still at it
    with k.at(w * 0.640, h * 0.945, s * 0.375, turn=0.05):
        k.round()
        skin, top = "#e3ab82", PINK
        k.oval(0.02, 0.02, 0.34, 0.035).fill(FIG, 0.24)
        k.svg("M-.06 -.46L-.20 -.26L-.12 -.03M.07 -.46L.20 -.30L.34 -.16").stroke(BLUE, 0.120)
        k.svg("M-.14 0L-.01 .01M.35 -.13L.43 -.21").stroke("#ffffff", 0.068)
        k.svg("M-.15 -.84C-.17 -.70 -.15 -.56 -.13 -.42L.14 -.42C.17 -.56 .18 -.72 .15 -.84Q0 -.91 -.15 -.84Z").fill(top)
        k.svg("M.02 -.72L-.05 -.60L.03 -.61L-.02 -.50L.09 -.64L.01 -.63Z").fill(SUN)
        k.line(-0.12, -0.79, -0.32, -0.88).line(-0.32, -0.88, -0.34, -1.10).stroke(top, 0.076)
        k.line(0.13, -0.79, 0.33, -0.76).line(0.33, -0.76, 0.46, -0.94).stroke(top, 0.076)
        k.dot(-0.345, -1.145, 0.040).dot(0.485, -0.975, 0.040).fill(skin)
        with k.at(0, -1.01, turn=0.16):
            k.dot(0, 0, 0.108).fill(skin)
            k.svg("M-.115 .01C-.14 -.15 .13 -.17 .115 0C.06 -.06 -.06 -.06 -.115 .01Z").fill(LIME)
            k.svg("M-.08 -.09L-.11 -.20L-.02 -.13L.02 -.23L.05 -.12L.13 -.17L.09 -.05Z").fill(LIME)
            k.svg("M-.118 0C-.135 -.17 .135 -.17 .118 0").stroke(FIG, 0.024)
            k.box(-0.148, -0.045, 0.048, 0.105, 0.02).box(0.100, -0.045, 0.048, 0.105, 0.02).fill(FIG)
            k.svg("M-.065 .010Q-.040 -.012 -.016 .010M.020 .010Q.044 -.012 .068 .010M-.040 .050Q0 .085 .042 .048").stroke(FIG, 0.013)
        for dx, dy, col in ((0.62, -1.20, VIOLET), (-0.52, -1.32, CYAN), (0.78, -1.02, PINK)):
            k.dot(dx, dy, 0.034).fill(col)
            k.svg(f"M{dx + .028} {dy}L{dx + .028} {dy - .15}L{dx + .10} {dy - .12}").stroke(col, 0.020)
    # one of the guests has found a bed
    u = s * 0.150
    bx, by = m - u * 1.95, ground + s * 0.045 - u * 2.05
    with k.at(bx, by, -s * 0.215, s * 0.215):
        k.round()
        k.svg("M-.62 -.10C-.40 -.24 -.10 -.24 .10 -.14L.62 -.08").stroke("#3a4a78", 0.150)
        k.svg("M-.60 -.12C-.44 -.26 -.24 -.28 -.06 -.20L-.10 -.02L-.62 -.02Z").fill(CYAN)
        k.dot(-0.72, -0.13, 0.125).fill("#8a5a3a")
        k.svg("M-.84 -.15C-.84 -.30 -.60 -.31 -.59 -.16C-.68 -.21 -.78 -.21 -.84 -.15Z").fill(FIG)
        k.svg("M-.745 -.115Q-.72 -.09 -.695 -.115").stroke(FIG, 0.018)
        k.line(-0.42, -0.10, -0.50, 0.16).stroke(CYAN, 0.080)
        k.dot(-0.505, 0.19, 0.042).fill("#8a5a3a")
        k.svg("M.60 -.06L.70 -.20").stroke("#ffffff", 0.090)
    with k.at(bx, by, s * 0.215):
        k.round()
        for i, z in enumerate((0.050, 0.070, 0.095)):
            q = 0.78 + i * 0.13, -0.40 - i * 0.16
            path, _ = words("Z", z * 1.5, *q)
            k.svg(path).stroke("#ffffff", z * 0.30)
