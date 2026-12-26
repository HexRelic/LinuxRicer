"""Shadow theatre: black card in front of a lamp. Anything bright is a hole. In a light palette the lamp is nearer."""

from __future__ import annotations

import math

import cairo

from .ink import TAU, Ink, dice

STYLE = ("shadow_theatre", "Shadow theatre")
HOME, LATE = "Shadow Theatre", "Shadow Matinee"
PAPER = "#120b10"
LAMP = ((0, "#fff3c9"), (0.09, "#ffdf94"), (0.26, "#ffb347"), (0.46, "#ee7a4c"), (0.66, "#a8455a"), (0.85, "#4a3a63"), (1, "#22344f"))
OTHER = {
    "light": "near", PAPER: "#44211a", "#fff3c9": "#fffef6", "#ffdf94": "#fff6da", "#ffb347": "#fdeabb", "#ee7a4c": "#f8d597", "#a8455a": "#efbd87", "#4a3a63": "#dba57f", "#22344f": "#c39079",
    "#782832": "#c98a52", "#4e2036": "#ad6b45", "#2c1426": "#7d432f", "#6b2c40": "#c78857", "#ffcf7d": "#fdeabb", "#fff9e6": "#ffffff"}
STAG = ("M-56 -92 C-40 -106 -4 -100 18 -104 C34 -108 42 -124 48 -146 C52 -156 62 -160 72 -156 L92 -142 C96 -138 92 -133 86 -133 L70 -133 "
        "C66 -112 60 -84 44 -70 C28 -58 -6 -66 -30 -60 C-48 -56 -62 -66 -56 -92Z")
LEGS = ("M-54 -78 C-66 -56 -44 -46 -54 -26 L-50 0 L-43 0 L-44 -26 C-34 -46 -32 -56 -30 -68Z",
        "M-40 -72 C-46 -52 -26 -44 -32 -24 L-26 0 L-19 0 L-22 -24 C-14 -44 -20 -56 -18 -66Z",
        "M22 -74 C22 -52 16 -44 20 -26 L16 0 L23 0 L28 -26 C30 -44 36 -56 38 -70Z",
        "M36 -72 C40 -54 50 -52 56 -40 L46 -18 L52 -15 L66 -40 C60 -56 52 -62 50 -74Z")
SWALLOW = "M-40 -20 C-20 -22 -6 -10 0 -4 C10 -16 26 -24 46 -20 C28 -12 14 -2 8 6 L18 24 L4 14 L-8 26 L-6 8 C-14 -4 -24 -14 -40 -20Z"


def draw(k: Ink, w: int, h: int, seed: int = 0) -> None:
    roll, s, c = dice(31 + seed * 101), min(w, h), k.c
    lx, ly = w * 0.79, h * 0.19
    k.shade(cairo.RadialGradient(lx, ly, 0, lx, ly, math.hypot(w, h) * 0.86), LAMP)
    c.paint()
    for _ in range(1500 if s > 400 else 200):  # fibres of the paper
        a = roll() * 0.05
        x, y, turn, l = roll() * w, roll() * h, roll() * TAU, s * 0.03 * roll()
        c.move_to(x, y)
        k.quad(x + l * 0.5, y + l * 0.3, x + math.cos(turn) * l, y + math.sin(turn) * l).stroke("#5a1e14", max(0.7, s / 1300), a)
    k.dot(lx, ly, s * 0.108).fill("#fff9e6")

    def layer(y: float, amp: float, f: float, col: str, ph: float, a: float = 1.0) -> None:
        c.move_to(0, h)
        x, step = 0.0, max(2.0, s / 180)
        while x <= w + step:
            c.line_to(x, y - (math.sin(x / s * f + ph) + math.sin(x / s * f * 2.1 + ph * 2) * 0.35) * amp)
            x += step
        c.line_to(w, h)
        k.fill(col, a)
    layer(h * 0.72, s * 0.03, 2.4, "#782832", 0.6, 0.38)
    with k.at(w * 0.43, h * 0.825, s / 860):
        _palace(k)
    layer(h * 0.8, s * 0.03, 3.2, "#4e2036", 2.1)
    layer(h * 0.88, s * 0.028, 2.6, "#2c1426", 4.2)

    k.round()
    _trunk(k, roll, w * 0.028, 1, h, s)
    _trunk(k, roll, w * 0.982, -1, h, s)
    layer(h * 0.955, s * 0.016, 3.4, PAPER, 1.2)
    for _ in range(34):  # ferns along the front
        x, l = roll() * w, s * (0.03 + roll() * 0.06)
        a = -math.pi / 2 + (roll() - 0.5) * 0.9
        x1, y0 = x + math.cos(a) * l, h * 0.965
        y1 = y0 + math.sin(a) * l
        c.move_to(x, h * 0.98)
        k.quad(x, y0 - l * 0.6, x1, y1).stroke(PAPER, s * 0.0022)
        for j in range(1, 7):
            q = j / 7
            for side in (1, -1):
                _leaf(k, x + (x1 - x) * q, y0 + (y1 - y0) * q, a + side, l * 0.24 * (1.1 - q))
    with k.at(w * 0.2, h * 0.945, s / 730):
        _stag(k)
    for x, y, q, a in ((0.655, 0.13, 1, -0.2), (0.69, 0.235, 0.72, 0.1), (0.62, 0.225, 0.55, -0.35)):  # swallows across the lamp
        with k.at(w * x, h * y, q * s / 900, turn=a):
            k.svg(SWALLOW).fill(PAPER)


