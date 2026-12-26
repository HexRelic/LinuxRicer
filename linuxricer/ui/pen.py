"""Drawing: colours, a pen for Gtk.Snapshot, and boxes that lay themselves out.

Everything the window draws by itself (the bowl, the boxes, the desktop on the
monitor, one screen per app) is put together from the few nodes below: Box
(a row or a column, like a CSS flexbox), Text, Icon, Pic, Art and Live. A tree
is measured, placed and painted once; the result is a render node that GTK
can show again and again, at any size.

``Live`` marks a place for something that moves (a music visualiser, a clock,
typed text). It paints nothing; the widget draws it on top, many times a second.
"""

from __future__ import annotations

import math
from typing import Any, Callable, Iterable, Sequence, Union

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gsk", "4.0")
gi.require_version("Graphene", "1.0")
from gi.repository import Gdk, GLib, Graphene, Gsk, Gtk, Pango  # noqa: E402

from ..core import color as C  # noqa: E402

Colour = Union[str, tuple[str, float], Gdk.RGBA]
Radius = Union[float, Sequence[float]]

# ------------------------------------------------------------------ colours
_RGBA: dict[tuple[str, float], Gdk.RGBA] = {}


def rgba(c: Colour, alpha: float = 1.0) -> Gdk.RGBA:
    if isinstance(c, Gdk.RGBA):
        return c
    if isinstance(c, tuple):
        c, alpha = c[0], c[1] * alpha
    got = _RGBA.get((c, alpha))
    if got is None:
        if len(_RGBA) > 4000:
            _RGBA.clear()
        got = Gdk.RGBA()
        got.red, got.green, got.blue = C.to_rgbf(c)
        got.alpha = alpha
        _RGBA[(c, alpha)] = got
    return got


def on(c: str) -> str:
    """Text colour for a surface of this colour."""
    return "#ffffff" if C.contrast("#ffffff", c) >= 3.6 else C.mix(c, "#000000", 0.86)


def readable(c: str, bg: str, least: float) -> str:
    """The colour itself, or the closest shade of it that can be read on ``bg``."""
    to = "#000000" if C.luminance(bg) > 0.3 else "#ffffff"
    out = c
    for i in range(1, 21):
        if C.contrast(out, bg) >= least:
            break
        out = C.mix(c, to, i / 20)
    return out


# ---------------------------------------------------------------------- pen
def rect(x: float, y: float, w: float, h: float) -> Graphene.Rect:
    return Graphene.Rect().init(x, y, max(0.0, w), max(0.0, h))


def point(x: float, y: float) -> Graphene.Point:
    return Graphene.Point().init(x, y)


def rounded(x: float, y: float, w: float, h: float, r: Radius) -> Gsk.RoundedRect:
    rr = Gsk.RoundedRect()
    if isinstance(r, (int, float)):
        rr.init_from_rect(rect(x, y, w, h), max(0.0, min(r, w / 2, h / 2)))
    else:
        sizes = [Graphene.Size().init(v, v) for v in (max(0.0, min(q, w / 2, h / 2)) for q in r)]
        rr.init(rect(x, y, w, h), *sizes)
    return rr


def stops(colours: Iterable[tuple[float, Colour]]) -> list[Gsk.ColorStop]:
    out = []
    for at, c in colours:
        s = Gsk.ColorStop()
        s.offset, s.color = max(0.0, min(1.0, at)), rgba(c)
        out.append(s)
    return out


def polygon(points: Sequence[tuple[float, float]]) -> Gsk.Path:
    b = Gsk.PathBuilder.new()
    b.move_to(*points[0])
    for p in points[1:]:
        b.line_to(*p)
    b.close()
    return b.to_path()


