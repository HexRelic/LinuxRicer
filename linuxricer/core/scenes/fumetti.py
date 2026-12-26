"""Fumetti: an Italian roofscape at night, like a page of a pocket comic.

Ink only. The sky is not a gradient, it is pen lines that get thinner away
from the moon; the moon is the one colour of the page. In a dark palette it rains.
"""

from __future__ import annotations

import math

from .ink import TAU, Ink, dice

STYLE = ("fumetti", "Fumetti rooftops")
HOME, LATE = "Fumetti", "Fumetti Night"
INK, PAPER, YELLOW = "#121015", "#f6f6f1", "#ffd21f"
OTHER = {"light": "night"}


def draw(k: Ink, w: int, h: int, seed: int = 0) -> None:
    roll, s, c = dice(7 + seed * 101), min(w, h), k.c
    k.box(0, 0, w, h).fill(INK)
    mx, my, mr, step, base = w * 0.79, h * 0.17, s * 0.125, s / 92, h * 0.86

    def light(x: float, y: float) -> float:
        d = math.hypot(x - mx, (y - my) * 1.15) / s * (1.5 if k.other else 1)
        cloud = math.sin(x / s * 5.2 + y / s * 9 + math.sin(y / s * 13) * 1.4) * 0.5 + 0.5
        return max(0.0, min(1.0, 1.12 - d * 1.05 + (cloud - 0.55) * 0.5))

    # the sky, line by line
    y, along = 0.0, max(2.0, s / 130)
    while y < base:
        up, down, x = [], [], -8.0
        while x <= w + along:
            wob, t = math.sin(x / s * 21 + y) * step * 0.09, light(x, y) ** 1.5 * step * 0.46
            up.append((x, y + wob - t))
            down.append((x, y + wob + t))
            x += along
        k.poly(*up, *reversed(down))
        y += step
    k.fill(PAPER)
    for _ in range(46):  # stars, four strokes of the nib
        x, y, q = roll() * w * 0.62, roll() * h * 0.48, 0.0
        q = s * (0.0025 + roll() * roll() * 0.009)
        if light(x, y) <= 0.2 and not k.other:
            c.move_to(x, y - q)
            k.quad(x, y, x + q, y).quad(x, y, x, y + q).quad(x, y, x - q, y).quad(x, y, x, y - q)
    k.fill(PAPER)

    # the moon: the one colour of the page
    k.dot(mx, my, mr * 1.07).fill(INK)
    k.dot(mx, my, mr).fill(YELLOW)
    k.dot(mx, my, mr)
    with k.inside():
        y, row = -mr, 0
        while y < mr:
            x = -mr + (row % 2) * mr / 22
            while x < mr:
                shade = (x * 0.8 + y * 0.75) / mr - 0.12
                if shade > 0:
                    k.dot(mx + x, my + y, mr * 0.052 * min(1.0, shade * 1.25))
                x += mr / 11
            y, row = y + mr / 11, row + 1
        k.fill(INK)

    c.set_line_join(1)
    x = -s * 0.05
    while x < w:
        bw = s * (0.1 + roll() * 0.08)
        _roof(k, roll, x, h * (0.60 + roll() * 0.09), bw, s * 0.16, s * 0.0024, True, mx)
        x += bw * 1.02
    x = -s * 0.1
    while x < w:
        bw = s * (0.17 + roll() * 0.1)
        _roof(k, roll, x, h * (0.75 + roll() * 0.07), bw, s * 0.18, s * 0.0036, False, mx)
        x += bw * 1.08

    # the ridge in front, someone standing on it, and a cat that saw everything
    gy = h * 0.94
    c.move_to(-9, gy + s * 0.012)
    k.quad(w * 0.35, gy - s * 0.02, w * 0.62, gy + s * 0.05)
    for p in ((w * 0.62, h + 9), (-9, h + 9)):
        c.line_to(*p)
    c.close_path()
    k.fill(INK, keep=True)
    k.stroke(PAPER, s * 0.0045)
    x = 0.0
    while x < w * 0.6:  # tiles
        c.new_sub_path()
        c.arc(x, gy + s * 0.038 + abs(x - w * 0.3) * 0.015, s * 0.017, 0, math.pi)
        x += s * 0.034
    k.stroke(PAPER, s * 0.003)
    with k.at(w * 0.135, gy - s * 0.002, s / 780):
        _man(k)
    with k.at(w * 0.33, gy - s * 0.009, s / 900):
        _cat(k)
    if k.other:
        _rain(k, w, h, s, dice(77 + seed))


