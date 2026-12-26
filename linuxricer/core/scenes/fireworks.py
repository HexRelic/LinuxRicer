"""New Year's Eve over a bay: real kinds of fireworks, their light on the water,
people on a pier, and somebody who writes the new year in the air with a sparkler.
In a light palette it is the first morning of the year, and the shells are the kind
made for daylight, which leave colours instead of light.
"""

from __future__ import annotations

import math
import time

import cairo

from .ink import TAU, Ink, dice

STYLE = ("fireworks", "Fireworks over the bay")
HOME, LATE = "New Year", "New Year's Day"
GOLD, PINK, GREEN, BLUE, VIOLET, WHITE = "#ffd45e", "#ff5f8f", "#52e08a", "#6aa8ff", "#d58bff", "#fff6df"
NIGHT = "#040d18"
OTHER = {
    "light": "day", GOLD: "#f0a51e", PINK: "#f0427f", GREEN: "#17a869", BLUE: "#2f7df0", VIOLET: "#9a4fe0", WHITE: "#fffaf0", NIGHT: "#22335a",
    "#040c1c": "#7fb2ea", "#0a1d3a": "#b3d3f4", "#17335a": "#f6e3dc", "#2b4a72": "#ffe0ae", "#e6efff": "#ffffff", "#14294a": "#93add0", "#0b1a33": "#7390bb", "#071223": "#4c6797",
    "#1c3a5e": "#f6d9c4", "#0d2340": "#a9c9e8", "#050f1e": "#6c98c8", "#5f86b5": "#ffffff", "#a03f7a": "#ffd0a0", "#3b4f86": "#ffffff", "#9fb4d0": "#4c6797"}
# one stroke per digit, in a box of 10 by 16
DIGITS = {
    "0": "M5 0 C0 0 0 16 5 16 C10 16 10 0 5 0", "1": "M1.5 4 L5.5 0 L5.5 16", "2": "M0.8 4 C1 -1.6 9.4 -1.4 9 4.4 C8.6 8.6 1.6 11.6 0.6 16 L9.6 16",
    "3": "M1 1.8 C4 -1.4 9 0 8.6 4 C8.3 7 5 7.4 4 7.4 C7 7.4 9.8 9 9.4 12.2 C9 16.8 2.6 17.2 0.6 13.4", "4": "M7 16 L7 0 L0.4 11 L9.8 11",
    "5": "M9 0 L2 0 L1.2 7 C5 4.6 9.8 6.6 9.4 11 C9 16.6 2.4 17.2 0.6 13.6", "6": "M8 0.4 C3 3 0.4 7 0.6 11.4 C0.8 17.4 9.4 17.4 9.4 11.4 C9.4 6 2.4 6 1 10.4",
    "7": "M0.6 0 L9.4 0 C6.4 5 4.6 10 4 16", "8": "M5 7.4 C0.4 6 1.4 0 5 0 C8.6 0 9.6 6 5 7.4 C-0.8 9.4 0.4 16 5 16 C9.6 16 10.8 9.4 5 7.4",
    "9": "M9 5 C8.6 10 1 10 0.8 5 C0.8 -1.6 9.2 -1.6 9.2 5 C9.2 9 7 13 4 16"}


def year() -> int:
    """The year to wish for: from December on, the next one."""
    now = time.localtime()
    return now.tm_year + (now.tm_mon == 12)


