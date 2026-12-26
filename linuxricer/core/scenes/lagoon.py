"""An opera house that stands in a lake, seen from the best box there is. The water is in the show: it jumps in arcs over
the roof, and in the second act there is a whale. In a light palette it is the matinee, and a gull has found the cake."""

from __future__ import annotations

import math

import cairo

from .ink import TAU, Ink, dice

STYLE = ("lagoon", "Opera on the lake")
HOME, LATE = "Fontaine", "Fontaine (Light)"
GILT, GLEAM, OLD, SHADE = "#d9b878", "#f7e8c4", "#8f6b35", "#3a2a14"
HYDRO, FOAM, ICE = "#4da3e8", "#cfeefb", "#6ecbe8"
LAMP, SKIN = "#ffe3a3", "#e8bd9d"
STONE, STONE2, STONE3 = "#c3d2ea", "#8ea6cf", "#50689c"
ROOF, ROOF2, VELVET, VELVET2, VELVET3 = "#2c56a4", "#17306e", "#24479a", "#152c69", "#0b173d"
NIGHT = "#050a1a"
KEEP = frozenset((GILT, GLEAM, OLD, SHADE, LAMP, SKIN))
OTHER = {
    "light": "day", NIGHT: "#6fb2e2", "#0c1c48": "#a5d2f0", "#1d4788": "#d6ecf8", "#5b8fc9": "#fff2d9",
    "#16305f": "#b5cfe6", "#0f2450": "#9bbcd9", "#203f78": "#c9dcee", "#0b1a3e": "#86abd0",
    STONE: "#ffffff", STONE2: "#dfe8f4", STONE3: "#aabfda", ROOF: "#4f8fd0", ROOF2: "#2f69ad",
    "#143a78": "#7cc6e8", "#0d2354": "#4aa0d3", "#071230": "#2677b4", "#f2ecd8": "#fffaf0"}


def draw(k: Ink, w: int, h: int, seed: int = 0) -> None:
    roll, s, c = dice(1744 + seed * 31), min(w, h), k.c
    hz = h * 0.655
    k.shade(cairo.LinearGradient(0, 0, 0, hz), [(0, NIGHT), (0.45, "#0c1c48"), (0.82, "#1d4788"), (1, "#5b8fc9")])
    c.paint()
    ox, q = w * 0.655, s * 0.00102
    mx, my, mr = w * 0.265, h * 0.335, s * 0.165
    if not k.other:
        for _ in range(int(260 * w / h / 1.7)):
            k.dot(roll() * w, roll() ** 1.2 * hz * 0.85, s * (0.0005 + 0.0017 * roll() ** 3)).fill(FOAM if roll() < 0.8 else GLEAM, 0.3 + 0.65 * roll())
        _moon(k, mx, my, mr)
    else:
        _daylight(k, w, h, s, mx, my, mr)
    _falls(k, w, hz, s, roll)
    _town(k, w, hz, s, roll)
    _aqueduct(k, -s * 0.02, ox - 250 * q, hz + s * 0.02, s)
    # the lake, and what stands on its head in it
    k.box(0, hz, w, h - hz)
    k.shade(cairo.LinearGradient(0, hz, 0, h), [(0, "#143a78"), (0.4, "#0d2354"), (1, "#071230")])
    c.fill()
    base = hz + s * 0.035
    c.push_group()
    with k.at(ox, base + 4 * q, q, -q * 0.42):
        _house(k, dice(5), plain=True)
    c.pop_group_to_source()
    c.paint_with_alpha(0.42)
    _water(k, w, h, hz, s, mx, ox, roll)
    if not k.other:
        k.glow(ox, base - 150 * q, 520 * q, LAMP, 0.30, light=True)
    _arcs(k, ox, base, q, s, behind=True)
    with k.at(ox, base, q):
        _house(k, dice(5))
    _arcs(k, ox, base, q, s, behind=False)
    if k.other:
        for x, y, u, col in ((0.115, 0.735, 0.085, "#e0708a"), (0.395, 0.70, 0.055, GILT), (0.965, 0.75, 0.095, HYDRO)):
            _sail(k, w * x, h * y, s * u, col)
        _otter(k, w * 0.625, h * 0.852, s * 0.00082)
    else:
        with k.at(mx + mr * 0.10, my + mr * 0.30, mr / 100):
            _whale(k)
        for i in range(26):  # what it left in the air
            a = roll() * TAU
            k.dot(mx + math.cos(a) * mr * (0.9 + 0.8 * roll()), my + mr * 0.5 + math.sin(a) * mr * (0.6 + 0.5 * roll()), s * (0.0014 + 0.0042 * roll() ** 2)).fill(FOAM, 0.85)
        for x, y, r, col in ((0.45, 0.80, 0.020, LAMP), (0.525, 0.875, 0.028, "#e0708a"), (0.175, 0.80, 0.022, ICE), (0.86, 0.86, 0.026, LAMP), (0.755, 0.835, 0.018, "#9b8ce0"), (0.415, 0.70, 0.013, ICE), (0.085, 0.72, 0.014, LAMP)):
            _lantern(k, w * x, h * y, s * r, col, s)
    _curtains(k, w, h, s)
    _rail(k, w, h, s)
    if k.other:
        _tea(k, w, h, s)
    else:
        _guest(k, w * 0.325, h * 1.045, s * 0.00108)


def _moon(k: Ink, x: float, y: float, r: float) -> None:
    c = k.c
    k.glow(x, y, r * 3.2, "#5b8fc9", 0.55, light=True)
    k.glow(x, y, r * 1.7, FOAM, 0.40, light=True)
    k.dot(x, y, r)
    k.shade(cairo.RadialGradient(x - r * 0.35, y - r * 0.35, r * 0.1, x, y, r), [(0, "#fffdf4"), (0.7, "#f2ecd8"), (1, "#c9d6e6")])
    c.fill()
    k.dot(x, y, r)
    with k.inside():
        for dx, dy, q in ((-0.45, -0.35, 0.24), (0.15, -0.55, 0.16), (0.50, -0.20, 0.20), (-0.15, 0.05, 0.30), (-0.62, 0.25, 0.15), (0.45, 0.45, 0.26), (-0.2, 0.62, 0.2)):
            k.dot(x + dx * r, y + dy * r, r * q).fill("#a9bcd8", 0.36)
            k.dot(x + (dx + 0.05) * r, y + (dy + 0.05) * r, r * q * 0.72).fill("#a9bcd8", 0.28)


