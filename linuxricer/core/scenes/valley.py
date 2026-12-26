"""Five in the morning in the valley: they are filling the balloons, and the first one is up. In the light half all of them are, tea is
poured on the terrace, and somebody small has seen the cheese."""

from __future__ import annotations

import math

import cairo

from .bits import bird, land, ridge, stars
from .ink import Ink, dice

STYLE = ("valley", "Balloons over the valley")
HOME, LATE = "Cappadocia Dawn", "Cappadocia Dawn (Light)"
SKY0, SKY1, SKY2, SKY3, HILL, SNOW, PLAT, ROCK, SHADE, CAP, LAND, LAND2, TREE, STONE, STONE2, HOLE, DARK = (
    "#0c1430", "#26356b", "#7d587f", "#ef9a62", "#3b426e", "#8f94bd", "#30355e", "#59567f", "#2f3259", "#24274b", "#2b3056", "#1c2143", "#1a2542", "#3a3452", "#262239", "#141730", "#0c0e20")
MADDER, INDIGO, OCHRE, CREAM, TEAL, PLUM, CLAY, SKY, SAGE, LAMP, FLAME, SKIN, INK = (
    "#c04a35", "#2f5f94", "#e3a23c", "#f8ead0", "#3a9a9f", "#8a4d74", "#c97a4e", "#8fc3dd", "#8aa06c", "#ffc766", "#ff9a3d", "#e2a882", "#2a1a14")
OTHER = {"light": "day", SKY0: "#6db4e2", SKY1: "#b4dcf0", SKY2: "#ffe9cc", SKY3: "#ffd59a", HILL: "#c3b3c4", SNOW: "#ffffff", PLAT: "#dcae8c", ROCK: "#f3d3a8", SHADE: "#cf9a74", CAP: "#94664d", LAND: "#e0bb88", LAND2: "#c39a66", TREE: "#6f8a4e",
         STONE: "#ead3b0", STONE2: "#c9a882", HOLE: "#70493a", DARK: "#7a5a48"}
CLOTH = ((MADDER, OCHRE), (INDIGO, SKY), (TEAL, CREAM), (OCHRE, MADDER), (PLUM, CLAY), (CREAM, MADDER), (SAGE, CREAM), (CLAY, INDIGO))
SKIN_ = "M-.27 1.04C-.4 .84 -1.04 .55 -1 0C-1 -.55 -.55 -1 0 -1C.55 -1 1 -.55 1 0C1.04 .55 .4 .84 .27 1.04Z"


def draw(k: Ink, w: int, h: int, seed: int = 0) -> None:
    roll, s, c = dice(905 + seed * 13), min(w, h), k.c
    far = h * 0.600
    k.round()
    k.shade(cairo.LinearGradient(0, 0, 0, far), [(0, SKY0), (0.45, SKY1), (0.80, SKY2), (1, SKY3)])
    c.paint()
    sx = w * 0.655
    if not k.other:
        stars(k, roll, 150, w, h * 0.40, s * 1.5, "#ffffff")
        k.glow(sx, far, s * 0.62, SKY3, 0.55, light=True)
        mx, my, r = w * 0.165, h * 0.150, s * 0.036  # the moon, on its way out
        k.glow(mx, my, r * 5, CREAM, 0.30, light=True)
        c.push_group()
        k.dot(mx, my, r).fill(CREAM)
        c.set_operator(cairo.OPERATOR_DEST_OUT)
        c.arc(mx + r * 0.42, my - r * 0.22, r * 0.86, 0, math.tau)
        c.set_source_rgba(0, 0, 0, 1)
        c.fill()
        c.set_operator(cairo.OPERATOR_OVER)
        c.pop_group_to_source()
        c.paint()
    else:
        k.glow(sx, h * 0.515, s * 0.75, "#fff1cc", 0.95)
        k.dot(sx, h * 0.515, s * 0.050).fill("#ffffff")
        for i in range(5):
            y = h * (0.10 + 0.07 * i)
            x = w * (0.10 + 0.21 * i)
            for dx, dy, long, thick, a in ((0, 0, 0.26, 0.016, 0.75), (-0.07, -0.014, 0.15, 0.010, 0.60), (0.09, 0.012, 0.17, 0.008, 0.50)):  # thin ones, high up, that end nowhere
                with k.at(x + dx * s, y + dy * s, s * long, s * thick):
                    k.shade(cairo.RadialGradient(0, 0, 0, 0, 0, 1), [(0, "#ffffff", a), (0.45, "#ffffff", a * 0.55), (1, "#ffffff", 0)])
                    c.arc(0, 0, 1, 0, math.tau)
                    c.fill()
    # the volcano that made all of this
    vx, top = w * 0.800, h * 0.440
    k.poly((vx - s * 0.46, far + 2), (vx - s * 0.17, h * 0.510), (vx - s * 0.035, top), (vx + s * 0.03, top + s * 0.004), (vx + s * 0.15, h * 0.505), (vx + s * 0.50, far + 2)).fill(HILL, 0.85)
    k.poly((vx - s * 0.105, h * 0.478), (vx - s * 0.035, top), (vx + s * 0.03, top + s * 0.004), (vx + s * 0.098, h * 0.478), (vx + s * 0.06, h * 0.474), (vx + s * 0.03, h * 0.488), (vx - s * 0.005, h * 0.470), (vx - s * 0.04, h * 0.487), (vx - s * 0.07, h * 0.472)).fill(SNOW, 0.85)
    _far_away(k, roll, w, h, s)
    _castle(k, roll, w * 0.235, far, s)
    land(k, ridge(roll, 0, w, far - h * 0.004, far + h * 0.004, h * 0.016), h).fill(PLAT)
    for i in range(46):  # the small ones, in rows, as if they were waiting for something
        q = roll()
        x = w * (0.36 * q if i % 2 else 1 - 0.40 * q)
        d = 0.35 + 0.65 * roll()
        _chimney(k, roll, x, far + h * (0.012 + 0.055 * d), s * (0.045 + 0.055 * d) * (0.8 + 0.5 * roll()), 0.5, soft=True)
    k.shade(cairo.LinearGradient(0, far + h * 0.03, 0, h * 0.9), [(0, LAND), (1, LAND2)])
    land(k, ridge(roll, 0, w, far + h * 0.055, far + h * 0.048, h * 0.012), h)
    c.fill()
    _fields(k, roll, w, h, s)
    if not k.other:
        _launch(k, roll, w, h, s)
    else:
        _riders(k, w * 0.450, h * 0.745, s)
    # the ones with hats, left, and the hotel, right
    for x, foot, tall in ((0.150, 0.845, 0.250), (0.030, 0.900, 0.420), (0.094, 0.900, 0.335)):
        _chimney(k, roll, w * x, h * foot, s * tall, 0.40)
    _hotel(k, roll, w, h, s)
    if k.other:
        _morning(k, roll, w, h, s)
    else:
        _balloon(k, w * 0.470, h * 0.200, s * 0.080, 0, 4, people=2, fire=True)
        _balloon(k, w * 0.665, h * 0.330, s * 0.040, 3, 0)
    _terrace(k, roll, w, h, s)
    k.shade(cairo.RadialGradient(w * 0.55, h * 0.42, h * 0.40, w * 0.55, h * 0.42, max(w, h) * 0.68), [(0, SKY0, 0), (1, DARK, 0.55 if not k.other else 0.08)])
    c.paint()


