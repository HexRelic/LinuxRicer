"""The night shift in the machine room. Every screen does its work, and the large one has just said hello, although nobody asked it.
In the morning the blinds are up, and the printer has explained itself all night long, on all the paper there was."""

from __future__ import annotations

import math

import cairo

from .bits import dots, pixels
from .ink import TAU, Ink, dice

STYLE = ("terminals", "The machine room")
HOME, LATE = "Phosphor-Grid", "Phosphor-Grid (Light)"
ROOM, ROOM2, SHELF, CASE, CASE2, CASE3, GLASS, GREEN, AMBER, CYAN, PINK, WHITE, RED, FIG, DESK, DESK2 = (
    "#070b08", "#111a13", "#1c271c", "#2c382e", "#1a231b", "#46564a", "#06120a", "#4aff5c", "#ffb52e", "#4fe3e1", "#ff7ab8", "#d4ffd4", "#ff6a55", "#030604", "#18211a", "#0e1510")
SHEET, BAND, CAT, SKY = "#f3f8ee", "#bfe3c0", "#0a0f0b", "#10202a"
OTHER = {"light": "day", ROOM: "#dfe6d4", ROOM2: "#f0f3e6", SHELF: "#b9c4ab", CASE: "#d8cfb4", CASE2: "#b3a884", CASE3: "#ece5cf", GLASS: "#1c2b20", FIG: "#33403a", DESK: "#c9a878", DESK2: "#a88656", CAT: "#e8994a", SKY: "#a9d7ea"}
FACE = {"heart": ".##.##./#######/#######/.#####./..###../...#...", "smile": ".#...#./.#...#./......./#.....#/.#...#./..###..", "rocket": "...#.../..###../..#.#../..###../.#####./##.#.##/...#...", "ghost": "..###../.#####./##.#.##/#######/#######/#.#.#.#",
        "invader": "..#.....#../...#...#.../..#######../.##.###.##./###########/#.#######.#/#.#.....#.#/...##.##..."}


def draw(k: Ink, w: int, h: int, seed: int = 0) -> None:
    roll, s, c = dice(1212 + seed * 3), min(w, h), k.c
    desk = h * 0.800
    k.shade(cairo.LinearGradient(0, 0, 0, desk), [(0, ROOM), (1, ROOM2)])
    c.paint()
    big = (w * 0.500, h * 0.375, s * 0.52, s * 0.42)  # middle, width, height
    if k.other:
        _blinds(k, roll, w * 0.045, h * 0.07, s * 0.36, h * 0.44, s)
    _wall(k, roll, w, h, s, big)
    if not k.other:
        k.glow(big[0], big[1], s * 0.72, GREEN, 0.30, light=True)
    _screen(k, big[0] - big[2] / 2, big[1] - big[3] / 2, big[2], big[3], "hello" if not k.other else "sorry", GREEN, roll, s, True)
    # the desk
    k.shade(cairo.LinearGradient(0, desk, 0, h), [(0, DESK), (1, DESK2)])
    c.rectangle(0, desk, w, h - desk)
    c.fill()
    k.box(0, desk, w, s * 0.005).fill(CASE3, 0.7)
    if not k.other:
        with k.at(big[0], desk + s * 0.030, 1, 0.20):
            k.glow(0, 0, s * 0.52, GREEN, 0.55, light=True)
    _keyboard(k, big[0], desk + s * 0.085, s * 0.42, s)
    if not k.other:
        _night(k, w, h, s, desk, big)
    else:
        _morning(k, roll, w, h, s, desk, big)
    k.shade(cairo.RadialGradient(w * 0.5, h * 0.45, h * 0.40, w * 0.5, h * 0.45, w * 0.68), [(0, ROOM, 0), (1, ROOM, 0.82 if not k.other else 0.20)])
    c.paint()


