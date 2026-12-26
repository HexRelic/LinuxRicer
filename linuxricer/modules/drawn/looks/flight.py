"""Flight manual: a ship built by engineers who like switches. Panels with screws, lamps that light up, and four stripes on everything."""

from __future__ import annotations

import math
from typing import Callable

import cairo

from ....core import color as C
from .. import art
from ..look import Bar, Bit, Cell, Cut, Hand, Key, Letters, Lock, Look, Nine, Parts, Prompt, Strip, Tones
from ..shapes import N, box
from ..signs import FILES, ON_PAPER, SIGN, SOLID, notes
from ..stamp import S, is_tile, put, rounded, spread, surface, use
from ..widgets import arrow, controls

NAVY, GOLD, ORANGE, CRIMSON = "#2e4e7e", "#d9b36a", "#e8722a", "#a53838"
FOUR = (NAVY, GOLD, ORANGE, CRIMSON)
BONE, STEEL, INK, MOSS, SKY, PLUM, TEAL = "#eceae5", "#aeb4bb", "#171b1f", "#729e86", "#4a78a8", "#7a5c7a", "#5b8c85"
RING = "M48 4a38 38 0 1 0 .1 0Z"
SHIELD = "M48 3 83 12Q88 44 74 63 64 76 48 82 32 76 22 63 8 44 13 12Z"
DELTA = "M48 2Q53 2 56 8L88 68Q91 78 81 78H15Q5 78 8 68L40 8Q43 2 48 2Z"
HEX = "M48 2 83 22V62L48 82 13 62V22Z"
BADGE = "M20 8H76Q82 8 82 14V58Q82 66 75 69L52 80Q48 82 44 80L21 69Q14 66 14 58V14Q14 8 20 8Z"
OVAL = "M48 8C73 8 91 23 91 42S73 76 48 76 5 61 5 42 23 8 48 8Z"
# a patch for each mission: its shape, its cloth, where the stripes run, and what is embroidered besides the sign
PATCH = {"folder": (RING, INK, "arc", "orbit"), "documents": (BADGE, NAVY, "foot", "stars"), "download": (DELTA, INK, "foot", "stars"), "music": (OVAL, PLUM, "side", "stars"),
         "pictures": (HEX, TEAL, "foot", "sun"), "videos": (RING, CRIMSON, "side", "stars"), "projects": (SHIELD, INK, "arc", "stars"), "public": (HEX, NAVY, "side", "orbit"),
         "templates": (BADGE, MOSS, "side", "stars"), "desktop": (OVAL, NAVY, "foot", "stars"), "home": (SHIELD, SKY, "foot", "sun"), "remote": (RING, NAVY, "arc", "orbit")}
SHIP = "M48 34c7 5 10 14 10 22l5 7v7l-9-4q-6 3-12 0l-9 4v-7l5-7c0-8 3-17 10-22Z"


def _stripes(how: str) -> str:
    if how == "foot":
        return "".join(f'<path d="M0 {66 + i * 4}Q48 {60 + i * 4} 96 {66 + i * 4}V{70.2 + i * 4}Q48 {64.2 + i * 4} 0 {70.2 + i * 4}Z" fill="{c}"/>' for i, c in enumerate(FOUR))
    if how == "side":
        return "".join(f'<path d="M{-6 + i * 5} 90 {38 + i * 5}-6h5.200L{-0.8 + i * 5} 90Z" fill="{c}"/>' for i, c in enumerate(FOUR))
    return "".join(f'<path d="M-4 {78 - i * 4.4}C24 {74 - i * 4.4} 62 {58 - i * 4.4} 100 {6 - i * 4.4 + i * 1.6}" fill="none" stroke="{c}" stroke-width="4.600"/>' for i, c in enumerate(FOUR))


def _sky(what: str) -> str:
    stars = "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{BONE}"/>' for x, y, r in ((26, 24, 1), (70, 20, 1.3), (61, 13, .8), (34, 15, .9), (22, 46, .8), (76, 36, 1), (66, 60, .8), (29, 60, 1), (53, 25, .7)))
    if what == "orbit":
        return stars + f'<ellipse cx="48" cy="44" rx="33" ry="10" fill="none" stroke="{STEEL}" stroke-width="1.600" transform="rotate(-24 48 44)"/>'
    if what == "sun":
        return "".join(f'<circle cx="48" cy="46" r="{r}" fill="{c}"/>' for r, c in ((30, C.mix(GOLD, TEAL, 0.55)), (24, GOLD), (18, ORANGE)))
    return stars


