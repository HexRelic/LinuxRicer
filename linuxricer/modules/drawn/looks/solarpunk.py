"""Solarpunk: a glasshouse somebody lives in. Lead lines and coloured glass, solar cells, and plants that have found every edge."""

from __future__ import annotations

import math
from typing import Callable

import cairo

from ....core import color as C
from ....core.scenes.ink import dice
from .. import art
from ..look import Bar, Bit, Cell, Cut, Hand, Key, Letters, Lock, Look, Nine, Parts, Prompt, Strip, Tones
from ..shapes import N, box
from ..signs import FILES, ON_PAPER, SIGN, SOLID, notes
from ..stamp import S, is_tile, put, rounded, spread, surface, use
from ..widgets import arrow, controls

SUN, TEAL, LEAF, SAGE, FOREST, CLAY, ROSE, LILAC, SKY, CREAM = "#f1bd4f", "#83d9cf", "#94d47c", "#5fa564", "#1d4b37", "#f08a72", "#e58aa0", "#d1a7d8", "#8bbdd4", "#f0f5e7"
LEAD, CELL, CELL2, POT, POT2, SOIL = "#22382d", "#1f4e6b", "#2f7390", "#c9724b", "#98502f", "#4a3226"


def _leaf(x: float, y: float, long: float, turn: float, col: str, fat: float = 0.36, vein: bool = True) -> str:
    """From its stalk at (x, y), ``turn`` degrees from straight up."""
    w = long * fat
    dark = C.mix(col, "#0d2018", 0.35)
    return (f'<g transform="translate({x} {y}) rotate({turn})"><path d="M0 0C{-w} {-long * .3} {-w} {-long * .7} 0 {-long}C{w} {-long * .7} {w} {-long * .3} 0 0Z" fill="{col}"/>'
            f'<path d="M0 0C{w} {-long * .3} {w} {-long * .7} 0 {-long}Z" fill="{dark}" opacity=".45"/>' + (f'<path d="M0 0V{-long * .86:.1f}" stroke="{dark}" stroke-width="1"/>' if vein and long > 9 else "") + "</g>")


def _flower(x: float, y: float, r: float, petal: str, heart: str, n: int = 8) -> str:
    return "".join(f'<ellipse cx="{x}" cy="{y - r * .62:.1f}" rx="{r * .3:.1f}" ry="{r * .46:.1f}" fill="{petal}" transform="rotate({i * 360 / n:.0f} {x} {y})"/>' for i in range(n)) + f'<circle cx="{x}" cy="{y}" r="{r * .36:.1f}" fill="{heart}"/>'


def _stem(d: str, w: float = 2.2) -> str:
    return f'<path d="{d}" fill="none" stroke="#4c8a55" stroke-width="{w}" stroke-linecap="round"/>'


