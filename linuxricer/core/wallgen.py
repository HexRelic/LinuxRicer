"""Procedural, palette-driven wallpapers rendered locally with Cairo."""

from __future__ import annotations

import hashlib
import math
import os
import random
import re
from pathlib import Path

import cairo

from . import color as C
from . import paths
from .palette import Palette

STYLES = [
    ("gradient", "Aurora gradient"),
    ("soft_blobs", "Soft blobs"),
    ("waves", "Layered waves"),
    ("mountains", "Mountains"),
    ("bokeh", "Bokeh"),
    ("grid", "Dot grid"),
    ("cyber_grid", "Cyber grid"),
    ("stripes", "Retro stripes"),
    ("geometric", "Low-poly"),
    ("graffiti_wall", "Graffiti wall"),
    ("starfield", "Starfield"),
]
from . import scenes  # noqa: E402
from .wallgen_geo import DRAW as _GEO, STYLES as _GEO_STYLES, cyber_city as _cyber_city  # noqa: E402
STYLES += _GEO_STYLES + scenes.STYLES


def _rgb(ctx: cairo.Context, hex_: str, a: float = 1.0) -> None:
    r, g, b = C.to_rgbf(hex_)
    ctx.set_source_rgba(r, g, b, a)


def _radial(ctx, x, y, r, hex_, a):
    pat = cairo.RadialGradient(x, y, 0, x, y, r)
    cr, cg, cb = C.to_rgbf(hex_)
    pat.add_color_stop_rgba(0, cr, cg, cb, a)
    pat.add_color_stop_rgba(1, cr, cg, cb, 0)
    ctx.set_source(pat)
    ctx.arc(x, y, r, 0, 2 * math.pi)
    ctx.fill()


def _noise(ctx, w, h, rnd, p: Palette, amount=0.035):
    # subtle film grain to avoid banding
    step = max(2, int(min(w, h) / 360))
    light = "#ffffff" if p.dark else "#000000"
    for _ in range(int(w * h / (step * step) * 0.06)):
        _rgb(ctx, light, rnd.random() * amount)
        ctx.rectangle(rnd.random() * w, rnd.random() * h, step, step)
        ctx.fill()


