"""The small one-coloured symbols of title bars and side bars, in the handwriting of each look.

There is one set of drawings: lines on 16 x 16. A ``Hand`` says how they are
written: with a broad nib, in dots of icing, as bones, in pixels. Programs give
symbolic icons their colour, and only fills are sure to get it, so every line
becomes a shape here.
"""

from __future__ import annotations

import math
import random

from .look import Hand
from .looks import LOOKS

Point = tuple[float, float]
Line = tuple[list[Point], bool]  # points, closed
TAU = 2 * math.pi

# what a symbol is called in icon themes
NAMES = {
    "search": ("system-search", "edit-find"), "find-in": ("nautilus-folder-search",), "menu": ("open-menu",), "back": ("go-previous",), "on": ("go-next",),
    "up": ("go-up",), "down": ("go-down",), "more": ("view-more",), "more-h": ("view-more-horizontal",), "list": ("view-list", "view-list-bullet"),
    "grid": ("view-grid", "view-app-grid"), "pan-down": ("pan-down",), "pan-up": ("pan-up",), "pan-on": ("pan-end",), "pan-back": ("pan-start",),
    "home": ("user-home", "go-home"), "star": ("starred",), "recent": ("document-open-recent",), "network": ("network-workgroup", "network-computer", "folder-remote"),
    "trash": ("user-trash",), "trash-full": ("user-trash-full",), "desktop": ("user-desktop",), "documents": ("folder-documents",), "download": ("folder-download",),
    "music": ("folder-music",), "pictures": ("folder-pictures",), "videos": ("folder-videos",), "templates": ("folder-templates",), "public": ("folder-publicshare",),
    "folder": ("folder",), "disk": ("drive-harddisk", "drive-harddisk-system", "drive-harddisk-solidstate"), "usb": ("drive-removable-media", "drive-harddisk-usb"),
    "eject": ("media-eject",), "plus": ("list-add",), "computer": ("computer",),
}
# read from right to left, back is where on was
MIRROR = {"back": "on", "on": "back", "pan-back": "pan-on", "pan-on": "pan-back"}


# ---------------------------------------------------------------- drawings
def _ring(x: float, y: float, r: float, n: int = 28, turn: float = 0.0) -> Line:
    return [(x + r * math.cos(turn + i * TAU / n), y + r * math.sin(turn + i * TAU / n)) for i in range(n)], True


def _run(*xy: float, closed: bool = False) -> Line:
    return list(zip(xy[::2], xy[1::2])), closed


def _wave(x0: float, x1: float, y: float, deep: float, turns: float) -> Line:
    return [(x0 + (x1 - x0) * i / 24, y + deep * math.sin(i / 24 * TAU * turns)) for i in range(25)], False


def _lens(h: Hand, x: float, y: float, r: float) -> list[Line]:
    if h.lens == "hex":
        return [_ring(x, y, r * 1.06, 6, TAU / 12)]
    if h.lens == "diamond":
        return [_ring(x, y, r * 1.12, 4)]
    if h.lens == "drop":
        return [([(x + r * math.cos(a), y + r * math.sin(a)) for a in (-0.75 + i * (TAU * 0.74) / 24 for i in range(25))] + [(x, y - r * 1.3)], True)]
    if h.lens == "cat":
        ears = [(x - r * 0.95, y - r * 0.3), (x - r * 0.95, y - r * 1.25), (x - r * 0.3, y - r * 0.92), (x + r * 0.3, y - r * 0.92), (x + r * 0.95, y - r * 1.25), (x + r * 0.95, y - r * 0.3)]
        return [(ears + [(x + r * math.cos(a), y + r * math.sin(a)) for a in (0.1 + i * (math.pi - 0.2) / 14 for i in range(15))], True)]
    return [_ring(x, y, r)]