# What grows behind each folder
PLANTS = {
    "folder": lambda: _leaf(40, 30, 27, -32, SAGE) + _leaf(57, 30, 27, 30, SAGE) + _leaf(48, 32, 33, -2, LEAF) + _leaf(28, 31, 19, -58, LEAF) + _leaf(69, 31, 19, 56, LEAF),
    "documents": lambda: _stem("M34 32Q32 18 22 10") + _stem("M50 32Q50 14 46 4") + _stem("M62 32Q66 18 76 12") + "".join(_leaf(x, y, 9, a, LEAF, .42, False) for x, y, a in (
        (32, 24, -95), (30, 19, 40), (26, 14, -110), (24, 11, 10), (22, 10, -60), (50, 23, -80), (50, 20, 70), (49, 13, -70), (48, 10, 60), (46, 5, -15), (64, 25, 100), (67, 20, -30), (71, 15, 110), (74, 12, -10), (76, 12, 60))),
    "download": lambda: _stem("M48 32V6", 2.6) + _leaf(48, 28, 20, -62, SAGE) + _leaf(48, 28, 20, 62, SAGE) + _leaf(48, 18, 16, -48, LEAF) + _leaf(48, 18, 16, 48, LEAF) + _leaf(48, 8, 12, 0, LEAF),  # it is raining down on it
    "music": lambda: "".join(_stem(f"M{x} 32Q{x + d} 20 {x + d * 1.4} 10") + f'<path d="M{x + d * 1.4 - 6} 4Q{x + d * 1.4} -4 {x + d * 1.4 + 6} 4L{x + d * 1.4 + 8} 12Q{x + d * 1.4} 8 {x + d * 1.4 - 8} 12Z" fill="{c}"/><circle cx="{x + d * 1.4}" cy="13" r="2" fill="{SUN}"/>'
                               for x, d, c in ((34, -6, LILAC), (50, 0, ROSE), (64, 7, LILAC))) + _leaf(42, 32, 15, -20, SAGE) + _leaf(57, 32, 15, 18, SAGE),
    "pictures": lambda: _stem("M34 32Q30 20 26 14") + _stem("M50 32V12") + _stem("M66 32Q68 22 74 16") + _flower(25, 13, 11, ROSE, SUN) + _flower(50, 9, 13, CREAM, SUN, 10) + _flower(75, 15, 10, CLAY, SUN) + _leaf(42, 32, 13, -30, SAGE) + _leaf(59, 32, 13, 30, SAGE),
    "videos": lambda: _stem("M48 34V10", 3) + _flower(48, 8, 17, SUN, SOIL, 14) + _leaf(48, 30, 19, -66, SAGE) + _leaf(48, 30, 19, 66, SAGE),  # it turns its head all day
    "projects": lambda: "".join(f'<path d="M{x} 33C{x - 2} 20 {x - 1} {y + 8} {x} {y}C{x + 6} {y + 9} {x + 6} 20 {x + 5} 33Z" fill="{c}"/>' for x, y, c in ((25, 14, SAGE), (34, 4, LEAF), (45, -2, SAGE), (55, 5, LEAF), (65, 12, SAGE)))
    + "".join(f'<path d="M{x} {y}l1.500 5" stroke="{CREAM}" stroke-width="1.400"/>' for x, y in ((36, 14), (47, 10), (57, 15))),
    "public": lambda: _stem("M48 32V14", 4) + "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>' for x, y, r, c in ((36, 14, 10, SAGE), (60, 14, 10, SAGE), (48, 8, 13, LEAF), (48, 18, 9, LEAF)))
    + "".join(f'<circle cx="{x}" cy="{y}" r="2.600" fill="{CLAY}"/>' for x, y in ((38, 12), (47, 4), (56, 9), (62, 16), (49, 17))),
    "templates": lambda: "".join(_stem(f"M{48 + d} 32Q{48 + d * 1.5} 16 {48 + d * 2.4} {6 + abs(d) * .5}") + "".join(_leaf(48 + d * (1 + .35 * i), 30 - i * 5.5 + abs(d) * .1 * i, 8, a, LEAF if i % 2 else SAGE, .4, False) for i in range(5) for a in (-65 + d * 2, 65 + d * 2)) for d in (-11, 0, 11)),
    "desktop": lambda: "".join(f'<ellipse cx="{x}" cy="{y}" rx="{a}" ry="{b}" fill="{c}"/>' for x, y, a, b, c in ((34, 22, 9, 12, SAGE), (50, 16, 11, 17, LEAF), (66, 23, 8, 11, SAGE))) + "".join(f'<path d="M{x} {y}v3M{x + 4} {y + 5}v3M{x - 4} {y + 6}v3" stroke="{CREAM}" stroke-width="1.300"/>'
                                 for x, y in ((50, 5), (50, 16), (34, 14), (66, 16))) + _flower(50, 0, 7, ROSE, SUN, 6) + _flower(67, 12, 5, SUN, CLAY, 6),
    "home": lambda: _leaf(26, 32, 18, -40, SAGE) + _leaf(38, 32, 21, -14, LEAF) + _leaf(58, 32, 21, 12, LEAF) + _leaf(71, 32, 18, 40, SAGE) + _stem("M48 32V14") + _flower(48, 11, 12, CLAY, SUN),
    "remote": lambda: "".join(f'<path d="M{x} 32V{y + 6}" stroke="{CREAM}" stroke-width="{w}" stroke-linecap="round"/><path d="M{x - r} {y + 8}Q{x - r} {y - 3} {x} {y - 3}T{x + r} {y + 8}Z" fill="{c}"/><circle cx="{x - r * .4}" cy="{y + 3}" r="1.500" fill="{CREAM}"/><circle cx="{x + r * .3}" cy="{y + 1}" r="1.800" fill="{CREAM}"/>'
                              for x, y, r, w, c in ((32, 13, 9, 4, CLAY), (50, 4, 13, 5.500, CLAY), (68, 15, 8, 4, SUN)))}
GLASS = {"folder": (SUN, TEAL), "documents": (SKY, CREAM), "download": (TEAL, SKY), "music": (LILAC, ROSE), "pictures": (ROSE, SUN), "videos": (CLAY, SUN), "projects": (SUN, LEAF), "public": (LEAF, TEAL),
         "templates": (SKY, LILAC), "desktop": (TEAL, LILAC), "home": (SUN, CLAY), "remote": (SKY, TEAL)}


