"""Cartoon morning: flat cel paint, one outline, nothing straight. In a dark palette the moon is asleep over it."""

from __future__ import annotations

import math

import cairo

from .ink import TAU, Ink, dice

STYLE = ("cartoon", "Cartoon morning")
HOME, LATE = "Saturday Morning", "Saturday Night"
LINE = "#3a1b60"
OTHER = {
    "light": "night", LINE: "#130a38", "#ffd84a": "#2f2c86", "#ffc62b": "#37349a", "#7ed957": "#3b7f92", "#a6ec7f": "#52a0ab", "#3fc45f": "#2a6283", "#6adb80": "#3b7f9b",
    "#1fa653": "#1b4569", "#45c573": "#2a5d82", "#22b573": "#2a8c88", "#4fd18f": "#49aca2", "#ff7f6b": "#b9528f", "#ffa48f": "#d877a9", "#b5652f": "#6d3f6d",
    "#ff5c8a": "#c33f87", "#58c9ff": "#3e82d2", "#cdeeff": "#7a74d0"}


def draw(k: Ink, w: int, h: int, seed: int = 0) -> None:
    roll, s, c = dice(11 + seed * 101), min(w, h), k.c
    pen, sx, sy = s * 0.0085, w * 0.79, h * 0.17
    k.box(0, 0, w, h).fill("#ffd84a")
    far = w * 1.6
    for i in range(18):  # rays, slightly bent
        a = i / 18 * TAU + 0.05
        b = a + TAU / 36
        c.move_to(sx, sy)
        k.quad(sx + math.cos(a + 0.05) * far * 0.5, sy + math.sin(a + 0.05) * far * 0.5, sx + math.cos(a) * far, sy + math.sin(a) * far)
        c.line_to(sx + math.cos(b) * far, sy + math.sin(b) * far)
        k.quad(sx + math.cos(b + 0.05) * far * 0.5, sy + math.sin(b + 0.05) * far * 0.5, sx, sy)
    k.fill("#ffc62b")
    k.round()
    if k.other:
        night = dice(5 + seed)
        for _ in range(int(26 * w / h)):
            x, y, r = night() * w, night() ** 1.4 * h * 0.56, s * (0.004 + night() ** 2 * 0.016)
            if math.hypot(x - sx, y - sy) > s * 0.2:
                _star(k, x, y, r, night() * TAU, pen * 0.7)
        _moon(k, sx, sy, s * 0.118, pen)
    else:
        _sun(k, sx, sy, s * 0.118, pen)
    for x, y, q in ((0.93, 0.33, 900), (0.6, 0.07, 1200), (0.05, 0.09, 1000)):
        with k.at(w * x, h * y, s / q):
            _cloud(k, pen * q / s, "#a39df0" if k.other else "#ffffff")

    def hill(pts: tuple[float, ...], fill: str, edge: str) -> None:
        c.move_to(-20, h + 20)
        c.line_to(-20, pts[0] * h)
        n = len(pts) - 1
        for i in range(n):
            x0, x1 = w * i / n - 20, w * (i + 1) / n + 20
            c.curve_to(x0 + (x1 - x0) * 0.4, pts[i] * h, x0 + (x1 - x0) * 0.6, pts[i + 1] * h, x1, pts[i + 1] * h)
        c.line_to(w + 20, h + 20)
        c.close_path()
        k.fill(fill, keep=True)
        path = c.copy_path()
        with k.inside():
            c.append_path(path)
            k.stroke(edge, s * 0.05)
        c.append_path(path)
        k.stroke(LINE, pen)

    def tree(x: float, y: float, q: float, fill: str, edge: str) -> None:
        with k.at(w * x, h * y, s / q):
            k.svg("M-9 0 Q-3 -34 -8 -62 L9 -62 Q4 -30 12 0Z").fill("#b5652f", keep=True)
            k.stroke(LINE, pen * q / s)
            k.oval(0, -100, 44, 54, 0.12).fill(fill, keep=True)
            with k.inside():
                k.oval(-12, -112, 34, 42, 0.12).fill(edge)
            k.oval(0, -100, 44, 54, 0.12).stroke(LINE, pen * q / s)

    hill((0.62, 0.74, 0.6, 0.72, 0.58), "#7ed957", "#a6ec7f")
    tree(0.95, 0.66, 1000, "#22b573", "#4fd18f")
    tree(0.885, 0.7, 1350, "#22b573", "#4fd18f")
    tree(0.035, 0.72, 1100, "#ff7f6b", "#ffa48f")
    hill((0.83, 0.76, 0.85, 0.8, 0.88), "#3fc45f", "#6adb80")
    with k.at(w * 0.17, h * 0.865, s / 620):
        _house(k, pen * 620 / s)
    tree(0.31, 0.87, 900, "#22b573", "#4fd18f")
    hill((0.94, 0.9, 0.955, 0.93, 0.97), "#1fa653", "#45c573")
    for _ in range(26):  # daisies
        x, y, q = roll() * w, h * (0.965 + roll() * 0.03), s * 0.0052
        for j in range(5):
            k.dot(x + math.cos(j * TAU / 5) * q * 1.3, y + math.sin(j * TAU / 5) * q * 1.3, q)
        k.fill("#ffffff")
        k.dot(x, y, q * 0.8).fill("#ffd23b")


