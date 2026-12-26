"""The train yard at night: somebody has just finished a piece along a whole car and takes one more look at it.
In a light palette it is the morning after, and everybody can see it."""

from __future__ import annotations

import math

import cairo

from .ink import TAU, Ink, dice

STYLE = ("yard", "Train yard")
HOME, LATE = "Wildstyle Night Yard", "Wildstyle Chrome Wall"
INK, NIGHT = "#05081a", "#0b1026"
LIME, PINK, SUN, BLUE, GRAPE, AQUA, CLAY, MINT, CHROME = "#c6ff3d", "#ff3d9e", "#ffd84d", "#5b8cff", "#a45cff", "#22e6f2", "#ff7a45", "#3bf0a5", "#f2f5ff"
# what is made of night and steel looks different in the morning; paint does not
OTHER = {"light": "day", NIGHT: "#bcd2ff", "#131a45": "#d3e0ff", "#3a2a78": "#eef3ff", "#7a3f96": "#fff3e4", "#080d22": "#8b9ad0", "#0d1431": "#a5b2e0", "#ffd98a": "#eaf0ff", "#f6f0d8": "#fff6d0", "#39457f": "#c3cdee", "#2c3666": "#aab6de",
         "#232c57": "#98a5d2", "#4a5794": "#dfe6fb", "#161c3c": "#6f7cae", "#0e132c": "#565f8c", "#10162f": "#7d88b4", "#1b2244": "#98a2ca", "#242c55": "#b4bcdc", "#060918": "#2a3158", "#5c679c": "#edf1ff"}

# The letters: strokes as broad as a roller, and arrows. A unit is a hundredth of their height.
LETTERS = (
    (((14, 102), (17, 40), (12, 6)), ((-16, 16), (12, 7), (50, 2), (66, 18), (60, 40), (22, 52)), ((36, 50), (56, 76), (72, 104))),
    (((92, 100), (95, 60), (92, 14)), ((78, 98), (106, 101))),
    (((160, 34), (150, 10), (126, 6), (110, 26), (110, 74), (126, 98), (152, 92), (163, 70)),),
    (((184, 100), (186, 56), (182, 6)), ((178, 9), (206, 5), (232, 10)), ((186, 54), (218, 50)), ((180, 98), (208, 102), (236, 92))),
)
ARROWS = (((-16, 16), 200, 17), ((72, 104), 62, 18), ((92, 14), -92, 20), ((163, 70), -62, 17), ((232, 10), 12, 17), ((236, 92), -24, 18), ((218, 50), -4, 13))
OWNER = (0, 0, 1, 2, 3, 3, 3)


def draw(k: Ink, w: int, h: int, seed: int = 0) -> None:
    roll, s, c = dice(77 + seed * 31), min(w, h), k.c
    ground = h * 0.845
    k.shade(cairo.LinearGradient(0, 0, 0, ground), [(0, NIGHT), (0.4, "#131a45"), (0.72, "#3a2a78"), (1, "#7a3f96")])
    c.paint()
    if not k.other:
        for _ in range(170):
            y = roll() ** 1.5 * h * 0.5
            k.dot(roll() * w, y, s * (0.0006 + 0.0018 * roll() ** 3)).fill(CHROME, 0.25 + roll() * 0.7)
    mx, my, mr = w * 0.845, h * 0.155, s * 0.085
    k.glow(mx, my, mr * 3.6, "#f6f0d8", 0.35, light=True)
    k.dot(mx, my, mr).fill("#f6f0d8", keep=True)
    with k.inside():  # printed in dots, like everything here
        step = mr / 7
        for j in range(-9, 10):
            for i in range(-9, 10):
                r = step * 0.62 * max(0.0, (i + j + 5) / 15)
                k.dot(mx + (i + (j % 2) / 2) * step, my + j * step, r)
        k.fill(PINK if not k.other else CLAY, 0.55)
    _town(k, w, ground, s, dice(5 + seed))
    _wires(k, w, h, s)
    # the car: as long as the picture, and a little longer
    top, low = h * 0.335, ground - s * 0.035
    _car(k, -w * 0.05, top, w * 1.1, low - top, s)
    _piece(k, w, top, low, s, seed)
    _rails(k, w, h, ground, s, dice(9 + seed))
    _writer(k, w * 0.175, h * 0.972, s)
    for i, (x, col) in enumerate(((0.26, PINK), (0.285, LIME), (0.318, AQUA), (0.79, SUN))):
        _can(k, w * x, h * (0.965 + 0.008 * (i % 2)), s * 0.052, col, 0 if i != 2 else 1.45)


