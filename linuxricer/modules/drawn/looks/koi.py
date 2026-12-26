"""Koi: black water, twelve kinds of fish, and neon that only exists as a reflection."""

from __future__ import annotations

import math
from typing import Callable

import cairo

from ....core import color as C
from ....core.scenes.ink import Ink, dice
from ....core.scenes.pond import KOI, Fish, soft
from .. import art
from ..kit import dress, fit, locked, moved, sign
from ..look import Bar, Bit, Cell, Cut, Hand, Key, Letters, Lock, Look, Nine, Prompt, Strip, Tones
from ..shapes import N, box
from ..signs import FILES
from ..stamp import S, put, spread, use
from ..widgets import arrow, controls

WATER, DEEP, SHALLOW, RIM, PAD, PAD2, VEIN = "#0e2a30", "#08181d", "#1d4a50", "#35d0c5", "#1f7a5a", "#14503f", "#5fc79b"
ORANGE, WHITE, BLACK, PINK, GOLD, PAPER, WOOD, WOOD2 = "#ff7a4d", "#f4f1ea", "#14181c", "#ff8fb0", "#ffd166", "#eee6d2", "#7a5238", "#53351f"
# which koi lives where, how it bends, and on which side of the leaf
LIVES = {"folder": ("kohaku", 1), "documents": ("bekko", -1), "download": ("sanke", 1), "music": ("ogon", -1), "pictures": ("tancho", 1), "videos": ("showa", -1), "projects": ("utsuri", 1), "public": ("beni", -1),
         "templates": ("midori", 1), "desktop": ("asagi", -1), "home": ("shusui", 1), "remote": ("butterfly", -1)}


def _fish(kind: str, x: float, y: float, size: float, turn: float, bend: float) -> str:
    """A koi as SVG, with its shadow."""
    ground, patches = KOI[kind]
    f, big = Fish(bend), 1.5 if kind == "butterfly" else 1.0
    veil = C.mix(ground, WHITE, 0.45) if ground != BLACK else "#4a5560"
    out = f'<path d="{soft(f.body(1.1))}" fill="{DEEP}" opacity=".55" transform="translate({x + 1.5:g} {y + 3:g}) rotate({turn:g}) scale({size:g})"/><g transform="translate({x:g} {y:g}) rotate({turn:g}) scale({size:g})">'
    for side in (-1, 1):
        out += f'<path d="{soft(f.fin(0.17, side, 0.2 * big, 0.10 * big, 0.95))}" fill="{veil}" opacity=".85"/>'
    out += f'<path d="{soft(f.tail(1.1 * big))}" fill="{veil}"/><path d="{soft(f.body(1.12))}" fill="{ground}"' + (f' stroke="{RIM}" stroke-width=".016"' if ground == BLACK else "") + "/>"
    out += "".join(f'<path d="{soft(f.patch(t, long, side, wide, 1.06))}" fill="{col}"/>' for t, long, side, wide, col in patches)
    out += "".join('<circle cx="{:.3f}" cy="{:.3f}" r=".016" fill="{}"/>'.format(*f.at(0.055, q), BLACK if ground != BLACK else WHITE) for q in (-0.75, 0.75))
    return out + "</g>"


def _leaf(x: float, y: float, r: float, cut: float) -> str:
    """A lily pad with its cut at this angle."""
    a, b = math.radians(cut - 9), math.radians(cut + 9)
    d = f"M{x} {y}L{x + math.cos(b) * r:.1f} {y + math.sin(b) * r:.1f}A{r} {r} 0 1 1 {x + math.cos(a) * r:.1f} {y + math.sin(a) * r:.1f}Z"
    veins = "".join(f"M{x + math.cos(q) * r * .3:.1f} {y + math.sin(q) * r * .3:.1f}L{x + math.cos(q) * r * .88:.1f} {y + math.sin(q) * r * .88:.1f}" for q in (math.radians(cut + 40 * i) for i in range(1, 9)))
    return f'<path d="{d}" fill="{DEEP}" opacity=".6" transform="translate(1 2.500)"/><path d="{d}" fill="{PAD}"/><path d="{veins}" stroke="{VEIN}" stroke-width="1.200" opacity=".5"/><path d="{d}" fill="none" stroke="{VEIN}" stroke-width="1.600" stroke-linejoin="round"/>'