def _tube(k: Ink, x: float, y: float, u: float, v: float) -> str:
    b, d = u * 0.018, v * 0.022
    r = min(u, v) * 0.07
    return (f"M{x + r} {y + d}Q{x + u / 2} {y - d} {x + u - r} {y + d}Q{x + u - b * .4} {y + d * 1.4} {x + u - b} {y + r}Q{x + u + b} {y + v / 2} {x + u - b} {y + v - r}Q{x + u - b * .4} {y + v - d * 1.4} {x + u - r} {y + v - d}"
            f"Q{x + u / 2} {y + v + d} {x + r} {y + v - d}Q{x + b * .4} {y + v - d * 1.4} {x + b} {y + v - r}Q{x - b} {y + v / 2} {x + b} {y + r}Q{x + b * .4} {y + d * 1.4} {x + r} {y + d}Z")


def _screen(k: Ink, x: float, y: float, u: float, v: float, kind: str, col: str, roll, s: float, big: bool = False) -> None:
    """One terminal: x, y, u, v is its case."""
    c = k.c
    r = min(u, v) * 0.07
    k.box(x + s * 0.004, y + s * 0.006, u, v, r).fill(FIG, 0.45)
    k.box(x, y, u, v, r).fill(CASE2)
    k.box(x, y, u, v - s * 0.006, r).fill(CASE)
    k.box(x + r, y, u - 2 * r, s * 0.0025).fill(CASE3)
    m = min(u, v) * 0.085
    foot = v * 0.13
    gx, gy, gu, gv = x + m, y + m, u - 2 * m, v - m - foot
    k.box(gx - m * 0.35, gy - m * 0.35, gu + m * 0.7, gv + m * 0.7, r * 0.8).fill(CASE2)
    tube = _tube(k, gx, gy, gu, gv)
    k.svg(tube).fill(GLASS)
    dim = 1.0 if not k.other else 0.75
    k.svg(tube)
    with k.inside():
        k.shade(cairo.RadialGradient(gx + gu / 2, gy + gv / 2, 0, gx + gu / 2, gy + gv / 2, max(gu, gv) * 0.62), [(0, col, 0.20 * dim), (1, col, 0.03)])
        c.paint()
        _content(k, gx + gu * 0.07, gy + gv * 0.08, gu * 0.86, gv * 0.84, kind, col, roll, dim)
        step = max(1.6, s * 0.0030)
        n = int(gv / step)
        for i in range(n):
            c.rectangle(gx, gy + i * step, gu, step * 0.34)
        k.fill(GLASS, 0.30)
        k.svg(f"M{gx} {gy}L{gx + gu * .52} {gy}Q{gx + gu * .24} {gy + gv * .30} {gx + gu * .10} {gy + gv}L{gx} {gy + gv}Z").fill("#ffffff", 0.05 if not k.other else 0.10)
    if not k.other:
        with k.adding():
            k.svg(tube).stroke(col, s * 0.0030, 0.35)
    k.box(x + u - m - s * 0.014, y + v - foot * 0.46, s * 0.012, s * 0.006).fill(col if not k.other else AMBER)
    for i in range(4 if not big else 9):
        k.box(x + m + i * s * 0.008, y + v - foot * 0.52, s * 0.0036, s * 0.011).fill(CASE2)


