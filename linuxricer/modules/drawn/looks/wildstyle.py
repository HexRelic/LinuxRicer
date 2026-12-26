"""Wildstyle: a wall in the train yard. Everything is a sticker, cut by hand and slapped on, with a hard shadow and no blur."""

from __future__ import annotations

import math
from typing import Callable

import cairo

from ....core import color as C
from ....core.scenes.ink import dice
from .. import art
from ..look import Bar, Bit, Cell, Cut, Hand, Key, Letters, Lock, Look, Nine, Parts, Prompt, Strip, Tones
from ..shapes import N, box
from ..signs import FILES, SIGN, SOLID
from ..stamp import S, alphas, is_tile, put, spread, surface, use
from ..widgets import SMALL, arrow, controls

INK, CHROME = "#05081a", "#f2f5ff"
LIME, PINK, SUN, BLUE, GRAPE, AQUA, CLAY, MINT = "#c6ff3d", "#ff3d9e", "#ffd84d", "#5b8cff", "#a45cff", "#22e6f2", "#ff7a45", "#3bf0a5"
# every folder is a throw-up of its own: it fades from one can into another, and the letters stand in a third
FADE = {"folder": (LIME, MINT, SUN), "documents": (AQUA, BLUE, CHROME), "download": (SUN, LIME, CHROME), "music": (PINK, CLAY, SUN), "pictures": (GRAPE, PINK, AQUA),
        "videos": (CLAY, SUN, CHROME), "projects": (BLUE, GRAPE, LIME), "public": (SUN, PINK, CHROME), "templates": (MINT, AQUA, SUN), "desktop": (AQUA, GRAPE, SUN),
        "home": (PINK, GRAPE, LIME), "remote": (BLUE, AQUA, SUN)}
CROWN = "M33 65 30 46 40 53 48 41 56 53 66 46 63 65Z"
DRIPS = "M22 74v8.500q0 3 2.500 3t2.500-3V74ZM44 74v4q0 2.500 2.200 2.500t2.200-2.500v-4ZM69 73v11q0 3 2.600 3t2.600-3V73Z"


def _star(x: float, y: float, r: float, col: str = CHROME) -> str:
    q = r * 0.2
    return (f'<path d="M{x} {y - r}L{x + q} {y - q}L{x + r} {y}L{x + q} {y + q}L{x} {y + r}L{x - q} {y + q}L{x - r} {y}L{x - q} {y - q}Z" fill="{col}" stroke="{INK}" '
            'stroke-width="2.4" stroke-linejoin="round" paint-order="stroke"/>')


def _fat(d: str, solid: bool, col: str, wide: float = 7) -> str:
    """A sign as bubble letters: thrown up in one colour, pushed out to the lower right, with a wet highlight."""
    if solid:
        return (f'<path d="{d}" transform="translate(3 3.500)" fill="{INK}" stroke="{INK}" stroke-width="9" stroke-linejoin="round"/>'
                f'<path d="{d}" fill="{INK}" stroke="{INK}" stroke-width="10" stroke-linejoin="round"/><path d="{d}" fill="{col}" stroke="{col}" stroke-width="4" stroke-linejoin="round"/>')
    line = 'fill="none" stroke-linecap="round" stroke-linejoin="round"'
    return (f'<path d="{d}" transform="translate(3 3.500)" {line} stroke="{INK}" stroke-width="{wide + 5}"/><path d="{d}" {line} stroke="{INK}" stroke-width="{wide + 6}"/>'
            f'<path d="{d}" {line} stroke="{col}" stroke-width="{wide}"/><path d="{d}" transform="translate(-1 -1.500)" {line} stroke="#ffffff" stroke-width="1.6" stroke-dasharray="7 9"/>')


def _paper(inside: str, tilt: float = -3) -> str:
    """A sticker with nothing on it yet."""
    d = "M20 5 72 3 78 11 77 77 70 80 19 79 16 73 17 9Z"
    return (f'<g transform="rotate({tilt} 48 42)"><path d="{d}" transform="translate(4 4)" fill="{PINK}" stroke="{PINK}" stroke-width="3" stroke-linejoin="round"/>'
            f'<path d="{d}" fill="{CHROME}" stroke="{INK}" stroke-width="3.6" stroke-linejoin="round"/>{inside}</g>')