# ------------------------------------------------------------------------ rock
def _chimney(k: Ink, roll, x: float, foot: float, high: float, fat: float, soft: bool = False) -> None:
    """Soft rock under a hard hat. The rain did the rest."""
    a, top = high * fat * 0.5, foot - high * 0.80
    neck = a * (0.36 + 0.12 * roll())
    lean = (roll() - 0.5) * a * 0.3
    body = f"M{x - a:.2f} {foot:.2f}C{x - a * .62:.2f} {foot - high * .22:.2f} {x - neck * 1.5 + lean:.2f} {foot - high * .50:.2f} {x - neck + lean:.2f} {top:.2f}L{x + neck + lean:.2f} {top:.2f}C{x + neck * 1.5 + lean:.2f} {foot - high * .50:.2f} {x + a * .62:.2f} {foot - high * .22:.2f} {x + a:.2f} {foot:.2f}Z"
    k.svg(body).fill(ROCK if not soft else k.mix(ROCK, PLAT, 0.45))
    k.svg(body)
    with k.inside():
        k.svg(f"M{x - a:.2f} {foot:.2f}L{x - a:.2f} {top - 2:.2f}L{x + lean - neck * .1:.2f} {top - 2:.2f}C{x - neck * .5:.2f} {foot - high * .5:.2f} {x + neck * .4:.2f} {foot - high * .3:.2f} {x - a * .1:.2f} {foot:.2f}Z").fill(SHADE, 0.80 if not soft else 0.55)
        if not soft:
            for i in range(5):
                y = top + (foot - top) * (0.14 + 0.18 * i)
                k.svg(f"M{x - a:.2f} {y:.2f}Q{x:.2f} {y + high * .022:.2f} {x + a:.2f} {y - high * .006:.2f}").stroke(SHADE, high * 0.007, 0.55)
    hat = f"M{x + lean - neck * 1.75:.2f} {top + high * .035:.2f}C{x + lean - neck * 1.6:.2f} {top - high * .09:.2f} {x + lean - neck * .7:.2f} {top - high * .20:.2f} {x + lean + neck * .1:.2f} {top - high * .20:.2f}C{x + lean + neck * .8:.2f} {top - high * .19:.2f} {x + lean + neck * 1.7:.2f} {top - high * .08:.2f} {x + lean + neck * 1.8:.2f} {top + high * .02:.2f}Q{x + lean:.2f} {top + high * .075:.2f} {x + lean - neck * 1.75:.2f} {top + high * .035:.2f}Z"
    k.svg(hat).fill(CAP if not soft else k.mix(CAP, PLAT, 0.35))
    if not soft:
        k.svg(f"M{x + lean + neck * .3:.2f} {top - high * .165:.2f}Q{x + lean + neck * 1.1:.2f} {top - high * .13:.2f} {x + lean + neck * 1.45:.2f} {top - high * .035:.2f}").stroke(ROCK, high * 0.012, 0.6)


def _hole(k: Ink, x: float, y: float, a: float, lit: bool) -> None:
    """A window that was here before the wall."""
    k.svg(f"M{x - a:.2f} {y + a * 1.3:.2f}L{x - a:.2f} {y:.2f}Q{x - a:.2f} {y - a * 1.2:.2f} {x:.2f} {y - a * 1.2:.2f}Q{x + a:.2f} {y - a * 1.2:.2f} {x + a:.2f} {y:.2f}L{x + a:.2f} {y + a * 1.3:.2f}Z").fill(LAMP if lit else HOLE)


def _castle(k: Ink, roll, x: float, foot: float, s: float) -> None:
    """The highest rock around. Everybody who ever lived here has made a hole in it."""
    pts = [(-0.21, 0.02), (-0.155, -0.075), (-0.118, -0.10), (-0.098, -0.175), (-0.064, -0.19), (-0.052, -0.265), (-0.010, -0.300), (0.030, -0.285), (0.046, -0.225), (0.082, -0.205), (0.098, -0.130), (0.140, -0.105), (0.165, -0.045), (0.24, 0.02)]
    k.poly(*[(x + a * s, foot + b * s) for a, b in pts]).fill(k.mix(ROCK, PLAT, 0.35))
    k.poly(*[(x + a * s, foot + b * s) for a, b in pts])
    with k.inside():
        k.poly(*[(x + a * s, foot + b * s) for a, b in ((-0.21, 0.02), (-0.155, -0.075), (-0.118, -0.10), (-0.098, -0.175), (-0.064, -0.19), (-0.052, -0.265), (-0.030, -0.300), (-0.018, -0.20), (-0.045, -0.13), (-0.030, -0.06), (-0.075, 0.02))]).fill(SHADE, 0.60)
        for i in range(46):
            a, b = (roll() - 0.5) * 0.30, -0.26 + 0.25 * roll()
            if abs(a) < 0.16 + b * 0.45:
                _hole(k, x + a * s, foot + b * s, s * 0.0042, not k.other and roll() < 0.22)
    k.line(x - s * 0.006, foot - s * 0.300, x - s * 0.006, foot - s * 0.345).stroke(DARK, s * 0.0024)  # a flag, because it is there
    k.svg(f"M{x - s * .005:.2f} {foot - s * .345:.2f}Q{x + s * .010:.2f} {foot - s * .352:.2f} {x + s * .026:.2f} {foot - s * .343:.2f}L{x + s * .026:.2f} {foot - s * .325:.2f}Q{x + s * .010:.2f} {foot - s * .334:.2f} {x - s * .005:.2f} {foot - s * .327:.2f}Z").fill(MADDER)
    for i in range(17):  # the village
        a, u = -0.24 + 0.030 * i + 0.010 * roll(), 0.020 + 0.012 * roll()
        y = foot + s * (0.012 + 0.020 * roll())
        k.box(x + a * s, y - u * s, s * 0.028, u * s + s * 0.02).fill(k.mix(ROCK, PLAT, 0.10 + 0.4 * roll()))
        k.box(x + a * s, y - u * s, s * 0.010, u * s + s * 0.02).fill(SHADE, 0.4)
        k.box(x + a * s + s * 0.015, y - u * s * 0.68, s * 0.0055, s * 0.0075).fill(LAMP if not k.other and roll() < 0.6 else HOLE)


