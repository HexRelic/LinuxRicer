"""Lava and black glass: slabs of rock that split, and what shines out of the cracks."""

from __future__ import annotations

import math
from typing import Callable

import cairo

from ....core import color as C
from ....core.scenes.ink import dice
from .. import art
from ..kit import dress, fit, locked, sign
from ..look import Bar, Bit, Cell, Cut, Hand, Key, Letters, Lock, Look, Nine, Prompt, Strip, Tones
from ..shapes import N
from ..signs import FILES, ON_PAPER, SIGN, SOLID, notes
from ..stamp import S, put, spread, use
from ..widgets import arrow, controls

LAVA, CORE, EMBER, SULFUR, LAKE, ASH, ROCK, BASALT, GLASS, BONE = "#ff5a1f", "#ffd76a", "#a82c0c", "#f2b63b", "#3fb8af", "#8a7a68", "#4a3d31", "#322920", "#0b0806", "#ede3d4"
SLAB = "M4 31 15 26 46 28 82 25 92 32 90 73 83 79 13 80 5 72Z"
TAB = "M8 34 7 15 13 8 32 7 41 15 79 14 87 20 88 34Z"
# what each place is made of: the stone, its light side
STONE = {"folder": ("basalt", ROCK, "#6b5a49"), "documents": ("slate", "#48505a", "#6c7783"), "download": ("ropes", "#3a2f29", "#5a4a3f"), "music": ("columns", "#54473b", "#76654f"),
         "pictures": ("geode", "#5b5148", "#83766a"), "videos": ("glass", "#15100d", "#4d4038"), "projects": ("crust", "#2e2119", "#54402f"), "public": ("scoria", "#7e3527", "#a75341"),
         "templates": ("pumice", "#b7a995", "#d8ccba"), "desktop": ("sulfur", "#6d6146", "#8f8160"), "home": ("moss", "#4b4a3c", "#6b6a55"), "remote": ("star", "#333a40", "#59636b")}


def _melt(d: str, wide: float, solid: bool = False) -> str:
    """A line cut into the stone, full of lava."""
    j = 'stroke-linejoin="miter" stroke-linecap="square"'
    return (f'<path d="{d}" fill="{GLASS if solid else "none"}" stroke="{GLASS}" stroke-width="{wide + 4}" {j} opacity=".8"/><path d="{d}" fill="{LAVA if solid else "none"}" stroke="{LAVA}" stroke-width="{wide}" {j}/>'
            f'<path d="{d}" fill="{CORE if solid else "none"}" stroke="{CORE}" stroke-width="{0 if solid else wide * .42:.2f}" {j}/>')


def _crack(d: str, wide: float = 2.0) -> str:
    return (f'<g fill="none" stroke-linejoin="bevel"><path d="{d}" stroke="{LAVA}" stroke-width="{wide * 3.2:.1f}" opacity=".28"/><path d="{d}" stroke="{GLASS}" stroke-width="{wide + 1.6:.1f}"/><path d="{d}" stroke="{LAVA}" stroke-width="{wide}"/>'
            f'<path d="{d}" stroke="{CORE}" stroke-width="{wide * .4:.1f}"/></g>')


