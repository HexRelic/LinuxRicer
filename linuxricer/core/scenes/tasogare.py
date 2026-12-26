"""Tasogare, the hour between day and night: towering clouds in three flat tones, lit from the low sun.
In a light palette the sun is on its way up instead."""

from __future__ import annotations

import math

import cairo

from .ink import TAU, Ink, dice

STYLE = ("tasogare", "Anime dusk")
HOME, LATE = "Tasogare", "Tasogare Dawn"
DARK = "#17122f"
OTHER = {
    "light": "dawn", DARK: "#36446f", "#15153f": "#86b4ea", "#2d2a72": "#a5c8f3", "#6a3f97": "#cbd8f5", "#d2618f": "#f8d5da", "#ff9466": "#ffcda8", "#ffd98a": "#ffeab8",
    "#ff6e50": "#ffb996", "#8b4a86": "#a7a9d6", "#4d2f6b": "#8089bd", "#2c2050": "#5d6b9f", "#ffd27a": "#e6eeff", "#9fe4ff": "#e6eeff", "#1c1638": "#fbf8ff",
    "#ffe9b0": "#6d87bd", "#7a3f6e": "#6f8f9c", "#ffa05a": "#ffcfa0", "#ffcda0": "#ffffff",
    "#6b3f8f": "#9d9fdc", "#8d5fae": "#b2b6ea", "#9c5290": "#adaade", "#c0709f": "#c4bfe8", "#c45f8d": "#dcbfdc", "#e88fa6": "#eccfe0", "#f58a7c": "#fadcd6", "#ffbfa0": "#fff0e8",
    "#ffb487": "#fff3ea", "#ffe6c4": "#ffffff"}
SKY = ((0, "#15153f"), (0.26, "#2d2a72"), (0.5, "#6a3f97"), (0.7, "#d2618f"), (0.86, "#ff9466"), (1, "#ffd98a"))


def draw(k: Ink, w: int, h: int, seed: int = 0) -> None:
    roll, s, c = dice(23 + seed * 101), min(w, h), k.c
    hz, sx = h * 0.86, w * 0.2
    k.shade(cairo.LinearGradient(0, 0, 0, hz), SKY)
    c.paint()
    for _ in range(150):
        y = roll() ** 1.7 * h * 0.46
        a = (1 - y / (h * 0.46)) * (0.25 + roll() * 0.75)
        k.dot(roll() * w, y, s * (0.0006 + roll() * roll() * 0.0019)).fill("#fff5eb", a * (0.35 if k.other else 1))
    k.glow(sx, hz, s * 1.05, "#ff6e50", 0.55, light=True)
    k.glow(sx, hz, s * 0.55, "#ffcd7d", 0.9)
    k.glow(sx, hz, s * 0.3, "#fffae1", 0.95)
    k.dot(sx, hz - s * 0.03, s * 0.05).fill("#fffbea")

    _cumulus(k, w * 0.8, h * 0.82, s * 0.46, 34, 5 + seed, True)
    _cumulus(k, w * 0.5, h * 0.84, s * 0.2, 18, 9 + seed, False)
    _cumulus(k, w * 0.04, h * 0.78, s * 0.25, 20, 14 + seed, False)
    for _ in range(9):  # thin clouds in front
        x, y, l, t = roll() * w, h * (0.44 + roll() * 0.3), s * (0.12 + roll() * 0.3), s * 0.004 * (1 + roll())
        k.oval(x, y, l, t).fill("#ffcda0", 0.25 + roll() * 0.35)

    # far hills, the town, the line
    def ridge(y: float, amp: float, f: float, col: str) -> None:
        c.move_to(0, h)
        x, step = 0.0, max(2.0, s / 180)
        while x <= w + step:
            c.line_to(x, y - (math.sin(x / s * f) + math.sin(x / s * f * 2.3 + 1) * 0.5) * amp)
            x += step
        c.line_to(w, h)
        k.fill(col)
    ridge(hz - s * 0.012, s * 0.017, 3.1, "#8b4a86")
    ridge(hz + s * 0.02, s * 0.013, 4.7, "#4d2f6b")
    deck, x = hz + s * 0.066, 0.0
    while x < w:
        bw, bh = s * (0.03 + roll() * 0.05), s * (0.018 + roll() * 0.036)
        k.poly((x, deck + 9), (x, deck - bh), (x + bw / 2, deck - bh - bw * 0.24 * (roll() < 0.6)), (x + bw, deck - bh), (x + bw, deck + 9)).fill("#2c2050")
        if roll() < 0.6:
            col = "#ffd27a" if roll() < 0.7 else "#9fe4ff"
            k.box(x + bw * 0.3, deck - bh * 0.7, bw * 0.16, bw * 0.13)
            if roll() < 0.5:
                k.box(x + bw * 0.58, deck - bh * 0.7, bw * 0.16, bw * 0.13)
            k.fill(col)
        x += bw * (0.95 + roll() * 0.5)
    k.box(0, deck, w, h - deck).fill(DARK)
    _train(k, w * 0.045, deck + s * 0.001, s)

    # poles and wires: what you see out of every train window in every series
    u = s / 590
    near, mid, far, last = (_pole(k, w * x, h * y, u * q) for x, y, q in ((0.945, 1.02, 1.45), (0.64, 1.0, 1.05), (0.43, 0.98, 0.74), (0.285, 0.965, 0.5)))
    for a, b, t in ((near, mid, 0.0019), (mid, far, 0.0015), (far, last, 0.0011)):
        for m, n in zip(a, b):
            c.move_to(*m)
            k.quad((m[0] + n[0]) / 2, max(m[1], n[1]) + abs(m[0] - n[0]) * 0.07, *n)
        k.stroke(DARK, s * t)
    for x, y in near:
        c.move_to(x, y)
        k.quad(x + w * 0.05, y, w * 1.02, y - h * 0.1)
    k.stroke(DARK, s * 0.0024)
    (x0, y0), (x1, y1) = near[0], mid[0]
    mx, my = (x0 + x1) / 2, max(y0, y1) + abs(x0 - x1) * 0.07
    for q, way in ((0.3, 1), (0.36, -1), (0.62, 1)):  # crows on the top wire
        v = 1 - q
        with k.at(v * v * x0 + 2 * v * q * mx + q * q * x1, v * v * y0 + 2 * v * q * my + q * q * y1, way * s / 1150, s / 1150):
            k.svg("M-4 1 L-15 15 L-9 14 L1 4 L6 0 C12 -5 14 -12 12 -18 L18 -19 L12 -23 C8 -27 2 -25 1 -20 C-4 -16 -8 -8 -4 1Z").fill(DARK)

    for _ in range(420):  # grass, and the light coming through
        x, l = roll() * w, s * (0.012 + roll() * 0.045)
        col = "#7a3f6e" if roll() < 0.16 else DARK
        c.move_to(x, h)
        k.quad(x + l * 0.1, h - l * 0.7, x + l * (0.35 + roll() * 0.3), h - l * 1.1).stroke(col, s * 0.0018)
    k.glow(sx, hz - s * 0.01, s * 0.42, "#ffa05a", 0.5, light=True)