def _hotel(k: Ink, roll, w: float, h: float, s: float) -> None:
    """Rooms with a view, cut out of the view."""
    x, foot = w * 0.930, h * 0.905
    for dx, tall, fat in ((-0.215, 0.27, 0.52), (0.165, 0.50, 0.52)):
        _chimney(k, roll, x + dx * s, foot, s * tall, fat)
    body = [(-0.175, 0), (-0.150, -0.13), (-0.110, -0.27), (-0.070, -0.38), (-0.030, -0.452), (0.034, -0.462), (0.070, -0.38), (0.105, -0.26), (0.140, -0.12), (0.17, 0)]
    pts = [(x + a * s, foot + b * s) for a, b in body]
    k.poly(*pts).fill(ROCK)
    k.poly(*pts)
    with k.inside():
        k.poly(*[(x + a * s, foot + b * s) for a, b in ((-0.175, 0), (-0.15, -0.13), (-0.11, -0.27), (-0.07, -0.38), (-0.03, -0.47), (0.0, -0.47), (-0.020, -0.30), (-0.045, -0.16), (-0.040, 0))]).fill(SHADE, 0.70)
        for i in range(6):
            y = foot - s * (0.05 + 0.075 * i)
            k.svg(f"M{x - s * .2:.1f} {y:.1f}Q{x:.1f} {y + s * .012:.1f} {x + s * .2:.1f} {y - s * .004:.1f}").stroke(SHADE, s * 0.003, 0.5)
    k.svg(f"M{x - s * .062:.1f} {foot - s * .440:.1f}C{x - s * .055:.1f} {foot - s * .52:.1f} {x - s * .015:.1f} {foot - s * .565:.1f} {x + s * .006:.1f} {foot - s * .565:.1f}C{x + s * .035:.1f} {foot - s * .56:.1f} {x + s * .066:.1f} {foot - s * .51:.1f} {x + s * .070:.1f} {foot - s * .448:.1f}Q{x:.1f} {foot - s * .425:.1f} {x - s * .062:.1f} {foot - s * .440:.1f}Z").fill(CAP)
    lit = not k.other
    for a, b, q, on in ((-0.012, -0.375, 0.0115, 1), (0.030, -0.375, 0.0115, 0), (-0.050, -0.270, 0.0145, 0), (0.002, -0.270, 0.0145, 1), (0.054, -0.270, 0.0145, 1), (-0.088, -0.130, 0.017, 1), (0.090, -0.130, 0.017, 0)):
        if lit and on:
            k.glow(x + a * s, foot + b * s, s * 0.055, LAMP, 0.55, light=True)
        _hole(k, x + a * s, foot + b * s, s * (q + 0.0035), False)
        _hole(k, x + a * s, foot + b * s, s * q, lit and bool(on))
        k.line(x + a * s, foot + b * s - q * s, x + a * s, foot + b * s + q * s * 1.2).stroke(HOLE if not k.other else CREAM, s * 0.0022)
    # a door, blue as they all are, and a balcony with a rug on it
    dx, dy = x + s * 0.004, foot - s * 0.118
    if lit:
        k.glow(dx, dy - s * 0.02, s * 0.09, LAMP, 0.5, light=True)
    _hole(k, dx, dy, s * 0.031, False)
    _hole(k, dx, dy + s * 0.002, s * 0.026, False)
    k.svg(f"M{dx - s * .025:.2f} {dy + s * .038:.2f}L{dx - s * .025:.2f} {dy:.2f}Q{dx - s * .025:.2f} {dy - s * .03:.2f} {dx:.2f} {dy - s * .03:.2f}Q{dx + s * .025:.2f} {dy - s * .03:.2f} {dx + s * .025:.2f} {dy:.2f}L{dx + s * .025:.2f} {dy + s * .038:.2f}Z").fill(TEAL)
    k.line(dx, dy - s * 0.029, dx, dy + s * 0.038).stroke(DARK, s * 0.002)
    k.dot(dx + s * 0.006, dy + s * 0.008, s * 0.0026).fill(OCHRE)
    k.box(x - s * 0.105, foot - s * 0.215, s * 0.200, s * 0.010).fill(CAP)
    for i in range(15):
        k.line(x - s * 0.100 + i * s * 0.0136, foot - s * 0.215, x - s * 0.100 + i * s * 0.0136, foot - s * 0.246).stroke(CAP, s * 0.0026)
    k.line(x - s * 0.105, foot - s * 0.247, x + s * 0.095, foot - s * 0.247).stroke(CAP, s * 0.0045)
    _rug(k, x + s * 0.026, foot - s * 0.249, s * 0.052, s * 0.068, 1)