def _roof(k: Ink, roll, x: float, y: float, bw: float, bh: float, lw: float, far: bool, mx: float) -> None:
    c, kind, lit_right = k.c, roll(), x + bw / 2 < mx

    def inked(width: float = lw) -> None:
        k.fill(INK, keep=True)
        k.stroke(PAPER, width)

    def hatch(hx: float, hy: float, hw: float, hh: float) -> None:
        k.box(hx, hy, hw, hh)
        with k.inside():
            i = -hh
            while i < hw:
                k.line(hx + i, hy + hh, hx + i + hh, hy)
                i += lw * 3.4
            k.stroke(PAPER, lw * 0.62)

    if kind < 0.2:  # a campanile
        tw, th = bw * 0.44, bh * 1.75
        tx, ty = x + bw * 0.28, y + bh - th
        k.poly((tx - tw * 0.1, ty), (tx + tw / 2, ty - tw * 1.15), (tx + tw * 1.1, ty))
        inked()
        k.box(tx, ty, tw, th + 99)
        inked()
        hatch(tx + tw * 0.72 if lit_right else tx, ty, tw * 0.28, th)
        c.move_to(tx + tw * 0.27, ty + tw * 1.1)
        c.line_to(tx + tw * 0.27, ty + tw * 0.55)
        c.arc(tx + tw * 0.5, ty + tw * 0.55, tw * 0.23, math.pi, TAU)
        c.line_to(tx + tw * 0.73, ty + tw * 1.1)
        c.close_path()
        k.fill(PAPER if far else YELLOW)
        k.line(tx - tw * 0.08, ty + tw * 1.35, tx + tw * 1.08, ty + tw * 1.35).stroke(PAPER, lw)
        return
    if kind < 0.33:  # a dome
        r, cx, cy = bw * 0.42, x + bw / 2, y + bh * 0.35
        k.box(cx - r * 0.13, cy - r * 1.5, r * 0.26, r * 0.55)
        inked()
        c.move_to(cx - r, cy)
        c.curve_to(cx - r, cy - r * 0.9, cx - r * 0.4, cy - r * 1.1, cx, cy - r * 1.12)
        c.curve_to(cx + r * 0.4, cy - r * 1.1, cx + r, cy - r * 0.9, cx + r, cy)
        c.close_path()
        inked()
        for q in (-0.62, -0.25, 0.25, 0.62):
            c.move_to(cx + r * q, cy)
            k.quad(cx + r * q * 1.02, cy - r * 0.75, cx, cy - r * 1.1)
        k.stroke(PAPER, lw * 0.6)
        k.box(x + bw * 0.04, cy, bw * 0.92, bh * 2)
        inked()
    else:  # a house with a tiled roof
        rh = bw * (0.16 + roll() * 0.13)
        if roll() < 0.6:
            qx = x + bw * (0.18 + roll() * 0.5)
            k.box(qx, y - rh * 0.95, bw * 0.1, rh * 1.2)
            inked()
        if roll() < 0.45:  # an aerial
            ax, ah = x + bw * (0.3 + roll() * 0.4), bw * 0.42
            k.line(ax, y, ax, y - ah - rh)
            for i in range(3):
                hw, yy = bw * (0.13 - i * 0.025), y - rh - ah * (0.98 - i * 0.16)
                k.line(ax - hw, yy, ax + hw, yy)
            k.stroke(PAPER, lw * 0.6)
        k.poly((x - bw * 0.05, y), (x + bw * 0.14, y - rh), (x + bw * 0.86, y - rh), (x + bw * 1.05, y))
        inked()
        for i in range(1, 14):
            q = i / 14
            k.line(x + bw * (-0.05 + 1.1 * q), y, x + bw * (0.14 + 0.72 * q), y - rh)
        k.stroke(PAPER, lw * 0.55)
        k.box(x, y, bw, bh * 2)
        inked()
        hatch(x + bw * 0.86 if lit_right else x, y, bw * 0.14, bh * 2)
    n = 2 + int(roll() * 2)
    ww = bw / (n * 2 + 1.6)
    for row in range(5):
        for i in range(n):
            q = roll()
            k.box(x + bw * 0.1 + ww * (i * 2 + 0.35), y + bh * 0.42 + row * ww * 2.5, ww * 0.95, ww * 1.5)
            k.fill(YELLOW if q < 0.24 else INK, keep=q < 0.7)
            if q < 0.7:
                k.stroke(PAPER, lw * 0.6)


