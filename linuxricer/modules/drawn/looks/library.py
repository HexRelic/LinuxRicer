"""An old library: folders are drawers of the card catalogue, every app is a bound volume, and ribbons hang out of the title bar."""

from __future__ import annotations

import math
from typing import Callable

import cairo

from ....core import color as C
from ....core.scenes.ink import Ink, dice
from .. import art
from ..kit import dress, fit, locked, moved, sign
from ..look import Bar, Bit, Cell, Cut, Hand, Key, Letters, Lock, Look, Nine, Prompt, Strip, Tones
from ..shapes import N
from ..signs import FILES, ON_PAPER
from ..stamp import S, put, spread
from ..widgets import arrow, controls

LEATHER, GILT, GILT2, OXBLOOD, MOSS, VIOLET, INKBLUE, PAGE, PAGE2, SEPIA, BRASS2 = "#241811", "#d3a95f", "#8f6a30", "#7d2f33", "#4d6a45", "#6f5688", "#2f4a63", "#f4ead3", "#dccaa2", "#3a2618", "#6d4f24"
WOODS = {"oak": ("#a8733c", "#7f5327", "#c89355"), "walnut": ("#6f4526", "#4c2e18", "#93633c"), "cherry": ("#8f4a2b", "#66311b", "#b56a43"), "green": ("#4f6b52", "#35493a", "#6f8f72")}
# the drawer, and what somebody left on top of it
DRAWERS = {"folder": ("oak", "ribbon"), "documents": ("walnut", "papers"), "download": ("green", "falling"), "music": ("cherry", "fork"), "pictures": ("oak", "portrait"), "videos": ("walnut", "opera"),
           "projects": ("cherry", "plans"), "public": ("oak", "books"), "templates": ("walnut", "quill"), "desktop": ("green", "lamp"), "home": ("cherry", "candle"), "remote": ("oak", "globe")}