class Pen:
    """Short words for what a Gtk.Snapshot can do."""

    def __init__(self, snapshot: Gtk.Snapshot) -> None:
        self.s = snapshot
        self.live: list[Live] = []
        self.hot: dict[str, tuple[float, float, float, float]] = {}

    def fill(self, x, y, w, h, c: Colour | None, r: Radius = 0) -> None:
        if c is None or w <= 0 or h <= 0:
            return
        if r:
            self.s.push_rounded_clip(rounded(x, y, w, h, r))
        self.s.append_color(rgba(c), rect(x, y, w, h))
        if r:
            self.s.pop()

    def line(self, x, y, w, h, width: float, c: Colour, r: Radius = 0) -> None:
        """A border inside this rectangle."""
        if width > 0 and w > 0 and h > 0:
            self.s.append_border(rounded(x, y, w, h, r), [width] * 4, [rgba(c)] * 4)

    def shade(self, x, y, w, h, colours, r: Radius = 0, down: bool = False) -> None:
        """A gradient, to the right or down."""
        if w <= 0 or h <= 0:
            return
        if r:
            self.s.push_rounded_clip(rounded(x, y, w, h, r))
        self.s.append_linear_gradient(rect(x, y, w, h), point(x, y), point(x, y + h) if down else point(x + w, y), stops(colours))
        if r:
            self.s.pop()

    def drop(self, x, y, w, h, r: Radius, c: Colour, dy: float, blur: float, spread: float = 0) -> None:
        self.s.append_outset_shadow(rounded(x, y, w, h, r), rgba(c), 0, dy, spread, blur)

    def soft(self, x, y, w, h, r: float, strength: float, dy: float, size: float) -> None:
        """A shadow made of a few see-through layers. A blurred one is ten times slower where there is no graphics card."""
        n = 5
        for i in range(n):
            d = size * (1 - i / (n - 1)) - size * 0.35
            self.fill(x - d, y - d + dy, w + 2 * d, h + 2 * d, ("#000000", strength / n), max(0.0, r + d))

    def text(self, layout: Pango.Layout, x: float, y: float, c: Colour) -> None:
        self.s.save()
        self.s.translate(point(x, y))
        self.s.append_layout(layout, rgba(c))
        self.s.restore()

    def icon(self, name: str, x: float, y: float, size: float, c: Colour) -> None:
        self.s.save()
        self.s.translate(point(x, y))
        symbolic(name).snapshot_symbolic(self.s, size, size, [rgba(c)] * 4)
        self.s.restore()

    def picture(self, pic: Gdk.Paintable | None, x, y, w, h, r: Radius = 0, fit: str = "zoom") -> None:
        """fit: zoom (fill), scaled (whole picture), centered, stretched, spanned."""
        if pic is None or w <= 0 or h <= 0:
            return
        self.s.push_rounded_clip(rounded(x, y, w, h, r))
        pw, ph = pic.get_intrinsic_width() or w, pic.get_intrinsic_height() or h
        if fit == "stretched":
            dw, dh = w, h
        else:
            k = max(w / pw, h / ph) if fit in ("zoom", "spanned") else min(w / pw, h / ph) * (0.55 if fit == "centered" else 1)
            dw, dh = pw * k, ph * k
        self.s.save()
        self.s.translate(point(x + (w - dw) / 2, y + (h - dh) / 2))
        pic.snapshot(self.s, dw, dh)
        self.s.restore()
        self.s.pop()

    def shape(self, path: Gsk.Path, c: Colour) -> None:
        self.s.append_fill(path, Gsk.FillRule.WINDING, rgba(c))

    def stroke(self, path: Gsk.Path, c: Colour, width: float, dash: Sequence[float] = (), offset: float = 0) -> None:
        st = Gsk.Stroke.new(width)
        st.set_line_cap(Gsk.LineCap.ROUND)
        st.set_line_join(Gsk.LineJoin.ROUND)
        if dash:
            st.set_dash(list(dash))
            st.set_dash_offset(offset)
        self.s.append_stroke(path, st, rgba(c))


_ICONS: dict[str, Gtk.IconPaintable] = {}


def symbolic(name: str) -> Gtk.IconPaintable:
    """One of LinuxRicer's own symbolic icons, by its short name."""
    name = name if name.startswith("lr-") else f"lr-{name}-symbolic"
    got = _ICONS.get(name)
    if got is None:
        theme = Gtk.IconTheme.get_for_display(Gdk.Display.get_default())
        got = _ICONS[name] = theme.lookup_icon(name, ["lr-generic-symbolic"], 32, 1, Gtk.TextDirection.NONE, 0)
    return got


