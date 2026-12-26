"""Netrunner: the inside of a cyberdeck. Cut corners, tick marks, hazard tape, and pictures that never quite hold still."""

from __future__ import annotations

from typing import Callable

import cairo

from ....core import color as C
from ....core.scenes.ink import dice
from .. import art
from ..look import Bar, Bit, Cell, Cut, Hand, Key, Letters, Lock, Look, Nine, Parts, Prompt, Strip, Tones
from ..shapes import N
from ..signs import FILES, ON_PAPER, SIGN, SOLID, notes
from ..stamp import S, is_tile, put, spread, surface, use
from ..widgets import controls

RED, CYAN, YELLOW, BLUE, VIOLET, GREEN, WHITE = "#ff4056", "#68e4ed", "#ffe15a", "#55a9ff", "#c28cff", "#5ddaa4", "#eaf2f4"
VOID, PLATE, STEEL, GREY = "#090b10", "#171d29", "#2c3747", "#46535a"
LED = {"folder": RED, "documents": CYAN, "download": GREEN, "music": VIOLET, "pictures": YELLOW, "videos": RED, "projects": YELLOW, "public": BLUE, "templates": CYAN, "desktop": BLUE,
       "home": RED, "remote": GREEN}
RUNNER = "M34 44q14-12 28 0M34 44v9q0 6 6 8l3 7h10l3-7q6-2 6-8v-9M39 51h6M51 51h6"  # a skull with the jack in


def _bars(x: float, y: float, h: float, seed: int, wide: float, col: str) -> str:
    """A bar code."""
    roll, out, at = dice(seed), "", 0.0
    while at < wide:
        w = 0.8 + round(roll() * 2) * 0.8
        out += f"M{x + at:.1f} {y}h{w:.1f}v{h}h-{w:.1f}Z"
        at += w + 0.9 + round(roll() * 1.4) * 0.8
    return f'<path d="{out}" fill="{col}"/>'


def _holo(d: str, solid: bool, col: str, wide: float = 4) -> str:
    """A sign made of light: its red and its blue are a little apart, and one slice of it slips."""
    style = 'stroke-linejoin="miter" stroke-linecap="square"'
    body = f'fill="{{0}}" stroke="{{0}}" stroke-width="1.500" {style}' if solid else f'fill="none" stroke="{{0}}" stroke-width="{wide}" {style}'
    return (f'<path d="{d}" transform="translate(-2.200 0)" {body.format(CYAN)} opacity=".6"/><path d="{d}" transform="translate(2.200 .6)" {body.format(RED)} opacity=".6"/>'
            f'<path d="{d}" {body.format(col)}/><path d="{d}" {body.format(WHITE).replace(f"""stroke-width="{wide}""" + chr(34), """stroke-width="1.200" """)} opacity="{0 if solid else .9}"/>')


