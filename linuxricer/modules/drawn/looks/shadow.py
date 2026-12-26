"""Shadow Theatre: black card in front of a lamp. What is bright is a hole."""

from __future__ import annotations

import math
from typing import Callable

import cairo

from ....core import color as C
from .. import art
from ..look import Bar, Bit, Cell, Cut, Hand, Key, Letters, Lock, Look, Parts, Prompt, Tones
from ..shapes import N, box
from ..signs import ON_PAPER, notes
from ..stamp import S, is_tile, put, ramp, spread, use
from ..widgets import ICON, arrow, controls


CARD, FIG = "#0a0608", "#0f080c"
_SPRIG = (f'<path d="M48 70C46 54 47 36 50 20" fill="none" stroke="{FIG}" stroke-width="2.2"/><path d="M47 62q-15-1-19-13 16-1 19 13ZM47 48q-14-2-17-13 15 0 17 13ZM48 35q-11-3-12-13 12 2 12 13ZM48 66q14-3 17-15-15 1-17 15Z'
          f'M48 52q13-3 15-14-14 1-15 14ZM49 38q10-3 11-12-10 1-11 12ZM50 22q-3-6 2-11 4 6-2 11Z" fill="{FIG}"/>')
def _figure(d: str) -> str:
    return f'<path d="{d}" fill="{FIG}" fill-rule="evenodd"/>'


SLIDE = {  # glass slides for the lamp: light, colour, edge, and the black paper figure on it
    "folder": ("#fff3c9", "#ffb347", "#8d3350", _SPRIG),
    "documents": ("#fff1c4", "#ffb347", "#b04a3a", _figure("M58 18C44 24 34 38 31 56L28 66h4l3-9c11-1 18-8 21-16l-7 1 9-6c2-6 2-12 0-18ZM24 68h30v3H24Z")),
    "download": ("#e4fff4", "#6cc9b5", "#2b5f6b", _figure("M26 52h44L60 66H36ZM46 14v35H28q4-23 18-35ZM50 20q15 9 17 29H50ZM20 69q7-4 14 0t14 0 14 0 14 0v3H20Z")),
    "music": ("#ffeccc", "#ff9a6b", "#8d3350", _figure("M27 56C27 40 38 36 44 31c2-7 7-10 13-7l8 3-8 3c1 6-1 10-3 14l15 12-17-5c-4 5-10 7-15 6l1 8h4v2H28v-2h5l-1-8c-3-1-5-1-5-1Z"
                                                       "M61 17v-7l9-2v7a3 3 0 1 1-2-2v-2.500l-5 1.100V18a3 3 0 1 1-2-1Z")),
    "pictures": ("#ffe9f2", "#e79bc0", "#6a3a78", _figure("M47 30C40 12 20 12 18 26c-1 10 8 16 18 16-10 2-14 10-10 18 5 8 17 4 21-10 4 14 16 18 21 10 4-8 0-16-10-18 10 0 19-6 18-16-2-14-22-14-29 4l3-12-2-.6"
                                                          "-1.500 9-1.500-9-2 .6Z")),
    "projects": ("#eaf2ff", "#8fb4f2", "#3a3f7c", _figure("M22 70V44h5v5h4v-5h5v5h3V30l9-14 9 14v19h3v-5h5v5h4v-5h5v26H54V60q-6-9-12 0v10ZM47 10h1.500v5l8 2-8 3h-1.500Z")),
    "videos": ("#fff0b8", "#ffcb6b", "#a3552a", _figure("M24 54c4-10 14-12 24-11l8-9 1-8 3 5 9 4-1 4-8 1-4 12 4 6-1 12h-3l-1-11-9-4-9 1-3 6 3 8h-3l-5-9 1-7-6 7v9h-3V60ZM41 41l4-15 4-2-1-5 4-4 4 4-2 5 2 6-6-2-3 13Z")),
    "public": ("#fff1c4", "#ff9a6b", "#7a2f4a", _figure("M36 30a6 6 0 1 0-12 0 6 6 0 0 0 12 0ZM72 30a6 6 0 1 0-12 0 6 6 0 0 0 12 0ZM30 38c6 0 8 4 8 8l10 5 10-5c0-4 2-8 8-8 7 0 8 6 8 12l-3 20H61l-1-15-12 6-12-6-1 15H25l-3-20c0-6 1-12 8-12Z")),
    "templates": ("#f2ecff", "#b79bea", "#4a3a7c", _figure("M37 20l13 27 13-27 3 3-12 30 5 4a8 8 0 1 1-6 5l-3-5-3 5a8 8 0 1 1-6-5l5-4-12-30ZM36 63a3.500 3.500 0 1 0 .1 0ZM64 63a3.500 3.500 0 1 0 .1 0Z")),
    "desktop": ("#fff8dc", "#ffcb6b", "#8a4a2a", _figure("M40 26h16l4 6v27l-4 6H40l-4-6V32ZM42 35v21h12V35ZM45 24a5 5 0 1 1 6 0ZM33 67h30v4H33Z") + '<path d="M48 38q6 7 0 14-6-7 0-14Z" fill="#ff7d5e"/>'),
    "home": ("#ffeccc", "#ff9a6b", "#6a2f52", _figure("M22 68V48h6v-5l5-7 5 7v5h4v-9c-5-7 1-11 6-20 5 9 11 13 6 20v9h4v-5l5-7 5 7v5h6v20H54v-9a6 6 0 0 0-12 0v9Z")),
    "remote": ("#e4f4ff", "#7fb8e8", "#2f4a7c", _figure("M48 14c-13 0-20 9-20 19 0 9 8 17 14 23h12c6-6 14-14 14-23 0-10-7-19-20-19ZM48 18q-9 15-3 34h6q6-19-3-34ZM42 59h12v9H42Z")),
    "trash": ("#f4e6d4", "#b59a80", "#4a3a38", _figure("M34 26h28v4H34ZM44 20h8v4h-8ZM36 33h24q8 14 1 25-3 6-6 7l3 5H38l3-5q-3-1-6-7-7-11 1-25Z")),
    "trash-full": ("#fff1c4", "#ffb347", "#7a3a30", _figure("M36 33h24q8 14 1 25-3 6-6 7l3 5H38l3-5q-3-1-6-7-7-11 1-25ZM36 30l-6-12 9 4 3-9 6 8 7-9 2 11 8-4-5 11Z")),
}