# --------------------------------------------------------------------- text
_CTX: list[Pango.Context] = []
_LAYOUTS: dict[tuple, tuple[Pango.Layout, float, float]] = {}


def use_context(widget: Gtk.Widget) -> None:
    """Letters are measured exactly, not rounded to pixels: drawings are shown at many sizes."""
    ctx = widget.create_pango_context()
    ctx.set_round_glyph_positions(False)
    _CTX[:] = [ctx]
    _LAYOUTS.clear()


def forget_text() -> None:
    """Measure everything again: there are new fonts."""
    _LAYOUTS.clear()


def layout(text: str, family: str, px: float, weight: int = 400, italic: bool = False, strike: bool = False,
           under: bool = False, width: float = 0, lines: int = 1) -> tuple[Pango.Layout, float, float]:
    """(layout, width, height). With a width the text ends in … (or wraps, for more lines)."""
    key = (text, family, round(px, 2), weight, italic, strike, under, round(width), lines)
    got = _LAYOUTS.get(key)
    if got is None:
        if len(_LAYOUTS) > 6000:
            _LAYOUTS.clear()
        lay = Pango.Layout.new(_CTX[0])
        fd = Pango.FontDescription()
        fd.set_family(family)
        fd.set_absolute_size(px * Pango.SCALE)
        fd.set_weight(Pango.Weight(weight))
        if italic:
            fd.set_style(Pango.Style.ITALIC)
        lay.set_font_description(fd)
        if strike or under:
            attrs = Pango.AttrList()
            if strike:
                attrs.insert(Pango.attr_strikethrough_new(True))
            if under:
                attrs.insert(Pango.attr_underline_new(Pango.Underline.SINGLE))
            lay.set_attributes(attrs)
        if width:
            lay.set_width(int(width * Pango.SCALE))
            if lines > 1:
                lay.set_wrap(Pango.WrapMode.WORD_CHAR)
                lay.set_height(-lines)
            lay.set_ellipsize(Pango.EllipsizeMode.END)
        lay.set_text(text, -1)
        _ink, log = lay.get_extents()
        got = _LAYOUTS[key] = (lay, log.width / Pango.SCALE, log.height / Pango.SCALE)
    return got


# -------------------------------------------------------------------- nodes
class Node:
    """A piece of a drawing. ``w`` and ``h``: the size it would like. ``grow``: its share of room to spare."""
    w = h = grow = 0.0

    def place(self, x: float, y: float, w: float, h: float) -> None:
        self.x, self.y, self.pw, self.ph = x, y, w, h

    def paint(self, pen: Pen) -> None:
        raise NotImplementedError


class Gap(Node):
    def __init__(self, w: float = 0, h: float = 0, grow: float = 0) -> None:
        self.w, self.h, self.grow = w, h, grow

    def paint(self, pen: Pen) -> None:
        pass


class Text(Node):
    def __init__(self, text: str, c: Colour, px: float, family: str, weight: int = 400, italic: bool = False, lh: float = 1.5,
                 grow: float = 0, align: float = 0, strike: bool = False, under: bool = False) -> None:
        self.args = (str(text), family, px, weight, italic, strike, under)
        self.c, self.grow, self.align = c, grow, align
        self.lay, self.w, self.th = layout(*self.args)
        self.h = px * lh

    def paint(self, pen: Pen) -> None:
        lay, w, th = self.lay, self.w, self.th
        if w > self.pw + 0.75:
            lay, w, th = layout(*self.args, width=max(1.0, self.pw))
        pen.text(lay, self.x + max(0.0, self.pw - w) * self.align, self.y + (self.ph - th) / 2, self.c)


class Icon(Node):
    def __init__(self, name: str, c: Colour, size: float) -> None:
        self.name, self.c, self.w, self.h = name, c, size, size

    def paint(self, pen: Pen) -> None:
        pen.icon(self.name, self.x + (self.pw - self.w) / 2, self.y + (self.ph - self.h) / 2, self.w, self.c)


