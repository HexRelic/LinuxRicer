#!/usr/bin/env python3
"""Generate LinuxRicer's symbolic icons.

GTK recolours symbolic icons by *filling* shapes with the foreground colour,
so every icon is built from filled primitives only (no strokes). Holes use
fill-rule="evenodd" inside a single path. Output: linuxricer/data/icons/.
"""

from __future__ import annotations

import math
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "linuxricer" / "data" / "icons"


def f(v: float) -> str:
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return s if s != "-0" else "0"


def rrect(x, y, w, h, r) -> str:
    r = min(r, w / 2, h / 2)
    if r <= 0:
        return f"M{f(x)} {f(y)}h{f(w)}v{f(h)}h{f(-w)}z"
    return (f"M{f(x + r)} {f(y)}h{f(w - 2 * r)}a{f(r)} {f(r)} 0 0 1 {f(r)} {f(r)}v{f(h - 2 * r)}"
            f"a{f(r)} {f(r)} 0 0 1 {f(-r)} {f(r)}h{f(-(w - 2 * r))}a{f(r)} {f(r)} 0 0 1 {f(-r)} {f(-r)}"
            f"v{f(-(h - 2 * r))}a{f(r)} {f(r)} 0 0 1 {f(r)} {f(-r)}z")


def circle(cx, cy, r) -> str:
    return f"M{f(cx - r)} {f(cy)}a{f(r)} {f(r)} 0 1 0 {f(2 * r)} 0a{f(r)} {f(r)} 0 1 0 {f(-2 * r)} 0z"


def poly(*pts) -> str:
    return "M" + "L".join(f"{f(x)} {f(y)}" for x, y in pts) + "z"


def line(x1, y1, x2, y2, w) -> str:
    """Thick line with rounded caps as a single filled path."""
    dx, dy = x2 - x1, y2 - y1
    ln = math.hypot(dx, dy) or 1
    nx, ny = -dy / ln * w / 2, dx / ln * w / 2
    r = w / 2
    return (f"M{f(x1 + nx)} {f(y1 + ny)}L{f(x2 + nx)} {f(y2 + ny)}"
            f"A{f(r)} {f(r)} 0 0 0 {f(x2 - nx)} {f(y2 - ny)}L{f(x1 - nx)} {f(y1 - ny)}"
            f"A{f(r)} {f(r)} 0 0 0 {f(x1 + nx)} {f(y1 + ny)}z")


def polyline(pts, w) -> list[str]:
    return [line(*pts[i], *pts[i + 1], w) for i in range(len(pts) - 1)]


def arc_band(cx, cy, r, w, a0, a1) -> str:
    """Annulus sector from angle a0 to a1 (degrees, clockwise from +x)."""
    ro, ri = r + w / 2, r - w / 2
    t0, t1 = math.radians(a0), math.radians(a1)
    large = 1 if (a1 - a0) % 360 > 180 else 0
    p = lambda rr, t: (cx + rr * math.cos(t), cy + rr * math.sin(t))  # noqa: E731
    o0, o1, i1, i0 = p(ro, t0), p(ro, t1), p(ri, t1), p(ri, t0)
    return (f"M{f(o0[0])} {f(o0[1])}A{f(ro)} {f(ro)} 0 {large} 1 {f(o1[0])} {f(o1[1])}"
            f"A{f(w / 2)} {f(w / 2)} 0 0 1 {f(i1[0])} {f(i1[1])}"
            f"A{f(ri)} {f(ri)} 0 {large} 0 {f(i0[0])} {f(i0[1])}A{f(w / 2)} {f(w / 2)} 0 0 1 {f(o0[0])} {f(o0[1])}z")


def ring(cx, cy, r, w) -> str:
    return circle(cx, cy, r + w / 2) + circle(cx, cy, r - w / 2)


def rring(x, y, w, h, r, t) -> str:
    return rrect(x, y, w, h, r) + rrect(x + t, y + t, w - 2 * t, h - 2 * t, max(0, r - t))


