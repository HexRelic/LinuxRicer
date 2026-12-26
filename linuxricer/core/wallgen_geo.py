"""Geometric wallpaper generators (Cairo). Each draws on top of the base
gradient that wallgen.draw() already painted, using only palette roles.

hexagons      honeycomb with lit cells and a soft glow           (sci-fi, clean)
circuit       PCB traces, vias and chips                          (HUD, cyber)
blocks        brutalist slabs on a strict grid, one accent block (brutalist)
deco          art-deco sunburst fans and gold rules               (art deco, retro luxury)
stained_glass voronoi shards with dark leading                    (gothic, cathedral)
topo          topographic contour lines                           (fjords, mountains, maps)
isometric     isometric cube field, three-tone faces              (architecture, neo-skyline)
cyber_city    the original CyberNetrunner skyline (SVG, only for that palette)
"""

from __future__ import annotations

import math

import cairo

from . import color as C
from .palette import Palette


def _rgb(ctx, hex_: str, a: float = 1.0) -> None:
    r, g, b = C.to_rgbf(hex_)
    ctx.set_source_rgba(r, g, b, a)


def _glow(ctx, x, y, rad, hex_, a):
    pat = cairo.RadialGradient(x, y, 0, x, y, rad)
    r, g, b = C.to_rgbf(hex_)
    pat.add_color_stop_rgba(0, r, g, b, a)
    pat.add_color_stop_rgba(1, r, g, b, 0)
    ctx.set_source(pat)
    ctx.arc(x, y, rad, 0, math.tau)
    ctx.fill()


def hexagons(ctx, p: Palette, r: dict, w: int, h: int, s: float, rnd) -> None:
    size = s / 16
    hw, vh = math.sqrt(3) * size, 1.5 * size
    _glow(ctx, w * 0.7, h * 0.35, s * 0.8, r["accent"], 0.18)
    ctx.set_line_width(max(1.0, s / 900))
    row = 0
    y = -size
    while y < h + size:
        x = -hw + (hw / 2 if row % 2 else 0)
        while x < w + hw:
            pts = [(x + size * math.cos(math.radians(60 * k - 30)), y + size * math.sin(math.radians(60 * k - 30)))
                   for k in range(6)]
            ctx.move_to(*pts[0])
            for pt in pts[1:]:
                ctx.line_to(*pt)
            ctx.close_path()
            d = math.hypot(x - w * 0.7, y - h * 0.35) / s
            roll = rnd.random()
            if roll < 0.06:
                _rgb(ctx, r["accent"] if roll < 0.03 else r["accent2"], 0.30 * max(0.25, 1 - d))
                ctx.fill_preserve()
            _rgb(ctx, r["border"], 0.55 * max(0.2, 1.1 - d))
            ctx.stroke()
            x += hw
        y += vh
        row += 1