def _town(k: Ink, w: float, base: float, s: float, roll) -> None:
    for far, col, tall in ((0, "#0d1431", 0.5), (1, "#080d22", 0.36)):
        x = -s * 0.02
        while x < w:
            bw, bh = s * (0.05 + roll() * 0.09), s * (tall + roll() * 0.2)
            k.box(x, base - bh, bw, bh).fill(col)
            if roll() < 0.35:
                k.box(x + bw * 0.3, base - bh - s * 0.03, bw * 0.3, s * 0.03).fill(col)
            if roll() < 0.22:  # a water tank
                tx, ty, q = x + bw * 0.5, base - bh, s * 0.018
                k.poly((tx - q, ty - q * 1.2), (tx + q, ty - q * 1.2), (tx + q, ty - q * 3), (tx, ty - q * 4), (tx - q, ty - q * 3)).fill(col)
                k.line(tx - q * 0.8, ty, tx - q * 0.8, ty - q * 1.4).line(tx + q * 0.8, ty, tx + q * 0.8, ty - q * 1.4).stroke(col, s * 0.0024)
            cell = s * 0.0115
            for j in range(int(bh / cell / 1.7)):
                for i in range(int(bw / cell / 1.6)):
                    if roll() < (0.16 if not k.other else 0.5):
                        k.box(x + cell * (0.7 + i * 1.6), base - bh + cell * (0.9 + j * 1.7), cell * 0.7, cell * 0.8)
            k.fill("#ffd98a", 0.75 if far else 0.45)
            x += bw * (0.92 + roll() * 0.25)


def _wires(k: Ink, w: float, h: float, s: float) -> None:
    x = w * 0.69
    k.poly((x - s * 0.006, h * 0.4), (x - s * 0.004, h * 0.05), (x + s * 0.004, h * 0.05), (x + s * 0.006, h * 0.4)).fill("#060918")
    for y, l in ((0.075, 0.06), (0.115, 0.045)):
        k.box(x - s * l, h * y, 2 * s * l, s * 0.007).fill("#060918")
    for y, l, end, sag in ((0.075, -0.06, 0.02, 0.07), (0.075, 0.06, 0.05, 0.08), (0.115, 0.045, 0.1, 0.06)):
        k.c.move_to(-s * 0.02, h * end)
        k.quad(w * 0.34, h * (y + sag), x + s * l, h * y)
        k.stroke("#060918", s * 0.0022)
        k.c.move_to(x + s * l, h * y)
        k.quad(w * 0.86, h * (y + sag * 0.7), w * 1.02, h * end)
        k.stroke("#060918", s * 0.0022)
    # shoes on the wire, as it should be
    for q in (0.3,):
        px, py = w * 0.34, h * 0.125
        for dx, turn in ((-0.008, 0.3), (0.011, -0.2)):
            k.line(px, py - s * 0.024, px + s * dx, py + s * 0.03).stroke("#060918", s * 0.002)
            with k.at(px + s * dx, py + s * 0.03, s * 0.001, turn=turn):
                k.svg("M-4 0 L6 0 L8 10 L24 16 Q30 20 28 26 L-6 26 Z").fill("#060918")
        assert q


def _car(k: Ink, x: float, y: float, w: float, h: float, s: float) -> None:
    c = k.c
    k.shade(cairo.LinearGradient(0, y, 0, y + h), [(0, "#4a5794"), (0.07, "#39457f"), (0.55, "#2c3666"), (1, "#232c57")])
    k.box(x, y, w, h)
    c.fill()
    k.box(x, y - s * 0.012, w, s * 0.016).fill("#161c3c")
    k.box(x, y + s * 0.004, w, s * 0.004).fill(CHROME, 0.25)
    step = s * 0.043
    for i in range(int(w / step) + 1):  # ribs
        k.box(x + i * step, y + s * 0.016, step * 0.2, h - s * 0.03).fill("#161c3c", 0.32)
        k.box(x + i * step + step * 0.2, y + s * 0.016, step * 0.09, h - s * 0.03).fill(CHROME, 0.10)
    for q in (0.018, 0.985):
        k.box(x, y + h * q, w, s * 0.006).fill("#161c3c", 0.5)
    for i in range(int(w / step / 1.0)):
        k.dot(x + (i + 0.6) * step, y + h * 0.975, s * 0.0024).fill(CHROME, 0.35)
    k.box(x, y + h, w, s * 0.024).fill("#0e132c")