def _daylight(k: Ink, w: float, h: float, s: float, x: float, y: float, r: float) -> None:
    k.dot(x, y - r * 0.4, r * 2.6)
    k.shade(cairo.RadialGradient(x, y - r * 0.4, r * 0.3, x, y - r * 0.4, r * 2.6), [(0, "#ffffff", 0.95), (1, "#ffffff", 0)])
    k.c.fill()
    k.dot(x, y - r * 0.4, r * 0.52).fill("#fffaf0")
    for px, py, u in ((0.10, 0.36, 0.24), (0.315, 0.30, 0.30), (0.80, 0.24, 0.26), (0.40, 0.155, 0.16)):
        for i, (dx, dy, q) in enumerate(((0.14, 0.02, 0.10), (0.30, -0.06, 0.15), (0.50, -0.10, 0.18), (0.70, -0.03, 0.13), (0.86, 0.03, 0.08))):
            k.dot(w * px + dx * s * u, h * py + dy * s * u, q * s * u).fill("#ffffff", 0.85)
        k.box(w * px + s * u * 0.03, h * py + s * u * 0.0, s * u * 0.92, s * u * 0.11, s * u * 0.055).fill("#ffffff", 0.85)
    k.round()
    for px, py, u in ((0.18, 0.20, 1.0), (0.215, 0.235, 0.7), (0.43, 0.27, 0.8), (0.475, 0.24, 0.55), (0.345, 0.42, 0.7)):  # gulls
        a, b = w * px, h * py
        k.c.move_to(a - s * 0.024 * u, b - s * 0.007 * u)
        k.quad(a - s * 0.010 * u, b - s * 0.016 * u, a, b)
        k.quad(a + s * 0.010 * u, b - s * 0.016 * u, a + s * 0.024 * u, b - s * 0.005 * u)
        k.stroke("#2a4a78", s * 0.0032 * u)


def _falls(k: Ink, w: float, hz: float, s: float, roll) -> None:
    """The lake lies high, and at its edge it lets go."""
    c = k.c
    for x0, x1, top, col in ((0.0, 0.115, 0.235, "#0f2450"), (0.88, 1.0, 0.30, "#0f2450"), (0.075, 0.20, 0.14, "#16305f"), (0.80, 0.905, 0.17, "#16305f")):
        n = 6
        pts = [(w * x0, hz + 2), (w * x0, hz - s * top * 0.94)]
        for i in range(1, n):
            t = i / n
            pts += [(w * (x0 + (x1 - x0) * t), hz - s * top * (0.92 + 0.14 * roll()))]
        pts += [(w * x1, hz - s * top * 0.9), (w * x1 + (s * 0.02 if x0 < 0.5 else 0), hz + 2)]
        k.poly(*pts).fill(col)
        for i in range(3):
            a, b = w * (x0 + (x1 - x0) * (0.14 + 0.30 * i)), s * (0.012 + 0.012 * roll())
            up = hz - s * top * 0.88
            k.box(a, up, b, hz - up)
            k.shade(cairo.LinearGradient(0, up, 0, hz), [(0, FOAM, 0.95), (0.5, ICE, 0.65), (1, FOAM, 0.9)])
            c.fill()
            for j in range(3):
                k.line(a + b * (0.2 + 0.3 * j), up + s * 0.01, a + b * (0.2 + 0.3 * j), hz).stroke("#ffffff", s * 0.0011, 0.55)
            k.glow(a + b / 2, hz, s * 0.04, FOAM if not k.other else "#ffffff", 0.5 if not k.other else 0.0, light=True)
            k.oval(a + b / 2, hz, b * 1.4, s * 0.006).fill("#ffffff", 0.8)
        k.round()
        for i in range(9):  # trees on the edge
            k.dot(w * (x0 + (x1 - x0) * roll()), hz - s * top * 0.96, s * (0.008 + 0.010 * roll())).fill("#203f78")


def _town(k: Ink, w: float, hz: float, s: float, roll) -> None:
    """White walls, blue roofs."""
    x = w * 0.20
    while x < w * 0.86:
        wide, tall = s * (0.022 + 0.026 * roll()), s * (0.035 + 0.055 * roll()) * (1.35 if roll() < 0.2 else 1)
        k.box(x, hz - tall, wide, tall + 2).fill("#203f78")
        kind = roll()
        if kind < 0.55:
            k.poly((x - s * 0.002, hz - tall), (x + wide * 0.18, hz - tall - wide * 0.45), (x + wide * 0.82, hz - tall - wide * 0.45), (x + wide + s * 0.002, hz - tall)).fill("#0f2450")
        elif kind < 0.8:
            k.poly((x - s * 0.002, hz - tall), (x + wide / 2, hz - tall - wide * 1.5), (x + wide + s * 0.002, hz - tall)).fill("#0f2450")
        else:
            k.oval(x + wide / 2, hz - tall, wide * 0.5, wide * 0.55).fill("#0f2450")
            k.line(x + wide / 2, hz - tall - wide * 0.5, x + wide / 2, hz - tall - wide * 0.9).stroke(GILT, s * 0.0016)
        for j in range(int(tall / (s * 0.013))):
            for i in range(max(1, int(wide / (s * 0.010)))):
                if roll() < (0.55 if not k.other else 0.9):
                    k.box(x + s * (0.003 + 0.010 * i), hz - tall + s * (0.006 + 0.013 * j), s * 0.004, s * 0.0065, s * 0.001).fill(LAMP if not k.other else "#86abd0", 0.9)
        x += wide * (0.95 + 0.3 * roll())