def draw(k: Ink, w: int, h: int, seed: int = 0) -> None:
    roll, s, c = dice(1231 + seed * 101), min(w, h), k.c
    hz = h * 0.735  # where the water begins
    k.shade(cairo.LinearGradient(0, 0, 0, hz), [(0, "#040c1c"), (0.45, "#0a1d3a"), (0.8, "#17335a"), (1, "#2b4a72")])
    c.paint()
    for _ in range(170):
        x, y = roll() * w, roll() ** 1.5 * hz * 0.8
        k.dot(x, y, s * (0.0005 + roll() ** 3 * 0.0013)).fill("#e6efff", 0.15 + roll() * 0.55)

    shows = [  # where, how big, which kind, colours from the inside out
        (0.70, 0.25, 0.30, "chrysanthemum", (WHITE, GOLD, PINK)), (0.40, 0.17, 0.165, "peony", (WHITE, PINK, VIOLET)),
        (0.135, 0.25, 0.23, "willow", (WHITE, GOLD, GOLD)), (0.93, 0.42, 0.13, "peony", (WHITE, GREEN, BLUE)),
        (0.50, 0.43, 0.10, "ring", (WHITE, BLUE, BLUE)), (0.30, 0.45, 0.075, "crossette", (WHITE, GREEN, GREEN)),
        (0.93, 0.10, 0.09, "crossette", (WHITE, VIOLET, VIOLET))]
    # smoke of the ones before, lit by the ones that burn now
    for x, y, r, _kind, (_a, col, tip) in shows:
        k.glow(w * x, h * y, s * r * 1.9, tip, 0.26, light=True)
        for _ in range(9):
            a, d = roll() * TAU, roll() ** 0.6 * r * 1.15 * s
            k.glow(w * x + math.cos(a) * d + s * 0.03, h * y + math.sin(a) * d * 0.7 + s * 0.02, s * r * (0.25 + roll() * 0.4), k.mix(tip, "#a03f7a" if tip == GOLD else "#3b4f86", 0.45),
                   0.13, light=True)
    k.round()
    with k.adding():
        for x, y, r, kind, cols in shows:
            _burst(k, roll, w * x, h * y, s * r, kind, cols, s)
        for x, top, lean in ((0.585, 0.33, 0.012), (0.80, 0.52, -0.01), (0.245, 0.60, 0.008)):  # on their way up
            _comet(k, roll, w * x, hz, h * top, w * lean, s)

    _coast(k, roll, w, h, hz, s)
    _water(k, roll, w, h, hz, s, shows)
    _people(k, roll, w, h, s)


# --------------------------------------------------------------- fireworks
def _trail(k: Ink, pts: list[tuple[float, float]], cols: tuple[str, str, str], width: float, a: float, fade: bool) -> None:
    """The path of one star: thin and faint where it was, bright where it is. ``fade``: the other way round."""
    n = len(pts) - 1
    for i in range(n):
        t = (i + 0.5) / n
        col = k.mix(cols[0], cols[1], min(1.0, t * 2.6)) if t < 0.5 else k.mix(cols[1], cols[2], (t - 0.5) * 2)
        bright = (1 - t) ** 0.7 if fade else 0.3 + 0.7 * t ** 1.4
        k.line(*pts[i], *pts[i + 1]).stroke(col, width * (0.45 + 0.75 * (1 - t if fade else t)), a * bright)


