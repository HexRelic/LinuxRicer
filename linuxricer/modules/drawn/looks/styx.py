"""Greek vases: black glaze and clay. Folders are painted panels, apps lie at the bottom of a cup, and the river runs under every title."""

from __future__ import annotations

import math
from typing import Callable

import cairo

from ....core import color as C
from ....core.scenes.ink import Ink, dice
from .. import art
from ..kit import dress, fit, locked, sign
from ..look import Bar, Bit, Cell, Cut, Hand, Key, Letters, Lock, Look, Nine, Prompt, Strip, Tones
from ..shapes import N
from ..signs import FILES, ON_PAPER
from ..stamp import S, put, spread, use
from ..widgets import arrow, controls

CLAY, CLAY2, GLAZE, GOLD, POME, NYX, BONE, EARTH = "#e8863a", "#b85f22", "#15100f", "#e3b341", "#c64552", "#8ca6d9", "#f1e4cd", "#a4521f"
FRONT, BACK = "M5 25H91V79H5Z", "M9 27V8H36L43 15H87V27Z"
# what is painted on each panel, and whether the figure is black (on clay) or left out (of the glaze)
PANEL = {"folder": ("dog", True), "documents": ("scroll", False), "download": ("fruit", True), "music": ("lyre", False), "pictures": ("eye", True), "videos": ("mask", False), "projects": ("bolt", True), "public": ("cup", False),
         "templates": ("stylus", True), "desktop": ("boat", False), "home": ("temple", True), "remote": ("sandal", False)}


def _key(x0: float, x1: float, y: float, h: float, n: int, col: str, wide: float) -> str:
    """A Greek key of ``n`` turns, as SVG."""
    u = (x1 - x0) / n
    d = "".join(f"M{x0 + i * u:.2f} {y + h:.2f}V{y:.2f}H{x0 + (i + .78) * u:.2f}V{y + h * .74:.2f}H{x0 + (i + .32) * u:.2f}V{y + h * .4:.2f}H{x0 + (i + .54) * u:.2f}" for i in range(n))
    return f'<path d="{d}M{x0} {y + h:.2f}H{x1}" fill="none" stroke="{col}" stroke-width="{wide}" stroke-linejoin="miter"/>'