def _starfield(ctx, p: Palette, r: dict, w: int, h: int, s: float, rnd) -> None:
    """Deep space: two faint nebula washes, three depths of stars, one lit
    planet limb in the corner (the "single lit surface" of the Starfield look)."""
    if not p.dark:  # paper version: an ink star chart on bone
        for _ in range(int(w * h / 9000)):
            x, y, rad = rnd.random() * w, rnd.random() * h, s * (0.0008 + 0.0022 * rnd.random() ** 3)
            _rgb(ctx, r["fg"], 0.18 + 0.4 * rnd.random())
            ctx.arc(x, y, rad, 0, math.tau)
            ctx.fill()
        ctx.set_line_width(max(1.0, s * 0.0012))
        for i in range(5):
            _rgb(ctx, r["accent"] if i == 2 else r["border"], 0.55 if i == 2 else 0.6)
            ctx.arc(w * 1.02, h * 1.08, s * (0.35 + 0.16 * i), math.pi, 1.5 * math.pi)
            ctx.stroke()
        return
    _radial(ctx, w * (0.2 + 0.2 * rnd.random()), h * (0.25 + 0.3 * rnd.random()), s * 0.75, r["blue"], 0.16)
    _radial(ctx, w * (0.65 + 0.2 * rnd.random()), h * (0.2 + 0.2 * rnd.random()), s * 0.55, r["accent2"], 0.10)
    _radial(ctx, w * 0.8, h * 0.75, s * 0.5, r["magenta"], 0.07)
    for layer, (count, size, alpha) in enumerate(((w * h / 2200, 0.0007, 0.45), (w * h / 9000, 0.0013, 0.7),
                                                   (w * h / 60000, 0.0022, 0.95))):
        for _ in range(int(count)):
            x, y = rnd.random() * w, rnd.random() * h
            rad = s * size * (0.6 + rnd.random())
            tint = r["fg"] if rnd.random() > 0.12 else (r["accent"] if rnd.random() > 0.5 else r["cyan"])
            if layer == 2:
                _radial(ctx, x, y, rad * 7, tint, 0.18)
            _rgb(ctx, tint, alpha * (0.5 + 0.5 * rnd.random()))
            ctx.arc(x, y, rad, 0, math.tau)
            ctx.fill()
    # planet limb, lower right, lit by the accent
    cx, cy, pr = w * 1.0, h * 1.32, s * 0.78
    body = cairo.RadialGradient(cx - pr * 0.35, cy - pr * 0.45, pr * 0.1, cx, cy, pr)
    body.add_color_stop_rgb(0, *C.to_rgbf(r["surface"]))
    body.add_color_stop_rgb(1, *C.to_rgbf(r["bg_deep"]))
    ctx.set_source(body)
    ctx.arc(cx, cy, pr, 0, math.tau)
    ctx.fill()
    ctx.set_line_width(max(1.5, s * 0.004))
    rim = cairo.LinearGradient(cx - pr, cy - pr, cx, cy - pr * 0.4)
    ar, ag, ab = C.to_rgbf(r["accent"])
    rim.add_color_stop_rgba(0, ar, ag, ab, 0.95)
    rim.add_color_stop_rgba(1, ar, ag, ab, 0.0)
    ctx.set_source(rim)
    ctx.arc(cx, cy, pr, math.pi, 1.75 * math.pi)
    ctx.stroke()
    _radial(ctx, cx - pr * 0.62, cy - pr * 0.74, s * 0.18, r["accent"], 0.12)


