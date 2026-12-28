"""The desktop on the monitor, and the pieces it shares with the app screens (ui/screens.py).

Sizes are in ``em``, like in a style sheet; ``u`` is one pixel of the real
desktop, so corners, gaps and borders shrink with the picture.
"""

from __future__ import annotations

import time
from typing import Any

from ..core import color as C
from ..core.desktop import xfce_bar_icons
from ..core.state import DRAWN
from ..modules.cli import sharp
from . import bowl
from .pen import Art, Box, Drawing, Gap, Icon, Live, Node, Pen, Pic, Text, col, on, row
from .skin import Skin

WIDTH, HEIGHT = 1000, 625  # the desktop is laid out at this size and shown at any other

# What the look of a rice (its character) means for an app that has no option of its own on this computer
MODULES = {"dir_app_time": ("dir", "app", "time"), "app_session_time": ("app", "session", "time"), "dir_time": ("dir", "time"),
           "time": ("time",)}


class Free(Node):
    """Nodes at fixed places: [(node, x, y, w, h)]."""

    def __init__(self, w: float, h: float, *kids: tuple[Node, float, float, float, float], grow: float = 0) -> None:
        self.w, self.h, self.kids, self.grow = w, h, kids, grow

    def place(self, x, y, w, h) -> None:
        super().place(x, y, w, h)
        for k, kx, ky, kw, kh in self.kids:
            k.place(x + kx, y + ky, kw, kh)

    def paint(self, pen: Pen) -> None:
        for k, *_ in self.kids:
            k.paint(pen)