def circuit(ctx, p: Palette, r: dict, w: int, h: int, s: float, rnd) -> None:
    g = s / 36
    cols, rows = int(w / g) + 2, int(h / g) + 2
    used = set()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for _ in range(int(cols * rows / 9)):
        cx, cy = rnd.randrange(cols), rnd.randrange(rows)
        if (cx, cy) in used:
            continue
        col = r["accent"] if rnd.random() < 0.3 else (r["accent2"] if rnd.random() < 0.3 else r["border"])
        alpha = 0.75 if col != r["border"] else 0.45
        ctx.set_line_width(max(1.0, s / (700 if col != r["border"] else 1000)))
        ctx.move_to(cx * g, cy * g)
        length = rnd.randint(3, 12)
        dx, dy = rnd.choice([(1, 0), (-1, 0), (0, 1), (0, -1)])
        for _k in range(length):
            if rnd.random() < 0.3:  # 45° jogs, like routed traces
                dx, dy = (dx or rnd.choice((-1, 1)), dy or rnd.choice((-1, 1))) if rnd.random() < 0.5 else \
                    rnd.choice([(1, 0), (-1, 0), (0, 1), (0, -1)])
            cx, cy = cx + dx, cy + dy
            used.add((cx, cy))
            ctx.line_to(cx * g, cy * g)
        _rgb(ctx, col, alpha)
        ctx.stroke()
        _rgb(ctx, col, alpha)
        ctx.arc(cx * g, cy * g, g * 0.18, 0, math.tau)
        ctx.fill()
        if col != r["border"]:
            _glow(ctx, cx * g, cy * g, g * 0.9, col, 0.25)
    for _ in range(5):  # chips
        x, y = rnd.uniform(0.1, 0.85) * w, rnd.uniform(0.1, 0.8) * h
        cw, chh = g * rnd.randint(3, 6), g * rnd.randint(2, 4)
        _rgb(ctx, r["bg_deep"], 0.95)
        ctx.rectangle(x, y, cw, chh)
        ctx.fill()
        ctx.set_line_width(max(1.0, s / 900))
        _rgb(ctx, r["accent"], 0.6)
        ctx.rectangle(x, y, cw, chh)
        ctx.stroke()
        for k in range(int(cw / (g / 2))):
            for yy in (y - g * 0.3, y + chh):
                _rgb(ctx, r["muted"], 0.6)
                ctx.rectangle(x + k * g / 2 + g * 0.1, yy, g * 0.2, g * 0.3)
                ctx.fill()


def blocks(ctx, p: Palette, r: dict, w: int, h: int, s: float, rnd) -> None:
    g = s / 9
    _rgb(ctx, r["bg"])
    ctx.paint()
    lit_done = False
    y = 0
    while y < h:
        x = 0
        while x < w:
            cw = g * rnd.choice((1, 1, 2, 3))
            tone = rnd.choice([r["bg_alt"], r["surface"], r["bg_deep"], r["bg"], r["surface"]])
            _rgb(ctx, tone)
            ctx.rectangle(x + 3, y + 3, cw - 6, g - 6)
            ctx.fill()
            if not lit_done and y > h * 0.3 and x > w * 0.4 and rnd.random() < 0.08:
                lit_done = True
                _rgb(ctx, r["accent"])
                ctx.rectangle(x + 3, y + 3, cw - 6, g - 6)
                ctx.fill()
            x += cw
        y += g
    ctx.set_line_width(max(2.0, s / 300))
    _rgb(ctx, r["fg"], 0.85)
    ctx.move_to(g * 0.5, h - g * 0.6)
    ctx.line_to(g * 3.5, h - g * 0.6)
    ctx.stroke()


def deco(ctx, p: Palette, r: dict, w: int, h: int, s: float, rnd) -> None:
    gold = r["accent"] if C.to_hls(r["accent"])[0] * 360 < 70 else r["yellow"]
    cx, cy = w / 2, h * 1.02
    for k in range(48):  # sunburst
        a0 = math.pi + k * math.pi / 48
        a1 = a0 + math.pi / 96
        ctx.move_to(cx, cy)
        ctx.arc(cx, cy, max(w, h) * 1.2, a0, a1)
        ctx.close_path()
        _rgb(ctx, gold, 0.07 if k % 2 else 0.0)
        ctx.fill()
    ctx.set_line_width(max(1.0, s / 500))
    for i in range(7):  # nested fans
        rad = s * (0.12 + i * 0.075)
        _rgb(ctx, gold, 0.8 - i * 0.09)
        ctx.arc(cx, cy, rad, math.pi, 2 * math.pi)
        ctx.stroke()
    for side in (-1, 1):  # stepped columns
        for i in range(5):
            x = cx + side * (s * 0.55 + i * s * 0.05)
            top = h * (0.25 + i * 0.08)
            _rgb(ctx, gold, 0.55 - i * 0.08)
            ctx.move_to(x, h)
            ctx.line_to(x, top)
            ctx.stroke()
            ctx.arc(x, top, s * 0.006, 0, math.tau)
            ctx.fill()
    _rgb(ctx, gold, 0.9)
    ctx.set_line_width(max(1.5, s / 350))
    for yy in (h * 0.08, h * 0.08 + s * 0.012):
        ctx.move_to(w * 0.3, yy)
        ctx.line_to(w * 0.7, yy)
        ctx.stroke()
    ctx.move_to(cx, h * 0.08 + s * 0.035)
    for k in range(4):
        ctx.line_to(cx + (s * 0.02 if k % 2 == 0 else 0), h * 0.08 + s * 0.035 + (k + 1) * s * 0.012)
    ctx.stroke()