def draw(ctx: cairo.Context, style: str, p: Palette, w: int, h: int, seed: int = 0, grain: bool = True) -> None:
    if style in scenes.SCENES:  # finished drawings: no vignette and no grain on top
        scenes.draw(ctx, style, p, w, h, seed)
        return
    r = p.roles()
    rnd = random.Random(seed or int(hashlib.sha1((p.name + style).encode()).hexdigest()[:8], 16))
    s = min(w, h)
    lin = cairo.LinearGradient(0, 0, w, h)
    for stop, c in ((0, r["bg_deep"]), (1, r["bg"])):
        lin.add_color_stop_rgb(stop, *C.to_rgbf(c))
    ctx.set_source(lin)
    ctx.paint()
    accents = [r["accent"], r["accent2"], r["magenta"], r["cyan"], r["blue"]]

    if style == "gradient":
        for i, c in enumerate(accents[:4]):
            _radial(ctx, w * (0.15 + 0.7 * rnd.random()), h * (0.1 + 0.8 * rnd.random()), s * (0.55 + 0.25 * rnd.random()),
                    c, 0.38 if p.dark else 0.30)
    elif style == "soft_blobs":
        for i in range(7):
            c = accents[i % len(accents)]
            _radial(ctx, w * rnd.random(), h * rnd.random(), s * (0.18 + 0.3 * rnd.random()), c, 0.45)
        _rgb(ctx, r["bg"], 0.25)
        ctx.paint()
    elif style == "waves":
        layers = 6
        for i in range(layers):
            t = i / (layers - 1)
            c = C.mix(r["accent"], r["accent2"], t)
            c = C.mix(c, r["bg"], 0.25 + 0.55 * (1 - t))
            base = h * (0.42 + 0.1 * i)
            amp = h * (0.04 + 0.03 * rnd.random())
            freq = 1.2 + rnd.random() * 1.4
            ph = rnd.random() * math.tau
            ctx.move_to(0, h)
            for x in range(0, w + 8, 8):
                ctx.line_to(x, base + math.sin(x / w * math.tau * freq + ph) * amp)
            ctx.line_to(w, h)
            ctx.close_path()
            _rgb(ctx, c, 0.92)
            ctx.fill()
    elif style == "mountains":
        _radial(ctx, w * 0.72, h * 0.32, s * 0.16, r["accent2"], 0.95)
        _radial(ctx, w * 0.72, h * 0.32, s * 0.5, r["accent2"], 0.18)
        for i in range(5):
            t = i / 4
            c = C.mix(C.mix(r["accent"], r["bg_alt"], 0.55), r["bg_deep"], t * 0.9)
            ctx.move_to(0, h)
            y0 = h * (0.5 + 0.1 * i)
            x = 0.0
            ctx.line_to(0, y0)
            while x < w:
                x += w * (0.05 + 0.08 * rnd.random())
                ctx.line_to(x, y0 - h * (0.04 + 0.16 * rnd.random()) * (1 - t * 0.4))
            ctx.line_to(w, h)
            ctx.close_path()
            _rgb(ctx, c)
            ctx.fill()
    elif style == "bokeh":
        for i in range(70):
            c = accents[rnd.randrange(len(accents))]
            rad = s * (0.01 + 0.07 * rnd.random() ** 2)
            x, y = w * rnd.random(), h * rnd.random()
            _rgb(ctx, c, 0.10 + 0.25 * rnd.random())
            ctx.arc(x, y, rad, 0, math.tau)
            ctx.fill()
        _radial(ctx, w * 0.5, h * 0.5, s * 0.9, r["accent"], 0.12)
    elif style == "grid":
        _radial(ctx, w * 0.3, h * 0.3, s * 0.9, r["accent"], 0.16)
        _radial(ctx, w * 0.8, h * 0.8, s * 0.8, r["accent2"], 0.12)
        gap = s / 28
        y = gap / 2
        while y < h:
            x = gap / 2
            while x < w:
                _rgb(ctx, r["muted"], 0.25)
                ctx.arc(x, y, max(1.0, s / 900), 0, math.tau)
                ctx.fill()
                x += gap
            y += gap
    elif style == "cyber_grid":
        hz = h * 0.58
        sky = cairo.LinearGradient(0, 0, 0, hz)
        sky.add_color_stop_rgb(0, *C.to_rgbf(r["bg_deep"]))
        sky.add_color_stop_rgb(1, *C.to_rgbf(C.mix(r["bg"], r["accent"], 0.22)))
        ctx.set_source(sky)
        ctx.rectangle(0, 0, w, hz)
        ctx.fill()
        # sun
        sun_r = s * 0.2
        cx, cy = w / 2, hz - sun_r * 0.35
        grad = cairo.LinearGradient(0, cy - sun_r, 0, cy + sun_r)
        grad.add_color_stop_rgb(0, *C.to_rgbf(r["yellow"]))
        grad.add_color_stop_rgb(1, *C.to_rgbf(r["accent"]))
        ctx.save()
        ctx.rectangle(0, 0, w, hz)
        ctx.clip()
        ctx.set_source(grad)
        ctx.arc(cx, cy, sun_r, 0, math.tau)
        ctx.fill()
        _rgb(ctx, r["bg_deep"])
        for i in range(6):
            yy = cy + sun_r * (0.1 + i * 0.15)
            ctx.rectangle(cx - sun_r, yy, sun_r * 2, 2 + i * 1.6)
            ctx.fill()
        ctx.restore()
        _radial(ctx, cx, hz, s * 0.7, r["accent"], 0.25)
        floor = cairo.LinearGradient(0, hz, 0, h)
        floor.add_color_stop_rgb(0, *C.to_rgbf(C.mix(r["bg_deep"], r["accent2"], 0.08)))
        floor.add_color_stop_rgb(1, *C.to_rgbf(r["bg_deep"]))
        ctx.set_source(floor)
        ctx.rectangle(0, hz, w, h - hz)
        ctx.fill()
        ctx.set_line_width(max(1.0, s / 700))
        for i in range(-24, 25):
            _rgb(ctx, r["accent2"], 0.55)
            ctx.move_to(w / 2 + i * w / 60, hz)
            ctx.line_to(w / 2 + i * w / 6, h)
            ctx.stroke()
        y = hz
        k = 0
        while y < h:
            _rgb(ctx, r["accent2"], 0.25 + 0.5 * (y - hz) / (h - hz))
            ctx.move_to(0, y)
            ctx.line_to(w, y)
            ctx.stroke()
            k += 1
            y += 2 + k * k * 0.9 * (h / 1080)
    elif style == "stripes":
        cols = [r["red"], r["orange"], r["yellow"], r["green"], r["blue"]]
        band = h * 0.035
        x0 = -h * 0.2
        for i, c in enumerate(cols):
            ctx.save()
            ctx.translate(w * 0.5, h * 0.5)
            ctx.rotate(-0.42)
            _rgb(ctx, c, 0.95)
            ctx.rectangle(x0 - w, (i - 2.5) * band * 1.25, w * 3, band)
            ctx.fill()
            ctx.restore()
        _radial(ctx, w * 0.5, h * 0.5, s * 0.9, r["bg"], 0.35)
    elif style == "geometric":
        cell = s / 7
        pts = {}
        cols_n = int(w / cell) + 3
        rows_n = int(h / cell) + 3
        for i in range(cols_n):
            for j in range(rows_n):
                pts[(i, j)] = ((i - 1) * cell + rnd.uniform(-0.35, 0.35) * cell,
                               (j - 1) * cell + rnd.uniform(-0.35, 0.35) * cell)
        for i in range(cols_n - 1):
            for j in range(rows_n - 1):
                a, b, c2, d = pts[(i, j)], pts[(i + 1, j)], pts[(i, j + 1)], pts[(i + 1, j + 1)]
                for tri in ((a, b, c2), (b, d, c2)):
                    cx = sum(t[0] for t in tri) / 3 / w
                    cy = sum(t[1] for t in tri) / 3 / h
                    base = C.mix(r["accent"], r["accent2"], max(0, min(1, cx)))
                    col = C.mix(base, r["bg_deep"], 0.35 + 0.5 * max(0, min(1, cy)) + rnd.uniform(-0.06, 0.06))
                    ctx.move_to(*tri[0])
                    ctx.line_to(*tri[1])
                    ctx.line_to(*tri[2])
                    ctx.close_path()
                    _rgb(ctx, col)
                    ctx.fill_preserve()
                    ctx.set_line_width(1)
                    ctx.stroke()
    elif style == "graffiti_wall":
        _graffiti(ctx, p, r, w, h, s, rnd)
    elif style == "starfield":
        _starfield(ctx, p, r, w, h, s, rnd)
    elif style in _GEO:
        _GEO[style](ctx, p, r, w, h, s, rnd)
    elif style == "cyber_city":
        if not _cyber_city(ctx, p, r, w, h, s, rnd):
            draw(ctx, "cyber_grid", p, w, h, seed, grain)
            return
    # vignette
    vig = cairo.RadialGradient(w / 2, h / 2, s * 0.35, w / 2, h / 2, max(w, h) * 0.75)
    vig.add_color_stop_rgba(0, 0, 0, 0, 0)
    vig.add_color_stop_rgba(1, 0, 0, 0, 0.35 if p.dark else 0.08)
    ctx.set_source(vig)
    ctx.paint()
    if grain and w * h <= 4096 * 2400:
        _noise(ctx, w, h, rnd, p)


