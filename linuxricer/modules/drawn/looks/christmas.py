"""Christmas: velvet, pine and gingerbread. Windows are framed in candy cane with snow on top, and the lights hang from every title bar."""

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
from ..stamp import S, alphas, is_tile, put, spread, surface, use
from ..widgets import arrow, controls

CREAM, GOLD, RED, PINE, DEEP, BERRY = "#fff4dc", "#f2c14e", "#dc535e", "#79b383", "#173e2b", "#6f1720"
DOUGH, CRUST, BARK = "#b9773f", "#8a5128", "#4a2a18"
# the paper each present is wrapped in: ground, pattern, its colour, ribbon
WRAP = {"folder": (RED, "stripes", "#c43f4c", CREAM), "documents": (CREAM, "trees", PINE, RED), "download": ("#2f7a50", "snow", CREAM, GOLD), "music": (GOLD, "dots", "#d99c2b", RED),
        "pictures": ("#d9a0a5", "dots", CREAM, "#a8323c"), "videos": ("#a8323c", "stars", GOLD, CREAM), "projects": ("#3f6f8f", "snow", CREAM, RED), "public": (CREAM, "stripes", "#e9a7aa", "#2f7a50"),
        "templates": ("#a8c89f", "plaid", "#79a56f", RED), "desktop": ("#2f7a50", "plaid", "#235f3d", CREAM), "remote": ("#2a5674", "stars", GOLD, CREAM)}


def _flake(x: float, y: float, r: float, col: str, w: float = 1.3) -> str:
    d = ""
    for i in range(6):
        a = i / 6 * math.tau
        ex, ey = x + math.cos(a) * r, y + math.sin(a) * r
        d += f"M{x} {y}L{ex:.1f} {ey:.1f}"
        for side in (0.6, -0.6):
            mx, my = x + math.cos(a) * r * 0.58, y + math.sin(a) * r * 0.58
            d += f"M{mx:.1f} {my:.1f}L{mx + math.cos(a + side) * r * 0.36:.1f} {my + math.sin(a + side) * r * 0.36:.1f}"
    return f'<path d="{d}" stroke="{col}" stroke-width="{w}" stroke-linecap="round" fill="none"/>'


def _star5(x: float, y: float, r: float, col: str) -> str:
    d = "".join(f"{'L' if i else 'M'}{x + math.sin(i * math.pi / 5) * r * (1 if i % 2 == 0 else 0.45):.1f} {y - math.cos(i * math.pi / 5) * r * (1 if i % 2 == 0 else 0.45):.1f}" for i in range(10))
    return f'<path d="{d}Z" fill="{col}"/>'


def _pattern(kind: str, col: str) -> str:
    if kind == "stripes":
        return "".join(f'<path d="M{x} 20h7L{x - 26} 90h-7Z" fill="{col}"/>' for x in range(8, 140, 15))
    if kind == "dots":
        return "".join(f'<circle cx="{8 + i * 12 + (j % 2) * 6}" cy="{34 + j * 9}" r="2.4" fill="{col}"/>' for j in range(6) for i in range(8))
    if kind == "snow":
        return "".join(_flake(x, y, r, col) for x, y, r in ((18, 40, 6), (34, 66, 5), (18, 70, 4), (77, 42, 5), (66, 70, 6), (82, 64, 4), (33, 44, 3.500)))
    if kind == "stars":
        return "".join(_star5(x, y, r, col) for x, y, r in ((17, 40, 5), (32, 68, 4), (15, 64, 3), (80, 40, 4), (68, 68, 5), (83, 60, 3), (31, 45, 2.600), (66, 45, 2.600)))
    if kind == "trees":
        return "".join(f'<path d="M{x} {y - 8 * k}l{6 * k} {8 * k}h-{3 * k}l{4 * k} {6 * k}h-{14 * k}l{4 * k}-{6 * k}h-{3 * k}Z" fill="{col}"/>' for x, y, k in ((18, 44, 1), (33, 66, .8), (15, 69, .7), (79, 46, .8), (67, 68, 1), (84, 68, .6)))
    return "".join(f'<path d="M{x} 20v70" stroke="{col}" stroke-width="5" stroke-opacity=".6"/>' for x in range(14, 96, 17)) + "".join(f'<path d="M0 {y}h96" stroke="{col}" stroke-width="5" stroke-opacity=".6"/>' for y in range(34, 90, 15))


def _sugar(d: str, solid: bool, wide: float = 5) -> str:
    """A sign piped in icing, with a soft shadow under it."""
    if solid:
        return (f'<path d="{d}" transform="translate(1 1.800)" fill="{BARK}" fill-opacity=".45" stroke="{BARK}" stroke-opacity=".45" stroke-width="5" stroke-linejoin="round"/>'
                f'<path d="{d}" fill="#fffdf6" stroke="#fffdf6" stroke-width="4" stroke-linejoin="round"/>')
    line = 'fill="none" stroke-linecap="round" stroke-linejoin="round"'
    return (f'<path d="{d}" transform="translate(1 1.800)" {line} stroke="{BARK}" stroke-opacity=".45" stroke-width="{wide + 1}"/><path d="{d}" {line} stroke="#fffdf6" stroke-width="{wide}"/>'
            f'<path d="{d}" transform="translate(-.6 -.8)" {line} stroke="#ffffff" stroke-width="1.2"/>')


