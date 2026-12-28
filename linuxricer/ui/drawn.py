"""The drawn looks on the monitor and in the app screens: the pieces of a desktop (scene.Kit), dressed.

``DrawnKit`` knows no look by name. It shows the pictures and reads the
declarations that the looks make for real programs (ui/face.py), so a new look
is here as soon as it exists. The first five have a frame that is a rule and
not a picture, and ``HandKit`` draws those.
"""

from __future__ import annotations

import datetime as dt
import math
from functools import lru_cache
from typing import Any, NamedTuple

from gi.repository import Gdk, GLib, Gsk

from ..core import color as C
from ..core.palette import Palette
from ..modules.drawn import LOOKS, icons, keys, lines, parts, plates, symbols, tones
from ..modules.drawn.look import Cut, Nine, Strip
from . import appicons, face
from .pen import Art, Box, Gap, Live, Node, Pen, Pic, col, point, polygon, rect, rounded, row
from .scene import Kit

TAU = math.tau
HAND = ("fumetti", "cartoon", "anime", "shadow", "fireworks")


def _edge(shape: str, c: str, behind: str, begins: bool, wide: float, high: float) -> Art:
    """One of lines.EDGES: how a piece of a bar begins or ends."""
    def draw(pen: Pen, x: float, y: float, w: float, h: float) -> None:
        pen.fill(x, y, w + 0.5, h, behind)
        if shape == "round":
            pen.fill(x, y, w + 0.5, h, c, (w, 0, 0, w) if begins else (0, w, w, 0))
        elif shape == "point":
            pen.shape(polygon([(x + w, y), (x + w, y + h), (x, y + h / 2)] if begins else [(x, y), (x, y + h), (x + w, y + h / 2)]), c)
        elif shape == "back":
            pen.shape(polygon([(x, y), (x + w, y + h), (x, y + h)]), c)
        elif shape == "pixel":  # it falls apart
            for i in range(6):
                for far in range(3):
                    if (i * 7 + far * 5) % 3 >= far:
                        at = w - (far + 1) * w / 3 if begins else far * w / 3
                        pen.fill(x + at, y + i * h / 6, w / 3 + 0.3, h / 6 + 0.3, c)
        else:
            pen.shape(polygon([(x, y), (x + w, y), (x, y + h)]), c)
        pen.fill(x + w - 0.6 if begins and shape not in lines.JOINED else x - 0.6, y, 1.2, h, c)  # no seam where it meets the words
    return Art(wide, high, draw)


# ------------------------------------------------------------------- pictures
def _key(p: Palette) -> tuple[str, ...]:
    return (p.bg, p.bg_alt, p.surface, p.border, p.fg, p.muted, p.accent, p.accent2, p.cursor, p.selection, *p.ansi, p.variant)


def _palette(colours: tuple[str, ...]) -> Palette:
    return Palette.from_dict({**dict(zip(("bg", "bg_alt", "surface", "border", "fg", "muted", "accent", "accent2", "cursor", "selection"), colours)),
                              "ansi": list(colours[10:26]), "variant": colours[26], "name": "x"})


def _load(data: bytes | None) -> Gdk.Texture | None:
    try:
        return Gdk.Texture.new_from_bytes(GLib.Bytes.new(data)) if data else None
    except GLib.Error:
        return None  # no SVG here: the plain folder of every other rice


@lru_cache(maxsize=160)
def _texture(look: str, what: str, colours: tuple[str, ...]) -> Gdk.Texture | None:
    svg = icons.svg(look, what, icons.tint(look, _palette(colours))).replace('width="96" height="96"', 'width="128" height="128"', 1)
    return _load(svg.encode())


def icon(look: str, what: str, p: Palette) -> Gdk.Texture | None:
    return _texture(look, what, _key(p))


@lru_cache(maxsize=64)
def _emblem(look: str, what: str, colours: tuple[str, ...]) -> Gdk.Texture | None:
    return _load(icons.emblem(look, what, _palette(colours)))


def emblem(look: str, what: str, p: Palette) -> Gdk.Texture | None:
    """The picture on the menu button of a panel (menu) and on Show Desktop (show)."""
    return _emblem(look, what, _key(p))


class Pictures(NamedTuple):
    """What a look paints for real programs, ready to be shown."""
    window: Nine | None
    frame: Gdk.Texture | None
    strip: Strip | None
    hung: tuple[Gdk.Texture | None, Gdk.Texture | None]  # the strip over the page, and over the side
    buttons: dict[str, Gdk.Texture | None]
    plates: dict[str, tuple[Gdk.Texture | None, Cut]]
    tools: tuple[tuple[Gdk.Texture | None, Gdk.Texture | None], ...]  # buttons of a title bar, and the symbols on them