class Pic(Node):
    """A real picture: a themed icon, a wallpaper."""

    def __init__(self, pic: Gdk.Paintable | None, w: float, h: float, r: Radius = 0, fit: str = "scaled", grow: float = 0) -> None:
        self.pic, self.w, self.h, self.r, self.fit, self.grow = pic, w, h, r, fit, grow

    def paint(self, pen: Pen) -> None:
        pen.picture(self.pic, self.x, self.y, self.pw, self.ph, self.r, self.fit)


class Art(Node):
    """Drawn by a function: draw(pen, x, y, w, h)."""

    def __init__(self, w: float, h: float, draw: Callable[[Pen, float, float, float, float], None], grow: float = 0) -> None:
        self.w, self.h, self.draw, self.grow = w, h, draw, grow

    def paint(self, pen: Pen) -> None:
        self.draw(pen, self.x, self.y, self.pw, self.ph)


class Live(Node):
    """Room for something that moves. ``kind`` and ``args`` tell ui/live.py what to draw there."""

    def __init__(self, kind: str, w: float = 0, h: float = 0, grow: float = 0, **args: Any) -> None:
        self.kind, self.w, self.h, self.grow, self.args = kind, w, h, grow, args

    def paint(self, pen: Pen) -> None:
        pen.live.append(self)


class Box(Node):
    """A row (or, with ``col``, a column) of nodes, on a surface.

    pad     one number, (vertical, horizontal) or (top, right, bottom, left)
    align   across the direction: stretch, center, start, end; just: along it: start, center, end, between, around
    bg      a colour, or [(0..1, colour), ...] for a gradient (``down`` turns it)
    line    (width, colour) all around; edges: {"left": (width, colour), ...}
    cut     points(w, h) of a shape the surface is cut to, such as an arrow
    over    [(node, dx, dy)] on top, at their own size, from the top left corner
    tag     the place is noted in pen.hot under this name
    """

    def __init__(self, *kids: Node | None, col: bool = False, w: float | None = None, h: float | None = None, pad: Any = 0,
                 gap: float = 0, grow: float = 0, align: str | None = None, just: str = "start", bg: Any = None, down: bool = False,
                 line: tuple[float, Colour] | None = None, edges: dict[str, tuple[float, Colour]] | None = None, r: Radius = 0,
                 clip: bool = False, shadow: Callable[[Pen, "Box"], None] | None = None, cut: Callable | None = None, turn: float = 0,
                 skew: float = 0, over: Sequence[tuple[Node, float, float]] = (), rev: bool = False, tag: str | None = None) -> None:
        self.kids = [k for k in kids if k is not None]
        self.col, self.gap, self.grow, self.just = col, gap, grow, just
        self.align = align or ("stretch" if col else "center")
        self.bg, self.down, self.line, self.edges, self.r = bg, down, line, edges or {}, r
        self.clip, self.shadow, self.cut, self.turn, self.skew, self.over = clip, shadow, cut, turn, skew, over
        self.rev, self.tag = rev, tag
        p = (pad,) * 4 if isinstance(pad, (int, float)) else (pad[0], pad[1], pad[0], pad[1]) if len(pad) == 2 else pad
        lw = line[0] if line else 0
        self.pad = tuple(v + lw + (edges or {}).get(side, (0,))[0] for v, side in zip(p, ("top", "right", "bottom", "left")))
        along = [k.h if col else k.w for k in self.kids]
        across = [k.w if col else k.h for k in self.kids]
        main, cross = sum(along) + gap * max(0, len(along) - 1), max(across, default=0)
        nw, nh = (cross, main) if col else (main, cross)
        self.w = nw + self.pad[1] + self.pad[3] if w is None else w
        self.h = nh + self.pad[0] + self.pad[2] if h is None else h

    def place(self, x: float, y: float, w: float, h: float) -> None:
        super().place(x, y, w, h)
        t, r, b, left = self.pad
        ix, iy, iw, ih = x + left, y + t, max(0.0, w - left - r), max(0.0, h - t - b)
        room, side = (ih, iw) if self.col else (iw, ih)
        n = len(self.kids)
        grow = sum(k.grow for k in self.kids)
        fixed = sum((k.h if self.col else k.w) for k in self.kids if not k.grow)
        free = room - fixed - self.gap * max(0, n - 1)
        pos, step = 0.0, self.gap
        if not grow and free > 0 and self.just != "start":
            if self.just == "center":
                pos = free / 2
            elif self.just == "end":
                pos = free
            elif self.just == "between" and n > 1:
                step += free / (n - 1)
            elif self.just == "around":
                pos = free / n / 2
                step += free / n
        for k in self.kids:
            size = max(0.0, free) * k.grow / grow if k.grow else (k.h if self.col else k.w)
            if not k.grow and not self.col:
                size = min(size, max(0.0, room - pos))
            own = k.w if self.col else k.h
            cross = side if self.align == "stretch" else min(own, side) if self.clip else own
            off = 0.0 if self.align in ("stretch", "start") else (side - cross) * (0.5 if self.align == "center" else 1)
            if self.col:
                k.place(ix + off, iy + pos, cross, size)
            else:
                k.place(ix + pos, iy + off, size, cross)
            pos += size + step
        for k, dx, dy in self.over:
            k.place(x + dx if dx >= 0 else x + w + dx - k.w, y + dy, k.w, k.h)

    def paint(self, pen: Pen) -> None:
        x, y, w, h, s = self.x, self.y, self.pw, self.ph, pen.s
        if self.tag:
            pen.hot.setdefault(self.tag, (x, y, w, h))
        moved = self.turn or self.skew
        if moved:
            s.save()
            s.translate(point(x + w / 2, y + h / 2))
            if self.turn:
                s.rotate(self.turn)
            if self.skew:
                m = Graphene.Matrix()
                m.init_skew(math.radians(self.skew), 0)
                s.transform_matrix(m)
            s.translate(point(-x - w / 2, -y - h / 2))
        if self.shadow:
            self.shadow(pen, self)
        if self.cut:
            s.push_fill(polygon([(x + px, y + py) for px, py in self.cut(w, h)]), Gsk.FillRule.WINDING)
        if isinstance(self.bg, list):
            pen.shade(x, y, w, h, self.bg, self.r, self.down)
        else:
            pen.fill(x, y, w, h, self.bg, self.r)
        for side, (ew, ec) in self.edges.items():
            if side in ("left", "right"):
                pen.fill(x if side == "left" else x + w - ew, y, ew, h, ec)
            else:
                pen.fill(x, y if side == "top" else y + h - ew, w, ew, ec)
        if self.clip:
            s.push_rounded_clip(rounded(x, y, w, h, self.r))
        for k in reversed(self.kids) if self.rev else self.kids:
            if k.pw > 0:
                k.paint(pen)
        if self.clip:
            s.pop()
        if self.cut:
            s.pop()
        if self.line:
            pen.line(x, y, w, h, self.line[0], self.line[1], self.r)
        for k, _dx, _dy in self.over:
            k.paint(pen)
        if moved:
            s.restore()