def _thread(d: str, solid: bool, col: str = BONE, wide: float = 4.6) -> str:
    """Embroidered: the thread runs across the line."""
    dark = "#0c0e10"
    if solid:
        return f'<path d="{d}" transform="translate(.8 1.500)" fill="{dark}" stroke="{dark}" stroke-width="3" opacity=".5"/><path d="{d}" fill="{col}" stroke="{col}" stroke-width="2.600" stroke-linejoin="round"/>'
    line = 'fill="none" stroke-linecap="round" stroke-linejoin="round"'
    return (f'<path d="{d}" transform="translate(.8 1.500)" {line} stroke="{dark}" stroke-width="{wide + .6}" opacity=".5"/><path d="{d}" {line} stroke="{col}" stroke-width="{wide}"/>'
            f'<path d="{d}" fill="none" stroke="{C.mix(col, "#000000", .22)}" stroke-width="{wide}" stroke-dasharray=".7 1.500"/>')


class Flight(Look):
    """Mission patches for folders, instruments for apps."""

    id, name = "flight", "Flight manual (switches and stripes)"
    home, late = "Starfield Void", "Starfield Bone"
    tabs, motion = "separator", "snappy"
    title_size, disc, knob, under = 0.86, 22, 22, 8
    key = Key("knob", "soft", "tick", line="rim", weight=1.4)  # a knob with a mark; engraved
    hand = Hand(w=1.4, lens="round", bars="dotted", tip="solid", dot="square")
    letters = Letters("┼─┼│┼─┼│", "✕□-", "!◉✓○×", "⌖", "·", "▮│", "\U000f14de")
    shape = {"line": "rim", "wide": 2, "big": "12px", "small": "8px", "hot": "orange", "on_hot": "on_orange", "paper": "panel", "bar": "panel", "pill": "99px"}
    cuts = (Cut((24, 24, 28, 24), (16, 16, 20, 16)), Cut((15, 26, 15, 26), (0, 0, 0, 0)))
    parts: Parts = {
        "header": "background: $panel; color: $fg; border: none; box-shadow: none;",
        "side": "background: $panel; color: $fg; border-right: 1px solid $groove;",
        "side_header": "background: none; border-color: transparent;",
        "row_hover": "background: alpha($fg, 0.08); border-radius: 99px;",
        "row_on": "background: $orange; color: $on_orange; font-weight: 700; border-radius: 99px; box-shadow: inset 8px 0 0 -3px $navy;",
        "button": "background: linear-gradient($key_hi, $key 45%, $key_lo); color: $fg; border: 1px solid $groove; border-radius: 8px; box-shadow: inset 0 1px 0 alpha(#ffffff, 0.14), 0 2px 0 $groove; "
                  "margin-bottom: 2px; transition: 90ms;",
        "button_hover": "background: linear-gradient($key_hi, $key_hi); color: $fg; border-color: $gold;",
        "button_down": "background: linear-gradient($key_lo, $key); color: $fg; box-shadow: inset 0 -3px 0 $orange, inset 0 2px 4px alpha(#000000, 0.4);",
        "main": "background: $orange; color: $on_orange; border: 1px solid $groove; font-weight: 700; box-shadow: inset 0 1px 0 alpha(#ffffff, 0.3), 0 2px 0 $groove;",
        "danger": "background: $crimson; color: $on_crimson;",
        "entry": "background: $glass; color: $fg; border: 1px solid $groove; border-radius: 8px; box-shadow: inset 0 2px 4px alpha(#000000, 0.22); outline: none;",
        "entry_focus": "border-color: $orange; box-shadow: inset 0 0 0 1px $orange;",
        "menu": "background: $panel; color: $fg; border: 2px solid $rim; border-radius: 12px; box-shadow: 0 8px 22px alpha(#000000, 0.4); padding: 8px;",
        "item": "border-radius: 7px;",
        "item_hover": "background: $orange; color: $on_orange; font-weight: 700; border-radius: 7px;",
        "rule": "background: linear-gradient(90deg, $navy 25%, $gold 25%, $gold 50%, $orange 50%, $orange 75%, $crimson 75%); min-height: 2px;",
        "card": "background: $surface; color: $fg; border: 1px solid $groove; border-radius: 12px; box-shadow: inset 0 0 0 3px $panel;",
        "tab_on": "background: $surface; color: $fg; font-weight: 700; box-shadow: inset 0 -3px 0 $orange; border-radius: 8px 8px 0 0;",
        "thing_hover": "background: alpha($fg, 0.07); border-radius: 12px;",
        "thing_on": "background: $pick; color: $fg; box-shadow: inset 0 0 0 2px $gold; border-radius: 12px;",
        "mark": "background: $glass; border: 2px solid $rim; box-shadow: none;",
        "mark_on": "background: $orange; color: $on_orange; border: 2px solid $rim; box-shadow: 0 0 9px alpha($orange, 0.7);",
        "switch": "background: $glass; border: 1px solid $groove; border-radius: 6px; box-shadow: inset 0 2px 4px alpha(#000000, 0.3);",
        "switch_on": "background: linear-gradient(90deg, $go 50%, $glass 50%);",
        "knob": "background: linear-gradient(90deg, $key_hi, $key_lo); border-radius: 5px; box-shadow: 0 0 0 1px $groove; outline: none;",
        "trough": "background: $glass; box-shadow: inset 0 0 0 1px $groove; border-radius: 4px;",
        "fill": "background: linear-gradient(90deg, $navy, $gold 40%, $orange 75%, $crimson); border-radius: 4px;",
        "tip": "background: $bone; color: $ink; border: none; border-left: 4px solid $orange; border-radius: 5px; box-shadow: none; font-weight: 700;",
        "toast": "background: $bone; color: $ink; border: 2px solid $rim; border-left: 8px solid $orange; border-radius: 10px; box-shadow: 0 8px 20px alpha(#000000, 0.35);",
        "control": "border: none; border-radius: 50%; box-shadow: none; background: none; color: transparent;",
        "bar": "background: $panel; color: $fg; border: 2px solid $rim; border-radius: 10px; box-shadow: none;",
    }
    more4 = f"""{arrow("$panel", "2px solid $rim")}
headerbar button.image-button, headerbar menubutton > button {{ min-width: 26px; min-height: 26px; padding: 2px; }}
.sidebar-pane .title {{ color: $goldlit; }}
gridview {{ background: linear-gradient(alpha($fg, 0.045) 1px, alpha($fg, 0) 1px) 0 0 / 34px 34px, linear-gradient(90deg, alpha($fg, 0.045) 1px, alpha($fg, 0) 1px) 0 0 / 34px 34px, $bg; }}
{controls(22)}
gridview > child picture {{ transition: transform 260ms cubic-bezier(0.2, 0.8, 0.2, 1); }}
gridview > child:hover picture {{ transform: translateY(-4px) rotate(-3deg); }}"""

    def tones(self, t: Tones, c: dict[str, str], dark: bool) -> None:
        orange, panel = c["accent"], c["bg_alt"]
        ink = "#14171a"
        key = c["surface"] if dark else C.mix(c["bg"], "#ffffff", 0.6)
        navy, gold, crimson = c["blue"], c["yellow"], c["red"]
        t.update(orange=orange, on_orange=C.best_fg(orange, "#ffffff", ink), panel=panel, ink=ink, bone="#eceae5", navy=navy, gold=C.lit(gold, 0.63, 0.6) if not dark else gold, crimson=crimson,
                 on_crimson=C.best_fg(crimson, "#ffffff", ink), goldlit=C.ensure_contrast(gold, panel, 4.5), key=key, key_hi=C.mix(key, "#ffffff", 0.1 if dark else 0.7), key_lo=C.mix(key, "#000000", 0.22 if dark else 0.09),
                 groove=C.mix(panel, "#000000", 0.5 if dark else 0.28), rim=C.mix(c["border"], c["fg"], 0.25 if dark else 0.1), glass=C.mix(panel, "#000000", 0.4) if dark else C.mix(panel, "#000000", 0.04),
                 go=C.lit(c["green"], 0.5 if dark else 0.42), metal=C.mix(c["border"], c["fg"], 0.18 if dark else 0.0),
                 alarm=C.ensure_contrast(crimson, c["bg"], 5), clear=C.ensure_contrast(c["green"], c["bg"], 5))

    # ------------------------------------------------------------- pictures
    def window(self, t: Tones) -> Nine:
        """A panel in its rack: a bevelled rim, and four screws, none of them straight."""
        n, e = 112, 9
        surf, k = art.sheet(n, n)
        metal = t["metal"]
        k.box(0, 0, n, n, 13)
        k.shade(cairo.LinearGradient(0, 0, 0, n), [(0, C.mix(metal, "#ffffff", 0.3)), (0.12, metal), (0.88, metal), (1, C.mix(metal, "#000000", 0.4))])
        k.c.fill()
        k.box(0.5, 0.5, n - 1, n - 1, 12.5).stroke(t["groove"], 1.1)
        k.box(1.8, 1.8, n - 3.6, n - 3.6, 11.4).stroke("#ffffff", 0.9, 0.16)
        k.box(e - 1.6, e - 1.6, n - 2 * e + 3.2, n - 2 * e + 3.2, 3).fill(t["groove"])
        art.hole(k, e, e, n - 2 * e, n - 2 * e)
        for x, y, turn in ((5.6, 5.6, 0.5), (n - 5.6, 5.6, 1.9), (n - 5.6, n - 5.6, 0.1), (5.6, n - 5.6, 1.2)):
            k.dot(x, y + 0.5, 3.5).fill(t["groove"])
            k.shade(cairo.LinearGradient(x, y - 3, x, y + 3), [(0, C.mix(metal, "#ffffff", 0.65)), (1, C.mix(metal, "#000000", 0.2))])
            k.dot(x, y, 3.1)
            k.c.fill()
            dx, dy = math.cos(turn) * 2.5, math.sin(turn) * 2.5
            k.line(x - dx, y - dy, x + dx, y + dy).stroke(t["groove"], 1.2)
        return Nine(art.png(surf), (34, 34, 34, 34), (17, 17, 17, 17))

    inset = (9, 9, 9, 9)

    def strip(self, t: Tones) -> Strip:
        """The four stripes, and the scale of an instrument."""
        w, h = 240, 15
        surf, k = art.sheet(w, h)
        k.box(0, 0, w, h).fill(t["panel"])
        for x in range(0, w, 6):
            five = x % 30 == 0
            k.box(x, 1 if five else 2.5, 1, 4.5 if five else 3).fill(t["muted"], 0.85 if five else 0.45)
        for i, name in enumerate(("navy", "gold", "orange", "crimson")):
            k.box(0, 7 + i * 2, w, 2).fill(t[name])
        return Strip(art.png(surf), w, h)

    def control(self, t: Tones, name: str, over: bool = False) -> bytes:
        """A lamp in its socket."""
        n = self.knob
        surf, k = art.sheet(n, n)
        c = n / 2
        col = {"close": C.lit(t["crimson"], 0.52), "max": t["go"], "min": t["gold"]}[name]
        if over:
            k.glow(c, c, c, col, 1)
        k.shade(cairo.LinearGradient(0, 2, 0, n - 2), [(0, C.mix(t["metal"], "#ffffff", 0.55)), (1, C.mix(t["metal"], "#000000", 0.35))])
        k.dot(c, c, c - 2)
        k.c.fill()
        k.dot(c, c, c - 3.8).fill(t["groove"])
        k.shade(cairo.RadialGradient(c - 1.4, c - 2, 0.5, c, c, c - 4.6), [(0, C.mix(col, "#ffffff", 0.75)), (0.5, col), (1, C.mix(col, "#000000", 0.4 if not over else 0.1))])
        k.dot(c, c, c - 4.6)
        k.c.fill()
        k.oval(c - 1.6, c - 2.8, 2, 1.1, -0.4).fill("#ffffff", 0.75)
        return art.png(surf)

    def plate(self, t: Tones, fill: str, bar: bool) -> str:
        r = 10 if bar else 14
        rim, groove, metal = t["rim"], t["groove"], t["metal"]
        out = (f'<path d="{box(0, 0, N, N, (r,) * 4)}" fill="{groove}"/><path d="{box(1, 1, N - 1, N - 1, (r - 1,) * 4)}" fill="{metal}"/><path d="{box(3, 3, N - 3, N - 3, (r - 3,) * 4)}" fill="{groove}"/>'
               f'<path d="{box(4, 4, N - 4, N - 4, (r - 4,) * 4)}" fill="{fill}"/>')

        def screw(x: float, y: float, q: float, turn: float) -> str:
            return (f'<circle cx="{x}" cy="{y}" r="{q}" fill="{groove}"/><circle cx="{x}" cy="{y - .4}" r="{q - .6}" fill="{C.mix(rim, "#ffffff", .3)}"/>'
                    f'<path d="M{x - math.cos(turn) * (q - 1):.2f} {y - math.sin(turn) * (q - 1):.2f}L{x + math.cos(turn) * (q - 1):.2f} {y + math.sin(turn) * (q - 1):.2f}" stroke="{groove}" stroke-width="1.100"/>')
        if bar:  # rivets: a screw would be stretched
            return out + "".join(f'<circle cx="{x}" cy="{y}" r="1.500" fill="{C.mix(rim, "#ffffff", .3)}"/>' for x in (10, N - 10) for y in (9.5, N - 9.5))
        four = "".join(f'<path d="M5 {N - 13 + i * 2}H{N - 5}v2H5Z" fill="{t[c]}"/>' for i, c in enumerate(("navy", "gold", "orange", "crimson")))
        return out + four + screw(11.5, 11.5, 3.4, 0.5) + screw(N - 11.5, 11.5, 3.4, 1.8) + screw(11.5, N - 20, 3.4, 1.1) + screw(N - 11.5, N - 20, 3.4, 0.1)

    # ------------------------------------------------------------- GTK 3, Xfwm4
    def gtk3(self, p: Parts, t: Tones) -> None:
        a = " , ".join(f"{t[c]} {i * 25}%, {t[c]} {(i + 1) * 25}%" for i, c in enumerate(("navy", "gold", "orange", "crimson")))
        p["header"] += f" background: linear-gradient({a}) 0 100% / 100% 8px no-repeat, {t['panel']}; padding-bottom: 8px;"

    def faces(self, t: Tones, disc: Callable[..., str]) -> tuple[dict[str, str], str]:
        def lamp(col: str) -> str:
            return f"background-image: radial-gradient(circle closest-side, {C.mix(col, '#ffffff', 0.5)} 0%, {col} 45%, {t['groove']} 62%, {t['rim']} 70%, {t['rim']} 90%, alpha({t['rim']}, 0) 100%);"
        return {"": lamp(t["gold"]), ".close": lamp(C.lit(t["crimson"], 0.52)), ".maximize": lamp(t["go"]), ":hover": f"color: {t['ink']};"}, f"alpha({t['ink']}, 0)"

    def frame3(self, t: Tones) -> tuple[str, int]:
        return f"0 0 0 1px {t['groove']}, 0 0 0 6px {t['metal']}, 0 0 0 7px {t['groove']}, 0 12px 26px 4px alpha(#000000, 0.45)", 7

    def xfwm(self, b, name: str, over: bool, down: bool) -> None:
        if name not in self.known:
            b.sign("fg", 1.8)
            return
        col = {"close": "crimson", "hide": "gold"}.get(name, "go")
        b.disc("rim", b.r + 1.2)
        b.disc("groove", b.r - 0.8)
        b.disc(col, b.r - 2)
        b.use("#ffffff", 0.8 if over else 0.5)
        b.cr.arc(b.x - b.r * 0.2, b.y - b.r * 0.3, b.r * 0.2, 0, math.tau)
        b.cr.fill()
        if over or down:
            b.sign("ink", 1.8)

    # ---------------------------------------------------------------- icons
    def folder(self, what: str) -> str:
        if what in FILES:
            return self._sheet(what)
        if what.startswith("trash"):
            return self._airlock(what.endswith("full"))
        shape, cloth, how, sky = PATCH[what]
        sign = SIGN[what] or SHIP
        col = ORANGE if what == "folder" else BONE
        extra = {"music": notes(BONE), "public": "".join(f'<circle cx="{x}" cy="{y}" r="5.500" fill="{BONE}"/>' for x, y in ((37, 55), (59, 45), (59, 65))), "pictures": f'<circle cx="60" cy="45" r="4" fill="{BONE}"/>'}.get(what, "")
        weave = "".join(f"M0 {y}H96" for y in range(-4, 90, 3))
        edge = GOLD if cloth in (INK, NAVY, PLUM) else BONE
        lift = {"foot": -13, "side": -11, "arc": -12}[how]
        return (f'<defs><clipPath id="p"><path d="{shape}"/></clipPath></defs><path d="{shape}" transform="translate(0 2.500)" fill="#0a0c0e" stroke="#0a0c0e" stroke-width="7" stroke-linejoin="round" opacity=".4"/>'
                f'<path d="{shape}" fill="{edge}" stroke="{edge}" stroke-width="7.500" stroke-linejoin="round"/><path d="{shape}" fill="{cloth}"/>'
                f'<g clip-path="url(#p)">{_sky(sky)}{_stripes(how)}<path d="{weave}" stroke="#000000" stroke-width=".8" opacity=".16"/></g>'
                f'<path d="{shape}" fill="none" stroke="{C.mix(edge, "#000000", .3)}" stroke-width="7" stroke-dasharray=".9 1.900"/><path d="{shape}" fill="none" stroke="{C.mix(cloth, "#000000", .45)}" stroke-width="1.200"/>'
                f'<g transform="translate(0 {lift})">{_thread(sign, what in SOLID or what == "folder", col, 3.4 if what == "remote" else 4.6)}{extra}</g>')

    @staticmethod
    def _sheet(what: str) -> str:
        """A page of the manual, with its register."""
        tab = {"text": ORANGE, "image": SKY, "audio": PLUM, "video": CRIMSON, "archive": GOLD, "program": MOSS}[what]
        page = (f'<path d="M20 8H70V80H20Z" transform="translate(3 3)" fill="{STEEL}"/><path d="M70 22h9v20h-9Z" fill="{tab}"/><path d="M70 46h9v14h-9Z" fill="{GOLD if tab != GOLD else NAVY}" opacity=".6"/><path d="M18 6H72V78H18Z" fill="{BONE}" stroke="#8b9097" stroke-width="1.200"/>'
                + "".join(f'<path d="M18 {6 + i * 2}h54v2H18Z" fill="{c}"/>' for i, c in enumerate(FOUR)) + "".join(f'<circle cx="24" cy="{y}" r="2" fill="{STEEL}"/>' for y in (24, 42, 60)))
        if what == "text":
            return page + f'<path d="M31 24h34M31 32h28M31 48h34M31 56h30M31 64h20" stroke="{INK}" stroke-width="2.600"/><path d="M31 40h18" stroke="{ORANGE}" stroke-width="4"/>'
        if what == "image":
            return page + (f'<path d="M30 20h37v36H30Z" fill="{INK}"/><circle cx="55" cy="31" r="7" fill="{GOLD}"/><path d="M44 35q12-1 21-9" stroke="{BONE}" stroke-width="1.400" fill="none"/><path d="M30 56V47q9-6 18-3t19-4v16Z" fill="{ORANGE}"/><path d="M30 56v-4q12-5 37-2v6Z" fill="{CRIMSON}"/>'
                           f'<path d="M31 64h26M31 70h16" stroke="{INK}" stroke-width="2.400"/>')
        col = NAVY if what in ("archive",) else tab
        return page + (f'<g transform="translate(0 {5 if what == "archive" else -4})"><path d="{ON_PAPER[what]}" fill="{col if what == "video" else "none"}" stroke="{col}" stroke-width="4.600" stroke-linecap="square" stroke-linejoin="round"/>'
                       f'{notes(col) if what == "audio" else ""}</g>')

    @staticmethod
    def _airlock(full: bool) -> str:
        inside = "".join(f'<circle cx="{x}" cy="{y}" r="1.200" fill="{BONE}"/>' for x, y in ((38, 34), (57, 30), (48, 50), (62, 48), (36, 52)))
        junk = (f'<g transform="rotate(-20 42 38)"><path d="M34 32h15v11H34Z" fill="{GOLD}"/><path d="M34 36h15" stroke="{INK}" stroke-width="1.400"/></g><path d="M50 44l12-6 3 8-10 5Z" fill="{STEEL}"/><circle cx="43" cy="52" r="5" fill="{CRIMSON}"/>') if full else inside
        bolts = "".join(f'<circle cx="{48 + math.cos(a) * 33:.1f}" cy="{42 + math.sin(a) * 33:.1f}" r="2.600" fill="{INK}"/>' for a in (i / 12 * math.tau for i in range(12)))
        return (f'<circle cx="48" cy="44" r="40" fill="#0a0c0e" opacity=".4"/><circle cx="48" cy="42" r="40" fill="{STEEL}"/><circle cx="48" cy="42" r="40" fill="none" stroke="#6f767e" stroke-width="2"/>{bolts}'
                f'<circle cx="48" cy="42" r="26.500" fill="{ORANGE if full else "#6f767e"}"/><circle cx="48" cy="42" r="22.500" fill="{INK}"/>{junk}<path d="M30 32q4-8 12-10" stroke="#ffffff" stroke-width="2.400" stroke-opacity=".5" fill="none" stroke-linecap="round"/>'
                f'<path d="M10 75h76v9H10Z" fill="{GOLD}"/><path d="M14 84l8-9h9l-8 9ZM32 84l8-9h9l-8 9ZM50 84l8-9h9l-8 9ZM68 84l8-9h9l-8 9Z" fill="{INK}"/>')

    def app(self, cr: cairo.Context, s: cairo.ImageSurface, t: Callable[[str], str], seed: int) -> None:
        """An instrument for the panel: a bone-white module, four stripes, screws, and the logo behind round glass."""
        bone, ink, steel = t(BONE), t(INK), t(STEEL)
        a, side, r = 10, S - 20, 26
        use(cr, "#000000", 0.3)
        rounded(cr, a, a + 5, side, side, r)
        cr.fill()
        rounded(cr, a, a, side, side, r)
        g = cairo.LinearGradient(0, a, 0, a + side)
        shell = [bone, bone, C.mix(bone, "#000000", 0.13)] if seed % 4 else [C.mix(ink, "#ffffff", 0.2), C.mix(ink, "#ffffff", 0.11), ink]
        for at, col in zip((0, 0.6, 1), shell):
            g.add_color_stop_rgb(at, *C.to_rgbf(col))
        cr.set_source(g)
        cr.fill_preserve()
        cr.save()
        cr.clip()
        for i, col in enumerate(FOUR):  # they come in from the lower left and leave at the right
            use(cr, t(col))
            cr.set_line_width(8.6)
            y = S - 14 - i * 8.2
            cr.move_to(-5, y)
            cr.curve_to(S * 0.3, y, S * 0.72, y - 6, S + 5, y - 66)
            cr.stroke()
        cr.restore()
        rounded(cr, a + 1.5, a + 1.5, side - 3, side - 3, r - 1.5)
        use(cr, C.mix(ink, steel, 0.35))
        cr.set_line_width(3)
        cr.stroke()
        rounded(cr, a + 4.5, a + 4.5, side - 9, side - 9, r - 4)
        use(cr, "#ffffff", 0.35)
        cr.set_line_width(1.6)
        cr.stroke()
        for i, (x, y) in enumerate(((a + 17, a + 17), (a + side - 17, a + 17), (a + side - 17, a + side - 17), (a + 17, a + side - 17))):
            for q, col in ((7.4, C.mix(ink, steel, 0.3)), (6, steel)):
                use(cr, col)
                cr.arc(x, y, q, 0, math.tau)
                cr.fill()
            turn = (seed >> i) % 10 / 3
            use(cr, ink)
            cr.set_line_width(2)
            cr.move_to(x - math.cos(turn) * 4.6, y - math.sin(turn) * 4.6)
            cr.line_to(x + math.cos(turn) * 4.6, y + math.sin(turn) * 4.6)
            cr.stroke()
        c, cy = S / 2, S / 2 - 2
        for q, col in ((66, C.mix(ink, steel, 0.25)), (63, steel), (58, ink)):
            use(cr, col)
            cr.arc(c, cy, q, 0, math.tau)
            cr.fill()
        face = cairo.RadialGradient(c, cy - 24, 6, c, cy, 58)
        lamp = t((NAVY, TEAL, PLUM, SKY)[seed // 4 % 4])
        face.add_color_stop_rgb(0, *C.to_rgbf(C.mix(lamp, ink, 0.25)))
        face.add_color_stop_rgb(1, *C.to_rgbf(C.mix(ink, "#000000", 0.35)))
        cr.set_source(face)
        cr.arc(c, cy, 56.5, 0, math.tau)
        cr.fill()
        use(cr, bone, 0.75)
        for i in range(36):  # the scale around the dial
            q = i / 36 * math.tau
            far = 49.5 if i % 3 else 47
            cr.set_line_width(1.2 if i % 3 else 2)
            cr.move_to(c + math.cos(q) * far, cy + math.sin(q) * far)
            cr.line_to(c + math.cos(q) * 53.5, cy + math.sin(q) * 53.5)
            cr.stroke()
        tile, w = is_tile(s), s.get_width()
        size = 66 if tile else 80
        k = size / w
        flat, f = surface(size, size)
        f.scale(k, k)
        if tile:
            rounded(f, 0, 0, w, w, w * 0.2)
            f.clip()
        put(f, s, 0, 0)
        x, y = c - size / 2, cy - size / 2
        spread(cr, flat, x, y + 2, 2.6, "#000000", 10)
        spread(cr, flat, x, y, 1.5, bone, 14)
        put(cr, flat, x, y)
        cr.save()  # glass
        cr.arc(c, cy, 56.5, 0, math.tau)
        cr.clip()
        shine = cairo.LinearGradient(c - 40, cy - 56, c + 10, cy + 10)
        shine.add_color_stop_rgba(0, 1, 1, 1, 0.42)
        shine.add_color_stop_rgba(1, 1, 1, 1, 0)
        cr.arc(c - 10, cy - 44, 62, 0, math.tau)
        cr.set_source(shine)
        cr.fill()
        cr.restore()

    # ---------------------------------------------------------------- words
    def prompt(self, nerd: bool) -> Prompt:
        return Prompt([Bit("▌", "blue"), Bit("▌", "yellow"), Bit("▌", "accent"), Bit("▌", "red"), Bit("{dir}", "fg", bold=True)], [Bit("  "), Bit("{branch}", "accent2")],
                      [Bit("GO", "clear", bold=True), Bit(" ▸", "accent")], [Bit("NO GO", "alarm", bold=True), Bit(" ▸", "accent")], [Bit("Houston, {code}", "alarm")])

    def bar(self, c: dict[str, str], t: Tones, dark: bool, on: Callable[[str], str]) -> Bar:
        """The four stripes, then the annunciator panel."""
        back = t["panel"]
        dim = C.ensure_contrast(c["muted"], back, 4.5)
        four = [Cell("", t[x], t[x]) for x in ("navy", "gold", "orange", "crimson")]
        return Bar(back, dim, "slant", [Cell(" ⌖ {session} ", "#14171a", "#eceae5", True) if dark else Cell(" ⌖ {session} ", "#eceae5", "#22282e", True), *four],
                   [Cell("T+{day} ", C.ensure_contrast(t["gold"], back, 4.5)), *reversed(four), Cell(" {dir} ", C.ensure_contrast(c["fg"], c["surface"], 4.5), c["surface"]), Cell(" {clock} ", t["on_orange"], t["orange"], True)],
                   [Cell(" {n} {name} ", dim)], [Cell(" {n} {name} ", t["on_orange"], t["orange"], True)], Cell(" MASTER ARM ", t["on_crimson"], t["crimson"], True))

    ask, rofi_size = "state the nature of your mission", 17
    rofi_head = "text-color: $goldlit;"
    rofi_field = "border: 1px; border-color: $line; border-radius: 8px; background-color: $glass;"
    rofi_on = "border: 0 0 0 6px; border-color: $gold;"

    def rofi_title(self) -> str:
        return "MISSION CONTROL"

    def lock(self, k: Lock) -> list[str]:
        t, c = k.t, k.c
        out = [k.shape(660, 330, 0, 50, k.rgb(t["panel"], 0.95), k.rgb(t["rim"]), 18, thick=4)]
        out += [k.shape(652, 7, 0, 194 - i * 7, k.rgb(t[x]), k.rgb(t[x]), 0, thick=0) for i, x in enumerate(("navy", "gold", "orange", "crimson"))]
        return [*out, k.label("$TIME", 104, k.rgb(c["fg"]), 0, 90, font=k.title), k.label('cmd[update:60000] date +"DAY %j  /  %A %d %B"', 17, k.rgb(t["goldlit"]), 0, 0, font=k.mono),
                k.field(0, -62, 380, 52, rounding=9, outer=k.rgb(t["orange"]), inner=k.rgb(t["glass"], 0.98), thick=2, font=k.mono)]