def _bars(h: Hand) -> tuple[list[Line], list[Point]]:
    rows = (3.9, 8.0, 12.1)
    if h.bars == "short":
        return [_run(2.4, rows[0], 13.6, rows[0]), _run(2.4, rows[1], 10.6, rows[1]), _run(2.4, rows[2], 7.6, rows[2])], []
    if h.bars == "wave":
        return [_wave(2.2, 13.8, y, 1.05, 1.5) for y in rows], []
    if h.bars == "zigzag":
        return [_run(2.2, y + 0.9, 5.1, y - 0.9, 8, y + 0.9, 10.9, y - 0.9, 13.8, y + 0.9) for y in rows], []
    if h.bars == "dotted":
        return [_run(6.4, y, 13.8, y) for y in rows], [(3, y) for y in rows]
    if h.bars == "beat":
        return [_run(2.2, rows[0], 13.8, rows[0]), _run(1.8, 8.4, 5.4, 8.4, 6.8, 5.9, 8.8, 10.6, 10.2, 8.4, 14.2, 8.4), _run(2.2, 12.5, 13.8, 12.5)], []
    if h.bars == "censored":
        return [_run(2.4, rows[0], 13.6, rows[0]), _run(2.4, rows[1], 5.6, rows[1]), _run(8.6, rows[1], 13.6, rows[1]), _run(2.4, rows[2], 9.6, rows[2])], []
    if h.bars == "tails":
        return [([(2.2, y), (10.2, y), (11.8, y - 0.1), (12.9, y - 0.7), (13.3, y - 1.7)], False) for y in (4.4, 8.4, 12.4)], []
    return [_run(2.4, y, 13.6, y) for y in rows], []


def _to(h: Hand, turn: int) -> tuple[list[Line], list[list[Point]]]:
    """An arrow. ``turn``: quarters with the clock, from the right."""
    lines: list[Line] = []
    solid: list[list[Point]] = []
    if h.tip == "arrow":
        lines = [_run(2.8, 8, 12.6, 8), _run(8.6, 3.8, 12.9, 8, 8.6, 12.2)]
    elif h.tip == "solid":
        solid = [[(5, 2.9), (13, 8), (5, 13.1)]]
    elif h.tip == "dart":
        solid = [[(3, 2.8), (14, 8), (3, 13.2), (6.4, 8)]]
    elif h.tip == "double":
        lines = [_run(3.6, 3.4, 8, 8, 3.6, 12.6), _run(8.4, 3.4, 12.8, 8, 8.4, 12.6)]
    else:
        lines = [_run(5.8, 3, 10.8, 8, 5.8, 13)]

    def spin(p: Point) -> Point:
        x, y = p[0] - 8, p[1] - 8
        for _ in range(turn):
            x, y = -y, x
        return x + 8, y + 8
    return [([spin(p) for p in pts], c) for pts, c in lines], [[spin(p) for p in pts] for pts in solid]