def _burst(k: Ink, roll, x: float, y: float, r: float, kind: str, cols: tuple[str, str, str], s: float) -> None:
    pen = max(0.6, s * 0.0021)

    def path(a: float, reach: float, fall: float, start: float = 0.0, n: int = 9) -> list[tuple[float, float]]:
        out = []
        for i in range(n + 1):
            t = start + (1 - start) * i / n
            d = (1 - math.exp(-2.6 * t)) / (1 - math.exp(-2.6)) * reach
            out.append((x + math.cos(a) * d, y + math.sin(a) * d + fall * t * t))
        return out

    def head(p: tuple[float, float], col: str, size: float = 1.0) -> None:
        k.glow(*p, pen * 5 * size, col, 0.5)
        k.dot(*p, pen * 0.95 * size).fill(WHITE)
    if kind == "chrysanthemum":
        for ring, count in ((1.0, 64), (0.72, 42), (0.42, 26)):
            for i in range(count):
                a, reach = (i + roll() * 0.55) / count * TAU, r * ring * (0.93 + roll() * 0.1)
                pts = path(a, reach, r * 0.13 * ring, 0.07)
                _trail(k, pts, cols, pen * 1.15, 1.0, False)
                head(pts[-1], cols[2] if ring == 1.0 else cols[1], 0.9 if ring == 1.0 else 0.65)
    elif kind == "peony":
        for ring, count in ((1.0, 46), (0.78, 36), (0.54, 26), (0.28, 13)):
            for i in range(count):
                a, reach = (i + roll() * 0.4 + ring) / count * TAU, r * ring * (0.95 + roll() * 0.07)
                pts = path(a, reach, r * 0.08, 0.62, 3)
                _trail(k, pts, (cols[1], cols[1], cols[2] if ring > 0.6 else cols[1]), pen * 1.1, 0.8, False)
                head(pts[-1], cols[2] if ring > 0.6 else cols[1])
    elif kind == "willow":
        for i in range(72):
            a = (i + roll() * 0.7) / 72 * TAU
            pts = path(a, r * (0.55 + roll() * 0.42), r * (0.75 + roll() * 0.55), 0.03, 14)
            _trail(k, pts, cols, pen * 0.95, 0.85, True)
            for _ in range(5):  # it glitters while it falls
                p = pts[4 + int(roll() * 10)]
                k.dot(p[0] + (roll() - 0.5) * pen * 4, p[1] + (roll() - 0.5) * pen * 4, pen * (0.3 + roll() * 0.4)).fill(WHITE, 0.4 + roll() * 0.6)
    elif kind == "ring":
        for i in range(30):
            a = i / 30 * TAU
            head((x + math.cos(a) * r - math.sin(a) * r * 0.10, y + math.sin(a) * r * 0.36 + math.cos(a) * r * 0.34), cols[1], 0.9)
        for i in range(26):
            a, d = roll() * TAU, r * 0.42 * math.sqrt(roll())
            head((x + math.cos(a) * d, y + math.sin(a) * d), GOLD, 0.8)
    else:  # crossette: every star breaks into four
        for i in range(9):
            a = (i + 0.3) / 9 * TAU
            pts = path(a, r * 0.72, r * 0.05, 0.1, 6)
            _trail(k, pts, cols, pen * 0.8, 0.6, False)
            px, py = pts[-1]
            for j in range(4):
                b = a + math.pi / 4 + j * math.pi / 2
                end = (px + math.cos(b) * r * 0.3, py + math.sin(b) * r * 0.3)
                k.line(px, py, *end).stroke(cols[1], pen * 0.8, 0.8)
                head(end, cols[1], 0.75)
    k.glow(x, y, r * 0.42, cols[1], 0.75)
    k.glow(x, y, r * 0.16, WHITE, 0.95)


def _comet(k: Ink, roll, x: float, y0: float, y1: float, lean: float, s: float) -> None:
    n = 26
    for i in range(n):
        t, u = i / n, (i + 1) / n
        k.line(x + lean * t * t, y0 + (y1 - y0) * t, x + lean * u * u, y0 + (y1 - y0) * u).stroke(GOLD, s * 0.0024 * (0.3 + t), 0.03 + 0.8 * t ** 2.2)
        for _ in range(2):
            k.dot(x + lean * t * t + (roll() - 0.5) * s * 0.012, y0 + (y1 - y0) * t + roll() * s * 0.02, s * 0.0009).fill(GOLD, 0.8 * t)
    k.glow(x + lean, y1, s * 0.022, GOLD, 0.8)
    k.dot(x + lean, y1, s * 0.0035).fill(WHITE)


# ------------------------------------------------------------- land and sea
def _coast(k: Ink, roll, w: int, h: int, hz: float, s: float) -> None:
    c = k.c

    def ridge(top: float, amp: float, f: float, ph: float, col: str) -> None:
        c.move_to(0, hz)
        x, step = 0.0, max(2.0, s / 180)
        while x <= w + step:
            c.line_to(x, hz - top - (math.sin(x / s * f + ph) + 0.45 * math.sin(x / s * f * 2.7 + ph)) * amp)
            x += step
        c.line_to(w, hz)
        k.fill(col)
    ridge(s * 0.062, s * 0.032, 1.9, 0.4, "#14294a")
    ridge(s * 0.026, s * 0.016, 3.1, 2.2, "#0b1a33")
    lights, x = [], 0.0
    while x < w:  # the town along the water
        bw, bh = s * (0.012 + roll() * 0.026), s * (0.012 + roll() ** 2 * 0.05)
        k.box(x, hz - bh, bw, bh + 1).fill("#071223")
        for _ in range(1 + int(bh / s * 90)):
            lights.append((x + bw * (0.2 + 0.6 * roll()), hz - bh * (0.12 + 0.75 * roll()), roll()))
        x += bw * (0.9 + roll() * 0.35)
    for x, y, q in lights:
        k.box(x, y, s * 0.0022, s * 0.0026).fill(GOLD if q < 0.72 else WHITE if q < 0.9 else PINK, 0.55 + 0.45 * q)
    # the clock tower: a minute to go
    tx, tw, th = w * 0.605, s * 0.022, s * 0.135
    k.box(tx - tw / 2, hz - th, tw, th).fill("#071223")
    k.box(tx - tw * 0.66, hz - th, tw * 1.32, tw * 0.16).box(tx - tw * 0.66, hz - th + tw * 1.3, tw * 1.32, tw * 0.12)
    k.poly((tx - tw * 0.6, hz - th), (tx, hz - th - tw * 1.7), (tx + tw * 0.6, hz - th)).fill("#071223")
    cy = hz - th + tw * 0.72
    k.glow(tx, cy, tw * 1.9, GOLD, 0.45, light=True)
    k.dot(tx, cy, tw * 0.42).fill(WHITE)
    k.line(tx, cy, tx, cy - tw * 0.24).stroke("#071223", tw * 0.08)
    k.line(tx, cy, tx - tw * 0.035, cy - tw * 0.36).stroke("#071223", tw * 0.05)


