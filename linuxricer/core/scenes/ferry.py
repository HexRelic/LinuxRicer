"""The crossing, painted as on a vase: clay on black glaze, every line scratched in. Charon stands in the stern, somebody has
paid, and the dog is awake. The light half is a white-ground vase of the same workshop: it is the day Persephone goes home."""

from __future__ import annotations

import math

import cairo

from .ink import TAU, Ink, dice

STYLE = ("ferry", "The crossing")
HOME, LATE = "Erebus", "Erebus (Light)"
GLAZE, DEEP, EMBER, CLAY, LINE, GOLD, POME, NYX, BONE, SMOKE, LEAF = "#0f0b0d", "#1a1114", "#4a1f12", "#e8863a", "#0f0b0c", "#e3b341", "#c64552", "#8ca6d9", "#f1e4cd", "#2a1a18", "#7d8a4a"
OTHER = {"light": "day", GLAZE: "#f3ead9", DEEP: "#eadcc4", EMBER: "#f0c98d", CLAY: "#6a2c17", LINE: "#f6efe0", GOLD: "#c8921f", POME: "#b23645", NYX: "#4f6fae", SMOKE: "#dccbb0", BONE: "#fffaf0", LEAF: "#6f8a3c"}


def draw(k: Ink, w: int, h: int, seed: int = 0) -> None:
    roll, s, c = dice(700 + seed * 11), min(w, h), k.c
    c.set_source_rgb(*k.rgb(GLAZE))
    c.paint()
    top, low = h * 0.085, h * 0.905  # the picture lies between two bands
    water = h * 0.685
    k.shade(cairo.LinearGradient(0, h * 0.30, 0, water), [(0, GLAZE, 0), (1, EMBER, 1)])
    c.rectangle(0, h * 0.30, w, water - h * 0.30)
    c.fill()
    _sky(k, roll, w, h, s, water)
    _fire(k, roll, w, water, s)
    _gate(k, w * 0.875, water + s * 0.02, s * 0.62, s)
    _bank(k, w, h, s, water)
    _dog(k, w * 0.790, water + s * 0.012, s * 0.285)
    _tree(k, roll, w * 0.085, water + s * 0.045, s)
    _river(k, w, h, s, water, low)
    _boat(k, w * 0.375, h * 0.775, s * 0.60)
    _meadow(k, roll, w, h, s, low)
    if not k.other:
        for x, y, u, a in ((0.375, 0.24, 0.075, -0.2), (0.545, 0.36, 0.085, 0.2), (0.485, 0.20, 0.060, -0.1), (0.635, 0.22, 0.095, 0.25), (0.175, 0.50, 0.050, 0.1)):
            _soul(k, w * x, h * y, s * u, a)
    else:
        for x, y, u in ((0.655, 0.50, 0.026), (0.705, 0.43, 0.020), (0.62, 0.40, 0.022), (0.385, 0.44, 0.022), (0.36, 0.24, 0.024)):
            _butterfly(k, w * x, h * y, s * u, (POME, NYX, GOLD)[int(x * 100) % 3])
    # the bands
    c.rectangle(0, 0, w, top)
    c.rectangle(0, low, w, h - low)
    k.fill(LINE if not k.other else CLAY)
    a, b = CLAY if not k.other else GOLD, POME
    n = round(w / (s * 0.062))
    _key(k, 0, w, top * 0.22, top * 0.52, n, a, s * 0.0052)
    for y in (top, top * 0.055, low, h - s * 0.004):
        k.line(0, y, w, y).stroke(a, s * 0.0038)
    m = round(w / (s * 0.075))
    u = w / m
    y0 = low + (h - low) * 0.16
    for i in range(m):  # lotus and palmette
        x, r = (i + 0.5) * u, (h - low) * 0.62
        k.c.new_sub_path()
        k.c.arc(x, y0 + r, u * 0.5, math.pi, 0)
        k.stroke(a, s * 0.003)
        for j in range(-2, 3):
            with k.at(x, y0 + r, turn=j * 0.52):
                k.svg(f"M0 0Q{-r * .16} {-r * .55} 0 {-r * (.92 - .10 * abs(j))}Q{r * .16} {-r * .55} 0 0Z").fill(b if j == 0 else a)
        k.dot(i * u, y0 + r, s * 0.004).fill(a)