def drawing(what: str, h: Hand) -> tuple[list[Line], list[list[Point]], list[Point]]:
    """Lines, filled shapes and dots."""
    page = _run(3.6, 2, 9.4, 2, 12.6, 5.2, 12.6, 14, 3.6, 14, closed=True)
    case = [_run(2.6, 4.4, 13.4, 4.4), _run(6, 4, 6.4, 2.1, 9.6, 2.1, 10, 4), _run(3.9, 5, 4.7, 13.9, 11.3, 13.9, 12.1, 5)]
    folder = _run(2, 3.4, 6.2, 3.4, 7.8, 5.4, 14, 5.4, 14, 13, 2, 13, closed=True)
    if what == "search":
        return [*_lens(h, 6.6, 6.8, 4.4), _run(9.9, 10.1, 14, 14.2)], [], []
    if what == "find-in":
        return [([(6.2, 13), (2, 13), (2, 3.4), (6.2, 3.4), (7.8, 5.4), (14, 5.4), (14, 7)], False), *_lens(h, 10.2, 10.2, 2.4), _run(12.1, 12.1, 14.4, 14.4)], [], []
    if what == "menu":
        lines, dots = _bars(h)
        return lines, [], dots
    if what in ("on", "back", "up", "down"):
        return *_to(h, {"on": 0, "down": 1, "back": 2, "up": 3}[what]), []
    if what.startswith("pan-"):
        lines, solid = _to(Hand(tip="solid" if h.tip in ("solid", "dart") else "chevron"), {"pan-on": 0, "pan-down": 1, "pan-back": 2, "pan-up": 3}[what])
        less = lambda p: (8 + (p[0] - 8) * 0.72, 8 + (p[1] - 8) * 0.72)
        return [([less(p) for p in pts], c) for pts, c in lines], [[less(p) for p in pts] for pts in solid], []
    if what == "more":
        return [], [], [(8, 3.2), (8, 8), (8, 12.8)]
    if what == "more-h":
        return [], [], [(3.2, 8), (8, 8), (12.8, 8)]
    if what == "list":
        return [_run(6.4, y, 13.8, y) for y in (3.8, 8, 12.2)], [], [(2.9, y) for y in (3.8, 8, 12.2)]
    if what == "grid":
        return [], [], [(x, y, 2.35) for x in (4.7, 11.3) for y in (4.7, 11.3)]  # type: ignore[misc]
    if what == "home":
        return [_run(1.7, 8.4, 8, 2.5, 14.3, 8.4), _run(3.9, 7.6, 3.9, 13.8, 12.1, 13.8, 12.1, 7.6), _run(8, 13.4, 8, 10.4)], [], []
    if what == "star":
        return [], [[((7.0 if i % 2 == 0 else 3.0) * math.sin(i * TAU / 10) + 8, 8.6 - (7.0 if i % 2 == 0 else 3.0) * math.cos(i * TAU / 10)) for i in range(10)]], []
    if what == "recent":
        return [_ring(8, 8, 5.9), _run(8, 4.8, 8, 8.3, 10.6, 9.7)], [], []
    if what == "network":
        return [_run(5.2, 1.8, 10.8, 1.8, 10.8, 6, 5.2, 6, closed=True), _run(8, 6, 8, 9.2), _run(3.2, 11.6, 3.2, 9.2, 12.8, 9.2, 12.8, 11.6)], [], [(3.2, 13), (12.8, 13)]
    if what == "trash":
        return case, [], []
    if what == "trash-full":
        return [*case, _run(6.8, 7.4, 7.1, 11.4), _run(9.2, 7.4, 8.9, 11.4)], [], []
    if what == "desktop":
        return [_run(1.9, 2.6, 14.1, 2.6, 14.1, 10.8, 1.9, 10.8, closed=True), _run(5.2, 13.9, 10.8, 13.9)], [], []
    if what == "computer":
        return [_run(1.9, 2.4, 14.1, 2.4, 14.1, 10.2, 1.9, 10.2, closed=True), _run(8, 10.4, 8, 13.4), _run(4.6, 13.7, 11.4, 13.7)], [], []
    if what == "documents":
        return [page, _run(6, 8, 10.2, 8), _run(6, 11, 10.2, 11)], [], []
    if what == "download":
        return [_run(8, 2, 8, 9.6), _run(4.4, 6.4, 8, 10, 11.6, 6.4), _run(2.6, 13.6, 13.4, 13.6)], [], []
    if what == "music":
        return [_run(6.5, 12, 6.5, 3.9, 13.2, 2.4, 13.2, 10.6)], [], [(4.8, 12.3, 1.9), (11.5, 10.9, 1.9)]  # type: ignore[list-item]
    if what == "pictures":
        return [_run(1.9, 2.8, 14.1, 2.8, 14.1, 13.2, 1.9, 13.2, closed=True), _run(3.6, 11.2, 6.6, 7.4, 9.2, 10.4, 10.6, 9, 12.4, 11.2)], [], [(10.8, 5.9)]
    if what == "videos":
        return [_run(1.8, 3.4, 10.4, 3.4, 10.4, 12.6, 1.8, 12.6, closed=True)], [[(11.6, 8), (14.6, 4.8), (14.6, 11.2)]], []
    if what == "templates":
        return [_run(2.6, 13.4, 3.6, 9.8, 10.9, 2.5, 13.5, 5.1, 6.2, 12.4, closed=True), _run(9.2, 4.4, 11.6, 6.8)], [], []
    if what == "public":
        return [_run(4, 8, 12, 3.6), _run(4, 8, 12, 12.4)], [], [(3.8, 8, 2), (12, 3.6, 2), (12, 12.4, 2)]  # type: ignore[list-item]
    if what == "folder":
        return [folder], [], []
    if what == "disk":
        return [_run(1.9, 4.6, 14.1, 4.6, 14.1, 11.6, 1.9, 11.6, closed=True), _run(4.4, 8.1, 7.6, 8.1)], [], [(11.3, 8.1)]
    if what == "usb":
        return [_run(4.6, 6.2, 11.4, 6.2, 11.4, 14, 4.6, 14, closed=True), _run(6.3, 5.8, 6.3, 2.2, 9.7, 2.2, 9.7, 5.8)], [], []
    if what == "eject":
        return [_run(2.8, 12.9, 13.2, 12.9)], [[(8, 2.6), (13.4, 9), (2.6, 9)]], []
    return [_run(8, 2.6, 8, 13.4), _run(2.6, 8, 13.4, 8)], [], []