# ------------------------------------------------------------------------ land
def _fields(k: Ink, roll, w: float, h: float, s: float) -> None:
    for i in range(7):  # vines, in rows
        y = h * (0.690 + 0.016 * i)
        for j in range(26):
            x = w * (0.20 + 0.0075 * j) + (y - h * 0.69) * (j - 13) * 0.10
            k.dot(x, y, s * (0.0036 + 0.0005 * i)).fill(TREE, 0.9)
    for x, foot, tall in ((0.352, 0.672, 0.070), (0.366, 0.676, 0.088), (0.380, 0.675, 0.074), (0.640, 0.668, 0.066), (0.651, 0.672, 0.084), (0.663, 0.671, 0.070), (0.676, 0.674, 0.056)):  # poplars
        k.oval(w * x, h * foot - s * tall * 0.52, s * tall * 0.115, s * tall * 0.50).fill(TREE)
        k.oval(w * x + s * tall * 0.03, h * foot - s * tall * 0.50, s * tall * 0.05, s * tall * 0.40).fill(k.mix(TREE, ROCK, 0.30), 0.8)
    k.svg(f"M{w * .30:.1f} {h * .90:.1f}C{w * .40:.1f} {h * .82:.1f} {w * .62:.1f} {h * .80:.1f} {w * .585:.1f} {h * .72:.1f}C{w * .565:.1f} {h * .69:.1f} {w * .50:.1f} {h * .68:.1f} {w * .515:.1f} {h * .655:.1f}").stroke(k.mix(LAND, ROCK, 0.55), s * 0.013)


def _balloon(k: Ink, x: float, y: float, r: float, cloth: int, kind: int, people: int = 0, fire: bool = False, glow: float = 0.0, turn: float = 0.0, sag: float = 1.0) -> None:
    """Paper, wicker and hot air. ``kind``: gores, stripes, teeth, the eye, or a rug around the middle."""
    one, two = CLOTH[cloth % 8]
    lit = not k.other
    if glow and lit:
        k.glow(x, y + r * 0.2, r * 2.5, FLAME, 0.42 * glow, light=True)
    with k.at(x, y, r * sag, r, turn):
        if not turn:
            for d in (-1, 1):
                k.line(d * 0.24, 1.02, d * 0.16, 1.30).stroke(k.mix(CREAM, DARK, 0.4), 0.028)
            k.box(-0.21, 1.27, 0.42, 0.26, 0.06).fill(CLAY)
            k.box(-0.23, 1.25, 0.46, 0.07, 0.035).fill(INK)
            for i in range(people):
                px = -0.11 + 0.22 * i / max(1, people - 1)
                k.dot(px, 1.13, 0.055).fill(INK)
                k.line(px, 1.20, px, 1.26).stroke((MADDER, TEAL, OCHRE)[i % 3], 0.09)
        k.svg(SKIN_)
        with k.inside():
            k.use(one)
            k.c.paint()
            if kind in (0, 2, 4):
                for a, b in ((-0.98, -0.72), (-0.42, -0.14), (0.14, 0.42), (0.72, 0.98)):
                    k.svg(f"M0 -1.02C{a * 1.06:.3f} -.88 {a * 1.12:.3f} .34 {a * .3:.3f} 1.06L{b * .3:.3f} 1.06C{b * 1.12:.3f} .34 {b * 1.06:.3f} -.88 0 -1.02Z").fill(two)
            if kind == 1:
                for i, q in enumerate((-0.86, -0.44, -0.02, 0.40, 0.80)):
                    k.svg(f"M-1.1 {q:.2f}Q0 {q + .26:.2f} 1.1 {q:.2f}L1.1 {q + .20:.2f}Q0 {q + .46:.2f} -1.1 {q + .20:.2f}Z").fill(two)
            if kind in (2, 4):
                k.svg("M-1.1 -.30Q0 -.04 1.1 -.30L1.1 .30Q0 .56 -1.1 .30Z").fill(CREAM if two != CREAM else INDIGO)
                for i in range(9):
                    a = -0.92 + 0.23 * i
                    dip = 0.13 * (1 - a * a)
                    if kind == 4:
                        k.poly((a, dip - 0.20), (a + 0.105, dip), (a, dip + 0.20), (a - 0.105, dip)).fill((MADDER, INDIGO, OCHRE)[i % 3])
                        k.poly((a, dip - 0.08), (a + 0.042, dip), (a, dip + 0.08), (a - 0.042, dip)).fill(CREAM)
                    else:
                        k.poly((a - 0.115, dip - 0.24), (a + 0.115, dip - 0.24), (a, dip - 0.02)).fill(MADDER)
                        k.poly((a - 0.115, dip + 0.24), (a + 0.115, dip + 0.24), (a, dip + 0.02)).fill(INDIGO)
            if kind == 3:  # nobody has ever crashed in this one
                for q, col in ((2, "#1f55a8"), (0.66, "#ffffff"), (0.44, "#6fb7e0"), (0.22, "#17233a")):
                    k.dot(0, 0.02, q).fill(col)
            if lit:
                heat = 0.80 if fire or glow else 0.10
                k.shade(cairo.RadialGradient(0, 0.95, 0.05, 0, 0.35, 1.5), [(0, "#fff0b8", heat), (0.45, FLAME, heat * 0.55), (1, SKY0, 0.52)])
                k.c.paint()
            k.shade(cairo.LinearGradient(-1, 0, 1, 0), [(0, INK, 0.42), (0.45, INK, 0), (0.80, "#ffffff", 0.10), (1, INK, 0.16)])
            k.c.paint()
        k.svg("M-.28 1.0L.28 1.0L.25 1.08L-.25 1.08Z").fill(INK)
        if fire and not turn:
            k.svg("M0 .98C.075 1.08 .055 1.2 0 1.2C-.055 1.2 -.075 1.08 0 .98Z").fill("#fff0b8")
    if fire and lit and not turn:
        k.glow(x, y + r * 1.1, r * 0.7, FLAME, 0.75, light=True)


def _somebody(k: Ink, x: float, foot: float, z: float, col: str, hands: tuple[float, float] = (0, 0)) -> None:
    """100 high, and mostly a coat."""
    with k.at(x, foot, z):
        k.line(-7, -45, -9, 0).line(7, -45, 9, 0).stroke(DARK, 12)
        k.line(0, -74, 0, -48).stroke(col, 26)
        k.dot(0, -96, 11).fill(DARK)
        if hands != (0, 0):
            k.line(0, -76, *hands).stroke(col, 8)


