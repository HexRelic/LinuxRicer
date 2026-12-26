"""New Year's Eve: a gilt-edged invitation, and a fuse that burns along every window."""

from __future__ import annotations

import math
from typing import Callable

import cairo

from ....core import color as C
from .. import art
from ..look import Bar, Bit, Cell, Cut, Hand, Key, Letters, Lock, Look, Parts, Prompt, Tones
from ..shapes import N, spark, stepped
from ..signs import ON_PAPER, SIGN, notes
from ..stamp import S, is_tile, own_colour, put, spread, use
from ..widgets import ICON, WC, arrow, controls


GOLD = "#ffd45e"
STAR = {"folder": "#fff6df", "documents": "#dfe6ef", "download": "#ffd45e", "music": "#ff5f8f", "pictures": "#d58bff", "videos": "#52e08a", "projects": "#ff6470", "public": "#5fe0e6",
        "templates": "#97eef2", "desktop": "#6aa8ff", "home": "#ff8d96", "remote": "#8bf0b0"}
def _shell(d: str, col: str, y: float = 0, k: float = 1.0, gap: float = 4.4) -> str:
    return (f'<g transform="translate({48 - 48 * k:.1f} {y + 54 - 54 * k:.1f}) scale({k})" fill="none" stroke-linecap="round"><path d="{d}" stroke="{col}" stroke-opacity=".45" stroke-width="7" stroke-dasharray="0 {gap}"/>'
            f'<path d="{d}" stroke="{col}" stroke-width="3.6" stroke-dasharray="0 {gap}"/><path d="{d}" stroke="#ffffff" stroke-width="1.5" stroke-dasharray="0 {gap}"/></g>')


def _rays(x: float, y: float, r0: float, r1: float, col: str, n: int = 16) -> str:
    d = "".join(f"M{x + math.cos(a) * r0:.1f} {y + math.sin(a) * r0 * .8:.1f}L{x + math.cos(a) * r1:.1f} {y + math.sin(a) * r1 * .8:.1f}" for a in (i / n * math.tau + .1 for i in range(n)))
    return f'<path d="{d}" stroke="{col}" stroke-opacity=".6" stroke-width="1.3" stroke-linecap="round"/>'


_RINGS = "M48 45a9 9 0 1 0 .1 0M48 38a16 16 0 1 0 .1 0"
_NOTE = "M42 64V44l17-4v19M42 64a4 3.500 0 1 1-1-3M59 59a4 3.500 0 1 1-1-3"