# ------------------------------------------------------------------- lines
def _n(x: float) -> str:
    return f"{x:.2f}".rstrip("0").rstrip(".")


def _shape(pts: list[Point], hole: list[Point] | None = None) -> str:
    rings = [pts] + ([hole] if hole else [])
    return "".join("M" + "L".join(f"{_n(x)} {_n(y)}" for x, y in r) + "Z" for r in rings)


def _disc(x: float, y: float, r: float) -> str:
    return f"M{_n(x - r)} {_n(y)}a{_n(r)} {_n(r)} 0 1 0 {_n(2 * r)} 0a{_n(r)} {_n(r)} 0 1 0 {_n(-2 * r)} 0Z"


def _side(line: Line, off: float) -> list[Point]:
    """The line, moved ``off`` to its left, with sharp corners that don't run away."""
    pts, closed = line
    out, n = [], len(pts)
    for i, (x, y) in enumerate(pts):
        a = pts[i - 1] if closed or i else None
        b = pts[(i + 1) % n] if closed or i < n - 1 else None
        d = [math.atan2(q[1] - p[1], q[0] - p[0]) for p, q in ((a, (x, y)), ((x, y), b)) if p and q and math.dist(p, q) > 1e-6]
        nx, ny = sum(math.sin(e) for e in d), -sum(math.cos(e) for e in d)
        size = math.hypot(nx, ny) or 1.0
        k = min(2.0, len(d) / size) if d else 1.0  # a mitre
        out.append((x + nx / size * off * k, y + ny / size * off * k))
    return out


def _stroke(line: Line, w: float) -> str:
    pts, closed = line
    if closed:
        return _shape(_side(line, w / 2), _side(line, -w / 2)[::-1])
    return _shape(_side(line, w / 2) + _side(line, -w / 2)[::-1])


def _steps(line: Line, step: float) -> list[Point]:
    pts, closed = line
    out: list[Point] = []
    way = pts + pts[:1] if closed else pts
    whole = sum(math.dist(a, b) for a, b in zip(way, way[1:]))
    n = max(1, round(whole / step))
    marks = [whole * i / n for i in range(n if closed else n + 1)]
    at = 0.0
    for a, b in zip(way, way[1:]):
        long = math.dist(a, b)
        while marks and long and marks[0] <= at + long + 1e-6:
            f = (marks.pop(0) - at) / long
            out.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
        at += long
    return out


def _legs(line: Line) -> list[tuple[Point, Point]]:
    pts, closed = line
    return list(zip(pts, pts[1:] + pts[:1] if closed else pts[1:]))


def _longer(line: Line, by: float) -> Line:
    """Square ends."""
    pts, closed = line
    if closed or len(pts) < 2:
        return line

    def out(a: Point, b: Point) -> Point:
        d = math.dist(a, b) or 1.0
        return a[0] + (a[0] - b[0]) / d * by, a[1] + (a[1] - b[1]) / d * by
    return [out(pts[0], pts[1]), *pts[1:-1], out(pts[-1], pts[-2])], False


def _plain(h: Hand, line: Line, w: float) -> list[str]:
    pts, closed = line
    if not h.round:
        return [_stroke(_longer(line, w * 0.3), w)]
    ends = [] if closed else [pts[0], pts[-1]]
    joints = pts if len(pts) < 12 else ends
    return [_stroke(line, w), *(_disc(x, y, w / 2) for x, y in joints)]