@lru_cache(maxsize=24)
def _pictures(look: str, colours: tuple[str, ...]) -> Pictures:
    p, k = _palette(colours), LOOKS[look]
    t = tones(look, p.roles(), p.dark)
    window, strip = k.window(t), k.strip(t)
    side = k.strip({**t, "bg": t["bg_alt"]})
    svg = {name: data.replace(b'width="120" height="120"', b'width="240" height="240"', 1)
           for name, data in plates.files(look, p.roles(), p.dark, t[k.shape["paper"]], t[k.shape["bar"]]).items()}
    return Pictures(window, _load(window.png if window else None), strip, (_load(strip.png if strip else None), _load(side.png if side else None)),
                    {name: _load(k.control(t, name)) for name in ("close", "min", "max")},
                    {"menu": (_load(svg["plate.svg"]), k.cuts[0]), "bar": (_load(svg["bar.svg"]), k.cuts[1])}, _tools(look, p, t))


def _tools(look: str, p: Palette, t: dict[str, str]) -> tuple[tuple[Gdk.Texture | None, Gdk.Texture | None], ...]:
    said = parts(look, p.roles(), p.dark)
    key = _load(keys.draw(LOOKS[look].key, t, *keys.faces(LOOKS[look].key, said, t)[""]))
    ink = face.read(said["button"]).fg or p.fg
    return tuple((key, _load(symbols.svg(look, what).replace("#222222", ink).replace('width="16" height="16"', 'width="48" height="48"', 1).encode())) for what in ("search", "menu"))


def stretch(pen: Pen, pic: Gdk.Texture, x: float, y: float, w: float, h: float, cut: tuple[float, ...], wide: tuple[float, ...], sides: str = "stretch") -> None:
    """A picture with a border, as border-image does it. ``cut``: in the picture, ``wide``: here; both top, right, bottom, left."""
    pw, ph = pic.get_width(), pic.get_height()
    small = min(1.0, w / max(0.1, wide[1] + wide[3]), h / max(0.1, wide[0] + wide[2]))
    wide = tuple(v * small for v in wide)
    sx, sy = (0.0, cut[3], pw - cut[1], float(pw)), (0.0, cut[0], ph - cut[2], float(ph))
    dx, dy = (x, x + wide[3], x + w - wide[1], x + w), (y, y + wide[0], y + h - wide[2], y + h)
    for i in range(3):
        for j in range(3):
            a, b, iw, ih = sx[i], sy[j], sx[i + 1] - sx[i], sy[j + 1] - sy[j]
            u, v, ow, oh = dx[i], dy[j], dx[i + 1] - dx[i], dy[j + 1] - dy[j]
            if min(iw, ih) <= 0 or min(ow, oh) <= 0.01:
                continue
            nx = max(1, round(ow / (iw * wide[0] / cut[0]))) if sides == "round" and i == 1 and j != 1 and cut[0] else 1
            ny = max(1, round(oh / (ih * wide[3] / cut[3]))) if sides == "round" and j == 1 and i != 1 and cut[3] else 1
            tw, th = ow / nx, oh / ny
            pen.s.push_clip(rect(u, v, ow, oh))
            if nx * ny > 1:
                pen.s.push_repeat(rect(u, v, ow, oh), rect(u, v, tw, th))
            pen.s.push_clip(rect(u, v, tw, th))
            pen.s.append_texture(pic, rect(u - a * tw / iw, v - b * th / ih, pw * tw / iw, ph * th / ih))
            pen.s.pop()
            if nx * ny > 1:
                pen.s.pop()
            pen.s.pop()


@lru_cache(maxsize=24)
def _said(look: str, colours: tuple[str, ...]) -> dict[str, str]:
    p = _palette(colours)
    return parts(look, p.roles(), p.dark, pictures=False)


class Roomy(Box):
    """A row that ends with the first of ``ends`` it has room for, so that a narrow bar leaves pieces out instead of cutting one in two."""

    def __init__(self, ends: list[Node], *kids: Node, **kw) -> None:
        super().__init__(*kids, ends[0], **kw)
        self.ends = ends

    def place(self, x: float, y: float, w: float, h: float) -> None:
        room = w - self.pad[1] - self.pad[3] - sum(k.w for k in self.kids[:-1])
        self.kids[-1] = next((k for k in self.ends if k.w <= room), self.ends[-1])
        super().place(x, y, w, h)