class Fireworks(Look):
    """Gold on night blue; the colours of the shells are those the salts burn in."""

    id, name = "fireworks", "Fireworks (a burning fuse)"
    home, late = "New Year", "New Year's Day"
    tabs, motion = "separator", "bouncy"
    title_size, disc = 1.15, 28
    key = Key("burst", "hex", weight=1.1)  # a shell that opens; sparklers
    hand = Hand("sparks", 1.05, dot="star", tip="arrow")
    letters = Letters("✦─✦│✦─✦│", "✕✧-", "!✺✦·×", "✦", "·", "┃│", "\U000f0e30")
    shape = {"line": "gold", "wide": 1, "big": "2px", "small": "2px", "hot": "gold", "on_hot": "on_gold", "paper": "bg_alt", "bar": "bg_alt", "thin": 1}
    cuts = (Cut((26, 26, 26, 26), (17, 17, 17, 17)), Cut((14, 14, 14, 14), (0, 0, 0, 0)))

    parts = {
        "window": "border: 9px solid $gold; border-image: $frame 32 / 16px stretch; background-clip: padding-box; border-radius: 0; box-shadow: none;",
        "header": "background: $sparkler 78% 100% / 24px 24px no-repeat, linear-gradient($ember) 100% 100% / 21% 24px no-repeat, $cord 0 100% / 8px 24px repeat-x, $bg_alt; "
                  "color: $fg; border: none; box-shadow: none; padding-bottom: 12px;",
        "side": "background: $bg_alt; color: $fg; border-right: 1px solid $thread;",
        "side_header": "background: none; color: $gold;",
        "row_hover": "background: $dust; border-radius: 2px;",
        "row_on": "background: linear-gradient(90deg, $gold, $gold_hi); color: $on_gold; font-weight: 700; border-radius: 2px;",
        "button": "background: $surface; color: $fg; border: 1px solid $thread; border-radius: 2px; box-shadow: none;",
        "button_hover": "background: $dust; border-color: $gold; color: $gold;",
        "button_down": "background: $gold; color: $on_gold;",
        "main": "background: $gold; color: $on_gold; font-weight: 700; box-shadow: none;",
        "danger": "background: $red; color: $red_fg; border-color: $red;",
        "entry": "background: $night; color: $fg; border: 1px solid $thread; border-radius: 2px; box-shadow: none; outline: none;",
        "entry_focus": "border-color: $gold; box-shadow: 0 0 0 1px $gold;",
        "menu": "background: $bg_alt; color: $fg; border: 1px solid $gold; border-radius: 2px; outline: 1px solid $thread; outline-offset: -5px; box-shadow: 0 8px 22px $night; padding: 9px;",
        "item": "border-radius: 1px;",
        "item_hover": "background: $gold; color: $on_gold; font-weight: 700; border-radius: 1px;",
        "rule": "background: $thread; min-height: 1px;",
        "card": "background: $surface; color: $fg; border: 1px solid $gold; border-radius: 2px; outline: 1px solid $thread; outline-offset: -5px; box-shadow: none;",
        "tab_on": "background: $dust; color: $gold; font-weight: 700; box-shadow: inset 0 -2px 0 $spark; border-radius: 2px 2px 0 0;",
        "thing_hover": "background: $dust; border-radius: 2px;",
        "thing_on": "background: $pick; color: $lit_pick; box-shadow: inset 0 0 0 1px $gold; border-radius: 2px;",
        "mark": "background: $night; border: 1px solid $gold; box-shadow: none;",
        "mark_on": "background: $spark; color: $accent2_fg; border: 1px solid $gold; box-shadow: none;",
        "switch": "background: $night; box-shadow: inset 0 0 0 1px $thread;",
        "switch_on": "background: linear-gradient(90deg, $magenta, $spark 45%, $gold);",
        "knob": "background: $core; box-shadow: none; outline: none;",
        "trough": "background: $night; box-shadow: inset 0 0 0 1px $thread; border-radius: 1px;",
        "fill": "background: linear-gradient(90deg, $gold_lo, $gold 70%, $core); border-radius: 1px;",
        "tip": "background: $gold; color: $on_gold; border: none; border-radius: 1px; box-shadow: none; font-weight: 700;",
        "toast": "background: $bg_alt; color: $fg; border: 1px solid $gold; border-radius: 2px; outline: 1px solid $thread; outline-offset: -5px; box-shadow: none;",
        "control": "color: transparent; border: none; border-radius: 50%; box-shadow: none; background: $bang_min 50% 50% / 26px 26px no-repeat;",
        "control_hover": "color: $core;",
        "close": "background: $bang_close 50% 50% / 26px 26px no-repeat;", "max": "background: $bang_max 50% 50% / 26px 26px no-repeat;",
        "bar": "background: $bg_alt; color: $fg; border: 1px solid $gold; border-radius: 2px; outline: 1px solid $thread; outline-offset: -5px; box-shadow: none;",
    }
    more4 = f"""{arrow("$bg_alt", "1px solid $gold")}
.sidebar-pane .title {{ color: $gold; }}
{ICON}:not(:hover):not(:checked):not(:active) {{ background: none; border-color: transparent; }}
{controls(26)}
@keyframes lr-bang {{ from {{ transform: scale(0.3); }} 60% {{ transform: scale(1.25); }} }}
{WC}:hover > image {{ animation: lr-bang 0.35s ease-out; }}"""

    def tones(self, t: Tones, c: dict[str, str], dark: bool) -> None:
        gold = c["accent"]
        on = C.best_fg(gold, "#ffffff", C.mix(c["bg"], "#000000", 0.25) if dark else "#000000")
        bright = C.mix(gold, "#ffffff", 0.45) if on != "#ffffff" else C.mix(gold, "#000000", 0.2)
        if not dark:
            t["night"] = c["surface"]  # by day a field is white paper
        t.update(gold=gold, gold_hi=bright, gold_lo=C.mix(gold, c["bg"], 0.45), spark=c["accent2"], on_gold=on, lit_pick=C.ensure_contrast(bright, c["pick"], 4.5),
                 thread=C.rgba(gold, 0.55), dust=C.rgba(gold, 0.13), ember=f"{c['bg_alt']} 47%, {C.mix(c['bg_alt'], c['muted'], 0.45)} 47%, {C.mix(c['bg_alt'], c['muted'], 0.45)} 52%, {c['bg_alt']} 52%", core="#ffffff" if dark else C.mix(gold, "#000000", 0.2))

    def pictures(self, t: Tones) -> dict[str, str]:
        return {"frame": art.invitation(t["gold"], t["bg"]), "sparkler": art.burst(t["gold"], t["core"], 24, 14), "cord": art.cord(t["gold"], t["gold_lo"]),
                "bang_close": art.burst(t["red"], t["core"]), "bang_max": art.burst(t["green"], t["core"]), "bang_min": art.burst(t["gold"], t["core"])}

    def gtk3(self, p: Parts, t: Tones) -> None:
        p["header"] += f" background: {t['bg_alt']}; border-bottom: 2px solid {t['gold']};"

    def faces(self, t: Tones, disc: Callable[..., str]) -> tuple[dict[str, str], str]:
        def bang(col: str) -> str:
            return f"background-image: radial-gradient(circle closest-side, {t['core']} 20%, {t[col]} 28%, {t[col]} 52%, alpha({t[col]}, 0) 100%);"
        return {"": bang("gold"), ".close": bang("red"), ".maximize": bang("green"), ":hover": f"color: {t['on_gold']};"}, f"alpha({t['on_gold']}, 0)"

    def frame3(self, t: Tones) -> tuple[str, int]:
        return f"0 0 0 2px {t['gold']}, 0 0 0 6px {t['bg']}, 0 0 0 7px alpha({t['gold']}, 0.55)", 0

    def prompt(self, nerd: bool) -> Prompt:
        return Prompt([Bit("✦ ", "accent2"), Bit("{dir}", "accent", bold=True)], [Bit(" "), Bit("{branch}", "green")],
                      [Bit("┈┈┈", "accent"), Bit("✺", "accent2", bold=True)], [Bit("┈┈", "muted"), Bit("·", "red", bold=True)], [Bit("fizzled, {code}", "red")])

    def bar(self, c: dict[str, str], t: Tones, dark: bool, on: Callable[[str], str]) -> Bar:
        """The fuse of the year: a piece for each month that is left, and the days until midnight."""
        back, gold = c["bg_alt"], c["accent"]
        return Bar(back, C.ensure_contrast(c["muted"], back, 4.5), "point", [Cell(" ✦ {session} ", t["on_gold"], gold, True), Cell(" ", gold)],
                   [Cell("{left} days to {year} ", C.ensure_contrast(c["muted"], back, 4.5)), Cell("{fuse}", gold), Cell("✺ ", c["accent2"], "", True), Cell(" {clock} ", t["on_gold"], gold, True)],
                   [Cell(" {n} {name} ", C.ensure_contrast(c["muted"], back, 4.5))], [Cell(" {n} {name} ", on(c["accent2"]), c["accent2"], True)],
                   Cell(" ✺ ", on(c["accent2"]), c["accent2"], True))

    ask, rofi_size = "make a wish…", 18
    rofi_head = "text-color: $accent2; horizontal-align: 0.5;"
    rofi_field = "border: 1px; border-color: $dim; background-color: $night;"
    rofi_on = "border: 0 0 0 4px; border-color: $accent2;"

    def rofi_title(self) -> str:
        return "10  9  8  7  6"

    def lock(self, k: Lock) -> list[str]:
        t, c, gold = k.t, k.c, k.rgb(k.c["accent"])
        return [k.shape(640, 330, 0, 30, k.rgb(c["bg_alt"], 0.88), gold, 0, thick=2), k.shape(620, 310, 0, 30, k.rgb(c["bg_alt"], 0.0), k.rgb(c["accent"], 0.5), 0, thick=1),
                k.label("$TIME", 116, gold, 0, 90, font=k.title),
                k.label('cmd[update:1000] date -u -d "@$((86400 - $(date +%-H) * 3600 - $(date +%-M) * 60 - $(date +%-S)))" +"%H:%M:%S to midnight"', 18, k.rgb(c["accent2"]), 0, -6, font=k.mono),
                k.field(0, -74, 380, 52, rounding=2, outer=f"rgba({C.bare(c['accent'])}ff) rgba({C.bare(c['accent2'])}ff) 45deg", inner=k.rgb(t["night"], 0.95), font=k.ui)]

    def xfwm(self, b, name: str, over: bool, down: bool) -> None:
        """Each one goes off."""
        cr, x, y, r = b.cr, b.x, b.y, b.r
        col = {"close": "red", "hide": "gold"}.get(name, "green")
        if name not in self.known:
            b.sign("gold", 1.6)
            return
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        reach = r * (1.25 if over or down else 1.0)
        for i in range(12):
            a, far = i / 12 * math.tau + 0.13, reach * (1 if i % 2 else 0.68)
            b.use(col)
            cr.set_line_width(1.2)
            cr.move_to(x + math.cos(a) * r * 0.3, y + math.sin(a) * r * 0.3)
            cr.line_to(x + math.cos(a) * far, y + math.sin(a) * far)
            cr.stroke()
        b.disc("core", r * 0.24)
        if over or down:
            b.sign("core", 1.8)

    def folder(self, what: str) -> str:
        defs = ('<defs><linearGradient id="n" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1b3f6e"/><stop offset="1" stop-color="#081a2e"/></linearGradient>{0}</defs>')
        page = (f'<path d="M24 5h36l15 15v59H24Z" fill="#fff6df" stroke="{GOLD}" stroke-width="2"/><path d="M60 5v15h15Z" fill="{GOLD}"/><path d="M28 9h28M71 24v51H28V9" fill="none" stroke="#c79a2e" stroke-width="1"/>')
        if what == "text":
            return page + ('<path d="M34 35h30M34 43h30M34 51h24M34 59h28" stroke="#2c5077" stroke-width="2.4" stroke-linecap="round"/><path d="M34 24h16" stroke="#ff5f8f" stroke-width="4" stroke-linecap="round"/>')
        if what in ("audio", "video", "archive", "program"):
            sign = ON_PAPER[what]
            return page + (f'<g transform="translate(0 {2 if what == "archive" else -4})"><path d="{sign}" fill="{"#ff5f8f" if what == "video" else "none"}" stroke="#ff5f8f" stroke-width="4" stroke-linecap="round" '
                           f'stroke-linejoin="round"/>{notes("#ff5f8f") if what == "audio" else ""}</g>')
        if what == "image":
            return (defs.format("") + f'<path d="M8 12h80v60H8Z" fill="#fff6df" stroke="{GOLD}" stroke-width="2"/><path d="M14 18h68v48H14Z" fill="url(#n)"/>' + _rays(40, 38, 4, 17, GOLD, 18)
                    + '<circle cx="40" cy="38" r="3" fill="#ffffff"/>' + _rays(66, 32, 2, 9, "#ff5f8f", 12) + '<path d="M14 66V58h10v-5h6v5h12v-9h6v9h10v-4h8v4h16v8Z" fill="#051120"/>')
        if what.startswith("trash"):
            full = ("".join(f'<path d="M{x} 30L{x2} 9" stroke="#9fb4d0" stroke-width="2.4"/><circle cx="{x2}" cy="9" r="3" fill="{c}"/>' for x, x2, c in ((36, 28, "#ff6470"), (46, 44, "#ffd45e"), (58, 68, "#ff5f8f")))
                    + _rays(44, 9, 4, 9, GOLD, 10) if what.endswith("full") else "")
            return (defs.format("") + f'{full}<path d="M20 28h56l-7 50H27Z" fill="url(#n)" stroke="{GOLD}" stroke-width="2.4"/><path d="M26 35h44l-5 37H31Z" fill="none" stroke="{GOLD}" stroke-opacity=".5" stroke-width="1"/>'
                    + _rays(48, 54, 4, 15, "#8fa9c4", 12) + f'<path d="M15 21h66v7H15Z" fill="{GOLD}"/>')
        col = STAR[what]
        front = "M7 34h5v-5h72v5h5v40h-5v5H12v-5H7Z"
        glow = f'<radialGradient id="w" cx=".5" cy=".5" r=".6"><stop offset="0" stop-color="{col}" stop-opacity=".45"/><stop offset="1" stop-color="{col}" stop-opacity="0"/></radialGradient>'
        sign = {"folder": _RINGS, "music": _NOTE, "home": "M48 68C30 56 32 40 41 40q5 0 7 6 2-6 7-6c9 0 11 16-7 28Z",
                "pictures": "M48 38l4.500 10.500 11 1-8.500 7.300 2.600 11L48 62l-9.600 5.800 2.600-11-8.500-7.300 11-1Z", "public": "M39 54a7 7 0 1 0 .1 0M57 40a7 7 0 1 0 .1 0"}.get(what, SIGN[what])
        return (defs.format(glow) + f'<path d="M10 40V14h5v-4h22l7 8h41v5h4v17Z" fill="#c79a2e"/><path d="M14 40V17h4v-3h17l7 8h39v18Z" fill="#fff6df"/><path d="{front}" fill="url(#n)" stroke="{GOLD}" stroke-width="2.4"/>'
                f'<path d="{front}" fill="url(#w)"/><path d="M12 38h4v-5h64v5h4v32h-4v5H16v-5h-4Z" fill="none" stroke="{GOLD}" stroke-opacity=".5" stroke-width="1"/>'
                + _rays(48, 54, 23, 31, col) + _shell(sign, col, k=0.94))

    def app(self, cr: cairo.Context, s: cairo.ImageSurface, t: Callable[[str], str], seed: int) -> None:
        """A gilt-edged card; behind the logo a shell opens in the logo's own colour."""
        night, deep, gold, white = t("#0d1a33"), t("#060d1c"), t("#ffd45e"), "#ffffff"
        m, side = 9, S - 18
        cut = 13

        def card(d: float) -> None:
            a, b, q = m + d, m + side - d, cut
            for i, p in enumerate(((a + q, a), (b - q, a), (b - q, a + q), (b, a + q), (b, b - q), (b - q, b - q), (b - q, b), (a + q, b), (a + q, b - q), (a, b - q), (a, a + q),
                                   (a + q, a + q))):
                (cr.line_to if i else cr.move_to)(*p)
            cr.close_path()
        card(0)
        g = cairo.LinearGradient(0, 0, 0, S)
        g.add_color_stop_rgb(0, *C.to_rgbf(deep))
        g.add_color_stop_rgb(1, *C.to_rgbf(C.mix(night, "#3a3f7c", 0.35)))
        cr.set_source(g)
        cr.fill_preserve()
        use(cr, gold)
        cr.set_line_width(5)
        cr.stroke()
        card(8)
        cr.set_line_width(1.6)
        use(cr, gold, 0.6)
        cr.stroke()
        own = C.ensure_contrast(own_colour(s, gold), deep, 4.5)
        c = S / 2
        cr.save()
        card(9)
        cr.clip()
        glow = cairo.RadialGradient(c, c, 10, c, c, S * 0.5)
        glow.add_color_stop_rgba(0, *C.to_rgbf(own), 0.55)
        glow.add_color_stop_rgba(1, *C.to_rgbf(own), 0)
        cr.set_source(glow)
        cr.paint()
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        for ring, n, a0, a1, wide in ((0, 22, 40, 76, 3.4), (1, 22, 52, 64, 2.4)):
            for i in range(n):
                a = (i + ring * 0.5) / n * math.tau + seed % 10 / 10
                x, y = math.cos(a), math.sin(a)
                streak = cairo.LinearGradient(c + x * a0, c + y * a0, c + x * a1, c + y * a1)
                streak.add_color_stop_rgba(0, *C.to_rgbf(own), 0)
                streak.add_color_stop_rgba(1, *C.to_rgbf(own if not ring else gold), 1)
                cr.set_source(streak)
                cr.set_line_width(wide)
                cr.move_to(c + x * a0, c + y * a0)
                cr.line_to(c + x * a1, c + y * a1)
                cr.stroke()
                cr.arc(c + x * a1, c + y * a1, wide * 0.8, 0, math.tau)
                use(cr, white)
                cr.fill()
        cr.restore()
        size, w = round(S * (0.5 if is_tile(s) else 0.56)), s.get_width()
        k = size / w
        cr.save()
        cr.translate((S - size) / 2, (S - size) / 2)
        cr.scale(k, k)
        spread(cr, s, 0, 0, 5.5 / k, deep)
        spread(cr, s, 0, 0, 2.4 / k, gold)
        put(cr, s, 0, 0)
        cr.restore()

    def plate(self, t: Tones, fill: str, bar: bool) -> str:
        gold, s = t["gold"], 6 if bar else 9
        out = f'<path d="{stepped(1, s)}" fill="{fill}" stroke="{gold}" stroke-width="{1.6 if bar else 2}"/>'
        out += f'<path d="{stepped(4.5 if bar else 7, s)}" fill="none" stroke="{gold}" stroke-opacity=".55" stroke-width="1"/>'
        if not bar:
            for x, y in ((5, 5), (N - 5, 5), (N - 5, N - 5), (5, N - 5)):
                out += spark(x, y, 5, gold, t["core"])
        return out