def _write(h: Hand, line: Line, seed: int) -> list[str]:
    pts, closed = line
    w, ends = h.w, [] if closed else [pts[0], pts[-1]]
    if h.way == "nib":  # a broad pen, held at an angle: thick down, thin up
        nx, ny = w / 2 * math.cos(-0.7), w / 2 * math.sin(-0.7)
        out = _plain(h, line, 0.75)
        for (ax, ay), (bx, by) in _legs(line):
            if abs((bx - ax) * ny - (by - ay) * nx) > 1e-3:
                out.append(_shape([(ax - nx, ay - ny), (ax + nx, ay + ny), (bx + nx, by + ny), (bx - nx, by - ny)]))
        return out
    if h.way == "beads":
        return [_disc(x, y, w / 2) for x, y in _steps(line, w * 1.12)]
    if h.way == "stitched":
        dots = _steps(line, 1.7)
        return [p for a, b in zip(dots[::2], dots[1::2]) for p in _plain(h, ([a, b], False), w)]
    if h.way == "bones":
        out = _plain(h, line, w * 0.8)
        for (x, y), (ox, oy) in (((pts[0], pts[1]), (pts[-1], pts[-2])) if ends else ()):
            a = math.atan2(y - oy, x - ox)
            out += [_disc(x + s * w * 0.42 * math.sin(a), y - s * w * 0.42 * math.cos(a), w * 0.56) for s in (-1, 1)]
        return out
    if h.way == "tube":  # the outline of a neon tube
        return [_shape(_side(line, w / 2), _side(line, w / 2 - 0.85)[::-1]), _shape(_side(line, 0.85 - w / 2), _side(line, -w / 2)[::-1])] if closed else \
            [_shape(_side(_longer(line, 0.6), w / 2) + _side(_longer(line, 0.6), -w / 2)[::-1], (_side(_longer(line, -0.25), w / 2 - 0.85) + _side(_longer(line, -0.25), 0.85 - w / 2)[::-1])[::-1])]
    if h.way == "brush":  # starts full and runs out
        way = _steps(line, 0.7)
        way = way + way[:1] if closed else way
        n = len(way) - 1
        thick = [w * (0.62 + 0.38 * math.cos(TAU * i / n)) if closed else w * (1 - 0.68 * i / n) for i in range(n + 1)]
        left, right = _side((way, False), 0.5), _side((way, False), -0.5)
        a = [(x + (p - x) * t, y + (q - y) * t) for (x, y), (p, q), t in zip(way, left, thick)]
        b = [(x + (p - x) * t, y + (q - y) * t) for (x, y), (p, q), t in zip(way, right, thick)]
        return [_shape(a + b[::-1]), *([] if closed else [_disc(*pts[0], w / 2)])]
    if h.way in ("shaky", "jagged"):
        r = random.Random(seed)
        big, step = (0.34, 2.4) if h.way == "shaky" else (0.5, 3.0)
        way = _steps(line, step)
        moved = [(x + r.uniform(-big, big), y + r.uniform(-big, big)) for x, y in way]
        return _plain(h, (moved, closed), w)
    if h.way == "stencil" and (closed or len(pts) > 2 or math.dist(pts[0], pts[-1]) > 9.5):
        way = pts + pts[:1] if closed else pts
        whole = sum(math.dist(a, b) for a, b in zip(way, way[1:]))
        gaps = [whole * f for f in ((0.12, 0.62) if closed else (0.64,))]
        parts, now, at = [], [way[0]], 0.0
        for a, b in zip(way, way[1:]):
            long = math.dist(a, b)
            for g in list(gaps):
                if at <= g < at + long:
                    f0, f1 = max(0.0, (g - 0.65 - at) / long), min(1.0, (g + 0.65 - at) / long)
                    now.append((a[0] + (b[0] - a[0]) * f0, a[1] + (b[1] - a[1]) * f0))
                    parts.append(now)
                    now = [(a[0] + (b[0] - a[0]) * f1, a[1] + (b[1] - a[1]) * f1)]
                    gaps.remove(g)
            now.append(b)
            at += long
        return [_stroke((p, False), w) for p in parts + [now] if len(p) > 1 and math.dist(p[0], p[-1]) + len(p) > 2.2]
    if h.way == "serif":
        out = _plain(h, line, w)
        for (x, y), (ox, oy) in (((pts[0], pts[1]), (pts[-1], pts[-2])) if ends else ()):
            a = math.atan2(y - oy, x - ox)
            out.append(_stroke(_run(x - 1.35 * math.sin(a), y + 1.35 * math.cos(a), x + 1.35 * math.sin(a), y - 1.35 * math.cos(a)), 0.9))
        return out
    if h.way == "sparks":  # a thin line that ends in points of light
        return _plain(h, line, w) + [_disc(x, y, w * 1.05) for x, y in ends]
    return _plain(h, line, w)