def _aqueduct(k: Ink, x0: float, x1: float, y: float, s: float) -> None:
    """The tram here is a boat."""
    c, top, n = k.c, y - s * 0.135, 9
    step = (x1 - x0) / n
    k.box(x0, top, x1 - x0, s * 0.030)
    k.shade(cairo.LinearGradient(0, top, 0, top + s * 0.03), [(0, STONE), (1, STONE3)])
    c.fill()
    for i in range(n + 1):
        a = x0 + step * i
        k.box(a - s * 0.013, top + s * 0.028, s * 0.026, y - top - s * 0.02)
        k.shade(cairo.LinearGradient(a - s * 0.013, 0, a + s * 0.013, 0), [(0, STONE2), (1, STONE3)])
        c.fill()
        k.box(a - s * 0.017, top + s * 0.058, s * 0.034, s * 0.006).fill(GILT)
        if i < n:  # the shoulders of the arch
            c.move_to(a + s * 0.012, top + s * 0.029)
            c.line_to(a + step - s * 0.012, top + s * 0.029)
            c.line_to(a + step - s * 0.012, top + s * 0.075)
            c.curve_to(a + step - s * 0.014, top + s * 0.030, a + s * 0.014, top + s * 0.030, a + s * 0.012, top + s * 0.075)
            c.close_path()
            k.fill(STONE3)
    k.box(x0, top + s * 0.026, x1 - x0, s * 0.0035).fill(GILT)
    # water runs along the top and spills in thin threads
    k.box(x0, top - s * 0.004, x1 - x0, s * 0.008).fill(HYDRO)
    k.box(x0, top - s * 0.004, x1 - x0, s * 0.0022).fill(FOAM)
    for i in range(n):
        a = x0 + step * (i + 0.5)
        k.shade(cairo.LinearGradient(0, top, 0, y), [(0, FOAM, 0.9), (1, FOAM, 0.1)])
        k.box(a - s * 0.002, top + s * 0.022, s * 0.004, y - top - s * 0.02)
        c.fill()
    bx, by, u = x0 + (x1 - x0) * 0.80, top - s * 0.002, s * 0.00055
    with k.at(bx, by, u):
        k.svg("M-92 -26 L96 -26 Q92 2 70 4 L-70 4 Q-90 0 -92 -26Z").fill(ROOF)
        k.box(-94, -30, 192, 6, 3).fill(GILT)
        k.box(-72, -66, 140, 36, 5).fill("#f7e8c4")
        for i in range(6):
            k.box(-66 + i * 22.5, -60, 16, 23, 5).fill(LAMP if not k.other else "#6aa5de")
        k.svg("M-84 -66 Q-80 -82 -60 -84 L58 -84 Q76 -82 80 -66Z").fill(ROOF2)
        k.box(-84, -69, 164, 5, 2).fill(GILT)
        k.box(-12, -98, 24, 14, 5).fill(ROOF)
        k.dot(94, -40, 7).fill(LAMP)
    if not k.other:
        k.glow(bx, by - 44 * u, 130 * u, LAMP, 0.75, light=True)


def _house(k: Ink, roll, plain: bool = False) -> None:
    """600 wide and 520 high, with its feet in the water at y = 0. ``plain``: as the water shows it."""
    c = k.c
    glass = LAMP if not k.other else "#6a9fd0"

    def wall(x: float, y: float, a: float, b: float) -> None:
        k.box(x, y, a, b)
        k.shade(cairo.LinearGradient(x, 0, x + a, 0), [(0, STONE), (0.55, STONE), (1, STONE2)])
        c.fill()

    def gold(x: float, y: float, a: float, b: float) -> None:
        k.box(x, y, a, b)
        k.shade(cairo.LinearGradient(0, y, 0, y + b), [(0, GLEAM), (0.5, GILT), (1, OLD)])
        c.fill()

    def window(x: float, y: float, a: float, b: float) -> None:
        """Round at the top, y is its foot."""
        for grow, col in ((3.4, GILT), (0, glass)):
            r = a / 2 + grow
            c.new_path()
            c.move_to(x - r, y)
            c.line_to(x - r, y - b + r)
            c.arc(x, y - b + r - grow, r, math.pi, TAU)
            c.line_to(x + r, y)
            c.close_path()
            k.fill(col)
        if not plain:
            k.line(x, y, x, y - b).line(x - a / 2, y - b * 0.42, x + a / 2, y - b * 0.42).stroke(OLD if not k.other else "#ffffff", 1.6)

    def dome(x: float, y: float, r: float, high: float) -> None:
        c.move_to(x - r, y)
        c.curve_to(x - r * 1.08, y - high * 0.62, x - r * 0.42, y - high * 0.94, x, y - high)
        c.curve_to(x + r * 0.42, y - high * 0.94, x + r * 1.08, y - high * 0.62, x + r, y)
        c.close_path()
        k.shade(cairo.LinearGradient(x - r, 0, x + r, 0), [(0, ICE), (0.22, ROOF), (0.7, ROOF), (1, ROOF2)])
        c.fill()
        for i in range(-3, 4):
            c.move_to(x + i * r * 0.30, y)
            c.curve_to(x + i * r * 0.33, y - high * 0.58, x + i * r * 0.14, y - high * 0.90, x, y - high)
        k.stroke(GILT, max(1.5, r * 0.026))
        gold(x - r * 1.08, y - r * 0.05, r * 2.16, r * 0.12)

    def drop(x: float, y: float, r: float) -> None:
        c.move_to(x, y - r * 2.1)
        c.curve_to(x + r * 0.5, y - r * 1.1, x + r, y - r * 0.6, x + r, y)
        c.arc(x, y, r, 0, math.pi)
        c.curve_to(x - r, y - r * 0.6, x - r * 0.5, y - r * 1.1, x, y - r * 2.1)
        c.close_path()
        k.fill(HYDRO, keep=True)
        k.stroke(GILT, r * 0.26)
        k.oval(x - r * 0.35, y + r * 0.05, r * 0.18, r * 0.34, 0.4).fill("#ffffff", 0.9)
    # steps that go on under water
    for i, a in enumerate((372, 346, 322)):
        k.box(-a, -12 - i * 12, 2 * a, 13).fill(STONE if i % 2 else STONE2)
        k.box(-a, -12 - i * 12, 2 * a, 2.4).fill("#ffffff", 0.7)
    # the wings
    wall(-300, -134, 600, 98)
    wall(-276, -226, 552, 92)
    k.poly((-276, -226), (-254, -268), (254, -268), (276, -226))
    k.shade(cairo.LinearGradient(0, -268, 0, -226), [(0, ROOF), (1, ROOF2)])
    c.fill()
    for i in range(19):
        a = -252 + i * 28
        k.oval(a, -245, 6.4, 8.4).fill(GILT)
        k.oval(a, -245, 4.2, 6.0).fill(glass)
    for i in range(15):
        a = -266 + i * 38
        window(a, -40, 22, 74)
        k.box(a + 13.5, -132, 11, 96).fill(STONE2)
        k.box(a + 11.5, -132, 15, 6).box(a + 11.5, -42, 15, 6).fill(STONE)
        if abs(a) < 262:
            window(a, -146, 17, 62)
            k.box(a + 14.5, -222, 9, 84).fill(STONE2)
            if not plain:
                for j in range(4):
                    k.box(a - 11 + j * 6.4, -150, 2.6, 12).fill(STONE3)
                k.box(a - 14, -152, 28, 3).fill(GILT)
    gold(-306, -138, 612, 7)
    gold(-282, -230, 564, 7)
    for i in range(31):  # small urns along the edge
        k.dot(-300 + i * 20, -143, 3.1).fill(STONE)
    # a pavilion on each side
    for a in (-250, 250):
        wall(a - 52, -286, 104, 250)
        for b in (-50, 38):
            wall(a + b, -286, 12, 250)
        window(a, -44, 44, 92)
        window(a, -162, 36, 92)
        gold(a - 58, -142, 116, 7)
        gold(a - 58, -292, 116, 8)
        dome(a, -296, 47, 74)
        k.line(a, -368, a, -402).stroke(GILT, 3.4)
        drop(a, -404, 5.6)
    # the middle: drum, dome, lantern
    wall(-108, -330, 216, 66)
    for i in range(7):
        k.dot(-84 + i * 28, -300, 10.5).fill(GILT)
        k.dot(-84 + i * 28, -300, 7.6).fill(glass)
    gold(-114, -336, 228, 8)
    dome(0, -340, 106, 138)
    wall(-19, -506, 38, 32)
    window(0, -476, 13, 24)
    gold(-23, -510, 46, 6)
    dome(0, -512, 17, 28)
    k.line(0, -538, 0, -552).stroke(GILT, 4)
    drop(0, -560, 10.5)
    # the porch: six columns, a gable, a big drop in it
    wall(-122, -238, 244, 202)
    for i in range(5):
        window(-84 + i * 42, -40, 25, 96)
        window(-84 + i * 42, -150, 22, 66)
    for i in range(6):
        a = -105 + i * 42
        k.box(a - 8, -232, 16, 194)
        k.shade(cairo.LinearGradient(a - 8, 0, a + 8, 0), [(0, "#ffffff"), (0.4, STONE), (1, STONE3)])
        c.fill()
        gold(a - 11, -240, 22, 9)
        gold(a - 11, -44, 22, 8)
    gold(-134, -248, 268, 9)
    k.poly((-134, -248), (0, -312), (134, -248)).fill(STONE)
    k.poly((-106, -254), (0, -304), (106, -254)).fill(ROOF2)
    k.poly((-134, -248), (0, -312), (134, -248)).stroke(GILT, 5)
    drop(0, -266, 10)
    for m in (-1, 1):
        k.svg(f"M{m * 16} -260 Q{m * 38} -278 {m * 52} -262 Q{m * 64} -252 {m * 84} -257").stroke(GILT, 3.6)
        # someone in stone at each corner of the roof
        k.svg(f"M{m * 128} -248 L{m * 132} -282 L{m * 140} -282 L{m * 146} -248Z").fill(STONE)
        k.dot(m * 136, -288, 5.6).fill(STONE)
        k.svg(f"M{m * 134} -278 L{m * 150} -300").stroke(STONE, 4)
        k.dot(m * 151, -303, 4.2).fill(GILT)
    # the carpet comes down to the boats
    k.poly((-26, -36), (26, -36), (40, 0), (-40, 0)).fill("#a8324f")
    k.line(-23, -36, -35, 0).line(23, -36, 35, 0).stroke(GILT, 2.6)