def _clip(poly, a, b, c):
    """Keep the part of a polygon where a*x + b*y <= c (Sutherland-Hodgman, one edge)."""
    out = []
    for k in range(len(poly)):
        p1, p2 = poly[k], poly[(k + 1) % len(poly)]
        in1, in2 = a * p1[0] + b * p1[1] <= c, a * p2[0] + b * p2[1] <= c
        if in1:
            out.append(p1)
        if in1 != in2:
            d = a * (p2[0] - p1[0]) + b * (p2[1] - p1[1])
            t = (c - a * p1[0] - b * p1[1]) / d if d else 0
            out.append((p1[0] + t * (p2[0] - p1[0]), p1[1] + t * (p2[1] - p1[1])))
    return out


def stained_glass(ctx, p: Palette, r: dict, w: int, h: int, s: float, rnd) -> None:
    """Exact Voronoi shards (half-plane clipping), tinted glass, dark leading."""
    seeds = [(rnd.random() * w, rnd.random() * h) for _ in range(54)]
    colors = [r["red"], r["blue"], r["accent"], r["accent2"], r["magenta"], r["green"], r["yellow"], r["cyan"]]
    lead = C.mix(r["bg_deep"], "#000000", 0.55)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for i, (sx, sy) in enumerate(seeds):
        poly = [(-10, -10), (w + 10, -10), (w + 10, h + 10), (-10, h + 10)]
        for k, (tx, ty) in enumerate(seeds):
            if k != i and poly:
                a, b = tx - sx, ty - sy
                poly = _clip(poly, a, b, (tx * tx + ty * ty - sx * sx - sy * sy) / 2)
        if len(poly) < 3:
            continue
        ctx.move_to(*poly[0])
        for pt in poly[1:]:
            ctx.line_to(*pt)
        ctx.close_path()
        col = C.mix(colors[i % len(colors)], r["bg_deep"], 0.3 + 0.35 * rnd.random())
        grad = cairo.LinearGradient(sx - s * 0.1, sy - s * 0.1, sx + s * 0.1, sy + s * 0.1)
        grad.add_color_stop_rgb(0, *C.to_rgbf(C.shift(col, 0.08, True)))
        grad.add_color_stop_rgb(1, *C.to_rgbf(col))
        ctx.set_source(grad)
        ctx.fill_preserve()
        _rgb(ctx, lead)
        ctx.set_line_width(max(3.0, s / 140))
        ctx.stroke()
    _glow(ctx, w * 0.5, h * 0.1, s * 0.8, r["yellow"], 0.16)  # light falling through


def topo(ctx, p: Palette, r: dict, w: int, h: int, s: float, rnd) -> None:
    """Contour lines of a smooth random height field (marching squares)."""
    peaks = [(rnd.random() * w, rnd.random() * h, s * (0.15 + 0.35 * rnd.random()), rnd.uniform(0.6, 1.0))
             for _ in range(6)]

    def height(x, y):
        return sum(a * math.exp(-((x - px) ** 2 + (y - py) ** 2) / (2 * sd * sd)) for px, py, sd, a in peaks)
    step = max(6, int(s / 120))
    nx, ny = int(w / step) + 2, int(h / step) + 2
    field = [[height(i * step, j * step) for i in range(nx)] for j in range(ny)]
    levels = 18
    top = max(max(row) for row in field) or 1
    ctx.set_line_width(max(1.0, s / 900))
    for lv in range(1, levels):
        t = lv / levels * top
        major = lv % 5 == 0
        _rgb(ctx, r["accent"] if major else C.mix(r["border"], r["accent2"], lv / levels), 0.9 if major else 0.65)
        for j in range(ny - 1):
            for i in range(nx - 1):
                a, b, c, d = field[j][i], field[j][i + 1], field[j + 1][i + 1], field[j + 1][i]
                pts = []
                for (v0, v1, x0, y0, x1, y1) in ((a, b, i, j, i + 1, j), (b, c, i + 1, j, i + 1, j + 1),
                                                 (d, c, i, j + 1, i + 1, j + 1), (a, d, i, j, i, j + 1)):
                    if (v0 < t) != (v1 < t):
                        f = (t - v0) / (v1 - v0)
                        pts.append(((x0 + (x1 - x0) * f) * step, (y0 + (y1 - y0) * f) * step))
                if len(pts) >= 2:
                    ctx.move_to(*pts[0])
                    ctx.line_to(*pts[1])
        ctx.stroke()