WAYS = ("plain", "nib", "beads", "stitched", "bones", "tube", "brush", "shaky", "jagged", "stencil", "serif", "sparks", "pixels")


def _dot(h: Hand, x: float, y: float, r: float) -> str:
    if h.dot == "square":
        return _shape([(x - r, y - r), (x + r, y - r), (x + r, y + r), (x - r, y + r)])
    if h.dot == "diamond":
        return _shape([(x, y - r * 1.3), (x + r * 1.3, y), (x, y + r * 1.3), (x - r * 1.3, y)])
    if h.dot == "bar":
        return _shape([(x - r * 0.8, y - r * 1.15), (x + r * 1.3, y - r * 1.15), (x + r * 0.8, y + r * 1.15), (x - r * 1.3, y + r * 1.15)])
    if h.dot == "star":
        return _shape([(x + (r * 1.45 if i % 2 == 0 else r * 0.62) * math.sin(i * TAU / 8), y - (r * 1.45 if i % 2 == 0 else r * 0.62) * math.cos(i * TAU / 8)) for i in range(8)])
    if h.dot == "leaf":
        return f"M{_n(x - r)} {_n(y + r)}V{_n(y)}Q{_n(x - r)} {_n(y - r)} {_n(x + r)} {_n(y - r)}V{_n(y)}Q{_n(x + r)} {_n(y + r)} {_n(x - r)} {_n(y + r)}Z"
    return _disc(x, y, r)


def _pixels(what: str, h: Hand) -> list[str]:
    """Squares of one pixel, on or off: nothing in between."""
    import cairo
    surf = cairo.ImageSurface(cairo.FORMAT_A8, 16, 16)
    cr = cairo.Context(surf)
    cr.set_antialias(cairo.ANTIALIAS_NONE)
    cr.set_line_width(h.w)
    cr.set_line_cap(cairo.LINE_CAP_SQUARE)
    lines, solid, dots = drawing(what, h)
    for pts, closed in lines:
        for x, y in pts:
            cr.line_to(round(x), round(y))
        if closed:
            cr.close_path()
        cr.stroke()
    for pts in solid:
        for x, y in pts:
            cr.line_to(x, y)
        cr.fill()
    for x, y, *r in dots:
        size = max(2, round(2 * (r[0] if r else 1.0)))
        cr.rectangle(round(x) - size // 2, round(y) - size // 2, size, size)
        cr.fill()
    surf.flush()
    d, row = bytes(surf.get_data()), surf.get_stride()
    out = []
    for y in range(16):  # one shape for what lies side by side
        x = 0
        while x < 16:
            wide = 0
            while x + wide < 16 and d[y * row + x + wide] > 127:
                wide += 1
            if wide:
                out.append(f"M{x} {y}h{wide}v1h-{wide}Z")
            x += wide + 1
    return out


def svg(look: str, what: str) -> str:
    h = LOOKS[look].hand
    if h.way == "pixels":
        paths = ["".join(_pixels(what, h))]
    else:
        lines, solid, dots = drawing(what, h)
        paths = [p for i, line in enumerate(lines) for p in _write(h, line, i + 7 * len(what))]
        for pts in solid:
            paths += [_shape(pts), *([_stroke((pts, True), 1.1), *(_disc(x, y, 0.55) for x, y in pts)] if h.round else [])]
        paths += [_dot(h, d[0], d[1], d[2] if len(d) > 2 else 0.55 + h.w * 0.42) for d in dots]  # type: ignore[misc]
    body = "".join(f'<path d="{p}"/>' for p in paths)
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16" fill="#222222">{body}</svg>'


def files(look: str) -> dict[str, bytes]:
    """{"symbolic/go-next-symbolic.svg": …}"""
    out = {}
    for what, names in NAMES.items():
        data = svg(look, what).encode()
        for name in names:
            out[f"symbolic/{name}-symbolic.svg"] = data
            if what in MIRROR:
                out[f"symbolic/{name}-symbolic-rtl.svg"] = svg(look, MIRROR[what]).encode()
    return out