class Netrunner(Look):
    """Data shards for folders, holograms for apps."""

    id, name = "netrunner", "Netrunner (cut corners and glitches)"
    home, late = "CyberNetrunner", "CyberNetrunner Day"
    tabs, motion = "separator", "glitch"
    title_size, disc, knob = 1.15, 22, 22
    key = Key("chamfer", trim="edge", line="hot", weight=1, face=-1)  # a cut plate; letters with a gap
    hand = Hand("stencil", 1.5, False, "hex", "censored", "double", "square")
    letters = Letters("╱▔╲▕╱▁╲▏", "✕▣_", "!▶✓▯×", "»", "▪", "█▏", "\U000f061a")
    shape = {"line": "hot", "wide": 1, "big": "0", "small": "0", "hot": "hot", "on_hot": "on_hot", "paper": "deck", "bar": "deck", "on": "cool", "on_on": "on_cool"}
    cuts = (Cut((30, 30, 30, 30), (18, 16, 18, 16)), Cut((14, 24, 14, 24), (0, 0, 0, 0)))
    parts: Parts = {
        "header": "background: $bg_alt; color: $fg; border: none; box-shadow: none;",
        "side": "background: linear-gradient(90deg, $deck 0, $deck 100%); color: $fg; border-right: 1px solid $trace;",
        "side_header": "background: none; border-color: transparent; color: $hotlit;",
        "row_hover": "background: alpha($cool, 0.1); border-radius: 0; box-shadow: inset 2px 0 0 $cool;",
        "row_on": "background: linear-gradient(315deg, $tape 9px, $hot 9.5px); color: $on_hot; font-weight: 700; border-radius: 0;",
        "button": "background: linear-gradient(315deg, $trace 7px, $plate 7.5px); color: $fg; border: none; border-radius: 0; box-shadow: inset 3px 0 0 $hot, inset 0 1px 0 $trace;",
        "button_hover": "background: linear-gradient(315deg, $cool 7px, $plate 7.5px); color: $coollit; box-shadow: inset 3px 0 0 $cool, inset 0 1px 0 $cool;",
        "button_down": "background: linear-gradient(315deg, $tape 7px, $cool 7.5px); color: $on_cool;",
        "main": "background: linear-gradient(315deg, $tape 9px, $hot 9.5px); color: $on_hot; font-weight: 700; box-shadow: none;",
        "danger": "background: linear-gradient(315deg, $tape 9px, $red 9.5px); color: $red_fg;",
        "entry": "background: $well; color: $fg; border: none; border-radius: 0; box-shadow: inset 0 0 0 1px $trace, inset 0 -2px 0 $cool; outline: none;",
        "entry_focus": "box-shadow: inset 0 0 0 1px $cool, inset 0 -3px 0 $cool;",
        "menu": "background: $deck; color: $fg; border: 1px solid $hot; border-radius: 0; box-shadow: 0 0 18px alpha($hot, 0.35); padding: 8px;",
        "item": "border-radius: 0;",
        "item_hover": "background: linear-gradient(315deg, $tape 7px, $cool 7.5px); color: $on_cool; font-weight: 700; border-radius: 0;",
        "rule": "background: linear-gradient(90deg, $hot 18%, $trace 18%); min-height: 1px;",
        "card": "background: $plate; color: $fg; border: 1px solid $trace; border-left: 3px solid $hot; border-radius: 0; box-shadow: none;",
        "tab_on": "background: alpha($hot, 0.16); color: $hotlit; font-weight: 700; box-shadow: inset 0 2px 0 $hot; border-radius: 0;",
        "thing_hover": "background: alpha($cool, 0.1); border-radius: 0; box-shadow: inset 0 0 0 1px alpha($cool, 0.5);",
        "thing_on": "background: linear-gradient(315deg, $cool 10px, $pick 10.5px); color: $fg; box-shadow: inset 0 0 0 1px $cool; border-radius: 0;",
        "mark": "background: $well; border: 1px solid $cool; border-radius: 0; box-shadow: none;",
        "mark_on": "background: $cool; color: $on_cool; border: 1px solid $cool; border-radius: 0; box-shadow: 0 0 8px alpha($cool, 0.6);",
        "switch": "background: $well; border-radius: 0; box-shadow: inset 0 0 0 1px $trace;",
        "switch_on": "background: alpha($cool, 0.35); box-shadow: inset 0 0 0 1px $cool;",
        "knob": "background: $hot; border-radius: 0; box-shadow: none; outline: none;",
        "trough": "background: $well; box-shadow: inset 0 0 0 1px $trace; border-radius: 0;",
        "fill": "background: repeating-linear-gradient(90deg, $hot, $hot 5px, alpha($hot, 0) 5px, alpha($hot, 0) 7px); border-radius: 0;",
        "tip": "background: $warn; color: $on_warn; border: none; border-radius: 0; box-shadow: none; font-weight: 700;",
        "toast": "background: $deck; color: $fg; border: 1px solid $warn; border-left: 6px solid $warn; border-radius: 0; box-shadow: 0 0 18px alpha($warn, 0.3);",
        "control": "border: none; border-radius: 0; box-shadow: none; background: none; color: transparent;",
        "bar": "background: $deck; color: $fg; border: 1px solid $hot; border-radius: 0; box-shadow: none;",
    }
    more4 = f"""popover > arrow {{ background: $deck; border: 1px solid $hot; }}
headerbar button.image-button, headerbar menubutton > button {{ padding: 2px; min-width: 26px; min-height: 26px; }}
.sidebar-pane .title {{ color: $hotlit; }}
gridview {{ background: repeating-linear-gradient(0deg, alpha($cool, 0.05), alpha($cool, 0.05) 1px, alpha($cool, 0) 1px, alpha($cool, 0) 4px), linear-gradient(to top left, alpha($hot, 0.13), alpha($hot, 0) 45%), $bg; }}
switch > slider {{ min-width: 18px; }}
{controls(22)}
@keyframes lr-glitch {{ 0% {{ transform: translate(-3px, 1px) skewX(-8deg); }} 30% {{ transform: translate(3px, -1px) skewX(6deg); }} 55% {{ transform: translate(-1px, 0) skewX(0); }} 75% {{ transform: translate(1px, 1px); }} }}
gridview > child:hover picture, gridview > child:hover image {{ animation: lr-glitch 0.26s steps(5); }}"""

    def tones(self, t: Tones, c: dict[str, str], dark: bool) -> None:
        hot, cool, warn = c["accent"], c["accent2"], c["yellow"]
        void = C.mix(c["bg"], "#000000", 0.5) if dark else c["fg"]
        t.update(hot=hot, on_hot=C.best_fg(hot, "#ffffff", void), cool=cool, on_cool=C.best_fg(cool, "#ffffff", void), warn=warn, on_warn=C.best_fg(warn, "#ffffff", void), void=void, deck=c["bg_alt"],
                 plate=c["surface"], trace=C.mix(c["border"], hot, 0.28), tape=C.mix(c["bg"], hot, 0.45), well=C.mix(c["bg"], "#000000", 0.35) if dark else "#ffffff",
                 hotlit=C.ensure_contrast(hot, c["bg_alt"], 4.5), coollit=C.ensure_contrast(cool, c["surface"], 4.5))

    # ------------------------------------------------------------- pictures
    def window(self, t: Tones) -> Nine:
        """One line around the deck; two corners are cut off, and the corners say where the picture has to be."""
        n, e = 128, 7
        surf, k = art.sheet(n, n)

        def deck(i: float, q: float) -> None:
            k.poly((i, i), (n - i - q, i), (n - i, i + q), (n - i, n - i), (i + q, n - i), (i, n - i - q))
        deck(0, 13.4)
        k.fill(t["bg_alt"])
        deck(1.2, 12.6)
        k.stroke(t["hot"], 1.7)
        deck(4.4, 9.6)
        k.stroke(t["hot"], 0.8, 0.4)
        for pts in (((1.6, 32), (1.6, 1.6), (32, 1.6)), ((n - 1.6, n - 32), (n - 1.6, n - 1.6), (n - 32, n - 1.6))):
            k.poly(*pts, close=False).stroke(t["cool"], 3.2)
        k.poly((n - 9.6, 0), (n, 0), (n, 9.6)).fill(t["hot"])
        k.poly((0, n - 9.6), (0, n), (9.6, n)).fill(t["hot"])
        for x in range(38, 58, 4):  # they stay where they are when the window grows
            k.box(x, 0, 1.6, 3.4).fill(t["hot"])
            k.box(n - x, n - 3.4, 1.6, 3.4).fill(t["hot"])
        art.hole(k, e, e, n - 2 * e, n - 2 * e)
        return Nine(art.png(surf), (64, 64, 64, 64), (32, 32, 32, 32))

    inset = (7, 7, 7, 7)

    def strip(self, t: Tones) -> Strip:
        """Hazard tape, a bar code, and the ticks of a ruler."""
        w, h = 320, 11
        surf, k = art.sheet(w, h)
        k.box(0, 0, w, h).fill(t["bg_alt"])
        k.box(0, h - 1.5, w, 1.5).fill(t["hot"])
        for i in range(9):
            x = 4 + i * 9
            k.poly((x, h - 1.5), (x + 4.5, h - 1.5), (x + 10, 2.5), (x + 5.5, 2.5)).fill(t["hot"])
        for x in range(96, w, 8):
            k.box(x, h - (6 if x % 40 == 16 else 3.5), 1, 5).fill(t["hot"] if x % 40 == 16 else t["muted"], 0.9 if x % 40 == 16 else 0.5)
        roll, x = dice(3), 232.0
        while x < 282:
            b = 0.7 + round(roll() * 2) * 0.7
            k.box(x, 2, b, 6).fill(t["cool"], 0.85)
            x += b + 0.9 + round(roll() * 2) * 0.6
        return Strip(art.png(surf), w, h)

    def control(self, t: Tones, name: str, over: bool = False) -> bytes:
        n = self.knob
        surf, k = art.sheet(n, n)
        col = {"close": t["hot"], "max": t["cool"], "min": t["warn"]}[name]
        a, b, q = 2.5, n - 2.5, 5.5

        def chip(i: float) -> None:
            k.poly((a + i, a + i), (b - q, a + i), (b - i, a + q), (b - i, b - i), (a + q, b - i), (a + i, b - q))
        if over:
            k.glow(n / 2, n / 2, n * 0.62, col, 0.8)
        chip(0)
        k.fill(col if over else t["well"], keep=True)
        k.stroke(col, 1.5)
        ink = {"close": t["on_hot"], "max": t["on_cool"], "min": t["on_warn"]}[name] if over else col
        m, r = n / 2, 3.3
        if name == "close":
            k.line(m - r, m - r, m + r, m + r).line(m - r, m + r, m + r, m - r).stroke(ink, 1.7)
        elif name == "max":
            k.box(m - r, m - r, 2 * r, 2 * r).stroke(ink, 1.6)
        else:
            k.line(m - r - 0.5, m + 2, m + r + 0.5, m + 2).stroke(ink, 1.9)
        return art.png(surf)

    def plate(self, t: Tones, fill: str, bar: bool) -> str:
        hot, cool = t["hot"], t["cool"]
        q = 11 if bar else 18

        def deck(i: float, z: float, more: str) -> str:
            return f'<path d="M{i} {i}H{N - i - z}L{N - i} {i + z}V{N - i}H{i + z}L{i} {N - i - z}Z" {more}/>'
        out = deck(0.75, q, f'fill="{fill}" stroke="{hot}" stroke-width="1.500"')
        if bar:
            return out + f'<path d="M{N - 8} 0L{N} 8V0Z" fill="{hot}"/><path d="M0 {N - 8}L8 {N}H0Z" fill="{hot}"/><path d="M0 9V0H17" fill="none" stroke="{cool}" stroke-width="3"/><path d="M{N} {N - 9}V{N}H{N - 17}" fill="none" stroke="{cool}" stroke-width="3"/>'
        ticks = "".join(f'<path d="M{x} 4v{4 if x % 3 else 2.5}" stroke="{hot}" stroke-width="1" stroke-opacity=".7"/>' for x in range(7, 29, 3))
        return (out + deck(4.5, q - 1.5, f'fill="none" stroke="{hot}" stroke-width=".8" stroke-opacity=".32"') + f'<path d="M0 24V0H24" fill="none" stroke="{cool}" stroke-width="4"/><path d="M{N} {N - 24}V{N}H{N - 24}" fill="none" stroke="{cool}" stroke-width="4"/>'
                f'<path d="M{N - 13} 0L{N} 13V6L{N - 6} 0Z" fill="{hot}"/><path d="M0 {N - 13}L13 {N}H6L0 {N - 6}Z" fill="{hot}"/>{ticks}')

    # ------------------------------------------------------------- GTK 3, Xfwm4
    def gtk3(self, p: Parts, t: Tones) -> None:
        p["header"] += f" border-bottom: 2px solid {t['hot']};"

    def faces(self, t: Tones, disc: Callable[..., str]) -> tuple[dict[str, str], str]:
        def chip(col: str) -> str:
            return f"background-image: linear-gradient({col}, {col}); background-size: 16px 16px;"
        return {"": chip(t["warn"]), ".close": chip(t["hot"]), ".maximize": chip(t["cool"]), ":hover": f"color: {t['void']};"}, f"alpha({t['void']}, 0)"

    def frame3(self, t: Tones) -> tuple[str, int]:
        return f"0 0 0 1px {t['hot']}, 0 0 0 4px {t['bg_alt']}, 0 0 0 5px {t['cool']}, 0 0 26px 4px alpha({t['hot']}, 0.35)", 0

    def xfwm(self, b, name: str, over: bool, down: bool) -> None:
        col = {"close": "hot", "hide": "warn"}.get(name, "cool")
        x, y, r, q = b.x, b.y, b.r, b.r * 0.55
        if name in self.known:
            b.use(col)
            for i, p in enumerate(((x - r, y - r), (x + r - q, y - r), (x + r, y - r + q), (x + r, y + r), (x - r + q, y + r), (x - r, y + r - q))):
                (b.cr.line_to if i else b.cr.move_to)(*p)
            b.cr.close_path()
            b.cr.set_line_width(1.5)
            b.cr.fill() if over or down else b.cr.stroke()
        b.sign({"close": "on_hot", "hide": "on_warn"}.get(name, "on_cool") if (over or down) and name in self.known else col if name in self.known else "fg", 1.7)

    # ---------------------------------------------------------------- icons
    def folder(self, what: str) -> str:
        if what in FILES:
            return self._chip(what)
        if what.startswith("trash"):
            return self._burn(what.endswith("full"))
        led = LED[what]
        seed = sum(map(ord, what))
        back = "M9 34V12L14 7H37L43 14H82L87 19V34Z"
        front = "M4 25H80L92 37V79H16L4 67Z"
        sign = SIGN[what] or RUNNER
        extra = {"music": "".join(notes(col).replace("<ellipse", f'<ellipse opacity="{a}"') for col, a in ((led, 1),)), "public": "".join(f'<path d="M{x - 4.5} {y - 4.5}h9v9h-9Z" fill="{led}"/>' for x, y in ((37, 55), (59, 45), (59, 65))),
                 "pictures": f'<path d="M57 42h5v5h-5Z" fill="{led}"/>'}.get(what, "")
        scan = "".join(f"M4 {y}H92" for y in range(28, 80, 4))
        return (f'<defs><clipPath id="c"><path d="{front}"/></clipPath><radialGradient id="g" cx=".5" cy=".55" r=".55"><stop offset="0" stop-color="{led}" stop-opacity=".5"/><stop offset="1" stop-color="{led}" stop-opacity="0"/></radialGradient></defs>'
                f'<path d="{back}" fill="{STEEL}"/><path d="M14 7H37L43 14H82" fill="none" stroke="{led}" stroke-width="1.600"/>{_bars(48, 17.5, 5, seed, 30, GREY)}'
                f'<path d="{front}" fill="{PLATE}"/><g clip-path="url(#c)"><path d="M4 25H92V79H4Z" fill="url(#g)"/><path d="{scan}" stroke="{VOID}" stroke-width="1.400" opacity=".5"/><path d="M4 25h7v54H4Z" fill="{led}"/>'
                f'<path d="M80 79l7-7h9l-7 7ZM68 79l7-7h5l-7 7Z" fill="{led}" opacity=".85"/></g>'
                f'<path d="M80 25L92 37V41L76 25Z" fill="{led}"/><path d="{front}" fill="none" stroke="{led}" stroke-width="2.200"/><path d="M66 20.500h16M4 19v-0" stroke="{led}" stroke-width="0"/>'
                f'<g transform="translate(2 -1)">{_holo(sign, what in SOLID, led if what != "folder" else WHITE, 3.4 if what in ("remote", "folder") else 4)}{extra}</g>'
                f'<g fill="{led}"><path d="M15 73h3v3h-3ZM20 73h3v3h-3Z"/><path d="M25 73h3v3h-3Z" opacity=".4"/></g>')

    @staticmethod
    def _chip(what: str) -> str:
        """A shard: what you slot in to read it."""
        led = {"text": CYAN, "image": YELLOW, "audio": VIOLET, "video": RED, "archive": BLUE, "program": GREEN}[what]
        body = "M22 6H62L76 20V72L70 78H28L22 72V46L18 42V28L22 24Z"
        pins = "".join(f"M{x} 78v6" for x in range(32, 68, 6))
        if what == "text":
            inside = f'<path d="M30 30h34M30 38h28M30 46h36M30 54h22M30 62h30" stroke="{led}" stroke-width="2.600"/><path d="M30 20h18" stroke="{RED}" stroke-width="4"/><path d="M56 54h8" stroke="{RED}" stroke-width="2.600"/>'
        elif what == "image":
            inside = (f'<path d="M29 24h40v34H29Z" fill="{VOID}" stroke="{led}" stroke-width="1.800"/><circle cx="55" cy="36" r="8" fill="{RED}"/><path d="M46 33h18M46 37h18M46 41h18" stroke="{VOID}" stroke-width="1.600"/>'
                      f'<path d="M30 57V47h6v-8h5v12h5v-7h4v9h6v-5h5v7h7v2Z" fill="{CYAN}"/>{_bars(30, 64, 6, 5, 36, led)}')
        else:
            inside = f'<g transform="translate(1 {2 if what == "archive" else -5})">{_holo(ON_PAPER[what], what == "video", led)}{notes(led) if what == "audio" else ""}</g>'
        return (f'<path d="{pins}" stroke="{YELLOW}" stroke-width="3"/><path d="{body}" fill="{PLATE}"/><path d="M62 6 76 20H62Z" fill="{led}"/><path d="{body}" fill="none" stroke="{led}" stroke-width="2.200" stroke-linejoin="miter"/>'
                f'<path d="M26 68h12" stroke="{led}" stroke-width="1.500" opacity=".6"/>{inside}')

    @staticmethod
    def _burn(full: bool) -> str:
        """An incinerator for data."""
        fire = (f'<path d="M30 28q-6-12 4-20 0 8 6 8 0-12 10-18-2 10 6 14 4-4 3-9 9 9 6 25Z" fill="{RED}"/><path d="M37 28q-3-7 3-11 1 5 5 4 0-6 5-10 0 8 5 10 2-2 2-4 4 5 2 11Z" fill="{YELLOW}"/>' if full else "")
        led = RED if full else GREY
        return (f'{fire}<path d="M20 28H76L70 79H26Z" fill="{PLATE}" stroke="{led if full else CYAN}" stroke-width="2.200"/><path d="M14 20H82L78 28H18Z" fill="{STEEL}" stroke="{led if full else CYAN}" stroke-width="2.200"/>'
                + ("" if full else f'<path d="M38 20V13H58V20" fill="none" stroke="{CYAN}" stroke-width="2.200"/>')
                + f'<path d="M25 62l12-14h9L34 62ZM43 62l12-14h9L52 62ZM61 62l9-10-1 10Z" fill="{YELLOW}"/><path d="M24.500 62H70M26 48H72" stroke="{YELLOW}" stroke-width="1.500"/>'
                f'<path d="M34 34v8M42 34v8M50 34v8M58 34v8" stroke="{led if full else CYAN}" stroke-width="3"/><path d="M34 69h28" stroke="{led if full else CYAN}" stroke-width="2" stroke-dasharray="5 3"/>')

    def app(self, cr: cairo.Context, s: cairo.ImageSurface, t: Callable[[str], str], seed: int) -> None:
        """A hologram on a chip: the logo in its colours, with its red and its blue pulled apart and three slices out of place."""
        roll = dice(seed)
        led = t((RED, CYAN, YELLOW, RED, VIOLET, CYAN, GREEN)[seed % 7])
        void, plate = t(VOID), t(PLATE)
        a, b, q = 9, S - 9, 30

        def deck(i: float) -> None:
            for j, p in enumerate(((a + i, a + i), (b - q, a + i), (b - i, a + q), (b - i, b - i), (a + q, b - i), (a + i, b - q))):
                (cr.line_to if j else cr.move_to)(*p)
            cr.close_path()
        deck(0)
        g = cairo.LinearGradient(0, 0, S * 0.3, S)
        g.add_color_stop_rgb(0, *C.to_rgbf(plate))
        g.add_color_stop_rgb(1, *C.to_rgbf(void))
        cr.set_source(g)
        cr.fill()
        cr.save()
        deck(0)
        cr.clip()
        glow = cairo.RadialGradient(S / 2, S * 0.54, 4, S / 2, S * 0.54, S * 0.5)
        glow.add_color_stop_rgba(0, *C.to_rgbf(led), 0.62)
        glow.add_color_stop_rgba(1, *C.to_rgbf(led), 0)
        cr.set_source(glow)
        cr.paint()
        use(cr, led, 0.16)  # a grid that runs away
        for i in range(-6, 7):
            cr.move_to(S / 2 + i * 10, S * 0.62)
            cr.line_to(S / 2 + i * 44, S)
        for y in (0.66, 0.72, 0.8, 0.91):
            cr.move_to(0, S * y)
            cr.line_to(S, S * y)
        cr.set_line_width(1.6)
        cr.stroke()
        tile, w = is_tile(s), s.get_width()
        size = 108 if tile else 122
        k = size / w
        flat, f = surface(S, S)
        f.translate((S - size) / 2, (S - size) / 2 - 1)
        f.scale(k, k)
        put(f, s, 0, 0)
        # where the picture tears
        cuts = sorted(38 + roll() * 112 for _ in range(3))
        bands, y = [], 0.0
        for c in cuts:
            h = 5 + roll() * 9
            bands += [(y, c, 0.0), (c, c + h, (6 + roll() * 9) * (1 if roll() < 0.5 else -1))]
            y = c + h
        bands.append((y, S, 0.0))
        for y0, y1, off in bands:
            if y1 <= y0:
                continue
            cr.save()
            cr.rectangle(0, y0, S, y1 - y0)
            cr.clip()
            far = 5 + abs(off) * 0.5
            use(cr, t(CYAN), 0.85)
            cr.mask_surface(flat, off - far, 0)
            use(cr, t(RED), 0.85)
            cr.mask_surface(flat, off + far, 1.5)
            spread(cr, flat, off, 0, 2.4, void, 12)
            put(cr, flat, off, 0)
            cr.restore()
        use(cr, void, 0.22)
        for y in range(0, S, 4):
            cr.rectangle(0, y, S, 1.4)
        cr.fill()
        cr.restore()
        # the frame, its tab and its number
        deck(1.5)
        use(cr, led)
        cr.set_line_width(4)
        cr.stroke()
        for pts in (((b - q + 6, a), (b, a), (b, a + q - 6)), ((a, b - q + 6), (a, b), (a + q - 6, b))):
            for i, p in enumerate(pts):
                (cr.line_to if i else cr.move_to)(*p)
            cr.close_path()
        cr.fill()
        x = a + 12.0
        while x < a + 58:
            wide = 1.4 + round(roll() * 2) * 1.4
            cr.rectangle(x, a + 9, wide, 8)
            x += wide + 2 + round(roll()) * 1.4
        cr.fill()
        for i in range(4):
            use(cr, led, 1 if i <= seed % 4 else 0.3)
            cr.rectangle(b - 16 - i * 9, b - 15, 6, 6)
            cr.fill()

    # ---------------------------------------------------------------- words
    def prompt(self, nerd: bool) -> Prompt:
        return Prompt([Bit("▓▒░", "accent"), Bit(" {dir} ", "accent", bold=True)], [Bit("// ", "muted"), Bit("{branch}", "accent2", bold=True)],
                      [Bit("▸▸", "accent2", bold=True)], [Bit("▸▸", "red", bold=True)], [Bit(" BREACH FAILED ", "on_hot", "hot", True), Bit(" trace {code} ", "red")])

    def bar(self, c: dict[str, str], t: Tones, dark: bool, on: Callable[[str], str]) -> Bar:
        """A row of the code matrix."""
        back = t["deck"]
        dim = C.ensure_contrast(c["muted"], back, 4.5)
        return Bar(back, dim, "pixel", [Cell(" ⏻ {session} ", t["on_hot"], t["hot"], True), Cell(" 1C BD 55 ", C.ensure_contrast(t["warn"], back, 4.5))],
                   [Cell("E9 7A FF ", dim), Cell(" {dir} ", C.ensure_contrast(t["cool"], c["surface"], 4.5), c["surface"]), Cell(" {clock} ", t["on_cool"], t["cool"], True)],
                   [Cell(" {n}:{name} ", dim)], [Cell(" {n}:{name} ", t["on_warn"], t["warn"], True)], Cell(" JACK IN ", t["on_cool"], t["cool"], True))

    ask, rofi_size = "run…", 18
    rofi_head = "text-color: $hotlit;"
    rofi_field = "border: 0 0 2px 0; border-color: $cool; background-color: $well;"
    rofi_on = "border: 0 0 0 6px; border-color: $warn;"

    def rofi_title(self) -> str:
        return "BREACH PROTOCOL"

    def lock(self, k: Lock) -> list[str]:
        t, c = k.t, k.c
        hot, cool = k.rgb(t["hot"]), k.rgb(t["cool"])
        return [k.shape(700, 300, 0, 60, k.rgb(t["deck"], 0.9), hot, 0, thick=2), k.shape(700, 6, 0, 207, hot, hot, 0, thick=0), k.shape(10, 300, -345, 60, cool, cool, 0, thick=0),
                k.label("BREACH PROTOCOL // LOCKED", 16, hot, 0, 180, font=k.mono), k.label("$TIME", 126, k.rgb(c["fg"]), 0, 92, font=k.title),
                k.label('cmd[update:60000] date +"%d.%m.%Y   %A"', 18, cool, 0, 4, font=k.mono), k.field(0, -58, 420, 50, rounding=0, outer=cool, inner=k.rgb(t["well"], 0.95), thick=2, font=k.mono)]