class DrawnKit(Kit):
    """Any look, from what it makes for real programs."""

    PART = {"hot": "row_on", "button": "button", "main": "main", "entry": "entry", "on": "switch_on", "off": "switch", "knob": "knob"}

    def __init__(self, skin, em: float, u: float) -> None:
        super().__init__(skin, em, u)
        self.look = skin.flavor
        self.kind, shape = LOOKS[self.look], LOOKS[self.look].shape
        self.tone = tones(self.look, skin.p.roles(), skin.dark)
        self.line, self.paper = self.tone[shape["line"]], self.tone[shape["paper"]]
        self.hot, self.on_hot = self.tone[shape["hot"]], self.tone[shape["on_hot"]]
        self.q = 0.062 * em  # a pixel of a real program, next to letters of this size

    # -------------------------------------------------------------- dressing
    @property
    def pics(self) -> Pictures:
        return _pictures(self.look, _key(self.k.p))

    def part(self, name: str) -> face.Face:
        """What the style sheets say about a part of a window."""
        return face.read(_said(self.look, _key(self.k.p)).get(name, ""))

    def dress(self, b: Box, part: str) -> Box:
        if part in ("menu", "bar"):
            return self.plate(b, part)
        if part in ("tile", "tile_on"):  # in the shell's quick settings
            s, t = self.kind.shape, self.tone
            b.bg, b.line = t[s.get("on", s["hot"])] if part == "tile_on" else self.paper, (max(0.7, s.get("thin", min(2, s["wide"])) * self.q), self.line)
            b.r = tuple(x * self.q for x in face.corners(s["small"]))
            return b
        if part == "main":  # a button first, then what makes it the main one
            self.part("button").put(b, self.q)
        round_ = b.r
        self.part(self.PART[part]).put(b, self.q)
        if part in ("on", "off", "knob") and self.part(self.PART[part]).r is None:
            b.r = self._pill(round_)
        elif part == "main" and self.part("main").r is None:
            b.r = round_
        return b

    def _pill(self, r: Any) -> Any:
        """A switch that is on has the corners of one that is off."""
        off = self.part("switch").r
        return tuple(x * self.q for x in off) if off else r

    def text_on(self, part: str) -> Any:
        s = self.kind.shape
        if part == "tile_on":
            return self.tone[s.get("on_on", s["on_hot"])]
        return self.part(self.PART[part]).fg or self.part("button").fg or "fg" if part in self.PART else "fg"

    def plate(self, b: Box, part: str) -> Box:
        """Menus and bars stand on the same plates as in the shell."""
        pic, cut = self.pics.plates[part]
        if pic is None:
            self.part("menu").put(b, self.q)
            return b
        b.bg = b.line = None
        if part == "menu":  # its ornaments need room
            room = tuple(max(have, v * self.q) for have, v in zip(b.pad, cut.pad))
            b.w, b.h, b.pad = b.w + room[1] + room[3] - b.pad[1] - b.pad[3], b.h + room[0] + room[2] - b.pad[0] - b.pad[2], room
        b.shadow = lambda pen, box: stretch(pen, pic, box.x, box.y, box.pw, box.ph, tuple(2 * v for v in cut.slices), tuple(v * self.q for v in cut.slices))
        return b

    # --------------------------------------------------------------- windows
    def win(self, *kids: Node, line: Any = None, bg: Any = None, title: Node | None = None, grow: float = 0, tag: str | None = None,
            w: float | None = None, r: float | None = None, op: float | None = None) -> Box:
        body, got, q, inset = self.c(bg or "bg"), self.pics, self.q, self.kind.inset

        def around(pen: Pen, b: Box) -> None:
            top, right, bottom, left = (v * q for v in inset)
            x, y, pw, ph = b.x - left, b.y - top, b.pw + left + right, b.ph + top + bottom
            if self.k.shadows:
                pen.soft(x + q * 4, y + q * 4, pw - q * 8, ph - q * 8, q * 6, 0.36, self.e(0.5), self.e(0.8))
            stretch(pen, got.frame, x, y, pw, ph, got.window.slices, tuple(v * q for v in got.window.wide), got.window.sides)
        bare = got.window is None or got.frame is None
        return col(title, *kids, bg=(body, self.k.op if op is None else op) if isinstance(body, str) else body, clip=True, grow=grow, tag=tag, w=w,
                   line=(max(0.8, 2 * q), self.line) if bare else None, shadow=None if bare else around)

    def dots(self) -> Box:
        names = ("close", "min", "max")[:1] if self.k.buttons == 1 else ("min", "max", "close")
        size, got = self.kind.knob * self.q, self.pics.buttons
        if got["close"] is None:
            return super().dots()
        return row(*(Pic(got[x], size, size) for x in names), gap=self.e(0.45))

    def tools(self) -> list[Node]:
        """The first buttons of a title bar, in the shape this look gives them."""
        size, (dx, dy) = keys.SIZE * self.q, self.kind.key.nudge

        def one(key: Gdk.Texture | None, sign: Gdk.Texture | None) -> Art:
            def draw(pen: Pen, x: float, y: float, w: float, h: float) -> None:
                pen.s.append_texture(key, rect(x, y, size, size))
                pen.s.append_texture(sign, rect(x + (10 + dx) * self.q, y + (10 + dy) * self.q, 16 * self.q, 16 * self.q))
            return Art(size, size, draw)
        return [one(k, s) for k, s in self.pics.tools if k and s]

    def title(self, text: str, side: float = 0) -> Box:
        """``side``: how much of it is over a side bar, which has another colour under what hangs down. A window with a side
        bar shows the buttons of its title bar too."""
        look, got = self.kind, self.pics
        words = self.t(text, self.tone["fg"], min(1.5, look.title_size * 1.05), "title", weight=600, grow=1, align=0.5)
        tools = self.tools() if side else []
        kids = [self.dots(), words, *tools] if self.k.buttons_left else [*tools, words, self.dots()]
        head = row(*kids, h=self.e(2.7), pad=self.e(0, 1), gap=self.e(0.15), bg=self.tone[look.head or look.shape["bar"]])
        if got.strip is None:
            return head
        w, h = got.strip.w * self.q, got.strip.h * self.q

        def hang(pic: Gdk.Texture | None, wide: float, grow: float) -> Art:
            def draw(pen: Pen, x: float, y: float, aw: float, ah: float) -> None:
                pen.s.push_repeat(rect(x, y, aw, ah), rect(x, y, w, h))
                pen.s.append_texture(pic, rect(x, y, w, h))
                pen.s.pop()
            return Art(wide, h, draw, grow=grow)
        page, over = got.hung
        return col(head, row(hang(over, side, 0) if side else None, hang(page, 0, 1), h=h, align="stretch"), align="stretch")

    def files(self, title: str = "Home", side: tuple[str, ...] = ("Home", "Rices", "Bin"), grow: float = 0, tag: str | None = None,
              own: dict[str, str] | None = None, wide: float = 11) -> Box:
        if self.k.gtk() and own is None:
            return super().files(title, side, grow, tag, own, wide)
        rows = []
        for i, s in enumerate(side):
            r = row(self.t(s, self.text_on("hot") if not i else self.part("side").fg or "fg", 1.1, "ui", weight=700 if not i else 500), pad=self.e(0.3, 0.8))
            rows.append(r if i else self.dress(r, "hot"))
        left = col(*rows, pad=self.e(0.8), gap=self.e(0.25), w=self.e(wide))
        self.part("side").put(left, self.q)
        body = row(left, self.folders(3), align="stretch", grow=1, bg=self.c("bg"))
        return self.win(body, title=self.title(title, self.e(wide)), grow=grow, tag=tag)

    # -------------------------------------------------------- terminal things
    def _bits(self, look: str, bits: list[lines.Bit], size: float, **fill: str) -> list[Node]:
        """A piece of a prompt, in the look that was asked for: the choices of an app show all of them."""
        out, px = [], self.em * size * self.k.size["mono"]

        def paint(name: str) -> str:
            return lines.colour(name, look, self.k.p.roles(), self.k.dark)
        for b in bits:
            text = b.text
            for k in lines.KEYS:
                text = text.replace("{" + k + "}", fill.get(k, ""))
            if text in ("\ue0b6", "\ue0b4"):  # the round ends of a pill
                continue
            pill = look == "cartoon" and b.bg
            out.append(row(self.t(text, paint(b.fg), size, bold=b.bold), bg=paint(b.bg) if b.bg else None, r=99 if pill else 0, pad=(0, px * 0.6) if pill else 0))
        return out

    def prompt(self, preset: str, cmd: str = "", size: float = 1, mid: str = "", live: bool = False, caret: bool = True) -> Node:
        if preset not in LOOKS:
            return super().prompt(preset, cmd, size, mid, live, caret)
        p = lines.prompt(preset)
        after: list[Node] = [Gap(self.e(0.6 * size))]
        if live:
            after.append(self.typed(mid, size))
        else:
            after += [self.t(cmd, "fg", size)] if cmd else []
            after += [self.caret(mid, size)] if caret else []
        words = {"dir": "~/rice", "user": "you", "branch": "main", "n": "7", "code": "1", "noise": lines.NOISES[0]}
        return col(row(*self._bits(preset, [*p.top, *p.git], size, **words)), row(*self._bits(preset, p.good, size, **words), *after), gap=self.e(0.15 * size))

    def tmux(self, layout: str | None = None, size: float = 1) -> Box:
        layout = layout or self.k.opt("tmux", "layout")
        if layout not in LOOKS:
            return super().tmux(layout, size)
        b, px = lines.bar(layout, self.k.p.roles(), self.k.dark), self.em * size * self.k.size["mono"]
        high, words = px * 1.7, lines.now(dt.datetime.now())

        def strip(cells: list[lines.Cell], first: bool = False, last: bool = False, **more: str) -> Box:
            out: list[Node] = []
            for x in lines.steps(b, cells, first, last):
                if isinstance(x, tuple):
                    out.append(_edge(*x, px * 0.62, high))
                elif "{clock}" in x.text:
                    out.append(row(Live("clock", px * 3.05, px * 1.6, px=px, font=self.k.font["mono"], c=x.fg, weight=700), bg=x.bg or None, h=high, align="center",
                                   pad=(0, px * 0.6) if x.text.startswith(" ") else 0))
                else:
                    text = x.text
                    for k, v in (words | more).items():
                        text = text.replace("{" + k + "}", v)
                    ends = [px * 0.6 if text.startswith(" ") else 0, px * 0.6 if text.endswith(" ") else 0]
                    out.append(row(self.t(text.strip(), x.fg, size, bold=x.bold, lh=1.6), bg=x.bg or None, h=high, align="center", pad=(0, ends[1], 0, ends[0])) if text.strip()
                               else Gap(px * 0.6))
            return row(*out)
        tabs = [strip(b.here if hot else b.tab, n=str(i), name=name) for i, name, hot in ((1, "zsh", False), (2, "nvim", True), (3, "btop", False))]
        ends = [strip(b.right[i:], last=True) for i in range(len(b.right)) if not i or b.right[i].text.strip()]
        return Roomy([*ends, Gap()], strip(b.left, True), Gap(px * 0.6), row(*tabs, gap=px * 0.6 * len(b.between)), Gap(grow=1), bg=b.bg, clip=True, align="center",
                     pad=(px * 0.2, 0) if b.apart else 0)

    def chip(self, words: Node, bg: Any, behind: Any = "bg") -> Box:
        px, shape = self.em * self.k.size["mono"], lines.bar(self.k.flavor, self.k.p.roles(), self.k.dark).edge
        c, back, high = self.c(bg), self.c(behind), px * 1.55
        first = (back, c) if shape in lines.JOINED else (c, back)  # a slanted cut is the end of what lies before it
        return row(_edge(shape, *first, True, px * 0.62, high), row(words, bg=c, h=high, pad=(0, px * 0.4)), _edge(shape, c, back, False, px * 0.62, high))

    # --------------------------------------------------------- desktop things
    def drawing(self, what: str) -> Gdk.Texture | None:
        """A folder or a file as the rice draws it, unless that target is switched off."""
        if self.k.app is not None and not self.k.ticked("drawn_icons"):
            return None
        look = self.k.opt("drawn_icons", "look")
        return icon(look, what, self.k.p) if look in LOOKS else None

    def app_icon(self, place: str, name: str) -> Gdk.Paintable | None:
        if place == "folder":
            return self.drawing("folder") or super().app_icon(place, name)
        look = self.k.opt("drawn_icons", "look")
        if look not in LOOKS or not self.k.opt("drawn_icons", "apps") or self.k.app is not None and not self.k.ticked("drawn_icons"):
            return super().app_icon(place, name)
        return appicons.get(look, self.k.p, self.k.app).get(place) or super().app_icon(place, name)

    def folder(self, name: str, size: float = 4.6, label_c: Any = "fg", accent: Any = "ac") -> Node:
        what = {"Documents": "documents", "Music": "music", "Projects": "projects", "Videos": "videos", "Pictures": "pictures", "Downloads": "download"}.get(name, "folder")
        pic = self.drawing(what)
        if pic is None:
            return super().folder(name, size, label_c, accent)
        w = self.e(size * 1.08)
        return col(Pic(pic, w, w), self.t(name, label_c, 1.05, "ui"), gap=self.e(0.1), align="center")

    def dock_row(self, *a: Any, **kw: Any) -> Box:
        return self.dress(super().dock_row(*a, **kw), "bar")

    def topbar(self, *a: Any, **kw: Any) -> Box:
        b = super().topbar(*a, **kw)
        if b.bg is None:  # islands
            for x in b.kids:
                inner = x.kids[0] if isinstance(x, Box) and x.kids and isinstance(x.kids[0], Box) else x
                if isinstance(inner, Box) and inner.bg:
                    self.dress(inner, "bar")
            return b
        return self.dress(b, "bar")


