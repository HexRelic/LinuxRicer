"""Wallpapers as textures, made away from the window: painted ones by wallgen, pictures read and scaled."""

from __future__ import annotations

import itertools
import json
import queue
import threading
from collections import OrderedDict
from pathlib import Path
from typing import Any, Callable

import cairo
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gdk, GdkPixbuf, GLib  # noqa: E402

from ..core import paths, wallgen  # noqa: E402
from ..core.log import log  # noqa: E402
from ..core.palette import Palette  # noqa: E402

BIG, MIDDLE, SMALL = (1280, 800), (640, 400), (232, 145)
KEEP = {BIG: 6, MIDDLE: 12, SMALL: 260}


def source(rice: dict[str, Any]) -> tuple[str, ...] | None:
    """What a rice's wallpaper is made from: the same source always gives the same picture."""
    path, style = rice.get("wallpaper") or "", rice.get("wallpaper_style") or ""
    if style and (not path or Path(path).parent == paths.WALLPAPER_DIR):
        p = rice["palette"]
        seed = (rice.get("modules") or {}).get("wallpaper", {}).get("seed", 0)
        return "paint", style, str(seed), json.dumps(p, sort_keys=True)
    return ("file", path) if path else None


def of_style(rice: dict[str, Any], style: str) -> tuple[str, ...]:
    """The rice's wallpaper in another painted style."""
    seed = (rice.get("modules") or {}).get("wallpaper", {}).get("seed", 0)
    return "paint", style, str(seed), json.dumps(rice["palette"], sort_keys=True)


def _make(src: tuple[str, ...], size: tuple[int, int]) -> Gdk.Texture:
    w, h = size
    if src[0] == "paint":
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        wallgen.draw(cairo.Context(surf), src[1], Palette.from_dict(json.loads(src[3])), w, h, int(src[2]), grain=size == BIG)
        surf.flush()
        return Gdk.MemoryTexture.new(w, h, Gdk.MemoryFormat.B8G8R8A8_PREMULTIPLIED, GLib.Bytes.new(bytes(surf.get_data())), surf.get_stride())
    _fmt, pw, ph = GdkPixbuf.Pixbuf.get_file_info(src[1])
    k = max(w / max(1, pw), h / max(1, ph)) if pw else 1
    pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(src[1], max(1, min(4096, round(pw * k)) if pw else w), -1, True)
    kind = Gdk.MemoryFormat.R8G8B8A8 if pb.get_has_alpha() else Gdk.MemoryFormat.R8G8B8
    return Gdk.MemoryTexture.new(pb.get_width(), pb.get_height(), kind, pb.read_pixel_bytes(), pb.get_rowstride())


class Walls:
    def __init__(self) -> None:
        self._have: dict[tuple[int, int], OrderedDict[tuple, Gdk.Texture | None]] = {s: OrderedDict() for s in KEEP}
        self._waiting: dict[tuple, list[Callable[[Gdk.Texture | None], None]]] = {}
        self._jobs: queue.PriorityQueue = queue.PriorityQueue()
        self._n = itertools.count()
        self._thread: threading.Thread | None = None

    def get(self, src: tuple[str, ...] | None, size: tuple[int, int], done: Callable[[Gdk.Texture | None], None], later: bool = False) -> Gdk.Texture | None:
        """The texture if it is ready. If not, ``done`` is called with it as soon as it is (None: it can't be read).
        ``later``: after everything else, for long lists of pictures."""
        if src is None:
            return None
        have = self._have[size]
        if (src, size) not in self._waiting and src in have:
            have.move_to_end(src)
            return have[src]
        first = (src, size) not in self._waiting
        self._waiting.setdefault((src, size), []).append(done)
        if first:
            # small ones in the order they were asked for, after what the monitor is waiting for
            self._jobs.put((3 if later else 0 if size == MIDDLE else 1 if size == BIG else 2, next(self._n), src, size))
            if self._thread is None:
                self._thread = threading.Thread(target=self._work, daemon=True, name="walls")
                self._thread.start()
        return None

    def ready(self, src: tuple[str, ...] | None, *sizes: tuple[int, int]) -> Gdk.Texture | None:
        """The best of these sizes that is there already."""
        return next((self._have[s][src] for s in sizes if src in self._have[s]), None)

    def _work(self) -> None:
        while True:
            _rank, _n, src, size = self._jobs.get()
            try:
                tex = _make(src, size)
            except Exception as e:  # noqa: BLE001 - a picture that can't be read must not end the thread
                log.info("no picture from %s: %s", src[1], e)
                tex = None
            GLib.idle_add(self._finish, src, size, tex)

    def _finish(self, src, size, tex) -> bool:
        have = self._have[size]
        have[src] = tex
        while len(have) > KEEP[size]:
            have.popitem(last=False)
        for done in self._waiting.pop((src, size), []):
            done(tex)
        return False


def screen_size() -> tuple[int, int]:
    """The largest screen in real pixels: painted wallpapers are made for it."""
    best = (1920, 1080)
    mons = Gdk.Display.get_default().get_monitors()
    sizes = [(g.width * m.get_scale_factor(), g.height * m.get_scale_factor()) for m in (mons.get_item(i) for i in range(mons.get_n_items()))
             if (g := m.get_geometry()).width > 0]
    if sizes:
        best = max(sizes, key=lambda s: s[0] * s[1])
        if best[0] * best[1] < 1280 * 720:  # a virtual or very small screen
            best = (1920, 1080)
    return min(best[0], 7680), min(best[1], 4320)


def glow(tex: Gdk.Texture) -> Gdk.Texture:
    """The light a wallpaper throws on the wall behind the monitor: very soft, stronger in the middle."""
    raw = Gdk.TextureDownloader.new(tex)
    raw.set_format(Gdk.MemoryFormat.B8G8R8A8_PREMULTIPLIED)
    data, stride = raw.download_bytes()
    src = cairo.ImageSurface.create_for_data(bytearray(data.get_data()), cairo.FORMAT_ARGB32, tex.get_width(), tex.get_height(), stride)

    def scaled(img: cairo.ImageSurface, w: int, h: int) -> cairo.ImageSurface:
        out = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        cr = cairo.Context(out)
        cr.scale(w / img.get_width(), h / img.get_height())
        cr.set_source_surface(img, 0, 0)
        cr.get_source().set_filter(cairo.FILTER_BEST)
        cr.get_source().set_extend(cairo.EXTEND_PAD)
        cr.paint()
        return out
    w, h = 256, 160
    soft = scaled(src, 8, 5)
    for step in ((16, 10), (32, 20), (64, 40), (128, 80), (w, h)):  # each step smooths the edges the last one left
        soft = scaled(soft, *step)
    out = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    cr = cairo.Context(out)
    fade = cairo.RadialGradient(0, 0, 0, 0, 0, 1)
    for at, a in ((0, 1), (0.45, 0.8), (0.75, 0.32), (1, 0)):
        fade.add_color_stop_rgba(at, 0, 0, 0, a)
    m = cairo.Matrix(xx=2 / w, yy=2 / h, x0=-1, y0=-1)
    fade.set_matrix(m)
    cr.set_source_surface(soft, 0, 0)
    cr.mask(fade)
    out.flush()
    return Gdk.MemoryTexture.new(w, h, Gdk.MemoryFormat.B8G8R8A8_PREMULTIPLIED, GLib.Bytes.new(bytes(out.get_data())), out.get_stride())