def _water(k: Ink, roll, w: int, h: int, hz: float, s: float, shows: list) -> None:
    c = k.c
    k.box(0, hz, w, h - hz)
    k.shade(cairo.LinearGradient(0, hz, 0, h), [(0, "#1c3a5e"), (0.25, "#0d2340"), (1, "#050f1e")])
    c.fill()
    deep = h - hz
    with k.adding():
        for x, y, r, _kind, (_in, col, tip) in shows:  # each one, broken up by the waves
            n = int(330 * (0.5 + r * 2))
            for _ in range(n):
                t = roll() ** 1.35
                spread = s * r * (0.35 + 0.75 * t)
                dx = (roll() + roll() + roll() - 1.5) / 1.5 * spread
                long = s * (0.007 + 0.05 * t) * (0.4 + roll())
                c.move_to(w * x + dx - long, hz + deep * t)
                k.quad(w * x + dx, hz + deep * t + s * 0.002 * (roll() - 0.3), w * x + dx + long, hz + deep * t)
                k.stroke(col if roll() < 0.5 else tip, s * (0.0012 + 0.0032 * t), (0.8 - 0.35 * t) * max(0.0, 1 - abs(dx) / spread / 1.1) * min(1.0, 0.6 + r * 2))
        for _ in range(int(w / s * 34)):  # and the town
            x, l = roll() * w, deep * (0.03 + roll() * 0.13)
            k.line(x, hz + deep * 0.012, x, hz + l).stroke(GOLD, s * 0.0016, 0.08 + roll() * 0.18)
    k.line(0, hz, w, hz).stroke("#5f86b5", s * 0.0012, 0.5)