def _on_top(what: str) -> str:
    """Stands behind the front of the drawer: from y = -5 down to 32."""
    s = f'stroke="{SEPIA}" stroke-width="1.300" stroke-linejoin="round" stroke-linecap="round"'
    if what == "ribbon":
        return f'<path d="M58 6L72 3 78 30H60Z" fill="{OXBLOOD}" {s}/><path d="M62 9l8-1.500M63.500 13l8-1.500" stroke="{GILT}" stroke-width="1.400"/>'
    if what == "papers":
        return f'<path d="M22 0L52 -3 56 30H24Z" fill="{PAGE}" {s}/><path d="M44 3L74 1 73 30H45Z" fill="{PAGE2}" {s}/><path d="M28 6l19-1.700M28.500 11l19-1.700M29 16l19-1.700M50 8l18-1M50 13l18-1M50 18l18-1" stroke="{SEPIA}" stroke-width="1.600" opacity=".7"/>'
    if what == "falling":
        return f'<g transform="rotate(-16 48 8)"><path d="M32 -3H64V18H32Z" fill="{PAGE}" {s}/><path d="M32 2.500H64" stroke="{OXBLOOD}" stroke-width="1.300"/><path d="M36 7.500h20M36 12h14" stroke="{SEPIA}" stroke-width="1.700" opacity=".75"/></g><path d="M71 2v9M75 7v8M24 9v8" stroke="{GILT}" stroke-width="1.800" stroke-linecap="round"/>'
    if what == "fork":
        return f'<path d="M20 6Q42 -4 60 5L62 30H22Z" fill="{PAGE}" {s}/><path d="M25 10Q42 2 57 9M25.500 14Q42 6 57.500 13M26 18Q42 10 58 17M26.500 22Q42 14 58.500 21" fill="none" stroke="{SEPIA}" stroke-width=".9"/><path d="M34 17V7M46 14V4" stroke="{SEPIA}" stroke-width="1.500"/><ellipse cx="32" cy="17.500" rx="2.800" ry="2.100" fill="{SEPIA}"/><ellipse cx="44" cy="14.500" rx="2.800" ry="2.100" fill="{SEPIA}"/><path d="M67 -4V12Q67 17 71.500 17T76 12V-4M71.500 17V30" fill="none" stroke="{SEPIA}" stroke-width="5"/><path d="M67 -4V12Q67 17 71.500 17T76 12V-4M71.500 17V30" fill="none" stroke="{GILT}" stroke-width="2.800"/>'
    if what == "portrait":
        return f'<ellipse cx="48" cy="13" rx="17" ry="19" fill="{GILT}" {s}/><ellipse cx="48" cy="13" rx="13" ry="15" fill="{INKBLUE}" {s}/><path d="M37 24Q38 18 44 17V13Q41 10 42 5 44 0 49 1 55 2 54 8 54 11 52 13V17Q58 18 59 24 48 31 37 24Z" fill="{PAGE}"/><path d="M41.500 8Q41 -1 49 0 56 0 54.500 7 50 5 47 3 44 5 41.500 8Z" fill="{SEPIA}"/>'
    if what == "opera":
        return "".join(f'<path d="M{x} -2h14l3 22h-20z" fill="{OXBLOOD}" {s}/><path d="M{x - 1} -4h16v5h-16zM{x - 4} 18h22v5h-22z" fill="{GILT}" {s}/>' for x in (28, 54)) + f'<path d="M43 6H54V13H43Z" fill="{GILT}" {s}/>'
    if what == "plans":
        return f'<path d="M18 9L66 -4 70 6 22 19Z" fill="{INKBLUE}" {s}/><ellipse cx="68" cy="1" rx="3.200" ry="5.400" fill="{PAGE}" transform="rotate(-15 68 1)" {s}/><path d="M26 11l8 6M40 7l8 6" stroke="{PAGE}" stroke-width="1.200" opacity=".7"/><path d="M58 30L66 6 74 30M61.500 20H70.500" fill="none" stroke="{SEPIA}" stroke-width="4.600" stroke-linecap="round"/><path d="M58 30L66 6 74 30M61.500 20H70.500" fill="none" stroke="{GILT}" stroke-width="2.400" stroke-linecap="round"/><circle cx="66" cy="4" r="3.200" fill="{GILT}" {s}/>'
    if what == "books":
        out, y = "", 30
        for wide, high, x, col in ((58, 9, 18, OXBLOOD), (50, 8, 24, MOSS), (42, 8, 22, VIOLET), (34, 7, 30, INKBLUE)):
            y -= high
            out += f'<path d="M{x} {y}h{wide}v{high}h-{wide}z" fill="{col}" {s}/><path d="M{x + 5} {y + .8}v{high - 1.6}M{x + 8} {y + .8}v{high - 1.6}M{x + wide - 6} {y + .8}v{high - 1.6}" stroke="{GILT}" stroke-width="1.300"/>'
        return out
    if what == "quill":
        return f'<path d="M66 -5C78 4 74 18 60 27 58 18 57 4 66 -5Z" fill="{PAGE}" {s}/><path d="M67 -3Q66 14 55 32" fill="none" stroke="{SEPIA}" stroke-width="1.500"/><path d="M24 16H44V13H24ZM26 16Q19 19 19 25V32H49V25Q49 19 42 16Z" fill="{INKBLUE}" {s}/><path d="M23 24q2-4 6-5" fill="none" stroke="{PAGE}" stroke-width="1.800" stroke-linecap="round" opacity=".8"/>'
    if what == "lamp":
        return f'<path d="M48 14V31" stroke="{SEPIA}" stroke-width="5.400"/><path d="M48 14V31" stroke="{GILT}" stroke-width="3"/><path d="M36 28H60V33H36Z" fill="{GILT}" {s}/><path d="M22 12C24 0 36 -4 48 -4S72 0 74 12Z" fill="#3f8a5c" {s}/><path d="M29 7Q34 1 44 0" fill="none" stroke="#bfe6c4" stroke-width="2.400" stroke-linecap="round"/><path d="M22 12H74V15H22Z" fill="{GILT}" {s}/><path d="M28 15.600H68L74 24H22Z" fill="#ffe6a0" opacity=".55"/>'
    if what == "candle":
        return f'<path d="M42 8H54V28H42Z" fill="{PAGE}" {s}/><path d="M42 8Q44 14 46 9.500 48 16 51 9 53 12 54 8Z" fill="{PAGE2}"/><path d="M34 26H62L58 32H38Z" fill="{GILT}" {s}/><path d="M48 -7C54 0 53 6 48 6.500 43 6 42 0 48 -7Z" fill="#ffb347"/><path d="M48 -2C51 2 50.500 5.500 48 5.600 45.500 5.500 45 2 48 -2Z" fill="#fff0b8"/>'
    return f'<path d="M34 28H62V33H34Z" fill="{WOODS["walnut"][0]}" {s}/><path d="M48 25V29" stroke="{GILT}" stroke-width="4"/><circle cx="48" cy="10" r="14.500" fill="{INKBLUE}" {s}/><path d="M38 1Q44 -2 47 1 50 5 45 7 41 8 42 12 40 17 36 13 33 6 38 1ZM52 4Q58 3 61 8 61 14 57 18 53 21 52 16 55 12 51 10 49 6 52 4Z" fill="{GILT}"/><path d="M59 -6A18.500 18.500 0 0 1 48 28.500" fill="none" stroke="{GILT}" stroke-width="2.200"/>'