def _key(k: Ink, x0: float, x1: float, y: float, q: float, n: int, col: str, wide: float) -> None:
    u = (x1 - x0) / n
    for i in range(n):
        x = x0 + i * u
        k.poly((x, y + q), (x, y), (x + u * 0.78, y), (x + u * 0.78, y + q * 0.74), (x + u * 0.32, y + q * 0.74), (x + u * 0.32, y + q * 0.4), (x + u * 0.54, y + q * 0.4), close=False).stroke(col, wide)
    k.line(x0, y + q, x1, y + q).stroke(col, wide)


def _sky(k: Ink, roll, w: float, h: float, s: float, water: float) -> None:
    if k.other:  # the sun drives by
        x, y, r = w * 0.625, h * 0.27, s * 0.095
        for i in range(24):
            a = i / 24 * TAU
            far = r * (1.62 if i % 2 else 1.36)
            k.poly((x + math.cos(a - 0.07) * r * 1.12, y + math.sin(a - 0.07) * r * 1.12), (x + math.cos(a) * far, y + math.sin(a) * far), (x + math.cos(a + 0.07) * r * 1.12, y + math.sin(a + 0.07) * r * 1.12)).fill(GOLD)
        k.dot(x, y, r).fill(GOLD)
        k.dot(x, y, r * 0.86).stroke(LINE, s * 0.003)
        for d in (-0.3, 0.3):
            k.svg(f"M{x + r * (d - .2)} {y - r * .1}Q{x + r * d} {y - r * .3} {x + r * (d + .2)} {y - r * .1}Q{x + r * d} {y + r * .06} {x + r * (d - .2)} {y - r * .1}Z").fill(LINE)
            k.dot(x + r * d, y - r * 0.11, r * 0.06).fill(CLAY)
        k.svg(f"M{x} {y - r * .1}L{x - r * .08} {y + r * .24}L{x + r * .08} {y + r * .24}M{x - r * .26} {y + r * .46}Q{x} {y + r * .62} {x + r * .26} {y + r * .46}").round().stroke(LINE, s * 0.004)
        return
    for _ in range(int(46 * w / h)):  # stars are small flowers here
        x, y, r = roll() * w, h * (0.12 + 0.40 * roll()), s * (0.0028 + 0.006 * roll() ** 2)
        k.dot(x, y, r * 0.45).fill(GOLD if roll() < 0.6 else NYX)
        if r > s * 0.0042:
            for i in range(6):
                a = i / 6 * TAU
                k.dot(x + math.cos(a) * r * 1.5, y + math.sin(a) * r * 1.5, r * 0.4).fill(GOLD)
    x, y, r = w * 0.165, h * 0.215, s * 0.066  # the moon is Nyx's
    k.glow(x, y, r * 3.2, NYX, 0.35, light=True)
    k.svg(f"M{x + r * .55} {y - r * .84}C{x - r * 1.35} {y - r * 1.0} {x - r * 1.35} {y + r * 1.0} {x + r * .55} {y + r * .84}C{x - r * .45} {y + r * .5} {x - r * .45} {y - r * .5} {x + r * .55} {y - r * .84}Z").fill(NYX)
    k.svg(f"M{x - r * .52} {y - r * .1}L{x - r * .30} {y + r * .02}L{x - r * .48} {y + r * .12}M{x - r * .62} {y - r * .34}Q{x - r * .5} {y - r * .42} {x - r * .4} {y - r * .32}M{x - r * .6} {y + r * .36}Q{x - r * .5} {y + r * .42} {x - r * .4} {y + r * .36}").round().stroke(LINE, s * 0.0030)


def _flame(k: Ink, x: float, y: float, u: float, col: str) -> None:
    with k.at(x, y, u):
        k.svg("M-.5 .02C-.66 -.40 -.30 -.52 -.34 -.92C-.12 -.76 -.14 -.52 -.04 -.44C-.06 -.80 .06 -1.0 .22 -1.22C.20 -.90 .36 -.80 .30 -.50C.40 -.56 .44 -.66 .42 -.78C.62 -.50 .60 -.20 .5 .02Z").fill(col)