def _stone(kind: str, dark: str, light: str) -> str:
    """The grain of the slab, inside its outline."""
    deep = C.mix(dark, "#000000", 0.4)
    if kind == "slate":
        return "".join(f'<path d="M2 {y} 30 {y + a} 60 {y - a} 94 {y + b}" stroke="{c}" stroke-width="{w}" fill="none"/>' for y, a, b, c, w in ((36, 1, 1, light, 2), (44, -2, 0, deep, 1.6), (52, 1, 2, light, 1.4), (60, -1, 1, deep, 2), (67, 2, 0, light, 1.6), (74, 1, -1, deep, 1.6)))
    if kind == "ropes":
        return "".join(f'<path d="M{x} 82Q{x + 14} {60 - i * 3} {x + 4} 48T{x + 16} 22" stroke="{light if i % 2 else deep}" stroke-width="4.500" fill="none"/>' for i, x in enumerate(range(-8, 96, 8)))
    if kind == "columns":
        return "".join(f'<path d="M{x} 24H{x + 11}V82H{x}Z" fill="{(dark, light, deep)[i % 3]}"/><path d="M{x} {26 + i % 3 * 3}l5.500-3 5.500 3-5.500 3Z" fill="{C.mix(light, BONE, .25)}"/><path d="M{x} {48 + i * 7 % 19}h11" stroke="{deep}" stroke-width="1.200"/>' for i, x in enumerate(range(2, 94, 11)))
    if kind == "geode":
        teeth = "".join(f'<path d="M48 54 {48 + math.cos(a) * 37:.1f} {54 + math.sin(a) * 23:.1f} {48 + math.cos(a + .3) * 37:.1f} {54 + math.sin(a + .3) * 23:.1f}Z" fill="{("#967fd6", "#6f58b4", "#c3b3f0", "#5a459c")[i % 4]}"/>' for i, a in enumerate(q * 0.2991 for q in range(21)))
        return f'<ellipse cx="48" cy="54" rx="38" ry="24" fill="{BONE}"/>{teeth}<ellipse cx="48" cy="54" rx="22" ry="13" fill="#2b1f4d"/>'
    if kind == "glass":
        return f'<path d="M2 24 40 27 20 52 3 46Z" fill="{light}" opacity=".9"/><path d="M40 27 20 52 34 60 62 30Z" fill="#2a221d"/><path d="M62 30 94 24 92 50 70 44Z" fill="#241c18"/><path d="M94 50 70 44 58 66 84 82Z" fill="{light}" opacity=".45"/><path d="M8 32 34 29 16 47" stroke="{BONE}" stroke-width="1.400" fill="none" opacity=".7"/>'
    if kind == "crust":
        plates = ("M4 30 28 27 34 40 18 47 4 42Z", "M31 27 58 27 60 36 48 42 37 38Z", "M62 26 92 27 91 44 74 45 63 36Z", "M4 45 17 50 20 64 5 68Z", "M23 68 40 68 42 82 8 82 7 72Z", "M46 68 68 66 74 82 45 82Z", "M72 64 76 48 92 47 90 80 78 80Z")
        return f'<path d="M0 20H96V84H0Z" fill="{LAVA}"/><path d="M14 40Q48 30 84 44T50 72Q20 70 14 40Z" fill="{CORE}"/>' + "".join(f'<path d="{p}" fill="{dark}" stroke="{EMBER}" stroke-width="1.500"/>' for p in plates)
    if kind in ("scoria", "pumice"):
        roll = dice(9 if kind == "scoria" else 4)
        return "".join(f'<ellipse cx="{4 + roll() * 88:.1f}" cy="{27 + roll() * 52:.1f}" rx="{1.2 + roll() * 3:.1f}" ry="{1 + roll() * 2:.1f}" fill="{deep if i % 4 else light}" opacity=".75"/>' for i in range(52))
    if kind == "sulfur":
        return "".join(f'<path d="M{x} {y}l{q} -{q * 1.5:.1f} {q * .8:.1f} {q:.1f} {q * .2:.1f} {q * 1.3:.1f}Z" fill="{(SULFUR, "#ffe07a", "#c58a1c")[i % 3]}"/>' for i, (x, y, q) in enumerate(((4, 78, 9), (12, 80, 7), (20, 80, 5), (3, 66, 5), (74, 80, 8), (82, 78, 10), (84, 64, 6), (8, 32, 4), (80, 34, 6), (87, 36, 4), (66, 80, 5))))
    if kind == "moss":
        return (f'<path d="M2 22H94V34Q88 42 82 35T70 37 58 34 48 38 38 34 26 39 15 35 2 42Z" fill="#6f8f3a"/><path d="M2 22H94V29Q80 35 66 29T38 30 2 33Z" fill="#94b552"/>'
                f'<path d="M80 34v-8M80 29q-4-1-5-4 4 0 5 4" stroke="#6f8f3a" stroke-width="1.600" fill="none"/>')
    if kind == "star":
        roll = dice(21)
        return "".join(f'<path d="M{4 + roll() * 86:.1f} {28 + roll() * 48:.1f}l3-2 3 2-2 3.500h-3Z" fill="{("#9fd37a", "#6fae58", "#c9eda0", "#8b98a2")[i % 4]}"/>' for i in range(20))
    return f'<path d="M4 31 30 44 24 60 4 58ZM46 28 60 42 92 36V26Z" fill="{light}" opacity=".45"/><path d="M24 60 40 80H8L4 60ZM62 42 92 50V74L74 60Z" fill="{deep}" opacity=".5"/>'