class Kit:
    """Pieces of a desktop in the colours of one rice."""

    def __init__(self, skin: Skin, em: float, u: float) -> None:
        self.k, self.em, self.u = skin, em, u

    # ------------------------------------------------------------- basics
    def c(self, name: Any) -> Any:
        """"ac" is a colour of the rice, ("ac", .5) a see-through one, "on ac" what can be read on it."""
        if isinstance(name, tuple):
            return self.c(name[0]), name[1]
        if isinstance(name, str) and name.startswith("on "):
            return on(self.c(name[3:]))
        return self.k.c.get(name, name) if isinstance(name, str) else name

    def t(self, text: str, c: Any = "fg", size: float = 1, font: str = "mono", bold: bool = False, scale: bool = True, **kw) -> Text:
        px = self.em * size * (self.k.size[font] if scale else 1)
        return Text(text, self.c(c), px, self.k.font[font], 700 if bold else kw.pop("weight", 400), **kw)

    def i(self, name: str, c: Any = "fg", size: float = 1.15) -> Icon:
        return Icon(name, self.c(c), self.em * size)

    def e(self, *v: float) -> Any:
        """em to units; one number, or a padding of several."""
        return v[0] * self.em if len(v) == 1 else tuple(x * self.em for x in v)

    def r(self, share: float = 1) -> float:
        return self.k.rad * self.u * share

    def dress(self, b: Box, part: str) -> Box:
        """A button, a menu, a bar... as the look of the rice draws it (ui/drawn.py). The other characters have no more to add."""
        return b

    def chip(self, words: Node, bg: Any, behind: Any = "bg") -> Box:
        """Words on a colour, with the ends that buttons have in the terminal programs of this rice. ``behind``: what it lies on."""
        return row(words, pad=self.e(0.05, 0.9), bg=self.c(bg), r=99 if self.k.symbols and not sharp(self.k.rice.style) else 0)

    def text_on(self, part: str) -> Any:
        """The colour of words on what dress() made."""
        return "on ac" if part in ("hot", "main", "tile_on") else "fg"

    # ------------------------------------------------------------- windows
    def win(self, *kids: Node, line: Any = None, bg: Any = None, title: Node | None = None, grow: float = 0, tag: str | None = None,
            w: float | None = None, r: float | None = None, op: float | None = None) -> Box:
        k = self.k
        ink = "#0b0b12"
        hard = k.flavor == "graffiti"
        edge = ink if hard else self.c(line or "bd")

        def shadow(pen: Pen, b: Box) -> None:
            if hard:
                pen.fill(b.x + self.e(0.45), b.y + self.e(0.45), b.pw, b.ph, ink, b.r)
            elif k.shadows:
                pen.soft(b.x, b.y, b.pw, b.ph, b.r, 0.42, self.e(0.45), self.e(0.85))
        over = []
        if k.flavor == "hud":
            over = [(Art(self.e(2.2), self.e(2.2), lambda p, x, y, w, h: (p.fill(x, y, w, self.e(0.25), self.c("ac")),
                                                                         p.fill(x, y, self.e(0.25), h, self.c("ac")))), 0, 0)]
        return col(title, *kids, bg=(self.c(bg or "bg"), k.op if op is None else op), line=(k.bw * self.u, edge) if k.bw else None,
                   r=self.r(1.15) if r is None else r, clip=True, shadow=shadow, grow=grow, tag=tag, over=over, w=w)

    def dots(self) -> Box:
        n = self.k.buttons
        names = ("rd", "yw", "gn")[:1] if n == 1 else ("rd", "yw", "gn")
        return row(*(Box(w=self.e(0.95), h=self.e(0.95), r=99, bg=self.c(x)) for x in names), gap=self.e(0.5))

    def title(self, text: str) -> Box:
        words = self.t(text, "mu", 1.15, "title", weight=600, grow=1, align=0.5)
        kids = [self.dots(), words] if self.k.buttons_left else [words, self.dots()]
        return row(*kids, h=self.e(2.5), pad=self.e(0, 1), bg=(self.c("bg2"), 0.7))

    def term(self, *body: Node, title: str | None = "~/rice", mid: str | None = None, grow: float = 0, tag: str | None = None,
             size: float = 1, pad: bool = True, foot: Node | None = None, head: Node | None = None) -> Box:
        """A terminal window. ``mid``: whose opacity and padding it uses."""
        k = self.k
        op, room = (k.opt(mid, "opacity"), k.opt(mid, "padding")) if mid else (None, None)
        op, room = k.op if op is None else op, k.rice.style["padding"] if room is None else room
        inside = col(*body, gap=self.e(0.85 * size), pad=(room * self.u * 1.15, room * self.u * 1.3) if pad else 0, grow=1, align="stretch",
                     clip=True)
        return self.win(head, inside, foot, line="ac", title=self.title(title) if title else None, op=op, grow=grow, tag=tag)

    # ------------------------------------------------------------- terminal things
    def caret(self, mid: str = "", size: float = 1) -> Live:
        shape = (self.k.opt(mid, "cursor") if mid else None) or "beam"
        px = self.em * size * self.k.size["mono"]
        return Live("caret", px * (0.13 if shape == "beam" else 0.6), px * 1.15, shape=shape, c=self.c("cur"))

    def typed(self, mid: str, size: float) -> Live:
        px = self.em * size * self.k.size["mono"]
        shape = (self.k.opt(mid, "cursor") if mid else None) or "beam"
        return Live("type", px * 9, px * 1.5, grow=1, px=px, font=self.k.font["mono"], c=self.c("fg"), cur=self.c("cur"), shape=shape)

    def prompt(self, preset: str, cmd: str = "", size: float = 1, mid: str = "", live: bool = False, caret: bool = True) -> Node:
        """A shell prompt in one of the styles the prompt targets know, and what was typed after it."""
        def t(s, c="fg", **kw):
            return self.t(s, c, size, **kw)

        def e(*v):
            return self.e(*(x * size * self.k.size["mono"] for x in v))
        after = [Gap(e(0.35))]
        if live:
            after.append(self.typed(mid, size))
        else:
            after += [t(cmd)] if cmd else []
            after += [self.caret(mid, size)] if caret else []
        if preset in ("minimal", "arrow", "pure"):
            end = "➜" if preset == "arrow" else "❯"
            return row(t("~/rice", "ac", bold=True), Gap(e(0.6)), t("main", "gn"), Gap(e(0.5)), t(end, "ac2", bold=True), *after)
        if preset == "hud":
            return row(t("[", "mu"), t("~/rice", "ac", bold=True), t("]─[", "mu"), t("main", "gn"), t("]", "mu"), Gap(e(0.5)),
                       t("»", "ac2", bold=True), *after)
        if preset == "classic":
            return row(t("you@desk", "gn", bold=True), t(":"), t("~/rice", "bl", bold=True), t("$"), *after)
        if preset == "none":
            return row(t("~/rice %"), *after)
        if preset == "twoline":
            return col(row(t("╭─ ", "mu"), t("you", "ac", bold=True), t(" in ", "mu"), t("~/rice", "ac2", bold=True), t(" (main)", "gn")),
                       row(t("╰─", "mu"), t("❯", "ac", bold=True), *after))
        parts = (("you", "ac"), ("~/rice", "ac2"), ("main", "gn"))
        if preset == "agnoster":
            parts = (("you@desk", "sf"), ("~/rice", "bl"), ("main", "gn"))
        if preset in ("powerline", "slant", "agnoster"):
            tip = e(0.55)

            def arrow(w, h):
                return [(0, 0), (w - tip, 0), (w, 0 if preset == "slant" else h / 2), (w - tip, h), (0, h)]
            segs = [row(t(s, f"on {c}", bold=not i and preset != "agnoster"), pad=e(0.1, 1.1, 0.1, 1.2 if i else 0.8), bg=self.c(c), cut=arrow)
                    for i, (s, c) in enumerate(parts)]
            return row(row(*segs, gap=-tip, rev=True), *after)
        if preset == "graffiti":
            segs = [row(t(s, f"on {c}", bold=True), pad=e(0.05, 0.6), bg=self.c(c), turn=1.5 if i == 1 else -2, shadow=self.slap(e(0.18)))
                    for i, (s, c) in enumerate(parts)]
            return row(*segs, *after, gap=e(0.25))
        r = 0 if preset in ("blocks", "plain") else 99  # pills, bubbles, diamond
        segs = [row(t(s, f"on {c}", bold=not i), pad=e(0.1, 0.8), bg=self.c(c), r=r) for i, (s, c) in enumerate(parts)]
        return row(*segs, *after, gap=e(0.35) if r else 0)

    @staticmethod
    def slap(d: float):
        """The hard shadow of a sticker."""
        return lambda pen, b: pen.fill(b.x + d, b.y + d, b.pw, b.ph, "#000000", b.r)

    def shell_preset(self) -> str:
        """The prompt you will really see: Starship, Oh My Zsh, Oh My Posh, Zsh or Bash, whichever is here."""
        k = self.k
        for mid, key in (("starship", "preset"), ("ohmyzsh", "style"), ("ohmyposh", "style"), ("zsh", "prompt"), ("bash", "style")):
            if k.here(mid) and k.ticked(mid) and k.opt(mid, key) not in (None, "none"):
                return {"diamond": "pills"}.get(k.opt(mid, key), k.opt(mid, key))
        return k.opt("starship", "preset") or "powerline"

    def tmux(self, layout: str | None = None, size: float = 1) -> Box:
        k, opt = self.k, self.k.opt
        layout = layout or opt("tmux", "layout")
        shape = opt("tmux", "shape")
        if shape == "auto":
            shape = "square" if k.rad < 5 or k.flavor == "hud" else "rounded"
        square, skew = shape != "rounded", -14 if shape == "slanted" else 0
        s = size * k.size["mono"]

        def e(*v):
            return self.e(*(x * s for x in v))

        def t(text, c, bold=False):
            return self.t(text, c, size, bold=bold, lh=1.6)

        def ic(name, c):
            return [self.i(name, c, s)] if k.symbols and layout != "minimal" else []
        words = {"dir": ("folder", "~/rice"), "app": ("code", "nvim"), "session": ("layers", "work"), "time": ("sun", None)}
        right = MODULES.get(opt("tmux", "modules"), MODULES["dir_time"])

        def item(name, c, bold=False):
            icon_name, text = words[name]
            px = self.em * s
            return [*ic(icon_name, c), t(text, c, bold) if text else
                    Live("clock", px * 3.05, px * 1.6, px=px, font=k.font["mono"], c=self.c(c), weight=700 if bold else 400)]
        wins = (("1", "zsh", False), ("2", "nvim", True), ("3", "btop", False))
        out: list[Node] = []
        pad, gap, bg, edges = e(0.32, 0.5), e(0.35), self.c("bg2"), None
        if layout == "modules":
            r = 0 if square else e(0.7)

            def mark(c, *kids):
                return row(*kids, pad=e(0, 0.6, 0, 0.55), gap=e(0.5), bg=self.c("sf"), r=r, clip=True, skew=skew,
                           edges={"left": (e(0.55), self.c(c))})
            out.append(mark("gn", *ic("terminal", "fg"), t("work", "fg")))
            out += [row(row(t(n, "on ac" if hot else "bg"), pad=e(0, 0.55), bg=self.c("ac" if hot else "mu")), row(t(w, "fg"), pad=e(0, 0.6)),
                        bg=self.c("sf"), r=r, clip=True, skew=skew) for n, w, hot in wins]
            tail = [mark(("mg", "yw", "rd")[i], *item(m, "fg")) for i, m in enumerate(right)]
        elif layout == "pills":
            def pill(c, *kids):
                return row(*kids, pad=e(0, 0.9), gap=e(0.4), r=0 if square else 99, bg=self.c(c), skew=skew)
            out.append(pill("gn", *ic("terminal", "on gn"), t("work", "on gn")))
            out += [pill("ac" if hot else "sf", t(n, "on ac" if hot else "fg"), t(w, "on ac" if hot else "fg")) for n, w, hot in wins]
            tail = [pill(*(("ac2", *item(m, "on ac2")) if i == len(right) - 1 else ("sf", *item(m, "fg")))) for i, m in enumerate(right)]
        elif layout == "hud":
            bg, edges = self.c("bg"), {"top": (e(0.12), self.c("ac")), "bottom": (e(0.12), self.c("ac"))}
            cut = e(0.6)
            out.append(row(*ic("terminal", "on ac"), t("work", "on ac"), pad=e(0, 1.2, 0, 0.7), gap=e(0.4), bg=self.c("ac"),
                           cut=lambda w, h: [(0, 0), (w, 0), (w - cut, h), (0, h)]))
            out += [row(t(n, "ac" if hot else "mu"), t(w, "ac" if hot else "mu"), pad=e(0, 0.7), gap=e(0.4),
                        edges={"bottom": (e(0.18), self.c("ac"))} if hot else None) for n, w, hot in wins]
            tail = [row(*item(m, "ac2"), pad=e(0, 0.7), gap=e(0.4)) for m in right]
        elif layout == "graffiti":
            gap = e(0.55)

            def slap(bgc, c, deg, *kids):
                return row(*kids, pad=e(0, 0.6), gap=e(0.35), bg=self.c(bgc), turn=deg, shadow=self.slap(e(0.16)))
            out.append(slap("ac2", "on ac2", -1.5, *ic("terminal", "on ac2"), t("work", "on ac2", True)))
            out += [slap("ac" if hot else "fg", "", 1.5 if hot else -1.5, t(n, "on ac" if hot else "bg", True), t(w, "on ac" if hot else "bg", True))
                    for n, w, hot in wins]
            tail = [slap("fg", "bg", -1.5, *item(m, "bg", True)) for m in right]
        elif layout == "classic":
            pad, gap, bg = 0, 0, self.c("sf")

            def cell(bgc, *kids):
                return row(*kids, pad=e(0.2, 0.8), gap=e(0.4), bg=self.c(bgc) if bgc else None)
            out.append(cell("gn", *ic("terminal", "on gn"), t("work", "on gn")))
            out += [cell("ac" if hot else None, t(n, "on ac" if hot else "fg", hot), t(w, "on ac" if hot else "fg", hot)) for n, w, hot in wins]
            tail = [cell(*(("bl", *item(m, "on bl")) if i == len(right) - 1 else (None, *item(m, "fg")))) for i, m in enumerate(right)]
        else:  # minimal
            bg = None
            out.append(row(t("work", "mu"), pad=e(0, 0.5)))
            out += [row(t(n, "ac" if hot else "mu", hot), t(w, "ac" if hot else "mu", hot), pad=e(0, 0.5), gap=e(0.4)) for n, w, hot in wins]
            tail = [row(*item(m, "mu"), pad=e(0, 0.5), gap=e(0.4)) for m in right]
        return row(*out, Gap(grow=1), *tail, pad=pad, gap=gap, bg=bg, edges=edges, clip=True)

    def fetch(self, size: float = 1, layout: str | None = None, logo: float = 9) -> Node:
        k = self.k
        layout = layout or k.opt("fastfetch", "layout") or "boxed"
        env = getattr(k.app, "env", None)
        rows = (("OS", (env and env.distro_name) or "Linux", "ac"), ("DE", (env and env.desktop_label) or "GNOME", "ac2"),
                ("Shell", (env and getattr(env, "shell", "")) or "zsh", "gn"), ("Font", k.rice.fonts["mono"], "yw"), ("Rice", k.rice.name, "cy"))

        def e(*v):
            return self.e(*(x * size * k.size["mono"] for x in v))
        kv: list[Node] = [row(Box(self.t(a, c, size, bold=True), w=e(4)), self.t(b, "fg", size, grow=1)) for a, b, c in rows]
        kv.append(row(*(Box(h=e(1), grow=1, bg=x) for x in k.p.ansi[:8]), pad=(e(0.4), 0, 0, 0)))
        box = col(*kv, grow=1, **(dict(line=(max(0.8, e(0.08)), self.c("bd")), r=e(0.6), pad=e(0.5, 0.8)) if layout == "boxed" else {}))
        if layout == "minimal" or not logo:
            return row(box)
        return row(bowl.as_node(k.p, e(logo)), box, gap=e(logo / 6))

    def code(self, size: float = 1.12, foot: Node | None = None, grow: float = 1) -> Box:
        k = self.k
        lines = [[("from ", "mg"), ("kitchen ", "fg"), ("import ", "mg"), ("Bowl", "fg")], [],
                 [("def ", "mg"), ("rice", "bl"), ("(p, ", "fg"), ("radius", "rd"), ("=", "fg"), (str(k.rad), "yw"), ("):", "fg")],
                 [("    # make it yours", "mu", True)],
                 [("    bowl = ", "fg"), ("Bowl", "bl"), ("(", "fg"), (f'"{k.rice.name}"', "gn"), (")", "fg")],
                 [("    bowl.accent = ", "fg"), (f'"{k.p.accent}"', "gn")],
                 [("    bowl.font = ", "fg"), (f'"{k.rice.fonts["mono"]}"', "gn")],
                 [("    return ", "mg"), ("bowl.", "fg"), ("serve", "bl"), ("()", "fg")]]
        px = size * k.size["mono"]
        out = [row(Box(self.t(str(n + 1), ("mu", 0.75), size, lh=1.62), w=self.e(2.0 * px), pad=(0, self.e(0.6 * px)), just="end"),
                   *(self.t(p[0], p[1], size, italic=len(p) > 2, lh=1.62) for p in parts), h=self.e(1.62 * px),
                   bg=(self.c("sel"), 0.6) if n == 5 else None, clip=True) for n, parts in enumerate(lines)]
        return col(*out, foot, pad=(self.e(0.7), 0, 0 if foot else self.e(0.7), 0), grow=grow, clip=True, bg=None)

    # ------------------------------------------------------------- desktop things
    def folder(self, name: str, size: float = 4.6, label_c: Any = "fg", accent: Any = "ac") -> Node:
        real = self.k.icon("folder")
        w = self.e(size)
        if real is not None:
            pic: Node = Pic(real, w, w * 0.86)
        else:
            c = self.c(accent)

            def draw(pen, x, y, w, h):
                pen.s.save()
                pen.s.translate(_at(x, y))
                pen.s.scale(w / 48, w / 48)
                pen.shape(bowl._path("M3 6A4 4 0 0 1 7 2H18L23 7H41A4 4 0 0 1 45 11V32A4 4 0 0 1 41 36H7A4 4 0 0 1 3 32Z"), C.mix(c, "#000000", 0.28))
                pen.shape(bowl._path("M3 14H45V32A4 4 0 0 1 41 36H7A4 4 0 0 1 3 32Z"), c)
                pen.s.restore()
            pic = Art(w, w * 38 / 48, draw)
        return col(pic, self.t(name, label_c, 1.05, "ui"), gap=self.e(0.35), align="center")

    def folders(self, n: int = 3, label_c: Any = "fg", accent: Any = "ac", grow: float = 1) -> Box:
        names = ("Documents", "Music", "Rices", "Projects", "Videos", "Fonts")[:n]
        return row(*(self.folder(x, label_c=label_c, accent=accent) for x in names), just="around", grow=grow, pad=self.e(0.6, 0.4))

    def files(self, title: str = "Home", side: tuple[str, ...] = ("Home", "Rices", "Bin"), grow: float = 0, tag: str | None = None,
              own: dict[str, str] | None = None, wide: float = 11) -> Box:
        """A file manager, in the colours of the rice or of the ready-made GTK theme."""
        got = self.k.gtk() if own is None else own
        kit = self
        if got:  # the same pieces, dressed in the theme's colours
            kit = Kit(self.k, self.em, self.u)
            kit.c = lambda name, base=self.c, m={**got, "sf": got["bg2"], "mu": C.mix(got["fg"], got["bg"], 0.35),  # type: ignore[misc]
                                                 "sel": C.mix(got["bg2"], got["ac"], 0.35)}: _with(base, m, name)
        items = [row(kit.t(s, "fg", 1.1, "ui", weight=700 if not i else 500), pad=self.e(0.3, 0.8), r=self.r(0.7),
                     bg=kit.c("sel") if not i else None) for i, s in enumerate(side)]
        body = row(col(*items, bg=kit.c("bg2"), pad=self.e(0.8), gap=self.e(0.25), w=self.e(wide)), kit.folders(3), align="stretch", grow=1,
                   bg=kit.c("bg"))
        return kit.win(body, title=kit.title(title), grow=grow, tag=tag)

    def app_icon(self, place: str, name: str) -> Any:
        """A picture for a place in the dock, or None: then it gets a plain sign."""
        return self.k.icon(name)

    def dock_row(self, icons: float | None = None, op: float | None = None, indicator: str | None = None, upright: bool = False,
                 r: float | None = None) -> Box:
        k = self.k
        d = (k.dock if icons is None else icons)
        op = k.opt("dash_to_dock", "opacity") if op is None else op
        op = k.op if op is None else op
        ind = indicator or k.opt("dash_to_dock", "indicator") or "DOTS"
        items = (("folder", "ac", "folder"), ("browser", "ac2", "web-browser"), ("terminal", "bk", "utilities-terminal"),
                 ("code", "bl", "accessories-text-editor"), ("note", "mg", "text-x-generic"), ("music", "gn", "audio-x-generic"),
                 ("settings", "sf", "preferences-system"))
        size = self.e(4.4 * d)
        out = []
        for i, (glyph, c, name) in enumerate(items):
            real = self.app_icon(glyph, name)
            face = Pic(real, size, size) if real is not None else \
                Box(self.i(glyph, f"on {c}" if c != "sf" else "fg", 2.3 * d), w=size, h=size, r=size * 0.28, bg=self.c(c), just="center")
            mark = [(self.indicator(ind), size / 2 - self.e(0.8), size + self.e(0.2))] if i < 4 and i != 1 and ind != "NONE" else []
            out.append(Box(face, over=mark))
        return Box(*out, col=upright, gap=self.e(0.75 * d), pad=self.e(0.75, 0.9, 0.9, 0.9), r=self.r(1.3) + self.e(0.5) if r is None else r,
                   bg=(self.c("bg2"), op), align="center")

    def taskbar(self, tag: str | None = None) -> Box:
        """A panel of Xfce with a menu, the open windows and a clock, as high as it will be."""
        opt = self.k.opt
        high, r = opt("xfce_panel", "bar_size") * self.u, opt("xfce_panel", "radius") * self.u
        icon, text = xfce_bar_icons(opt("xfce_panel", "bar_size")) * self.u / self.em, max(0.85, min(1.2, high / self.e(2.6)))
        apps = [row(self.i(n, "fg", icon * 0.75), self.t(s, "fg", 1.05 * text, "ui"), gap=self.e(0.5), pad=(0, self.e(0.8)), h=high - self.e(0.5), r=r,
                    bg=self.c("sf") if not i else None) for i, (n, s) in enumerate((("browser", "Firefox"), ("terminal", "~/rice")))]
        px = self.em * 1.1 * text
        menu = Box(self.i("launcher", "on ac", icon * 0.75), w=high, h=high - self.e(0.5), just="center", bg=self.c("ac"), r=r)
        show: list[Node] = []
        if opt("xfce_panel", "buttons"):
            from .drawn import emblem
            pics, side = [emblem(self.k.flavor, what, self.k.p) for what in ("menu", "show")], min(high - self.e(0.3), icon * self.em)
            if all(pics):
                menu, show = Box(Pic(pics[0], side, side), w=high, h=high, just="center", align="center"), [Pic(pics[1], side, side)]
        return row(menu, *apps, Gap(grow=1),
                   self.i("bell", "fg", icon * 0.75), Live("clock", px * 3.6, px * 1.5, px=px, font=self.k.font["ui"], c=self.c("fg"), weight=600), *show, gap=self.e(0.6),
                   pad=(0, self.e(0.6)), h=high, bg=(self.c("bg2"), opt("xfce_panel", "opacity")), tag=tag)

    def panel_icon(self) -> int:
        """Pixels. 0 lets Xfce fill the panel."""
        opt = self.k.opt
        return opt("xfce_panel", "icon_size") or round(opt("xfce_panel", "size") * 0.75)

    def indicator(self, kind: str) -> Art:
        c = self.c("ac")

        def draw(pen, x, y, w, h):
            cx = x + w / 2
            if kind in ("DASHES", "METRO"):
                pen.fill(cx - self.e(0.75), y, self.e(1.5), self.e(0.28), c, 9)
            elif kind == "SEGMENTED":
                pen.fill(cx - self.e(0.8), y, self.e(0.65), self.e(0.28), c)
                pen.fill(cx + self.e(0.15), y, self.e(0.65), self.e(0.28), c)
            else:
                pen.fill(cx - self.e(0.21), y, self.e(0.42), self.e(0.42), c, 0 if kind == "SQUARES" else 9)
        return Art(self.e(1.6), self.e(0.42), draw)

    def topbar(self, kind: str | None = None, op: float | None = None, r: float | None = None, clock: bool = True, icons=("music", "bell", "settings"),
               spaces: int = 4, tag: str | None = None, square: bool = False) -> Box:
        """The bar at the top: workspaces, clock, status. Floating, in islands, or across the whole width."""
        k = self.k
        kind = kind or "Floating"
        op = k.op if op is None else op
        r = self.r() if r is None else r
        f = k.size["ui"]
        dot = self.e(0.98 * f)
        ws = row(*(Box(w=dot * (2.6 if i == 1 else 1), h=dot, r=2 * self.u if square else 99, bg=self.c("ac") if i == 1 else (self.c("mu"), 0.6))
                   for i in range(spaces)), gap=self.e(0.58 * f))
        px = self.em * 1.3 * f
        time_ = Live("clock", px * 9.6, px * 1.5, px=px, font=k.font["ui"], c=self.c("fg"), weight=600, date=True) if clock else None
        st = row(*(self.i(n, "fg", 1.45 * f) for n in icons), gap=self.e(1.04 * f))
        if kind in ("Islands", "Trilands"):
            ws, time_, st = (x and row(x, pad=self.e(0.3, 0.9), r=r, bg=(self.c("bg2"), op), h=self.e(2.7)) for x in (ws, time_, st))
            return row(row(ws, grow=1), time_, row(st, grow=1, just="end"), h=self.e(2.9), tag=tag)
        flat = kind in ("Mainland", "Default")
        return row(row(ws, grow=1), time_, row(st, grow=1, just="end"), h=self.e(2.9), pad=self.e(0, 1), r=0 if flat else r,
                   bg=(self.c("bg2"), op), tag=tag)

    def wall(self, *kids: Node, h: float, r: float = 8, dark: float = 0, just: str = "center", align: str = "center") -> Box:
        """A piece of the wallpaper with things on it."""
        pic, a, b = self.k.wall, self.c("bg"), C.mix(self.k.p.bg, self.k.p.accent, 0.3)

        def back(pen, x, y, w, hh):
            if pic is None:
                pen.shade(x, y, w, hh, [(0, a), (1, b)], down=True)
            else:
                pen.picture(pic, x, y, w, hh)
            if dark:
                pen.fill(x, y, w, hh, ("#000000", dark))
        return Box(*kids, col=True, h=h, r=r, clip=True, just=just, align=align, shadow=lambda pen, box: _clipped(pen, box, back))

    def bars(self, n: int, h: float = 9, grow: float = 0) -> Box:
        return Box(Live("bars", grow=1, h=self.e(h) - self.e(2), n=n, colours=[self.c(x) for x in ("rd", "yw", "gn")], gap=self.e(0.28)),
                   h=self.e(h), pad=self.e(1), grow=grow, align="stretch")


