"""How a logo is printed in other ways: its shape, its light and dark, its outline. For the app icons of the looks."""

from __future__ import annotations

import math
from functools import lru_cache

import cairo

from ...core import color as C

S = 192  # pixels: the largest a dock or an app grid shows


def surface(w: int = S, h: int = S) -> tuple[cairo.ImageSurface, cairo.Context]:
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    return s, cairo.Context(s)


@lru_cache(maxsize=1)
def _dots() -> cairo.SurfacePattern:
    """Light and dark spots around a middle grey, to repeat."""
    n = 7
    tile, cr = surface(n, n)
    for y in range(n):
        for x in range(n):
            v = 0.5 + 0.2 * math.sin(x / n * math.tau) * math.sin(y / n * math.tau) * 1.6
            cr.set_source_rgb(v, v, v)
            cr.rectangle(x, y, 1, 1)
            cr.fill()
    p = cairo.SurfacePattern(tile)
    p.set_extend(cairo.EXTEND_REPEAT)
    return p


def alphas(s: cairo.ImageSurface) -> tuple[bytes, int, int]:
    s.flush()
    w, h, stride = s.get_width(), s.get_height(), s.get_stride()
    raw = bytes(s.get_data())
    if s.get_format() != cairo.FORMAT_ARGB32:
        return b"\xff" * (w * h), w, h
    return b"".join(raw[y * stride + 3:y * stride + w * 4:4] for y in range(h)), w, h


def _grey(s: cairo.ImageSurface, ground: float, dots: bool) -> tuple[cairo.ImageSurface, bytes]:
    """How light each place is, on a ground this light; stretched so that every logo has a dark and a light side."""
    w, h = s.get_width(), s.get_height()
    out, cr = surface(w, h)
    cr.set_source_rgb(ground, ground, ground)
    cr.paint()
    cr.set_source_surface(s)
    cr.paint()
    cr.set_operator(cairo.OPERATOR_HSL_SATURATION)
    cr.set_source_rgb(0.5, 0.5, 0.5)
    cr.paint()
    out.flush()
    one = bytes(out.get_data())[1::4]
    alpha, _w, _h = alphas(s)
    ordered = sorted(v for v, a in zip(one[::23], alpha[::23]) if a > 200) or sorted(one[::23])
    lo, hi = ordered[len(ordered) // 25], ordered[-1 - len(ordered) // 25]
    if hi - lo < 40:
        lo, hi = max(0, lo - 60), min(255, hi + 60)
    table = bytes(max(0, min(255, round((v - lo) * 255 / max(1, hi - lo)))) for v in range(256))
    light = one.translate(table)
    if dots:
        flat = bytearray(out.get_data())
        for ch in range(3):
            flat[ch::4] = light
        again = cairo.ImageSurface.create_for_data(flat, cairo.FORMAT_ARGB32, w, h)
        cr = cairo.Context(again)
        cr.set_operator(cairo.OPERATOR_HARD_LIGHT)
        cr.set_source(_dots())
        cr.paint()
        again.flush()
        light = bytes(flat)[1::4]
    return out, light


def ramp(s: cairo.ImageSurface, ground: float, stops: list[tuple[float, str]], hard: bool = False, dots: bool = False) -> cairo.ImageSurface:
    """The logo printed in other inks: from its darkest to its lightest place along ``stops``."""
    out, light = _grey(s, ground, dots)
    tables = [bytearray(256) for _ in range(3)]
    for v in range(256):
        x = v / 255
        i = max(k for k, (at, _c) in enumerate(stops) if at <= x or k == 0)
        a, c = stops[i]
        b, d = stops[min(i + 1, len(stops) - 1)]
        rgb = C.to_rgb(c if hard or b <= a else C.mix(c, d, (x - a) / (b - a)))
        for t, u in zip(tables, reversed(rgb)):
            t[v] = u
    data = bytearray(out.get_data())
    for ch in range(3):
        data[ch::4] = light.translate(bytes(tables[ch]))
    data[3::4] = b"\xff" * len(light)
    ink = cairo.ImageSurface.create_for_data(data, cairo.FORMAT_ARGB32, s.get_width(), s.get_height())
    final, cr = surface(s.get_width(), s.get_height())
    cr.set_source_surface(ink)
    cr.mask_surface(s)
    return final


def use(cr: cairo.Context, col: str, a: float = 1) -> None:
    cr.set_source_rgba(*C.to_rgbf(col), a)


def spread(cr: cairo.Context, s: cairo.ImageSurface, x: float, y: float, r: float, col: str, n: int = 18) -> None:
    """The shape of a picture, this much fatter: an outline when the picture itself goes on top."""
    use(cr, col)
    for ring in ((r, n), (r * 0.5, n // 2)):
        for i in range(ring[1]):
            a = i / ring[1] * math.tau
            cr.mask_surface(s, x + math.cos(a) * ring[0], y + math.sin(a) * ring[0])


def put(cr: cairo.Context, s: cairo.ImageSurface, x: float, y: float) -> None:
    cr.set_source_surface(s, x, y)
    cr.paint()


def rounded(cr: cairo.Context, x: float, y: float, w: float, h: float, r: float) -> None:
    cr.new_sub_path()
    for cx, cy, a in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180)):
        cr.arc(cx, cy, r, math.radians(a), math.radians(a + 90))
    cr.close_path()


def is_tile(s: cairo.ImageSurface) -> bool:
    """A logo that brings its own background: a square, rounded or not."""
    a, w, h = alphas(s)
    m = w // 12
    sides = [a[(h // 2) * w + m // 2], a[(h // 2) * w + w - 1 - m // 2], a[(m // 2) * w + w // 2], a[(h - 1 - m // 2) * w + w // 2]]
    corners = [a[y * w + x] for y in (m * 2, h - 1 - m * 2) for x in (m * 2, w - 1 - m * 2)]
    return min(sides) > 180 and min(corners) > 180


def own_colour(s: cairo.ImageSurface, default: str) -> str:
    """The colour people would name if you asked them which one this logo has."""
    small, cr = surface(16, 16)
    cr.scale(16 / s.get_width(), 16 / s.get_height())
    cr.set_source_surface(s)
    cr.paint()
    small.flush()
    d = bytes(small.get_data())
    best, col = 0.08, default
    for i in range(0, len(d), 4):
        b, g, r, a = d[i:i + 4]
        if a > 128:
            hexed = "#%02x%02x%02x" % tuple(min(255, v * 255 // a) for v in (r, g, b))
            _h, light, sat = C.to_hls(hexed)
            vivid = sat * (1 - abs(2 * light - 1))
            if vivid > best:
                best, col = vivid, hexed
    return col