def gear(cx, cy, r_out, r_in, teeth, hole) -> str:
    pts = []
    n = teeth * 4
    for i in range(n):
        a = 2 * math.pi * i / n - math.pi / 2
        rr = r_out if (i % 4) in (0, 1) else r_in
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return poly(*pts) + circle(cx, cy, hole)


T = 1.5  # stroke-like thickness

ICONS: dict[str, list[str]] = {
    "home": [poly((8, 1.2), (15, 7.6), (13.4, 7.6), (13.4, 14.5), (2.6, 14.5), (2.6, 7.6), (1, 7.6)) + rrect(6.4, 9.5, 3.2, 5, 0.8)],
    "palette": [circle(8, 8, 7) + circle(4.8, 6.2, 1.25) + circle(8, 4.2, 1.25) + circle(11.3, 6, 1.25)
                + circle(4.9, 10, 1.25) + circle(10.3, 11, 1.9)],
    "image": [rring(1, 2, 14, 12, 2.5, T), poly((3.5, 12), (7, 7.5), (9.5, 10.2), (11, 8.8), (12.5, 12)), circle(11, 5.5, 1.4)],
    "font": [poly((1.5, 14), (6.2, 2), (9.8, 2), (14.5, 14), (12, 14), (10.9, 11), (5.1, 11), (4, 14))
             + poly((5.9, 8.8), (10.1, 8.8), (8, 3.6))],
    "brush": [line(14.2, 1.8, 8, 8, 2.4), "M8.6 9.4c1.6 1.6 1.2 4.3-1 5.2-1.6.7-4.4.6-6.1.1 1-0.7 1.3-1.6 1.4-2.8.2-2 2.6-3.6 4.6-3.6.4 0 .8.4 1.1 1.1z"],
    "desktop": [rring(1, 2, 14, 9.5, 2, T), rrect(5, 13, 6, 1.6, 0.8), rrect(7.2, 11, 1.6, 2.5, 0)],
    "bar": [rring(1, 2, 14, 12, 2.5, T), rrect(1, 2, 14, 3.5, 1.5), rrect(5, 11, 6, 1.4, 0.7)],
    "terminal": [rring(1, 2, 14, 12, 2.5, T)] + polyline([(4.2, 6), (6.7, 8.2), (4.2, 10.4)], 1.5) + [rrect(8, 9.7, 4, 1.4, 0.7)],
    "prompt": polyline([(2, 3.5), (6.5, 8), (2, 12.5)], 2) + [rrect(8, 11.6, 6.5, 1.9, 0.95)],
    "shell": [rrect(1, 2, 14, 12, 2.6) + poly((4, 5.2), (5.2, 4.2), (8.6, 7.6), (5.2, 11), (4, 10), (6.4, 7.6)) + rrect(8.6, 9.8, 3.6, 1.4, 0.6)],
    "split": [rring(1, 2, 14, 12, 2.5, T), rrect(7.25, 2, T, 12, 0), rrect(7.25, 7.25, 7.75, T, 0)],
    "code": polyline([(5.2, 3.8), (1.6, 8), (5.2, 12.2)], 1.8) + polyline([(10.8, 3.8), (14.4, 8), (10.8, 12.2)], 1.8) + [line(9.4, 2.6, 6.6, 13.4, 1.6)],
    "browser": [ring(8, 8, 6.25, T), "M8 1.5c2.3 1.8 3.3 4.1 3.3 6.5S10.3 12.7 8 14.5c-2.3-1.8-3.3-4.1-3.3-6.5S5.7 3.3 8 1.5zm0 2.1c-1.2 1.2-1.8 2.7-1.8 4.4s.6 3.2 1.8 4.4c1.2-1.2 1.8-2.7 1.8-4.4S9.2 4.8 8 3.6z",
                rrect(1.8, 7.25, 12.4, T, 0)],
    "puzzle": ["M3 4h3a2 2 0 1 1 4 0h3v3.2a2 2 0 1 1 0 3.6V14H9.8a2 2 0 1 0-3.6 0H3v-3.2a2 2 0 1 0 0-3.6z"],
    "package": [poly((8, 1), (14.5, 4.5), (14.5, 11.5), (8, 15), (1.5, 11.5), (1.5, 4.5))
                + poly((8, 3), (12.2, 5.2), (8, 7.4), (3.8, 5.2)) + poly((3.2, 6.6), (7.3, 8.8), (7.3, 12.8), (3.2, 10.6))
                + poly((12.8, 6.6), (12.8, 10.6), (8.7, 12.8), (8.7, 8.8))],
    "layers": [poly((8, 1.5), (15, 5), (8, 8.5), (1, 5)), poly((2.6, 7.6), (8, 10.3), (13.4, 7.6), (15, 8.4), (8, 11.9), (1, 8.4)),
               poly((2.6, 11), (8, 13.7), (13.4, 11), (15, 11.8), (8, 15.3), (1, 11.8))],
    "history": [arc_band(8, 8, 5.8, T, -200, 150), poly((0.6, 4.6), (4.8, 4.2), (2.4, 8.2)), rrect(7.25, 4.4, T, 4.4, 0.7), line(8, 8.2, 10.6, 9.8, T)],
    "settings": [gear(8, 8, 7.2, 5.4, 8, 2.3)],
    "info": [ring(8, 8, 6.25, T), circle(8, 4.9, 1.1), rrect(7.2, 6.9, 1.6, 5, 0.8)],
    "chart": [rrect(2, 8, 3, 6, 1), rrect(6.5, 4, 3, 10, 1), rrect(11, 1.5, 3, 12.5, 1)],
    "folder": ["M1 4a2 2 0 0 1 2-2h3.6l1.8 2H13a2 2 0 0 1 2 2v6.5a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2z"],
    "git": [circle(4, 3.5, 2), circle(4, 12.5, 2), circle(12, 5.5, 2), rrect(3.25, 4, T, 8, 0), "M12 7.2c0 3.2-2.8 3.6-7.4 4.3l-.2-1.5c4.4-.6 6.1-1 6.1-2.8z"],
    "search": [ring(6.5, 6.5, 4.5, 1.8), line(10, 10, 14.2, 14.2, 2.2)],
    "music": [circle(4, 12.5, 2.4), circle(12, 10.5, 2.4), rrect(5.2, 2.5, 1.6, 10, 0.6), rrect(13.2, 1, 1.6, 9.6, 0.6), poly((5.2, 2.5), (14.8, 0.5), (14.8, 3.2), (5.2, 5.2))],
    "text": [rrect(1.5, 2.5, 13, 1.8, 0.9), rrect(1.5, 6.1, 10, 1.8, 0.9), rrect(1.5, 9.7, 13, 1.8, 0.9), rrect(1.5, 13.1, 7, 1.8, 0.9)],
    "note": ["M3 1h6.5L14 5.5V13a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V3a2 2 0 0 1 2-2zm1 7v1.5h7V8zm0 3v1.5h5V11zM9 2.2V6h3.8z"],
    "document": ["M4 1h5v3.8A1.2 1.2 0 0 0 10.2 6H14v7a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V3a2 2 0 0 1 2-2zM4.8 8.2v1.2h6.4V8.2zM4.8 11v1.2h4.4V11z", "M10.2 1L14 4.8h-3.2a.6.6 0 0 1-.6-.6z"],
    "mail": ["M3 3h10a2 2 0 0 1 2 2v.35L8 9.2 1 5.35V5a2 2 0 0 1 2-2z", "M1 7.05l7 3.85 7-3.85V11a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2z"],
    "chat": [rrect(1, 1.5, 14, 10, 3) + circle(4.8, 6.5, 1.1) + circle(8, 6.5, 1.1) + circle(11.2, 6.5, 1.1), poly((3.5, 10.5), (7, 10.5), (3.5, 14.5))],
    "window": [rring(1, 2, 14, 12, 2.5, T), rrect(1, 2, 14, 4, 2.5) + circle(4, 4, 0.9) + circle(6.8, 4, 0.9)],
    "dock": [rring(1, 1.5, 14, 8, 2, T), rrect(1.5, 10.5, 13, 4.5, 2.2) + rrect(3.5, 11.8, 2.2, 2, 0.6) + rrect(6.9, 11.8, 2.2, 2, 0.6) + rrect(10.3, 11.8, 2.2, 2, 0.6)],
    "launcher": [rrect(x, y, 3.6, 3.6, 1.1) for y in (1.4, 6.2, 11) for x in (1.4, 6.2, 11)],
    "lock": [arc_band(8, 6.2, 3.4, 1.8, 180, 360), rrect(3.7, 5.3, 1.8, 2.8, 0), rrect(10.5, 5.3, 1.8, 2.8, 0),
             rrect(2, 7.5, 12, 7.5, 2) + circle(8, 10.6, 1.3) + rrect(7.4, 10.6, 1.2, 2.6, 0.5)],
    "sparkle": ["M7 1c.5 3.6 2 5.1 5.6 5.6C9 7.1 7.5 8.6 7 12.2 6.5 8.6 5 7.1 1.4 6.6 5 6.1 6.5 4.6 7 1z",
                "M12.5 9.6c.3 1.7.9 2.4 2.6 2.6-1.7.3-2.3.9-2.6 2.6-.3-1.7-.9-2.3-2.6-2.6 1.7-.2 2.3-.9 2.6-2.6z"],
    "bell": ["M8 1.2c.6 0 1 .4 1 1v.5c2.3.5 3.8 2.4 3.8 4.8v2.8l1.5 1.9v.8H1.7v-.8l1.5-1.9V7.5C3.2 5.1 4.7 3.2 7 2.7v-.5c0-.6.4-1 1-1z",
             circle(8, 14, 1.6)],
    "tiles": [rrect(1, 1.5, 7, 13, 2), rrect(9.2, 1.5, 5.8, 6, 2), rrect(9.2, 8.7, 5.8, 5.8, 2)],
    "gnome": [rring(1, 2, 14, 12, 2.5, T), rrect(1, 2, 14, 3, 1.5), rrect(3, 7, 2.2, 5, 1.1), rrect(6.5, 7, 6.5, 5, 1.2)],
    "generic": [rrect(1.5, 1.5, 13, 13, 3.5) + circle(8, 8, 2.5)],
    "check": polyline([(2.5, 8.5), (6.3, 12.2), (13.5, 4)], 2.2),
    "warning": [poly((8, 1.2), (15.2, 14.2), (0.8, 14.2)) + rrect(7.15, 5.5, 1.7, 4.8, 0.8) + circle(8, 12.2, 1)],
    "apply": [circle(8, 8, 7) + poly((4, 8.2), (5.2, 7), (7, 8.8), (10.9, 4.9), (12.1, 6.1), (7, 11.2))],
    "undo": [arc_band(8.5, 9, 5, 1.8, 200, 450), poly((0.8, 3.2), (6.4, 4.6), (2.4, 8.6))],
    "copy": [rring(5, 5, 10, 10, 2, T), rrect(1, 1, 10, 10, 2) + rrect(2.5, 2.5, 7, 7, 1)],
    "download": [line(8, 1.5, 8, 9.5, 1.8)] + polyline([(4.5, 6.8), (8, 10.3), (11.5, 6.8)], 1.8) + [rrect(1.5, 12.6, 13, 1.8, 0.9)],
    "upload": [line(8, 3, 8, 11, 1.8)] + polyline([(4.5, 5.7), (8, 2.2), (11.5, 5.7)], 1.8) + [rrect(1.5, 12.6, 13, 1.8, 0.9)],
    "dice": [rrect(1.5, 1.5, 13, 13, 3) + circle(5, 5, 1.3) + circle(11, 5, 1.3) + circle(8, 8, 1.3) + circle(5, 11, 1.3) + circle(11, 11, 1.3)],
    "eye": ["M8 3c3.5 0 6.2 2.2 7.5 5-1.3 2.8-4 5-7.5 5S1.8 10.8.5 8C1.8 5.2 4.5 3 8 3zm0 1.6c-2.6 0-4.6 1.4-5.7 3.4 1.1 2 3.1 3.4 5.7 3.4s4.6-1.4 5.7-3.4C12.6 6 10.6 4.6 8 4.6z",
            circle(8, 8, 2.2)],
    "trash": [rrect(1.5, 3, 13, 1.8, 0.9), rrect(5.5, 1, 5, 2.5, 1), "M3 5.6h10l-.8 8A1.6 1.6 0 0 1 10.6 15H5.4a1.6 1.6 0 0 1-1.6-1.4zm3 2v5.4h1.3V7.6zm2.7 0v5.4H10V7.6z"],
    "plus": [rrect(7.1, 2, 1.8, 12, 0.9), rrect(2, 7.1, 12, 1.8, 0.9)],
    "minus": [rrect(2, 7.1, 12, 1.8, 0.9)],
    "shield": ["M8 1l6 2.3v4.2c0 3.6-2.5 6.4-6 7.5-3.5-1.1-6-3.9-6-7.5V3.3zm2.9 4.3L7.2 9 5.4 7.2 4.3 8.3 7.2 11.2l4.8-4.8z"],
    "scale": [rrect(7.25, 1, T, 13, 0.7), rrect(2.2, 3, 11.6, T, 0.75), rrect(4.4, 13.2, 7.2, 1.6, 0.8)]
             + [line(x, 3.8, x + d, 9.2, 0.9) for x in (3.4, 12.6) for d in (-2.1, 2.1)] + ["M0.5 9h5.8a2.9 2.9 0 0 1-5.8 0z", "M9.7 9h5.8a2.9 2.9 0 0 1-5.8 0z"],
    "sun": [circle(8, 8, 3.2)] + [line(8 + 5 * math.cos(a), 8 + 5 * math.sin(a), 8 + 6.8 * math.cos(a), 8 + 6.8 * math.sin(a), 1.5)
                                  for a in [i * math.pi / 4 for i in range(8)]],
    "moon": ["M9.6 1.2A6.9 6.9 0 1 0 14.8 11 5.6 5.6 0 0 1 9.6 1.2z"],
    "snow": [q for i in range(3) for a in [math.pi / 2 + i * math.pi / 3] for d in (1, -1) for q in (
                line(8, 8, 8 + d * 7 * math.cos(a), 8 + d * 7 * math.sin(a), 1.3),
                *(line(8 + d * 4.2 * math.cos(a), 8 + d * 4.2 * math.sin(a), 8 + d * (4.2 * math.cos(a) + 2.4 * math.cos(a + t)),
                       8 + d * (4.2 * math.sin(a) + 2.4 * math.sin(a + t)), 1.2) for t in (math.pi / 3, -math.pi / 3)))],
    "contrast": [circle(8, 8, 7) + "M8 2.6a5.4 5.4 0 0 1 0 10.8z"],
    "wand": [line(2, 14, 10, 6, 2), "M12 .8c.3 1.6.9 2.2 2.5 2.5-1.6.3-2.2.9-2.5 2.5-.3-1.6-.9-2.2-2.5-2.5C11.1 3 11.7 2.4 12 .8z",
             circle(14.2, 8.4, 0.9), circle(7.6, 2, 0.9)],
    "external": ["M3 2h4v1.6H3.6v8.8h8.8V9H14v4a1 1 0 0 1-1 1H3a1 1 0 0 1-1-1V3a1 1 0 0 1 1-1z", line(7.5, 8.5, 13.2, 2.8, 1.6), poly((9, 1.6), (14.4, 1.6), (14.4, 7))],
    "menu": [rrect(2, 3, 12, 1.8, 0.9), rrect(2, 7.1, 12, 1.8, 0.9), rrect(2, 11.2, 12, 1.8, 0.9)],
    "sidebar": [rring(1, 2, 14, 12, 2.5, T), rrect(1, 2, 5.5, 12, 2.5)],
    "refresh": [arc_band(8, 8, 5.6, 1.8, -60, 240), poly((14.6, 1.5), (14.2, 7), (9.4, 4.6))],
    "sliders": [rrect(1.5, 3.2, 13, 1.6, 0.8), circle(5, 4, 2), rrect(1.5, 7.2, 13, 1.6, 0.8), circle(11, 8, 2),
                rrect(1.5, 11.2, 13, 1.6, 0.8), circle(7, 12, 2)],
    "star": [poly(*[(8 + (7 if i % 2 == 0 else 3) * math.cos(-math.pi / 2 + i * math.pi / 5),
                     8.4 + (7 if i % 2 == 0 else 3) * math.sin(-math.pi / 2 + i * math.pi / 5)) for i in range(10)])],
    "keyboard": [rring(0.8, 3, 14.4, 10, 2, T)] + [rrect(x, 5.6, 1.6, 1.6, 0.4) for x in (3, 5.6, 8.2, 10.8)]
                + [rrect(x, 8, 1.6, 1.6, 0.4) for x in (3, 10.8)] + [rrect(5, 10.4, 6, 1.4, 0.6), rrect(5.6, 8, 4.6, 1.6, 0.4)],
    "close": [line(3.5, 3.5, 12.5, 12.5, 1.8), line(12.5, 3.5, 3.5, 12.5, 1.8)],
    "go-next": polyline([(6, 3), (11, 8), (6, 13)], 1.9),
    "go-down": polyline([(3, 6), (8, 11), (13, 6)], 1.9),
    "drop": ["M8 1.2c2.8 3.4 5 6 5 8.6a5 5 0 0 1-10 0c0-2.6 2.2-5.2 5-8.6z"],
    "edit": ["M11.3 1.6a1.6 1.6 0 0 1 2.3 0l.8.8a1.6 1.6 0 0 1 0 2.3L6 13.1l-3.9 1 1-3.9z", rrect(8.5, 13.2, 6, 1.6, 0.8)],
    "heart": ["M8 14.2 2.3 8.6A3.6 3.6 0 0 1 8 4a3.6 3.6 0 0 1 5.7 4.6z"],
}