def _fire(k: Ink, roll, w: float, y: float, s: float) -> None:
    """Phlegethon, the river that burns, behind the one that doesn't."""
    if k.other:
        for i in range(int(w / (s * 0.05)) + 2):
            x = i * s * 0.05
            k.svg(f"M{x - s * .03} {y}Q{x} {y - s * (.03 + .02 * roll())} {x + s * .03} {y}Z").fill(SMOKE)
        return
    k.glow(w * 0.5, y, w * 0.42, CLAY, 0.28, light=True)
    x = -s * 0.02
    while x < w + s * 0.02:
        u = s * (0.045 + 0.055 * roll())
        _flame(k, x, y + s * 0.01, u, POME)
        _flame(k, x + s * 0.006, y + s * 0.01, u * 0.66, CLAY)
        _flame(k, x + s * 0.008, y + s * 0.01, u * 0.34, GOLD)
        x += u * (0.62 + roll() * 0.3)


def _gate(k: Ink, x: float, y: float, u: float, s: float) -> None:
    """Two columns, a gable, and a door that opens one way."""
    with k.at(x, y, u):
        if not k.other:
            k.glow(0, -0.35, 0.5, CLAY, 0.45, light=True)
        k.box(-0.36, -0.035, 0.80, 0.065).fill(CLAY)
        k.box(-0.32, -0.065, 0.72, 0.03).fill(CLAY)
        k.box(-0.13, -0.60, 0.34, 0.54).fill(LINE)
        k.box(-0.105, -0.575, 0.29, 0.515).fill(POME if k.other else EMBER)
        for d in (-0.105, 0.045):
            k.box(d, -0.575, 0.14, 0.515).stroke(GOLD, 0.010)
            for j in range(3):
                k.box(d + 0.025, -0.545 + j * 0.165, 0.09, 0.12).stroke(GOLD, 0.007)
        k.dot(0.022, -0.32, 0.013).dot(0.058, -0.32, 0.013).fill(GOLD)
        for d in (-0.29, 0.27):
            k.poly((d - 0.008, -0.065), (d + 0.004, -0.60), (d + 0.096, -0.60), (d + 0.108, -0.065)).fill(CLAY)
            for j in range(4):
                a = d + 0.018 + j * 0.0215
                k.line(a, -0.09, a, -0.585).stroke(LINE, 0.006)
            k.box(d - 0.022, -0.66, 0.144, 0.034).box(d - 0.012, -0.626, 0.124, 0.03).fill(CLAY)
            for e in (-0.008, 0.108):
                k.dot(d + e, -0.632, 0.027).fill(CLAY)
                k.dot(d + e, -0.632, 0.013).stroke(LINE, 0.006)
        k.box(-0.35, -0.745, 0.80, 0.082).fill(CLAY)
        _key(k, -0.34, 0.44, -0.730, 0.05, 9, LINE, 0.0085)
        k.poly((-0.40, -0.755), (0.05, -0.955), (0.50, -0.755)).fill(CLAY)
        k.poly((-0.25, -0.778), (0.05, -0.912), (0.35, -0.778)).fill(LINE)
        k.svg("M-.06 -.79C-.06 -.86 0 -.885 .05 -.885C.10 -.885 .16 -.86 .16 -.79Z").fill(POME)  # her fruit in the gable
        k.poly((0.02, -0.88), (0.03, -0.905), (0.05, -0.892), (0.07, -0.905), (0.08, -0.88)).fill(POME)
        for d in (-0.40, 0.05, 0.50):
            for j in range(-2, 3):
                with k.at(d, -0.757 if d != 0.05 else -0.955, turn=j * 0.5):
                    k.svg("M0 0Q-.014 -.03 0 -.062Q.014 -.03 0 0Z").fill(GOLD)


def _bank(k: Ink, w: float, h: float, s: float, y: float) -> None:
    k.svg(f"M{w * .60} {h * .80}Q{w * .62} {y + s * .03} {w * .67} {y + s * .012}L{w} {y + s * .012}L{w} {h * .84}Q{w * .80} {h * .82} {w * .60} {h * .80}Z").fill(CLAY)
    k.svg(f"M0 {y + s * .035}L{w * .14} {y + s * .040}Q{w * .185} {y + s * .06} {w * .20} {h * .79}Q{w * .10} {h * .82} 0 {h * .83}Z").fill(CLAY)
    for i in range(9):
        x = w * (0.66 + i * 0.040)
        k.c.move_to(x, y + s * (0.05 + 0.02 * (i % 3)))
        k.quad(x + s * 0.02, y + s * 0.035, x + s * 0.045, y + s * (0.05 + 0.02 * (i % 3))).round().stroke(LINE, s * 0.0032)