class Library(Look):
    """What is a folder here? A drawer of the catalogue. What is an app? A volume, half leather and marbled paper. What is a line? A ribbon that marks the page."""

    id, name = "library", "Old library (catalogue, bindings, ribbons)"
    home, late = "Ex Libris", "Ex Libris (Light)"
    title_size, disc, knob = 1.3, 23, 24
    key = Key("ticket", trim="ring", weight=1.1)  # a book plate; a quill in a catalogue
    hand = Hand("nib", 2.0, tip="double", dot="diamond", bars="short")
    letters = Letters("❦─❦│❦─❦│", "✕□-", "!✎✓○×", "❧", "•", "┃│", "\U000f125f")
    tabs, motion = "separator", "fluid"
    shape = {"line": "gilt", "wide": 1, "big": "6px", "small": "3px", "hot": "hot", "on_hot": "on_hot", "paper": "bg_alt", "bar": "bg_alt", "on": "wine", "on_on": "on_wine"}
    cuts = (Cut((36, 36, 36, 36), (20, 18, 20, 18)), Cut((14, 24, 14, 24), (0, 0, 0, 0)))
    keep = frozenset({GILT, GILT2, BRASS2, PAGE, PAGE2, *(x for w in WOODS.values() for x in w)})
    parts = dress("3px", "6px", "1px solid $gilt", header="+ background: linear-gradient(180deg, $bg_alt, $deep);", side="background: $bg_alt; color: $fg; border-right: 3px double $gilt;", button="background: $surface; color: $fg; border: 1px solid $gilt; border-radius: 3px; box-shadow: inset 0 0 0 2px $surface, inset 0 0 0 3px alpha($gilt, 0.35);",
                  row_on="background: $wine; color: $on_wine; font-weight: 700; border-radius: 0 9px 9px 0; box-shadow: inset 3px 0 0 $gilt;", row_hover="background: alpha($gilt, 0.16); border-radius: 0 9px 9px 0;", item_hover="background: $wine; color: $on_wine; font-weight: 700; border-radius: 3px; box-shadow: inset 3px 0 0 $gilt;",
                  main="background: $wine; color: $on_wine; font-weight: 700; border: 1px solid $gilt; box-shadow: inset 0 0 0 2px $wine, inset 0 0 0 3px alpha($gilt, 0.75);", menu="background: $bg_alt; color: $fg; border: 3px double $gilt; border-radius: 6px; box-shadow: 0 10px 26px alpha($night, 0.6); padding: 8px;",
                  card="background: $surface; color: $fg; border: 3px double alpha($gilt, 0.7); border-radius: 4px; box-shadow: none;", rule="background: linear-gradient(90deg, alpha($gilt, 0), $gilt 30%, $gilt 70%, alpha($gilt, 0)); min-height: 1px;", tab_on="background: $surface; color: $fg; font-weight: 700; box-shadow: inset 0 -3px 0 $wine; border-radius: 3px 3px 0 0;",
                  switch_on="background: $wine;", knob="background: $gilt; box-shadow: inset 0 0 0 1px alpha($soot, 0.4); outline: none;", mark="background: $well; border: 1px solid $gilt; border-radius: 2px; box-shadow: none;", mark_on="background: $wine; color: $on_wine; border: 1px solid $gilt; border-radius: 2px; box-shadow: none;",
                  tip="background: $page; color: $soot; border: 1px solid $gilt; border-radius: 1px; box-shadow: none; font-style: italic;", fill="background: linear-gradient(90deg, $wine, $gilt); border-radius: 99px;", bar="background: $bg_alt; color: $fg; border: 3px double $gilt; border-radius: 4px; box-shadow: none;")
    more4 = f"""{arrow("$bg_alt", "1px solid $gilt")}
.sidebar-pane .title {{ color: $goldlit; font-style: italic; }}
gridview {{ background: radial-gradient(ellipse at 24% 0%, alpha($lamp, 0.16), alpha($lamp, 0) 42%), radial-gradient(ellipse at 82% 104%, alpha($lamp, 0.13), alpha($lamp, 0) 45%), $bg; }}
{controls(24)}"""

    def tones(self, t: Tones, c: dict[str, str], dark: bool) -> None:
        hot, ink, wine = c["accent"], "#1d120a", C.mix(c["red"], "#3a0c10", 0.42) if dark else c["red"]
        t.update(hot=hot, on_hot=C.best_fg(hot, "#fffaf0", ink), hotlit=C.ensure_contrast(hot, c["bg_alt"], 4.6), wine=wine, on_wine=C.best_fg(wine, "#fff6e4", ink), gilt=C.mix(hot, "#d3a95f", 0.5) if dark else C.mix(hot, "#8a6420", 0.25), goldlit=C.ensure_contrast(hot, c["bg"], 4.6), violetlit=C.ensure_contrast(c["accent2"], c["bg"], 4.6),
                 deep=C.mix(c["bg_alt"], "#000000", 0.28 if dark else 0.05), line=C.mix(c["border"], hot, 0.4), page="#f4ead3", soot="#2a1a0e", lamp="#ffd27a" if dark else "#ffb84d", hide="#4a1a1e" if dark else "#6d2429", well=C.mix(c["bg_alt"], "#000000", 0.32) if dark else "#fffaf0")

    # ------------------------------------------------------------- pictures
    def window(self, t: Tones) -> Nine:
        """Red goatskin, tooled in gold: two lines, a small flower at every step, a fan in each corner."""
        n, e = 136, 13
        surf, k = art.sheet(n, n)
        hide, gilt = t["hide"], "#d9b26a"
        k.box(0, 0, n, n, 6).fill(C.mix(hide, "#000000", 0.5))
        k.box(1, 1, n - 2, n - 2, 5).fill(hide)
        roll = dice(3)
        for _ in range(900):  # the grain
            k.dot(roll() * n, roll() * n, 0.35 + roll() * 0.35).fill("#000000" if roll() < 0.6 else "#ffffff", 0.10)
        k.box(3, 3, n - 6, n - 6, 3).stroke(gilt, 0.8)
        k.round()
        for turn in range(4):
            with k.at(n / 2, n / 2, turn=turn * math.pi / 2):
                for i in range(-4, 5):
                    x, y = i * 11, -n / 2 + 7.2
                    if i % 2:
                        k.dot(x, y, 0.9).fill(gilt)
                        k.c.move_to(x - 4.4, y + 1.4)
                        k.quad(x, y - 3.8, x + 4.4, y + 1.4).stroke(gilt, 0.75)
                    else:
                        for a in range(4):
                            k.oval(x + math.cos(a * math.pi / 2) * 1.7, y + math.sin(a * math.pi / 2) * 1.7, 1.25, 0.7, a * math.pi / 2).fill(gilt)
                with k.at(-n / 2 + 3, -n / 2 + 3):  # corner fan
                    for a in range(5):
                        with k.at(0.5, 0.5, turn=math.radians(9 + a * 18)):
                            k.svg("M2.2 0Q6 -1.7 10.2 0Q6 1.7 2.2 0Z").fill(gilt)
                    k.dot(0.8, 0.8, 1.6).fill(gilt)
        k.box(e - 1.6, e - 1.6, n - 2 * e + 3.2, n - 2 * e + 3.2, 1.5).fill(gilt)
        k.box(e - 0.7, e - 0.7, n - 2 * e + 1.4, n - 2 * e + 1.4, 1).fill(C.mix(hide, "#000000", 0.55))
        art.hole(k, e, e, n - 2 * e, n - 2 * e)
        return Nine(art.png(surf), (92, 92, 92, 92), (46, 46, 46, 46), "round")

    inset = (13, 13, 13, 13)

    def strip(self, t: Tones) -> Strip:
        """The spine of the book, and everybody who has not finished it. One reader is very small."""
        w, h = 308, 27
        surf, k = art.sheet(w, h)
        k.box(0, 0, w, h).fill(t["bg"])
        hide, gilt = t["hide"], "#d9b26a"
        k.round()
        for x, long, wide, col in ((30, 21, 8, t["wine"]), (98, 24, 7, "#4d6a45"), (172, 20, 9, "#6f5688"), (240, 23.5, 7, "#2f4a63"), (283, 17, 6, gilt)):
            d = f"M{x} 0L{x + wide} 0L{x + wide} {long}L{x + wide / 2} {long - 3.6}L{x} {long}Z"
            with k.at(1, 1):
                k.svg(d).fill("#000000", 0.28)
            k.svg(d).fill(col)
            k.line(x + 1.3, 0, x + 1.3, long - 2).stroke("#ffffff", 0.7, 0.4)
        wx, wy = 135, 12.4  # the reader: hangs out of the binding, and wears glasses
        body = f"M{wx} {wy - 6}C{wx} {wy + 7} {wx + 3} {wy + 9.500} {wx + 7} {wy + 9}C{wx + 11} {wy + 8.500} {wx + 11.500} {wy + 4} {wx + 9} {wy + 3}"
        k.svg(body).stroke("#33451f", 6.4)
        k.svg(body).stroke("#9dbb5c", 4.6)
        k.dot(wx + 8.4, wy + 3, 3.8).fill("#33451f")
        k.dot(wx + 8.4, wy + 3, 2.9).fill("#9dbb5c")
        for d in (-1.4, 1.9):
            k.dot(wx + 8.4 + d, wy + 2.4, 1.55).fill("#ffffff")
            k.dot(wx + 8.4 + d, wy + 2.4, 1.55).stroke("#2a1a0e", 0.6)
            k.dot(wx + 8.7 + d, wy + 2.7, 0.6).fill("#2a1a0e")
        k.box(0, 0, w, 9.4).fill(C.mix(hide, "#000000", 0.45))
        k.box(0, 0, w, 8.4).fill(hide)
        for y in (1.4, 7):
            k.line(0, y, w, y).stroke(gilt, 0.7)
        for i in range(28):
            x = 5.5 + i * 11
            if i % 2:
                k.dot(x, 4.2, 0.9).fill(gilt)
            else:
                k.poly((x - 3, 4.2), (x, 2.4), (x + 3, 4.2), (x, 6)).stroke(gilt, 0.7)
        return Strip(art.png(surf), w, h)

    def control(self, t: Tones, name: str, over: bool = False) -> bytes:
        """Three ink wells: red for corrections, green for the other librarian, blue for everybody."""
        n = self.knob
        surf, k = art.sheet(n, n)
        k.round()
        c, gilt = n / 2, "#d9b26a"
        ink = {"close": t["wine"] if t["wine"] != t["hide"] else "#a63d33", "max": "#3f7a50", "min": "#33598a"}[name]
        if over:
            k.glow(c, c, c, C.lit(ink, 0.6), 0.9)
        k.dot(c, c, 10).fill("#241509")
        k.dot(c, c, 9.2).fill(gilt)
        k.dot(c, c, 7.8).fill("#5d4019")
        k.dot(c, c, 7.1)
        k.shade(cairo.RadialGradient(c - 2, c - 3, 1, c, c, 8), [(0, C.mix(ink, "#ffffff", 0.35 if over else 0.2)), (1, C.mix(ink, "#000000", 0.25))])
        k.c.fill()
        if not over:
            k.c.arc(c, c, 5, 3.5, 4.7)
            k.stroke("#ffffff", 1.4, 0.75)
            for a in (0.6, 2.2, 3.9, 5.4):
                k.dot(c + math.cos(a) * 8.5, c + math.sin(a) * 8.5, 0.55).fill("#5d4019")
            return art.png(surf)
        q, white = 2.9, "#fff6e4"
        if name == "close":
            k.line(c - q, c - q, c + q, c + q).line(c - q, c + q, c + q, c - q).stroke(white, 1.8)
        elif name == "max":
            k.box(c - q, c - q, 2 * q, 2 * q).stroke(white, 1.6)
        else:
            k.line(c - q - 0.4, c, c + q + 0.4, c).stroke(white, 1.9)
        return art.png(surf)

    def plate(self, t: Tones, fill: str, bar: bool) -> str:
        gilt, hide = t["gilt"], t["hide"]
        gold = "#d9b26a"
        if bar:  # a spine, lying down
            ends = "".join(f'<g transform="translate({x} 0) scale({d} 1)"><path d="M0 0H18V{N}H0Z" fill="{hide}"/><path d="M3.500 0V{N}M6 0V{N}M12.500 0V{N}M15 0V{N}" stroke="{gold}" stroke-width="1.200"/><path d="M18 0H20V{N}H18Z" fill="{gold}"/></g>' for x, d in ((0, 1), (N, -1)))
            return f'<rect width="{N}" height="{N}" rx="5" fill="{fill}"/><path d="M0 1.500H{N}M0 {N - 1.5}H{N}" stroke="{gilt}" stroke-width="1.500"/><path d="M20 5H{N - 20}M20 {N - 5}H{N - 20}" stroke="{gilt}" stroke-width=".8" opacity=".7"/>{ends}'
        flourish = ('<path d="M6 34C6 16 16 6 34 6M12 34C12 24 14 19 20 16 26 14 30 18 27 21 24.500 23 22 21 23 18.500M34 12C24 12 19 14 16 20 14 26 18 30 21 27 23 24.500 21 22 18.500 23" fill="none" stroke-width="1.500" stroke-linecap="round"/><path d="M8 8Q14 9 15 15 9 14 8 8Z"/>')
        corners = "".join(f'<g transform="translate({x} {y}) scale({a} {b})" stroke="{gilt}" fill="{gilt}">{flourish}</g>' for x, y, a, b in ((0, 0, 1, 1), (N, 0, -1, 1), (0, N, 1, -1), (N, N, -1, -1)))
        return (f'<rect x=".75" y=".75" width="{N - 1.5}" height="{N - 1.5}" rx="6" fill="{fill}" stroke="{gilt}" stroke-width="1.500"/><path d="M34 6H{N - 34}M34 {N - 6}H{N - 34}M6 34V{N - 34}M{N - 6} 34V{N - 34}" stroke="{gilt}" stroke-width="1.500"/>'
                f'<path d="M34 12H{N - 34}M34 {N - 12}H{N - 34}M12 34V{N - 34}M{N - 12} 34V{N - 34}" stroke="{gilt}" stroke-width=".8" opacity=".7"/>{corners}')

    # ------------------------------------------------------------- GTK 3, Xfwm4
    def gtk3(self, p, t: Tones) -> None:
        p["header"] += f" border-bottom: 4px double {t['gilt']};"

    def faces(self, t: Tones, disc: Callable[..., str]) -> tuple[dict[str, str], str]:
        return {"": disc("#33598a", "#d9b26a") + " color: #fff6e4;", ".close": disc(t["wine"], "#d9b26a") + f" color: {t['on_wine']};", ".maximize": disc("#3f7a50", "#d9b26a") + " color: #fff6e4;", ":hover": disc("#d9b26a", "#241509") + " color: #241509;"}, "#fff6e4"

    def frame3(self, t: Tones) -> tuple[str, int]:
        return f"0 0 0 1px #d9b26a, 0 0 0 6px {t['hide']}, 0 0 0 7px #d9b26a, 0 12px 28px 4px alpha(#000000, 0.45)", 3

    def xfwm(self, b, name: str, over: bool, down: bool) -> None:
        if name in self.known:
            b.disc("#d9b26a", b.r + 1)
            b.disc({"close": "wine", "hide": "#33598a"}.get(name, "#3f7a50"))
            b.sign("#fff6e4", 2.2 if over or down else 1.5)
        else:
            b.sign("fg", 1.6)

    # ---------------------------------------------------------------- icons
    def folder(self, what: str) -> str:
        if what in FILES:
            return self._leaf(what)
        if what.startswith("trash"):
            return self._basket(what.endswith("full"))
        wood, thing = DRAWERS[what]
        base, dark, light = WOODS[wood]
        cards = "".join(f'<path d="M{11 + i * 1.2:.1f} {20 + i * 3}H{85 - i * 1.2:.1f}V36H{11 + i * 1.2:.1f}Z" fill="{PAGE if i % 2 else PAGE2}" stroke="{SEPIA}" stroke-width=".9"/>' for i in range(3))
        tabs = "".join(f'<path d="M{x} {y}h12v5h-12z" fill="{col}" stroke="{SEPIA}" stroke-width=".9"/>' for x, y, col in ((14, 16, OXBLOOD), (70, 19, MOSS)))
        inner = f'<path d="M8 31H88V38H8Z" fill="{dark}"/>'
        front = (f'<path d="M5 33H91V76Q91 79 88 79H8Q5 79 5 76Z" fill="{base}" stroke="{SEPIA}" stroke-width="1.600"/><path d="M5.800 34H90.200V37H5.800Z" fill="{light}"/><path d="M10 41H86V74.500H10Z" fill="none" stroke="{dark}" stroke-width="1.600"/><path d="M11.500 42.500H84.500" stroke="{light}" stroke-width="1"/>'
                 f'<path d="M15 47q8 2 15 0M66 47q8 2 15 0M14 56q6 2 11 0M71 56q6 2 11 0M14 66q8 2 14 0M68 66q8 2 14 0" fill="none" stroke="{dark}" stroke-width="1.100" opacity=".7"/>')
        plate = f'<path d="M28 38.500H68V64.500H28Z" fill="{GILT}" stroke="{SEPIA}" stroke-width="1.300"/><path d="M31.500 42H64.500V61H31.500Z" fill="{PAGE}" stroke="{BRASS2}" stroke-width="1"/><circle cx="30" cy="40.500" r=".9" fill="{BRASS2}"/><circle cx="66" cy="40.500" r=".9" fill="{BRASS2}"/>'
        mark = moved(sign(what, SEPIA, 6.4), 0, -3.4, .52) if what != "folder" else f'<path d="M48 45.500C53 45.500 58 48 57 53 56 57.500 49 56 48 60 47 56 40 57.500 39 53 38 48 43 45.500 48 45.500Z" fill="{OXBLOOD}"/><path d="M48 46V58" stroke="{PAGE}" stroke-width="1.200"/>'
        pull = f'<path d="M38 67H58V69Q58 76.500 48 76.500T38 69Z" fill="{GILT}" stroke="{SEPIA}" stroke-width="1.300"/><path d="M41 69.500Q42 73.500 47 74" fill="none" stroke="{PAGE}" stroke-width="1.300" stroke-linecap="round"/>'
        return f"{_on_top(thing)}{tabs}{cards}{inner}{front}{plate}{mark}{pull}"

    @staticmethod
    def _leaf(what: str) -> str:
        """One leaf, with its border and its ribbon."""
        page = (f'<path d="M20 3L31 4 44 2.500 60 4 77 3 76 20 77.500 41 76.500 60 77 79 62 78 46 79.500 33 78 19.500 79 20.500 60 19 40 20.500 22Z" fill="{PAGE}" stroke="{SEPIA}" stroke-width="1.400" stroke-linejoin="round"/><path d="M25 9H72V73H25Z" fill="none" stroke="{OXBLOOD}" stroke-width="1.100"/>'
                f'<path d="M66 3H72V33L69 29.500 66 33Z" fill="{OXBLOOD}"/>')
        if what == "text":
            return page + f'<path d="M29 13H46V31H29Z" fill="{OXBLOOD}" stroke="{GILT2}" stroke-width="1.200"/><path d="M33 28L37.500 16 42 28M34.700 24H40.300" fill="none" stroke="{GILT}" stroke-width="2.200"/><path d="M50 16h12M50 22h12M50 28h12M29 38h39M29 45h39M29 52h39M29 59h39M29 66h22" stroke="{SEPIA}" stroke-width="2.600"/>'
        if what == "image":  # a plate from the atlas
            return page + f'<ellipse cx="48" cy="41" rx="19" ry="25" fill="{INKBLUE}" stroke="{GILT2}" stroke-width="2"/><path d="M30.500 50Q36 46 41 50T51 50 61 50L65.500 50Q61 66 48 66T30.500 50Z" fill="{MOSS}"/><path d="M37 46H59L55 53H41Z" fill="{GILT}"/><path d="M48 46V22" stroke="{GILT}" stroke-width="1.800"/><path d="M47 24V43H35Q42 34 47 24ZM49.500 27V43H61Q59 34 49.500 27Z" fill="{PAGE}"/><path d="M48 21l7 2-7 2z" fill="{OXBLOOD}"/>'
        if what == "audio":
            staves = "".join(f"M29 {y + i * 3.4:.1f}H63" for y in (18, 40, 58) for i in range(4))
            return page + f'<path d="{staves}" stroke="{SEPIA}" stroke-width=".8" opacity=".55"/>' + moved(sign("music", SEPIA, 5), -1, -11, 1.05)
        body = f'<path d="{ON_PAPER[what]}" fill="{SEPIA if what == "video" else "none"}" stroke="{SEPIA}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>'
        return page + f'<g transform="translate(-1 {2 if what == "archive" else -12})">{body}</g>'

    @staticmethod
    def _basket(full: bool) -> str:
        """First drafts."""
        balls = "".join(f'<path d="M{x - 11} {y + 2}L{x - 7} {y - 8} {x + 2} {y - 11} {x + 10} {y - 5} {x + 11} {y + 5} {x + 3} {y + 11} {x - 7} {y + 9}Z" fill="{PAGE}" stroke="{SEPIA}" stroke-width="1.300" stroke-linejoin="round"/><path d="M{x - 6} {y - 4}l5 3 6-5M{x - 4} {y + 5}l6-3 5 3" fill="none" stroke="{SEPIA}" stroke-width="1" opacity=".6"/>' for x, y in ((33, 14), (62, 13), (48, 5))) if full else ""
        base, dark, light = WOODS["oak"]
        weave = "".join(f'<path d="M{20 + (j % 2) * 5 + i * 10} {33 + j * 8}h6v5h-6z" fill="{dark if (i + j) % 2 else light}"/>' for j in range(5) for i in range(6))
        return f'{balls}<path d="M15 26H81L74 76Q73.500 79 70 79H26Q22.500 79 22 76Z" fill="{base}" stroke="{SEPIA}" stroke-width="1.600"/>{weave}<path d="M12 21Q48 15 84 21V29Q48 24 12 29Z" fill="{light}" stroke="{SEPIA}" stroke-width="1.500"/><path d="M18 20.500l3 7M28 19l3 7M39 18l3 7M51 18l3 7M62 18.500l3 7M73 20l3 7" stroke="{dark}" stroke-width="1.500"/>'

    def app(self, cr: cairo.Context, s: cairo.ImageSurface, t: Callable[[str], str], seed: int) -> None:
        """Half leather, marbled paper, and a label with the mark of its owner."""
        roll = dice(seed)
        k = Ink(cr, type("T", (), {"of": staticmethod(t)})(), keep=self.keep)  # type: ignore[arg-type]
        k.round()
        hide = (OXBLOOD, INKBLUE, MOSS, VIOLET, SEPIA)[seed % 5]
        veins = ((PAGE2, INKBLUE, OXBLOOD, GILT), (PAGE2, OXBLOOD, MOSS, GILT), (PAGE, VIOLET, INKBLUE, GILT2), (PAGE2, MOSS, INKBLUE, OXBLOOD))[seed // 5 % 4]
        k.box(22, 18, 156, 164, 8).fill("#000000", 0.38)
        k.box(24, 170, 150, 9, 3).fill(PAGE)  # the pages, from below
        for i in range(3):
            k.line(26, 172.4 + i * 2.2, 173, 172.4 + i * 2.2).stroke(SEPIA, 0.7, 0.45)
        k.box(16, 12, 162, 160, 9)
        with k.inside():
            k.use(veins[0])
            cr.paint()
            phase, comb = roll() * 6, 15 + roll() * 6
            for j in range(-3, 19):  # colours dropped on water, and a comb drawn through them
                col = veins[1 + j % 3]
                for i in range(33):
                    x = 46 + i * 4.4
                    y = j * 11.5 + math.sin(x / comb + phase) * 9 + math.sin(x / 41 + j * 0.7) * 6
                    (cr.line_to if i else cr.move_to)(x, y)
                k.stroke(col, 5.4, 0.9)
                for i in range(33):
                    x = 46 + i * 4.4
                    y = j * 11.5 + 5.4 + math.sin(x / comb + phase) * 9 + math.sin(x / 41 + j * 0.7) * 6
                    (cr.line_to if i else cr.move_to)(x, y)
                k.stroke("#fff8e6", 1.1, 0.6)
            k.box(16, 12, 36, 160)
            k.shade(cairo.LinearGradient(16, 0, 52, 0), [(0, C.mix(hide, "#000000", 0.45)), (0.35, C.mix(hide, "#ffffff", 0.18)), (1, hide)])
            cr.fill()
            for x, y in ((178, 12), (178, 172)):  # its corners are leather too
                k.poly((x, y), (x - 40, y), (x, y + (40 if y < 90 else -40))).fill(hide)
                k.line(x - 40, y, x, y + (40 if y < 90 else -40)).stroke(GILT, 2.2)
            k.line(52, 12, 52, 172).stroke(GILT, 2.4)
            for y in (34, 66, 118, 150):
                k.box(16, y - 3.6, 34, 7.2).fill(C.mix(hide, "#000000", 0.32))
                k.line(16, y - 4.6, 50, y - 4.6).line(16, y + 4.6, 50, y + 4.6).stroke(GILT, 1.8)
            for y in (92,):
                for a in range(4):
                    k.oval(33 + math.cos(a * 1.5708) * 5, y + math.sin(a * 1.5708) * 5, 4.4, 2.4, a * 1.5708).fill(GILT)
        k.box(16, 12, 162, 160, 9).stroke(SEPIA, 2.6)
        # the label
        lx, ly, m = 114, 92, 51
        d = f"M{lx - m + 8} {ly - m}L{lx + m - 8} {ly - m}Q{lx + m - 8} {ly - m + 8} {lx + m} {ly - m + 8}L{lx + m} {ly + m - 8}Q{lx + m - 8} {ly + m - 8} {lx + m - 8} {ly + m}L{lx - m + 8} {ly + m}Q{lx - m + 8} {ly + m - 8} {lx - m} {ly + m - 8}L{lx - m} {ly - m + 8}Q{lx - m + 8} {ly - m + 8} {lx - m + 8} {ly - m}Z"
        with k.at(1.5, 3):
            k.svg(d).fill("#000000", 0.32)
        k.svg(d).fill(PAGE)
        k.svg(d).stroke(SEPIA, 1.8)
        with k.at(lx, ly, 0.90), k.at(-lx, -ly):
            k.svg(d).stroke(GILT2, 1.8)
        flat, x, y = fit(s, 72, 82, ly, lx)
        spread(cr, flat, x, y + 1.4, 1.3, C.mix(PAGE, SEPIA, 0.45), 12)
        put(cr, flat, x, y)
        if seed % 3 == 0:  # somebody has stopped in the middle
            k.svg("M140 170L154 170L154 191L147 185L140 191Z").fill(OXBLOOD if hide != OXBLOOD else MOSS)

    # ---------------------------------------------------------------- words
    def prompt(self, nerd: bool) -> Prompt:
        return Prompt([Bit("❦ ", "goldlit", bold=True), Bit("{dir}", "goldlit", bold=True)], [Bit(", ", "muted"), Bit("{branch}", "violetlit")],
                      [Bit("¶", "goldlit"), Bit("❯", "violetlit", bold=True)], [Bit("¶", "red"), Bit("❯", "red", bold=True)], [Bit("overdue: {code}", "red")])

    def bar(self, c: dict[str, str], t: Tones, dark: bool, on: Callable[[str], str]) -> Bar:
        back = c["bg_alt"]
        dim = C.ensure_contrast(c["muted"], back, 4.5)
        gold = "#d9b26a"
        return Bar(back, dim, "point", [Cell(" ❦ {session} ", t["on_wine"], t["wine"], True)],
                   [Cell("volumes out: {windows} ", dim), Cell(" {dir} ", c["fg"], c["surface"]), Cell(" {clock} ", "#241509", gold, True)],
                   [Cell(" {n}. {name} ", dim)], [Cell(" vol. {n}: {name} ", "#241509", gold, True)], Cell(" SHHH! ", on(t["wine"]), t["wine"], True), " ")

    ask, rofi_size = "title, author or shelf mark", 24
    rofi_field = "border: 0 0 1px 0; border-color: $gilt; background-color: $well;"
    rofi_on = "border: 0 0 0 3px; border-color: $gilt;"

    def rofi_title(self) -> str:
        return "The Catalogue"

    def lock(self, k: Lock) -> list[str]:
        t = k.t
        return [*locked(k, t["gilt"], t["gilt"], k.c["bg_alt"], 6, "the reading room is closed", 2), k.shape(582, 312, 0, 40, "rgba(00000000)", k.rgb(t["gilt"], 0.6), 4, thick=1), k.shape(26, 120, 240, -170, k.rgb(t["wine"]), k.rgb(t["wine"]), 0, thick=0)]