CRACKS = {"folder": ("M15 26 24 38 20 47 30 55 27 64 36 71 33 80", "M92 47 79 50 74 43 66 46"), "documents": ("M82 25 77 37 81 46 75 58 79 79",), "download": ("M5 40 16 43 22 38 30 42",), "music": ("M4 70 18 66 30 71",), "videos": ("M92 34 80 41 82 52 74 60",),
          "public": ("M12 27 17 39 12 49 20 58",), "templates": ("M90 66 78 63 73 70 62 68",), "desktop": ("M4 50 14 47 20 53 28 50",), "home": ("M90 60 80 58 76 66 66 71",), "remote": ("M70 26 74 36 86 42 91 55",)}


class Lava(Look):
    """Slabs for folders, volcanic glass for apps."""

    id, name = "lava", "Lava and black glass (split rock)"
    home, late = "Volcanic", "Volcanic (Light)"
    keep = frozenset({"#967fd6", "#6f58b4", "#c3b3f0", "#5a459c", "#2b1f4d", "#6f8f3a", "#94b552", "#9fd37a", "#6fae58", "#c9eda0"})
    title_size, disc, knob = 1.15, 23, 24
    key = Key("rock", trim="crack", line="hot", weight=1.2)  # a stone that glows where it splits; scratched
    hand = Hand("jagged", 1.9, False, bars="zigzag", tip="dart", dot="diamond")
    letters = Letters("◢━◣┃◤━◥┃", "✕▲▬", "!▲✓△×", "▲", "◆", "█░", "\U000f1a83")
    tabs, motion = "slant", "smooth"
    shape = {"line": "line", "wide": 2, "big": "4px", "small": "3px", "hot": "hot", "on_hot": "on_hot", "paper": "bg_alt", "bar": "bg_alt", "on": "hot", "on_on": "on_hot"}
    cuts = (Cut((30, 30, 30, 30), (16, 16, 16, 16)), Cut((15, 26, 15, 26), (0, 0, 0, 0)))
    parts = dress("3px", "4px", side="background: linear-gradient(200deg, $bg_alt, $bg_alt 70%, $warm); color: $fg; border-right: 1px solid $line;",
                  row_on="background: linear-gradient(90deg, $hot 0, $hot 70%, $corelit); color: $on_hot; font-weight: 700; border-radius: 3px;",
                  button="background: linear-gradient(160deg, $facet, $surface 45%, $shade); color: $fg; border: 1px solid $line; border-radius: 3px; box-shadow: none;",
                  button_hover="background: linear-gradient(160deg, $facet, $surface 40%, $warm); color: $fg; border-color: $hot; box-shadow: 0 0 8px alpha($hot, 0.35);",
                  main="background: linear-gradient(160deg, $corelit, $hot 40%, $hot); color: $on_hot; font-weight: 700; border: 1px solid $ember;",
                  item_hover="background: linear-gradient(90deg, $hot 0, $hot 70%, $corelit); color: $on_hot; font-weight: 700; border-radius: 3px;",
                  menu="+ box-shadow: 0 0 16px alpha($hot, 0.25);", rule="background: linear-gradient(90deg, $ember, $hot 30%, $core 50%, $hot 70%, $ember); min-height: 1px;",
                  card="background: linear-gradient(170deg, $facet, $surface 30%); color: $fg; border: 1px solid $line; border-radius: 4px; box-shadow: none;",
                  tab_on="background: $surface; color: $fg; font-weight: 700; box-shadow: inset 0 -3px 0 $hot, inset 0 -4px 0 $core; border-radius: 3px 3px 0 0;",
                  fill="background: linear-gradient(90deg, $ember, $hot 60%, $core); border-radius: 99px;", switch="background: $well; border: 1px solid $line; border-radius: 4px; box-shadow: none;",
                  switch_on="background: linear-gradient(90deg, $ember, $hot);", knob="background: linear-gradient(150deg, $facet, $shade); border: 1px solid $line; border-radius: 3px; box-shadow: none; outline: none;",
                  mark="background: $well; border: 1px solid $line; border-radius: 3px; box-shadow: none;", tip="background: $sulfur; color: $on_sulfur; border: none; border-radius: 3px; box-shadow: none; font-weight: 700;")
    more4 = f"""{arrow("$bg_alt", "1px solid $line")}
.sidebar-pane .title {{ color: $hotlit; }}
gridview {{ background: radial-gradient(ellipse at 50% 108%, alpha($hot, 0.30), alpha($hot, 0) 48%), $bg; }}
{controls(24)}"""

    def tones(self, t: Tones, c: dict[str, str], dark: bool) -> None:
        hot, sul = c["accent"], c["yellow"] if dark else C.lit(c["yellow"], 0.55)
        t.update(hot=hot, on_hot=C.best_fg(hot, "#ffffff", "#1a0a04"), hotlit=C.ensure_contrast(hot, c["bg_alt"], 4.6), core=C.lit(C.mix(hot, "#ffe08a", 0.75), 0.72), corelit=C.mix(hot, "#ffd76a", 0.3), ember=C.mix(hot, "#1a0a04", 0.35),
                 line=C.mix(c["border"], hot, 0.25), sulfur=sul, on_sulfur=C.best_fg(sul, "#ffffff", "#1a0a04"), lake=c["cyan"], well=C.mix(c["bg_alt"], "#000000", 0.35) if dark else "#fffaf0", sullit=C.ensure_contrast(sul, c["bg_alt"], 4.5), warm=C.mix(c["bg_alt"], hot, 0.16),
                 facet=C.mix(c["surface"], "#ffffff", 0.10 if dark else 0.5), shade=C.mix(c["surface"], "#000000", 0.22 if dark else 0.08), rock=C.mix(c["surface"], "#ffffff", 0.08) if dark else "#6f6152", rocklit=C.mix(c["surface"], "#ffffff", 0.24) if dark else "#93836f",
                 rockdark=C.mix(c["bg_alt"], "#000000", 0.3) if dark else "#4b3f34",
                 lakelit=C.ensure_contrast(c["cyan"], c["bg"], 4.5))

    # ------------------------------------------------------------- pictures
    def window(self, t: Tones) -> Nine:
        """Hewn stone, with one long crack going round."""
        n, e = 136, 11
        surf, k = art.sheet(n, n)
        k.poly((0, 5), (5, 0), (n - 9, 0), (n, 7), (n, n - 6), (n - 5, n), (8, n), (0, n - 8)).fill(t["rockdark"])
        k.poly((1.4, 6), (6, 1.4), (n - 9, 1.4), (n - 1.4, 8), (n - 1.4, n - 7), (n - 6, n - 1.4), (9, n - 1.4), (1.4, n - 9)).fill(t["rock"])
        for turn in range(4):
            with k.at(n / 2, n / 2, turn=turn * math.pi / 2):
                with k.at(-n / 2, -n / 2):
                    for i, x in enumerate(range(18, 118, 16)):  # facets
                        k.poly((x, 1.4), (x + 9, 1.4), (x + 5, 5.2)).fill(t["rocklit"], 0.8)
                        k.poly((x + 8, e), (x + 16, e), (x + 11, 6.4)).fill(t["rockdark"], 0.75)
                    zig = [(4, 5.4), (10, 7.8), (16, 4.4), (22, 6.8), (28, 4.8), *((36 + i * 8, (5.0, 7.6)[i % 2]) for i in range(8)), (100, 5.0), (106, 7.4), (112, 4.6), (119, 7.6), (126, 5.2), (n - 5.4, 6)]
                    for col, wide, a in ((t["hot"], 5, 0.25), (t["rockdark"], 2.8, 1), (t["hot"], 1.7, 1), (t["core"], 0.7, 1)):
                        k.poly(*zig, close=False).stroke(col, wide, a)
        for x, y, q in ((6.6, 6.6, 1), (n - 6.6, n - 6.6, 1), (n - 6.6, 6.6, 0.8), (6.6, n - 6.6, 0.8)):
            k.glow(x, y, 9 * q, t["hot"], 0.7)
            k.poly((x - 3.6 * q, y - 1), (x, y - 3.8 * q), (x + 3.4 * q, y - 1.6), (x + 2.6 * q, y + 3 * q), (x - 2.4 * q, y + 3.4 * q)).fill(t["hot"])
            k.dot(x, y, 1.6 * q).fill(t["core"])
        art.hole(k, e, e, n - 2 * e, n - 2 * e)
        return Nine(art.png(surf), (72, 72, 72, 72), (36, 36, 36, 36), "round")

    inset = (11, 11, 11, 11)

    def strip(self, t: Tones) -> Strip:
        """The ends of basalt columns, and the glow above them."""
        w, h = 240, 19
        surf, k = art.sheet(w, h)
        k.box(0, 0, w, h).fill(t["bg"])
        long = (12, 8, 14, 10, 6, 11, 15, 9, 7, 13, 10, 5, 12, 16, 8, 11)
        q = w / len(long)
        for i, y in enumerate(long):
            x = i * q
            k.poly((x, 0), (x + q, 0), (x + q, y), (x + q * 0.72, y + 2.6), (x + q * 0.28, y + 2.6), (x, y)).fill(t["rock"])
            k.poly((x, 0), (x + q * 0.28, 0), (x + q * 0.28, y + 2.6), (x, y)).fill(t["rocklit"])
            k.poly((x + q * 0.72, 0), (x + q, 0), (x + q, y), (x + q * 0.72, y + 2.6)).fill(t["rockdark"])
        k.shade(cairo.LinearGradient(0, 0, 0, 9), [(0, t["hot"], 0.75), (1, t["hot"], 0)])
        k.c.rectangle(0, 0, w, 9)
        k.c.fill()
        for i in range(0, 16, 3):
            k.line(i * q, 1.5, i * q, min(long[i], long[i - 1]) - 1).stroke(t["hot"], 1.5)
        k.box(0, 0, w, 2.2).fill(t["hot"])
        k.box(0, 0, w, 0.9).fill(t["core"])
        return Strip(art.png(surf), w, h)

    def control(self, t: Tones, name: str, over: bool = False) -> bytes:
        """Three craters from above: one with lava, one with a lake, one with sulfur."""
        n = self.knob
        surf, k = art.sheet(n, n)
        c, col, core = n / 2, *{"close": (t["hot"], t["core"]), "max": (t["lake"], C.mix(t["lake"], "#ffffff", 0.6)), "min": (t["sulfur"], C.mix(t["sulfur"], "#ffffff", 0.6))}[name]
        if over:
            k.glow(c, c, c, col, 1)

        def rim(r: float, seed: int) -> None:
            roll = dice(seed)
            k.poly(*((c + math.cos(i / 9 * math.tau) * r * (0.92 + roll() * 0.16), c + math.sin(i / 9 * math.tau) * r * (0.92 + roll() * 0.16)) for i in range(9)))
        s = {"close": 3, "max": 8, "min": 14}[name]
        rim(9.6, s)
        k.fill(t["rockdark"])
        rim(8.4, s)
        k.fill(t["rocklit"])
        rim(6.6 + over, s + 1)
        k.fill(t["rockdark"])
        rim(5.7 + over, s + 1)
        k.fill(col)
        if not over:
            rim(2.9, s + 2)
            k.fill(core)
            return art.png(surf)
        q, ink = 2.8, C.best_fg(col, "#ffffff", "#1a0a04")
        if name == "close":
            k.line(c - q, c - q, c + q, c + q).line(c - q, c + q, c + q, c - q)
        elif name == "max":
            k.box(c - q, c - q, 2 * q, 2 * q)
        else:
            k.line(c - q - 0.4, c + 0.5, c + q + 0.4, c + 0.5)
        k.stroke(ink, 1.7)
        return art.png(surf)

    def plate(self, t: Tones, fill: str, bar: bool) -> str:
        a, b = (7, 12) if bar else (10, 16)

        def slab(i: float) -> str:
            return f"M{i} {a}L{a} {i}H{N - b}L{N - i} {b}V{N - a}L{N - a} {N - i}H{b}L{i} {N - b}Z"
        out = f'<path d="{slab(.5)}" fill="{t["rockdark"]}"/><path d="{slab(1.5)}" fill="{t["line"]}"/><path d="{slab(3)}" fill="{fill}"/>'
        d = f"M{N - b} 1.500 {N - b + 2} 6 {N - 7} 8 {N - 5} 13" if bar else f"M{N - 26} 2 {N - 22} 7 {N - 15} 6 {N - 13} 13 {N - 6} 15 {N - 7} 22 {N - 2} 27"
        e = f"M{b} {N - 1.5} {b - 2} {N - 6} 7 {N - 8} 5 {N - 13}" if bar else f"M26 {N - 2} 22 {N - 7} 15 {N - 6} 13 {N - 13} 6 {N - 15} 7 {N - 22} 2 {N - 27}"
        return out + "".join(f'<path d="{p}" fill="none" stroke="{t[c]}" stroke-width="{w}" stroke-linejoin="bevel"/>' for p in (d, e) for c, w in (("hot", 2.6), ("core", 1)))

    # ------------------------------------------------------------- GTK 3, Xfwm4
    def gtk3(self, p, t: Tones) -> None:
        p["header"] += f" border-bottom: 3px solid {t['hot']};"

    def faces(self, t: Tones, disc: Callable[..., str]) -> tuple[dict[str, str], str]:
        return {"": disc(t["sulfur"], t["rock"]), ".close": disc(t["hot"], t["rock"]), ".maximize": disc(t["lake"], t["rock"]), ":hover": f"color: {t['on_sulfur']};"}, "rgba(0, 0, 0, 0)"

    def frame3(self, t: Tones) -> tuple[str, int]:
        return f"0 0 0 1px {t['rockdark']}, 0 0 0 4px {t['rock']}, 0 0 0 5px {t['hot']}, 0 0 0 7px {t['rock']}, 0 0 26px 4px alpha({t['hot']}, 0.35)", 3

    def xfwm(self, b, name: str, over: bool, down: bool) -> None:
        if name in self.known:
            b.disc("rocklit")
            b.disc({"close": "hot", "hide": "sulfur"}.get(name, "lake"), b.r - 2.2)
            if over or down:
                b.sign("on_sulfur", 1.8)
        else:
            b.sign("fg", 1.6)

    # ---------------------------------------------------------------- icons
    def folder(self, what: str) -> str:
        if what in FILES:
            return self._tablet(what)
        if what.startswith("trash"):
            return self._crater(what.endswith("full"))
        kind, dark, light = STONE[what]
        rim = C.mix(dark, "#000000", 0.55)
        if what == "folder":  # a mountain that is awake
            mark = f'<path d="M31 69 44 47h8l13 22Z" fill="{GLASS}" stroke="{GLASS}" stroke-width="4"/><path d="M31 69 44 47h8l13 22Z" fill="{LAVA}"/><path d="M44 47h8l3 5-4 3-2-2-3 5-5-5Z" fill="{CORE}"/>'
        elif what in ("music", "public", "pictures"):
            back = {"music": notes(GLASS).replace('rx="5.5" ry="4.2"', 'rx="7.5" ry="6.2"'), "public": "".join(f'<circle cx="{x}" cy="{y}" r="7.500" fill="{GLASS}"/>' for x, y in ((37, 55), (59, 45), (59, 65))), "pictures": f'<circle cx="60" cy="45" r="6" fill="{GLASS}"/>'}[what]
            mark = f'<path d="{SIGN[what]}" fill="{GLASS if what in SOLID else "none"}" stroke="{GLASS}" stroke-width="8" stroke-linejoin="round"/>{back}{sign(what, LAVA, 4.4, "square")}<path d="{SIGN[what]}" fill="{CORE if what in SOLID else "none"}" stroke="{CORE}" stroke-width="{0 if what in SOLID else 1.6}"/>'
        else:
            mark = _melt(SIGN[what], 4, what in SOLID)
        return (f'<defs><clipPath id="c"><path d="{SLAB}"/></clipPath><radialGradient id="g" cx=".5" cy=".55" r=".5"><stop offset="0" stop-color="{LAVA}" stop-opacity=".45"/><stop offset="1" stop-color="{LAVA}" stop-opacity="0"/></radialGradient></defs>'
                f'<path d="{TAB}" fill="{C.mix(dark, "#000000", .3)}" stroke="{rim}" stroke-width="1.600"/><path d="M13 8 32 7 41 15 79 14" fill="none" stroke="{light}" stroke-width="1.800"/><path d="M9 29 88 28" stroke="{LAVA}" stroke-width="3"/><path d="M10 28 87 27" stroke="{CORE}" stroke-width="1"/>'
                f'<path d="{SLAB}" fill="{dark}"/><g clip-path="url(#c)">{_stone(kind, dark, light)}<path d="M4 25H92V80H4Z" fill="url(#g)"/>{"".join(_crack(d) for d in CRACKS.get(what, ()))}</g>'
                f'<path d="{SLAB}" fill="none" stroke="{rim}" stroke-width="2"/><path d="M5 32 15 27 46 29 82 26 91 32" fill="none" stroke="{light}" stroke-width="1.600"/>{mark}')

    @staticmethod
    def _tablet(what: str) -> str:
        """A core from a drill: what the mountain wrote down."""
        body = "M24 8 33 4 70 6 75 13 74 73 67 79 27 78 21 71Z"
        page = f'<path d="{body}" fill="{ROCK}"/><path d="M24 8 33 4 70 6 60 14 30 13Z" fill="#6b5a49"/><path d="M75 13 74 73 67 79 63 70 64 20 60 14 70 6Z" fill="{BASALT}"/><path d="{body}" fill="none" stroke="{GLASS}" stroke-width="2"/>'
        if what == "text":
            return page + "".join(_melt(d, 2.2) for d in ("M31 24h27", "M31 34h22", "M31 44h27", "M31 54h17", "M31 64h24"))
        if what == "image":
            return page + f'<path d="M29 20H60V62H29Z" fill="{GLASS}"/><path d="M29 62 42 36 47 36 60 62Z" fill="{BASALT}"/><path d="M42 36h5l3 7-3 5-2-3-3 6-3-7Z" fill="{LAVA}"/><path d="M44 34q-6-4-1-7t4-6" stroke="{ASH}" stroke-width="3" fill="none"/><circle cx="54" cy="27" r="3" fill="{SULFUR}"/>'
        d = ON_PAPER[what]
        x = f'<g transform="translate(-3 {-2 if what == "archive" else -12})">'
        return page + x + (_melt(d, 3.6, what == "video") if what != "audio" else f'<path d="{d}" fill="none" stroke="{GLASS}" stroke-width="8"/>{notes(GLASS)}{sign("music", LAVA, 4)}') + "</g>"

    @staticmethod
    def _crater(full: bool) -> str:
        smoke = f'<path d="M40 24q-9-6-2-13t-1-13q14 3 10 12 9-7 6-13 13 7 5 15t-3 14Z" fill="{ASH}"/><path d="M43 26q-5-6 1-10 3 4 4-3 8 6 5 13Z" fill="{CORE}"/>' if full else ""
        lake = (LAVA, CORE) if full else ("#2a221c", "#3c3128")
        return (f'{smoke}<path d="M8 80 27 34 33 27H64L70 34 88 80Z" fill="{ROCK}" stroke="{GLASS}" stroke-width="2" stroke-linejoin="round"/><path d="M64 27 70 34 88 80H62L58 40Z" fill="{BASALT}"/><ellipse cx="48.500" cy="30" rx="20" ry="6.500" fill="#6b5a49"/><ellipse cx="48.500" cy="30.500" rx="16" ry="4.600" fill="{lake[0]}"/>'
                f'<ellipse cx="46" cy="30" rx="8" ry="2.200" fill="{lake[1]}"/>' + (_crack("M40 35 36 46 41 54 33 66 36 80", 2.6) + _crack("M58 35 60 48 56 56 63 68", 2) if full else f'<path d="M40 36 34 52M56 36 60 56" stroke="{BASALT}" stroke-width="2.500"/>'))

    def app(self, cr: cairo.Context, s: cairo.ImageSurface, t: Callable[[str], str], seed: int) -> None:
        """A shard of obsidian. The logo lies on its polished face, and the edges it broke along still glow."""
        roll, m = dice(seed), S / 2
        glass = t((GLASS, "#1d0f08", GLASS, "#0c1210", "#120d14", GLASS)[seed % 6])
        lava, core = t(LAVA), t(CORE)
        n = 9
        out = [(m + math.cos((i + roll() * 0.45) / n * math.tau - 1.7) * 86 * (0.9 + roll() * 0.13), m + math.sin((i + roll() * 0.45) / n * math.tau - 1.7) * 86 * (0.9 + roll() * 0.13)) for i in range(n)]
        inner = [(m + (x - m) * (0.70 + roll() * 0.08), m + (y - m) * (0.70 + roll() * 0.08)) for x, y in out]

        def path(pts) -> None:
            for i, p in enumerate(pts):
                (cr.line_to if i else cr.move_to)(*p)
            cr.close_path()
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        for w, a in ((16, 0.16), (10, 0.25)):
            path(out)
            use(cr, lava, a)
            cr.set_line_width(w)
            cr.stroke()
        path(out)
        use(cr, glass)
        cr.fill()
        for i in range(n):  # each edge is a facet with a light of its own
            a, b, c, d = out[i], out[(i + 1) % n], inner[(i + 1) % n], inner[i]
            up = -math.sin((i + 0.5) / n * math.tau - 1.7) * 0.6 - math.cos((i + 0.5) / n * math.tau - 1.7) * 0.4
            path((a, b, c, d))
            use(cr, C.mix(glass, t(BONE), 0.12 + 0.34 * max(0, up)) if up > 0 else C.mix(glass, lava, 0.10 - 0.42 * up))
            cr.fill()
        path(inner)
        g = cairo.LinearGradient(40, 30, 150, 170)
        g.add_color_stop_rgb(0, *C.to_rgbf(C.mix(glass, t(BONE), 0.24)))
        g.add_color_stop_rgb(0.45, *C.to_rgbf(C.mix(glass, t(BONE), 0.06)))
        g.add_color_stop_rgb(1, *C.to_rgbf(C.mix(glass, lava, 0.30)))
        cr.set_source(g)
        cr.fill()
        if seed % 6 in (0, 2):  # snowflake obsidian
            use(cr, t(BONE), 0.30)
            for _ in range(9):
                a, d, q = roll() * math.tau, 62 + roll() * 16, 2 + roll() * 4
                for j in range(5):
                    b = j / 5 * math.tau
                    cr.move_to(m + math.cos(a) * d, m + math.sin(a) * d)
                    cr.line_to(m + math.cos(a) * d + math.cos(b) * q, m + math.sin(a) * d + math.sin(b) * q)
            cr.set_line_width(1.6)
            cr.stroke()
        for start in (int(n * 0.35), int(n * 0.62)):  # cracks from the edge
            (x, y), pts = out[start % n], []
            pts.append((x, y))
            for _ in range(4):
                x, y = x + (m - x) * 0.13 + (roll() - 0.5) * 18, y + (m - y) * 0.13 + (roll() - 0.5) * 18
                pts.append((x, y))
            for col, w in ((lava, 5.5), (core, 2)):
                for i, p in enumerate(pts):
                    (cr.line_to if i else cr.move_to)(*p)
                use(cr, col)
                cr.set_line_width(w)
                cr.stroke()
        path(out)
        use(cr, lava)
        cr.set_line_width(3)
        cr.stroke()
        flat, x, y = fit(s, 88, 100)
        glow = cairo.RadialGradient(m, m, 10, m, m, 66)
        glow.add_color_stop_rgba(0, *C.to_rgbf(lava), 0.42)
        glow.add_color_stop_rgba(1, *C.to_rgbf(lava), 0)
        cr.set_source(glow)
        cr.arc(m, m, 66, 0, math.tau)
        cr.fill()
        spread(cr, flat, x, y + 2, 4.6, "#000000", 20)
        spread(cr, flat, x, y, 2.4, t(BONE), 18)
        put(cr, flat, x, y)

    # ---------------------------------------------------------------- words
    def prompt(self, nerd: bool) -> Prompt:
        return Prompt([Bit("◢◣ ", "hotlit"), Bit("{dir}", "hotlit", bold=True)], [Bit(" ╱ ", "muted"), Bit("{branch}", "lakelit", bold=True)],
                      [Bit("▲", "lakelit", bold=True)], [Bit("▲", "red", bold=True)], [Bit(" ERUPTION ", "on_hot", "hot", True), Bit(" code {code}", "red")])

    def bar(self, c: dict[str, str], t: Tones, dark: bool, on: Callable[[str], str]) -> Bar:
        back = c["bg_alt"]
        dim = C.ensure_contrast(c["muted"], back, 4.5)
        return Bar(back, dim, "slant", [Cell(" ◢◣ {session} ", t["on_hot"], t["hot"], True), Cell("", t["core"], t["core"]), Cell("", t["ember"], t["ember"])],
                   [Cell("vents open: {windows} ", dim), Cell("", t["ember"], t["ember"]), Cell(" {dir} ", c["fg"], c["surface"]), Cell(" {clock} ", t["on_sulfur"], t["sulfur"], True)],
                   [Cell(" {n} {name} ", dim)], [Cell(" {n} {name} ", c["fg"], C.mix(back, t["hot"], 0.32), True)], Cell(" DRILL ", on(t["lake"]), t["lake"], True))

    ask, rofi_size = "dig for…", 22
    rofi_field = "border: 0 0 2px 0; border-color: $hot; background-color: $well;"
    rofi_on = "border: 0 0 0 5px; border-color: $core;"

    def rofi_title(self) -> str:
        return "Below the crust"

    def lock(self, k: Lock) -> list[str]:
        t = k.t
        return [*locked(k, t["sulfur"], t["hot"], k.c["bg_alt"], 4, "alert level: asleep"), k.shape(600, 5, 0, -124, k.rgb(t["hot"]), k.rgb(t["hot"]), 0, thick=0), k.shape(600, 2, 0, -124, k.rgb(t["core"]), k.rgb(t["core"]), 0, thick=0)]