def _launch(k: Ink, roll, w: float, h: float, s: float) -> None:
    """The field by the road. One lies there and breathes in."""
    for x, y, r, cloth, kind, fire in ((0.412, 0.620, 0.040, 2, 0, 1), (0.500, 0.626, 0.034, 7, 1, 0), (0.768, 0.602, 0.060, 4, 0, 1), (0.600, 0.572, 0.088, 1, 4, 1)):
        k.oval(w * x, h * y + s * r * 1.55, s * r * 1.5, s * r * 0.20).fill(DARK, 0.35)
        _balloon(k, w * x, h * y, s * r, cloth, kind, fire=bool(fire), glow=1.0 if fire else 0.6)
        with k.adding():
            k.shade(cairo.RadialGradient(w * x, h * y + s * r * 1.6, 0, w * x, h * y + s * r * 1.6, s * r * 2.0), [(0, FLAME, 0.34), (1, FLAME, 0)])
            with k.at(w * x, h * y + s * r * 1.6, 1, 0.30):
                k.c.translate(-w * x, -(h * y + s * r * 1.6))
                k.c.arc(w * x, h * y + s * r * 1.6, s * r * 2.0, 0, math.tau)
                k.c.fill()
        for d in (-1, 1):
            _somebody(k, w * x + d * s * r * 0.62, h * y + s * r * 1.58, s * r * 0.0042, (OCHRE, TEAL)[d > 0], (-d * 24, -100))
    # the one that lies down
    x, y, r = w * 0.292, h * 0.712, s * 0.082
    k.oval(x, y + r * 0.76, r * 1.45, r * 0.16).fill(DARK, 0.45)
    _balloon(k, x, y, r, 3, 2, glow=1.2, turn=math.pi / 2 - 0.10, sag=0.80)
    bx, by = x - r * 1.62, y + r * 0.42
    with k.at(bx, by, r):
        k.box(-0.46, -0.17, 0.30, 0.40, 0.05).fill(CLAY)
        k.box(-0.18, -0.19, 0.06, 0.44, 0.02).fill(INK)
        k.svg("M-.12 -.02C.10 -.16 .34 -.20 .74 -.34C.44 -.10 .30 .04 -.12 .08Z").fill(FLAME)
        k.svg("M-.12 0C.06 -.08 .22 -.10 .46 -.20C.28 -.04 .16 .04 -.12 .06Z").fill("#fff0b8")
    k.glow(bx + r * 0.3, by - r * 0.1, r * 1.3, FLAME, 0.75, light=True)
    for dx, dy, col, hands in ((-0.42, 0.36, MADDER, (30, -84)), (-1.62 - 0.55, 0.40, TEAL, (26, -70)), (1.30, 0.34, OCHRE, (-34, -92)), (0.62, 0.52, INDIGO, (-20, -112))):
        _somebody(k, x + dx * r, y + r * (dy + 0.42), r * 0.0062, col, hands)
    # the car that will have to find them again
    with k.at(w * 0.455, h * 0.760, s * 0.00052):
        with k.adding():
            k.shade(cairo.LinearGradient(-60, 0, -230, 0), [(0, LAMP, 0.55), (1, LAMP, 0)])
            k.poly((-58, -34), (-230, -62), (-230, 14), (-58, -26))
            k.c.fill()
        k.svg("M-60 -8L-60 -38L-34 -42L-20 -70L58 -70L62 -8Z").fill(CREAM)
        k.svg("M-28 -44L-16 -64L10 -64L10 -44ZM16 -64L52 -64L54 -44L16 -44Z").fill(INDIGO)
        k.line(-60, -24, 62, -24).stroke(MADDER, 5)
        k.line(62, -14, 84, -14).stroke(DARK, 4)
        k.poly((82, -30), (150, -30), (146, -10), (86, -10)).fill(CLAY)
        for q in (-36, 38, 116):
            k.dot(q, -4, 13).fill(DARK)
            k.dot(q, -4, 5).fill(STONE)
        k.dot(-58, -30, 5).fill("#fff0b8")


def _far_away(k: Ink, roll, w: float, h: float, s: float) -> None:
    if not k.other:
        return
    for i in range(26):
        x, y = w * (0.03 + 0.94 * ((i * 0.618) % 1)), h * (0.30 + 0.26 * roll())
        r = s * (0.0065 + 0.0125 * roll())
        _balloon(k, x, y, r, int(roll() * 8), int(roll() * 2))
    for x, y in ((0.40, 0.44), (0.415, 0.432), (0.432, 0.445), (0.448, 0.436)):
        bird(k, w * x, h * y, s * 0.011, DARK)


def _morning(k: Ink, roll, w: float, h: float, s: float) -> None:
    """All of them."""
    for x, y, r, cloth, kind, people in ((0.560, 0.405, 0.027, 6, 1, 0), (0.520, 0.470, 0.030, 4, 0, 0), (0.300, 0.300, 0.036, 6, 1, 0), (0.480, 0.330, 0.040, 7, 0, 2), (0.750, 0.330, 0.040, 1, 1, 2), (0.115, 0.330, 0.046, 3, 0, 2), (0.605, 0.225, 0.056, 2, 2, 3), (0.875, 0.200, 0.066, 4, 0, 3), (0.215, 0.150, 0.084, 1, 4, 3),
                                         (0.735, 0.120, 0.054, 0, 1, 2), (0.045, 0.110, 0.052, 5, 1, 2), (0.405, 0.170, 0.110, 0, 2, 3), (0.560, 0.055, 0.040, 3, 0, 0), (0.955, 0.070, 0.044, 2, 1, 0), (0.310, 0.060, 0.034, 7, 0, 0), (0.685, 0.590, 0.050, 0, 3, 2)):
        _balloon(k, w * x, h * y, s * r, cloth, kind, people=people)