def svg(paths: list[str]) -> str:
    body = "".join(f'<path d="{p}" fill="#2e3436" fill-rule="evenodd"/>' for p in paths)
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16">{body}</svg>\n'


# The app icon is the project logo (rice bowl with a peeking penguin), kept as docs/assets/logo.svg.
APP_ICON = (OUT.parent.parent.parent / "docs" / "assets" / "logo.svg").read_text(encoding="utf-8")


def main() -> None:
    symbols = OUT / "hicolor" / "scalable" / "actions"  # GTK 4.14 to 4.18 only colours symbols that lie in an icon theme
    symbols.mkdir(parents=True, exist_ok=True)
    for name, paths in ICONS.items():
        (symbols / f"lr-{name}-symbolic.svg").write_text(svg(paths), encoding="utf-8")
    apps = OUT / "hicolor" / "scalable" / "apps"
    apps.mkdir(parents=True, exist_ok=True)
    (apps / "io.github.hexrelic.LinuxRicer.svg").write_text(APP_ICON, encoding="utf-8")
    (OUT / "io.github.hexrelic.LinuxRicer.svg").write_text(APP_ICON, encoding="utf-8")
    print(f"wrote {len(ICONS)} symbolic icons + app icon to {OUT}")


if __name__ == "__main__":
    main()