# ------------------------------------------------------------------ people
def _people(k: Ink, roll, w: int, h: int, s: float) -> None:
    c = k.c

    def person(x: float, u: float, arm: str = "", hat: int = 0, up: float = 0.0, light: str = GOLD) -> None:
        """Seen from behind, looking up. ``u``: a hundredth of their height."""
        with k.at(x, h + u * 6 - up, u):
            if arm in ("up", "both"):
                k.svg("M10 -72 C16 -84 20 -96 23 -112").stroke(NIGHT, 8)
            if arm == "both":
                k.svg("M-10 -72 C-17 -84 -21 -94 -25 -110").stroke(NIGHT, 8)
            if arm == "phone":
                k.svg("M10 -70 C18 -76 18 -88 15 -98").stroke(NIGHT, 7.5)
            k.svg("M-23 0 C-25 -34 -24 -62 -17 -72 C-11 -79 11 -79 17 -72 C24 -62 25 -34 23 0Z").fill(NIGHT, keep=False)
            k.box(-5, -84, 10, 12).fill(NIGHT)
            k.oval(1, -92, 10.5, 12.5, 0.12).fill(NIGHT)
            if hat == 1:  # a paper cone
                k.poly((-9, -98), (4, -124), (11, -99)).fill(light)
                k.dot(4, -125, 3).fill(WHITE)
            elif hat == 2:  # a bun
                k.dot(-3, -106, 6).fill(NIGHT)
            elif hat == 3:  # a woollen hat
                k.svg("M-11 -95 C-12 -110 14 -111 12.5 -95Z").fill(NIGHT)
                k.dot(1, -108, 3.6).fill(NIGHT)
            k.svg("M-9.5 -94 C-9 -106 9 -107 11 -95").stroke(light, 1.5, 0.8)  # the light of the sky on them
            k.svg("M-19.5 -66 C-17 -74 -11 -77 -6 -77.6").stroke(light, 1.5, 0.65)
            k.svg("M7 -77.6 C12 -77 17 -74 20 -66").stroke(light, 1.5, 0.65)
            if arm == "phone":
                k.box(8, -112, 13, 20, 2).fill("#cfe6ff", 0.95)
                k.dot(14.5, -103, 3.4).fill(PINK)

    u = s * 0.00185
    # what has been written so far: the light stays where the sparkler was
    px, py = w * 0.300, h - s * 0.155
    text = str(year())
    size = min(s * 0.0068, w * 0.0062)  # of a digit's unit
    left, top = px - s * 0.012 - size * 12.6 * len(text) / 2, py - size * 25
    with k.adding():
        for i, ch in enumerate(text):
            with k.at(left + i * size * 12.6, top, size):
                k.svg(DIGITS[ch])
                if k.by_day:  # light on light needs an edge
                    k.stroke("#b5530a", 3.4, 0.9, keep=True)
                for wide, a in ((5.4, 0.05), (4.0, 0.07), (2.8, 0.10), (1.8, 0.18), (1.1, 0.4)):
                    k.stroke(GOLD, wide, a, keep=True)
                k.stroke(WHITE, 0.5, 1.0, keep=True)
                flat = [pt[-2:] for op, pt in c.copy_path_flat() if op in (cairo.PATH_MOVE_TO, cairo.PATH_LINE_TO)]
                c.new_path()
                for a, b in zip(flat, flat[1:]):  # sparks fly off it, more where the hand was slow
                    for _ in range(2 + int(math.hypot(b[0] - a[0], b[1] - a[1]) * 2.6)):
                        t, turn, l = roll(), roll() * TAU, 0.5 + roll() ** 2 * 3.4
                        qx, qy = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                        k.line(qx, qy, qx + math.cos(turn) * l, qy + math.sin(turn) * l + l * 0.2).stroke(GOLD if roll() < 0.7 else WHITE, 0.13, 0.25 + roll() * 0.6)
        k.glow(px, py - s * 0.09, s * 0.24, GOLD, 0.20)
    x, n = -s * 0.02, 0
    while x < w + s * 0.03:
        if not (px - s * 0.075 < x < px + s * 0.075):
            kinds = ((("", 0), ("up", 1), ("", 2), ("phone", 0), ("", 3), ("both", 0), ("", 1), ("phone", 2))[int(roll() * 8)])
            tall = u * (0.78 + roll() * 0.34)
            if n % 11 == 4:  # a child on somebody's shoulders
                kinds = ("", 0)
                person(x + s * 0.003, tall * 0.62, "up", 1, up=tall * 72, light=PINK)
                for side in (-1, 1):
                    k.line(x + side * tall * 7, h - tall * 72, x + side * tall * 13, h - tall * 50).stroke(NIGHT, tall * 9)
            person(x, tall, *kinds, light=(GOLD, PINK, GOLD, BLUE)[int(roll() * 4)])
        x, n = x + s * (0.045 + roll() * 0.05), n + 1

    end = (left + size * 12.6 * len(text) - size * 1.2, top + size * 17.5)
    person(px, u * 1.12, "", 3, light=GOLD)
    with k.at(px, h + u * 6.7, u * 1.12):
        hx, hy = (end[0] - px) / (u * 1.12), (end[1] - h - u * 6.7) / (u * 1.12)
        k.c.move_to(14, -68)
        k.quad(hx * 0.75, -70, hx - 5, hy + 12).stroke(NIGHT, 8)
        k.line(hx - 5, hy + 12, hx, hy).stroke("#9fb4d0", 1.2)
        with k.adding():
            k.glow(hx, hy, 26, GOLD, 0.95)
            for _ in range(38):
                a, l = roll() * TAU, 6 + roll() ** 2 * 20
                k.line(hx, hy, hx + math.cos(a) * l, hy + math.sin(a) * l + l * 0.12).stroke(WHITE if roll() < 0.4 else GOLD, 0.8, 0.85)
            k.dot(hx, hy, 3.4).fill(WHITE)