def _content(k: Ink, x: float, y: float, u: float, v: float, kind: str, col: str, roll, a: float) -> None:
    k.round()
    if kind in ("hello", "sorry"):
        q = u / 46
        d, _ = dots("10 REM NIGHT SHIFT" if kind == "hello" else "PRINTER: ON FIRE?", x, y + q, q * 0.56)
        k.svg(d).fill(col, 0.75 * a)
        d, _ = dots("RUN" if kind == "hello" else "PRINTER: NO.", x, y + q * 5.4, q * 0.56)
        k.svg(d).fill(col, 0.75 * a)
        text = "HELLO?" if kind == "hello" else "SORRY."
        z = u * 0.94 / 23
        d, long = dots(text, x + (u - z * 23) / 2, y + v * 0.36, z)
        if a == 1.0:
            k.svg(d).stroke(col, z * 1.6, 0.16)
        k.svg(d).fill(k.mix(col, "#ffffff", 0.35), a)
        k.box(x, y + v - q * 3.4, q * 1.7, q * 2.8).fill(col, a)
        return
    if kind == "text":
        n = 9
        for j in range(n):
            q, at = v / n, 0.0 if roll() < 0.6 else 0.10
            while at < 0.55 + 0.4 * roll():
                far = 0.05 + 0.16 * roll()
                k.box(x + u * at, y + j * q, min(u * far, u * (1 - at)), q * 0.52)
                at += far + 0.035
        k.fill(col, 0.85 * a)
    elif kind == "wave":
        for i in range(61):
            q = i / 60
            yy = y + v * (0.5 - 0.40 * math.sin(q * TAU * 2.5) * math.exp(-((q - 0.5) * 2.4) ** 2))
            (k.c.line_to if i else k.c.move_to)(x + u * q, yy)
        k.stroke(col, u * 0.018, a)
        k.line(x, y + v / 2, x + u, y + v / 2).line(x + u / 2, y, x + u / 2, y + v).stroke(col, u * 0.005, 0.4 * a)
    elif kind == "radar":
        r, cx, cy = min(u, v) * 0.5, x + u / 2, y + v / 2
        for q in (1, 0.66, 0.33):
            k.dot(cx, cy, r * q).stroke(col, u * 0.006, 0.6 * a)
        k.line(cx - r, cy, cx + r, cy).line(cx, cy - r, cx, cy + r).stroke(col, u * 0.005, 0.45 * a)
        for i in range(16):
            k.c.move_to(cx, cy)
            k.c.arc(cx, cy, r, -1.0 - i * 0.055, -0.945 - i * 0.055)
            k.c.close_path()
            k.fill(col, 0.55 * a * (1 - i / 16))
        for b, z in ((0.5, 0.6), (2.6, 0.8), (-1.6, 0.42)):
            k.box(cx + math.cos(b) * r * z, cy + math.sin(b) * r * z, u * 0.035, u * 0.035).fill(col, a)
    elif kind == "bars":
        n = 9
        for i in range(n):
            tall = int((0.25 + 0.75 * roll()) * 8)
            for j in range(tall):
                k.box(x + u * i / n, y + v - (j + 1) * v / 8, u / n * 0.74, v / 8 * 0.72)
        k.fill(col, 0.9 * a)
    elif kind == "stars":
        for _ in range(38):
            b, z = roll() * TAU, roll()
            k.box(x + u / 2 + math.cos(b) * u * 0.5 * z, y + v / 2 + math.sin(b) * v * 0.5 * z, u * 0.008 + u * 0.02 * z, u * 0.008 + u * 0.02 * z)
        k.fill(col, 0.95 * a)
    elif kind == "maze":
        z = u / 12
        for i in range(12):
            for j in range(int(v / z)):
                if roll() < 0.5:
                    k.line(x + i * z, y + j * z, x + (i + 1) * z, y + (j + 1) * z)
                else:
                    k.line(x + (i + 1) * z, y + j * z, x + i * z, y + (j + 1) * z)
        k.stroke(col, z * 0.24, 0.9 * a)
    elif kind == "pong":
        k.box(x, y + v * 0.20, u * 0.035, v * 0.30).box(x + u * 0.965, y + v * 0.46, u * 0.035, v * 0.30).box(x + u * 0.62, y + v * 0.52, u * 0.045, u * 0.045)
        for i in range(7):
            k.box(x + u * 0.49, y + v * i / 7, u * 0.02, v * 0.075)
        k.fill(col, a)
        for q, ch in ((0.30, "4"), (0.62, "2")):
            d, _ = dots(ch, x + u * q, y + v * 0.02, u * 0.030)
            k.svg(d).fill(col, a)
    elif kind == "globe":
        r, cx, cy = min(u, v) * 0.48, x + u / 2, y + v / 2
        for q in (1, 0.62, 0.22):
            k.oval(cx, cy, r * q, r).stroke(col, u * 0.010, a)
        for q in (-0.55, 0, 0.55):
            z = math.sqrt(1 - q * q)
            k.line(cx - r * z, cy + r * q, cx + r * z, cy + r * q).stroke(col, u * 0.010, a)
    elif kind == "hills":
        for j in range(8):
            for i in range(41):
                q = i / 40
                yy = y + v * (0.35 + j * 0.085) - v * 0.26 * math.exp(-((q - 0.5) * (4.4 + (j % 3))) ** 2) * (0.5 + 0.5 * math.sin(q * 26 + j * 1.9)) - v * 0.02 * math.sin(q * 40 + j)
                (k.c.line_to if i else k.c.move_to)(x + u * q, yy)
            k.stroke(col, u * 0.010, a)
    else:
        rows = FACE[kind]
        z = min(u / (rows.index("/") + 2), v / (rows.count("/") + 3))
        k.svg(pixels(rows, x + (u - rows.index("/") * z) / 2, y + (v - (rows.count("/") + 1) * z) / 2, z)).fill(col, a)