def _rain(k: Ink, w: int, h: int, s: float, roll) -> None:
    """Quick strokes of the pen, all the same way, and rings where they end."""
    for _ in range(int(260 * w / h)):
        near = roll()
        x, y, l = roll() * w * 1.15, roll() * h * 1.1 - s * 0.1, s * (0.03 + 0.08 * near)
        k.poly((x, y), (x - l * 0.26, y + l), (x - l * 0.26 + s * 0.0006 * (1 + 2 * near), y + l)).fill(PAPER, 0.35 + 0.6 * near)
    for _ in range(int(34 * w / h)):
        x, y, r = roll() * w, h * (0.945 + roll() * 0.05), s * (0.004 + roll() * 0.007)
        k.oval(x, y, r, r * 0.35).stroke(PAPER, s * 0.0014, 0.8)
        k.line(x, y - r * 0.4, x - r * 0.4, y - r * 1.5).stroke(PAPER, s * 0.0012, 0.8)


COAT = ("M-16 -120 C-30 -112 -33 -84 -34 -60 C-44 -36 -78 -26 -104 -30 C-82 -16 -50 -8 -28 -14 L-22 0 L-6 0 L-1 -26 L8 0 L25 0 "
        "L23 -34 C33 -62 31 -104 17 -120Z")
HAT = "M-28 -136 Q0 -128 32 -139 Q24 -145 16 -145 L13 -161 Q2 -157 -11 -161 L-14 -144 Q-24 -143 -28 -136Z"
CAT = ("M-20 0 C-28 -24 -16 -42 -4 -46 L-6 -66 L3 -58 L13 -58 L22 -66 L20 -46 C24 -32 20 -14 22 0Z")


def _man(k: Ink) -> None:
    k.svg(COAT).stroke(PAPER, 7, keep=True)  # blown to the left
    k.fill(INK)
    k.oval(1, -133, 11.5, 14).stroke(PAPER, 7, keep=True)
    k.fill(INK)
    k.poly((-15, -118), (-10, -131), (13, -131), (19, -118)).fill(INK)
    k.svg(HAT).stroke(PAPER, 6, keep=True)
    k.fill(INK)
    k.box(-13.5, -149, 29, 5).fill(YELLOW)
    k.round()
    for line in ((21, -108, 24, -62), (15, -100, 18, -66), (20, -50, 17, -12)):  # the moon on the coat
        k.line(*line)
    k.stroke(PAPER, 2.2)


def _cat(k: Ink) -> None:
    k.svg(CAT).stroke(PAPER, 6)
    k.svg("M-16 -4 C-52 6 -58 -30 -42 -36").stroke(PAPER, 13, keep=True)
    k.stroke(INK, 8)
    k.svg(CAT).fill(INK)
    k.oval(3, -50, 3.6, 4.6).oval(14, -50, 3.6, 4.6).fill(YELLOW)