def row(*kids, **kw) -> Box:
    return Box(*kids, **kw)


def col(*kids, **kw) -> Box:
    return Box(*kids, col=True, **kw)


class Drawing:
    """A tree, laid out at one size and painted once: a node, the live places and the hot spots in it."""

    def __init__(self, root: Node, w: float, h: float | None = None) -> None:
        self.w, self.h = w, root.h if h is None else h
        root.place(0, 0, self.w, self.h)
        snap = Gtk.Snapshot()
        pen = Pen(snap)
        root.paint(pen)
        self.node = snap.to_node()
        self.live, self.hot = pen.live, pen.hot


class Flat:
    """A finished picture of something that stands still under something that moves.

    Drawing it again costs next to nothing, however much is in it. While it is
    still changing (a slider, an animation) it is drawn the usual way; the
    picture is made once it has been the same for ``wait`` milliseconds.

    Without a graphics card a large picture is kept in strips. GTK then paints
    only the strips that something moved over, not all of it every time.
    """
    STRIP = 64

    def __init__(self, widget: Gtk.Widget, wait: int = 250) -> None:
        self.widget, self.wait = widget, wait
        self._key: Any = None
        self._node: Gsk.RenderNode | None = None
        self._strips: list[tuple[Gdk.Texture, float, float, float]] = []  # texture, x, width, height
        self._id = 0

    def ready(self, key: Any, w: float, h: float, paint: Callable[[Pen], None]) -> None:
        """Gets the picture made, without showing it yet."""
        native = self.widget.get_native()
        scale = native.get_surface().get_scale_factor() if native and native.get_surface() else 1
        key = (key, w, h, scale)
        if key != self._key:
            snap = Gtk.Snapshot()
            paint(Pen(snap))
            self._key, self._node, self._strips = key, snap.to_node(), []
            if self._id:
                GLib.source_remove(self._id)
            self._id = GLib.timeout_add(self.wait, self._make, key, w, h, scale)

    def draw(self, snapshot: Gtk.Snapshot, key: Any, w: float, h: float, paint: Callable[[Pen], None]) -> None:
        """``key``: says everything the picture depends on. ``paint`` draws at 0, 0."""
        self.ready(key, w, h, paint)
        for tex, x, tw, th in self._strips:
            snapshot.append_texture(tex, rect(x, 0, tw, th))
        if not self._strips and self._node is not None:
            snapshot.append_node(self._node)

    def beside(self, other: "Flat", snapshot: Gtk.Snapshot, cut: float, w: float, h: float) -> None:
        """Left of ``cut`` this picture, right of it another one of the same size. Both have to be ready.

        GTK compares what it painted last with what it gets now, one by one. So every strip has a place of
        its own here, whichever picture it shows, and only the strip with the line in it is painted again."""
        if len(self._strips) != len(other._strips) or not self._strips:
            for flat, a, b in ((self, 0, cut), (other, cut, w)):
                if b > a and flat._node is not None:
                    snapshot.push_clip(rect(a, 0, b - a, h))
                    for tex, x, tw, th in flat._strips:
                        snapshot.append_texture(tex, rect(x, 0, tw, th))
                    if not flat._strips:
                        snapshot.append_node(flat._node)
                    snapshot.pop()
            return
        for (tex, x, tw, th), (tex2, *_) in zip(self._strips, other._strips):
            snapshot.save()
            snapshot.translate(point(x, 0))
            at = cut - x
            for t, a, b in ((tex, 0, min(tw, at)), (tex2, max(0, at), tw)):
                if b > a:
                    snapshot.push_clip(rect(a, 0, b - a, th))
                    snapshot.append_texture(t, rect(0, 0, tw, th))
                    snapshot.pop()
            snapshot.restore()

    def _make(self, key, w, h, scale) -> bool:
        self._id = 0
        native = self.widget.get_native()
        if key == self._key and self._node is not None and native is not None and native.get_renderer() is not None and self.widget.get_mapped():
            snap = Gtk.Snapshot()
            snap.scale(scale, scale)
            snap.append_node(self._node)
            tex = native.get_renderer().render_texture(snap.to_node(), rect(0, 0, math.ceil(w * scale), math.ceil(h * scale)))
            split = isinstance(native.get_renderer(), Gsk.CairoRenderer) and w > 3 * self.STRIP
            self._strips = [(t, x / scale, t.get_width() / scale, t.get_height() / scale) for t, x in (_strips(tex, self.STRIP * scale) if split else [(tex, 0)])]
            self.widget.queue_draw()
        return False


def _strips(tex: Gdk.Texture, step: int) -> list[tuple[Gdk.Texture, int]]:
    """The picture in upright strips. Each reaches one pixel into the next, so that no seam shows at odd sizes."""
    load = Gdk.TextureDownloader.new(tex)
    load.set_format(Gdk.MemoryFormat.B8G8R8A8_PREMULTIPLIED)
    data, stride = load.download_bytes()
    w, h, out = tex.get_width(), tex.get_height(), []
    for x in range(0, w, step):
        wide = min(step + 1, w - x)
        part = GLib.Bytes.new_from_bytes(data, x * 4, stride * (h - 1) + wide * 4)
        out.append((Gdk.MemoryTexture.new(wide, h, Gdk.MemoryFormat.B8G8R8A8_PREMULTIPLIED, part, stride), x))
    return out