def _riders(k: Ink, x: float, foot: float, s: float) -> None:
    """The land of beautiful horses. That is the name; nobody knows for certain why."""
    for i, (dx, coat, shirt) in enumerate(((0, "#7a4a32", MADDER), (0.085, "#3d2a22", TEAL), (0.165, "#e8d2b0", INDIGO))):
        with k.at(x + dx * s, foot + s * 0.006 * i, s * 0.00066):
            k.oval(2, 1, 52, 6).fill(DARK, 0.30)
            for a, b, e, f in ((-26, -40, -34, -2), (-18, -40, -12, 0), (24, -40, 18, -1), (32, -42, 42, -4)):
                k.poly((a, b), ((a + e) / 2 + (3 if a < 0 else -4), (b + f) / 2), (e, f), close=False).stroke(coat, 7)
            k.svg("M36 -58C44 -52 50 -40 48 -22").stroke(k.mix(coat, INK, 0.5), 6)
            k.svg("M-34 -50C-36 -64 -20 -66 0 -64C20 -66 38 -66 40 -50C42 -36 28 -32 4 -33C-18 -32 -32 -36 -34 -50Z").fill(coat)
            k.svg("M-22 -62C-34 -76 -42 -88 -46 -100C-54 -98 -64 -86 -70 -78C-70 -72 -64 -70 -58 -74C-54 -76 -52 -76 -50 -74C-46 -62 -40 -50 -32 -44Z").fill(coat)
            k.svg("M-46 -102L-40 -110L-38 -98C-30 -88 -22 -76 -16 -64L-24 -62C-34 -76 -42 -88 -46 -100Z").fill(k.mix(coat, INK, 0.5))
            k.box(-10, -70, 28, 9, 3).fill(MADDER if shirt != MADDER else OCHRE)
            k.poly((6, -68), (-4, -50), (-8, -36), close=False).stroke(INDIGO if shirt != INDIGO else DARK, 9)
            k.line(6, -92, 6, -74).stroke(shirt, 17)
            k.poly((4, -92), (-10, -80), (-24, -80), close=False).stroke(shirt, 6)
            k.dot(5, -110, 8.5).fill(SKIN)
            k.svg("M-6 -112Q5 -128 15 -112L20 -110L-12 -110Z").fill(CLAY)


# --------------------------------------------------------------------- terrace
def _rug(k: Ink, x: float, y: float, a: float, b: float, kind: int) -> None:
    """A rug that hangs over something: its upper edge at ``y``, ``a`` wide and ``b`` long."""
    one, two, three = ((MADDER, CREAM, INDIGO), (INDIGO, OCHRE, CREAM), (OCHRE, MADDER, CREAM), (TEAL, CREAM, MADDER), (PLUM, OCHRE, CREAM))[kind % 5]
    for i in range(12):
        q = x - a / 2 + a * (i + 0.5) / 12
        k.line(q, y + b, q, y + b * 1.10).stroke(CREAM, a * 0.022)
    k.box(x - a / 2, y, a, b).fill(one)
    k.box(x - a * 0.44, y, a * 0.88, b * 0.955).stroke(two, a * 0.028)
    n = max(1, round(b / a * 2.2))
    for i in range(n):
        cy, u = y + b * (i + 0.5) / n * 0.95, min(a * 0.34, b / n * 0.44)
        for q, col in ((1, two), (0.74, three), (0.46, one), (0.2, two)):
            steps = []
            for sx, sy in ((1, -1), (1, 1), (-1, 1), (-1, -1)):  # stepped, as wool wants it
                row = [(sx * j / 4, sy * (4 - j) / 4) for j in range(5)]
                row = row if sx * sy < 0 else row[::-1]
                for (px, py), (qx, qy) in zip(row, row[1:]):
                    steps += [(px, py), (qx, py) if abs(qx) > abs(px) else (px, qy), (qx, qy)]
            k.poly(*[(x + px * u * q * 1.15, cy + py * u * q) for px, py in steps]).fill(col)
        for d in (-1, 1):
            k.poly((x + d * a * 0.42, cy - u * 0.5), (x + d * a * 0.42, cy + u * 0.5), (x + d * a * 0.30, cy)).fill(three)
    k.shade(cairo.LinearGradient(0, y, 0, y + b), [(0, INK, 0.0), (0.05, INK, 0.0), (0.12, INK, 0.16), (1, INK, 0.04 if k.other else 0.30)])
    k.box(x - a / 2, y, a, b)
    k.c.fill()


def _cushion(k: Ink, x: float, foot: float, a: float, col: str, dot: str) -> None:
    with k.at(x, foot, a):
        k.svg("M-.5 -.06Q-.56 -.30 -.46 -.52Q0 -.60 .46 -.52Q.56 -.30 .5 -.06Q0 .04 -.5 -.06Z").fill(col)
        k.poly((0, -0.46), (0.22, -0.28), (0, -0.10), (-0.22, -0.28)).fill(dot)
        k.poly((0, -0.36), (0.10, -0.28), (0, -0.20), (-0.10, -0.28)).fill(col)
        for d in (-1, 1):
            for y in (-0.54, -0.05):
                k.line(d * 0.47, y, d * 0.55, y + (0.05 if y > -0.3 else -0.05)).stroke(dot, 0.045)


def _sitter(k: Ink, x: float, foot: float, z: float, coat: str, hair: str, scarf: str, hand: tuple[float, float] | None, long_: bool) -> None:
    """Somebody on a cushion, from behind, with a rug around the shoulders. 100 high."""
    with k.at(x, foot, z):
        k.svg("M-40 0Q-46 -14 -30 -20L30 -20Q46 -14 40 0Z").fill(INDIGO if coat != INDIGO else DARK)
        if hand:
            hx, hy = hand
            k.poly((18 if hx > 0 else -18, -58), (hx * 0.86, hy + 22), (hx, hy), close=False).stroke(coat, 11)
            k.dot(hx, hy, 5.5).fill(SKIN)
        k.svg("M-25 -6C-32 -30 -30 -58 -20 -65Q0 -73 20 -65C30 -58 32 -30 25 -6Q0 2 -25 -6Z").fill(coat)
        k.svg("M-29 -22Q0 -13 29 -22L28 -15Q0 -6 -28 -15Z").fill(scarf)
        for i in range(7):
            k.poly((-24 + i * 8 - 3, -35 + 3.0 * math.sin(i / 6 * math.pi)), (-24 + i * 8 + 3, -35 + 3.0 * math.sin(i / 6 * math.pi)), (-24 + i * 8, -28 + 3.0 * math.sin(i / 6 * math.pi))).fill(scarf)
        k.line(0, -66, 0, -74).stroke(SKIN, 10)
        k.dot(0, -86, 13.5).fill(hair)
        if long_:
            k.svg("M-13 -88C-18 -66 -14 -56 -9 -52Q0 -48 9 -52C14 -56 18 -66 13 -88Z").fill(hair)
        else:
            k.oval(-13.2, -85, 2.6, 4).oval(13.2, -85, 2.6, 4).fill(SKIN)
            k.svg("M-14.500 -88Q-15 -103 0 -103Q15 -103 14.500 -88Q0 -83 -14.500 -88Z").fill(scarf)
            k.dot(0, -104, 4).fill(coat)