def _hound(k: Ink, x: float, y: float, u: float, turn: float, awake: bool, col: str) -> None:
    """One of the heads, looking to the left."""
    with k.at(x, y, u, turn=turn):
        k.svg("M.42 .46C.44 .10 .34 -.18 .10 -.26L.16 -.62L-.10 -.34C-.24 -.34 -.34 -.26 -.42 -.16L-.90 -.06L-.94 .06L-.60 .12L-.86 .22L-.80 .30L-.36 .32C-.20 .40 -.10 .52 -.02 .70Z").fill(col)
        k.poly((-0.86, 0.06), (-0.82, 0.13), (-0.77, 0.075)).poly((-0.72, 0.08), (-0.68, 0.15), (-0.63, 0.09)).fill(BONE)
        if awake:
            k.dot(-0.28, -0.12, 0.075).fill(LINE)
            k.dot(-0.29, -0.12, 0.040).fill(POME)
        else:
            k.c.move_to(-0.38, -0.10)
            k.quad(-0.28, -0.03, -0.18, -0.11).round().stroke(LINE, 0.045)
        k.dot(-0.90, -0.02, 0.05).fill(LINE)
        k.svg("M-.58 .12Q-.40 .16 -.30 .10M.12 -.18Q.20 .06 .10 .24M.20 .02Q.26 .20 .16 .38").round().stroke(LINE, 0.034)


def _dog(k: Ink, x: float, y: float, u: float) -> None:
    with k.at(x, y, u):
        k.round()
        if k.other:  # nobody comes in today
            k.svg("M.52 -.02C.74 -.06 .82 -.20 .70 -.30").stroke(CLAY, 0.06)
            k.svg("M-.44 0C-.46 -.26 -.10 -.46 .22 -.42C.52 -.38 .62 -.18 .58 0Z").fill(LINE, keep=True)
            k.stroke(CLAY, 0.022)
            k.svg("M-.44 0C-.46 -.26 -.10 -.46 .22 -.42C.52 -.38 .62 -.18 .58 0Z").fill(CLAY)
            k.svg("M.18 -.02C.20 -.22 .36 -.28 .50 -.18M-.12 -.28Q-.02 -.18 -.06 -.04M.02 -.33Q.10 -.24 .08 -.12").stroke(LINE, 0.016)
            for dx, dy, a in ((-0.26, -0.36, 0.05), (-0.02, -0.46, 0.25), (-0.36, -0.13, -0.10)):
                _hound(k, dx, dy, 0.29, a, False, LINE)
                _hound(k, dx, dy, 0.275, a, False, CLAY)
            k.svg("M-.62 0L-.62 -.05Q-.40 -.09 -.20 -.03L-.20 0Z").fill(CLAY)
            return
        k.svg("M.44 -.06C.70 -.02 .78 -.20 .68 -.34C.62 -.44 .70 -.56 .80 -.54").stroke(CLAY, 0.065)
        k.svg("M.78 -.60L.96 -.56L.84 -.47Z").fill(CLAY)  # the tail is a snake
        k.dot(0.85, -0.55, 0.012).fill(POME)
        k.svg("M-.16 0L-.14 -.36C-.22 -.52 -.16 -.70 0 -.74C.22 -.72 .44 -.50 .50 -.22C.54 -.08 .50 0 .46 0L.14 0L.14 -.05L.24 -.09C.18 -.20 .12 -.26 .02 -.28L0 0Z").fill(CLAY)
        k.svg("M-.30 0L-.28 -.05L-.16 -.07L-.16 0Z").fill(CLAY)
        k.svg("M.20 -.12C.20 -.32 .36 -.38 .46 -.26M-.06 -.60Q.06 -.50 .04 -.34M.06 -.66Q.18 -.56 .18 -.40").stroke(LINE, 0.016)
        for dx, dy, a in ((0.10, -0.90, 0.12), (-0.14, -0.78, -0.06), (-0.24, -0.56, -0.32)):
            _hound(k, dx, dy, 0.295, a, True, LINE)
            _hound(k, dx, dy, 0.275, a, True, CLAY)
        for a, b in ((-0.13, -0.62), (0.0, -0.70), (-0.19, -0.47)):
            k.line(a, b, a + 0.13, b - 0.055).stroke(POME, 0.036)