def _spray(ctx, x, y, rad, col, rnd, strength=1.0):
    _radial(ctx, x, y, rad, col, 0.55 * strength)
    _radial(ctx, x, y, rad * 0.45, col, 0.35 * strength)
    # overspray speckle
    for _ in range(int(rad * 1.6)):
        a = rnd.random() * math.tau
        d = rad * (0.35 + 0.85 * rnd.random() ** 0.6)
        _rgb(ctx, col, 0.25 + 0.5 * rnd.random())
        ctx.arc(x + math.cos(a) * d, y + math.sin(a) * d, max(0.6, rad / 260 * (0.5 + rnd.random() * 2.2)), 0, math.tau)
        ctx.fill()


def _drips(ctx, x, y, col, rnd, s, n=4):
    for _ in range(n):
        dx = x + rnd.uniform(-s * 0.08, s * 0.08)
        length = s * rnd.uniform(0.04, 0.16)
        wd = max(1.5, s * rnd.uniform(0.003, 0.007))
        _rgb(ctx, col, 0.85)
        ctx.rectangle(dx - wd / 2, y, wd, length)
        ctx.fill()
        ctx.arc(dx, y + length, wd * 0.9, 0, math.tau)
        ctx.fill()


def _graffiti(ctx, p: Palette, r: dict, w: int, h: int, s: float, rnd) -> None:
    """Night-wall graffiti backdrop: halftone screen, four emptied cans in the
    corners, drips and a wildstyle arrow throw cut with an ink keyline."""
    if not p.dark:  # light walls: paint with saturated fills, not the deep text tones
        r = dict(r)
        for k in ("accent", "accent2", "cyan", "magenta", "yellow"):
            r[k] = C.saturate(C.lighten(r[k], 0.16), 0.25)
    wall = cairo.LinearGradient(0, 0, 0, h)
    wall.add_color_stop_rgb(0, *C.to_rgbf(r["bg"]))
    wall.add_color_stop_rgb(1, *C.to_rgbf(r["bg_alt"]))
    ctx.set_source(wall)
    ctx.paint()
    # halftone dots, denser towards the centre-left
    step = max(6.0, s / 110)
    dot = "#ffffff" if p.dark else r["ink"]
    y = step / 2
    while y < h:
        x = step / 2 + (step / 2 if int(y / step) % 2 else 0)
        while x < w:
            fall = 1 - min(1.0, math.hypot((x - w * 0.35) / w, (y - h * 0.55) / h) * 1.6)
            if fall > 0:
                _rgb(ctx, dot, 0.05 + 0.05 * fall)
                ctx.arc(x, y, step * 0.18 * (0.4 + fall), 0, math.tau)
                ctx.fill()
            x += step
        y += step
    cans = [(0, 0, r["accent"]), (w, 0, r["accent2"]), (0, h, r["cyan"]), (w, h, r["magenta"])]
    for x, y, col in cans:
        _spray(ctx, x + rnd.uniform(-0.04, 0.04) * w, y + rnd.uniform(-0.04, 0.04) * h, s * rnd.uniform(0.38, 0.5),
               col, rnd, 0.9 if p.dark else 0.6)
    # wildstyle arrow throw
    ink = r["ink"]
    cx, cy = w * 0.5, h * 0.5
    sc = s * 0.0016

    def arrow():
        ctx.new_path()
        ctx.move_to(cx - 260 * sc, cy + 60 * sc)
        ctx.curve_to(cx - 180 * sc, cy - 120 * sc, cx - 20 * sc, cy + 120 * sc, cx + 120 * sc, cy - 40 * sc)
        ctx.line_to(cx + 95 * sc, cy - 75 * sc)
        ctx.line_to(cx + 230 * sc, cy - 70 * sc)
        ctx.line_to(cx + 175 * sc, cy + 55 * sc)
        ctx.line_to(cx + 150 * sc, cy + 15 * sc)
        ctx.curve_to(cx + 10 * sc, cy + 170 * sc, cx - 150 * sc, cy - 40 * sc, cx - 205 * sc, cy + 95 * sc)
        ctx.close_path()

    ctx.save()
    ctx.translate(14 * sc, 14 * sc)  # hard slap shadow, no blur
    arrow()
    _rgb(ctx, ink, 0.9)
    ctx.fill()
    ctx.restore()
    arrow()
    grad = cairo.LinearGradient(cx - 260 * sc, cy, cx + 230 * sc, cy)
    for stop, col in ((0, r["accent"]), (0.55, r["cyan"]), (1, r["accent2"])):
        grad.add_color_stop_rgb(stop, *C.to_rgbf(col))
    ctx.set_source(grad)
    ctx.fill_preserve()
    ctx.set_line_width(max(2.0, 9 * sc))
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    _rgb(ctx, ink)
    ctx.stroke()
    # chrome glint along the top edge
    ctx.save()
    arrow()
    ctx.clip()
    _rgb(ctx, "#ffffff", 0.22)
    ctx.rectangle(cx - 300 * sc, cy - 140 * sc, 600 * sc, 70 * sc)
    ctx.fill()
    ctx.restore()
    _drips(ctx, cx - 120 * sc, cy + 40 * sc, r["accent"], rnd, s, 3)
    _drips(ctx, cx + 160 * sc, cy + 40 * sc, r["accent2"], rnd, s, 2)
    # sticker slaps
    for i, col in enumerate((r["yellow"], r["accent2"], r["accent"])):
        bx, by = w * (0.12 + 0.3 * i + rnd.uniform(-0.03, 0.03)), h * rnd.uniform(0.7, 0.86)
        bw, bh = s * 0.11, s * 0.045
        ctx.save()
        ctx.translate(bx, by)
        ctx.rotate(rnd.uniform(-0.18, 0.18))
        _rgb(ctx, ink, 0.9)
        ctx.rectangle(6 * sc, 6 * sc, bw, bh)
        ctx.fill()
        _rgb(ctx, col)
        ctx.rectangle(0, 0, bw, bh)
        ctx.fill_preserve()
        ctx.set_line_width(max(1.5, 4 * sc))
        _rgb(ctx, ink)
        ctx.stroke()
        ctx.restore()