class Solarpunk(Look):
    """Planters of stained glass for folders, rose windows for apps, a vine for a frame."""

    id, name = "solarpunk", "Solarpunk (leaves and solar glass)"
    home, late = "Solarpunk Canopy", "Solarpunk Canopy (Light)"
    tabs, motion = "round", "fluid"
    title_size, disc, knob = 1.35, 24, 24
    key = Key("leaf", trim="vein", weight=1.8)  # a leaf; tendrils
    hand = Hand("brush", 2.4, lens="drop", bars="tails", dot="leaf")
    letters = Letters("✿─✿│✿─✿│", "✕❀-", "!☀✓☁×", "❧", "•", "┃│", "\U000f0e66")
    shape = {"line": "vine", "wide": 2, "big": "22px 6px 22px 6px", "small": "14px 4px 14px 4px", "hot": "sun", "on_hot": "on_sun", "paper": "bed", "bar": "bed", "on": "sun", "on_on": "on_sun", "pill": "99px"}
    cuts = (Cut((40, 40, 40, 40), (17, 16, 17, 16)), Cut((15, 32, 15, 32), (0, 0, 0, 0)))
    keep = frozenset((POT, POT2, SOIL))
    parts: Parts = {
        "header": "background: $bed; color: $fg; border: none; box-shadow: none;",
        "side": "background: linear-gradient($bed 45%, $moss); color: $fg; border-right: 2px solid $vine;",
        "side_header": "background: none; border-color: transparent;",
        "row_hover": "background: alpha($leaf, 0.2); border-radius: 14px 4px 14px 4px;",
        "row_on": "background: linear-gradient(100deg, $sun_hi, $sun 55%); color: $on_sun; font-weight: 700; border-radius: 16px 4px 16px 4px;",
        "button": "background: $pane; color: $fg; border: 2px solid $vine; border-radius: 14px 5px 14px 5px; box-shadow: inset 0 9px 0 alpha(#ffffff, 0.07); transition: 160ms;",
        "button_hover": "background: $pick2; color: $fg; border-color: $sun;",
        "button_down": "background: $sun; color: $on_sun;",
        "main": "background: linear-gradient(100deg, $sun_hi, $sun 55%); color: $on_sun; font-weight: 700; border: 2px solid $vine;",
        "danger": "background: $red; color: $red_fg;",
        "entry": "background: $well; color: $fg; border: 2px solid $vine; border-radius: 99px; box-shadow: none; outline: none;",
        "entry_focus": "border-color: $sun; box-shadow: 0 0 0 1px $sun;",
        "menu": "background: $bed; color: $fg; border: 2px solid $vine; border-radius: 22px 6px 22px 6px; box-shadow: 0 9px 24px alpha($night, 0.5); padding: 9px;",
        "item": "border-radius: 12px 4px 12px 4px;",
        "item_hover": "background: $sun; color: $on_sun; font-weight: 700; border-radius: 12px 4px 12px 4px;",
        "rule": "background: linear-gradient(90deg, alpha($vine, 0), $vine 30%, $vine 70%, alpha($vine, 0)); min-height: 2px;",
        "card": "background: $pane; color: $fg; border: 2px solid $vine; border-radius: 20px 6px 20px 6px; box-shadow: none;",
        "tab_on": "background: $pane; color: $fg; font-weight: 700; box-shadow: inset 0 -3px 0 $sun; border-radius: 14px 4px 0 0;",
        "thing_hover": "background: alpha($leaf, 0.16); border-radius: 22px 6px 22px 6px;",
        "thing_on": "background: $pick2; color: $fg; box-shadow: inset 0 0 0 2px $sun; border-radius: 22px 6px 22px 6px;",
        "mark": "background: $well; border: 2px solid $vine; box-shadow: none;",
        "mark_on": "background: $leaf; color: $on_leaf; border: 2px solid $vine; box-shadow: none;",
        "switch": "background: $well; border: 2px solid $vine; box-shadow: none;",
        "switch_on": "background: linear-gradient(90deg, $leaf, $water);",
        "knob": "background: radial-gradient(circle at 40% 35%, $sun_hi, $sun 65%); box-shadow: 0 1px 3px alpha(#000000, 0.35); outline: none;",
        "trough": "background: $well; box-shadow: inset 0 0 0 1px $vine; border-radius: 99px;",
        "fill": "background: linear-gradient(90deg, $leaf, $water 45%, $sun); border-radius: 99px;",
        "tip": "background: $paper; color: $ink; border: none; border-radius: 12px 4px 12px 4px; box-shadow: none; font-weight: 700;",
        "toast": "background: $pane; color: $fg; border: 2px solid $sun; border-radius: 20px 6px 20px 6px; box-shadow: 0 8px 20px alpha($night, 0.5);",
        "control": "border: none; border-radius: 0; box-shadow: none; background: none; color: transparent;",
        "bar": "background: $bed; color: $fg; border: 2px solid $vine; border-radius: 18px 5px 18px 5px; box-shadow: none;",
    }
    more4 = f"""{arrow("$bed", "2px solid $vine")}
headerbar button.image-button, headerbar menubutton > button {{ min-width: 26px; min-height: 26px; padding: 2px; }}
.sidebar-pane .title {{ color: $sunlit; }}
gridview {{ background: radial-gradient(ellipse at 88% -8%, alpha($sun, 0.24), alpha($sun, 0) 46%), linear-gradient(to top, alpha($leaf, 0.16), alpha($leaf, 0) 38%), $bg; }}
{controls(24)}
@keyframes lr-sway {{ 25% {{ transform: rotate(3deg); }} 75% {{ transform: rotate(-3deg); }} }}
gridview > child:hover picture, gridview > child:hover image {{ animation: lr-sway 1.6s ease-in-out infinite; transform-origin: 50% 100%; }}"""

    def tones(self, t: Tones, c: dict[str, str], dark: bool) -> None:
        sun, bed = c["accent"] if dark else C.ensure_contrast(c["accent"], "#ffffff", 4.7), c["bg_alt"]
        ink = "#1b2a20"
        leaf = C.lit(c["green"], 0.58 if dark else 0.36, 0.6)
        on = C.best_fg(sun, "#ffffff", ink)
        t.update(sun=sun, on_sun=on, sun_hi=C.mix(sun, "#ffffff", 0.4) if on != "#ffffff" else C.mix(sun, "#000000", 0.16), sunlit=C.ensure_contrast(sun, bed, 4.5), bed=bed, leaf=leaf, on_leaf=C.best_fg(leaf, "#ffffff", ink),
                 moss=C.mix(bed, leaf, 0.24), vine=C.mix(leaf, bed, 0.32) if dark else C.mix(leaf, c["fg"], 0.28), vine_lo=C.mix(leaf, "#0d2018", 0.62), leaf_hi=C.mix(leaf, "#ffffff", 0.34), pane=c["surface"],
                 water=c["accent2"], well=C.mix(c["surface"], "#000000", 0.28) if dark else "#ffffff", pick2=C.mix(c["surface"], leaf, 0.3), paper=C.mix(c["fg"], "#ffffff", 0.3) if dark else "#fdfcf6", ink=ink)

    # ------------------------------------------------------------- pictures
    @staticmethod
    def _blade(k, x: float, y: float, long: float, turn: float, col: str, fat: float = 0.4) -> None:
        with k.at(x, y, turn=turn):
            w = long * fat
            k.svg(f"M0 0 C{-w} {-long * .3} {-w} {-long * .7} 0 {-long} C{w} {-long * .7} {w} {-long * .3} 0 0Z").fill(col)
            k.svg(f"M0 0 C{w} {-long * .3} {w} {-long * .7} 0 {-long}Z").fill("#0d2018", 0.24)

    def window(self, t: Tones) -> Nine:
        """Wood that was once straight, and what climbed around it."""
        n, e = 176, 11
        surf, k = art.sheet(n, n)
        k.box(3, 3, n - 6, n - 6, 9).fill(t["vine_lo"])
        k.box(4.2, 4.2, n - 8.4, n - 8.4, 8).fill(t["bed"])
        k.box(e - 2, e - 2, n - 2 * e + 4, n - 2 * e + 4, 3).fill(t["vine_lo"])
        roll, k_ = dice(8), k.round()
        for turn in range(4):
            with k_.at(n / 2, n / 2, turn=turn * math.pi / 2):
                with k.at(-n / 2, -n / 2):
                    pts = [(x, 5.6 + math.sin(x / n * math.tau * 3 + 0.4) * 2.5) for x in range(6, n - 5, 2)]
                    k.poly(*pts, close=False).stroke(t["vine_lo"], 3.4)
                    k.poly(*pts, close=False).stroke(t["vine"], 2)
                    for i, x in enumerate(range(18, n - 12, 13)):
                        y = 5.6 + math.sin(x / n * math.tau * 3 + 0.4) * 2.5
                        side = -1 if i % 2 else 1
                        self._blade(k, x, y, 7.4 + roll() * 2.4, side * 1.15 + 1.57 * 0.35, t["leaf"] if i % 3 else t["leaf_hi"], 0.44)
                    if turn % 2 == 0:  # one in flower, in two corners
                        for a in range(6):
                            q = a / 6 * math.tau
                            k.oval(7.4 + math.cos(q) * 3.4, 7.4 + math.sin(q) * 3.4, 2.5, 1.9, q).fill(t["sun"])
                        k.dot(7.4, 7.4, 2.1).fill(C.mix(t["sun"], "#5a2a10", 0.6))
        art.hole(k, e, e, n - 2 * e, n - 2 * e)
        return Nine(art.png(surf), (60, 60, 60, 60), (30, 30, 30, 30), "round")

    inset = (11, 11, 11, 11)

    def strip(self, t: Tones) -> Strip:
        """Solar cells along the edge of the roof, and what hangs from the gutter."""
        w, h = 228, 20
        surf, k = art.sheet(w, h)
        k.box(0, 0, w, h).fill(t["bg"])
        k.box(0, 0, w, 7.6).fill(t["vine_lo"])
        for i in range(19):
            x = i * 12
            k.shade(cairo.LinearGradient(x, 0, x + 12, 7), [(0, "#17405c"), (0.55, "#2a6f91"), (1, "#4fa6bd")])
            k.box(x + 0.7, 0.9, 10.6, 5.6)
            k.c.fill()
            k.line(x + 6, 0.9, x + 6, 6.5).line(x + 0.7, 3.7, x + 11.3, 3.7).stroke("#cfeaf0", 0.5, 0.55)
        for i in range(3):  # sunlight on some of them
            x = 20 + i * 76
            k.poly((x, 6.5), (x + 6, 0.9), (x + 13, 0.9), (x + 7, 6.5)).fill("#ffffff", 0.3)
        roll = dice(21)
        k.round()
        for i in range(12):
            x, long = 8 + i * 19 + roll() * 6, 3 + roll() ** 1.4 * 8
            k.c.move_to(x, 7)
            k.quad(x + 1.6, 7 + long * 0.5, x + (roll() - 0.5) * 3, 7 + long)
            k.stroke(t["vine_lo"], 1.1)
            y = 9.0
            j = 0
            while y < 7 + long + 1:
                self._blade(k, x + 0.6, y, 4.2, (1.9 if j % 2 else -1.9) + math.pi * 0, t["leaf"] if (i + j) % 3 else t["leaf_hi"], 0.5)
                y, j = y + 2.6, j + 1
        return Strip(art.png(surf), w, h)

    def control(self, t: Tones, name: str, over: bool = False) -> bytes:
        """A berry, a leaf, the sun."""
        n = self.knob
        surf, k = art.sheet(n, n)
        c = n / 2
        if name == "min":
            for i in range(10):
                a = i / 10 * math.tau
                r = 10.6 if over else 9.4
                k.poly((c + math.cos(a - 0.2) * 6, c + math.sin(a - 0.2) * 6), (c + math.cos(a) * r, c + math.sin(a) * r), (c + math.cos(a + 0.2) * 6, c + math.sin(a + 0.2) * 6)).fill(t["sun"])
            k.dot(c, c, 6.4).fill(t["vine_lo"])
            k.shade(cairo.RadialGradient(c - 2, c - 2, 0.5, c, c, 5.6), [(0, "#fff6d8"), (1, t["sun"])])
            k.dot(c, c, 5.6)
            k.c.fill()
        elif name == "max":
            k.dot(c, c, 9).fill(t["vine_lo"])
            k.dot(c, c, 8).fill(C.mix(t["leaf"], "#ffffff", 0.2 if over else 0))
            with k.at(c - 4.6, c + 4.6, turn=0.785):
                k.svg("M0 0 C-5 -4 -5 -9 0 -13 C5 -9 5 -4 0 0Z").fill(t["paper"])
                k.line(0, 0, 0, -10).stroke(t["vine_lo"], 1)
        else:
            col = C.lit(t["red"], 0.56)
            k.dot(c, c + 1.4, 8.4).fill(t["vine_lo"])
            k.shade(cairo.RadialGradient(c - 3, c - 1.6, 0.5, c, c + 1.4, 7.6), [(0, C.mix(col, "#ffffff", 0.7)), (0.4, C.mix(col, "#ffffff", 0.18 if over else 0)), (1, C.mix(col, "#000000", 0.25))])
            k.dot(c, c + 1.4, 7.5)
            k.c.fill()
            for a in (-0.9, 0, 0.9):
                self._blade(k, c, c - 4.6, 5.6, a, t["leaf_hi"], 0.5)
        return art.png(surf)

    def plate(self, t: Tones, fill: str, bar: bool) -> str:
        vine, lo, leaf, hi, sun = t["vine"], t["vine_lo"], t["leaf"], t["leaf_hi"], t["sun"]

        def blade(x: float, y: float, long: float, turn: float, col: str) -> str:
            return _leaf(x, y, long, turn, col, .42, False)
        if bar:
            r = (20, 7, 20, 7)
            out = f'<path d="{box(.8, .8, N - .8, N - .8, r)}" fill="{fill}" stroke="{vine}" stroke-width="1.800"/><path d="{box(3.6, 3.6, N - 3.6, N - 3.6, tuple(x - 3 for x in r))}" fill="none" stroke="{vine}" stroke-opacity=".4" stroke-width="1"/>'
            return out + blade(N - 30, 1.5, 9, 118, leaf) + blade(N - 22, 1.5, 8, 150, hi) + blade(30, N - 1.5, 9, -62, leaf) + blade(22, N - 1.5, 8, -30, hi)
        r = (30, 9, 30, 9)
        out = (f'<path d="{box(2, 2, N - 2, N - 2, r)}" fill="{lo}"/><path d="{box(3.2, 3.2, N - 3.2, N - 3.2, tuple(x - 1.2 for x in r))}" fill="{vine}"/><path d="{box(5.4, 5.4, N - 5.4, N - 5.4, tuple(x - 3.4 for x in r))}" fill="{lo}"/>'
               f'<path d="{box(6.2, 6.2, N - 6.2, N - 6.2, tuple(x - 4.2 for x in r))}" fill="{fill}"/>')
        # glass between lead, in the two round corners
        for turn in ("", f' transform="rotate(180 {N / 2} {N / 2})"'):
            out += (f'<g{turn}><path d="M6.200 32Q6.200 6.200 32 6.200L26 12Q12 12 12 26Z" fill="{sun}" fill-opacity=".85"/><path d="M12 26Q12 12 26 12L22 17Q17 17 17 22Z" fill="{t["water"]}" fill-opacity=".85"/>'
                    f'<path d="M12 26Q12 12 26 12M17 22Q17 17 22 17M8 13 14 17M13 8 17 14" fill="none" stroke="{lo}" stroke-width="1.300"/>{blade(33, 5, 11, 104, leaf)}{blade(5, 33, 11, 166, leaf)}{blade(24, 4, 8, 70, hi)}{blade(4, 24, 8, -160, hi)}</g>')
        return out

    # ------------------------------------------------------------- GTK 3, Xfwm4
    def gtk3(self, p: Parts, t: Tones) -> None:
        p["header"] += (f" background: repeating-linear-gradient(90deg, #22627f, #2f7f9c 11px, {t['vine_lo']} 11px, {t['vine_lo']} 12px) 0 100% / 100% 6px no-repeat, {t['bed']}; padding-bottom: 6px;")

    def faces(self, t: Tones, disc: Callable[..., str]) -> tuple[dict[str, str], str]:
        def ball(col: str) -> str:
            return f"background-image: radial-gradient(circle closest-side at 42% 38%, {C.mix(col, '#ffffff', 0.6)} 0%, {col} 60%, {t['vine_lo']} 80%, {t['vine_lo']} 92%, alpha({t['vine_lo']}, 0) 100%);"
        return {"": ball(t["sun"]), ".close": ball(C.lit(t["red"], 0.56)), ".maximize": ball(t["leaf"]), ":hover": f"color: {t['ink']};"}, f"alpha({t['ink']}, 0)"

    def frame3(self, t: Tones) -> tuple[str, int]:
        return f"0 0 0 1px {t['vine_lo']}, 0 0 0 4px {t['vine']}, 0 0 0 5px {t['vine_lo']}, 0 0 0 7px {t['bed']}, 0 0 0 8px {t['vine_lo']}, 0 12px 26px 4px alpha({t['night']}, 0.5)", 9

    def xfwm(self, b, name: str, over: bool, down: bool) -> None:
        if name not in self.known:
            b.sign("fg", 1.8)
            return
        col = {"close": C.lit(b.t["red"], 0.56), "hide": b.t["sun"]}.get(name, b.t["leaf"])
        if name == "hide":
            for i in range(10):
                a = i / 10 * math.tau
                b.use(col)
                for j, (q, r) in enumerate(((-0.2, 0.7), (0, 1.15), (0.2, 0.7))):
                    (b.cr.line_to if j else b.cr.move_to)(b.x + math.cos(a + q) * b.r * r, b.y + math.sin(a + q) * b.r * r)
                b.cr.close_path()
                b.cr.fill()
        b.disc("vine_lo", b.r * (0.72 if name == "hide" else 1))
        b.disc(col, b.r * (0.62 if name == "hide" else 0.88))
        if over or down:
            b.sign("ink", 1.8)

    # ---------------------------------------------------------------- icons
    def folder(self, what: str) -> str:
        if what in FILES:
            return self._leaflet(what)
        if what.startswith("trash"):
            return self._compost(what.endswith("full"))
        a, b = GLASS[what]
        front = "M7 34Q7 30 11 30H85Q89 30 89 34L86 74Q85.500 79 80 79H16Q10.500 79 10 74Z"
        # a sun rises over hills, in panes
        rays = "".join(f"M48 66L{48 + math.cos(q) * 70:.1f} {66 - math.sin(q) * 70:.1f}" for q in (i / 9 * math.pi for i in range(1, 9)))
        panes = "".join(f'<path d="M48 66L{48 + math.cos(i / 9 * math.pi) * 80:.1f} {66 - math.sin(i / 9 * math.pi) * 80:.1f}L{48 + math.cos((i + 1) / 9 * math.pi) * 80:.1f} {66 - math.sin((i + 1) / 9 * math.pi) * 80:.1f}Z" '
                        f'fill="{C.mix(a if i % 2 else b, CREAM, .12 + .1 * (i % 3))}"/>' for i in range(9))
        solid = what in SOLID
        sign = SIGN[what] or "M48 72C46 62 47 52 48 44M48 60C40 60 35 55 34 47 43 47 48 52 48 60ZM48 54C49 45 54 41 62 41 62 50 57 54 48 54Z"
        extra = {"music": notes(CREAM), "public": "".join(f'<circle cx="{x}" cy="{y}" r="5.800" fill="{CREAM}"/>' for x, y in ((37, 55), (59, 45), (59, 65))), "pictures": f'<circle cx="60" cy="45" r="4" fill="{CREAM}"/>'}.get(what, "")
        wide = 3.4 if what == "remote" else 4.8
        dark = "#14261d"
        halo = f'<path d="{sign}" fill="{dark if solid or what == "folder" else "none"}" stroke="{dark}" stroke-width="{wide + (2.6 if solid or what == "folder" else 4.4)}" stroke-linecap="round" stroke-linejoin="round" opacity=".82"/>'
        if what == "public":
            halo += "".join(f'<circle cx="{x}" cy="{y}" r="8" fill="{dark}" opacity=".82"/>' for x, y in ((37, 55), (59, 45), (59, 65)))
        mark = halo + f'<path d="{sign}" fill="{CREAM if solid or what == "folder" else "none"}" stroke="{CREAM}" stroke-width="{1.4 if what == "folder" else 2 if solid else wide}" stroke-linecap="round" stroke-linejoin="round"/>{extra}'
        return (f'<defs><clipPath id="g"><path d="M13 36H83L80.500 73H15.500Z"/></clipPath><linearGradient id="s" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffffff" stop-opacity=".45"/><stop offset=".45" stop-color="#ffffff" stop-opacity="0"/></linearGradient></defs>'
                f'{PLANTS[what]()}<path d="M12 31Q48 23 84 31V38H12Z" fill="{SOIL}"/><path d="{front}" fill="{LEAD}"/>'
                f'<g clip-path="url(#g)"><path d="M10 30H88V80H10Z" fill="{b}"/>{panes}<path d="M8 80V66Q26 56 48 65T90 62V80Z" fill="{SAGE}"/><path d="M8 80V72Q30 65 54 72T90 70V80Z" fill="{FOREST}"/><circle cx="48" cy="64" r="11" fill="{SUN}" opacity=".9"/>'
                f'<path d="M8 80V71Q26 62 48 69T90 68V80Z" fill="{SAGE}"/><path d="{rays}M8 66Q26 57 48 65.500T90 62" fill="none" stroke="{LEAD}" stroke-width="1.700"/><path d="M13 36H83L80.500 73H15.500Z" fill="url(#s)"/></g>'
                f'<path d="M7 34Q7 30 11 30H85Q89 30 89 34L88.700 38H7.300Z" fill="{POT}"/><path d="M7.300 36.500H88.700L88.600 38.500H7.400Z" fill="{POT2}"/><path d="M12 32.500H60" stroke="#ffffff" stroke-opacity=".4" stroke-width="1.600" stroke-linecap="round"/>'
                f'<path d="M10 74Q10.500 79 16 79H80Q85.500 79 86 74L86.200 72.500H9.800Z" fill="{POT}"/><path d="M10.500 76Q12 79 16 79H80Q84 79 85.500 76Z" fill="{POT2}"/><g transform="translate(0 -1)">{mark}</g>')

    @staticmethod
    def _leaflet(what: str) -> str:
        """Paper made here, with a pressed plant in the corner."""
        col = {"text": SAGE, "image": SUN, "audio": "#b07fc0", "video": CLAY, "archive": POT, "program": "#3f8f86"}[what]
        page = (f'<path d="M20 9Q20 5 24 5H60L77 22V75Q77 79 73 79H24Q20 79 20 75Z" fill="#fbf9ee" stroke="#b9c3a4" stroke-width="1.400"/><path d="M60 5V18Q60 22 64 22H77Z" fill="{LEAF}"/><path d="M60 5V18Q60 22 64 22H77" fill="none" stroke="#7fb072" stroke-width="1.200"/>'
                f'<g opacity=".95">{_leaf(27, 77, 15, 22, SAGE)}{_leaf(27, 77, 13, 62, LEAF)}{_leaf(27, 77, 11, -12, LEAF)}</g>')
        if what == "text":
            return page + f'<path d="M30 20h20" stroke="{SAGE}" stroke-width="4.400" stroke-linecap="round"/><path d="M30 32h36M30 41h36M30 50h28M46 60h20M52 69h14" stroke="#6d7a63" stroke-width="2.600" stroke-linecap="round"/>'
        if what == "image":
            return (f'<path d="M12 8H84Q88 8 88 12V72Q88 76 84 76H12Q8 76 8 72V12Q8 8 12 8Z" fill="{POT}"/><path d="M14 14H82V70H14Z" fill="{LEAD}"/><path d="M16 16H80V68H16Z" fill="{SKY}"/><path d="M16 16H80V40H16Z" fill="{TEAL}" opacity=".5"/><circle cx="58" cy="36" r="11" fill="{SUN}"/>'
                    f'<path d="M34 58V38a10 10 0 0 1 20 0V58Z" fill="{CREAM}" opacity=".85"/><path d="M34 40H54M39 30V58M44 28V58M49 30V58M34 49H54" stroke="{LEAD}" stroke-width="1.200"/><path d="M16 68V56Q32 48 50 56T80 53V68Z" fill="{SAGE}"/><path d="M16 68V62Q40 56 80 63V68Z" fill="{FOREST}"/>'
                    f'<path d="M71 53V30M71 30l-9 5M71 30l9 4M71 30V20" stroke="{CREAM}" stroke-width="1.800" stroke-linecap="round"/>')
        return page + (f'<g transform="translate(4 {-2 if what == "archive" else -8})"><path d="{ON_PAPER[what]}" fill="{col if what == "video" else "none"}" stroke="{col}" stroke-width="4.600" stroke-linecap="round" stroke-linejoin="round"/>{notes(col) if what == "audio" else ""}</g>')

    @staticmethod
    def _compost(full: bool) -> str:
        """Nothing is thrown away here."""
        heap = (f'<path d="M20 30Q22 14 38 12 48 4 60 12 76 14 77 30Z" fill="{SOIL}"/><path d="M34 17q6-4 9 2-6 5-9-2Z" fill="{CLAY}"/><path d="M55 14q7 0 7 7-8 0-7-7Z" fill="{SUN}"/><path d="M28 25q6-2 8 3" stroke="{ROSE}" stroke-width="2.600" fill="none" stroke-linecap="round"/>'
                + _stem("M48 12V0") + _leaf(48, 4, 11, -50, LEAF) + _leaf(48, 4, 11, 50, LEAF) + _leaf(68, 20, 9, 30, SAGE)) if full else ""
        slats = "".join(f'<path d="M{20 + i} {y}H{76 - i}L{75.4 - i} {y + 9.500}H{20.600 + i}Z" fill="{POT if i % 2 else "#d58a5e"}" stroke="{POT2}" stroke-width="1.200"/>' for i, y in enumerate((30, 41.500, 53, 64.500)))
        lid = "" if full else f'<path d="M15 21Q48 15 81 21V29H15Z" fill="{SAGE}" stroke="{LEAD}" stroke-width="1.600"/><path d="M41 18Q41 11 48 11T55 18" fill="none" stroke="{LEAD}" stroke-width="3"/>{_leaf(66, 21, 13, 48, LEAF)}'
        return (f'{heap}<path d="M20 30H76L72 78H24Z" fill="{SOIL}"/>{slats}<path d="M27 29h6l2 48h-6ZM63 29h6l-2 48h-6Z" fill="{POT2}"/>{lid}'
                f'<g transform="translate(48 53) scale(.62)" fill="none" stroke="{CREAM}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"><path d="M-6-17 0-26 12-8M12-8 14-18M12-8 2-10M18 2 24 14 4 15M4 15 11 8M4 15 11 23M-16-2-25 13-10 15M-16-2-22 6M-16-2-8 3"/></g>')

    def app(self, cr: cairo.Context, s: cairo.ImageSurface, t: Callable[[str], str], seed: int) -> None:
        """A rose window: panes of coloured glass between lead, the sun behind the logo, and leaves below."""
        roll = dice(seed)
        lead = t(LEAD)
        sets = ((SUN, TEAL, CLAY), (TEAL, SKY, SUN), (LEAF, SUN, TEAL), (ROSE, SUN, LILAC), (SKY, LILAC, TEAL), (CLAY, SUN, LEAF))[seed % 6]
        c, r = S / 2, 82.0
        use(cr, "#000000", 0.26)
        cr.arc(c, c + 4, r + 1, 0, math.tau)
        cr.fill()
        use(cr, lead)
        cr.arc(c, c, r, 0, math.tau)
        cr.fill()
        cr.save()
        cr.arc(c, c, r - 4, 0, math.tau)
        cr.clip()
        n, off = 12, (seed % 4) * 0.13
        # petals: an outer ring of panes, a ring of drops, the sun
        for i in range(n):
            a, b = i / n * math.tau + off, (i + 1) / n * math.tau + off
            col = t(sets[i % 3])
            g = cairo.RadialGradient(c, c, 30, c, c, r)
            g.add_color_stop_rgb(0, *C.to_rgbf(C.mix(col, "#ffffff", 0.5)))
            g.add_color_stop_rgb(1, *C.to_rgbf(C.mix(col, "#000000", 0.1 + 0.18 * roll())))
            cr.set_source(g)
            cr.move_to(c, c)
            cr.arc(c, c, r, a, b)
            cr.close_path()
            cr.fill()
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        for i in range(n):
            a = i / n * math.tau + off
            m = a + math.pi / n
            x1, y1, x2, y2 = c + math.cos(a) * 53, c + math.sin(a) * 53, c + math.cos(a + math.tau / n) * 53, c + math.sin(a + math.tau / n) * 53
            tip = (c + math.cos(m) * 76, c + math.sin(m) * 76)
            cr.move_to(x1, y1)
            cr.curve_to(x1 + math.cos(a) * 14, y1 + math.sin(a) * 14, tip[0], tip[1], *tip)
            cr.curve_to(tip[0], tip[1], x2 + math.cos(a + math.tau / n) * 14, y2 + math.sin(a + math.tau / n) * 14, x2, y2)
            cr.close_path()
            use(cr, C.mix(t(sets[(i + 1) % 3]), "#ffffff", 0.25))
            cr.fill_preserve()
            use(cr, lead)
            cr.set_line_width(3)
            cr.stroke()
        for i in range(n):
            a = i / n * math.tau + off
            cr.move_to(c + math.cos(a) * 50, c + math.sin(a) * 50)
            cr.line_to(c + math.cos(a) * r, c + math.sin(a) * r)
        use(cr, lead)
        cr.set_line_width(3)
        cr.stroke()
        cr.restore()
        use(cr, lead)
        cr.arc(c, c, 56, 0, math.tau)
        cr.fill()
        g = cairo.RadialGradient(c, c - 8, 4, c, c, 54)
        for at, col in ((0, "#fffdf2"), (0.55, C.mix(t(SUN), "#ffffff", 0.62)), (1, C.mix(t(SUN), "#ffffff", 0.18))):
            g.add_color_stop_rgb(at, *C.to_rgbf(col))
        cr.set_source(g)
        cr.arc(c, c, 52.5, 0, math.tau)
        cr.fill()
        tile, w = is_tile(s), s.get_width()
        size = 76 if tile else 92
        k = size / w
        flat, f = surface(size, size)
        f.scale(k, k)
        if tile:
            rounded(f, 0, 0, w, w, w * 0.24)
            f.clip()
        put(f, s, 0, 0)
        x = y = c - size / 2
        y -= 2
        spread(cr, flat, x, y + 2.4, 2.4, C.mix(lead, t(SUN), 0.25), 12)
        spread(cr, flat, x, y, 2.6, "#fffdf2", 18)
        put(cr, flat, x, y)
        cr.save()  # light falls through the glass
        cr.arc(c, c, r - 4, 0, math.tau)
        cr.clip()
        for a, b in ((0.18, 0.3), (0.36, 0.4)):
            cr.move_to(S * a, 0)
            cr.line_to(S * b, 0)
            cr.line_to(S * (b - 0.28), S)
            cr.line_to(S * (a - 0.28), S)
            cr.close_path()
        use(cr, "#ffffff", 0.2)
        cr.fill()
        cr.restore()

        def blade(px: float, py: float, long: float, turn: float, col: str) -> None:
            fat = long * 0.42
            cr.save()
            cr.translate(px, py)
            cr.rotate(turn)
            for a, w_ in ((lead, 5), (col, 0)):
                cr.move_to(0, 0)
                cr.curve_to(-fat, -long * 0.3, -fat, -long * 0.7, 0, -long)
                cr.curve_to(fat, -long * 0.7, fat, -long * 0.3, 0, 0)
                use(cr, a)
                if w_:
                    cr.set_line_width(w_)
                    cr.stroke()
                else:
                    cr.fill()
            cr.move_to(0, 0)
            cr.curve_to(fat, -long * 0.3, fat, -long * 0.7, 0, -long)
            use(cr, "#0d2018", 0.25)
            cr.fill()
            cr.move_to(0, -2)
            cr.line_to(0, -long * 0.8)
            use(cr, lead, 0.7)
            cr.set_line_width(1.4)
            cr.stroke()
            cr.restore()
        left = -1 if seed % 2 else 1
        bx, by = c + left * 34, S - 16
        for turn, long, col in ((left * 1.75, 36, SAGE), (left * -1.5, 42, SAGE), (left * 0.95, 34, LEAF), (left * -0.75, 32, LEAF)):
            blade(bx, by, long, turn, t(col))
        for i in range(7):
            a = i / 7 * math.tau
            cr.arc(bx + math.cos(a) * 7, by + math.sin(a) * 7, 5.4, 0, math.tau)
            use(cr, t(sets[0] if sets[0] != SUN else CLAY))
            cr.fill()
        cr.arc(bx, by, 4.8, 0, math.tau)
        use(cr, t(SUN))
        cr.fill()

    # ---------------------------------------------------------------- words
    def prompt(self, nerd: bool) -> Prompt:
        return Prompt([Bit("☘ ", "green"), Bit("{dir}", "accent", bold=True)], [Bit(" ⌇ ", "muted"), Bit("{branch}", "accent2")],
                      [Bit("❀", "accent", bold=True)], [Bit("✿", "red", bold=True)], [Bit("wilted, {code}", "red")])

    def bar(self, c: dict[str, str], t: Tones, dark: bool, on: Callable[[str], str]) -> Bar:
        """A bed of windows; the sun is at the right, as long as it is up."""
        back = t["bed"]
        dim = C.ensure_contrast(c["muted"], back, 4.5)
        green = C.ensure_contrast(t["leaf"], back, 3)
        return Bar(back, dim, "round", [Cell("☘ {session}", t["on_leaf"], t["leaf"], True), Cell(" ❧ ", green)],
                   [Cell("{dir} ", C.ensure_contrast(c["accent2"], back, 4.5)), Cell("❧ ", green), Cell("{sun} {clock}", t["on_sun"], t["sun"], True)],
                   [Cell(" {n} {name} ", dim)], [Cell("❀ {n} {name}", on(c["accent2"]), c["accent2"], True)], Cell("grow", on(C.lit(c["red"], 0.6)), C.lit(c["red"], 0.6), True), "", True)

    ask, rofi_size = "what shall we grow?", 25
    rofi_head = "text-color: $sunlit; horizontal-align: 0.5;"
    rofi_field = "border: 2px; border-color: $line; border-radius: 99px; background-color: $well;"
    rofi_on = "border: 0 0 3px 0; border-color: $leaf;"

    def rofi_title(self) -> str:
        return "The Glasshouse"

    def lock(self, k: Lock) -> list[str]:
        """The sun, with the hour in it."""
        t, c = k.t, k.c
        sun, vine = k.rgb(t["sun"]), k.rgb(t["vine"])
        return [k.shape(430, 430, 0, 90, k.rgb(t["bed"], 0.92), vine, 215, thick=8), k.shape(392, 392, 0, 90, k.rgb(C.mix(t["sun"], "#ffffff", 0.78)), sun, 196, thick=10), k.label("$TIME", 100, k.rgb(t["ink"]), 0, 116, font=k.title),
                k.label(k.day, 19, k.rgb(t["ink"]), 0, 34, font=k.ui), k.field(0, -190, 340, 54, rounding=27, outer=k.rgb(t["leaf"]), inner=k.rgb(t["well"], 0.95), thick=3, font=k.ui)]