def _arcs(k: Ink, x: float, y: float, q: float, s: float, behind: bool) -> None:
    """Jets that jump over the roof, one behind the other."""
    c = k.c
    k.round()
    for back, x0, x1, high, wide in ((True, -430, 150, 572, 10), (True, 430, -150, 572, 10), (True, -390, -20, 470, 7), (True, 390, 20, 470, 7), (False, -470, -215, 300, 8), (False, 470, 215, 300, 8), (False, -330, -120, 190, 6), (False, 330, 120, 190, 6)):
        if back != behind:
            continue
        pts = []
        for i in range(61):
            t = i / 60 * (1.0 if not back else 0.80)
            pts.append((x + (x0 + (x1 - x0) * t) * q, y - 4 * high * t * (1 - t) * q))
        for grow, col, a in ((3.4, HYDRO, 0.22), (1.6, ICE, 0.42), (0.62, FOAM, 0.95)):
            for i in range(0, 60, 4):
                part = pts[i:i + 5]
                k.poly(*part, close=False).stroke(col, wide * grow * q * (0.50 + 0.9 * i / 60), a * (1 - 0.72 * i / 60))
        roll = dice(int(abs(x0) + high))
        for _ in range(34):  # it comes apart at the end
            i = 26 + int(roll() * 34)
            px, py = pts[i]
            k.dot(px + (roll() - 0.5) * 60 * q, py + (roll() - 0.25) * 62 * q, (1.2 + 3.6 * roll() ** 2) * q).fill(FOAM if roll() < 0.7 else "#ffffff", 0.85)
        fx, fy = pts[0]
        if not k.other:
            k.glow(fx, fy, 60 * q, ICE, 0.8, light=True)
        k.oval(fx, fy, 30 * q, 6 * q).fill(FOAM, 0.9)
        k.oval(fx, fy, 46 * q, 10 * q).stroke(FOAM, 1.8 * q, 0.6)
    if behind and k.other:  # where the sun stands behind you
        for i, col in enumerate(("#e0708a", GILT, "#6fcf9b", ICE, "#9b8ce0")):
            c.new_path()
            c.arc(x, y - 20 * q, (560 - i * 13) * q, math.pi * 1.04, math.pi * 1.96)
            k.stroke(col, 13.5 * q, 0.36)


def _water(k: Ink, w: float, h: float, hz: float, s: float, mx: float, ox: float, roll) -> None:
    c, deep = k.c, h - hz
    for i in range(44):  # the moon's road
        t = i / 44
        y, wide = hz + deep * t ** 1.3, s * (0.10 + 0.13 * t) * (0.55 + 0.45 * math.sin(i * 2.3))
        x = mx + math.sin(i * 1.7) * s * 0.018 * (1 + t)
        k.box(x - wide / 2, y, wide, s * (0.0014 + 0.0045 * t), s * 0.001).fill("#f2ecd8" if not k.other else "#ffffff", 0.62 * (1 - 0.65 * t))
    for i in range(int(w / s * 90)):
        t = roll()
        x, y, long = roll() * w, hz + deep * t ** 1.4, s * (0.012 + 0.075 * t * roll())
        c.move_to(x, y)
        k.quad(x + long / 2, y - s * 0.0045 * t, x + long, y)
        k.stroke((HYDRO, ICE, FOAM)[int(roll() * 3)], s * (0.0010 + 0.0020 * t), 0.36)
    if not k.other:
        for i in range(24):  # and the light of the windows
            t = i / 24
            y = hz + s * 0.045 + deep * 0.42 * t
            for j in range(5):
                a = ox + s * (-0.27 + 0.135 * j) + math.sin(i * 1.9 + j) * s * 0.012
                k.box(a - s * 0.018, y, s * 0.036 * (0.5 + 0.5 * math.sin(i * 2.7 + j * 2)), s * (0.0014 + 0.002 * t)).fill(LAMP, 0.62 * (1 - t))
    k.shade(cairo.LinearGradient(0, hz, 0, hz + s * 0.012), [(0, FOAM, 0.55), (1, FOAM, 0)])
    k.box(0, hz, w, s * 0.012)
    c.fill()