def _wall(k: Ink, roll, w: float, h: float, s: float, big: tuple[float, float, float, float]) -> None:
    """Shelves full of machines, around the large one."""
    kinds = ["text", "wave", "radar", "bars", "maze", "stars", "pong", "globe", "hills", "invader", "ghost", "heart", "rocket", "smile", "text", "bars"]
    cols = [GREEN, AMBER, GREEN, CYAN, GREEN, WHITE, AMBER, GREEN, PINK, GREEN, CYAN, RED, AMBER]
    n = int(roll() * 9)
    for row, (foot, high) in enumerate(((h * 0.240, h * 0.185), (h * 0.500, h * 0.205), (h * 0.775, h * 0.215))):
        k.box(0, foot, w, s * 0.012).fill(SHELF)
        k.box(0, foot + s * 0.012, w, s * 0.016).fill(FIG, 0.35)
        x = -s * 0.03
        while x < w:
            u = high * (0.95 + 0.50 * roll())
            v = high * (0.82 + 0.18 * roll())
            hidden = x + u > big[0] - big[2] * 0.56 and x < big[0] + big[2] * 0.56 and row != 0
            window = k.other and x < w * 0.045 + s * 0.40 and row < 2
            if row == 0 and abs(x + u / 2 - big[0]) < big[2] * 0.40:
                v *= 0.86
            if not hidden and not window:
                if roll() < 0.14:  # a tape drive
                    k.box(x, foot - high, u * 0.8, high, s * 0.004).fill(CASE)
                    for q in (0.28, 0.70):
                        yy = foot - high + high * q
                        k.dot(x + u * 0.40, yy, high * 0.185).fill(CASE2)
                        k.dot(x + u * 0.40, yy, high * 0.150).fill(CASE3)
                        for a in range(3):
                            k.dot(x + u * 0.40 + math.cos(a * 2.1 + n) * high * 0.085, yy + math.sin(a * 2.1 + n) * high * 0.085, high * 0.038).fill(CASE2)
                        k.dot(x + u * 0.40, yy, high * 0.03).fill(FIG)
                    for i in range(6):
                        k.box(x + u * 0.05, foot - high * (0.86 - i * 0.13), high * 0.03, high * 0.03).fill((GREEN, AMBER, RED)[i % 3] if roll() < 0.7 else CASE2)
                    u *= 0.8
                else:
                    kind, col = kinds[n % len(kinds)], cols[n % len(cols)]
                    if not k.other:
                        k.glow(x + u / 2, foot - v * 0.55, u * 0.95, col, 0.20, light=True)
                    _screen(k, x, foot - v, u, v, kind, col, roll, s)
                    n += 1
            x += u + s * (0.008 + 0.014 * roll())


def _keyboard(k: Ink, x: float, y: float, u: float, s: float) -> None:
    v = u * 0.21
    k.svg(f"M{x - u * .47} {y - v / 2}L{x + u * .47} {y - v / 2}L{x + u * .53} {y + v / 2}L{x - u * .53} {y + v / 2}Z").fill(CASE)
    k.box(x - u * 0.53, y + v / 2, u * 1.06, s * 0.010).fill(CASE2)
    for j in range(4):
        q = (j + 0.7) / 4.6
        wide = u * (0.90 + 0.10 * q)
        n = 15
        for i in range(n):
            if j == 3 and 4 <= i <= 9:
                if i == 4:
                    k.box(x - wide / 2 + wide * i / n, y - v / 2 + v * q - v * 0.07, wide * 5.8 / n, v * 0.15, s * 0.002).fill(CASE3)
                continue
            col = CASE3 if 0 < i < n - 1 else AMBER if j == 0 else CASE2
            k.box(x - wide / 2 + wide * i / n, y - v / 2 + v * q - v * 0.07, wide / n * 0.80, v * 0.15, s * 0.002).fill(col)