class Shadow(Look):
    """Cut paper, and slides of coloured glass for the folders."""

    id, name = "shadow", "Shadow puppets (cut paper)"
    home, late = "Shadow Theatre", "Shadow Matinee"
    tabs, motion = "fade", "fade"
    title_size, disc = 1.4, 22
    key = Key("lantern", "disc", "bands", weight=1.2)  # a paper lantern; sewn
    hand = Hand("stitched", 1.7, dot="diamond", tip="solid")
    letters = Letters("┌╌┐╎┘╌└╎", "✕◇-", "!☾✓·×", "◆", "•", "┃╎", "\U000f0d02")
    shape = {"line": "lamp", "wide": 1, "big": "0 22px 0 22px", "small": "0 12px 0 12px", "hot": "lamp", "on_hot": "on_lamp", "paper": "card", "bar": "card"}
    cuts = (Cut((34, 34, 34, 34), (16, 16, 16, 16)), Cut((16, 22, 16, 22), (0, 0, 0, 0)))

    parts = {
        "window": "border: 16px solid transparent; border-image: $frame 40 / 16px round; background-clip: padding-box; border-radius: 0; box-shadow: 0 0 44px 2px $haze;",
        "header": "background: $frieze 0 100% / 44px 15px repeat-x, linear-gradient(90deg, $lamp_lo, $magenta 45%, $accent2) 0 100% / 100% 15px no-repeat, $card; "
                  "color: $lamp; border: none; box-shadow: none; padding-bottom: 15px;",
        "side": "background: $card; color: $fg;",
        "side_header": "background: $frieze 0 100% / 44px 15px repeat-x, linear-gradient(90deg, $lamp, $lamp_lo) 0 100% / 100% 15px no-repeat, $card;",
        "row_hover": "background: $warmth; border-radius: 0 14px 0 14px;",
        "row_on": "background: linear-gradient(90deg, $lamp_hi, $lamp 55%, $lamp_lo); color: $on_lamp; font-weight: 700; border-radius: 0 14px 0 14px;",
        "button": "background: $warmth; color: $lamp; border: none; border-radius: 0 12px 0 12px; box-shadow: inset 0 0 0 1px $stitch;",
        "button_hover": "background: $stitch; color: $fg;",
        "button_down": "background: $lamp; color: $on_lamp;",
        "main": "background: linear-gradient(90deg, $lamp_hi, $lamp); color: $on_lamp; font-weight: 700; box-shadow: 0 0 16px $haze;",
        "danger": "background: $red; color: $red_fg; box-shadow: none;",
        "entry": "background: $card; color: $lamp; border: none; border-bottom: 2px dotted $stitch; border-radius: 0; box-shadow: none; outline: none;",
        "entry_focus": "border-bottom: 2px solid $lamp;",
        "menu": "background: $card; color: $fg; border: 5px solid $card; border-radius: 0 22px 0 22px; box-shadow: inset 0 0 0 1px $lamp, 0 0 26px $haze; padding: 9px;",
        "item": "border-radius: 0 12px 0 12px;",
        "item_hover": "background: linear-gradient(90deg, $lamp_hi, $lamp); color: $on_lamp; font-weight: 700; border-radius: 0 12px 0 12px;",
        "rule": "background: $stitch; min-height: 1px;",
        "card": "background: $card; color: $fg; border: 4px solid $card; border-radius: 0 20px 0 20px; box-shadow: inset 0 0 0 1px $stitch;",
        "tab_on": "background: linear-gradient(90deg, $lamp_hi, $lamp); color: $on_lamp; font-weight: 700; border-radius: 0 12px 0 12px;",
        "thing_hover": "background: $warmth; border-radius: 0 20px 0 20px;",
        "thing_on": "background: $pick; color: $lit_pick; border-radius: 0 20px 0 20px;",
        "mark": "background: $card; border: 1px solid $lamp; box-shadow: none;",
        "mark_on": "background: $lamp; color: $on_lamp; border: 1px solid $lamp; box-shadow: 0 0 10px $haze;",
        "switch": "background: $card; box-shadow: inset 0 0 0 1px $stitch;",
        "switch_on": "background: linear-gradient(90deg, $lamp_lo, $lamp);",
        "knob": "background: $lamp_hi; box-shadow: 0 0 8px $haze; outline: none;",
        "trough": "background: $card; box-shadow: inset 0 0 0 1px $stitch; border-radius: 99px;",
        "fill": "background: linear-gradient(90deg, $lamp_lo, $lamp_hi); border-radius: 99px;",
        "tip": "background: $card; color: $lit; border: 1px solid $lamp; border-radius: 0 10px 0 10px; box-shadow: none;",
        "toast": "background: linear-gradient(90deg, $lamp_hi, $lamp); color: $on_lamp; border: none; border-radius: 0 16px 0 16px; box-shadow: 0 0 24px $haze; font-weight: 700;",
        "control": "color: transparent; border: none; border-radius: 50%; box-shadow: none; background: radial-gradient(circle at 45% 42%, $lamp_hi, $lamp 70%);",
        "control_hover": "color: $on_lamp;",
        "max": "background: linear-gradient(90deg, $surface 50%, $lamp 50%);",
        "min": "background: radial-gradient(circle at 30% 50%, $card 52%, $lamp 56%);",
        "bar": "background: $card; color: $fg; border: 4px solid $card; border-radius: 0 20px 0 20px; box-shadow: inset 0 0 0 1px $stitch;",
    }
    more4 = f"""{arrow("$card", "1px solid $lamp")}
.sidebar-pane .title {{ color: $lit; }}
{ICON}:not(:hover):not(:checked):not(:active) {{ background: none; box-shadow: none; }}
toast button.text-button.text-button.text-button.text-button.text-button {{ background: $card; color: $lit; box-shadow: none; }}
{controls(20)}
gridview > child picture {{ transition: filter 250ms; }}
gridview > child:hover picture {{ filter: drop-shadow(0 0 12px $haze); }}"""

    def tones(self, t: Tones, c: dict[str, str], dark: bool) -> None:
        on = C.best_fg(c["accent"], "#ffffff", C.mix(c["bg"], "#000000", 0.2) if dark else "#000000")
        bright = C.mix(c["accent"], "#ffffff", 0.62) if on != "#ffffff" else C.mix(c["accent"], "#000000", 0.2)  # where words are light, light means dark
        t.update(card=c["bg_alt"], lamp=c["accent"], lamp_hi=bright, lamp_lo=C.mix(c["accent"], c["red"], 0.45), on_lamp=on,
                 lit=C.ensure_contrast(bright, c["bg_alt"], 4.5), lit_pick=C.ensure_contrast(bright, c["pick"], 4.5), haze=C.rgba(C.mix(c["accent"], "#ffffff", 0.25), 0.42),
                 stitch=C.rgba(c["accent"], 0.55), warmth=C.rgba(c["accent"], 0.14))

    def pictures(self, t: Tones) -> dict[str, str]:
        return {"frame": art.lace(t["card"]), "frieze": art.frieze(t["card"])}

    def gtk3(self, p: Parts, t: Tones) -> None:
        p["header"] += f" background: {t['card']}; padding-bottom: 0; border-bottom: 3px solid {t['lamp']};"

    def faces(self, t: Tones, disc: Callable[..., str]) -> tuple[dict[str, str], str]:
        """New moon, half moon, full moon."""
        card = t["card"]
        return {"": disc(t["lamp"]), ".maximize": disc(t["lamp"], over=f"linear-gradient(90deg, {card} 50%, alpha({card}, 0) 50%), "),
                ".minimize": disc(t["lamp"], over=f"radial-gradient(circle closest-side at 34% 50%, {card} 118%, alpha({card}, 0) 126%), "),
                ":hover": disc(t["lamp_hi"]) + f" color: {t['on_lamp']};"}, f"alpha({t['on_lamp']}, 0)"

    def frame3(self, t: Tones) -> tuple[str, int]:
        return f"0 0 0 5px {t['card']}, 0 0 0 6px alpha({t['lamp']}, 0.8), 0 0 40px 4px {t['haze']}", 0

    def prompt(self, nerd: bool) -> Prompt:
        return Prompt([Bit("❦ {dir}", "accent", bold=True)], [Bit(" on ", "muted"), Bit("{branch}", "accent2")],
                      [Bit("☽", "accent")], [Bit("●", "red")], [Bit("lamp out, {code}", "red")])

    def bar(self, c: dict[str, str], t: Tones, dark: bool, on: Callable[[str], str]) -> Bar:
        """Lanterns on a string."""
        back, lamp, ember = c["bg_alt"], c["accent"], C.mix(c["accent"], c["red"], 0.6)
        string = C.mix(lamp, back, 0.45)
        return Bar(back, C.ensure_contrast(c["muted"], back, 4.5), "round", [Cell("☾ {session}", on(ember), ember, True), Cell(" ·•· ", string)],
                   [Cell("❧ {dir}", C.ensure_contrast(c["accent2"], back, 4.5)), Cell(" ·•· ", string), Cell("{clock}", on(ember), ember, True)],
                   [Cell(" {n} {name} ", C.ensure_contrast(c["muted"], back, 4.5))], [Cell("{n} {name}", t["on_lamp"], lamp, True)],
                   Cell("✦", on(c["yellow"]), c["yellow"], True), "", True)

    ask, rofi_size = "whose shadow is it?", 26
    rofi_head = "text-color: $accent; horizontal-align: 0.5;"
    rofi_field = "border: 0 0 2px dash 0; border-color: $accent; background-color: $paper;"

    def rofi_title(self) -> str:
        return "Shadow Theatre"

    def lock(self, k: Lock) -> list[str]:
        """The lamp, and the hour cut out of card in front of it."""
        t, c = k.t, k.c
        return [k.shape(470, 470, 0, 60, k.rgb(t["lamp_hi"], 0.95), k.rgb(c["accent"]), 235, thick=16), k.label("$TIME", 104, k.rgb(t["card"]), 0, 90, font=k.title),
                k.label(k.day, 20, k.rgb(t["card"]), 0, 0, font=k.ui), k.field(0, -250, 320, 54, rounding=2, outer=k.rgb(c["accent"]), inner=k.rgb(t["card"], 0.96), font=k.ui)]

    def xfwm(self, b, name: str, over: bool, down: bool) -> None:
        """The phases of a moon: full, half, new."""
        cr, x, y, r = b.cr, b.x, b.y, b.r
        if name not in self.known:
            b.sign("lamp", 1.6)
            return
        b.disc("lamp_hi" if over else "lamp")
        if name.startswith("maximize"):
            b.use("surface")
            cr.arc(x, y, r, math.pi / 2, 1.5 * math.pi)
            cr.fill()
        elif name == "hide":
            b.use("card")
            cr.arc(x - r * 0.34, y, r * 0.88, 0, math.tau)
            cr.save()
            cr.clip()
            b.disc("card")
            cr.restore()
        if over or down:
            b.sign("on_lamp" if name == "close" else "accent2", 2)

    def folder(self, what: str) -> str:
        leaf = (f'<path d="M24 5h34l15 15v59H24Z" fill="{CARD}" stroke="#5a4038" stroke-width="1.5"/><path d="M58 5v15h15Z" fill="#5a4038"/>')
        if what == "text":
            return leaf + ('<path d="M31 30h34v2.500H31ZM31 38h30v2.500H31ZM31 46h34v2.500H31ZM31 54h22v2.500H31Z" fill="#ffb347"/><path d="M38 13q5 5 0 10-5-5 0-10ZM46 18q-5 5-8 5 0-5 8-5ZM30 18q5 5 8 5 0-5-8-5Z" '
                           'fill="#ff7d5e"/><path d="M48 62q9-1 14 6-9 1-14-6ZM48 74q9 1 14-6-9-1-14 6Z" fill="#6cc9b5"/>')
        if what in ("audio", "video", "archive", "program"):
            sign = ON_PAPER[what]
            col = {"audio": "#ff9a6b", "video": "#ffcb6b", "archive": "#6cc9b5", "program": "#8fb4f2"}[what]
            return leaf + (f'<g transform="translate(0 {2 if what == "archive" else -4})"><path d="{sign}" fill="{col if what == "video" else "none"}" stroke="{col}" stroke-width="4" stroke-linecap="round" '
                           f'stroke-linejoin="round"/>{notes(col) if what == "audio" else ""}</g>')
        if what == "image":
            return ('<defs><radialGradient id="i" cx=".65" cy=".35" r=".8"><stop offset="0" stop-color="#fff3c9"/><stop offset=".45" stop-color="#ffb347"/><stop offset="1" stop-color="#8d3350"/></radialGradient>'
                    f'</defs><path d="M8 12h80v60H8Z" fill="{CARD}" stroke="#5a4038" stroke-width="1.5"/><path d="M15 19h66v46H15Z" fill="url(#i)"/><circle cx="60" cy="33" r="6" fill="#fffbe9"/>'
                    f'<path d="M15 65V54q16-8 30-2t36-3v16ZM30 52V38l-5-6 5 3 1-8 2 8 6-4-6 7v14Z" fill="{FIG}"/>')
        a, b, d, fig = SLIDE[what]
        teeth = "".join(f'<circle cx="{48 + math.cos(i / 24 * math.tau) * 36.5:.1f}" cy="{42 + math.sin(i / 24 * math.tau) * 36.5:.1f}" r="1.5"/>' for i in range(24))
        return (f'<defs><radialGradient id="h" cx=".5" cy=".42" r=".6"><stop offset="0" stop-color="{a}"/><stop offset=".5" stop-color="{b}"/><stop offset="1" stop-color="{d}"/></radialGradient></defs>'
                f'<circle cx="48" cy="42" r="41" fill="{CARD}"/><g fill="{b}">{teeth}</g><circle cx="48" cy="42" r="32.5" fill="url(#h)"/>{fig}')

    def app(self, cr: cairo.Context, s: cairo.ImageSurface, t: Callable[[str], str], seed: int) -> None:
        """A round of parchment before a lamp; the logo is cut from card, and its light parts are holes."""
        card, lamp, hot, ember = t("#0a0608"), t("#ffb347"), t("#fff1c4"), t("#b04a3a")
        c = S / 2
        for i in range(28):  # a rim of lace
            a = i / 28 * math.tau
            cr.arc(c + math.cos(a) * 83, c + math.sin(a) * 83, 10.5, 0, math.tau)
            use(cr, card)
            cr.fill()
        for i in range(28):
            a = i / 28 * math.tau
            cr.arc(c + math.cos(a) * 85.5, c + math.sin(a) * 85.5, 2.6, 0, math.tau)
            use(cr, lamp)
            cr.fill()
        cr.arc(c, c, 79, 0, math.tau)
        use(cr, card)
        cr.fill()
        off = ((seed % 5) - 2) * 9
        g = cairo.RadialGradient(c + off, c - 14, 6, c, c, 74)
        for at, col in ((0, hot), (0.4, lamp), (0.8, C.mix(lamp, ember, 0.6)), (1, ember)):
            g.add_color_stop_rgb(at, *C.to_rgbf(col))
        cr.arc(c, c, 73, 0, math.tau)
        cr.set_source(g)
        cr.fill()
        size, w = round(S * (0.52 if is_tile(s) else 0.6)), s.get_width()
        k = size / w
        art = ramp(s, 0.2, [(0, card), (0.42, card), (0.55, ember), (0.74, lamp), (1, hot)])
        cr.save()
        cr.translate((S - size) / 2, (S - size) / 2)
        cr.scale(k, k)
        use(cr, card, 0.22)
        cr.mask_surface(s, 7 / k, 8 / k)  # its shadow on the parchment
        spread(cr, s, 0, 0, 5 / k, card)
        put(cr, art, 0, 0)
        cr.restore()

    def plate(self, t: Tones, fill: str, bar: bool) -> str:
        r = 15 if bar else 26
        lamp, i = t["lamp"], 4 if bar else 6
        body = f'<path d="{box(0, 0, N, N, (0, r, 0, r))}" fill="{fill}"/><path d="{box(i, i, N - i, N - i, (0, r - i, 0, r - i))}" fill="none" stroke="{lamp}" stroke-opacity=".8" stroke-width="1"/>'
        if bar:
            return body + "".join(f'<circle cx="{x}" cy="{y}" r="1.5" fill="{t["lamp_hi"]}"/>' for x, y in ((10, 10), (N - 10, N - 10)))
        leaf = "M0 0C1-6 6-9 14-10C13-2 9 1 0 0Z"  # cut out, so the lamp shows
        corner = "".join(f'<path d="{leaf}" transform="rotate({a})" fill="{t["lamp_hi"] if a == 90 else lamp}"/>' for a in (45 + 0, 90, 135))
        holes = '<circle r="1.7" fill="{0}"/>'.format(t["lamp_hi"])
        return body + f'<g transform="translate(12 12) scale(.9)">{corner}{holes}</g><g transform="translate({N - 12} {N - 12}) rotate(180) scale(.9)">{corner}{holes}</g>'