def _whale(k: Ink) -> None:
    """All water. Nobody has found out how they do it."""
    c = k.c
    body = "M-128 62 C-118 -6 -58 -62 24 -66 C82 -68 122 -42 130 -12 C134 6 120 18 96 22 C50 30 6 28 -36 46 C-66 60 -92 74 -112 92Z"
    k.svg(body)
    k.shade(cairo.LinearGradient(-110, 80, 90, -70), [(0, "#0d2354"), (0.35, "#1f5aa8"), (0.75, HYDRO), (1, ICE)])
    c.fill()
    k.svg(body)
    with k.inside():
        k.svg("M130 4 C96 12 40 8 -8 26 C-44 40 -70 58 -92 96 L140 96Z").fill(FOAM, 0.92)
        for i in range(8):
            k.svg(f"M{128 - i * 3} {10 + i * 4.2} C{90 - i * 4} {16 + i * 4.4} {40 - i * 6} {12 + i * 5} {-6 - i * 9} {30 + i * 5}").stroke(HYDRO, 1.6, 0.75)
        for i in range(5):
            k.svg(f"M{-112 + i * 7} {60 - i * 3} C{-96 + i * 8} {2 + i * 3} {-44 + i * 8} {-44 + i * 9} {24 + i * 6} {-50 + i * 9}").stroke(FOAM, 1.5, 0.45)
    k.svg(body).stroke(FOAM, 2.6, 0.95)
    # flukes, fins, an eye
    k.svg("M-116 78 C-138 66 -164 62 -186 72 C-172 80 -160 92 -152 106 C-158 122 -158 138 -148 154 C-132 142 -118 118 -108 90Z")
    k.shade(cairo.LinearGradient(-180, 70, -110, 140), [(0, HYDRO), (1, "#0d2354")])
    c.fill_preserve()
    k.stroke(FOAM, 2.4, 0.9)
    k.svg("M34 14 C26 44 4 72 -26 86 C-28 58 -14 30 6 12Z").fill("#1f5aa8", keep=True)
    k.stroke(FOAM, 2.4, 0.9)
    k.svg("M-52 -30 C-58 -42 -70 -48 -80 -48 C-78 -36 -74 -26 -68 -18Z").fill(HYDRO)
    k.oval(92, -10, 4.4, 4.8).fill(NIGHT)
    k.dot(93.4, -11.6, 1.6).fill("#ffffff")
    k.svg("M82 -20 Q92 -25 101 -18").stroke(NIGHT, 1.8, 0.6)
    for d in ("M62 -66 C58 -92 44 -104 28 -106", "M64 -66 C66 -96 80 -108 96 -106", "M63 -66 L62 -112"):  # it blows
        k.round()
        k.svg(d).stroke(FOAM, 4.4, 0.85)
    for x, y, r in ((22, -100, 4), (12, -92, 2.6), (102, -100, 4), (110, -90, 2.6), (62, -120, 4), (50, -116, 2.4), (76, -117, 2.6)):
        k.dot(x, y, r).fill(FOAM, 0.95)


def _lantern(k: Ink, x: float, y: float, r: float, col: str, s: float) -> None:
    """A bubble with a light in it, on its way down the lake."""
    k.glow(x, y, r * 3.2, col, 0.75, light=True)
    k.dot(x, y, r).fill(col, 0.20)
    k.dot(x, y, r).stroke(FOAM, s * 0.0016, 0.9)
    k.c.new_sub_path()
    k.c.arc(x, y, r * 0.76, math.pi * 1.05, math.pi * 1.45)
    k.stroke("#ffffff", r * 0.11, 0.9)
    k.poly((x - r * 0.26, y + r * 0.34), (x + r * 0.26, y + r * 0.34), (x + r * 0.17, y + r * 0.52), (x - r * 0.17, y + r * 0.52)).fill(GILT)
    k.c.move_to(x, y - r * 0.38)
    k.c.curve_to(x + r * 0.32, y, x + r * 0.2, y + r * 0.30, x, y + r * 0.32)
    k.c.curve_to(x - r * 0.2, y + r * 0.30, x - r * 0.32, y, x, y - r * 0.38)
    k.fill("#ffffff")
    for i in range(4):
        k.oval(x, y + r * (1.35 + 0.28 * i), r * (0.6 - 0.12 * i), r * 0.055).fill(col, 0.6 - 0.12 * i)


def _sail(k: Ink, x: float, y: float, u: float, col: str) -> None:
    k.oval(x, y + u * 0.03, u * 0.62, u * 0.05).fill("#2677b4", 0.45)
    k.line(x, y - u * 0.1, x, y - u * 1.35).stroke(OLD, u * 0.03)
    k.c.move_to(x + u * 0.04, y - u * 1.30)
    k.quad(x + u * 0.74, y - u * 0.75, x + u * 0.56, y - u * 0.20)
    k.c.line_to(x + u * 0.04, y - u * 0.20)
    k.fill("#ffffff")
    k.poly((x + u * 0.04, y - u * 0.62), (x + u * 0.60, y - u * 0.54), (x + u * 0.60, y - u * 0.40), (x + u * 0.04, y - u * 0.46)).fill(col)
    k.c.move_to(x - u * 0.04, y - u * 1.10)
    k.quad(x - u * 0.10, y - u * 0.5, x - u * 0.46, y - u * 0.20)
    k.c.line_to(x - u * 0.04, y - u * 0.20)
    k.fill(col)
    k.poly((x - u * 0.58, y - u * 0.16), (x + u * 0.66, y - u * 0.16), (x + u * 0.48, y + u * 0.04), (x - u * 0.44, y + u * 0.04)).fill("#ffffff")
    k.box(x - u * 0.58, y - u * 0.17, u * 1.24, u * 0.045).fill(GILT)