def _tree(k: Ink, roll, x: float, y: float, s: float) -> None:
    """A willow by night; the pomegranate when she leaves."""
    k.round()
    k.svg(f"M{x - s * .030} {y}C{x - s * .012} {y - s * .12} {x - s * .040} {y - s * .22} {x + s * .004} {y - s * .34}L{x + s * .026} {y - s * .33}C{x + s * .008} {y - s * .20} {x + s * .030} {y - s * .12} {x + s * .036} {y}Z").fill(CLAY)
    k.svg(f"M{x} {y - s * .05}Q{x + s * .010} {y - s * .14} {x - s * .004} {y - s * .24}").stroke(LINE, s * 0.003)
    for i, (a, far) in enumerate(((-2.75, 0.20), (-2.30, 0.24), (-1.85, 0.23), (-1.35, 0.24), (-0.90, 0.24), (-0.42, 0.21))):
        x0, y0 = x + s * 0.014, y - s * 0.31
        x1, y1 = x0 + math.cos(a) * s * far, y0 + math.sin(a) * s * far * 0.8
        k.c.move_to(x0, y0)
        k.quad(x0 + math.cos(a) * s * far * 0.4, y0 + math.sin(a) * s * far * 0.9, x1, y1).stroke(CLAY, s * 0.0062)
        for j in range(5):
            q = 0.35 + j * 0.16
            px, py = x0 + (x1 - x0) * q, y0 + (y1 - y0) * (q + 0.18 * math.sin(q * 3))
            if k.other:
                for d in (-0.9, 0.9):
                    k.oval(px + math.cos(a + d) * s * 0.016, py + math.sin(a + d) * s * 0.016, s * 0.017, s * 0.0062, a + d).fill(LEAF)
                if (i + j) % 3 == 0:
                    k.line(px, py, px, py + s * 0.018).stroke(CLAY, s * 0.0025)
                    k.dot(px, py + s * 0.032, s * 0.017).fill(POME)
                    k.poly((px - s * 0.006, py + s * 0.046), (px - s * 0.009, py + s * 0.058), (px, py + s * 0.052), (px + s * 0.009, py + s * 0.058), (px + s * 0.006, py + s * 0.046)).fill(POME)
            else:
                fall = s * (0.10 + 0.12 * roll())
                k.c.move_to(px, py)
                k.quad(px + math.cos(a) * s * 0.03, py + fall * 0.4, px + math.cos(a) * s * 0.035, py + fall).stroke(CLAY, s * 0.0022)
                for m in range(5):
                    t = 0.25 + m * 0.18
                    k.oval(px + math.cos(a) * s * 0.034 * t + (s * 0.005 if m % 2 else -s * 0.005), py + fall * t, s * 0.0085, s * 0.0028, 1.2 if m % 2 else 1.9).fill(CLAY)


def _river(k: Ink, w: float, h: float, s: float, y: float, low: float) -> None:
    k.svg(f"M0 {h * .815}Q{w * .10} {h * .81} {w * .185} {h * .785}L{w * .62} {h * .785}Q{w * .80} {h * .82} {w} {h * .83}L{w} {low}L0 {low}Z").fill(DEEP)
    u = s * 0.085
    for row, (y0, big, col) in enumerate(((h * 0.800, 0.80, NYX), (h * 0.838, 1.0, CLAY), (h * 0.880, 1.18, NYX))):
        q = u * big
        for i in range(-1, int(w / q) + 2):
            x = i * q + (row % 2) * q * 0.5
            if row == 0 and not w * 0.17 < x + q * 0.5 < w * 0.63:
                continue
            with k.at(x, y0, q):
                k.svg("M0 .16C.20 .16 .38 .02 .46 -.14C.56 -.34 .86 -.30 .86 -.08C.86 .08 .66 .10 .62 -.02C.60 -.10 .68 -.14 .72 -.10C.70 -.20 .56 -.16 .55 -.02C.54 .12 .76 .20 1 .16").round().stroke(col, 0.050 if row else 0.044, 0.95)