def _shape(k: Ink, u: float, fat: float, letters=range(4)) -> None:
    """Paints the letters asked for with the colour that is set, ``fat`` units broader than they are."""
    c = k.c
    c.set_line_join(cairo.LINE_JOIN_MITER)
    c.set_miter_limit(3)
    c.set_line_cap(cairo.LINE_CAP_BUTT)
    for n in letters:
        for stroke in LETTERS[n]:
            k.poly(*((a * u, b * u) for a, b in stroke), close=False)
            c.set_line_width((23 + 2 * fat) * u)
            c.stroke()
        for (ax, ay), turn, size in (a for a, o in zip(ARROWS, OWNER) if o == n):
            t = math.radians(turn)
            pts = [(-3, -size - fat * 1.5), (size * 1.35 + fat * 2, 0), (-3, size + fat * 1.5), (-3 - fat * 0.8, 0)]
            k.poly(*(((ax + px * math.cos(t) - py * math.sin(t)) * u, (ay + px * math.sin(t) + py * math.cos(t)) * u) for px, py in pts))
            c.fill()


def _piece(k: Ink, w: float, top: float, low: float, s: float, seed: int) -> None:
    c, roll = k.c, dice(3 + seed)
    high = (low - top) * 0.80
    u = min(high / 112, w * 0.72 / 262)
    x0, y0 = w * 0.53 - 112 * u, (top + low) / 2 - 53 * u
    # a cloud to stand on
    blobs = [(x0 + (-24 + i * 23.6 + roll() * 9) * u, y0 + (50 + math.sin(i * 1.9) * 27 + roll() * 12) * u, (31 + roll() * 15) * u) for i in range(12)]
    blobs += [(x0 + (i * 44 + 10) * u, y0 + (102 + roll() * 12) * u, (20 + roll() * 10) * u) for i in range(6)]
    for grow, col in ((5.2, INK), (3.4, CHROME), (1.7, INK), (0, None)):
        for bx, by, r in blobs:
            k.dot(bx, by, r + grow * u)
        if col:
            k.fill(col)
        else:
            k.shade(cairo.LinearGradient(x0, y0, x0 + 240 * u, y0 + 110 * u), [(0, GRAPE), (0.45, BLUE), (1, GRAPE)])
            c.fill()
    c.save()
    for bx, by, r in blobs:
        k.dot(bx, by, r)
    c.clip()
    for i in range(70):  # bubbles and dots in it
        bx, by, r = x0 + (-55 + roll() * 330) * u, y0 + (-10 + roll() * 150) * u, (1.5 + roll() ** 2 * 7) * u
        k.dot(bx, by, r).fill(AQUA if roll() < 0.6 else PINK, 0.55)
        k.dot(bx - r * 0.25, by - r * 0.3, r * 0.3).fill(CHROME, 0.8)
    c.restore()
    for _ in range(26):  # what missed the wall it was meant for
        bx, by = x0 + (-60 + roll() * 350) * u, y0 + (-22 + roll() * 150) * u
        for _ in range(9):
            k.dot(bx + (roll() - 0.5) * 16 * u, by + (roll() - 0.5) * 16 * u, 0.7 * u * roll())
        k.fill((LIME, PINK, SUN, AQUA)[int(roll() * 4)], 0.8)
    for x, y, long, col in ((22, 118, 20, PINK), (64, 121, 31, PINK), (118, 116, 24, PINK), (150, 113, 13, PINK), (196, 117, 34, PINK), (222, 108, 17, PINK), (-30, 96, 24, GRAPE), (246, 100, 28, GRAPE)):
        px, py, wide = x0 + x * u, y0 + y * u, (1.5 + roll() * 1.2) * u
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        k.line(px, py - 40 * u, px, py + long * u).stroke(INK, wide * 2 + 2.6 * u)
        k.line(px, py - 40 * u, px, py + long * u).stroke(col, wide * 2)
    with k.at(x0, y0):
        with k.at(0, 0, turn=-0.035):
            far = 15
            for d in range(far, 0, -1):  # pushed out to the lower left
                c.save()
                c.translate(-d * 0.95 * u, d * 0.85 * u)
                k.use(INK)
                _shape(k, u, 3.4 if d in (far, far - 1) else 2.4)
                c.restore()
            for d in range(far - 2, 0, -1):
                c.save()
                c.translate(-d * 0.95 * u, d * 0.85 * u)
                c.set_source_rgb(*k.rgb(k.mix(PINK, "#7a1f8f", d / far)))
                _shape(k, u, 0.6)
                c.restore()
            k.use(INK)
            _shape(k, u, 6)
            k.use(CHROME)
            _shape(k, u, 4.4)
            for n in range(4):
                k.use(INK)
                _shape(k, u, 2.6, (n,))
                c.push_group()
                k.use(INK)
                _shape(k, u, -0.6, (n,))
                mask = c.pop_group()
                c.push_group()
                k.shade(cairo.LinearGradient(0, -8 * u, 0, 108 * u), [(0, SUN), (0.24, LIME), (0.56, MINT), (0.86, AQUA), (1, BLUE)])
                c.paint()
                for j in range(9):  # the fade is dots, from close by
                    for i in range(46):
                        k.dot((i * 6 + (j % 2) * 3 - 20) * u, (60 + j * 5.4) * u, (0.5 + j * 0.24) * u)
                k.fill(BLUE, 0.5)
                for q in range(-2, 9):
                    qx = (q * 33 + 9) * u
                    k.poly((qx, 14 * u), (qx + 34 * u, -14 * u), (qx + 41 * u, -14 * u), (qx + 7 * u, 14 * u)).fill(CHROME, 0.75)
                fill = c.pop_group()
                c.set_source(fill)
                c.mask(mask)
                # a wet edge at the upper right of every stroke
                c.push_group()
                c.save()
                k.use(CHROME)
                _shape(k, u, -5.5, (n,))
                c.set_operator(cairo.OPERATOR_DEST_OUT)
                c.translate(-1.7 * u, 1.7 * u)
                k.use(INK)
                _shape(k, u, -5.5, (n,))
                c.restore()
                c.pop_group_to_source()
                c.paint_with_alpha(0.92)
            for x, y, r in ((52, 0, 13), (152, 12, 11), (228, 98, 10), (100, 62, 7), (14, 98, 8)):
                _spark(k, x * u, y * u, r * u)
    _crown(k, x0 + 118 * u, y0 - 17 * u, 1.05 * u)
    # tags of those who were here before
    for x, y, t, col, d in ((0.065, 0.2, 0.9, AQUA, 0), (0.93, 0.3, 1.0, PINK, 1), (0.05, 0.62, 0.7, SUN, 1), (0.945, 0.72, 0.8, LIME, 0)):
        with k.at(w * x, top + (low - top) * y, u * 0.42 * t, turn=-0.12):
            k.round()
            k.svg(("M-40 10 Q-34 -26 -26 8 Q-16 -30 -10 6 Q0 -24 6 2 Q14 24 28 -6 Q44 -30 40 14 M-46 22 L48 14 L38 8 M48 14 L40 22", "M-42 -10 L-20 -12 M-32 -12 L-34 20 M-12 16 Q-14 -14 2 -14 Q12 -12 6 2 L-10 4 L14 18 M26 -14 L24 16 L42 14 M-44 30 Q0 22 46 28")[d])
            k.stroke(col, 5.2, 0.85)