def _bow(x: float, y: float, col: str, k: float = 1) -> str:
    dark = C.mix(col, "#000000", 0.28)
    return (f'<g transform="translate({x} {y}) scale({k})"><path d="M0 1C-9 6-13 11-17 18L-9 15-7 21C-5 13-2 7 0 2ZM0 1C9 6 13 11 17 18L9 15 7 21C5 13 2 7 0 2Z" fill="{dark}"/>'
            f'<path d="M0 0C-6-13-22-13-22-4S-8 7 0 1ZM0 0C6-13 22-13 22-4S8 7 0 1Z" fill="{col}"/><path d="M-3-1C-8-8-17-9-17-4S-8 3-3 0ZM3-1C8-8 17-9 17-4S8 3 3 0Z" fill="{dark}"/><ellipse cx="0" cy="0" rx="5" ry="5.500" fill="{col}"/>'
            f'<path d="M-2-3q2-2 4 0" stroke="#ffffff" stroke-opacity=".6" stroke-width="1.400" fill="none" stroke-linecap="round"/></g>')


class Christmas(Look):
    """Presents for folders, cookies for apps, icing for lines."""

    id, name = "christmas", "Christmas (icing and candy cane)"
    home, late = "Christmas Night", "Christmas Night (Light)"
    tabs, motion = "round", "bouncy"
    title_size, disc, knob, under = 1.55, 25, 24, 8
    key = Key("cookie", trim="icing", line="sugar", weight=0)  # a biscuit with icing; written with the icing bag
    hand = Hand("beads", 1.9)
    letters = Letters("❄─❄│❄─❄│", "✕□-", "!★✓○×", "❄", "•", "┃┊", "\U000f0e44")
    keep = frozenset((DOUGH, CRUST, BARK, "#fffdf6", "#ffffff", "#c9dbe8"))
    shape = {"line": "icing", "wide": 2, "big": "14px", "small": "11px", "hot": "ribbon", "on_hot": "on_ribbon", "paper": "bg_alt", "bar": "bg_alt", "on": "gold", "on_on": "on_gold", "pill": "99px"}
    cuts = (Cut((34, 24, 24, 24), (20, 15, 15, 15)), Cut((15, 18, 16, 18), (0, 0, 0, 0)))
    parts: Parts = {
        "header": "background: $bg_alt; color: $fg; border: none; box-shadow: none;",
        "side": "background: linear-gradient($bg_alt, $velvet); color: $fg;",
        "side_header": "background: none; border-color: transparent;",
        "row_hover": "background: alpha($icing, 0.13); border-radius: 11px;",
        "row_on": "background: $ribbon; color: $on_ribbon; font-weight: 700; border-radius: 0; box-shadow: inset 0 2px 0 $gold, inset 0 -2px 0 $gold;",
        "button": "background: $dough; color: $on_dough; border: 2px dotted $sugar; border-radius: 12px; box-shadow: 0 0 0 2px $dough, 0 3px 0 2px $crust; margin: 2px 2px 5px 2px; transition: 90ms;",
        "button_hover": "background: $crumb; color: $on_dough;",
        "button_down": "background: $gold; color: $on_gold; box-shadow: inset 0 3px 0 alpha($crust, 0.45), 0 0 0 2px $gold, 0 3px 0 2px $crust;",
        "main": "background: $ribbon; color: $on_ribbon; border: 2px dotted $sugar; box-shadow: 0 0 0 2px $ribbon, 0 3px 0 2px $wine; font-weight: 700;",
        "danger": "background: $red; color: $red_fg; box-shadow: 0 0 0 2px $red;",
        "entry": "background: $well; color: $fg; border: 1px solid alpha($icing, 0.55); border-radius: 11px; box-shadow: none; outline: none;",
        "entry_focus": "border-color: $gold; box-shadow: 0 0 0 1px $gold;",
        "menu": "background: $bg_alt; color: $fg; border: 2px solid $icing; border-radius: 14px; box-shadow: 0 8px 22px alpha($night, 0.6); padding: 8px;",
        "item": "border-radius: 9px;",
        "item_hover": "background: $gold; color: $on_gold; font-weight: 700; border-radius: 9px;",
        "rule": "background: alpha($icing, 0.4); min-height: 2px;",
        "card": "background: $surface; color: $fg; border: 2px dashed alpha($icing, 0.6); border-radius: 14px; box-shadow: none;",
        "tab_on": "background: $ribbon; color: $on_ribbon; font-weight: 700; box-shadow: inset 0 -2px 0 $gold; border-radius: 11px 11px 0 0;",
        "thing_hover": "background: alpha($icing, 0.12); border-radius: 14px;",
        "thing_on": "background: $pick; color: $fg; box-shadow: inset 0 0 0 2px $gold; border-radius: 14px;",
        "mark": "background: $well; border: 2px solid $icing; box-shadow: none;",
        "mark_on": "background: $gold; color: $on_gold; border: 2px solid $icing; box-shadow: 0 0 8px alpha($gold, 0.6);",
        "switch": "background: $well; border: 1px solid alpha($icing, 0.6); box-shadow: none;",
        "switch_on": "background: $holly; box-shadow: none;",
        "knob": "background: $sugar; box-shadow: 0 1px 3px alpha(#000000, 0.4); outline: none;",
        "trough": "background: $well; box-shadow: inset 0 0 0 1px alpha($icing, 0.5); border-radius: 99px;",
        "fill": "background: repeating-linear-gradient(115deg, $cane, $cane 6px, $sugar 6px, $sugar 12px); border-radius: 99px;",
        "tip": "background: $sugar; color: $on_sugar; border: none; border-radius: 9px; box-shadow: none; font-weight: 700;",
        "toast": "background: $holly; color: $on_holly; border: 2px dotted $sugar; border-radius: 14px; box-shadow: 0 0 0 2px $holly; font-weight: 700;",
        "control": "border: none; border-radius: 50%; box-shadow: none; background: none; color: transparent;",
        "bar": "background: $bg_alt; color: $fg; border: 2px solid $icing; border-radius: 12px; box-shadow: none;",
    }
    more4 = f"""{arrow("$bg_alt", "2px solid $icing")}
headerbar button.image-button, headerbar menubutton > button, headerbar splitbutton {{ border-radius: 99px; min-width: 26px; min-height: 26px; padding: 2px; }}
.sidebar-pane .title {{ color: $goldlit; }}
gridview {{ background: linear-gradient(to top, alpha($sugar, 0.14), alpha($sugar, 0) 34%), $bg; }}
{controls(24)}
@keyframes lr-ring {{ 20% {{ transform: rotate(7deg); }} 45% {{ transform: rotate(-6deg); }} 70% {{ transform: rotate(3deg); }} }}
gridview > child:hover picture, gridview > child:hover image {{ animation: lr-ring 0.6s ease-in-out; transform-origin: 50% 0%; }}"""

    def tones(self, t: Tones, c: dict[str, str], dark: bool) -> None:
        gold = c["yellow"]
        ribbon = C.mix(c["accent"], "#000000", 0.18) if dark else c["accent"]
        dough = "#a06034" if dark else "#c98a52"
        ink = "#2a170d"
        t.update(gold=gold, on_gold=C.best_fg(gold, "#ffffff", ink), goldlit=C.ensure_contrast(gold, c["bg_alt"], 4.5), ribbon=ribbon, on_ribbon=C.best_fg(ribbon, "#ffffff", ink), wine=C.mix(ribbon, "#000000", 0.45),
                 icing=c["fg"] if dark else C.mix(c["border"], c["accent"], 0.35), sugar="#fff8e8", on_sugar=ink, dough=dough, crumb=C.mix(dough, "#ffffff", 0.14), crust=C.mix(dough, "#000000", 0.42),
                 on_dough=C.best_fg(dough, "#ffffff", ink), velvet=C.mix(c["bg_alt"], "#000000", 0.28) if dark else C.mix(c["bg_alt"], c["accent"], 0.12),
                 well=C.mix(c["bg_alt"], "#000000", 0.3) if dark else "#ffffff", holly=C.lit(c["green"], 0.3 if dark else 0.36, 0.55), on_holly="#ffffff", cane=C.lit(c["accent"], 0.46, 0.75),
                 bulb1=C.lit(c["red"], 0.6), bulb2=gold, bulb3=C.lit(c["green"], 0.55), bulb4="#7fc4e8")

    # ------------------------------------------------------------- pictures
    def window(self, t: Tones) -> Nine:
        """Candy cane all around, and what fell in the night lies on top."""
        w, h, side, top = 136, 136, 8, 17
        surf, k = art.sheet(w, h)
        c = k.c
        k.box(0, top - side, w, h - top + side, 11).fill(t["sugar"], keep=True)
        with k.inside():
            step = 17
            for i in range(-h // step - 1, (w + h) // step + 1):
                x = i * step
                k.poly((x, h), (x + step / 2, h), (x + step / 2 + h, 0), (x + h, 0)).fill(t["cane"])
                k.poly((x + step * .66, h), (x + step * .8, h), (x + step * .8 + h, 0), (x + step * .66 + h, 0)).fill(t["cane"], 0.55)
        for i, a in ((0.6, 0.35), (side - 0.6, 0.3)):  # it is round, so its edges are darker
            k.box(i, top - side + i, w - 2 * i, h - top + side - 2 * i, max(1, 11 - i)).stroke("#3a0a10", 1.2, a)
        k.box(side / 2 - 0.8, top - side / 2 - 0.8, w - side + 1.6, h - top + 0.6, 8).stroke("#ffffff", 1.5, 0.55)
        # snow
        roll = dice(4)
        for col, low, a in (("#b9cfe0", 1.6, 1), ("#ffffff", 0, 1)):
            r2 = dice(4)
            c.move_to(0, top - 6)
            c.curve_to(0, top - 12, 5, top - 13, 9, top - 13)
            x = 9.0
            while x < w - 9:
                step = min(w - 9 - x, 14 + r2() * 14)
                k.quad(x + step / 2, top - 15.5 - r2() * 2.4, x + step, top - 13)
                x += step
            c.curve_to(w - 4, top - 13, w, top - 12, w, top - 6)
            c.curve_to(w, top - 2 + low, w - 7, top - 3 + low, w - 9, top - 4 + low)
            x = w - 9.0
            while x > 9:
                step = min(x - 9, 9 + r2() * 12)
                k.quad(x - step / 2, top - 4 + low + r2() * 4.2, x - step, top - 5 + low)
                x -= step
            c.curve_to(7, top - 3 + low, 0, top - 2 + low, 0, top - 6)
            c.close_path()
            k.fill(col, a)
        for _ in range(26):
            k.dot(3 + roll() * (w - 6), 4 + roll() * 6, 0.5).fill("#cfe3f2", 0.9)
        art.hole(k, side, top, w - 2 * side, h - top - side)
        return Nine(art.png(surf), (48, 34, 34, 34), (24, 17, 17, 17))

    inset = (17, 8, 8, 8)

    def strip(self, t: Tones) -> Strip:
        """A string of lights."""
        w, h = 176, 22
        surf, k = art.sheet(w, h)
        k.box(0, 0, w, h).fill(t["bg_alt"])
        bulbs = [t[f"bulb{i}"] for i in (1, 2, 3, 4)]
        k.round()
        for i in range(2):
            k.c.move_to(i * w / 2, 1.5)
            k.quad(w / 4 + i * w / 2, 13, (i + 1) * w / 2, 1.5)
        k.stroke(C.mix(t["bg_alt"], "#000000", 0.6), 1.6)
        for i in range(8):
            u = (i % 4 + 0.5) / 4
            x, y = (i // 4 + u) * w / 2, 1.5 + 11.5 * 2 * u * (1 - u)
            col = bulbs[(i * 3 + i // 4) % 4]
            k.glow(x, y + 6.5, 11, col, 0.55)
            k.box(x - 1.7, y - 0.6, 3.4, 3, 0.8).fill("#2f3b30")
            k.svg(f"M{x} {y + 2} C{x + 5} {y + 3} {x + 4.2} {y + 9} {x} {y + 12.4} C{x - 4.2} {y + 9} {x - 5} {y + 3} {x} {y + 2}Z").fill(col)
            k.oval(x - 1.3, y + 5.4, 0.9, 1.9, 0.3).fill("#ffffff", 0.85)
        return Strip(art.png(surf), w, h)

    def control(self, t: Tones, name: str, over: bool = False) -> bytes:
        """A bauble."""
        n = self.knob
        surf, k = art.sheet(n, n)
        col = {"close": t["bulb1"], "max": t["bulb3"], "min": t["gold"]}[name]
        cx, cy, r = n / 2, n / 2 + 1.6, n * 0.37
        if over:
            k.glow(cx, cy, n / 2, col, 0.9)
        k.box(cx - 2.6, cy - r - 2.6, 5.2, 4, 1).fill(t["gold"])
        k.oval(cx, cy - r - 3, 1.7, 1.5).stroke(t["gold"], 1)
        k.shade(cairo.RadialGradient(cx - r * 0.35, cy - r * 0.4, 0.5, cx, cy, r), [(0, C.mix(col, "#ffffff", 0.6)), (0.45, col), (1, C.mix(col, "#000000", 0.42))])
        k.dot(cx, cy, r)
        k.c.fill()
        with k.at(cx, cy):
            k.oval(0, 0, r * 0.98, r * 0.3).stroke(C.mix(col, "#ffffff", 0.7), 0.9, 0.7)
        k.oval(cx - r * 0.38, cy - r * 0.45, r * 0.24, r * 0.15, -0.6).fill("#ffffff", 0.95)
        return art.png(surf)

    def plate(self, t: Tones, fill: str, bar: bool) -> str:
        icing, cane, sugar = t["icing"], t["cane"], t["sugar"]
        if bar:  # a biscuit's edge: icing in dots
            r = 13
            return (f'<path d="{box(0, 0, N, N, (r,) * 4)}" fill="{fill}"/><path d="{box(1, 1, N - 1, N - 1, (r - 1,) * 4)}" fill="none" stroke="{icing}" stroke-width="2"/>'
                    f'<path d="{box(4.5, 4.5, N - 4.5, N - 4.5, (r - 4,) * 4)}" fill="none" stroke="{t["gold"]}" stroke-width="1" stroke-opacity=".55"/>')
        r, y = 15, 8
        stripes = "".join(f'<path d="M{x} {N}h6.500L{x + 6.5 + N} 0h-6.500Z"/>' for x in range(-N, N, 13))
        snow = ("M0 17C0 9 4 6.500 10 6.500Q22 2.500 34 5.500Q46 3 60 5.500Q74 2.500 86 5.500Q98 3 110 6.500C116 6.500 120 9 120 17C120 20 115 20 111 17Q103 22 96 16Q88 19 82 15.500Q70 19 60 15.500Q48 19 38 15.500Q30 20 24 16Q17 22 10 17C5 20 0 20 0 17Z")
        return (f'<defs><clipPath id="r"><path d="{box(0, y, N, N, (r,) * 4)}"/></clipPath></defs><path d="{box(0, y, N, N, (r,) * 4)}" fill="{sugar}"/><g clip-path="url(#r)" fill="{cane}">{stripes}</g>'
                f'<path d="{box(5, y + 5, N - 5, N - 5, (r - 5,) * 4)}" fill="{fill}"/><path d="{box(5.5, y + 5.5, N - 5.5, N - 5.5, (r - 5.5,) * 4)}" fill="none" stroke="#3a0a10" stroke-opacity=".4"/>'
                f'<path d="{snow}" transform="translate(0 1.500)" fill="#b9cfe0"/><path d="{snow}" fill="#ffffff"/>')

    # ------------------------------------------------------------- GTK 3, Xfwm4
    def gtk3(self, p: Parts, t: Tones) -> None:
        p["header"] += f" border-bottom: 3px solid {t['gold']};"

    def faces(self, t: Tones, disc: Callable[..., str]) -> tuple[dict[str, str], str]:
        def bauble(col: str) -> str:
            return f"background-image: radial-gradient(circle closest-side at 40% 36%, {C.mix(col, '#ffffff', 0.7)} 0%, {col} 45%, {C.mix(col, '#000000', 0.35)} 100%, alpha({col}, 0) 108%);"
        return {"": bauble(t["gold"]), ".close": bauble(t["bulb1"]), ".maximize": bauble(t["bulb3"]), ":hover": f"color: {t['on_sugar']};"}, f"alpha({t['on_sugar']}, 0)"

    def frame3(self, t: Tones) -> tuple[str, int]:
        return f"0 0 0 2px {t['cane']}, 0 0 0 5px {t['sugar']}, 0 0 0 7px {t['cane']}, 0 12px 28px 4px alpha(#000000, 0.45)", 9

    def xfwm(self, b, name: str, over: bool, down: bool) -> None:
        if name not in self.known:
            b.sign("fg", 1.8)
            return
        col = {"close": "bulb1", "hide": "gold"}.get(name, "bulb3")
        b.use("gold")
        b.cr.rectangle(b.x - 2.4, b.y - b.r - 2.4, 4.8, 4)
        b.cr.fill()
        b.disc(C.mix(b.t[col], "#000000", 0.35), b.r)
        b.disc(col, b.r - 1.3)
        b.use("#ffffff", 0.85)
        b.cr.arc(b.x - b.r * 0.34, b.y - b.r * 0.36, b.r * 0.2, 0, math.tau)
        b.cr.fill()
        if over or down:
            b.sign("on_sugar", 1.9)

    # ---------------------------------------------------------------- icons
    def folder(self, what: str) -> str:
        if what in FILES:
            return self._file(what)
        if what.startswith("trash"):
            return self._sack(what.endswith("full"))
        if what == "home":
            return self._house()
        ground, kind, col, ribbon = WRAP[what]
        shade = C.mix(ground, "#1a0a08", 0.3)
        solid = what in SOLID
        light = C.luminance(ground) > 0.45
        tag = {"music": notes("#fffdf6"), "public": "".join(f'<circle cx="{x}" cy="{y}" r="5.500" fill="#fffdf6"/>' for x, y in ((37, 55), (59, 45), (59, 65))), "pictures": '<circle cx="60" cy="45" r="4" fill="#fffdf6"/>'}.get(what, "")
        label = ""
        if SIGN[what]:  # the sign is a cookie tied to the ribbon
            label = (f'<circle cx="48" cy="57" r="22" fill="{BARK}" fill-opacity=".35"/><circle cx="48" cy="55.500" r="21.500" fill="{CRUST}"/><circle cx="48" cy="55" r="20.500" fill="{DOUGH}"/>'
                     f'<circle cx="48" cy="55" r="17.800" fill="none" stroke="#fffdf6" stroke-width="1.800" stroke-dasharray="0.100 4.100" stroke-linecap="round"/><g transform="translate(48 55) scale(.7) translate(-48 -55)">{_sugar(SIGN[what], solid, 6)}{tag}</g>')
        edge = C.mix(ribbon, "#000000", 0.2)
        return (f'<defs><clipPath id="b"><path d="M8 34h80v43q0 3-3 3H11q-3 0-3-3Z"/></clipPath><linearGradient id="s" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ffffff" stop-opacity=".25"/><stop offset=".3" stop-color="#ffffff" stop-opacity="0"/>'
                '<stop offset="1" stop-color="#1a0a08" stop-opacity=".28"/></linearGradient></defs>'
                f'<path d="M8 34h80v43q0 3-3 3H11q-3 0-3-3Z" fill="{ground}"/><g clip-path="url(#b)">{_pattern(kind, col)}<path d="M8 34h80v6H8Z" fill="#1a0a08" opacity=".28"/><path d="M42 30h12v52H42Z" fill="{ribbon}"/>'
                f'<path d="M42 30h2v52h-2ZM52 30h2v52h-2Z" fill="{edge}"/><path d="M8 34h80v46H8Z" fill="url(#s)"/></g>'
                f'<path d="M4 22q0-3 3-3h82q3 0 3 3v11q0 3-3 3H7q-3 0-3-3Z" fill="{C.mix(ground, "#ffffff", 0.12) if not light else ground}"/><path d="M4 31h88v2q0 3-3 3H7q-3 0-3-3Z" fill="{shade}" opacity=".55"/>'
                f'<path d="M41 19h14v17H41Z" fill="{ribbon}"/><path d="M41 19h2v17h-2ZM53 19h2v17h-2Z" fill="{edge}"/>{_bow(48, 14, ribbon, .95)}{label}')

    @staticmethod
    def _house() -> str:
        """Gingerbread."""
        drops = "".join(f'<circle cx="{x}" cy="{y}" r="3.200" fill="{c}"/><circle cx="{x - 1}" cy="{y - 1}" r="1" fill="#ffffff" opacity=".8"/>' for x, y, c in
                        ((21, 41, RED), (31, 31.500, GOLD), (40, 22.500, PINE), (56, 22.500, RED), (65, 31.500, PINE), (75, 41, GOLD)))
        return (f'<path d="M66 8h9v16h-9Z" fill="{CRUST}"/><path d="M64 5h13q2 4-1 6-3-2-5 0-3 2-6 0-3-2-1-6Z" fill="#ffffff"/><path d="M19 42h58v36q0 2-2 2H21q-2 0-2-2Z" fill="{DOUGH}"/><path d="M19 42h58v6H19Z" fill="{CRUST}" opacity=".5"/>'
                f'<path d="M48 8 88 44q2 5-3 5L48 17 11 49q-5 0-3-5Z" fill="{CRUST}"/><path d="M48 5 88 41q3 5-2 7-3-4-6-1-3 2-6-3-3 1-6-4-3 2-6-4-4 2-7-4-4 1-7-5-3 6-7 5-3 6-7 4-3 6-6 4-3 5-6 4-3 5-6 3-3-3-6 1-5-2-2-7Z" fill="#ffffff"/>{drops}'
                f'<path d="M40 80V62q0-8 8-8t8 8v18Z" fill="{BERRY}"/><path d="M40 80V62q0-8 8-8t8 8v18" fill="none" stroke="#fffdf6" stroke-width="2.200" stroke-dasharray="0.100 4" stroke-linecap="round"/><circle cx="52.500" cy="68" r="1.400" fill="{GOLD}"/>'
                + "".join(f'<path d="M{x} 57h10v10h-10Z" fill="#ffe08a" stroke="#fffdf6" stroke-width="2.200"/><path d="M{x + 5} 57v10M{x} 62h10" stroke="#fffdf6" stroke-width="1.600"/>' for x in (25, 61))
                + '<path d="M12 80q8-6 16-2 10-3 20 1 12-4 20-1 8-4 16 2v3H12Z" fill="#ffffff" stroke="#c9dbe8" stroke-width="1"/>')

    @staticmethod
    def _sack(full: bool) -> str:
        toys = (f'<g transform="rotate(-14 34 14)"><path d="M24 4h18v20H24Z" fill="{GOLD}"/><path d="M31 4h4v20h-4Z" fill="{RED}"/></g><g transform="rotate(10 60 14)"><path d="M50 2h20v24H50Z" fill="#2f7a50"/><path d="M58 2h4v24h-4ZM50 11h20v4H50Z" fill="{CREAM}"/></g>'
                f'<path d="M46 26V8q0-7 6-7t6 6" fill="none" stroke="#ffffff" stroke-width="5" stroke-linecap="round"/><path d="M46 26V8q0-7 6-7t6 6" fill="none" stroke="{RED}" stroke-width="5" stroke-dasharray="4 4"/>') if full else ""
        body = "M27 26C8 42 6 70 16 78q32 8 64 0c10-8 8-36-11-52Z"
        return (f'{toys}<path d="{body}" fill="#a8323c"/><path d="M66 27c18 15 20 43 11 51q-10 3-20 4C72 66 74 42 60 26Z" fill="{BERRY}" opacity=".7"/><path d="M22 50q-5 14 0 24" stroke="#ffffff" stroke-opacity=".35" stroke-width="3" fill="none" stroke-linecap="round"/>'
                + (f'<path d="M24 22q24-7 48 0 4 4 0 8-24 7-48 0-4-4 0-8Z" fill="#fffdf6"/>' if full else
                   f'<path d="M30 26C26 18 22 14 26 8q6 5 10 2 6 5 12 0 6 5 12 0 4 3 10-2 4 6 0 10l-4 8Z" fill="#a8323c"/><path d="M28 23q20-5 40 0 3 3 0 6-20 5-40 0-3-3 0-6Z" fill="{GOLD}"/><path d="M61 28q8 6 7 14M58 29q2 8-2 14" stroke="{GOLD}" stroke-width="3" fill="none" stroke-linecap="round"/>')
                + _flake(44, 57, 11, "#fffdf6", 2.4))

    @staticmethod
    def _file(what: str) -> str:
        paper = f'<path d="M24 6h36l15 15v54q0 4-4 4H24q-4 0-4-4V10q0-4 4-4Z" fill="{CREAM}" stroke="#d9c49a" stroke-width="1.500"/><path d="M60 6v11q0 4 4 4h11Z" fill="#dcc79e"/>'
        holly = (f'<g transform="translate(30 17)"><path d="M0 0q3-6 9-5-1 3 2 5-3 1-3 5-5 1-8-5ZM0 0q-3-6-9-5 1 3-2 5 3 1 3 5 5 1 8-5Z" fill="#2f7a50"/><circle cx="-2" cy="1" r="2.600" fill="{RED}"/><circle cx="2.500" cy="1.500" r="2.600" fill="{RED}"/><circle cx="0" cy="-2" r="2.600" fill="{RED}"/></g>')
        if what == "text":  # a wish list
            return paper + holly + "".join(f'<path d="M31 {y}h5v5h-5Z" fill="none" stroke="#a8323c" stroke-width="1.800"/><path d="M42 {y + 2.5}h{n}" stroke="{BARK}" stroke-width="2.600" stroke-linecap="round"/>' for y, n in ((32, 22), (43, 17), (54, 22), (65, 12))) + \
                f'<path d="M31 34l2.500 3 5-7M31 45l2.500 3 5-7" fill="none" stroke="#2f7a50" stroke-width="2.200" stroke-linecap="round" stroke-linejoin="round"/>'
        if what == "image":  # a card
            return (f'<path d="M8 12h80v62H8Z" fill="{CREAM}"/><path d="M8 12h80v62H8Z" fill="none" stroke="{RED}" stroke-width="3" stroke-dasharray="7 5"/><path d="M16 20h64v46H16Z" fill="#173a5c"/><circle cx="66" cy="31" r="6" fill="#fff3c4"/>'
                    '<path d="M16 58q16-9 32-2t32-3v13H16Z" fill="#ffffff"/><path d="M34 28l9 13h-4l7 11H22l7-11h-4Z" fill="#2f7a50"/><path d="M27 41q7 4 14 0M24 51q10 5 20 0" stroke="#f2c14e" stroke-width="1.600" fill="none"/>'
                    f'{_star5(34, 27, 4, GOLD)}<g fill="#ffffff"><circle cx="54" cy="27" r="1.300"/><circle cx="58" cy="42" r="1.300"/><circle cx="73" cy="45" r="1.300"/><circle cx="23" cy="29" r="1.300"/></g>')
        col = {"audio": "#a8323c", "video": "#2f7a50", "archive": DOUGH, "program": "#2a5674"}[what]
        return paper + (f'<g transform="translate(0 {1 if what == "archive" else -4})"><path d="{ON_PAPER[what]}" fill="{col if what == "video" else "none"}" stroke="{col}" stroke-width="4.500" stroke-linecap="round" stroke-linejoin="round"/>'
                        f'{notes(col) if what == "audio" else ""}</g><path d="M20 73q14-6 28-1t27-1v4q0 4-4 4H24q-4 0-4-4Z" fill="#ffffff"/>')

    def app(self, cr: cairo.Context, s: cairo.ImageSurface, t: Callable[[str], str], seed: int) -> None:
        """A cookie in the shape of the logo, iced around the edge, with sugar on it."""
        dough, crust, bark = DOUGH, CRUST, BARK
        roll = dice(seed)
        tile, w = is_tile(s), s.get_width()
        size, m = (112 if tile else 124), 34
        k, n = size / w, size + 2 * m
        flat, b = surface(n, n)
        b.translate(m, m)
        b.scale(k, k)
        put(b, s, 0, 0)

        def fatter(r: float) -> cairo.ImageSurface:
            """Rounder than the logo: first much too fat, so that dents fill up."""
            out, c = surface(n, n)
            spread(c, flat, 0, 0, r, "#ffffff", 32)
            return out
        base, inner, line = fatter(25), fatter(17), fatter(13.5)
        x = y = (S - n) / 2
        y -= 3
        for d, a in ((9, 0.14), (7, 0.2)):
            use(cr, "#1a0a06", a)
            cr.mask_surface(base, x, y + d)
        use(cr, crust)
        for d in range(6, -1, -1):
            cr.mask_surface(base, x, y + d)
        use(cr, C.mix(dough, "#ffffff", 0.18))
        cr.mask_surface(base, x, y - 1)
        body, b = surface(n, n)
        g = cairo.LinearGradient(0, 0, n * 0.4, n)
        for at, col in ((0, C.mix(dough, "#ffd9a0", 0.3)), (0.6, dough), (1, C.mix(dough, crust, 0.5))):
            g.add_color_stop_rgb(at, *C.to_rgbf(col))
        b.set_source(g)
        b.mask_surface(base)
        b.set_operator(cairo.OPERATOR_ATOP)
        for _ in range(150):  # crumbs and holes
            use(b, crust if roll() < 0.6 else "#e0a468", 0.5)
            b.arc(roll() * n, roll() * n, 0.6 + roll() * 1.3, 0, math.tau)
            b.fill()
        put(cr, body, x, y + 1)
        # icing: a line that is not quite steady
        ring, b = surface(n, n)
        use(b, "#ffffff")
        b.mask_surface(inner)
        b.set_operator(cairo.OPERATOR_DEST_OUT)
        b.mask_surface(line)
        use(cr, bark, 0.45)
        cr.mask_surface(ring, x + 0.6, y + 2.4)
        use(cr, "#fffaf0")
        cr.mask_surface(ring, x, y + 0.6)
        use(cr, bark, 0.4)
        spread(cr, flat, x + 0.5, y + 3, 2.2, bark, 10) if tile else cr.mask_surface(flat, x + 0.8, y + 3)
        spread(cr, flat, x, y + 0.6, 2.4, "#fffaf0", 14)
        put(cr, flat, x, y + 0.6)
        # hundreds and thousands, on the dough and the icing only
        low, wide, high = alphas(base)
        art_, _w, _h = alphas(line)
        colours = [t(RED), t(GOLD), t(PINE), "#7fc4e8", "#fffaf0"]
        for _ in range(130):
            px, py = roll() * n, roll() * n
            i = int(py) * wide + int(px)
            if int(py) >= high or low[i] < 250 or art_[i] > 10:
                continue
            a = roll() * math.pi
            cr.set_line_cap(cairo.LINE_CAP_ROUND)
            cr.set_line_width(2.6)
            use(cr, colours[int(roll() * 5) % 5])
            cr.move_to(x + px - math.cos(a) * 1.8, y + py - math.sin(a) * 1.8)
            cr.line_to(x + px + math.cos(a) * 1.8, y + py + math.sin(a) * 1.8)
            cr.stroke()
        if seed % 5 == 0:  # some still have the snow on them
            top = alphas(base)[0]
            pts = [(px, next((j for j in range(high) if top[j * wide + px] > 200), None)) for px in range(0, n, 3)]
            pts = [(a, b_) for a, b_ in pts if b_ is not None and b_ < n * 0.34]
            use(cr, "#ffffff")
            for i, (px, py) in enumerate(pts):
                cr.arc(x + px, y + py + 1, 5 + 2.4 * math.sin(i * 1.3), 0, math.tau)
                cr.fill()

    # ---------------------------------------------------------------- words
    def prompt(self, nerd: bool) -> Prompt:
        return Prompt([Bit("❄ ", "cyan"), Bit("{dir}", "goldlit", bold=True)], [Bit(" on ", "muted"), Bit("{branch}", "green", bold=True)],
                      [Bit("*<|:-)", "accent", bold=True)], [Bit("*<|:-(", "red", bold=True)], [Bit("a lump of coal, {code}", "muted")])

    def bar(self, c: dict[str, str], t: Tones, dark: bool, on: Callable[[str], str]) -> Bar:
        """A string of lights, and how long it still takes."""
        back = c["bg_alt"]
        dim = C.ensure_contrast(c["muted"], back, 4.5)
        lamps = [Cell("•", C.ensure_contrast(t[f"bulb{i}"], back, 2.6), "", True) for i in (2, 3, 4)]
        wire = Cell("┈", C.mix(dim, back, 0.4))
        return Bar(back, dim, "round", [Cell("❄ {session}", t["on_sugar"], t["sugar"], True), Cell(" ", dim), lamps[0], wire, lamps[1], wire, lamps[2]],
                   [Cell("{sleeps} ", C.ensure_contrast(t["gold"], back, 4.5)), lamps[0], wire, lamps[1], wire, lamps[2], Cell(" ", dim), Cell("{clock}", t["on_gold"], t["gold"], True)],
                   [Cell(" {n} {name} ", dim)], [Cell("{n} {name}", t["on_holly"], t["holly"], True)], Cell("ho ho ho", on(c["yellow"]), c["yellow"], True), "", True)

    ask, rofi_size = "dear Santa…", 28
    rofi_head = "text-color: $goldlit; horizontal-align: 0.5;"
    rofi_field = "border: 2px dash; border-color: $line; border-radius: 11px; background-color: $well;"
    rofi_on = "border: 2px 0; border-color: $gold;"

    def rofi_title(self) -> str:
        return "Under the tree"

    def lock(self, k: Lock) -> list[str]:
        """A present: the ribbon, the label with the hour, and where you sign for it."""
        t, c = k.t, k.c
        gold, sugar = k.rgb(t["gold"]), k.rgb(t["sugar"])
        return [k.shape(640, 340, 0, 40, k.rgb(c["bg_alt"], 0.96), k.rgb(t["icing"]), 22, thick=4), k.shape(54, 340, -230, 40, k.rgb(t["ribbon"]), gold, 0, thick=2),
                k.shape(430, 210, 40, 74, sugar, k.rgb(t["ribbon"]), 14, thick=3), k.label("$TIME", 118, k.rgb(t["ribbon"] if not C.is_dark(t["sugar"]) else t["gold"]), 40, 92, font=k.title),
                k.label(k.day, 20, k.rgb(t["on_sugar"]), 40, 4, font=k.ui), k.field(40, -84, 360, 54, rounding=14, outer=gold, inner=k.rgb(t["well"], 0.96), thick=3, font=k.ui)]