def _otter(k: Ink, x: float, y: float, q: float) -> None:
    """On its back, with a shell. It has seen the show."""
    fur, pale, dark = "#8a6248", "#e6d2b8", "#3b2a22"
    with k.at(x, y, q):
        k.round()
        k.oval(4, 14, 150, 20).fill("#2677b4", 0.45)
        k.svg("M88 6 Q140 -6 168 10 Q138 18 92 18Z").fill(fur)
        k.oval(16, 2, 90, 27).fill(fur)
        k.oval(16, -7, 74, 19).fill(pale)
        for a in (88, 104):
            k.oval(a, -14, 9, 14, 0.4).fill(fur, keep=True)
            k.stroke(dark, 1.8, 0.4)
        k.oval(-78, -14, 36, 31).fill(fur)
        k.dot(-104, -36, 9).fill(fur)
        k.dot(-52, -38, 9).fill(fur)
        k.oval(-80, -6, 24, 18).fill(pale)
        k.oval(-80, -14, 7, 5).fill(dark)
        k.svg("M-96 -22 Q-91 -27 -86 -22 M-73 -22 Q-68 -27 -63 -22").stroke(dark, 3)
        k.svg("M-80 -9 L-80 -4 M-88 -2 Q-80 4 -72 -2").stroke(dark, 2.2)
        for m in (-1, 1):
            k.line(-80 + m * 14, -5, -80 + m * 34, -9).line(-80 + m * 14, -1, -80 + m * 33, 2)
        k.stroke(dark, 1.2, 0.7)
        k.svg("M-30 -14 Q-8 -36 10 -30 M50 -14 Q38 -34 24 -30").stroke(fur, 14)
        k.svg("M0 -34 Q2 -58 18 -60 Q34 -58 36 -34 Q18 -26 0 -34Z").fill("#e0708a")
        k.line(18, -59, 18, -32).line(10, -57, 8, -33).line(26, -57, 28, -33).stroke("#ffffff", 2, 0.7)
        k.svg("M-126 12 Q-60 24 10 16 Q80 8 140 14").stroke("#ffffff", 3.4, 0.8)


def _curtains(k: Ink, w: float, h: float, s: float) -> None:
    """You have a box."""
    c = k.c
    for m, x in ((1, 0.0), (-1, w)):  # the sides, tied back
        def at(a: float) -> float:
            return x + m * s * a
        c.move_to(at(-0.02), -5)
        c.line_to(at(0.205), -5)
        c.curve_to(at(0.20), h * 0.26, at(0.13), h * 0.46, at(0.052), h * 0.585)
        c.curve_to(at(0.115), h * 0.70, at(0.135), h * 0.86, at(0.125), h + 5)
        c.line_to(at(-0.02), h + 5)
        c.close_path()
        k.shade(cairo.LinearGradient(at(0), 0, at(0.20), 0), [(0, VELVET3), (0.5, VELVET2), (1, VELVET)])
        c.fill_preserve()
        c.save()
        c.clip()
        for i in range(8):  # folds
            t = i / 7
            c.move_to(at(0.01 + 0.19 * t), -5)
            c.curve_to(at(0.01 + 0.185 * t), h * 0.26, at(0.005 + 0.12 * t), h * 0.46, at(0.004 + 0.046 * t), h * 0.585)
            c.curve_to(at(0.005 + 0.105 * t), h * 0.70, at(0.006 + 0.125 * t), h * 0.86, at(0.006 + 0.115 * t), h + 5)
            k.stroke(VELVET3 if i % 2 else VELVET, s * (0.013 if i % 2 else 0.009), 0.75)
        c.restore()
        # the gilt edge
        c.move_to(at(0.205), -5)
        c.curve_to(at(0.20), h * 0.26, at(0.13), h * 0.46, at(0.052), h * 0.585)
        c.curve_to(at(0.115), h * 0.70, at(0.135), h * 0.86, at(0.125), h + 5)
        k.stroke(OLD, s * 0.0085, keep=True)
        k.stroke(GILT, s * 0.0055, keep=True)
        k.stroke(GLEAM, s * 0.0014)
        # the rope and its tassel
        k.round()
        c.move_to(at(-0.01), h * 0.566)
        k.quad(at(0.03), h * 0.60, at(0.064), h * 0.582)
        k.stroke(SHADE, s * 0.017, keep=True)
        k.stroke(GILT, s * 0.013, keep=True)
        c.set_dash([s * 0.003, s * 0.0055])
        k.stroke(OLD, s * 0.013, 0.8)
        c.set_dash([])
        tx, ty = at(0.046), h * 0.600
        k.dot(tx, ty, s * 0.0125).fill(GILT)
        k.dot(tx - s * 0.003, ty - s * 0.004, s * 0.004).fill(GLEAM)
        k.poly((tx - s * 0.009, ty + s * 0.010), (tx + s * 0.009, ty + s * 0.010), (tx + s * 0.017, ty + s * 0.072), (tx - s * 0.017, ty + s * 0.072))
        k.shade(cairo.LinearGradient(tx - s * 0.017, 0, tx + s * 0.017, 0), [(0, GLEAM), (0.5, GILT), (1, OLD)])
        c.fill()
        for i in range(-2, 3):
            k.line(tx + s * 0.003 * i, ty + s * 0.014, tx + s * 0.0062 * i, ty + s * 0.071)
        k.stroke(SHADE, s * 0.0011, 0.6)
    # swags along the top
    n = max(3, round(w / s * 2.9))
    step = w / n
    for i in range(n):
        x0, x1, low = i * step, (i + 1) * step, s * 0.112
        c.move_to(x0 - 2, -5)
        c.line_to(x1 + 2, -5)
        c.line_to(x1, s * 0.016)
        c.curve_to(x1 - step * 0.16, low * 1.14, x0 + step * 0.16, low * 1.14, x0, s * 0.016)
        c.close_path()
        k.shade(cairo.LinearGradient(0, 0, 0, low), [(0, VELVET3), (0.55, VELVET2), (1, VELVET)])
        c.fill()
        for j in range(1, 5):
            t = j / 5
            c.move_to(x0, s * 0.016 * t)
            c.curve_to(x0 + step * 0.16, low * 1.14 * t, x1 - step * 0.16, low * 1.14 * t, x1, s * 0.016 * t)
        k.stroke(VELVET3, s * 0.0048, 0.65)
        for pen, col, off in ((0.010, OLD, 0.0), (0.0066, GILT, 0.0), (0.0016, GLEAM, -0.0016)):
            c.move_to(x0, s * (0.016 + off))
            c.curve_to(x0 + step * 0.16, low * 1.14 + s * off, x1 - step * 0.16, low * 1.14 + s * off, x1, s * (0.016 + off))
            k.stroke(col, s * pen)
        for j in range(1, 24):  # fringe
            t = j / 24
            px = (1 - t) ** 3 * x0 + 3 * (1 - t) ** 2 * t * (x0 + step * 0.16) + 3 * (1 - t) * t * t * (x1 - step * 0.16) + t ** 3 * x1
            py = ((1 - t) ** 3 + t ** 3) * s * 0.016 + 3 * t * (1 - t) * low * 1.14
            k.line(px, py + s * 0.003, px, py + s * 0.0135)
        k.stroke(GILT, s * 0.0024)
    for i in range(n + 1):
        x0 = i * step
        k.poly((x0 - s * 0.016, -5), (x0 + s * 0.016, -5), (x0 + s * 0.024, s * 0.082), (x0, s * 0.097), (x0 - s * 0.024, s * 0.082)).fill(VELVET2)
        k.line(x0 - s * 0.006, 0, x0 - s * 0.010, s * 0.086).line(x0 + s * 0.006, 0, x0 + s * 0.010, s * 0.086).stroke(VELVET3, s * 0.003, 0.8)
        k.poly((x0 - s * 0.024, s * 0.082), (x0, s * 0.097), (x0 + s * 0.024, s * 0.082), close=False).stroke(GILT, s * 0.0055)
        k.dot(x0, s * 0.012, s * 0.0155).fill(OLD)
        k.dot(x0, s * 0.011, s * 0.0125).fill(GILT)
        k.dot(x0, s * 0.011, s * 0.006).fill(HYDRO)