def render(style: str, p: Palette, w: int, h: int, seed: int = 0) -> Path:
    """The picture as a file, made only once for the same colours, style, seed and size."""
    paths.ensure_app_dirs()
    digest = hashlib.sha1(f"{style}{scenes.stamp(style)}{seed}{w}x{h}{p.to_dict()}".encode()).hexdigest()[:10]
    safe_name = "".join(ch for ch in p.name.lower().replace(" ", "-") if ch.isalnum() or ch == "-")
    out = paths.WALLPAPER_DIR / f"{safe_name}-{style}-{w}x{h}-{digest}.png"
    if not out.is_file():
        surf = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h)
        draw(cairo.Context(surf), style, p, w, h, seed)
        tmp = out.with_name(f".{out.stem}.{os.getpid()}.png")  # a half-written picture must never look finished
        surf.write_to_png(str(tmp))
        os.replace(tmp, out)
    return out


# ------------------------------------------------ a rice's own painted wallpaper
def painted(rice) -> bool:
    """Is the wallpaper painted from the palette (and not a picture)?"""
    return bool(rice.wallpaper_style) and (not rice.wallpaper or Path(rice.wallpaper).parent == paths.WALLPAPER_DIR)


def seed_of(rice) -> int:
    seed = rice.modules.get("wallpaper", {}).get("seed", 0)
    return seed if isinstance(seed, int) and not isinstance(seed, bool) else 0


def follow(rice, w: int = 0, h: int = 0) -> None:
    """Paint the rice's wallpaper in its colours of today and use that file. Without a size: as big as the last one."""
    if not w:
        m = re.search(r"-(\d{2,5})x(\d{2,5})-[0-9a-f]{10}\.png$", rice.wallpaper)
        w, h = (int(m[1]), int(m[2])) if m else (1920, 1080)
    rice.wallpaper = str(render(rice.wallpaper_style, rice.palette, w, h, seed_of(rice)))