def _sun(k: Ink, x: float, y: float, r: float, pen: float) -> None:
    c = k.c
    for i in range(29):
        a, q = i / 28 * TAU, r * (1.17 if i % 2 else 1.42)
        if i:
            k.quad(x + math.cos(a - TAU / 56) * r * 1.2, y + math.sin(a - TAU / 56) * r * 1.2, x + math.cos(a) * q, y + math.sin(a) * q)
        else:
            c.move_to(x + q, y)
    c.close_path()
    k.fill("#ff8a2b", keep=True)
    k.stroke(LINE, pen)
    k.dot(x, y, r).fill("#ffef7a")
    k.dot(x, y, r)
    with k.inside():  # its shaded side
        c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        k.dot(x, y, r * 1.05).dot(x - r * 0.16, y - r * 0.18, r).fill("#ffd23b")
    k.dot(x, y, r).stroke(LINE, pen)
    for side in (-1, 1):
        ex = x + side * r * 0.27
        k.oval(ex, y - r * 0.16, r * 0.2, r * 0.3).fill("#ffffff", keep=True)
        k.stroke(LINE, pen)
        k.oval(ex - r * 0.07, y - r * 0.06, r * 0.1, r * 0.15).fill(LINE)
        k.dot(ex - r * 0.1, y - r * 0.12, r * 0.04).fill("#ffffff")
        k.oval(x + side * r * 0.62, y + r * 0.2, r * 0.14, r * 0.09).fill("#ff9d6b")
    c.move_to(x - r * 0.42, y + r * 0.27)
    k.quad(x, y + r * 0.95, x + r * 0.42, y + r * 0.27).quad(x, y + r * 0.42, x - r * 0.42, y + r * 0.27)
    k.fill("#c01650", keep=True)
    k.stroke(LINE, pen)


def _star(k: Ink, x: float, y: float, r: float, turn: float, pen: float) -> None:
    pts = [(x + math.cos(turn + i * TAU / 10) * r * (0.5 if i % 2 else 1), y + math.sin(turn + i * TAU / 10) * r * (0.5 if i % 2 else 1)) for i in range(10)]
    k.poly(*pts).fill("#ffe56b", keep=r > pen * 1.3)
    if r > pen * 1.3:
        k.stroke(LINE, pen)