class Wildstyle(Look):
    """Stickers with a keyline, colour fades with drips, and marker strokes for what is chosen."""

    id, name = "wildstyle", "Wildstyle (stickers and drips)"
    home, late = "Wildstyle Night Yard", "Wildstyle Chrome Wall"
    tabs, motion = "slant", "elastic"
    title_size, disc, slap, under, knob = 1.35, 25, 1.0, 12, 24
    key = Key("slant", trim="drips", weight=2, shadow="slap")  # a sticker slapped on at an angle; a fat marker
    hand = Hand(w=2.5, round=False, dot="bar", tip="dart", bars="zigzag")
    letters = Letters("▛▀▜▐▟▄▙▌", "✖■▬", "!✶✔▪✖", "➤", "▪", "█▒", "\U000f0665")
    shape = {"line": "edge", "wide": 2, "big": "6px 18px 7px 20px", "small": "4px 12px 5px 14px", "hot": "hot", "on_hot": "on_hot", "paper": "surface", "bar": "bg_alt",
             "on": "spray", "on_on": "on_spray", "tile": "6px 18px 7px 20px"}
    cuts = (Cut((26, 32, 32, 26), (14, 19, 20, 14)), Cut((15, 21, 20, 20), (0, 0, 3, 0)))
    parts: Parts = {
        "header": "background: $bg_alt; color: $fg; border: none; box-shadow: none;",
        "side": "background: $bg_alt; color: $fg; border-right: 2px solid $edge;",
        "side_header": "background: none; border-color: transparent; color: $spray;",
        "row_hover": "background: alpha($hot, 0.18); border-radius: 4px 12px 5px 14px;",
        "row_on": "background: $hot; color: $on_hot; font-weight: 700; border-radius: 4px 12px 5px 14px; box-shadow: 3px 3px 0 $slap;",
        "button": "background: $surface; color: $fg; border: 2px solid $edge; border-radius: 4px 12px 5px 14px; box-shadow: 3px 3px 0 $slap; margin-right: 3px; margin-bottom: 3px; "
                  "transition: 70ms;",
        "button_hover": "background: $hot; color: $on_hot;",
        "button_down": "background: $spray; color: $on_spray; box-shadow: 0 0 0 $slap;",
        "main": "background: $hot; color: $on_hot; font-weight: 700;",
        "danger": "background: $red; color: $red_fg;",
        "entry": "background: $surface; color: $fg; border: 2px solid $edge; border-radius: 3px 10px 4px 12px; box-shadow: none; outline: none;",
        "entry_focus": "box-shadow: 3px 3px 0 $hot;",
        "menu": "background: $surface; color: $fg; border: 2px solid $edge; border-radius: 6px 18px 7px 20px; box-shadow: 5px 5px 0 $slap; padding: 8px;",
        "item": "border-radius: 4px 12px 5px 14px;",
        "item_hover": "background: $hot; color: $on_hot; font-weight: 700; border-radius: 4px 12px 5px 14px;",
        "rule": "background: $slap; min-height: 2px;",
        "card": "background: $surface; color: $fg; border: 2px solid $edge; border-radius: 6px 18px 7px 20px; box-shadow: 5px 5px 0 $slap2;",
        "tab_on": "background: $spray; color: $on_spray; font-weight: 700; border-radius: 4px 12px 5px 14px;",
        "thing_hover": "background: alpha($spray, 0.18); border-radius: 6px 18px 7px 20px;",
        "thing_on": "background: $hot; color: $on_hot; border-radius: 6px 18px 7px 20px; box-shadow: 4px 4px 0 $slap;",
        "mark": "background: $surface; border: 2px solid $edge; box-shadow: none;",
        "mark_on": "background: $hot; color: $on_hot; border: 2px solid $edge; box-shadow: 2px 2px 0 $slap;",
        "switch": "background: $surface; border: 2px solid $edge; box-shadow: none;",
        "switch_on": "background: linear-gradient(90deg, $spray, $hot);",
        "knob": "background: $chrome; box-shadow: 0 0 0 2px $ink; outline: none;",
        "trough": "background: $surface; box-shadow: inset 0 0 0 2px $edge; border-radius: 3px 8px 4px 9px;",
        "fill": "background: linear-gradient(90deg, $spray, $hot); border-radius: 3px 8px 4px 9px;",
        "tip": "background: $chrome; color: $ink; border: 2px solid $ink; border-radius: 3px 10px 4px 11px; box-shadow: none; font-weight: 700;",
        "toast": "background: $hot; color: $on_hot; border: 2px solid $edge; border-radius: 6px 18px 7px 20px; box-shadow: 4px 4px 0 $slap; font-weight: 700;",
        "control": "border: none; border-radius: 50%; box-shadow: none; background: none; color: transparent;",
        "bar": "background: $bg_alt; color: $fg; border: 2px solid $edge; border-radius: 6px 18px 7px 20px; box-shadow: 4px 4px 0 $slap;",
    }
    more4 = f"""{SMALL}
{arrow("$surface", "2px solid $edge")}
.sidebar-pane .title {{ color: $spray; }}
gridview {{ background: radial-gradient(circle, alpha($spray, 0.13) 1px, alpha($spray, 0) 1.7px) 0 0 / 9px 9px, radial-gradient(circle at 100% 100%, alpha($aqua, 0.16), alpha($aqua, 0) 60%), $bg; }}
{controls(24)}
@keyframes lr-slap {{ 0% {{ transform: rotate(-5deg) scale(1.12); }} 60% {{ transform: rotate(2deg) scale(0.98); }} }}
gridview > child:hover picture, gridview > child:hover image {{ animation: lr-slap 0.22s ease-out; }}"""

    def tones(self, t: Tones, c: dict[str, str], dark: bool) -> None:
        hot, spray = c["accent"], c["accent2"]
        ink = C.mix(c["bg"], "#000000", 0.6) if dark else c["fg"]
        t.update(ink=ink, edge=C.mix(c["fg"], c["bg"], 0.12) if dark else c["fg"], chrome=C.mix(c["fg"], "#ffffff", 0.5) if dark else "#ffffff", hot=hot, on_hot=C.best_fg(hot, "#ffffff", ink),
                 spray=spray, on_spray=C.best_fg(spray, "#ffffff", ink), slap=spray if dark else C.mix(spray, "#ffffff", 0.35), slap2=C.mix(c["cyan"], c["bg"], 0.35), aqua=c["cyan"])
        # paint is loud at any hour; words need the darker tones by day
        t.update(can1=hot if dark else C.lit(hot, 0.52), can2=c["cyan"] if dark else C.lit(c["cyan"], 0.52), can3=spray if dark else C.lit(spray, 0.56))

    # ------------------------------------------------------------- pictures
    def window(self, t: Tones) -> Nine:
        """Cut out of white vinyl by hand, and its shadow on the wall."""
        w = 120
        surf, k = art.sheet(w, w)
        c = k.c
        far, top = 5, 0  # the shadow; the sticker

        def cut(i: float, d: float) -> None:
            """The outline, ``i`` in from the edge and moved by ``d``: no two corners the same, no side quite straight."""
            a, b = i + d + top, w - far - i + d
            r = [max(0.0, x - i) for x in (6, 15, 7, 17)]
            c.move_to(a + r[0], a)
            k.quad(w / 2, a + (0.9 if not d else 0), b - r[1], a)
            k.quad(b, a, b, a + r[1])
            k.quad(b - 0.9, w / 2, b, b - r[2])
            k.quad(b, b, b - r[2], b)
            k.quad(w / 2, b - 0.9, a + r[3], b)
            k.quad(a, b, a, b - r[3])
            k.quad(a + 0.9, w / 2, a, a + r[0])
            k.quad(a, a, a + r[0], a)
            c.close_path()
        cut(0, far)
        k.fill(t["slap"])
        cut(0, 0)
        k.fill(t["ink"])
        cut(1.4, 0)
        k.fill(t["chrome"])
        cut(4.6, 0)
        k.fill(t["ink"])
        art.hole(k, 7, 7, w - far - 14, w - far - 14)
        return Nine(art.png(surf), (40, 50, 50, 40), (20, 25, 25, 20))

    inset = (7, 12, 12, 7)

    def strip(self, t: Tones) -> Strip:
        """The colour of the bar is still wet."""
        w, h = 236, 17
        surf, k = art.sheet(w, h)
        roll = dice(11)
        k.box(0, 0, w, h).fill(t["bg"])
        g = cairo.LinearGradient(0, 0, w, 0)
        k.shade(g, [(0, t["can1"]), (0.36, t["can2"]), (0.68, t["can3"]), (1, t["can1"])])
        k.box(0, 0, w, 5)
        x = 5.0
        while x < w - 6:
            wide, long = 2.2 + roll() * 2.6, 3 + roll() ** 2 * 10
            k.c.move_to(x - wide * 1.6, 5)
            k.quad(x, 5, x, 5 + long * 0.5)
            k.c.line_to(x, 5 + long - wide / 2)
            k.c.arc_negative(x + wide / 2, 5 + long - wide / 2, wide / 2, math.pi, 0)
            k.c.line_to(x + wide, 5 + long * 0.5)
            k.quad(x + wide, 5, x + wide * 2.6, 5)
            k.c.close_path()
            x += 11 + roll() * 20
        k.c.fill()
        k.box(0, 0, w, 1.2).fill(t["ink"], 0.55)
        return Strip(art.png(surf), w, h)

    def control(self, t: Tones, name: str, over: bool = False) -> bytes:
        """The cap of a spray can, from above."""
        n = self.knob
        surf, k = art.sheet(n, n)
        col = {"close": t["can3"], "max": t["can1"], "min": t["can2"]}[name]
        c, r = n / 2, n * 0.4
        if over:  # it sprays
            roll = dice(5)
            for _ in range(46):
                a, d = roll() * math.tau, r * (0.75 + roll() * 0.55)
                k.dot(c + math.cos(a) * d, c + math.sin(a) * d, 0.3 + roll() * 0.8).fill(col, 0.9)
            r *= 0.86
        k.dot(c + 1.3, c + 1.5, r).fill(t["ink"])
        k.dot(c, c, r).fill(t["ink"])
        k.dot(c, c, r - 1.5).fill(t["chrome"])
        k.dot(c, c, r - 2.8).fill(col)
        k.dot(c - r * 0.22, c - r * 0.26, r * 0.34).fill(C.mix(col, "#ffffff", 0.55))
        k.dot(c + 0.4, c + 0.6, 1.5).fill(t["ink"])
        return art.png(surf)

    def plate(self, t: Tones, fill: str, bar: bool) -> str:
        far = 3.5 if bar else 5
        r = (5, 12, 6, 13) if bar else (7, 19, 8, 21)
        e = N - far

        def sheet(i: float, d: float, col: str, more: str = "") -> str:
            q = tuple(max(0, x - i) for x in r)
            return f'<path d="{box(i + d, i + d, e - i + d, e - i + d, q)}" fill="{col}"{more}/>'
        a, b = (1, 2.8) if bar else (1.4, 4.2)
        return sheet(0, far, t["slap"]) + sheet(0, 0, t["ink"]) + sheet(a, 0, t["chrome"]) + sheet(b, 0, t["ink"]) + sheet(b + 1.2, 0, fill)

    # ------------------------------------------------------------- GTK 3, Xfwm4
    def gtk3(self, p: Parts, t: Tones) -> None:
        p["header"] += f" border-bottom: 3px solid {t['hot']};"

    def faces(self, t: Tones, disc: Callable[..., str]) -> tuple[dict[str, str], str]:
        return {"": disc(t["aqua"], t["chrome"]), ".close": disc(t["spray"], t["chrome"]), ".maximize": disc(t["hot"], t["chrome"]), ":hover": f"color: {t['ink']};"}, f"alpha({t['ink']}, 0)"

    def frame3(self, t: Tones) -> tuple[str, int]:
        return f"0 0 0 2px {t['ink']}, 0 0 0 5px {t['chrome']}, 0 0 0 6px {t['ink']}, 6px 6px 0 6px {t['slap']}", 6

    def xfwm(self, b, name: str, over: bool, down: bool) -> None:
        col = {"close": "spray", "hide": "aqua"}.get(name, "hot")
        if name not in self.known:
            b.sign("fg", 1.8)
            return
        b.disc("ink", b.r + 1.4)
        b.disc("chrome")
        b.disc(col, b.r - 1.5)
        b.sign("ink", 1.8) if over or down else b.disc("ink", 1.7)

    # ---------------------------------------------------------------- icons
    def folder(self, what: str) -> str:
        if what in FILES:
            return self._file(what)
        if what.startswith("trash"):
            return self._drum(what.endswith("full"))
        a, b, letters = FADE[what]
        back = "M8 40 9 14Q10 9 15 9L34 8Q38 8 40 11L44 17 82 15Q88 15 88 21V34Z"
        front = "M4.500 31Q4 27 8 27L87 23.500Q92 23.500 91.500 28L88 71Q87.500 75 83 75L14 77.500Q9.500 77.500 9 73Z"
        whole = back + front + DRIPS
        sign = SIGN[what] or CROWN
        dots = "".join(f'<circle cx="{12 + i * 7.4 + (j % 2) * 3.7:.1f}" cy="{75 - j * 6}" r="{2.5 - j * 0.55:.2f}"/>' for j in range(4) for i in range(11))
        return (f'<defs><linearGradient id="f" x1="0" y1="0" x2=".35" y2="1"><stop offset=".12" stop-color="{a}"/><stop offset=".92" stop-color="{b}"/></linearGradient><clipPath id="c"><path d="{front}"/></clipPath></defs>'
                f'<path d="{whole}" fill="{CHROME}" stroke="{CHROME}" stroke-width="9" stroke-linejoin="round"/><path d="{whole}" fill="{INK}" stroke="{INK}" stroke-width="5.4" stroke-linejoin="round"/>'
                f'<path d="{back}" fill="{b}"/><path d="M14 22 82 18.500" stroke="{INK}" stroke-width="0" fill="none"/><path d="{front}" fill="{INK}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
                f'<path d="{front}{DRIPS}" fill="url(#f)"/><g clip-path="url(#c)"><g fill="{INK}" opacity=".2">{dots}</g><path d="M4 27 91 23.500V30L4 34Z" fill="#ffffff" opacity=".55"/></g>'
                f'{_fat(sign, what in SOLID or what == "folder", letters, 5 if what == "remote" else 7)}{self._more(what, letters)}{_star(83, 21, 9)}')

    @staticmethod
    def _more(what: str, col: str) -> str:
        """The heads of the notes, the knots of the net, the sun over the hills."""
        spots = {"music": ((38, 65, 6.5), (55, 60, 6.5)), "public": ((37, 55, 6), (59, 45, 6), (59, 65, 6)), "pictures": ((60, 45, 4.5),)}.get(what, ())
        return "".join(f'<circle cx="{x}" cy="{y}" r="{r + 2.8}" fill="{INK}"/>' for x, y, r in spots) + "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{col}"/>' for x, y, r in spots)

    @staticmethod
    def _file(what: str) -> str:
        if what == "text":  # a tag nobody can read, except those who can
            return _paper(f'<path d="M23 15 71 13.500 71.500 28 23.500 29Z" fill="{PINK}" stroke="{INK}" stroke-width="2.6" stroke-linejoin="round"/><path d="M30 22h34" stroke="{CHROME}" stroke-width="3.4" stroke-linecap="round"/>'
                          f'<path d="M25 47q6-14 9-3t8-6q4-6 5 4t9-7q3 14 12-1M26 65q4-11 8-2t9-5q3-4 5 3l8-8M61 57l8 1-4 7" fill="none" stroke="{INK}" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"/>')
        if what == "image":  # a wall, photographed before it is buffed
            return _paper(f'<path d="M22 11 73 9.500 72.500 58 22.500 59Z" fill="{AQUA}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/><path d="M22 45 73 43v15L22.500 59Z" fill="{GRAPE}"/>'
                          f'<path d="M22 45 73 43" stroke="{INK}" stroke-width="2"/>{_star(65, 20, 7, SUN)}<g transform="translate(0 -17) scale(1 .96)">{_fat("M30 63V48q8-6 8 1t-8 4l9 10M52 48q-9-1-8 7t8 7M57 63V48h9M57 55h7M57 63h9", False, LIME, 5)}</g>'
                          f'<path d="M30 69h22" stroke="{INK}" stroke-width="3" stroke-linecap="round"/>', 3)
        if what == "audio":  # a boombox
            return (f'<g transform="rotate(-3 48 44)"><path d="M26 26V14q0-4 4-4h36q4 0 4 4v12" fill="none" stroke="{INK}" stroke-width="7"/><path d="M26 26V14q0-4 4-4h36q4 0 4 4v12" fill="none" stroke="{CHROME}" stroke-width="2.4"/>'
                    f'<path d="M11 30h81v46H11Z" fill="{PINK}"/><path d="M7 25h82v48H7Z" fill="{SUN}" stroke="{INK}" stroke-width="3.6" stroke-linejoin="round"/><path d="M33 31h30v9H33Z" fill="{AQUA}" stroke="{INK}" stroke-width="2.6"/>'
                    + "".join(f'<circle cx="{x}" cy="54" r="14.5" fill="{CHROME}" stroke="{INK}" stroke-width="3"/><circle cx="{x}" cy="54" r="8" fill="{PINK}" stroke="{INK}" stroke-width="2.6"/><circle cx="{x}" cy="54" r="2.6" fill="{INK}"/>'
                              for x in (25, 71))
                    + f'<path d="M41 47h14M41 53h14M41 59h14" stroke="{INK}" stroke-width="2.6" stroke-linecap="round"/><path d="M11 31h14" stroke="{INK}" stroke-width="3" stroke-linecap="round"/></g>')
        if what == "video":  # it was filmed on tape
            return (f'<g transform="rotate(3 48 44)"><path d="M10 23h80v52H10Z" fill="{PINK}"/><path d="M6 18h80v52H6Z" fill="{BLUE}" stroke="{INK}" stroke-width="3.6" stroke-linejoin="round"/><path d="M14 25h64v13H14Z" fill="{CHROME}" stroke="{INK}" stroke-width="2.6"/>'
                    f'<path d="M20 32q4-6 7-1t7-2 8 1 6-3 8 3" fill="none" stroke="{PINK}" stroke-width="2.6" stroke-linecap="round"/><path d="M20 44h52v20H20Z" fill="{INK}"/>'
                    + "".join(f'<circle cx="{x}" cy="54" r="8" fill="{CHROME}"/><path d="M{x} 48v12M{x - 6} 54h12" stroke="{INK}" stroke-width="2.6"/>' for x in (32, 60)) + "</g>")
        if what == "archive":  # everything pressed into one can
            can = "M31 34q0-9 9-10h16q9 1 9 10v41q0 5-5 5H36q-5 0-5-5Z"
            return (f'<g transform="rotate(5 48 44)"><path d="{can}" transform="translate(5 4)" fill="{PINK}"/><path d="{can}" fill="{LIME}" stroke="{INK}" stroke-width="3.6"/><path d="M31 44h34v22H31Z" fill="{GRAPE}" stroke="{INK}" stroke-width="2.6"/>'
                    f'{_star(48, 55, 9, SUN)}<path d="M39 24q0-5 4-5h10q4 0 4 5Z" fill="{CHROME}" stroke="{INK}" stroke-width="3"/><path d="M44 9h9v10h-9Z" fill="{AQUA}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>'
                    f'<path d="M36 33v7M36 70v5" stroke="#ffffff" stroke-width="3" stroke-linecap="round"/><g fill="{AQUA}"><circle cx="37" cy="11" r="2.4"/><circle cx="30" cy="7" r="3"/><circle cx="30" cy="15" r="2"/><circle cx="22" cy="10" r="3.4"/>'
                    '<circle cx="21" cy="2" r="2"/><circle cx="14" cy="6" r="2.2"/></g></g>')
        return _paper(f'<path d="M20 9 74 7 75 22 20 24Z" fill="{BLUE}" stroke="{INK}" stroke-width="2.6" stroke-linejoin="round"/><path d="M27 16h11M43 15.500h8M56 15h11" stroke="{CHROME}" stroke-width="3.4" stroke-linecap="round"/>'
                      f'<path d="M30 38l14 11-14 12" fill="none" stroke="{INK}" stroke-width="6.500" stroke-linecap="round" stroke-linejoin="round"/><path d="M49 63h16" stroke="{PINK}" stroke-width="6.500" stroke-linecap="round"/>', 2)

    @staticmethod
    def _drum(full: bool) -> str:
        """An oil drum behind the fence."""
        cans = "".join(f'<g transform="rotate({a} {x} 24)"><path d="M{x - 6} 4h12v24h-12Z" fill="{col}" stroke="{INK}" stroke-width="3"/><path d="M{x - 3.500}-3h7v7h-7Z" fill="{CHROME}" stroke="{INK}" stroke-width="2.6"/></g>'
                       for x, a, col in ((34, -14, LIME), (48, 3, SUN), (62, 16, AQUA))) if full else ""
        return (f'{cans}<path d="M23 25v50q0 7 27 7t27-7V25Z" fill="{PINK}"/><path d="M19 22v50q0 7 27 7t27-7V22Z" fill="{BLUE}" stroke="{INK}" stroke-width="3.6"/>'
                f'<path d="M19 38q27 9 54 0M19 57q27 9 54 0" fill="none" stroke="{INK}" stroke-width="3"/><path d="M25 30v42" stroke="{CHROME}" stroke-width="3.4" stroke-linecap="round" opacity=".7"/>'
                + (f'<path d="M19 23q27 9 54 0" fill="none" stroke="{INK}" stroke-width="3.6"/>' if full else f'<ellipse cx="46" cy="22" rx="27" ry="7" fill="{INK}" stroke="{INK}" stroke-width="3.6"/><ellipse cx="46" cy="21" rx="27" ry="7" fill="none" stroke="{CHROME}" stroke-width="2"/>')
                + f'<path d="M34 53q5-10 8-2t8-4 10 1M52 44l9 1-4 7" fill="none" stroke="{SUN}" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"/>'
                f'<path d="M58 57v13q0 2.500 2 2.500t2-2.500V56Z" fill="{SUN}"/>')

    def app(self, cr: cairo.Context, s: cairo.ImageSurface, t: Callable[[str], str], seed: int) -> None:
        """The logo as a sticker on the wall: a cloud of spray, die-cut white, pushed out in colour, and it drips."""
        ink, white = t(INK), t(CHROME)
        cans = ((PINK, AQUA), (LIME, GRAPE), (AQUA, PINK), (SUN, BLUE), (GRAPE, LIME), (CLAY, AQUA), (MINT, PINK), (BLUE, SUN))[seed % 8]
        spray, side = t(cans[0]), t(cans[1])
        roll = dice(seed)
        tile, w = is_tile(s), s.get_width()
        # the cloud
        for r, a in ((88, 0.3), (74, 0.5), (60, 0.7)):
            g = cairo.RadialGradient(S / 2, S / 2, r * 0.3, S / 2, S / 2, r)
            g.add_color_stop_rgba(0, *C.to_rgbf(spray), a)
            g.add_color_stop_rgba(0.75, *C.to_rgbf(spray), a * 0.7)
            g.add_color_stop_rgba(1, *C.to_rgbf(spray), 0)
            cr.set_source(g)
            cr.paint()
        use(cr, spray, 0.95)
        for _ in range(230):
            a, d = roll() * math.tau, 52 + 42 * roll() ** 0.7
            cr.arc(S / 2 + math.cos(a) * d, S / 2 + math.sin(a) * d, 0.5 + 1.9 * roll() ** 2, 0, math.tau)
            cr.fill()
        size = 104 if tile else 120
        k = size / w
        m = 24
        flat, b = surface(size + 2 * m, size + 2 * m)  # the logo at its size, with room for its edges
        b.translate(m, m)
        b.scale(k, k)
        if tile:
            b.save()
            b.rectangle(0, 0, w, w)
            b.clip()
        put(b, s, 0, 0)
        cut, b = surface(size + 2 * m, size + 2 * m)
        spread(b, flat, 0, 0, 7.5, "#ffffff", 26)
        fat, b = surface(size + 2 * m, size + 2 * m)
        spread(b, cut, 0, 0, 3.6, "#ffffff", 14)
        cr.save()
        cr.translate(S / 2 - 3, S / 2 - 5)
        cr.rotate(math.radians((seed // 8 % 5 - 2) * 2.4))
        o = -(size / 2 + m)
        far = 9
        use(cr, ink)
        for d in range(0, far + 1, 2):
            cr.mask_surface(fat, o + d, o + d)
        use(cr, side)
        for d in range(1, far):
            cr.mask_surface(cut, o + d, o + d)
        # drips, from where the sticker ends
        low, n, _h = alphas(cut)
        for i in range(3):
            x = int(n * (0.3 + 0.2 * i + 0.09 * roll()))
            col = low[x::n]
            y = max((j for j in range(len(col)) if col[j] > 128), default=0)
            if not y:
                continue
            long, wide = 9 + roll() * 17, 5 + roll() * 2.5
            for extra, c in ((4.5, ink), (0, side)):
                use(cr, c)
                cr.set_line_width(wide + extra)
                cr.set_line_cap(cairo.LINE_CAP_ROUND)
                cr.move_to(o + x + far, o + y + far - 6)
                cr.line_to(o + x + far, o + y + far + long)
                cr.stroke()
        use(cr, side)
        cr.mask_surface(cut, o + far - 1, o + far - 1)
        use(cr, ink)
        cr.mask_surface(fat, o, o)
        use(cr, white)
        cr.mask_surface(cut, o, o)
        put(cr, flat, o, o)
        cr.restore()
        x, y, r = S * (0.84 if seed % 2 else 0.17), S * 0.2, 15  # and it is new
        for grow, c in ((4.5, ink), (0, t(SUN))):
            for i in range(8):
                q = (r + grow) if i % 2 == 0 else (r + grow * 1.6) * 0.26
                a = i / 8 * math.tau
                (cr.line_to if i else cr.move_to)(x + math.sin(a) * q, y - math.cos(a) * q)
            cr.close_path()
            use(cr, c)
            cr.fill()

    # ---------------------------------------------------------------- words
    def prompt(self, nerd: bool) -> Prompt:
        return Prompt([Bit(" ✶ {dir} ", "on_hot", "hot", True)], [Bit(" {branch} ", "on_spray", "spray", True)],
                      [Bit("➤", "accent2", bold=True)], [Bit("✗", "red", bold=True)], [Bit(" buffed, {code} ", "ink", "chrome", True)])

    def bar(self, c: dict[str, str], t: Tones, dark: bool, on: Callable[[str], str]) -> Bar:
        """Three cans, one stroke each."""
        back = c["bg_alt"]
        dim = C.ensure_contrast(c["muted"], back, 4.5)
        return Bar(back, dim, "back", [Cell(" ✶ {session} ", t["on_hot"], t["hot"], True), Cell("", t["aqua"], t["aqua"]), Cell("", t["spray"], t["spray"])],
                   [Cell("", t["spray"], t["spray"]), Cell("", t["aqua"], t["aqua"]), Cell(" {dir} ", C.ensure_contrast(c["fg"], c["surface"], 4.5), c["surface"]), Cell(" {clock} ", t["on_hot"], t["hot"], True)],
                   [Cell(" {n} {name} ", dim)], [Cell(" {n} {name} ", t["on_spray"], t["spray"], True)], Cell(" shake it ", on(c["yellow"]), c["yellow"], True))

    ask, rofi_size = "what goes up tonight?", 26
    rofi_head = "text-color: $spray;"
    rofi_field = "border: 2px; border-color: $line; border-radius: 3px 10px 4px 12px; background-color: $bg_alt;"
    rofi_on = "border: 0 4px 4px 0; border-color: $spray;"

    def rofi_title(self) -> str:
        return "Wildstyle"

    def lock(self, k: Lock) -> list[str]:
        """HELLO my name is: the hour."""
        t, c = k.t, k.c
        ink = k.rgb(t["ink"])
        return [k.shape(560, 300, 9, 51, k.rgb(t["slap"]), k.rgb(t["slap"]), 16, thick=0), k.shape(560, 300, 0, 60, k.rgb(t["chrome"]), ink, 16, thick=5), k.shape(546, 70, 0, 170, k.rgb(t["spray"]), k.rgb(t["spray"]), 10, thick=0),
                k.label("HELLO, IT IS", 26, k.rgb(t["on_spray"]), 0, 170, font=k.ui), k.label("$TIME", 130, k.rgb(C.ensure_contrast(t["ink"], t["chrome"], 7)), 0, 46, font=k.title),
                k.label(k.day, 20, k.rgb(c["accent"]), 0, -122, font=k.ui), k.field(0, -186, 360, 56, rounding=10, outer=k.line, inner=k.rgb(c["bg"], 0.92), thick=3, font=k.ui)]