def _spark(k: Ink, x: float, y: float, r: float) -> None:
    q = r * 0.13
    pts = [(x + math.sin(i * TAU / 8) * (r if i % 2 == 0 else q * 1.6), y - math.cos(i * TAU / 8) * (r if i % 2 == 0 else q * 1.6)) for i in range(8)]
    k.poly(*pts).fill(CHROME)
    k.dot(x, y, r * 0.24).fill(CHROME)


def _crown(k: Ink, x: float, y: float, u: float) -> None:
    pts = [(-20, 10), (-26, -14), (-12, -3), (-6, -22), (2, -4), (12, -24), (15, -3), (28, -14), (22, 10)]
    with k.at(x, y, turn=-0.08):
        k.c.set_line_join(cairo.LINE_JOIN_ROUND)
        for col, wide in ((INK, 9), (SUN, 0)):
            k.poly(*((a * u, b * u) for a, b in pts))
            k.stroke(col, wide * u) if wide else k.fill(col)
        for a, b in pts[1::2][:4]:
            k.dot(a * u, b * u, 2.6 * u).fill(PINK)


def _rails(k: Ink, w: float, h: float, y: float, s: float, roll) -> None:
    c = k.c
    under = y - s * 0.012
    k.box(0, under, w, h - under).fill("#0e132c")
    for i in range(3):  # wheels in pairs
        for dx in (-0.042, 0.042):
            x = w * (0.13 + i * 0.37) + s * dx
            k.dot(x, y + s * 0.006, s * 0.031).fill("#060918")
            k.dot(x, y + s * 0.006, s * 0.021).fill("#161c3c")
            k.dot(x, y + s * 0.006, s * 0.008).fill("#060918")
        k.box(w * (0.13 + i * 0.37) - s * 0.075, y - s * 0.022, s * 0.15, s * 0.017).fill("#060918")
    bed = y + s * 0.036
    k.shade(cairo.LinearGradient(0, bed, 0, h), [(0, "#242c55"), (0.35, "#1b2244"), (1, "#10162f")])
    k.box(0, bed, w, h - bed)
    c.fill()
    k.box(0, bed - s * 0.005, w, s * 0.008).fill("#5c679c")
    k.box(0, bed + s * 0.003, w, s * 0.004).fill("#060918")
    for _ in range(1500):
        t = roll()
        x, yy, r = roll() * w, bed + s * 0.008 + t * (h - bed), s * (0.0012 + 0.0032 * t) * (0.6 + roll() * 0.8)
        k.oval(x, yy, r * 1.5, r).fill(("#5c679c", "#060918", "#39457f")[int(roll() * 3)], 0.5)
    y2 = bed + (h - bed) * 0.36  # a second track, nearer
    for i in range(int(w / (s * 0.055)) + 2):
        x = i * s * 0.055
        k.poly((x, y2 - s * 0.012), (x + s * 0.026, y2 - s * 0.012), (x + s * 0.022, y2 + s * 0.024), (x - s * 0.006, y2 + s * 0.024)).fill("#060918", 0.75)
    for d, t in ((-0.006, 0.006), (0.014, 0.009)):
        k.box(0, y2 + s * d, w, s * t).fill("#5c679c")
        k.box(0, y2 + s * (d + t), w, s * 0.004).fill("#060918")
    k.round()
    for i in range(46):  # weeds
        x, base = roll() * w, h * (0.985 + roll() * 0.03)
        for _ in range(4):
            c.move_to(x, base)
            k.quad(x + (roll() - 0.5) * s * 0.02, base - s * 0.03, x + (roll() - 0.5) * s * 0.05, base - s * (0.02 + roll() * 0.05))
        k.stroke("#060918", s * 0.0022)