def _cumulus(k: Ink, cx: float, by: float, size: float, n: int, seed: int, deep: bool) -> None:
    """Clumps from the back (top) to the front (bottom), each with a lit side and a shadow side in flat tones."""
    roll, c = dice(seed), k.c
    clumps = []
    for i in range(n):
        t = 1 - i / (n - 1)
        wide = 0.16 + 0.84 * (1 - t) ** 0.62
        clumps.append((cx + (roll() - 0.5) * 2 * size * wide + size * 0.16 * t, by - t * size * 1.6 - size * 0.06,
                       size * (0.17 + 0.13 * (1 - t) + roll() * 0.07), t))
    c.push_group()
    for x, y, r, t in clumps:
        bumps = []
        for j in range(9):
            a = j / 9 * TAU + roll() * 0.4
            bumps.append((math.cos(a) * r * 0.62, math.sin(a) * r * 0.5, r * (0.36 + roll() * 0.2)))

        def shape(dx: float, dy: float, f: float) -> Ink:
            k.dot(x + dx, y + dy, r * 0.7 * f)
            for px, py, pr in bumps:
                k.dot(x + px * f + dx, y + py * f + dy, pr * f)
            return k
        up = t ** 0.8
        shape(0, 0, 1).fill(k.mix("#6b3f8f" if deep else "#9c5290", "#8d5fae" if deep else "#c0709f", up), keep=True)
        with k.inside():
            shape(-r * 0.17, -r * 0.16, 0.93).fill(k.mix("#c45f8d", "#e88fa6", up))
            shape(-r * 0.36, -r * 0.33, 0.8).fill(k.mix("#f58a7c", "#ffbfa0", up))
            shape(-r * 0.58, -r * 0.52, 0.62).fill(k.mix("#ffb487", "#ffe6c4", up))
    # it dissolves towards the ground
    c.set_operator(cairo.OPERATOR_DEST_OUT)
    k.shade(cairo.LinearGradient(0, by - size * 0.5, 0, by + size * 0.1), [(0, DARK, 0), (1, DARK, 1)])
    c.rectangle(cx - size * 2, by - size * 0.5, size * 4, size * 2)
    c.fill()
    c.set_operator(cairo.OPERATOR_OVER)
    c.pop_group_to_source()
    c.paint()


def _train(k: Ink, x: float, y: float, s: float) -> None:
    tw, th = s * 0.2, s * 0.036
    for _ in range(2):
        k.box(x, y - th, tw, th, s * 0.006).fill("#1c1638")
        k.box(x, y - th * 0.3, tw, th * 0.09).fill("#ff9466")
        for j in range(9):
            if j % 4 != 2:
                k.box(x + tw * (0.035 + j * 0.105), y - th * 0.82, tw * 0.082, th * 0.4)
            else:
                k.box(x + tw * (0.05 + j * 0.105), y - th * 0.84, tw * 0.045, th * 0.7)
        k.fill("#ffe9b0")
        x += tw + s * 0.006


def _pole(k: Ink, x: float, base: float, u: float) -> list[tuple[float, float]]:
    k.poly((x - 5 * u, base), (x - 3 * u, base - 430 * u), (x + 3 * u, base - 430 * u), (x + 5 * u, base))
    tips = []
    for y, l in ((405, 46), (372, 58), (338, 40)):
        k.box(x - l * u, base - y * u, l * 2 * u, 5 * u)
        for q in (-0.9, 0.9):
            k.box(x + l * q * u - 1.8 * u, base - (y + 10) * u, 3.6 * u, 10 * u)
            tips.append((x + l * q * u, base - (y + 10) * u))
    k.box(x + 5 * u, base - 322 * u, 24 * u, 40 * u, 4 * u).fill(DARK)
    for i in range(7):  # rungs
        y = base - (60 + i * 26) * u
        k.line(x - 10 * u * (i % 2), y, x + 10 * u * ((i + 1) % 2), y)
    k.stroke(DARK, 2.4 * u)
    return tips