def _boat(k: Ink, x: float, y: float, u: float) -> None:
    with k.at(x, y, u):
        k.round()
        k.line(-0.62, -0.72, -0.40, 0.10).stroke(CLAY, 0.016)  # the pole
        _charon(k)
        (_persephone if k.other else _shade)(k)
        k.svg("M-.66 -.20C-.70 -.02 -.52 .10 -.30 .12L.36 .12C.58 .11 .66 0 .69 -.16C.70 -.27 .78 -.33 .84 -.27C.80 -.28 .77 -.25 .77 -.19C.76 -.08 .74 .02 .70 .06L.60 -.02C.50 -.03 .40 -.03 .30 -.03L-.36 -.03C-.52 -.04 -.60 -.10 -.62 -.22C-.63 -.32 -.74 -.33 -.78 -.26C-.78 -.36 -.68 -.40 -.66 -.20Z").fill(LINE, keep=True)
        k.stroke(LINE, 0.030)
        k.svg("M-.66 -.20C-.70 -.02 -.52 .10 -.30 .12L.36 .12C.58 .11 .66 0 .69 -.16C.70 -.27 .78 -.33 .84 -.27C.80 -.28 .77 -.25 .77 -.19C.76 -.08 .74 .02 .70 .06L.60 -.02C.50 -.03 .40 -.03 .30 -.03L-.36 -.03C-.52 -.04 -.60 -.10 -.62 -.22C-.63 -.32 -.74 -.33 -.78 -.26C-.78 -.36 -.68 -.40 -.66 -.20Z").fill(CLAY)
        k.svg("M-.50 .02C-.30 .05 .30 .05 .52 .02M-.44 .075C-.30 .09 .30 .09 .46 .075").stroke(LINE, 0.009)
        k.svg("M.53 .055Q.60 -.005 .67 .035Q.60 .10 .53 .055Z").fill(BONE)  # she sees where she goes
        k.dot(0.605, 0.045, 0.022).fill(LINE)
        k.dot(0.605, 0.045, 0.010).fill(POME)
        for i in range(7):
            k.poly((-0.34 + i * 0.11, 0.05), (-0.315 + i * 0.11, 0.032), (-0.29 + i * 0.11, 0.05), (-0.315 + i * 0.11, 0.068)).fill(POME)
        # a lamp at the bow
        k.line(0.79, -0.27, 0.79, -0.18).stroke(GOLD, 0.008)
        if not k.other:
            k.glow(0.79, -0.13, 0.22, GOLD, 0.8, light=True)
        k.svg("M.755 -.18L.825 -.18L.84 -.10L.74 -.10Z").fill(GOLD)


def _head(k: Ink, x: float, y: float, u: float, beard: bool) -> None:
    """A profile as they knew it: one line from brow to nose, and the eye of somebody facing you. Looks to the right."""
    with k.at(x, y, u):
        k.svg("M-.40 .50C-.36 .30 -.52 .16 -.50 -.12C-.48 -.44 -.16 -.56 .10 -.50C.28 -.46 .34 -.32 .36 -.16L.50 .08L.38 .12L.42 .20L.34 .26L.38 .34C.34 .46 .20 .46 .08 .42L.08 .56Z").fill(CLAY)
        k.svg("M.06 -.08Q.18 -.18 .30 -.06Q.18 .02 .06 -.08ZM.04 -.20Q.18 -.28 .30 -.18").stroke(LINE, 0.045)
        k.dot(0.19, -0.08, 0.035).fill(LINE)
        k.line(0.26, 0.24, 0.36, 0.23).stroke(LINE, 0.035)
        if beard:
            k.svg("M.30 .16C.10 .18 -.06 .10 -.14 -.04C-.20 .30 -.04 .56 .22 .82C.36 .66 .42 .46 .36 .30Q.24 .28 .30 .16Z").fill(LINE, keep=True)
            k.stroke(CLAY, 0.035)
            for i in range(4):
                k.line(-0.02 + i * 0.09, 0.26 + i * 0.05, 0.10 + i * 0.06, 0.56 + i * 0.04).stroke(CLAY, 0.028)


