"""Generate a full palette from an image (local, pure Python k-means)."""

from __future__ import annotations

import random

import gi

gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf  # noqa: E402

from . import color as C  # noqa: E402
from .palette import Palette  # noqa: E402


def _pixels(path: str, size: int = 96) -> list[tuple[int, int, int]]:
    pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(path, size, size, True)
    w, h, rs, n = pb.get_width(), pb.get_height(), pb.get_rowstride(), pb.get_n_channels()
    data = pb.get_pixels()
    out = []
    for y in range(h):
        row = y * rs
        for x in range(w):
            i = row + x * n
            if n == 4 and data[i + 3] < 128:
                continue
            out.append((data[i], data[i + 1], data[i + 2]))
    return out


def _kmeans(px: list[tuple[int, int, int]], k: int = 10, iters: int = 12) -> list[tuple[tuple[int, int, int], int]]:
    rnd = random.Random(7)
    cents = [px[rnd.randrange(len(px))] for _ in range(k)]
    counts = [0] * k
    for _ in range(iters):
        sums = [[0, 0, 0] for _ in range(k)]
        counts = [0] * k
        for p in px:
            best = min(range(k), key=lambda j: (p[0] - cents[j][0]) ** 2 + (p[1] - cents[j][1]) ** 2 + (p[2] - cents[j][2]) ** 2)
            s = sums[best]
            s[0] += p[0]
            s[1] += p[1]
            s[2] += p[2]
            counts[best] += 1
        cents = [(s[0] // c, s[1] // c, s[2] // c) if c else cents[j] for j, (s, c) in enumerate(zip(sums, counts))]
    return sorted(zip(cents, counts), key=lambda t: -t[1])


def _hue_target(cands: list[str], hue: float, light: float, sat: float) -> str:
    best, best_d = None, 1e9
    for c in cands:
        h, l, s = C.to_hls(c)
        if s < 0.25:
            continue
        d = min(abs(h - hue), 1 - abs(h - hue))
        if d < best_d:
            best, best_d = c, d
    if best is not None and best_d < 0.06:
        h, _l, s = C.to_hls(best)
        return C.from_hls(h, light, max(s, sat * 0.8))
    return C.from_hls(hue, light, sat)


def palette_from_image(path: str, variant: str = "auto", name: str = "From wallpaper") -> Palette:
    px = _pixels(path)
    if not px:
        raise ValueError("Could not read any pixels from the image.")
    clusters = _kmeans(px)
    cols = [C.from_rgb(*c) for c, _n in clusters]
    avg_lum = sum(C.luminance(c) * n for c, (_x, n) in zip(cols, clusters)) / max(1, sum(n for _c, n in clusters))
    dark = (avg_lum < 0.35) if variant == "auto" else variant == "dark"
    by_sat = sorted(cols, key=lambda c: -(C.to_hls(c)[2] * (1 - abs(C.to_hls(c)[1] - 0.55))))
    accent = by_sat[0]
    accent2 = next((c for c in by_sat[1:] if C.distance(c, accent) > 120), by_sat[min(1, len(by_sat) - 1)])
    base_h, _l, base_s = C.to_hls(min(cols, key=C.luminance) if dark else max(cols, key=C.luminance))
    tint = min(base_s, 0.35)
    if dark:
        bg = C.from_hls(base_h, 0.075, tint)
        fg = C.from_hls(base_h, 0.90, min(tint, 0.15))
        light, sat = 0.68, 0.62
    else:
        bg = C.from_hls(base_h, 0.96, tint * 0.6)
        fg = C.from_hls(base_h, 0.22, min(tint, 0.2))
        light, sat = 0.42, 0.6
    accent = C.ensure_contrast(C.from_hls(C.to_hls(accent)[0], light, max(0.5, C.to_hls(accent)[2])), bg, 3.2)
    accent2 = C.ensure_contrast(C.from_hls(C.to_hls(accent2)[0], light, max(0.45, C.to_hls(accent2)[2])), bg, 3.0)
    hues = [0.0, 0.33, 0.14, 0.6, 0.83, 0.5]  # red green yellow blue magenta cyan
    base = [_hue_target(cols, h, light, sat) for h in hues]
    bright = [C.lighten(c, 0.08 if dark else -0.06) for c in base]
    black = C.shift(bg, 0.10, dark)
    white = C.mix(fg, bg, 0.15)
    ansi = [black, *base, white, C.shift(bg, 0.28, dark), *bright, fg]
    return Palette(
        name=name, variant="dark" if dark else "light", bg=bg, bg_alt=C.shift(bg, -0.025, dark),
        surface=C.shift(bg, 0.06, dark), border=C.shift(bg, 0.14, dark), fg=fg, muted=C.mix(fg, bg, 0.45),
        accent=accent, accent2=accent2, cursor=accent, selection=C.mix(accent, bg, 0.72), ansi=ansi,
    )