def _writer(k: Ink, x: float, y: float, s: float) -> None:
    """A hood, a rucksack, and one arm still up."""
    dark, u = "#060918", s / 1000
    with k.at(x, y, u * 1.32):
        k.round()
        k.svg("M-34 0 L-30 -96 L-24 -122 L24 -122 L30 -96 L38 0 L14 0 L4 -78 L-8 0Z").fill(dark)
        k.svg("M-42 0 Q-44 -12 -28 -12 L-6 -12 L-6 2 L-42 2Z M12 2 L12 -12 L36 -12 Q50 -12 48 2Z").fill(dark)
        k.svg("M-36 -112 Q-42 -196 -14 -206 L18 -206 Q42 -198 36 -112Z").fill(dark)  # jacket
        k.svg("M-20 -204 Q-28 -254 2 -256 Q32 -254 24 -204 Q2 -194 -20 -204Z").fill(dark)  # hood
        k.svg("M-50 -190 Q-60 -186 -60 -168 L-58 -128 Q-56 -116 -44 -116 L-26 -118 L-26 -196Z").fill("#161c3c", keep=True)
        k.stroke(dark, 4)
        k.svg("M24 -196 C44 -192 60 -214 76 -240").stroke(dark, 19)
        k.svg("M-24 -188 C-36 -160 -30 -134 -20 -122").stroke(dark, 17)
        with k.at(82, -250, turn=0.35):
            k.box(-7, -26, 14, 34, 3).fill(PINK)
            k.box(-7, -12, 14, 9).fill(CHROME)
            k.box(-4, -34, 8, 8, 2).fill(dark)
        for col, wide, a in ((AQUA, 3.4, 0.9),):  # the neon of the town on one shoulder
            k.svg("M24 -204 Q40 -198 37 -120 M25 -206 Q32 -250 6 -256").stroke(col, wide, a)
        roll = dice(2)
        for _ in range(60):
            a, d = -0.5 + (roll() - 0.5) * 0.7, 20 + roll() * 72
            k.dot(94 + math.cos(a) * d, -284 + math.sin(a) * d, 0.8 + roll() * 2.2).fill(PINK, 0.8 * (1 - d / 100))


def _can(k: Ink, x: float, y: float, high: float, col: str, turn: float) -> None:
    with k.at(x, y - (high * 0.2 if turn else 0), high / 100, turn=turn):
        k.oval(4, 1, 26, 5).fill("#060918", 0.6)
        k.box(-18, -72, 36, 72, 5).fill(INK)
        k.box(-15.5, -69, 31, 66, 3).fill(col)
        k.box(-15.5, -46, 31, 24).fill(CHROME)
        k.box(-12, -68, 5, 62, 2).fill(CHROME, 0.6)
        k.svg("M-16 -70 Q-14 -80 -7 -82 L7 -82 Q14 -80 16 -70Z").fill(CHROME)
        k.box(-5, -95, 10, 14, 2).fill(INK)