def _charon(k: Ink) -> None:
    for d in (0.0, 0.10):
        k.svg(f"M{-.36 + d} -.30L{-.38 + d * 1.3} -.03L{-.32 + d * 1.3} -.03L{-.28 + d} -.30Z").fill(CLAY)
    k.svg("M-.40 -.66C-.44 -.50 -.44 -.36 -.45 -.26L-.17 -.25C-.17 -.38 -.18 -.52 -.20 -.66Q-.30 -.70 -.40 -.66Z").fill(CLAY)
    k.svg("M-.40 -.45L-.19 -.44M-.40 -.42L-.19 -.41M-.39 -.38L-.41 -.27M-.34 -.38L-.35 -.27M-.29 -.38L-.29 -.27M-.24 -.38L-.23 -.27M-.38 -.64L-.22 -.47").stroke(LINE, 0.009)
    k.svg("M-.44 -.285L-.17 -.275").stroke(POME, 0.022)
    k.line(-0.24, -0.62, -0.38, -0.50).line(-0.38, -0.50, -0.54, -0.48).stroke(CLAY, 0.050)
    k.line(-0.36, -0.63, -0.50, -0.58).line(-0.50, -0.58, -0.57, -0.62).stroke(CLAY, 0.050)
    k.dot(-0.545, -0.48, 0.028).dot(-0.585, -0.62, 0.028).fill(CLAY)
    _head(k, -0.285, -0.775, 0.17, True)
    k.svg("M-.385 -.80C-.39 -.90 -.33 -.975 -.27 -.985C-.23 -.93 -.21 -.87 -.215 -.82Q-.30 -.86 -.385 -.80Z").fill(POME)  # his cap


def _shade(k: Ink) -> None:
    """Wrapped up, sitting, holding a coin."""
    k.svg("M.06 -.03C.05 -.20 .10 -.36 .22 -.42C.34 -.44 .40 -.36 .42 -.26L.50 -.20C.52 -.12 .50 -.06 .48 -.03Z").fill(BONE)
    k.svg("M.14 -.40C.12 -.52 .20 -.62 .30 -.61C.38 -.60 .41 -.52 .40 -.44L.34 -.36L.18 -.36Z").fill(BONE)
    k.svg("M.31 -.575C.37 -.57 .395 -.52 .39 -.47L.375 -.43C.33 -.41 .30 -.44 .29 -.48Z").fill(CLAY)
    k.dot(0.352, -0.505, 0.009).fill(LINE)
    k.svg("M.18 -.36Q.28 -.28 .24 -.05M.24 -.38Q.36 -.30 .34 -.05M.31 -.37Q.42 -.28 .42 -.06M.12 -.28Q.20 -.22 .15 -.05M.30 -.60Q.24 -.50 .29 -.42").stroke(LINE, 0.009)
    k.line(0.38, -0.27, 0.48, -0.31).stroke(CLAY, 0.036)
    k.glow(0.51, -0.33, 0.08, GOLD, 0.9, light=True)
    k.dot(0.51, -0.33, 0.024).fill(GOLD)


def _persephone(k: Ink) -> None:
    """Standing, since it is over for this year, with flowers and one half of a fruit."""
    k.svg("M.08 -.03C.10 -.22 .14 -.36 .16 -.46L.34 -.46C.36 -.34 .42 -.20 .44 -.03Z").fill(POME)
    k.svg("M.15 -.44C.14 -.56 .17 -.64 .20 -.66L.31 -.66C.35 -.62 .36 -.54 .345 -.44Z").fill(POME)
    k.svg("M.16 -.445L.345 -.445M.17 -.40L.12 -.05M.21 -.40L.19 -.05M.25 -.40L.26 -.05M.29 -.40L.33 -.05M.33 -.38L.40 -.06M.20 -.64Q.25 -.58 .30 -.64").stroke(BONE, 0.009)
    k.svg("M.09 -.06L.435 -.06").stroke(GOLD, 0.018)
    k.line(0.32, -0.60, 0.42, -0.52).line(0.42, -0.52, 0.52, -0.60).stroke(CLAY, 0.042)
    k.line(0.19, -0.60, 0.11, -0.50).line(0.11, -0.50, 0.17, -0.40).stroke(CLAY, 0.042)
    _head(k, 0.265, -0.775, 0.16, False)
    k.svg("M.17 -.80C.17 -.90 .25 -.92 .31 -.87C.26 -.85 .24 -.80 .235 -.74C.23 -.66 .18 -.58 .12 -.56C.15 -.62 .17 -.72 .17 -.80Z").fill(LINE, keep=True)
    k.stroke(CLAY, 0.010)
    for i in range(6):  # a wreath
        a = -2.9 + i * 0.42
        k.dot(0.262 + math.cos(a) * 0.092, -0.785 + math.sin(a) * 0.092, 0.018).fill((GOLD, POME, NYX)[i % 3])
    for dx, dy, col in ((0.0, -0.06, GOLD), (0.05, -0.04, POME), (-0.04, -0.03, NYX), (0.02, -0.10, BONE), (0.07, -0.09, GOLD)):
        k.line(0.53, -0.60, 0.53 + dx, -0.62 + dy).stroke(LEAF, 0.008)
        for j in range(5):
            a = j / 5 * TAU
            k.dot(0.53 + dx + math.cos(a) * 0.014, -0.63 + dy + math.sin(a) * 0.014, 0.010).fill(col, keep=col == BONE)
            if col == BONE:
                k.stroke(CLAY, 0.003)
        k.dot(0.53 + dx, -0.63 + dy, 0.008).fill(CLAY)