def _palace(k: Ink) -> None:
    """A city far behind, on thinner paper."""
    c = k.c
    for x, wide, tall, dome in ((-150, 34, 120, 1), (-104, 70, 74, 0), (-40, 80, 128, 2), (34, 66, 82, 0), (92, 32, 146, 1), (134, 60, 60, 0)):
        k.box(x, -tall, wide, tall + 60)
        m = x + wide / 2
        if dome:
            r = wide * (0.5 if dome == 2 else 0.62)
            c.move_to(m - r, -tall)
            c.curve_to(m - r * 1.5, -tall - r * 1.1, m - r * 0.3, -tall - r * 1.25, m, -tall - r * 2.3)
            c.curve_to(m + r * 0.3, -tall - r * 1.25, m + r * 1.5, -tall - r * 1.1, m + r, -tall)
            c.close_path()
        else:
            for i in range(math.ceil(wide / 12)):
                k.box(x + i * 12, -tall - 7, 7, 8)
        k.fill("#6b2c40")
    for x, y in ((-133, -88), (-86, -44), (-62, -44), (-14, -82), (10, -82), (-2, -50), (58, -48), (80, -48), (108, -112), (108, -74)):
        c.move_to(x - 4, y + 9)
        c.line_to(x - 4, y)
        k.quad(x - 4, y - 6, x, y - 10).quad(x + 4, y - 6, x + 4, y)
        c.line_to(x + 4, y + 9)
        c.close_path()
    k.fill("#ffdf94")


def _leaf(k: Ink, x: float, y: float, a: float, l: float) -> None:
    ca, sa = math.cos(a), math.sin(a)

    def p(u: float, v: float) -> tuple[float, float]:
        return x + (u * ca - v * sa) * l, y + (u * sa + v * ca) * l
    k.c.move_to(x, y)
    k.quad(*p(0.45, -0.34), *p(1, 0)).quad(*p(0.45, 0.34), x, y).fill(PAPER)


def _branch(k: Ink, roll, s: float, x: float, y: float, a: float, l: float, t: float, d: int) -> None:
    bend = (roll() - 0.5) * 0.5
    x1, y1 = x + math.cos(a + bend * 0.5) * l, y + math.sin(a + bend * 0.5) * l
    k.c.move_to(x, y)
    k.quad(x + math.cos(a) * l * 0.5, y + math.sin(a) * l * 0.5, x1, y1).stroke(PAPER, t)
    if d < 4:
        for i in range(4):
            q = 0.25 + i * 0.22
            turn = a + (0.9 if i % 2 else -0.9) + (roll() - 0.5) * 0.4
            _leaf(k, x + (x1 - x) * q, y + (y1 - y) * q, turn, s * (0.018 + roll() * 0.014))
    if not d:
        _leaf(k, x1, y1, a, s * 0.03)
        return
    n = 3 if roll() < 0.35 else 2
    for i in range(n):
        turn = a + bend + (i - (n - 1) / 2) * (0.62 + roll() * 0.3)
        _branch(k, roll, s, x1, y1, turn, l * (0.72 + roll() * 0.14), t * 0.64, d - 1)


def _trunk(k: Ink, roll, x: float, way: int, h: int, s: float) -> None:
    c = k.c

    def X(v: float) -> float:
        return x + way * s * v
    c.move_to(X(-0.1), h)
    c.curve_to(X(0.035), h * 0.8, X(-0.005), h * 0.5, X(0.004), h * 0.24)
    c.line_to(X(-0.026), h * 0.24)
    c.curve_to(X(-0.08), h * 0.5, X(-0.06), h * 0.8, X(-0.24), h)
    k.fill(PAPER)
    c.move_to(X(-0.011), h * 0.26)
    k.quad(X(-0.012), h * 0.1, X(-0.05), -h * 0.03).stroke(PAPER, s * 0.03)
    up = -math.pi / 2
    _branch(k, roll, s, X(-0.012), h * 0.24, up + way * 0.35, s * 0.115, s * 0.026, 5)
    _branch(k, roll, s, X(-0.012), h * 0.3, up + way * 0.95, s * 0.12, s * 0.02, 5)
    _branch(k, roll, s, X(-0.02), h * 0.42, -0.25 if way > 0 else math.pi + 0.25, s * 0.085, s * 0.013, 3)


def _stag(k: Ink) -> None:
    """A jointed puppet on two rods."""
    k.line(8, -70, -26, 60).line(50, -110, 84, 60).stroke(PAPER, 1.6)
    for d in (STAG, "M-58 -90 L-70 -98 L-66 -80Z", "M56 -154 L44 -166 L60 -161Z", *LEGS):
        k.svg(d).fill(PAPER)

    def tine(x: float, y: float, a: float, l: float, t: float, d: int) -> None:
        x1, y1 = x + math.cos(a) * l, y + math.sin(a) * l
        k.c.move_to(x, y)
        k.quad(x + math.cos(a - 0.4) * l * 0.6, y + math.sin(a - 0.4) * l * 0.6, x1, y1).stroke(PAPER, t)
        if d:
            tine(x1, y1, a - 0.32, l * 0.8, t * 0.76, d - 1)
            tine(x1, y1, a + 0.72, l * 0.62, t * 0.66, 1 if d > 2 else 0)
    tine(58, -156, -1.95, 24, 4.6, 3)
    tine(63, -157, -1.3, 23, 4.6, 3)
    for x, y, r in ((-44, -74, 3), (-28, -70, 2.4), (30, -76, 3), (44, -74, 2.4), (77, -148, 2)):  # joints
        k.dot(x, y, r)
    k.fill("#ffcf7d")
    for i in range(6):  # a row of petals
        with k.at(-32 + i * 11, -88 - math.sin(i / 5 * math.pi) * 1.5, turn=0.5):
            k.svg("M0 -5 Q4 0 0 5 Q-4 0 0 -5Z").fill("#ffcf7d")
