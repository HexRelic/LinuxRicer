"""Outlines for the frames of GNOME Shell, as SVG paths on a square of 120."""

from __future__ import annotations

import math

N = 120  # pixels, square


def wavy(inset: float, seed: float, much: float = 0.7) -> str:
    """A square drawn by hand. The waves are long, so stretching them does no harm."""
    n, far = 14, N - inset
    pts = [(inset + (N - 2 * inset) * i / n, inset + math.sin(i / n * math.tau + seed) * much + math.sin(i / n * math.tau * 2 + seed * 3) * much * 0.5) for i in range(n)]
    ring = pts + [(N - y, x) for x, y in pts] + [(N - x, N - y) for x, y in pts] + [(y, N - x) for x, y in pts]
    assert far > inset
    return "M" + "L".join(f"{x:.2f} {y:.2f}" for x, y in ring) + "Z"


def box(x0: float, y0: float, x1: float, y1: float, r: tuple[float, float, float, float]) -> str:
    """A rectangle with a radius for each corner, clockwise from the top left."""
    a, b, c, d = r
    return (f"M{x0 + a} {y0}H{x1 - b}" + (f"A{b} {b} 0 0 1 {x1} {y0 + b}" if b else "") + f"V{y1 - c}" + (f"A{c} {c} 0 0 1 {x1 - c} {y1}" if c else "")
            + f"H{x0 + d}" + (f"A{d} {d} 0 0 1 {x0} {y1 - d}" if d else "") + f"V{y0 + a}" + (f"A{a} {a} 0 0 1 {x0 + a} {y0}" if a else "") + "Z")


def stepped(i: float, s: float) -> str:
    a, b = i, N - i
    return f"M{a + s} {a}H{b - s}V{a + s}H{b}V{b - s}H{b - s}V{b}H{a + s}V{b - s}H{a}V{a + s}H{a + s}Z"


def spark(x: float, y: float, r: float, col: str, core: str) -> str:
    rays = "".join(f"M{x + math.cos(a) * r * 0.35:.1f} {y + math.sin(a) * r * 0.35:.1f}L{x + math.cos(a) * r:.1f} {y + math.sin(a) * r:.1f}" for a in (i / 8 * math.tau for i in range(8)))
    return f'<path d="{rays}" stroke="{col}" stroke-width="1.1" stroke-linecap="round"/><circle cx="{x}" cy="{y}" r="{r * 0.24:.1f}" fill="{core}"/>'