def _soul(k: Ink, x: float, y: float, u: float, turn: float) -> None:
    """They are small, and they have wings."""
    k.glow(x, y, u * 1.1, NYX, 0.4, light=True)
    with k.at(x, y, u, turn=turn):
        for d in (1, -1):
            with k.at(0, 0, d, 1):
                k.svg("M.06 -.14C.30 -.50 .62 -.56 .86 -.50C.80 -.38 .84 -.32 .70 -.26C.72 -.16 .60 -.14 .52 -.12C.46 0 .22 .04 .06 .02Z").fill(NYX)
                k.svg("M.16 -.12L.78 -.46M.18 -.05L.66 -.24M.16 0L.46 -.10").round().stroke(LINE, 0.022)
        k.svg("M-.09 -.18Q0 -.26 .09 -.18L.12 .24L.24 .60L.06 .50L-.02 .66L-.10 .48L-.22 .56L-.12 .24Z").fill(BONE)
        k.dot(0, -0.32, 0.115).fill(BONE)
        k.dot(0.045, -0.33, 0.018).fill(LINE)
        k.svg("M-.04 -.10L-.06 .36M.04 -.10L.06 .36").round().stroke(LINE, 0.016)


def _butterfly(k: Ink, x: float, y: float, u: float, col: str) -> None:
    with k.at(x, y, u, turn=(x * 7) % 1 - 0.5):
        for d in (1, -1):
            with k.at(0, 0, d, 1):
                k.svg("M0 -.1C.3 -.9 1.1 -.9 1 -.2C.9 .1 .4 .1 0 0C.6 .1 .8 .5 .5 .8C.2 .9 0 .4 0 0Z").fill(col)
                k.dot(0.62, -0.42, 0.13).fill(BONE)
        k.line(0, -0.3, 0, 0.5).round().stroke(CLAY, 0.14)


def _meadow(k: Ink, roll, w: float, h: float, s: float, low: float) -> None:
    """Asphodel, on our side of the water."""
    k.round()
    for x0, x1, n in ((0.0, 0.16, 11), (0.86, 1.0, 11), (0.17, 0.22, 2), (0.80, 0.855, 2)):
        for i in range(n):
            x, tall = w * (x0 + (x1 - x0) * (i + roll() * 0.7) / n), s * (0.07 + 0.12 * roll())
            lean = (roll() - 0.5) * s * 0.03
            k.c.move_to(x, low + s * 0.01)
            k.quad(x + lean * 0.2, low - tall * 0.6, x + lean, low - tall).stroke(LEAF if k.other else CLAY, s * 0.0038)
            for d in (-1, 1):
                k.c.move_to(x, low + s * 0.01)
                k.quad(x + d * s * 0.012, low - tall * 0.35, x + d * s * 0.030, low - tall * 0.38).stroke(LEAF if k.other else CLAY, s * 0.0045)
            for j in range(4):
                fx, fy, r = x + lean * (1 - j * 0.12) + (s * 0.010 if j % 2 else -s * 0.010) * (j > 0), low - tall * (1 - j * 0.11), s * 0.0085
                for q in range(6):
                    a = q / 6 * TAU
                    k.oval(fx + math.cos(a) * r * 0.75, fy + math.sin(a) * r * 0.75, r * 0.62, r * 0.28, a).fill(BONE if not k.other else (POME, GOLD)[i % 2])
                k.dot(fx, fy, r * 0.28).fill(POME if not k.other else BONE)