def isometric(ctx, p: Palette, r: dict, w: int, h: int, s: float, rnd) -> None:
    a = s / 14
    dx, dy = a * math.sqrt(3) / 2, a / 2
    faces = (C.mix(r["surface"], r["accent"], 0.15), r["bg_alt"], C.mix(r["surface"], r["bg_deep"], 0.4))
    row = 0
    y = -a
    while y < h + a:
        x = -dx + (dx if row % 2 else 0)
        while x < w + dx:
            lit = rnd.random() < 0.05
            hgt = a * (0.3 + rnd.random() * 1.6) if rnd.random() < 0.45 else a * 0.15
            top = [(x, y - hgt), (x + dx, y + dy - hgt), (x, y + 2 * dy - hgt), (x - dx, y + dy - hgt)]
            left = [(x - dx, y + dy - hgt), (x, y + 2 * dy - hgt), (x, y + 2 * dy), (x - dx, y + dy)]
            right = [(x + dx, y + dy - hgt), (x, y + 2 * dy - hgt), (x, y + 2 * dy), (x + dx, y + dy)]
            for poly, col in ((left, faces[1]), (right, faces[2]), (top, r["accent"] if lit else faces[0])):
                ctx.move_to(*poly[0])
                for pt in poly[1:]:
                    ctx.line_to(*pt)
                ctx.close_path()
                _rgb(ctx, col, 0.95)
                ctx.fill_preserve()
                _rgb(ctx, r["bg_deep"], 0.6)
                ctx.set_line_width(1)
                ctx.stroke()
            x += 2 * dx
        y += dy * 1.0 + a * 0.5
        row += 1


def cyber_city(ctx, p: Palette, r: dict, w: int, h: int, s: float, rnd) -> bool:
    """The original CyberNetrunner wallpaper, scaled to cover. False if unavailable."""
    from .ports import PORTS
    svg = PORTS / "cybernetrunner/wallpapers/cyber-city.svg"
    try:
        import io
        import gi
        gi.require_version("GdkPixbuf", "2.0")
        from gi.repository import GdkPixbuf
        scale = max(w / 1920, h / 1080)
        pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(svg), int(1920 * scale) + 1, int(1080 * scale) + 1, True)
        ok, data = pb.save_to_bufferv("png", [], [])
        img = cairo.ImageSurface.create_from_png(io.BytesIO(data))
    except Exception:  # noqa: BLE001 - no SVG loader: fall back to a generated style
        return False
    ctx.set_source_surface(img, (w - img.get_width()) / 2, (h - img.get_height()) / 2)
    ctx.paint()
    return True


STYLES = [("hexagons", "Honeycomb"), ("circuit", "Circuit board"), ("blocks", "Brutalist blocks"),
          ("deco", "Art deco"), ("stained_glass", "Stained glass"), ("topo", "Topographic"),
          ("isometric", "Isometric city"), ("cyber_city", "CyberNetrunner skyline")]
DRAW = {"hexagons": hexagons, "circuit": circuit, "blocks": blocks, "deco": deco, "stained_glass": stained_glass,
        "topo": topo, "isometric": isometric}