def _glass(k: Ink, x: float, foot: float, z: float) -> None:
    """Tea comes in this and in nothing else."""
    with k.at(x, foot, z):
        k.oval(0, -1, 11, 3).fill("#ffffff")
        d = "M-6 -22C-6 -16 -3.500 -14 -3.500 -11C-3.500 -8 -6.500 -7 -5.500 -2L5.500 -2C6.500 -7 3.500 -8 3.500 -11C3.500 -14 6 -16 6 -22Z"
        k.svg(d).fill("#ffffff", 0.45)
        k.svg("M-5.200 -18C-4.800 -15.500 -3 -14 -3 -11C-3 -8 -6 -7 -5 -2.500L5 -2.500C6 -7 3 -8 3 -11C3 -14 4.800 -15.500 5.200 -18Z").fill("#b8401f")
        k.svg(d).stroke("#ffffff", 0.8, 0.9)


def _pot(k: Ink, x: float, foot: float, z: float) -> None:
    """Two pots, one on the other: strong above, water below."""
    with k.at(x, foot, z):
        k.svg("M22 -16C36 -18 34 -30 42 -36L46 -33C41 -26 42 -10 24 -8Z").fill(TEAL)
        k.svg("M-24 -26C-26 -10 -24 0 -16 0L16 0C24 0 26 -10 24 -26Z").fill(TEAL)
        k.svg("M-22 -22C-40 -24 -40 -4 -20 -5").stroke(INK, 4)
        k.box(-25, -29, 50, 5, 2).fill(OCHRE)
        k.svg("M15 -40C26 -42 26 -50 32 -54L35 -51C31 -46 31 -34 17 -34Z").fill(MADDER)
        k.svg("M-17 -46C-19 -36 -18 -29 -13 -29L13 -29C18 -29 19 -36 17 -46Z").fill(MADDER)
        k.svg("M-15 -44C-29 -45 -28 -32 -15 -33").stroke(INK, 3.4)
        k.box(-17, -49, 34, 4, 2).fill(OCHRE)
        k.svg("M-12 -49Q0 -58 12 -49Z").fill(MADDER)
        k.dot(0, -56, 3).fill(OCHRE)
        for q in (-12, 0, 12):
            k.poly((q - 5, -10), (q + 5, -10), (q, -19)).fill(CREAM)
        k.svg("M-18 -22Q-20 -12 -17 -5").stroke("#ffffff", 2.4, 0.5)


def _steam(k: Ink, x: float, y: float, z: float) -> None:
    for i, a in enumerate((-5, 3)):
        k.svg(f"M{x + a * z:.1f} {y:.1f}C{x + (a - 9) * z:.1f} {y - 12 * z:.1f} {x + (a + 9) * z:.1f} {y - 22 * z:.1f} {x + (a - 1) * z:.1f} {y - (36 + i * 8) * z:.1f}").stroke("#ffffff", 2.6 * z, 0.5)


def _cat(k: Ink, x: float, foot: float, z: float, asleep: bool) -> None:
    """It looks to the left when it sleeps, and to the right when there is breakfast."""
    fur, dark = "#e8964a", "#b8662a"
    with k.at(x, foot, z if asleep else -z, z):
        if asleep:
            k.svg("M-38 0C-46 -20 -24 -34 2 -32C30 -32 44 -16 36 0Z").fill(fur)
            k.svg("M34 -4C46 -2 40 10 14 4C0 1 -10 2 -18 0").stroke(fur, 9)
            for q in (-8, 4, 16):
                k.svg(f"M{q} -32Q{q + 5} -24 {q + 2} -16").stroke(dark, 3.4)
            k.dot(-28, -12, 13).fill(fur)
            k.poly((-39, -18), (-40, -31), (-29, -24)).fill(fur)
            k.poly((-25, -24), (-17, -31), (-16, -18)).fill(fur)
            k.svg("M-36 -11Q-33 -8 -30 -11M-25 -11Q-22 -8 -19 -11").stroke(INK, 1.7)
            k.poly((-29, -7.5), (-26, -7.5), (-27.5, -5.5)).fill(MADDER)
            return
        # awake, up, and one paw on the way
        k.svg("M30 -4C52 -2 56 -24 46 -40").stroke(fur, 8)
        k.svg("M46 -40Q47 -44 45 -46").stroke(dark, 8)
        k.svg("M-14 0C-18 -26 -10 -48 6 -50C28 -46 38 -20 34 0Z").fill(fur)
        for q in (-38, -28, -18):
            k.svg(f"M31 {q}Q22 {q + 1} 17 {q + 5}").stroke(dark, 3.4)
        k.poly((-6, -30), (-22, -32), (-38, -26), close=False).stroke(fur, 8)
        k.dot(-39, -26, 4.6).fill(CREAM)
        k.line(-6, -14, -8, -2).stroke(fur, 9)
        k.dot(-9, -2, 5).fill(CREAM)
        k.dot(-6, -56, 14.5).fill(fur)
        k.poly((-19, -61), (-19, -77), (-6, -69)).fill(fur)
        k.poly((-3, -70), (8, -78), (8, -61)).fill(fur)
        for q in (-9, -5, -1):
            k.line(q, -69, q + 0.4, -63).stroke(dark, 2.2)
        k.oval(-14, -55, 2.7, 3.6).oval(-3, -55, 2.7, 3.6).fill(INK)
        k.dot(-14.9, -56, 1).dot(-3.9, -56, 1).fill("#ffffff")
        k.svg("M-12 -48.500Q-10 -46.500 -8.500 -48.500Q-7 -46.500 -5 -48.500").stroke(INK, 1.4)
        k.poly((-10, -51), (-7, -51), (-8.5, -49)).fill(MADDER)