class Koi(Look):
    """A pond for folders, lily pads for apps."""

    id, name = "koi", "Koi (twelve kinds, black water)"
    home, late = "Neon Koi Pond", "Neon Koi Pond (Light)"
    keep = frozenset({x for g, p in KOI.values() for x in (g, *(q[4] for q in p))} | {WOOD, WOOD2})
    title_size, disc, knob = 1.12, 24, 24
    key = Key("lily", "disc", "rays", line="teal", weight=1.3, nudge=(-1, 1))  # a lily pad; water
    hand = Hand(w=1.6, bars="wave", tip="arrow", lens="drop")
    letters = Letters("╭≈╮│╯≈╰│", "✕○~", "!≈✓○×", "≋", "◦", "┃┊", "\U000f023a")
    tabs, motion = "round", "smooth"
    shape = {"line": "line", "wide": 2, "big": "18px", "small": "12px", "hot": "hot", "on_hot": "on_hot", "paper": "bg_alt", "bar": "bg_alt", "on": "teal", "on_on": "on_teal", "pill": "99px"}
    cuts = (Cut((30, 30, 30, 30), (16, 16, 16, 16)), Cut((17, 30, 17, 30), (0, 0, 0, 0)))
    parts = dress("12px", "18px", side="background: linear-gradient(180deg, $bg_alt, $deep); color: $fg; border-right: 1px solid alpha($teal, 0.35);",
                  row_hover="background: alpha($teal, 0.12); border-radius: 99px;", row_on="background: linear-gradient(90deg, $hot, $hotend); color: $on_hot; font-weight: 700; border-radius: 99px;",
                  button="background: $surface; color: $fg; border: 1px solid $line; border-radius: 99px; box-shadow: none;", button_hover="background: $pick; color: $fg; border-color: $teal; box-shadow: 0 0 8px alpha($teal, 0.35);",
                  main="background: linear-gradient(90deg, $hot, $hotend); color: $on_hot; font-weight: 700; border: none; box-shadow: 0 0 12px alpha($hot, 0.3);",
                  entry="background: $well; color: $fg; border: 1px solid alpha($teal, 0.4); border-radius: 99px; box-shadow: none; outline: none;", entry_focus="border-color: $teal; box-shadow: 0 0 0 1px $teal, 0 0 12px alpha($teal, 0.35);",
                  menu="background: $bg_alt; color: $fg; border: 1px solid $teal; border-radius: 18px; box-shadow: 0 0 18px alpha($teal, 0.22); padding: 8px;",
                  item_hover="background: linear-gradient(90deg, $hot, $hotend); color: $on_hot; font-weight: 700; border-radius: 99px;", rule="background: linear-gradient(90deg, alpha($teal, 0), $teal 50%, alpha($teal, 0)); min-height: 1px;",
                  card="background: $surface; color: $fg; border: 1px solid $line; border-radius: 18px; box-shadow: none;", tab_on="background: $surface; color: $fg; font-weight: 700; box-shadow: inset 0 -3px 0 $hot; border-radius: 12px 12px 0 0;",
                  thing_hover="background: alpha($teal, 0.10); border-radius: 18px;", thing_on="background: $pick; color: $fg; box-shadow: inset 0 0 0 2px $hot; border-radius: 18px;", switch="background: $well; border: 1px solid $line; border-radius: 99px; box-shadow: none;",
                  switch_on="background: $teal;", mark_on="background: $teal; color: $on_teal; border: 1px solid $teal; box-shadow: 0 0 8px alpha($teal, 0.5);", fill="background: linear-gradient(90deg, $teal, $hot); border-radius: 99px;",
                  toast="background: $bg_alt; color: $fg; border: 1px solid $hot; border-radius: 18px; box-shadow: 0 0 18px alpha($hot, 0.3);", tip="background: $teal; color: $on_teal; border: none; border-radius: 99px; box-shadow: none; font-weight: 700;",
                  bar="background: $bg_alt; color: $fg; border: 1px solid $teal; border-radius: 16px; box-shadow: none;")
    more4 = f"""{arrow("$bg_alt", "1px solid $teal")}
.sidebar-pane .title {{ color: $hotlit; }}
gridview {{ background: radial-gradient(circle at 88% 92%, alpha($hot, 0.13), alpha($hot, 0) 34%), radial-gradient(circle at 8% 12%, alpha($teal, 0.12), alpha($teal, 0) 38%), $bg; }}
{controls(24)}"""

    def tones(self, t: Tones, c: dict[str, str], dark: bool) -> None:
        hot, teal, ink = c["accent"], c["accent2"], "#07161a"
        t.update(hot=hot, on_hot=C.best_fg(hot, "#ffffff", ink), hotend=C.mix(hot, c["yellow"] if dark else "#ffffff", 0.25), hotlit=C.ensure_contrast(hot, c["bg_alt"], 4.6), teal=teal, on_teal=C.best_fg(teal, "#ffffff", ink), teallit=C.ensure_contrast(teal, c["bg"], 4.6),
                 line=C.mix(c["border"], teal, 0.35), deep=C.mix(c["bg_alt"], teal, 0.08), well=C.mix(c["bg_alt"], "#000000", 0.4) if dark else "#ffffff", pad=C.mix(teal, "#0d5a3c", 0.55) if dark else "#4f9d76", pink=c["magenta"] if not dark else "#ff8fb0",
                 fish=C.mix(WHITE, c["bg"], 0.05 if dark else 0.0), foam=C.mix(teal, c["bg_alt"], 0.72))

    # ------------------------------------------------------------- pictures
    def window(self, t: Tones) -> Nine:
        """Waves in the old pattern, scale on scale, between two lines of neon."""
        n, e = 140, 11
        surf, k = art.sheet(n, n)
        k.box(0, 0, n, n, 15).fill(t["bg_alt"])
        k.box(0, 0, n, n, 15)
        with k.inside():
            for turn in range(4):
                with k.at(n / 2, n / 2, turn=turn * math.pi / 2):
                    with k.at(-n / 2, -n / 2):
                        k.poly((0, 0), (n, 0), (n - e, e), (e, e))
                        with k.inside():
                            for row, y in ((0, 6.0), (1, 11.5)):
                                for i in range(-1, 9):
                                    x = i * 20 + (10 if row else 0)
                                    k.dot(x, y + 4, 10).fill(t["bg_alt"])
                                    for r, a in ((9.4, 0.95), (6.4, 0.6), (3.4, 0.4)):
                                        k.dot(x, y + 4, r).stroke(t["teal"], 0.9, a * (0.75 if row else 0.6))
            for x, y in ((0, 0), (n, 0), (0, n), (n, n)):
                k.dot(x, y, 17).fill(t["bg_alt"])
                for r, col, a in ((16.5, "hot", 1), (13, "hot", 0.75), (9.5, "hot", 0.5)):
                    k.dot(x, y, r).stroke(t[col], 1.5, a)
        k.box(0.8, 0.8, n - 1.6, n - 1.6, 14.4).stroke(t["teal"], 1.6)
        k.box(e - 0.8, e - 0.8, n - 2 * e + 1.6, n - 2 * e + 1.6).stroke(t["teal"], 1.2, 0.9)
        art.hole(k, e, e, n - 2 * e, n - 2 * e)
        return Nine(art.png(surf), (80, 80, 80, 80), (40, 40, 40, 40), "round")

    inset = (11, 11, 11, 11)

    def strip(self, t: Tones) -> Strip:
        """The water line, and who swims under it."""
        w, h = 300, 21
        surf, k = art.sheet(w, h)
        k.box(0, 0, w, h).fill(t["bg"])

        def line(y: float, amp: float, n: int, at: float) -> list[tuple[float, float]]:
            return [(x, y + math.sin((x / w * n + at) * math.tau) * amp) for x in range(0, w + 1, 2)]
        k.poly((0, 0), *line(4.4, 1.5, 10, 0.0), (w, 0)).fill(t["foam"])
        k.poly((0, 0), *line(2.6, 1.3, 10, 0.3), (w, 0)).fill(t["bg_alt"])
        k.poly(*line(4.4, 1.5, 10, 0.0), close=False).stroke(t["teal"], 3.4, 0.25)
        k.poly(*line(4.4, 1.5, 10, 0.0), close=False).stroke(t["teal"], 1.3)
        for x, y, r in ((36, 11.5, 5.2), (45.5, 13.8, 3.4), (222, 11.4, 4.2), (150, 9.8, 2.8)):
            k.c.move_to(x, y)
            k.c.arc(x, y, r, 0.5, math.tau - 0.1)
            k.c.close_path()
            k.fill(t["pad"])
        for x, y, size, bend, kind in ((88, 13.2, 27, 0.35, "beni"), (182, 14.2, 21, -0.4, "tancho"), (262, 13.0, 25, 0.4, "kohaku")):
            self._swim(k, x, y, size, bend, kind)
        for x, y in ((66, 15), (70, 12), (201, 12.5), (243, 16)):
            k.dot(x, y, 1).stroke(t["teal"], 0.8, 0.8)
        return Strip(art.png(surf), w, h)

    @staticmethod
    def _swim(k: Ink, x: float, y: float, size: float, bend: float, kind: str) -> None:
        ground, patches = KOI[kind]
        f = Fish(bend)
        with k.at(x, y, size):
            for side in (-1, 1):
                k.svg(soft(f.fin(0.17, side, 0.17, 0.085, 0.95))).fill(ground, 0.6)
            k.svg(soft(f.tail())).fill(ground, 0.75)
            k.svg(soft(f.body())).fill(ground, keep=ground == WHITE)
            if ground == WHITE:
                k.stroke("#8a9aa0", 0.018, 0.7)
            for q in patches:
                k.svg(soft(f.patch(*q[:4]))).fill(q[4])

    def control(self, t: Tones, name: str, over: bool = False) -> bytes:
        """A lotus, a leaf and a ring on the water."""
        n = self.knob
        surf, k = art.sheet(n, n)
        c, col = n / 2, {"close": t["hot"], "max": t["pad"], "min": t["teal"]}[name]
        if over:
            k.glow(c, c, c, col, 0.9)
        if name == "close":
            for m, far, wide, a in ((8, 9.8, 3.4, 0.0), (6, 6.6, 2.8, 0.35)):
                for i in range(m):
                    with k.at(c, c, turn=(i + a) / m * math.tau):
                        k.svg(f"M0 0Q{far * .45} {-wide} {far} 0Q{far * .45} {wide} 0 0Z").fill(C.mix(col, "#ffffff", 0.08 + a * 0.9), keep=True)
                        k.stroke(C.mix(col, "#000000", 0.35), 0.5)
            k.dot(c, c, 4.3 if over else 2).fill(col if over else GOLD)
        elif name == "max":
            k.c.move_to(c, c)
            k.c.arc(c, c, 8.6, -0.55, math.tau - 0.95)
            k.c.close_path()
            k.fill(col, keep=True)
            k.stroke(C.mix(col, "#ffffff", 0.45), 1.1)
            for i in range(6):
                a = 0.1 + i * 0.85
                k.line(c + math.cos(a) * 2.5, c + math.sin(a) * 2.5, c + math.cos(a) * 7, c + math.sin(a) * 7).stroke(C.mix(col, "#ffffff", 0.45), 0.7, 0 if over else 0.8)
        else:
            for r, w, a in ((9, 1.0, 0.55), (6, 1.4, 0.85), (2.6, 1.6, 1)):
                k.dot(c, c, r).stroke(col, w, a)
            if over:
                k.dot(c, c, 6).fill(col)
        if over:
            q, ink = 2.7, C.best_fg(col, "#ffffff", "#07161a")
            if name == "close":
                k.line(c - q * .8, c - q * .8, c + q * .8, c + q * .8).line(c - q * .8, c + q * .8, c + q * .8, c - q * .8)
            elif name == "max":
                k.box(c - q, c - q, 2 * q, 2 * q, 1)
            else:
                k.line(c - q, c, c + q, c)
            k.round().stroke(ink, 1.6)
        return art.png(surf)

    def plate(self, t: Tones, fill: str, bar: bool) -> str:
        r = 16 if bar else 20
        teal, hot = t["teal"], t["hot"]
        out = f'<path d="{box(0.75, 0.75, N - .75, N - .75, (r,) * 4)}" fill="{fill}" stroke="{teal}" stroke-width="1.500"/>'
        if bar:
            waves = "".join(f'<circle cx="{x}" cy="{N}" r="{q}" fill="none" stroke="{teal}" stroke-width="1.100" stroke-opacity="{a}"/>' for x in (12, N - 12) for q, a in ((11, .8), (7.5, .55), (4, .4)))
            return f'<defs><clipPath id="c"><path d="{box(1.5, 1.5, N - 1.5, N - 1.5, (r - 1,) * 4)}"/></clipPath></defs>{out}<g clip-path="url(#c)">{waves}</g>'
        waves = "".join(f'<circle cx="{x}" cy="{y}" r="{r0 + 1}" fill="{fill}"/>' + "".join(f'<circle cx="{x}" cy="{y}" r="{q}" fill="none" stroke="{hot if big else teal}" stroke-width="1.200" stroke-opacity="{a}"/>' for q, a in ((r0, .9), (r0 - 4, .6), (r0 - 8, .4)) if q > 0)
                        for x, y, r0, big in ((N - 27, N + 2, 11, 0), (N + 2, N - 27, 11, 0), (27, -2, 11, 0), (-2, 27, 11, 0), (0, 0, 24, 1), (N, N, 24, 1)))
        return (f'<defs><clipPath id="c"><path d="{box(1.5, 1.5, N - 1.5, N - 1.5, (r - 1,) * 4)}"/></clipPath></defs>{out}<g clip-path="url(#c)">{waves}</g>'
                f'<path d="{box(0.75, 0.75, N - .75, N - .75, (r,) * 4)}" fill="none" stroke="{teal}" stroke-width="1.500"/>')

    # ------------------------------------------------------------- GTK 3, Xfwm4
    def gtk3(self, p, t: Tones) -> None:
        p["header"] += f" border-bottom: 2px solid {t['teal']};"

    def faces(self, t: Tones, disc: Callable[..., str]) -> tuple[dict[str, str], str]:
        return {"": disc(t["teal"], t["bg_alt"]) + f" color: {t['on_teal']};", ".close": disc(t["hot"], t["bg_alt"]) + f" color: {t['on_hot']};", ".maximize": disc(t["pad"], t["bg_alt"]) + f" color: {C.best_fg(t['pad'])};",
                ":hover": disc(GOLD, t["hot"]) + " color: #07161a;"}, t["fg"]

    def frame3(self, t: Tones) -> tuple[str, int]:
        return f"0 0 0 2px {t['teal']}, 0 0 0 5px {t['bg_alt']}, 0 0 0 6px {t['hot']}, 0 0 26px 4px alpha({t['teal']}, 0.3)", 13

    def xfwm(self, b, name: str, over: bool, down: bool) -> None:
        if name in self.known:
            b.disc({"close": "hot", "hide": "teal"}.get(name, "pad"), b.r + (1 if over else 0))
            b.sign("on_hot" if name == "close" else "on_teal" if name == "hide" else "bg", 1.6)
        else:
            b.sign("fg", 1.6)

    # ---------------------------------------------------------------- icons
    def folder(self, what: str) -> str:
        if what in FILES:
            return self._scroll(what)
        if what.startswith("trash"):
            return self._bucket(what.endswith("full"))
        kind, side = LIVES[what]
        front = "M5 32Q5 24 13 24H83Q91 24 91 32V70Q91 79 82 79H14Q5 79 5 70Z"
        x = 59 if side > 0 else 37
        # the fish swims around the leaf, its nose first
        fish = _fish(kind, 33, 53, 62, -98, -1.5) if side > 0 else _fish(kind, 63, 53, 62, -82, 1.5)
        mark = sign(what, WHITE, 5.4) if what != "folder" else "".join(f'<path d="M48 55Q{48 + math.cos(a) * 9 - math.sin(a) * 5:.1f} {55 + math.sin(a) * 9 + math.cos(a) * 5:.1f} {48 + math.cos(a) * 19:.1f} {55 + math.sin(a) * 19:.1f}Q{48 + math.cos(a) * 9 + math.sin(a) * 5:.1f} {55 + math.sin(a) * 9 - math.cos(a) * 5:.1f} 48 55Z" fill="{c}"/>'
                                                                                             for c, o in ((PINK, 0), (WHITE, .36)) for a in (o + i * math.tau / 8 for i in range(8))) + f'<circle cx="48" cy="55" r="4" fill="{GOLD}"/>'
        rings = "".join(f'<ellipse cx="{x}" cy="54" rx="{r}" ry="{r * .92:.1f}" fill="none" stroke="{RIM}" stroke-width="1" opacity="{a}"/>' for r, a in ((27, .5), (33, .35), (40, .2)))
        return (f'<defs><clipPath id="c"><path d="{front}"/></clipPath><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{SHALLOW}"/><stop offset="1" stop-color="{WATER}"/></linearGradient></defs>'
                f'<path d="M8 36V16Q8 9 15 9H34Q38 9 40 12L43 16H81Q88 16 88 23V36Z" fill="{PAD2}"/><path d="M8 24V16Q8 9 15 9H34Q38 9 40 12L43 16H81Q88 16 88 23" fill="none" stroke="{RIM}" stroke-width="1.800"/>'
                f'<path d="{front}" fill="url(#g)"/><g clip-path="url(#c)">{rings}{fish}{_leaf(x, 53, 20, 205 if side > 0 else -25)}</g><path d="{front}" fill="none" stroke="{RIM}" stroke-width="2.200"/>{moved(mark, x - 48, -2, .72)}')

    @staticmethod
    def _scroll(what: str) -> str:
        """A picture to hang on the wall and to roll up again."""
        rod = "".join(f'<path d="M15 {y}H81" stroke="{WOOD}" stroke-width="6" stroke-linecap="round"/><path d="M13 {y}h5M78 {y}h5" stroke="{GOLD}" stroke-width="6"/>' for y in (10, 76))
        page = f'<path d="M21 10H75V76H21Z" fill="{WATER}"/><path d="M21 10H75V76H21Z" fill="{RIM}" opacity=".18"/><path d="M27 19H69V68H27Z" fill="{PAPER}"/>'
        if what == "text":
            body = f'<path d="M62 25v36M53 25v28M44 25v36M35 25v20" stroke="{BLACK}" stroke-width="3.600" stroke-dasharray="6 2.500 4 2.500 8 2.500"/><path d="M32 55h7v7h-7Z" fill="{ORANGE}"/>'
        elif what == "image":
            body = _fish("kohaku", 48, 43, 42, -70, 1.1) + f'<path d="M31 60h5v5h-5Z" fill="{ORANGE}"/>'
        else:
            from ..signs import ON_PAPER
            body = f'<g transform="translate(0 {5 if what == "archive" else -6})">' + (sign("music", BLACK) if what == "audio" else f'<path d="{ON_PAPER[what]}" fill="{BLACK if what == "video" else "none"}" stroke="{BLACK}" stroke-width="4.500" stroke-linecap="round" stroke-linejoin="round"/>') + f'</g><path d="M60 59h6v6h-6Z" fill="{ORANGE}"/>'
        return page + body + rod + f'<path d="M36 8 48 -3 60 8" fill="none" stroke="{ORANGE}" stroke-width="1.800"/>'

    @staticmethod
    def _bucket(full: bool) -> str:
        """The bucket for what falls into the pond."""
        top = "".join(f'<path d="M0 -9Q8 -4 0 9Q-8 -4 0 -9Z" fill="{c}" transform="translate({x} {y}) rotate({a})"/>' for x, y, a, c in ((32, 18, -30, ORANGE), (44, 12, 20, GOLD), (56, 16, 60, "#c9472a"), (66, 20, 110, ORANGE), (50, 20, 80, GOLD), (38, 21, 160, "#c9472a"))) if full else f'<ellipse cx="48" cy="28" rx="27" ry="6" fill="{RIM}" opacity=".55"/>'
        staves = "".join(f"M{x} 29L{48 + (x - 48) * .8:.1f} 79" for x in (27, 34, 41, 48, 55, 62, 69))
        return (f'<path d="M22 27Q48 -14 74 27" fill="none" stroke="{WOOD2}" stroke-width="3.400"/><path d="M18 26H78L70 77Q48 82 26 77Z" fill="{WOOD}"/><ellipse cx="48" cy="27" rx="30" ry="8" fill="{WOOD2}"/>{top}<path d="{staves}" stroke="{WOOD2}" stroke-width="1.600"/>'
                f'<path d="M18 27Q48 41 78 27" fill="none" stroke="{WOOD}" stroke-width="3"/><path d="M20 40Q48 50 76 40M24 64Q48 72 72 64" fill="none" stroke="{GOLD}" stroke-width="3.400"/>')

    def app(self, cr: cairo.Context, s: cairo.ImageSurface, t: Callable[[str], str], seed: int) -> None:
        """A lily pad on dark water, with rings around it. Sometimes a flower, sometimes a visitor."""
        roll, m = dice(seed), S / 2
        k = Ink(cr, type("T", (), {"of": staticmethod(t)})(), keep=self.keep)  # type: ignore[arg-type]
        water, rim, vein = t(WATER), t(RIM), t(VEIN)
        g = cairo.RadialGradient(m, m - 20, 10, m, m, 92)
        g.add_color_stop_rgb(0, *C.to_rgbf(t(SHALLOW)))
        g.add_color_stop_rgb(1, *C.to_rgbf(water))
        cr.arc(m, m, 91, 0, math.tau)
        cr.set_source(g)
        cr.fill_preserve()
        use(cr, rim)
        cr.set_line_width(2.6)
        cr.stroke()
        for r, a in ((86, 0.35), (82, 0.18)):
            cr.arc(m, m, r, 0, math.tau)
            use(cr, rim, a)
            cr.set_line_width(2)
            cr.stroke()
        guest = seed % 3
        if guest == 0:
            a = roll() * math.tau
            with k.at(m + math.cos(a) * 66, m + math.sin(a) * 66, 92, turn=a + 1.5):
                f, (ground, patches) = Fish(-1.2), KOI[("beni", "kohaku", "ogon", "tancho", "sanke")[seed // 3 % 5]]
                k.svg(soft(f.tail())).fill(ground, 0.8)
                k.svg(soft(f.body())).fill(ground)
                for q in patches:
                    k.svg(soft(f.patch(*q[:4]))).fill(q[4])
        pad = (PAD, "#1a6a6a", "#2c7d4a", PAD, "#246f62")[seed % 5]
        cut = roll() * math.tau

        def leaf(r: float, dx: float = 0, dy: float = 0) -> None:
            cr.move_to(m + dx + math.cos(cut) * r * 0.55, m + dy + math.sin(cut) * r * 0.55)
            cr.arc(m + dx, m + dy, r, cut + 0.17, cut - 0.17 + math.tau)
            cr.close_path()
        leaf(76, 2, 6)
        use(cr, t(DEEP), 0.6)
        cr.fill()
        leaf(76)
        g = cairo.RadialGradient(m - 24, m - 30, 8, m, m, 80)
        g.add_color_stop_rgb(0, *C.to_rgbf(C.mix(t(pad), vein, 0.45)))
        g.add_color_stop_rgb(1, *C.to_rgbf(C.mix(t(pad), t(DEEP), 0.22)))
        cr.set_source(g)
        cr.fill_preserve()
        use(cr, vein)
        cr.set_line_width(3)
        cr.stroke()
        for i in range(1, 14):
            a = cut + i / 14 * math.tau
            cr.move_to(m + math.cos(a) * 20, m + math.sin(a) * 20)
            cr.line_to(m + math.cos(a) * 70, m + math.sin(a) * 70)
        use(cr, vein, 0.4)
        cr.set_line_width(2)
        cr.stroke()
        flat, x, y = fit(s, 84, 98)
        spread(cr, flat, x + 1, y + 3.5, 3.4, t(DEEP), 18)
        spread(cr, flat, x, y, 2.6, t(WHITE), 18)
        put(cr, flat, x, y)
        for _ in range(3):  # drops
            a, d, r = roll() * math.tau, 58 + roll() * 10, 2.4 + roll() * 2.6
            k.dot(m + math.cos(a) * d, m + math.sin(a) * d, r).fill(WHITE, 0.55)
            k.dot(m + math.cos(a) * d - r * 0.3, m + math.sin(a) * d - r * 0.3, r * 0.35).fill(WHITE)
        if guest == 1:  # a flower at the edge
            a = 0.5 + roll() * 0.7
            fx, fy = m + math.cos(a) * 62, m + math.sin(a) * 62
            col = PINK if seed % 2 else ORANGE
            for n, far, wide, mix in ((9, 27, 8.5, 0.05), (7, 18, 7, 0.45)):
                for i in range(n):
                    with k.at(fx, fy, turn=(i + mix) / n * math.tau):
                        k.svg(f"M0 0Q{far * .45} {-wide} {far} 0Q{far * .45} {wide} 0 0Z").fill(C.mix(col, WHITE, mix), keep=True)
                        k.stroke(C.mix(col, "#000000", 0.3), 1)
            k.dot(fx, fy, 5).fill(GOLD)

    # ---------------------------------------------------------------- words
    def prompt(self, nerd: bool) -> Prompt:
        return Prompt([Bit("≋ ", "teallit", bold=True), Bit("{dir}", "hotlit", bold=True)], [Bit(" ≀ ", "muted"), Bit("{branch}", "teallit")],
                      [Bit("><((°>", "hotlit", bold=True)], [Bit("><((x>", "red", bold=True)], [Bit("the heron came: {code}", "red")])

    def bar(self, c: dict[str, str], t: Tones, dark: bool, on: Callable[[str], str]) -> Bar:
        back = c["bg_alt"]
        dim = C.ensure_contrast(c["muted"], back, 4.5)
        return Bar(back, dim, "round", [Cell("≋ {session}", t["on_teal"], t["teal"], True)], [Cell("koi in the pond: {windows} ", dim), Cell("{dir}", C.ensure_contrast(t["teal"], c["surface"], 4.5), c["surface"]), Cell("{clock}", t["on_hot"], t["hot"], True)],
                   [Cell(" {n} {name} ", dim)], [Cell("{n} {name}", t["on_hot"], t["hot"], True)], Cell("feed", on(c["yellow"]), c["yellow"], True), "", True)

    ask, rofi_size = "throw something in…", 20
    rofi_field = "border: 1px; border-color: $teal; border-radius: 99px; background-color: $well;"
    rofi_on = "border-radius: 99px;"

    def rofi_title(self) -> str:
        return "鯉"

    def lock(self, k: Lock) -> list[str]:
        return locked(k, k.t["teal"], k.t["hot"], k.c["bg_alt"], 24, "the pond is quiet")