def _rail(k: Ink, w: float, h: float, s: float) -> None:
    c, y = k.c, h * 0.928
    n = round(w / s * 15)
    step = w / n
    for i in range(n + 1):
        x = i * step
        c.move_to(x - s * 0.006, y)
        c.curve_to(x - s * 0.004, y + s * 0.022, x - s * 0.023, y + s * 0.030, x - s * 0.016, y + s * 0.052)
        c.curve_to(x - s * 0.010, y + s * 0.066, x - s * 0.006, y + s * 0.07, x - s * 0.010, h + 3)
        c.line_to(x + s * 0.010, h + 3)
        c.curve_to(x + s * 0.006, y + s * 0.07, x + s * 0.010, y + s * 0.066, x + s * 0.016, y + s * 0.052)
        c.curve_to(x + s * 0.023, y + s * 0.030, x + s * 0.004, y + s * 0.022, x + s * 0.006, y)
        c.close_path()
        k.shade(cairo.LinearGradient(x - s * 0.02, 0, x + s * 0.02, 0), [(0, STONE), (0.45, STONE2), (1, STONE3)])
        c.fill()
        k.box(x - s * 0.009, y + s * 0.016, s * 0.018, s * 0.0045, s * 0.002).fill(GILT)
    k.box(0, y - s * 0.020, w, s * 0.030)
    k.shade(cairo.LinearGradient(0, y - s * 0.020, 0, y + s * 0.010), [(0, "#ffffff"), (0.25, STONE), (0.7, STONE2), (1, STONE3)])
    c.fill()
    k.box(0, y + s * 0.007, w, s * 0.0055).fill(GILT)
    k.box(0, y + s * 0.0125, w, s * 0.006).fill(NIGHT if not k.other else "#2f69ad", 0.35)


def _guest(k: Ink, x: float, y: float, q: float) -> None:
    """In a tailcoat, with glasses on a stick. The small hat is on purpose."""
    c, dark, coat, coat2, hair = k.c, "#081029", "#2b55ad", "#1a3678", "#dcebf8"
    with k.at(x, y, q):
        k.round()
        # skirts of the coat, trousers behind
        k.svg("M-40 -120 L40 -120 L46 10 L-46 10Z").fill("#e9eff8")
        k.svg("M-50 -176 Q-66 -90 -84 10 L-14 10 Q-6 -60 0 -118 Q6 -60 14 10 L84 10 Q66 -90 50 -176Z").fill(coat, keep=True)
        k.stroke(dark, 4)
        k.svg("M-14 8 Q-6 -60 0 -118 Q6 -60 14 8").stroke(GILT, 4)
        k.svg("M26 -170 Q58 -90 84 10 L46 10 Q40 -80 14 -150Z").fill(dark, 0.26)
        # back, waist
        k.svg("M-52 -262 Q0 -280 52 -262 Q58 -210 48 -168 Q0 -154 -48 -168 Q-58 -210 -52 -262Z").fill(coat, keep=True)
        k.stroke(dark, 4)
        k.svg("M14 -270 Q34 -270 52 -262 Q58 -210 48 -168 Q36 -164 24 -162 Q34 -210 14 -270Z").fill(dark, 0.26)
        k.svg("M-46 -176 Q0 -162 46 -176").stroke(GILT, 6)
        k.svg("M0 -268 L0 -168").stroke(dark, 2.4, 0.6)
        for m in (-1, 1):
            k.dot(m * 15, -182, 4.6).fill(GILT)
            k.svg(f"M{m * 30} -268 Q{m * 26} -220 {m * 30} -172").stroke(coat2, 3)
        # one hand on the rail, one with the glasses
        k.svg("M-48 -250 Q-84 -220 -92 -168 L-98 -140").stroke(dark, 29)
        k.svg("M-48 -250 Q-84 -220 -92 -168 L-98 -142").stroke(coat, 22)
        k.svg("M-106 -150 L-88 -144").stroke("#ffffff", 13)
        k.oval(-101, -130, 12, 9).fill("#f4f7fc")
        k.svg("M48 -250 Q92 -236 98 -276 L80 -318").stroke(dark, 28)
        k.svg("M48 -250 Q92 -236 98 -276 L81 -316").stroke(coat2, 21)
        k.svg("M88 -322 L74 -314").stroke("#ffffff", 13)
        k.dot(75, -327, 10).fill("#f4f7fc")
        k.line(75, -326, 58, -352).stroke(GILT, 4.4)
        # collar, hair, hat
        k.svg("M-32 -266 Q0 -252 32 -266 L28 -290 Q0 -278 -28 -290Z").fill("#ffffff", keep=True)
        k.stroke(dark, 3)
        k.svg("M-44 -322 Q-48 -378 0 -382 Q48 -378 44 -322 Q48 -296 40 -276 Q30 -290 24 -276 Q14 -262 4 -276 Q-8 -262 -16 -276 Q-26 -262 -34 -278 Q-46 -290 -44 -322Z").fill(hair, keep=True)
        k.stroke(dark, 4)
        k.svg("M-30 -368 Q-38 -330 -30 -288 M-10 -376 Q-14 -330 -8 -286 M16 -376 Q20 -330 14 -286").stroke("#8fb4dc", 3.4)
        k.svg("M-34 -278 Q-30 -300 -26 -280 M24 -276 Q30 -300 38 -280").stroke(HYDRO, 4)
        k.svg("M44 -346 L60 -352 L64 -340 L46 -334Z").fill(GILT, keep=True)
        k.stroke(dark, 2.4)
        with k.at(-15, -376, 1, turn=-0.24):
            k.oval(0, 0, 41, 9).fill(coat2, keep=True)
            k.stroke(dark, 3.4)
            k.svg("M-24 -2 L-28 -48 Q0 -56 28 -48 L24 -2 Q0 6 -24 -2Z").fill(coat, keep=True)
            k.stroke(dark, 3.4)
            k.svg("M-25 -14 Q0 -6 25 -14 L24 -3 Q0 5 -24 -3Z").fill(GILT)
            k.svg("M20 -14 C40 -40 38 -60 24 -74 C16 -56 14 -34 20 -14Z").fill(ICE, keep=True)
            k.stroke(dark, 2.4)
        # what the moon gives them
        k.svg("M-43 -330 Q-44 -366 -18 -377 M-60 -243 Q-88 -214 -96 -166 M-54 -168 Q-68 -90 -82 -10").stroke(FOAM, 3.6, 0.95)