class HandKit(DrawnKit):
    """Fumetti, Cartoon, Anime, Shadow puppets and Fireworks: frames that are drawn by a rule."""

    def __init__(self, skin, em: float, u: float) -> None:
        super().__init__(skin, em, u)
        self.wide = {"fumetti": 0.26, "cartoon": 0.36}.get(self.look, 0.12) * em
        self.big = {"fumetti": 0.2, "cartoon": 2.1, "anime": 1.3, "shadow": 0.1, "fireworks": 0.1}[self.look] * em

    # -------------------------------------------------------------- dressing
    def corners(self, size: float) -> Any:
        """Round where the look is round; Shadow puppets cut two corners, Fumetti wobble."""
        e = self.em * size
        return {"fumetti": (e * 0.95, e * 1.1, e, e * 0.85), "cartoon": 99, "anime": e * 0.5, "shadow": (0.0, e * 0.7, 0.0, e * 0.7), "fireworks": e * 0.1}[self.look]

    def dress(self, b: Box, part: str) -> Box:
        t, look = self.tone, self.look
        part = {"tile": "off", "tile_on": "hot"}.get(part, part)
        thin = max(0.8, self.wide * 0.75)
        if part == "hot":
            b.bg, b.r, b.line = self.hot, self.corners(0.9), None
            if look in ("cartoon",):
                b.line = (thin, self.line)
            elif look == "shadow":
                b.bg = [(0, t["lamp_hi"]), (0.6, t["lamp"]), (1, t["lamp_lo"])]
        elif part in ("button", "main"):
            b.bg = {"shadow": (t["accent"], 0.16)}.get(look, self.paper if look != "anime" else t["surface"]) if part == "button" else t["accent"]
            b.line = None if look == "anime" else (thin, self.line)
            b.r = self.corners(1.2) if look != "cartoon" else self.e(0.9)
            b.shadow = self._under
        elif part == "entry":
            b.bg = {"anime": t["bg_alt"], "shadow": t["bg_alt"], "fireworks": t["night"]}.get(look, t["surface"])
            b.r = self.corners(1.3)
            b.line = (thin, self.line) if look in ("fumetti", "cartoon", "fireworks") else None
            if look in ("anime", "shadow"):
                b.edges, b.r = {"bottom": (thin, self.line)}, 0
        elif part in ("menu", "bar"):
            self.frame(b, self.tone[self.kind.shape["bar"]] if part == "bar" else self.paper)
            if look in ("fumetti", "cartoon") and part == "menu":
                b.r = self.corners(1.6) if look == "fumetti" else self.e(1.6)
        elif part == "on":
            b.bg = {"fumetti": t["marker"], "cartoon": t.get("grass"), "fireworks": t["spark"] if look == "fireworks" else ""}.get(look) or t["accent"]
            b.line = (thin, self.line) if look in ("fumetti", "cartoon") else None
        elif part == "off":
            b.bg, b.line = (t["surface"] if look in ("fumetti", "cartoon") else t["bg_alt"]), (thin, self.line if look != "anime" else t["border"])
        elif part == "knob":
            b.bg = {"fumetti": self.line, "cartoon": t["marker"], "shadow": t.get("lamp_hi")}.get(look) or t["fg"]
            b.line = (thin, self.line) if look == "cartoon" else None
        return b

    def _under(self, pen: Pen, b: Box) -> None:
        """What a button stands on."""
        if self.look == "cartoon":
            pen.fill(b.x, b.y + self.e(0.32), b.pw, b.ph, self.line, b.r)
        elif self.look == "anime":
            pen.fill(b.x - self.e(0.14), b.y, b.pw + self.e(0.14), b.ph + self.e(0.14), (self.tone["warm"], 0.8), b.r)

    def text_on(self, part: str) -> Any:
        return self.on_hot if part in ("hot", "tile_on") else self.tone["accent_fg"] if part == "main" else \
            {"shadow": self.tone["accent"]}.get(self.look, "fg") if part == "button" else "fg"

    def frame(self, b: Box, bg: Any) -> Box:
        """The outside of a window, a menu or a bar."""
        look, w = self.look, self.wide
        b.bg, b.r, b.line = bg, self.big, (w, self.line)
        b.shadow = {"fumetti": self._panel, "cartoon": self._cel, "anime": self._rim, "shadow": self._lace, "fireworks": self._gilt}[look]
        if look in ("anime", "shadow", "fireworks"):
            b.line = None
        return b

    # ---------------------------------------------------------------- frames
    def _panel(self, pen: Pen, b: Box) -> None:
        g, w = self.e(0.62), self.wide * 0.4
        pen.fill(b.x - g, b.y - g, b.pw + 2 * g, b.ph + 2 * g, self.line)
        pen.fill(b.x - g + w, b.y - g + w, b.pw + 2 * (g - w), b.ph + 2 * (g - w), self.paper)

    def _cel(self, pen: Pen, b: Box) -> None:
        pen.fill(b.x, b.y + self.e(0.7), b.pw, b.ph, self.tone["drop"], b.r)

    def _rim(self, pen: Pen, b: Box) -> None:
        w = self.e(0.2)
        if self.k.shadows:
            pen.soft(b.x, b.y, b.pw, b.ph, b.r, 0.4, self.e(0.5), self.e(0.9))
        pen.fill(b.x - w / 2, b.y - w / 2, b.pw + w, b.ph + w, self.tone["cool"], b.r)
        pen.fill(b.x - w, b.y + w, b.pw + w, b.ph, self.tone["warm"], b.r)

    def _lace(self, pen: Pen, b: Box) -> None:
        r, card, glow = self.e(0.5), self.tone["card"], self.tone["lamp_hi"]
        for i in range(5):
            d = self.e(1.5) * (1 - i / 4)
            pen.fill(b.x - d, b.y - d, b.pw + 2 * d, b.ph + 2 * d, (glow, 0.07), d + 2)
        paper, holes = Gsk.PathBuilder.new(), Gsk.PathBuilder.new()  # each as one shape: there are hundreds of them
        for wide, across in ((b.pw, True), (b.ph, False)):
            n = max(2, round(wide / (r * 2)))
            for i in range(n):
                s = (i + 0.5) * wide / n
                for far, out in ((0.0, -1), (b.ph if across else b.pw, 1)):
                    x, y = (b.x + s, b.y + far) if across else (b.x + far, b.y + s)
                    paper.add_circle(point(x, y), r)
                    holes.add_circle(point(x + (0 if across else out * r * 0.35), y + (out * r * 0.35 if across else 0)), r * 0.2)
        pen.shape(paper.to_path(), card)
        pen.shape(holes.to_path(), glow)

    def _gilt(self, pen: Pen, b: Box) -> None:
        g, s = self.e(0.55), self.e(0.6)
        x0, y0, x1, y1 = b.x - g, b.y - g, b.x + b.pw + g, b.y + b.ph + g
        notched = polygon([(x0 + s, y0), (x1 - s, y0), (x1 - s, y0 + s), (x1, y0 + s), (x1, y1 - s), (x1 - s, y1 - s), (x1 - s, y1), (x0 + s, y1), (x0 + s, y1 - s), (x0, y1 - s),
                           (x0, y0 + s), (x0 + s, y0 + s)])
        pen.shape(notched, self.tone["bg"])
        pen.stroke(notched, self.line, max(0.8, self.e(0.13)))
        pen.line(b.x - g * 0.3, b.y - g * 0.3, b.pw + g * 0.6, b.ph + g * 0.6, max(0.5, self.e(0.06)), (self.line, 0.6))

    # --------------------------------------------------------------- windows
    def win(self, *kids: Node, line: Any = None, bg: Any = None, title: Node | None = None, grow: float = 0, tag: str | None = None,
            w: float | None = None, r: float | None = None, op: float | None = None) -> Box:
        body = self.c(bg or "bg")
        b = col(title, *kids, bg=(body, self.k.op if op is None else op) if isinstance(body, str) else body, line=(self.wide, self.line), clip=True, grow=grow, tag=tag, w=w, r=self.big)
        return self.frame(b, b.bg)

    def dots(self) -> Box:
        t, n = self.tone, self.k.buttons
        names = ("close", "min", "max")[:1] if n == 1 else ("min", "max", "close")
        size = self.e(1.15)

        def one(name: str) -> Art:
            def draw(pen: Pen, x: float, y: float, w: float, h: float) -> None:
                cx, cy, r = x + w / 2, y + h / 2, w / 2
                if self.look == "fireworks":
                    c = {"close": t["red"], "max": t["green"], "min": t["gold"]}[name]
                    for i in range(8):
                        a = i / 8 * TAU + 0.2
                        pen.stroke(polygon([(cx + math.cos(a) * r * 0.35, cy + math.sin(a) * r * 0.35), (cx + math.cos(a) * r, cy + math.sin(a) * r)]), c, max(0.6, r * 0.16))
                    pen.fill(cx - r * 0.25, cy - r * 0.25, r * 0.5, r * 0.5, t["core"], r)
                elif self.look == "anime":
                    if name == "close":
                        pen.fill(x - r * 0.2, y - r * 0.2, w + r * 0.4, h + r * 0.4, t["red"], r * 0.55)
                    c, d = t["red_fg"] if name == "close" else t["fg"], r * 0.42
                    if name == "max":
                        pen.line(cx - d, cy - d, 2 * d, 2 * d, max(0.7, r * 0.16), c, r * 0.15)
                    else:
                        for a, b2 in (((-d, -d), (d, d)), ((-d, d), (d, -d))) if name == "close" else (((-d, 0), (d, 0)),):
                            pen.stroke(polygon([(cx + a[0], cy + a[1]), (cx + b2[0], cy + b2[1])]), c, max(0.7, r * 0.18))
                elif self.look == "shadow":
                    pen.fill(x, y, w, h, t["lamp"], r)
                    if name == "max":
                        pen.s.push_rounded_clip(rounded(x, y, w, w, r))
                        pen.fill(x, y, w / 2, h, t["card"])
                        pen.s.pop()
                    elif name == "min":
                        pen.fill(x - w * 0.14, y + h * 0.06, w * 0.88, h * 0.88, t["card"], r)
                else:
                    pen.fill(x, y, w, h, self.line, r)
                    d = w * 0.17
                    c = {"close": t["accent"] if self.look == "fumetti" else t["cherry"]}.get(name) or (t["paper"] if self.look == "fumetti" else t["grass"] if name == "max" else t["marker"])
                    pen.fill(x + d, y + d, w - 2 * d, h - 2 * d, c, r)
            return Art(size, size, draw)
        return row(*(one(x) for x in names), gap=self.e(0.5))

    def title(self, text: str, side: float = 0) -> Box:
        t, look = self.tone, self.look
        size = {"fumetti": 1.45, "cartoon": 1.0, "anime": 1.15, "shadow": 1.4, "fireworks": 1.15}[look]
        c = {"shadow": t["accent"], "fireworks": t["accent"]}.get(look, t["fg"])
        words = self.t(text, c, size, "title", weight=600, grow=1, align=0.5)
        tools = self.tools() if side else []
        kids = [self.dots(), words, *tools] if self.k.buttons_left else [*tools, words, self.dots()]
        bg: Any = {"fumetti": self.paper, "anime": t["bg"], "shadow": t["bg_alt"]}.get(look, t["bg_alt"])
        head = row(*kids, h=self.e(2.7), pad=self.e(0, 1), gap=self.e(0.15), bg=bg)
        if look == "cartoon":
            head.bg, head.down = [(0, t["sky_hi"]), (0.36, t["sky_hi"]), (0.361, t["sky"]), (1, t["sky"])], True
        if look in ("fumetti", "cartoon"):
            head.edges = {"bottom": (self.wide * 0.8, self.line)}
        elif look == "shadow":
            return col(head, Art(0, self.e(0.85), self._frieze), align="stretch")
        elif look == "fireworks":
            return col(head, Art(0, self.e(0.7), self._fuse), align="stretch")
        return head

    def _frieze(self, pen: Pen, x: float, y: float, w: float, h: float) -> None:
        t = self.tone
        pen.fill(x, y, w, h, t["card"])
        n = max(3, int(w / (h * 1.9)))
        for i in range(n):
            cx, cy = x + (i + 0.5) * w / n, y + h * 0.42
            c = C.mix(t["accent"], t["accent2"], i / n) if i % 2 else C.mix(t["accent"], t["magenta"], i / n)
            for dx, dy, a in ((0, 0, 0.36), (-h * 0.42, h * 0.08, 0.26), (h * 0.42, h * 0.08, 0.26)):
                pen.shape(polygon([(cx + dx, cy + dy - h * a), (cx + dx + h * a * 0.5, cy + dy), (cx + dx, cy + dy + h * a), (cx + dx - h * a * 0.5, cy + dy)]), c)

    def _fuse(self, pen: Pen, x: float, y: float, w: float, h: float) -> None:
        t, cy, end = self.tone, y + h * 0.5, x + w * 0.78
        pen.fill(x, y, w, h, t["bg_alt"])
        pen.stroke(polygon([(x, cy), (end, cy)]), t["gold"], max(0.9, h * 0.2))
        pen.stroke(polygon([(end, cy), (x + w, cy)]), (t["muted"], 0.4), max(0.4, h * 0.06))
        self.spark(pen, end, cy, h * 0.75)

    def spark(self, pen: Pen, cx: float, cy: float, r: float) -> None:
        for i in range(9):
            a, far = i / 9 * TAU + 0.2, r * (1 if i % 2 else 0.65)
            pen.stroke(polygon([(cx, cy), (cx + math.cos(a) * far, cy + math.sin(a) * far)]), self.tone["gold"], max(0.5, r * 0.13))
        pen.fill(cx - r * 0.25, cy - r * 0.25, r * 0.5, r * 0.5, self.tone["core"], r)

    def files(self, title: str = "Home", side: tuple[str, ...] = ("Home", "Rices", "Bin"), grow: float = 0, tag: str | None = None,
              own: dict[str, str] | None = None, wide: float = 11) -> Box:
        if self.k.gtk() and own is None:
            return super().files(title, side, grow, tag, own, wide)
        t, look = self.tone, self.look
        side_bg: Any = {"fumetti": t.get("margin"), "anime": [(0, t["bg_alt"]), (0.3, t["bg_alt"]), (0.7, t.get("dusk1")), (1, t.get("dusk3"))]}.get(look, t["bg_alt"])
        ink = {"fumetti": t.get("on_margin")}.get(look, t["fg"])
        rows = []
        for i, s in enumerate(side):
            r = row(self.t(s, ink, 1.1, "ui", weight=700 if not i else 500), pad=self.e(0.3, 0.8))
            if not i:
                r = row(self.t(s, t["on_marker"] if look == "fumetti" else t["fg"] if look == "cartoon" else self.on_hot, 1.1, "ui", weight=700), pad=self.e(0.3, 0.8))
                self.dress(r, "hot")
                if look == "fumetti":
                    r.bg, r.r = t["marker"], 0
                elif look == "cartoon":
                    r.bg = t["rose"]
            rows.append(r)
        left = col(*rows, bg=side_bg, down=True, pad=self.e(0.8), gap=self.e(0.25), w=self.e(wide))
        if look == "cartoon":
            left.edges = {"right": (self.wide * 0.8, self.line)}
        body = row(left, self.folders(3), align="stretch", grow=1, bg=t["surface"] if look == "fumetti" else self.c("bg"))
        return self.win(body, title=self.title(title, self.e(wide)), grow=grow, tag=tag)