def kit(skin: Skin, em: float, u: float) -> Kit:
    """The pieces for this rice, dressed if its character is a drawn one."""
    if skin.flavor not in DRAWN:
        return Kit(skin, em, u)
    from .drawn import HAND, DrawnKit, HandKit
    return (HandKit if skin.flavor in HAND else DrawnKit)(skin, em, u)


def _with(base, theme: dict[str, str], name: Any) -> Any:
    if isinstance(name, tuple):
        return _with(base, theme, name[0]), name[1]
    if isinstance(name, str) and name.startswith("on "):
        return on(_with(base, theme, name[3:]))
    return theme.get(name) or base(name)


def _clipped(pen: Pen, b: Box, draw) -> None:
    from .pen import rounded
    pen.s.push_rounded_clip(rounded(b.x, b.y, b.pw, b.ph, b.r))
    draw(pen, b.x, b.y, b.pw, b.ph)
    pen.s.pop()


def _at(x: float, y: float):
    from .pen import point
    return point(x, y)


# --------------------------------------------------------------- the desktop
class Desktop:
    """The whole desktop in one rice: ``base`` (bar and dock) and ``wins`` (the windows, which can step aside)."""

    def __init__(self, skin: Skin) -> None:
        self.skin = skin
        k = kit(skin, WIDTH / 100, WIDTH / 100 * 0.085)
        e, u, gap = k.e, k.u, skin.gap * k.u
        term, editor = skin.part("terminal"), skin.part("editor")
        side = (skin.opt("dash_to_dock", "position") or "BOTTOM").lower()

        # ---- bar and dock
        kind = (skin.opt("openbar", "bartype") if skin.here("openbar") or skin.app is None else None) or "Floating"
        m = 0 if kind in ("Mainland", "Default") else 6 * u
        xfce = [skin.part(x) == "xfce_panel" for x in ("bar", "dock")]  # its panels lie against the edge of the screen
        m = 0 if xfce[0] else m
        bar = k.taskbar(tag="bar") if xfce[0] else k.topbar(kind, tag="bar")
        high = bar.h if xfce[0] else e(2.9)
        if xfce[1]:  # Kit's: a panel gets the colours of a drawn rice, not its frame
            side = "bottom"
            dock = Kit.dock_row(k, icons=k.panel_icon() * u / e(4.4), op=skin.opt("xfce_panel", "opacity"), indicator="NONE", r=0)
        else:
            dock = k.dock_row(upright=side in ("left", "right"))
        dock.tag = "dock"
        dx = {"left": e(1), "right": WIDTH - e(1) - dock.w}.get(side, (WIDTH - dock.w) / 2)
        dy = {"left": (HEIGHT - dock.h) / 2 + e(1.5), "right": (HEIGHT - dock.h) / 2 + e(1.5), "top": e(4)}.get(
            side, HEIGHT - dock.h - (0 if xfce[1] else 6 * u + e(0.4)))
        base = Free(WIDTH, HEIGHT, (bar, m, m, WIDTH - 2 * m, high), (dock, dx, dy, dock.w, dock.h))

        # ---- windows
        room = dock.h if xfce[1] else e(7.6 * skin.dock)
        left = right = 8 * u + gap
        top, bottom = high + e(0.5) + 12 * u + gap * 0.6, room + gap + e(0.9)
        if side in ("left", "right"):
            bottom = 12 * u + gap
            left, right = (room + e(1.4), right) if side == "left" else (left, room + e(1.4))
        elif side == "top":
            top, bottom = e(4) + room, e(2)
        between = gap * 1.7
        size, pr = 1.22, k.shell_preset()
        bar_ = k.tmux(size=1.12) if skin.ticked("tmux") or skin.app is None else None
        up = skin.opt("tmux", "position") == "top"
        c1 = col(k.term(k.prompt(pr, "fastfetch", size, term), k.fetch(size), k.prompt(pr, size=size, mid=term, live=True), mid=term, size=size,
                        head=bar_ if up else None, foot=None if up else bar_, grow=1, tag="terminal"),
                 col(k.term(k.bars(40, 7.9), title=None, pad=False, mid=term, grow=1), h=e(9.5)), gap=between, grow=1.08)
        rail = col(*(k.i(n, "ac" if not i else "mu", 1.55) for i, n in enumerate(("folder", "search", "git", "puzzle"))), align="center",
                   bg=k.c("bg2"), w=e(3.6), pad=(e(1.1), 0), gap=e(1.3))
        ide = k.win(row(rail, k.code(), align="stretch", grow=1), title=k.title("rice.py"), grow=1.45, tag="editor")
        self.editor = editor
        c2 = col(ide, k.files(grow=1, tag="icons"), gap=between, grow=1)
        wins = row(c1, c2, gap=between, align="stretch")
        self.base = Drawing(base, WIDTH, HEIGHT)
        self.wins = Drawing(Free(WIDTH, HEIGHT, (wins, left, top, WIDTH - left - right, HEIGHT - top - bottom)), WIDTH, HEIGHT)
        self.over = [sky(k, skin.sky)] if skin.sky else []  # in front of everything, also when the windows step aside
        for o in self.over:
            o.place(0, 0, WIDTH, HEIGHT)

    @property
    def hot(self) -> dict[str, tuple[float, float, float, float]]:
        return {**self.wins.hot, **self.base.hot}


def sky(k: Kit, kind: str) -> Live:
    return Live("snow") if kind == "snow" else Live("sparks", colours=[k.c(x) for x in ("yw", "rd", "gn", "bl", "mg")])


def clock(date: bool = False) -> str:
    return time.strftime("%a %-d %b  %H:%M" if date else "%H:%M")