def _terrace(k: Ink, roll, w: float, h: float, s: float) -> None:
    top = h * 0.895
    k.shade(cairo.LinearGradient(0, top, 0, h), [(0, STONE), (1, STONE2)])
    k.c.rectangle(0, top, w, h - top)
    k.c.fill()
    y, row = top + s * 0.018, 0
    while y < h:  # stones
        x = -s * 0.05 * (row % 2) - s * 0.02 * roll()
        while x < w:
            a = s * (0.060 + 0.055 * roll())
            k.box(x + s * 0.0015, y + s * 0.0015, a - s * 0.003, s * 0.031, s * 0.005).fill(k.mix(STONE, STONE2, roll() * 0.8))
            x += a
        y, row = y + s * 0.034, row + 1
    k.box(-5, top - s * 0.006, w + 10, s * 0.022, s * 0.004).fill(k.mix(STONE, "#ffffff", 0.12))
    k.box(-5, top + s * 0.012, w + 10, s * 0.004).fill(INK, 0.25)
    m = w * 0.5
    for x, a, b, kind in ((-0.72, 0.20, 0.088, 0), (-0.44, 0.15, 0.070, 3), (0.0, 0.34, 0.092, 1), (0.42, 0.16, 0.074, 2), (0.70, 0.19, 0.086, 4)):
        if abs(x) * s < w * 0.5 + s * 0.05:
            _rug(k, m + x * s, top - s * 0.007, s * a, s * b, kind)
    foot, z = top + s * 0.004, s * 0.00100
    # the table: a copper tray on short legs
    k.oval(m, foot, s * 0.155, s * 0.014).fill(INK, 0.30)
    k.line(m - s * 0.09, foot, m - s * 0.06, foot - s * 0.03).line(m + s * 0.09, foot, m + s * 0.06, foot - s * 0.03).stroke(CLAY, s * 0.011)
    k.oval(m, foot - s * 0.036, s * 0.150, s * 0.018).fill(k.mix(CLAY, INK, 0.35))
    k.oval(m, foot - s * 0.040, s * 0.150, s * 0.018).fill(k.mix(CLAY, OCHRE, 0.5))
    k.oval(m, foot - s * 0.040, s * 0.136, s * 0.014).stroke(CREAM, s * 0.0016, 0.6)
    up = foot - s * 0.040
    _pot(k, m - s * 0.012, up, z * 1.35)
    if k.other:
        _steam(k, m - s * 0.012, up - 82 * z, z * 1.5)
        for x in (-0.078, 0.066):
            _glass(k, m + s * x, up + s * 0.006, z * 1.35)
            _steam(k, m + s * x, up - 28 * z, z * 0.8)
        with k.at(m + s * 0.108, up + s * 0.004, z):  # simit
            k.oval(0, 0, 25, 6).fill("#ffffff")
            for i, q in enumerate((-4, -11)):
                k.oval(1 - i * 2, q, 15, 5.4).stroke("#c98232", 7)
                for j in range(9):
                    t = j / 9 * math.tau
                    k.dot(1 - i * 2 + math.cos(t) * 15, q - 1.5 + math.sin(t) * 5.4, 1.1).fill(CREAM)
        with k.at(m - s * 0.120, up + s * 0.003, z):  # cheese, olives, tomatoes
            k.oval(0, 0, 26, 6).fill("#ffffff")
            k.svg("M-18 -2L-18 -12L4 -15L8 -5Z").fill("#fff3cf")
            k.svg("M-18 -12L4 -15L-4 -19L-20 -15Z").fill("#ffffff")
            for q, col in ((11, "#3d4a2a"), (16, MADDER), (20, "#3d4a2a"), (13, MADDER)):
                k.dot(q, -5 if q < 14 else -3, 3.8).fill(col)
        for x, col, dot in ((-0.265, MADDER, OCHRE), (0.255, INDIGO, CREAM), (-0.52, OCHRE, MADDER)):
            _cushion(k, m + s * x, foot + s * 0.004, s * 0.130, col, dot)
        _sitter(k, m + s * 0.255, foot - s * 0.030, z * 2.05, MADDER, "#2d1c16", CREAM, (-34, -78), True)
        _sitter(k, m + s * 0.415, foot + s * 0.002, z * 2.15, TEAL, "#2d1c16", OCHRE, (30, -104), False)
        _glass(k, m + s * 0.255 - 34 * z * 2.05, foot - s * 0.030 - 78 * z * 2.05 + s * 0.004, z * 1.3)
        _cat(k, m - s * 0.212, foot - s * 0.046, z * 1.25, False)
    else:
        for x in (-0.075, 0.070):
            _glass(k, m + s * x, up + s * 0.006, z * 1.35)
        _cushion(k, m - s * 0.265, foot + s * 0.004, s * 0.150, MADDER, OCHRE)
        _cat(k, m - s * 0.262, foot - s * 0.066, z * 1.45, True)
        # somebody who has been up since three for the picture
        x = m + s * 0.330
        _sitter(k, x, foot + s * 0.002, z * 2.15, MADDER, "#2d1c16", OCHRE, (-31, -66), False)
        with k.at(x - s * 0.088, foot + s * 0.002, z * 2.0):
            for a in (-17, 2, 19):
                k.line(0, -62, a, 0).stroke(INK, 3.2)
            k.line(0, -70, 0, -58).stroke(INK, 5)
            k.box(-15, -88, 30, 19, 3).fill(INK)
            k.box(-6, -92, 12, 6, 2).fill(INK)
            k.box(-11, -85, 22, 13, 1.5).fill("#31508a")
            k.svg("M0 -83C4 -83 5 -80 4.500 -78C4 -76 2 -75 1.500 -74L-1.500 -74C-2 -75 -4 -76 -4.500 -78C-5 -80 -4 -83 0 -83Z").fill(FLAME)
        for lx in (m - s * 0.590, m + s * 0.560):  # lanterns
            k.glow(lx, foot - s * 0.036, s * 0.20, LAMP, 0.62, light=True)
            with k.at(lx, foot, z * 1.5):
                k.box(-12, -5, 24, 5, 1.5).fill(INK)
                k.box(-9.5, -35, 19, 30, 2).fill("#ffe3a0")
                for q in (-9.5, -3, 3, 9.5):
                    k.line(q, -35, q, -5).stroke(INK, 1.7)
                k.line(-9.5, -20, 9.5, -20).stroke(INK, 1.4)
                k.svg("M-13 -35L13 -35L6 -45L-6 -45Z").fill(INK)
                k.c.new_sub_path()
                k.c.arc(0, -48, 5, 0, math.tau)
                k.stroke(INK, 2)
        with k.adding():
            k.shade(cairo.RadialGradient(m, foot - s * 0.02, 0, m, foot - s * 0.02, s * 0.55), [(0, LAMP, 0.16), (1, LAMP, 0)])
            k.c.arc(m, foot, s * 0.55, 0, math.tau)
            k.c.fill()