def _moon(k: Ink, x: float, y: float, r: float, pen: float) -> None:
    """Asleep, with a nightcap."""
    c = k.c
    k.glow(x, y, r * 2.6, "#fff3c4", 0.28)
    k.dot(x, y, r).fill("#fff1bd")
    k.dot(x, y, r)
    with k.inside():
        c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        k.dot(x, y, r * 1.05).dot(x - r * 0.16, y - r * 0.18, r).fill("#f0cf86")
        c.set_fill_rule(cairo.FILL_RULE_WINDING)
        for dx, dy, q in ((-0.66, 0.3, 0.12), (0.16, 0.74, 0.09), (0.7, -0.12, 0.1), (-0.3, 0.66, 0.06)):
            k.dot(x + dx * r, y + dy * r, q * r).fill("#f0cf86")
    k.dot(x, y, r).stroke(LINE, pen)
    for side in (-1, 1):
        ex = x + side * r * 0.32
        c.move_to(ex - r * 0.18, y - r * 0.02)
        k.quad(ex, y + r * 0.18, ex + r * 0.18, y - r * 0.02).stroke(LINE, pen)
        k.oval(x + side * r * 0.6, y + r * 0.26, r * 0.14, r * 0.09).fill("#ff9db8")
    k.oval(x, y + r * 0.42, r * 0.11, r * 0.13).fill("#c01650", keep=True)
    k.stroke(LINE, pen * 0.8)
    with k.at(x, y, r / 100):
        cap = "M-88 -50 C-60 -128 20 -150 92 -108 C128 -88 146 -52 140 -8 C118 -44 98 -58 78 -60 C50 -92 -40 -92 -88 -50Z"
        k.svg(cap).fill("#ff5c8a", keep=True)
        with k.inside():
            for i in range(5):
                k.line(-70 + i * 46, -170, -110 + i * 62, 0).stroke("#ffffff", 13, 0.85)
        k.svg(cap).stroke(LINE, pen * 100 / r)
        k.svg("M-98 -38 C-40 -88 40 -88 92 -50 L84 -30 C36 -64 -36 -64 -88 -18Z").fill("#ffffff", keep=True)
        k.stroke(LINE, pen * 100 / r)
        k.dot(140, 2, 17).fill("#ffffff", keep=True)
        k.stroke(LINE, pen * 100 / r)
    for i, q in enumerate((0.16, 0.23, 0.31)):  # z z z
        zx, zy, z = x - r * (1.15 + i * 0.34), y - r * (0.35 + i * 0.36), r * q
        c.move_to(zx - z / 2, zy - z / 2)
        for p in ((zx + z / 2, zy - z / 2), (zx - z / 2, zy + z / 2), (zx + z / 2, zy + z / 2)):
            c.line_to(*p)
        k.stroke("#ffffff", pen * (0.5 + i * 0.2))


def _cloud(k: Ink, pen: float, white: str = "#ffffff") -> None:
    puff = "M-74 30 C-104 30 -104 -8 -74 -8 C-74 -44 -34 -50 -24 -30 C-14 -74 50 -72 50 -26 C74 -38 96 -18 84 0 C104 6 100 30 78 30Z"
    k.svg(puff).fill(white, keep=True)
    with k.inside():
        k.svg("M-100 12 Q-30 26 10 8 Q60 18 110 0 L110 60 L-100 60Z").fill("#cdeeff")
    k.svg(puff).stroke(LINE, pen)


def _house(k: Ink, pen: float) -> None:
    for d, fill in (("M30 -104 L34 -142 L56 -140 L54 -88Z", "#ff7f6b"), ("M-52 0 L-60 -78 L54 -86 L50 0Z", "#b7b0f2" if k.other else "#ffffff"),
                    ("M-82 -70 Q-34 -92 -14 -146 Q34 -112 80 -84 Q0 -66 -82 -70Z", "#ff5c8a"), ("M-12 0 L-14 -40 Q2 -58 18 -42 L16 0Z", "#58c9ff"),
                    ("M-44 -28 L-46 -54 L-24 -56 L-23 -30Z", "#ffe56b"), ("M27 -30 L26 -55 L44 -56 L43 -31Z", "#ffe56b")):
        k.svg(d).fill(fill, keep=True)
        k.stroke(LINE, pen)
    k.dot(11, -21, 2.4).fill(LINE)
    for x, y, r in ((52, -158, 9), (66, -178, 13), (88, -200, 17)):
        k.dot(x, y, r).fill("#a39df0" if k.other else "#ffffff", keep=True)
        k.stroke(LINE, pen)