def _night(k: Ink, w: float, h: float, s: float, desk: float, big: tuple[float, float, float, float]) -> None:
    x, y, u = w * 0.655, h * 1.02, s * 0.66
    with k.at(x, y, u):  # the operator, from behind, no longer leaning back
        k.round()
        k.svg("M-.30 0C-.30 -.22 -.27 -.36 -.10 -.41L.10 -.41C.27 -.36 .30 -.22 .30 0Z").fill(FIG)
        k.svg("M-.055 -.44L.055 -.44L.075 -.38L-.075 -.38Z").fill(FIG)
        k.svg("M-.115 -.55C-.12 -.67 -.06 -.715 0 -.715C.06 -.715 .12 -.67 .115 -.55C.11 -.48 .06 -.435 0 -.435C-.06 -.435 -.11 -.48 -.115 -.55Z").fill(FIG)
        k.svg("M-.12 -.56C-.14 -.76 .14 -.76 .12 -.56").stroke(CASE3, 0.022)
        k.box(-0.145, -0.60, 0.048, 0.110, 0.02).box(0.097, -0.60, 0.048, 0.110, 0.02).fill(CASE3)
        k.svg("M-.30 -.02C-.30 -.22 -.27 -.36 -.10 -.41L-.072 -.395M-.115 -.54C-.12 -.67 -.06 -.715 0 -.715C.025 -.715 .05 -.71 .07 -.695").stroke(GREEN, 0.008, 0.95)
        k.svg("M-.24 0L-.24 -.20Q-.24 -.26 -.18 -.26L.18 -.26Q.24 -.26 .24 -.20L.24 0Z").fill(CASE2)  # the chair
        k.svg("M-.24 0L-.24 -.20Q-.24 -.26 -.18 -.26L.18 -.26").stroke(GREEN, 0.006, 0.7)
    # the cat has known for years
    cx, cy, q = big[0] - big[2] * 0.355, big[1] - big[3] / 2 + s * 0.004, s * 0.155
    with k.at(cx, cy, -q, q):
        k.round()
        k.svg("M.38 -.06C.62 -.02 .64 .22 .56 .44C.54 .52 .60 .56 .66 .52").stroke(CAT, 0.085)
        k.svg("M-.42 0C-.50 -.22 -.28 -.42 0 -.42C.26 -.42 .46 -.26 .44 0Z").fill(CAT)
        k.svg("M-.46 -.24C-.50 -.34 -.48 -.42 -.46 -.48L-.46 -.68L-.32 -.58Q-.24 -.60 -.16 -.58L-.02 -.68L-.02 -.46C.02 -.30 -.10 -.18 -.24 -.18C-.34 -.18 -.42 -.20 -.46 -.24Z").fill(CAT)
        for d in (-1, 1):
            k.oval(-0.24 + d * 0.10, -0.39, 0.050, 0.042).fill(AMBER)
            k.oval(-0.24 + d * 0.10, -0.39, 0.012, 0.040).fill(FIG)
        k.svg("M-.42 0C-.50 -.22 -.28 -.42 0 -.42C.26 -.42 .46 -.26 .44 0").stroke(GREEN, 0.012, 0.55)
    # cold coffee, and the manual that does not mention this
    mx = w * 0.300
    with k.at(mx, desk + s * 0.072, s * 0.062):
        k.oval(0, 0, 0.8, 0.12).fill(FIG, 0.5)
        k.dot(-0.58, -0.52, 0.26).stroke(CASE3, 0.13)
        k.box(-0.5, -1.02, 1.0, 1.02, 0.10).fill(CASE3)
        k.box(-0.5, -0.72, 1.0, 0.14).fill(GREEN, 0.75)
    for i, (dx, col) in enumerate(((0.0, CASE3), (0.012, AMBER), (-0.006, CASE))):
        k.box(w * 0.775 + s * dx, desk + s * (0.072 - i * 0.021), s * 0.185, s * 0.020, s * 0.003).fill(col)
        k.box(w * 0.775 + s * dx + s * 0.012, desk + s * (0.0755 - i * 0.021), s * 0.052, s * 0.004).fill(FIG, 0.6)