def _figure(what: str, f: str, g: str, red: str) -> str:
    """A figure in ``f``, its lines scratched in with ``g``, what was painted over it in ``red``."""
    thin = f'fill="none" stroke="{g}" stroke-width="1.500" stroke-linecap="round" stroke-linejoin="round"'
    if what == "dog":  # three heads, one body
        def head(x: float, y: float, a: float) -> str:
            return (f'<g transform="translate({x} {y}) rotate({a})"><path d="M8 7 4 -4 7 -11 2 -7Q-3 -8 -6 -4L-15 -1V2L-7 3 -14 5 -12 7 -4 7 0 12Z" fill="{f}"/><circle cx="-2" cy="-2.500" r="1.300" fill="{g}"/><path d="M5 5l-5 4" {thin}/></g>')
        return (f'<path d="M70 72Q80 70 77 58T80 44" fill="none" stroke="{f}" stroke-width="4" stroke-linecap="round"/><path d="M78 45l4-6 3 5Z" fill="{f}"/><path d="M40 73 41 54 47 44 60 42Q73 46 73 62L70 73H56L55 66 49 61 48 73Z" fill="{f}"/>{head(56, 40, 20)}{head(42, 42, -4)}{head(48, 55, -26)}'
                f'<path d="M62 58q8 2 6 14M48 50l12-3" {thin}/><path d="M43 57 55 48" stroke="{red}" stroke-width="2.600"/>')
    if what == "scroll":
        return (f'<path d="M32 41H64V68H32Z" fill="{f}"/><path d="M27 38h6v33h-6ZM63 38h6v33h-6Z" fill="{f}"/><path d="M28.500 35h3v4h-3ZM64.500 35h3v4h-3ZM28.500 70h3v4h-3ZM64.500 70h3v4h-3Z" fill="{red}"/><path d="M33 40v29M63 40v29" {thin}/><path d="M37 46h22M37 51.500h18M37 57h22M37 62.500h13" {thin.replace("1.500", "2.200")}/>')
    if what == "fruit":
        seeds = "".join(f'<ellipse cx="{x}" cy="{y}" rx="2.200" ry="3" fill="{red}" stroke="{g}" stroke-width=".9"/>' for x, y in ((44, 54), (49, 51), (53, 56), (47, 60), (52, 62)))
        return (f'<path d="M42 40 40 33 45 36 48 31 51 36 56 33 54 40Q68 44 66 57T48 72 30 57 42 40Z" fill="{f}"/><path d="M41 52Q48 42 57 51 58 62 50 67 42 63 41 52Z" fill="{g}"/>{seeds}<path d="M70 58v13M66 67l4 5 4-5" fill="none" stroke="{f}" stroke-width="2.600"/><path d="M34 52q1-6 6-9" {thin}/>')
    if what == "lyre":
        return (f'<path d="M33 37Q26 52 36 62M63 37Q70 52 60 62" fill="none" stroke="{f}" stroke-width="5" stroke-linecap="round"/><path d="M31 41H65" stroke="{f}" stroke-width="4" stroke-linecap="round"/><path d="M34 58Q48 52 62 58 64 73 48 74 32 73 34 58Z" fill="{f}"/>'
                f'<path d="M42 42v22M46 42v22M50 42v22M54 42v22" stroke="{f}" stroke-width="1.400"/><path d="M41 64h14M40 67.500l3 3M46 68l3 3M52 67.500l3 3" {thin}/><circle cx="33" cy="36" r="3.400" fill="{red}"/><circle cx="63" cy="36" r="3.400" fill="{red}"/>')
    if what == "eye":  # it looks back, so that nobody else does
        return (f'<path d="M22 54Q36 38 54 42 66 46 76 57 64 57 58 61 44 70 32 63 25 60 22 54Z" fill="{BONE}" stroke="{f}" stroke-width="2.600" stroke-linejoin="round"/><circle cx="48" cy="54" r="11" fill="{f}"/><circle cx="48" cy="54" r="7.500" fill="{red}"/><circle cx="48" cy="54" r="4.200" fill="{f}"/>'
                f'<path d="M24 45Q44 30 72 44" fill="none" stroke="{f}" stroke-width="3.400" stroke-linecap="round"/><path d="M38 66q-2 6-8 6" fill="none" stroke="{f}" stroke-width="2.800" stroke-linecap="round"/>')
    if what == "mask":
        return (f'<path d="M30 40Q30 33 48 33T66 40Q68 60 59 69 48 78 37 69 28 60 30 40Z" fill="{f}"/><path d="M30 42q4-6 6 0 3-7 6 0 3-7 6 0 3-7 6 0 3-7 6 0 3-6 6 0" {thin.replace("1.500", "2")}/><path d="M36 50q5-5 9 0-4 4-9 0ZM51 50q4-5 9 0-5 4-9 0Z" fill="{g}"/><path d="M38 60Q48 56 58 60 57 71 48 71T38 60Z" fill="{g}"/>'
                f'<path d="M42 64q6-3 12 0-1 5-6 5t-6-5Z" fill="{red}"/><path d="M35 46l9-2M61 46l-9-2M48 51l-2 5h4" {thin}/><path d="M29 44q-6 6-3 12M67 44q6 6 3 12" stroke="{red}" stroke-width="2.200" fill="none"/>')
    if what == "bolt":
        return (f'<g transform="rotate(38 48 54)"><path d="M48 28 54 39 50 40 53 48H43L46 40 42 39ZM48 80 42 69 46 68 43 60H53L50 68 54 69Z" fill="{f}"/><path d="M42 47H54V61H42Z" fill="{red}" stroke="{f}" stroke-width="2"/><path d="M42 52Q30 44 26 36 34 40 40 36 40 44 44 49ZM54 52Q66 44 70 36 62 40 56 36 56 44 52 49ZM42 56Q30 64 26 72 34 68 40 72 40 64 44 59ZM54 56Q66 64 70 72 62 68 56 72 56 64 52 59Z" fill="{f}"/><path d="M43 52h10M43 56h10" {thin}/></g>')
    if what == "cup":
        return (f'<path d="M34 41H62Q63 58 52 61L50 67H58V72H38V67H46L44 61Q33 58 34 41Z" fill="{f}"/><path d="M34 43Q22 36 23 48 25 57 37 56M62 43Q74 36 73 48 71 57 59 56" fill="none" stroke="{f}" stroke-width="3.600"/><path d="M35 46h26" {thin}/><path d="M40 57q8 4 16 0" {thin}/><circle cx="43" cy="51" r="2.300" fill="{red}"/><circle cx="48" cy="52" r="2.300" fill="{red}"/><circle cx="53" cy="51" r="2.300" fill="{red}"/><circle cx="48" cy="38" r="0" fill="{red}"/>')
    if what == "stylus":
        return (f'<path d="M28 42H50V72H28Z" fill="{f}"/><path d="M31 45H47V69H31Z" fill="{red}"/><path d="M34 51h10M34 56h7M34 61h10" stroke="{BONE}" stroke-width="1.800"/><path d="M70 34 74 38 57 66 52 70 53 63Z" fill="{f}"/><path d="M66 41l5 4" {thin}/><path d="M50 46l4-2v24l-4 4Z" fill="{f}"/>')
    if what == "boat":
        return (f'<path d="M22 54Q24 66 34 68H62Q74 66 77 48 80 42 74 42 78 46 72 52 66 58 58 58H38Q28 58 26 50Z" fill="{f}"/><path d="M50 58V34" stroke="{f}" stroke-width="2.400"/><path d="M52 36Q68 40 66 54H52Z" fill="{f}"/><path d="M55 40v12M60 42v10" {thin}/><circle cx="30" cy="62" r="2.600" fill="{g}"/><circle cx="30" cy="62" r="1.100" fill="{red}"/><path d="M37 64h26" {thin}/>'
                f'<path d="M22 73q4-4 8 0t8 0 8 0 8 0 8 0 8 0 6-1" fill="none" stroke="{red}" stroke-width="2.200"/><path d="M42 58 34 74M48 58 40 74M54 58 46 74" stroke="{f}" stroke-width="1.600"/>')
    if what == "temple":
        cols = "".join(f'<path d="M{x} 50h6v18h-6Z" fill="{f}"/><path d="M{x + 2} 51v16M{x + 4} 51v16" {thin.replace("1.500", ".9")}/>' for x in (31, 41, 50, 60))
        return f'<path d="M27 45 48 33 70 45V49H27Z" fill="{f}"/><path d="M34 44 48 36.500 62 44Z" fill="{red}"/><circle cx="48" cy="41.500" r="1.800" fill="{BONE}"/>{cols}<path d="M27 68H70V71H27ZM24 72H73V75H24Z" fill="{f}"/>'
    return (f'<path d="M26 66Q26 58 34 57L46 50Q50 46 52 40L60 41Q60 52 66 56L71 58Q73 66 70 69L28 70Z" fill="{f}"/><path d="M56 47Q60 34 76 32 72 37 77 38 71 42 74 45 66 47 67 51 61 52 58 50Z" fill="{f}"/><path d="M60 46q5-7 12-11M62 48q4-5 11-7" {thin}/>'
            f'<path d="M35 58l7 8M43 53l8 13M52 49l6 17" stroke="{red}" stroke-width="2.200"/><path d="M27 66h43" {thin}/>')