def _tea(k: Ink, w: float, h: float, s: float) -> None:
    """They went to look at the otter. Somebody took the chance."""
    c, y, q = k.c, h * 0.928 - s * 0.016, s * 0.00115
    dark = "#2a4a78"
    with k.at(w * 0.27, y, q):
        k.round()
        # the hat, left behind
        k.oval(-118, -6, 52, 10).fill("#2b55ad", keep=True)
        k.stroke(dark, 3)
        k.svg("M-148 -8 L-153 -64 Q-118 -74 -83 -64 L-88 -8 Q-118 2 -148 -8Z").fill("#3a6cc8", keep=True)
        k.stroke(dark, 3)
        k.svg("M-149 -24 Q-118 -14 -87 -24 L-88 -9 Q-118 1 -148 -9Z").fill(GILT)
        k.svg("M-92 -24 C-68 -56 -70 -80 -86 -96 C-96 -74 -98 -48 -92 -24Z").fill(ICE, keep=True)
        k.stroke(dark, 2.4)
        # a stand with cake
        k.box(-6, -52, 12, 50).fill(GILT)
        k.oval(0, -3, 34, 6).fill(GILT)
        k.oval(0, -54, 66, 9).fill("#ffffff", keep=True)
        k.stroke(GILT, 3)
        for a, icing in ((-34, "#e0708a"), (24, "#6ecbe8")):
            k.svg(f"M{a - 24} -58 L{a - 24} -92 L{a + 26} -86 L{a + 26} -58Z").fill("#fff2d9")
            k.svg(f"M{a - 24} -82 L{a + 26} -78 L{a + 26} -71 L{a - 24} -74Z").fill(icing)
            k.svg(f"M{a - 27} -90 Q{a} -106 {a + 29} -86 L{a + 28} -80 Q{a + 20} -70 {a + 14} -82 Q{a + 4} -70 {a - 4} -84 Q{a - 14} -72 {a - 27} -84Z").fill(icing if a < 0 else "#ffffff", keep=True)
            k.stroke(dark, 2, 0.45)
            k.dot(a - 4, -106, 8.5).fill("#c93b56")
            k.svg(f"M{a - 4} -114 Q{a} -126 {a + 9} -128").stroke("#3e8e66", 2.6)
        # tea
        k.oval(118, -4, 38, 6.500).fill("#ffffff", keep=True)
        k.stroke(GILT, 2.6)
        k.svg("M90 -44 L146 -44 Q144 -12 128 -7 L108 -7 Q92 -12 90 -44Z").fill("#ffffff")
        k.svg("M145 -38 Q168 -38 162 -24 Q156 -13 139 -16").stroke("#ffffff", 6.5)
        k.oval(118, -44, 28, 6).fill("#c8853e", keep=True)
        k.stroke(GILT, 3)
        k.svg("M92 -30 Q118 -22 144 -30").stroke(HYDRO, 3.4)
        for a in (110, 126):
            k.svg(f"M{a} -56 Q{a - 9} -68 {a} -80 Q{a + 9} -92 {a + 1} -102").stroke("#ffffff", 4, 0.85)
        # the thief
        with k.at(196, 0, 1.22):
            k.line(-4, -20, -6, 0).line(12, -20, 12, 0).stroke("#e0955c", 4)
            k.line(-16, 0, 2, 0).line(4, 0, 22, 0).stroke("#e0955c", 4)
            k.svg("M-34 -86 C-22 -66 -34 -34 0 -20 C36 -14 66 -26 98 -38 C76 -52 46 -66 18 -72 C6 -80 0 -92 -4 -98Z").fill("#ffffff", keep=True)
            k.stroke(dark, 2.2, 0.5)
            k.svg("M2 -56 C28 -62 60 -48 100 -36 C70 -26 30 -20 8 -32 Q-4 -42 2 -56Z").fill("#9db4cf")
            k.svg("M70 -44 L104 -35 L80 -30Z").fill(dark)
            k.dot(-19, -96, 20).fill("#ffffff", keep=True)
            k.stroke(dark, 2.2, 0.5)
            k.oval(-10, -88, 15, 13).fill("#ffffff")
            k.svg("M-36 -100 L-64 -93 Q-68 -86 -60 -85 L-35 -90Z").fill(GILT, keep=True)
            k.stroke(dark, 1.8, 0.6)
            k.dot(-26, -101, 3.4).fill(dark)
            k.dot(-66, -84, 8).fill("#c93b56")
            k.svg("M-66 -92 Q-66 -102 -58 -107").stroke("#3e8e66", 2.4)