def _sheet(k: Ink, pts: list[tuple[float, float]], wide: float, lean: tuple[float, float], s: float, a: float = 1.0) -> None:
    """Endless paper along a line; ``lean`` is the way across it."""
    lx, ly = lean[0] * wide, lean[1] * wide
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        k.poly(p, q, (q[0] + lx, q[1] + ly), (p[0] + lx, p[1] + ly)).fill(SHEET if i % 2 else BAND)
        k.poly(p, q, (q[0] + lx, q[1] + ly), (p[0] + lx, p[1] + ly)).stroke(SHEET if i % 2 else BAND, s * 0.0008)
        if i % 2:
            for z, far in ((0.12, 0.34), (0.52, 0.26)):
                mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
                k.line(mx + lx * z, my + ly * z, mx + lx * (z + far), my + ly * (z + far)).stroke(FIG, s * 0.0022, 0.55)
    for z in (0.04, 0.96):
        k.c.new_path()
        for i, p in enumerate(pts):
            (k.c.line_to if i else k.c.move_to)(p[0] + lx * z, p[1] + ly * z)
        k.c.set_dash([s * 0.002, s * 0.007])
        k.stroke(FIG, s * 0.0034, 0.5)
        k.c.set_dash([])


def _morning(k: Ink, roll, w: float, h: float, s: float, desk: float, big: tuple[float, float, float, float]) -> None:
    px, py = w * 0.800, desk + s * 0.050
    # out of the printer, over the screen, over the desk, onto the floor
    way = [(px - s * 0.02 - s * 0.012 * i + math.sin(i * 0.5) * s * 0.012, py - s * 0.150 - s * 0.45 * math.sin(i / 26 * math.pi) * (1 - i / 60)) for i in range(27)]
    _sheet(k, way, s * 0.17, (0.98, 0.10), s)
    with k.at(px + s * 0.075, py, s * 0.36):  # it is very sorry
        k.oval(0, 0.02, 0.62, 0.05).fill(FIG, 0.25)
        k.svg("M-.52 -.02L-.48 -.34Q-.47 -.40 -.40 -.40L.40 -.40Q.47 -.40 .48 -.34L.52 -.02Z").fill(CASE)
        k.svg("M-.50 -.18L.50 -.18L.52 -.02L-.52 -.02Z").fill(CASE2)
        k.box(-0.38, -0.415, 0.76, 0.045, 0.01).fill(FIG)
        for i, col in enumerate((RED, AMBER, GREEN)):
            k.dot(0.30 + i * 0.065, -0.10, 0.018).fill(col)
        k.box(-0.40, -0.125, 0.30, 0.045, 0.01).fill(CASE3)
    # and it has settled everywhere
    for bx, by, u, n in ((w * 0.060, h * 0.985, s * 0.30, 11), (w * 0.215, h * 0.995, s * 0.24, 6), (w * 0.640, h * 0.995, s * 0.26, 7), (w * 0.900, h * 1.000, s * 0.30, 9)):
        for i in range(n):
            off = (roll() - 0.5) * s * 0.018
            k.svg(f"M{bx - u / 2 + off} {by - i * s * .013}L{bx + u / 2 + off} {by - i * s * .013}L{bx + u / 2 + off + s * .022} {by - i * s * .013 - s * .017}L{bx - u / 2 + off + s * .022} {by - i * s * .013 - s * .017}Z").fill(BAND if i % 2 else SHEET)
            k.line(bx - u / 2 + off, by - i * s * 0.013, bx + u / 2 + off, by - i * s * 0.013).stroke(FIG, s * 0.0010, 0.35)
    fall = [(w * 0.330 + math.sin(i * 0.45) * s * 0.020, desk + s * 0.012 + i * s * 0.015) for i in range(15)]
    _sheet(k, fall, s * 0.16, (0.99, 0.02), s)
    # somebody is in there
    ox, oy = w * 0.690, h * 0.985
    with k.at(ox, oy, s * 0.40):
        k.round()
        skin, shirt = "#c98f66", "#5b8fa8"
        k.svg("M-.30 .04C-.30 -.22 -.20 -.34 0 -.34C.20 -.34 .30 -.22 .30 .04Z").fill(shirt)
        k.line(-0.22, -0.20, -0.36, -0.42).line(0.22, -0.20, 0.38, -0.40).stroke(shirt, 0.085)
        k.dot(-0.375, -0.455, 0.045).dot(0.395, -0.435, 0.045).fill(skin)
        k.dot(0, -0.47, 0.135).fill(skin)
        k.svg("M-.14 -.47C-.16 -.66 .16 -.66 .14 -.46C.10 -.55 -.04 -.56 -.06 -.52C-.08 -.55 -.12 -.52 -.14 -.47Z").fill(FIG)
        k.dot(-0.052, -0.465, 0.034).dot(0.052, -0.465, 0.034).stroke(FIG, 0.012)
        k.line(-0.018, -0.465, 0.018, -0.465).stroke(FIG, 0.012)
        k.dot(-0.052, -0.462, 0.010).dot(0.052, -0.462, 0.010).fill(FIG)
        k.oval(0, -0.395, 0.022, 0.028).fill(FIG)
        for i, (dx, dy, a) in enumerate(((-0.50, -0.60, -0.5), (0.52, -0.58, 0.45), (0.0, -0.74, 0.1))):  # thrown
            with k.at(dx, dy, turn=a):
                k.box(-0.10, -0.065, 0.20, 0.13).fill(SHEET)
                k.box(-0.10, -0.02, 0.20, 0.04).fill(BAND)
    for i in range(5):
        k.svg(f"M{ox - s * .20 + i * s * .08} {h}L{ox - s * .17 + i * s * .08} {h - s * (.075 + .03 * (i % 2))}L{ox - s * .08 + i * s * .08} {h - s * .055}L{ox - s * .10 + i * s * .08} {h}Z").fill(SHEET if i % 2 else BAND)
    # warm, dry, and it hums
    with k.at(big[0] - big[2] * 0.22, big[1] - big[3] / 2 + s * 0.006, s * 0.155):
        k.svg("M.40 -.05C.60 0 .66 .16 .60 .32").stroke(CAT, 0.10)
        k.svg("M-.62 0C-.66 -.22 -.36 -.36 -.02 -.34C.30 -.34 .52 -.22 .50 0Z").fill(CAT)
        k.svg("M-.78 -.08C-.80 -.18 -.76 -.24 -.75 -.28L-.76 -.44L-.64 -.36Q-.56 -.38 -.48 -.36L-.36 -.43L-.38 -.26C-.34 -.12 -.42 -.01 -.57 0C-.68 0 -.76 -.02 -.78 -.08Z").fill(CAT)
        k.svg("M-.70 -.17Q-.655 -.13 -.61 -.17M-.53 -.17Q-.485 -.13 -.44 -.17M-.16 -.33Q-.18 -.24 -.12 -.18M.02 -.34Q0 -.24 .06 -.18M.20 -.32Q.18 -.24 .24 -.18").stroke(FIG, 0.028, 0.75)


def _blinds(k: Ink, roll, x: float, y: float, u: float, v: float, s: float) -> None:
    k.box(x - s * 0.012, y - s * 0.012, u + s * 0.024, v + s * 0.024).fill(CASE3)
    k.box(x, y, u, v).fill(SKY)
    k.box(x, y, u, v)
    with k.inside():
        k.shade(cairo.LinearGradient(0, y, 0, y + v), [(0, SKY), (1, "#fff3d0")])
        k.c.paint()
        k.dot(x + u * 0.66, y + v * 0.56, s * 0.045).fill("#ffffff")
        for i in range(6):
            a = x + u * i / 6
            k.box(a, y + v * (0.62 + 0.16 * roll()), u / 6 * 0.94, v).fill(k.mix(SKY, FIG, 0.28))
    n = 14
    for i in range(n):
        k.box(x - s * 0.006, y + v * i / n * 0.62, u + s * 0.012, v / n * 0.62 * 0.42).fill(CASE3)
    for q in (0.2, 0.8):
        k.line(x + u * q, y, x + u * q, y + v * 0.62).stroke(CASE2, s * 0.0018)
    k.box(x - s * 0.024, y + v + s * 0.010, u + s * 0.048, s * 0.012).fill(CASE3)