class Styx(Look):
    """Painted panels for folders, cups for apps."""

    id, name = "styx", "Greek vases (black glaze, clay)"
    home, late = "Erebus", "Erebus (Light)"
    keep = frozenset({GOLD, BONE})
    title_size, disc, knob = 1.25, 23, 24
    key = Key("disc", trim="beads", weight=1.5)  # a coin for the ferryman; carved letters
    hand = Hand("serif", 1.5, False, tip="arrow", dot="diamond")
    letters = Letters("╔╦╗║╝╩╚║", "✕□═", "!Ω✓○×", "◆", "◆", "█║", "\U000f0702")
    tabs, motion = "separator", "smooth"
    shape = {"line": "gilt", "wide": 2, "big": "4px", "small": "3px", "hot": "hot", "on_hot": "on_hot", "paper": "bg_alt", "bar": "bg_alt", "on": "gold", "on_on": "on_gold"}
    cuts = (Cut((30, 30, 30, 30), (18, 18, 18, 18)), Cut((14, 28, 14, 28), (0, 0, 0, 0)))
    parts = dress("3px", "4px", "1px solid $gilt", side="background: $bg_alt; color: $fg; border-right: 3px double $gilt;", button="background: $surface; color: $fg; border: 1px solid $gilt; border-radius: 3px; box-shadow: none;",
                  row_on="background: $hot; color: $on_hot; font-weight: 700; border-radius: 0; box-shadow: inset 0 2px 0 $hot, inset 0 3px 0 $on_hot, inset 0 -2px 0 $hot, inset 0 -3px 0 $on_hot;", row_hover="background: alpha($hot, 0.14); border-radius: 0; box-shadow: inset 0 1px 0 alpha($hot, 0.5), inset 0 -1px 0 alpha($hot, 0.5);",
                  main="background: $hot; color: $on_hot; font-weight: 700; border: 1px solid $on_hot; box-shadow: inset 0 0 0 2px $hot, inset 0 0 0 3px alpha($on_hot, 0.55);", item_hover="background: $hot; color: $on_hot; font-weight: 700; border-radius: 0;",
                  menu="background: $bg_alt; color: $fg; border: 4px double $gilt; border-radius: 4px; box-shadow: 0 8px 22px alpha($night, 0.5); padding: 8px;", card="background: $surface; color: $fg; border: 3px double $gilt; border-radius: 4px; box-shadow: none;",
                  rule="background: repeating-linear-gradient(90deg, $gilt, $gilt 7px, alpha($gilt, 0) 7px, alpha($gilt, 0) 10px); min-height: 1px;", switch_on="background: $wine;", knob="background: $gold; box-shadow: inset 0 0 0 1px alpha($on_gold, 0.5); outline: none;",
                  mark="background: $well; border: 1px solid $gilt; border-radius: 2px; box-shadow: none;", mark_on="background: $gold; color: $on_gold; border: 1px solid $gilt; border-radius: 2px; box-shadow: none;",
                  tab_on="background: $surface; color: $fg; font-weight: 700; box-shadow: inset 0 -2px 0 $hot, inset 0 -4px 0 $surface, inset 0 -5px 0 $hot; border-radius: 0;", tip="background: $gold; color: $on_gold; border: none; border-radius: 2px; box-shadow: none; font-weight: 700;",
                  fill="background: repeating-linear-gradient(90deg, $hot, $hot 8px, $gold 8px, $gold 10px); border-radius: 0;", bar="background: $bg_alt; color: $fg; border: 3px double $gilt; border-radius: 3px; box-shadow: none;")
    more4 = f"""{arrow("$bg_alt", "1px solid $gilt")}
.sidebar-pane .title {{ color: $goldlit; }}
gridview {{ background: radial-gradient(ellipse at 50% 112%, alpha($hot, 0.20), alpha($hot, 0) 46%), radial-gradient(circle at 90% 0%, alpha($nyx, 0.14), alpha($nyx, 0) 40%), $bg; }}
{controls(24)}"""

    def tones(self, t: Tones, c: dict[str, str], dark: bool) -> None:
        hot, ink, gold = c["accent"], "#140c0a", "#e3b341" if dark else "#c8921f"
        t.update(hot=hot, on_hot=C.best_fg(hot, "#fff6e6", ink), hotlit=C.ensure_contrast(hot, c["bg_alt"], 4.6), gold=gold, on_gold=C.best_fg(gold, "#fff6e6", ink), goldlit=C.ensure_contrast(gold, c["bg"], 4.6), wine="#c64552" if dark else "#a32f3d", nyx="#8ca6d9" if dark else "#5673b5",
                 gilt=C.mix(c["border"], hot, 0.55), line=C.mix(c["border"], hot, 0.55), glaze=C.mix(c["bg_alt"], "#000000", 0.35) if dark else "#2a1713", river=hot if dark else "#2a1713", well=C.mix(c["bg_alt"], "#000000", 0.35) if dark else "#fffaf0", nyxlit=C.ensure_contrast("#8ca6d9" if dark else "#5673b5", c["bg"], 4.5))

    # ------------------------------------------------------------- pictures
    @staticmethod
    def _meander(k: Ink, x0: float, y0: float, u: float, h: float, n: int, col: str, wide: float) -> None:
        for i in range(n):
            x = x0 + i * u
            k.poly((x, y0 + h), (x, y0), (x + u * 0.78, y0), (x + u * 0.78, y0 + h * 0.74), (x + u * 0.32, y0 + h * 0.74), (x + u * 0.32, y0 + h * 0.4), (x + u * 0.54, y0 + h * 0.4), close=False).stroke(col, wide)
        k.line(x0, y0 + h, x0 + n * u, y0 + h).stroke(col, wide)

    def window(self, t: Tones) -> Nine:
        """The Greek key on black glaze, and a rosette where it turns."""
        n, e = 132, 12
        surf, k = art.sheet(n, n)
        k.box(0, 0, n, n, 2).fill(t["glaze"])
        k.box(0.6, 0.6, n - 1.2, n - 1.2, 1.6).stroke(t["hot"], 1.2)
        k.box(e - 0.7, e - 0.7, n - 2 * e + 1.4, n - 2 * e + 1.4).stroke(t["hot"], 1.4)
        for turn in range(4):
            with k.at(n / 2, n / 2, turn=turn * math.pi / 2):
                with k.at(-n / 2, -n / 2):
                    self._meander(k, 18, 3, 12, 6.2, 8, t["hot"], 1.35)
        for x, y in ((6.3, 6.3), (n - 6.3, 6.3), (6.3, n - 6.3), (n - 6.3, n - 6.3)):
            for i in range(8):
                a = i / 8 * math.tau
                k.oval(x + math.cos(a) * 2.7, y + math.sin(a) * 2.7, 1.7, 0.85, a).fill(t["gold"])
            k.dot(x, y, 1.3).fill(t["wine"])
        art.hole(k, e, e, n - 2 * e, n - 2 * e)
        return Nine(art.png(surf), (72, 72, 72, 72), (36, 36, 36, 36), "round")

    inset = (12, 12, 12, 12)

    def strip(self, t: Tones) -> Strip:
        """The river: wave after wave, each one curling over, and now and then somebody's hand."""
        w, h, u = 264, 19, 22
        surf, k = art.sheet(w, h)
        k.box(0, 0, w, h).fill(t["bg"])
        k.box(0, 0, w, 2).fill(t["hot"])
        for i in range(-1, w // u + 1):
            with k.at(i * u, 3.2):
                k.svg(f"M0 0L{u} 0L{u} 3.2C{u - 3} 3.4 {u - 5.5} 5 {u - 6.5} 7.5C{u - 7.6} 10.6 {u - 11} 12.4 {u - 14} 11.2C{u - 17.4} 9.8 {u - 17} 5.8 {u - 14.2} 5.4C{u - 12} 5.1 {u - 11.2} 7.6 {u - 12.8} 8.4C{u - 10.6} 9 {u - 9.2} 6.8 {u - 10} 4.8C{u - 11.4} 1.9 {u - 17} 1.8 {u - 19} 3Q{u - 21} 3.6 0 3.2Z").fill(t["river"] if i % 6 else t["wine"])
        for x, col in ((61, t["gold"]), (193, t["nyx"])):  # a coin and a soul that sank
            k.dot(x, 14.6, 2.2).fill(col)
            k.dot(x, 14.6, 1.1).stroke(t["bg"], 0.6)
        return Strip(art.png(surf), w, h)

    def control(self, t: Tones, name: str, over: bool = False) -> bytes:
        """A pomegranate, a gold coin with the square of its stamp, and the moon on silver."""
        n = self.knob
        surf, k = art.sheet(n, n)
        c, ink = n / 2, "#1a0f0c"
        col = {"close": t["wine"], "max": t["gold"], "min": t["nyx"]}[name]
        if over:
            k.glow(c, c, c, col, 1)
        if name == "close":
            k.poly((c - 3.2, 6.4), (c - 3.8, 1.8), (c - 1.4, 3.8), (c, 1.4), (c + 1.4, 3.8), (c + 3.8, 1.8), (c + 3.2, 6.4)).fill(C.mix(col, ink, 0.25))
            k.dot(c, 13.4, 8).fill(C.mix(col, ink, 0.45))
            k.dot(c, 13.4, 7).fill(C.mix(col, "#ffffff", 0.12) if over else col)
            q, y = 2.8, 13.4
            if over:
                k.line(c - q, y - q, c + q, y + q).line(c - q, y + q, c + q, y - q).stroke("#fff6e6", 1.8)
            else:
                k.svg(f"M{c - 3.6} {y}Q{c} {y - 6.6} {c + 3.6} {y}Q{c} {y + 6.6} {c - 3.6} {y}Z").fill(ink)
                for dx, dy in ((-1.5, 0), (1.5, 0), (0, -1.7), (0, 1.7)):
                    k.dot(c + dx, y + dy, 1).fill("#ff8a8f")
            return art.png(surf)
        k.dot(c, c, 9.2).fill(C.mix(col, ink, 0.45))
        k.dot(c - 0.3, c - 0.4, 8.2).fill(col)
        for i in range(16):
            a = i / 16 * math.tau
            k.dot(c + math.cos(a) * 6.7, c + math.sin(a) * 6.7, 0.55).fill(C.mix(col, ink, 0.45))
        if name == "max":
            k.box(c - 3.2, c - 3.2, 6.4, 6.4).fill(ink if over else C.mix(col, ink, 0.4))
            if not over:
                k.line(c - 3.2, c, c + 3.2, c).line(c, c - 3.2, c, c + 3.2).stroke(col, 1)
        elif over:
            k.line(c - 3.6, c, c + 3.6, c).stroke(ink, 2)
        else:
            k.svg(f"M{c + 2.4} {c - 4}C{c - 4.6} {c - 4.4} {c - 4.6} {c + 4.4} {c + 2.4} {c + 4}C{c - 1.4} {c + 2} {c - 1.4} {c - 2} {c + 2.4} {c - 4}Z").fill(ink)
        return art.png(surf)

    def plate(self, t: Tones, fill: str, bar: bool) -> str:
        hot, glaze = t["hot"], t["glaze"]
        e = 5 if bar else 9
        out = f'<path d="M0 0H{N}V{N}H0Z" fill="{glaze}"/><path d="M.75 .75H{N - .75}V{N - .75}H.75Z" fill="none" stroke="{hot}" stroke-width="1.500"/><path d="M{e} {e}H{N - e}V{N - e}H{e}Z" fill="{fill}" stroke="{hot}" stroke-width="1.200"/>'
        if bar:  # turned corners only: there is no room for more
            return out + "".join(f'<g transform="translate({x} {y}) scale({a} {b})"><path d="M0 0H22V11H0Z" fill="{glaze}"/><path d="M3 11V3H20V9H8V6H14" fill="none" stroke="{hot}" stroke-width="1.400"/></g>' for x, y, a, b in ((0, 0, 1, 1), (N, 0, -1, 1), (0, N, 1, -1), (N, N, -1, -1)))
        return out + "".join(f'<g transform="translate({x} {y}) scale({a} {b})"><path d="M0 0H26V26H0Z" fill="{glaze}"/><path d="M1 26V1H26" fill="none" stroke="{hot}" stroke-width="1.500"/><path d="M5 25V5H25V10H10V25ZM15 25V15H25V20H20V25Z" fill="none" stroke="{hot}" stroke-width="1.500"/><circle cx="25" cy="25" r="0" fill="{hot}"/></g>'
                             for x, y, a, b in ((0, 0, 1, 1), (N, 0, -1, 1), (0, N, 1, -1), (N, N, -1, -1)))

    # ------------------------------------------------------------- GTK 3, Xfwm4
    def gtk3(self, p, t: Tones) -> None:
        p["header"] += f" border-bottom: 4px double {t['hot']};"

    def faces(self, t: Tones, disc: Callable[..., str]) -> tuple[dict[str, str], str]:
        return {"": disc(t["nyx"], "#1a0f0c"), ".close": disc(t["wine"], "#1a0f0c") + " color: #fff6e6;", ".maximize": disc(t["gold"], "#1a0f0c"), ":hover": disc(t["hot"], "#1a0f0c") + " color: #1a0f0c;"}, "#1a0f0c"

    def frame3(self, t: Tones) -> tuple[str, int]:
        return f"0 0 0 1px {t['hot']}, 0 0 0 5px {t['glaze']}, 0 0 0 6px {t['hot']}, 0 12px 28px 4px alpha(#000000, 0.45)", 2

    def xfwm(self, b, name: str, over: bool, down: bool) -> None:
        if name in self.known:
            b.disc("#1a0f0c", b.r + 1)
            b.disc({"close": "wine", "hide": "nyx"}.get(name, "gold"))
            b.sign("#fff6e6" if name == "close" else "#1a0f0c", 2 if over or down else 1.5)
        else:
            b.sign("fg", 1.6)

    # ---------------------------------------------------------------- icons
    def folder(self, what: str) -> str:
        if what in FILES:
            return self._shard(what)
        if what.startswith("trash"):
            return self._amphora(what.endswith("full"))
        figure, black = PANEL[what]
        ground, f = (CLAY, GLAZE) if black else (GLAZE, CLAY)
        edge = "" if black else f'<path d="{BACK}M5 25H91V79H5Z" fill="none" stroke="{EARTH}" stroke-width="1.600"/>'
        back = GLAZE if black else CLAY2
        rays = "".join(f"M{12 + i * 8} 26 {16 + i * 8} 17 {20 + i * 8} 26Z" for i in range(9))
        return (f'<path d="{BACK}" fill="{back}" stroke="{EARTH}" stroke-width="1.600"/><path d="{rays}" fill="{CLAY if black else GLAZE}"/><path d="{FRONT}" fill="{ground}"/>{edge}<path d="M5 25H91V34H5Z" fill="{f}"/>{_key(8, 88, 27, 5, 10, ground, 1.3)}'
                f'<path d="M5 75.500H91" stroke="{f}" stroke-width="2"/><path d="M8 34V75M88 34V75" stroke="{f}" stroke-width="1.600"/><g transform="translate(0 1)">{_figure(figure, f, ground, POME)}</g><path d="{FRONT}" fill="none" stroke="{GLAZE if black else EARTH}" stroke-width="2"/>'
                f'<path d="M7 27.500V77" stroke="{BONE}" stroke-width="1" opacity=".35"/>')

    @staticmethod
    def _shard(what: str) -> str:
        """A piece of a broken pot: the paper of the people."""
        d = "M24 9 50 4 73 12 76 40 70 66 55 79 30 76 20 52Z"
        page = f'<path d="{d}" fill="{CLAY2}" transform="translate(1.500 2.500)"/><path d="{d}" fill="{CLAY}"/><path d="M24 9 50 4 73 12 74 21 49 13 24 18Z" fill="{GLAZE}"/><path d="{d}" fill="none" stroke="{EARTH}" stroke-width="2.200" stroke-linejoin="round"/><path d="M26 25 49 20 74 28" fill="none" stroke="{GLAZE}" stroke-width="1.600"/><path d="M62 74l-6-9 5-8-3-6" fill="none" stroke="{CLAY2}" stroke-width="1.800"/>'
        if what == "text":
            return page + f'<path d="M29 34h40M28 43h36M29 52h40M31 61h22" stroke="{GLAZE}" stroke-width="3.200" stroke-dasharray="7 2.500 4 2.500 9 2.500"/>'
        if what == "image":
            return page + f'<path d="M58 72Q56 62 60 58 66 50 60 38 54 28 42 30 34 32 34 40L29 49 33 50 32 54 35 56 34 61 42 62 42 72Z" fill="{GLAZE}"/><path d="M35 38Q46 26 62 38M38 43l5-1" stroke="{POME}" stroke-width="3" fill="none"/><path d="M40 44.500l5-1.500M35 56h5" stroke="{CLAY}" stroke-width="1.600"/><path d="M56 42q3 6-1 12" stroke="{CLAY}" stroke-width="1.400" fill="none"/>'
        return page + f'<g transform="translate(0 {6 if what == "archive" else -5})">' + (sign("music", GLAZE, 4.6, "square") if what == "audio" else f'<path d="{ON_PAPER[what]}" fill="{GLAZE if what == "video" else "none"}" stroke="{GLAZE}" stroke-width="4.600" stroke-linejoin="miter"/>') + "</g>"

    @staticmethod
    def _amphora(full: bool) -> str:
        body = "M40 6H56V10H54V20Q74 28 72 44 70 62 55 72L58 79H38L41 72Q26 62 24 44 22 28 42 20V10H40Z"
        fire = f'<path d="M38 8Q28 -2 40 -12 39 -4 45 -4 44 -12 54 -16 52 -6 58 -4 61 0 57 8Z" fill="{POME}" transform="translate(0 6)"/><path d="M43 10Q38 4 45 0 46 4 50 3 50 0 53 -3 54 4 54 10Z" fill="{GOLD}"/>' if full else ""
        inner = f'<path d="M30 40Q48 34 66 40V54Q48 60 30 54Z" fill="{CLAY}"/>' + (f'<path d="M36 52Q32 42 42 38 41 43 45 43 46 38 52 36 51 42 57 43 61 47 58 53Q48 56 36 52Z" fill="{POME}"/>' if full else f'<path d="M34 47q4-5 8 0t8 0 8 0 5 0" fill="none" stroke="{GLAZE}" stroke-width="2.600"/>')
        return (f'{fire}<path d="M42 12Q26 10 28 28M54 12Q70 10 68 28" fill="none" stroke="{GLAZE}" stroke-width="4.500"/><path d="M42 12Q26 10 28 28M54 12Q70 10 68 28" fill="none" stroke="{EARTH}" stroke-width="1.400"/><path d="{body}" fill="{GLAZE}" stroke="{EARTH}" stroke-width="1.600" stroke-linejoin="round"/>{inner}'
                f'<path d="M29 37Q48 31 67 37M29 57Q48 63 67 57" fill="none" stroke="{CLAY}" stroke-width="1.800"/><path d="M41 72 48 60 55 72ZM34 66 40 58 43 70ZM62 66 56 58 53 70Z" fill="{CLAY}"/><path d="M29 32q2-6 9-9" fill="none" stroke="{BONE}" stroke-width="2" stroke-linecap="round" opacity=".6"/>')

    def app(self, cr: cairo.Context, s: cairo.ImageSurface, t: Callable[[str], str], seed: int) -> None:
        """A drinking cup from above: whoever empties it finds the logo at the bottom."""
        m, cy = S / 2, S / 2
        black, clay, gold = t(GLAZE), t(CLAY), t(GOLD)
        ground, figure = ((black, clay), (clay, black), (black, clay), (t(BONE), t(POME)), (black, clay), (t(POME), t(BONE)))[seed % 6]
        cr.set_line_join(cairo.LINE_JOIN_MITER)
        for side in (-1, 1):  # its handles
            for col, w in ((t(EARTH), 15), (black, 11)):
                cr.new_sub_path()
                cr.move_to(m + side * 66, cy - 25)
                cr.curve_to(m + side * 98, cy - 30, m + side * 98, cy + 30, m + side * 66, cy + 25)
                use(cr, col)
                cr.set_line_width(w)
                cr.stroke()
        for r, col in ((80, t(EARTH)), (78, black), (74.5, figure if ground == black else clay), (73, ground if ground != t(BONE) else black)):
            cr.arc(m, cy, r, 0, math.tau)
            use(cr, col)
            cr.fill()
        outer = ground if ground != t(BONE) else black
        line = figure if ground != t(BONE) else clay
        n, r0, r1 = 20, 60.0, 70.0

        def p(i: float, q: float) -> tuple[float, float]:
            a, r = i / n * math.tau, r0 + (r1 - r0) * q
            return m + math.cos(a) * r, cy + math.sin(a) * r
        use(cr, line)
        cr.set_line_width(2.5)
        for i in range(n):  # the key, bent into a ring
            for j, (u, q) in enumerate(((0, 0), (0, 1), (0.4, 1), (0.78, 1), (0.78, 0.28), (0.34, 0.28), (0.34, 0.64), (0.56, 0.64))):
                (cr.line_to if j else cr.move_to)(*p(i + u, q))
            cr.stroke()
        for r, w in ((60, 2.5), (56.5, 1.6)):
            cr.arc(m, cy, r, 0, math.tau)
            cr.set_line_width(w)
            cr.stroke()
        cr.arc(m, cy, 55.5, 0, math.tau)
        g = cairo.RadialGradient(m - 14, cy - 18, 6, m, cy, 58)
        g.add_color_stop_rgb(0, *C.to_rgbf(C.mix(ground, "#ffffff", 0.16)))
        g.add_color_stop_rgb(1, *C.to_rgbf(ground))
        cr.set_source(g)
        cr.fill()
        cr.new_sub_path()  # the glaze shines
        cr.arc(m, cy, 76.4, 3.6, 4.6)
        use(cr, t(BONE), 0.55)
        cr.set_line_width(2.4)
        cr.stroke()
        flat, x, y = fit(s, 72, 84, cy)
        edge = t(BONE) if C.is_dark(ground) else black
        spread(cr, flat, x, y + 1.4, 3.6, black, 18)
        spread(cr, flat, x, y, 2.6, edge, 18)
        put(cr, flat, x, y)
        if seed % 5 == 2:
            roll = dice(seed)
            for _ in range(3):  # what is left of the wine
                a = roll() * math.tau
                cr.arc(m + math.cos(a) * 49, cy + math.sin(a) * 49, 1.6 + roll() * 1.8, 0, math.tau)
                use(cr, t(POME))
                cr.fill()

    # ---------------------------------------------------------------- words
    def prompt(self, nerd: bool) -> Prompt:
        return Prompt([Bit("Ω ", "goldlit", bold=True), Bit("{dir}", "hotlit", bold=True)], [Bit(" · ", "muted"), Bit("{branch}", "nyxlit")],
                      [Bit("≈", "nyxlit", bold=True), Bit("❯", "hotlit", bold=True)], [Bit("≈", "red", bold=True), Bit("❯", "red", bold=True)], [Bit("no coin, no crossing: {code}", "red")])

    def bar(self, c: dict[str, str], t: Tones, dark: bool, on: Callable[[str], str]) -> Bar:
        back = c["bg_alt"]
        dim = C.ensure_contrast(c["muted"], back, 4.5)
        return Bar(back, dim, "back", [Cell(" Ω {session} ", t["on_hot"], t["hot"], True), Cell("", t["glaze"], t["glaze"]), Cell("", t["gold"], t["gold"])],
                   [Cell("souls aboard: {windows} ", dim), Cell("", t["wine"], t["wine"]), Cell(" {dir} ", c["fg"], c["surface"]), Cell(" {clock} ", t["on_gold"], t["gold"], True)],
                   [Cell(" {n} {name} ", dim)], [Cell(" {n} {name} ", t["on_hot"], t["hot"], True)], Cell(" CHARON ", on(t["nyx"]), t["nyx"], True))

    ask, rofi_size = "whom do you seek?", 22
    rofi_field = "border: 0 0 2px 0; border-color: $gold; background-color: $well;"
    rofi_on = "border: 0 0 0 5px; border-color: $gold;"

    def rofi_title(self) -> str:
        return "Erebus"

    def lock(self, k: Lock) -> list[str]:
        t = k.t
        return [*locked(k, t["gold"], t["hot"], k.c["bg_alt"], 2, "one coin for the ferryman"), k.shape(580, 310, 0, 40, "rgba(00000000)", k.rgb(t["hot"]), 0, thick=1)]
