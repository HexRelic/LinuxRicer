"""Tasogare, the hour of dusk: everything has a warm edge on the side of the low sun."""

from __future__ import annotations

import zlib
import math
from typing import Callable

import cairo

from ....core import color as C
from ..look import Bar, Bit, Cell, Cut, Hand, Key, Letters, Lock, Look, Prompt, Tones
from ..shapes import N, box
from ..signs import ON_PAPER, notes
from ..stamp import S, is_tile, put, rounded, spread, use
from ..widgets import arrow, controls


def _puff(x: float, y: float, k: float, col: str) -> str:
    return (f'<g transform="translate({x} {y}) scale({k})" fill="{col}"><circle r="9"/><circle cx="-11" cy="4" r="7"/><circle cx="11" cy="3" r="7.5"/><circle cx="3" cy="-8" r="7"/>'
            '<rect x="-19" y="2" width="38" height="9" rx="4.5"/></g>')


_STARS = "".join(f'<circle cx="{x}" cy="{y}" r="{0.9 if i % 3 else 1.6}" fill="#ffffff"/>' for i, (x, y) in enumerate(((20, 38), (33, 45), (52, 36), (66, 46), (78, 39), (44, 54), (25, 58))))
_POLE = '<path d="M58 78V40M50 46h16M52 52h12" stroke="#2a1c55" stroke-width="2.2"/><path d="M58 46Q78 54 96 44M58 52Q78 60 96 50" stroke="#2a1c55" fill="none" stroke-width="1"/>'
_ROOFS = '<path d="M0 78V66l10-7 10 7v4l12-9 12 9v-6l9-6 9 6v6l14-10 20 13v13Z" fill="{0}"/>'
SKY = {  # top, middle, horizon, and what is in it: the front of each folder is the sky at another hour
    "folder": ("#3b4aa8", "#8f86d8", "#ffc9b0", _puff(30, 70, 1.2, "#c9a3d6") + _puff(68, 74, 1.3, "#b78fcb")),
    "documents": ("#2a2a78", "#8a5fc0", "#ffb59a", _puff(66, 68, 1.2, "#ffd9c4") + _puff(32, 73, 1, "#e6a0b8") + '<circle cx="24" cy="42" r="1.4" fill="#ffffff"/>'),
    "download": ("#2f86e8", "#74c4ff", "#dff4ff", _puff(62, 60, 1.35, "#bfe2ff") + _puff(58, 57, 1.15, "#ffffff") + _puff(22, 70, .8, "#ffffff")),
    "music": ("#33286f", "#c9558f", "#ff9f70", '<circle cx="48" cy="66" r="13" fill="#ffe3a0"/>' + _puff(24, 72, 1, "#7a3f86") + _puff(74, 70, 1.1, "#8d4a8c")),
    "pictures": ("#ff7e6b", "#ffab73", "#ffe2a0", '<circle cx="64" cy="48" r="8" fill="#fff6d8"/><path d="M0 78 28 54l14 12 16-18 40 30Z" fill="#b2506f"/>'
                 '<path d="M0 84V70l22-8 30 12 44-10v20Z" fill="#7a3565"/>'),
    "projects": ("#10123a", "#26306f", "#4d6bb5", _STARS + '<path d="M72 34a10 10 0 1 0 8 15 8.500 8.500 0 0 1-8-15Z" fill="#ffe9b0"/>' + _puff(28, 76, .9, "#3a4a94")),
    "videos": ("#5b3a9a", "#e2709c", "#ffc29a", _puff(30, 62, 1.3, "#8d4f9f") + _puff(27, 60, 1, "#ffb08e") + _POLE),
    "public": ("#2f6fc0", "#8fc0e8", "#ffe7c4", '<path d="M20 58q5-7 10 0 5-7 10 0M54 46q4-6 8 0 4-6 8 0M62 60q3-5 6 0 3-5 6 0" fill="none" stroke="#1d1b3d" stroke-width="2.2" stroke-linecap="round"/>'),
    "templates": ("#8fa3c8", "#c3cfe2", "#f3e9e0", '<path d="M22 34l-7 18M40 32l-9 24M58 33l-8 22M76 33l-9 25M34 58l-6 15M66 62l-5 13M84 52l-7 19" stroke="#6a86b8" stroke-width="2" stroke-linecap="round"/>'),
    "desktop": ("#3a2a80", "#b0609c", "#ffb27a", _ROOFS.format("#2c2050") + '<path d="M24 69h4v4h-4ZM57 66h4v4h-4ZM74 71h4v4h-4Z" fill="#ffd27a"/>'),
    "home": ("#15153f", "#3a3a8c", "#c9708f", _STARS + _ROOFS.format("#1b1440") + '<path d="M28 68h7v7h-7Z" fill="#ffd27a"/>'),
    "remote": ("#1f5fa8", "#5fb0d8", "#d8f0e4", '<circle cx="66" cy="50" r="7" fill="#ffffff"/><path d="M0 62h96v22H0Z" fill="#2f7fb0"/>'
               '<path d="M54 66h24M58 71h16M12 68h14M30 74h20" stroke="#bfe6f4" stroke-width="2" stroke-linecap="round"/>'),
}
HOURS = (("#2a2a78", "#8a5fc0", "#ffb59a"), ("#33286f", "#c9558f", "#ff9f70"), ("#10123a", "#26306f", "#4d6bb5"), ("#5b3a9a", "#e2709c", "#ffc29a"),
         ("#2f5fb8", "#74a4e8", "#ffd9c2"), ("#241a5a", "#7a3f96", "#ff8f8a"))


class Anime(Look):
    """Slanted light on glass; the front of each folder is the sky at another hour."""

    id, name = "anime", "Anime (rim light)"
    home, late = "Tasogare", "Tasogare Dawn"
    tabs, motion = "slant", "fluid"
    title_size, strip_tone, disc = 1.1, "bg", 25
    key = Key("blossom", "disc", weight=1.2)  # a cherry blossom; the stroke of a brush pen
    hand = Hand("brush", 2.5, dot="leaf")
    letters = Letters("╭┈╮┊╯┈╰┊", "✕◇-", "!✿✓☁×", "❀", "·", "┃┊", "\ueee6")
    shape = {"line": "warm", "wide": 1, "big": "15px", "small": "10px", "hot": "warm", "on_hot": "accent_fg", "paper": "surface", "bar": "bg_alt", "pill": "99px"}
    head = "bg"
    cuts = (Cut((22, 22, 22, 22), (11, 11, 11, 11)), Cut((16, 18, 16, 18), (0, 0, 0, 0)))

    parts = {
        "window": "border-style: solid; border-width: 1px 1px 2px 2px; border-color: alpha($cool, 0.7) alpha($cool, 0.7) $warm $warm; border-radius: 16px; "
                  "box-shadow: 0 12px 34px alpha($night, 0.7);",
        "header": "background: linear-gradient(112deg, transparent 58%, $veil 58%, $veil 66%, transparent 66%, transparent 68%, $veil 68%, $veil 70%, transparent 70%), $bg; "
                  "color: $fg; border-bottom: 1px solid $veil_hi; box-shadow: none;",
        "side": "background: linear-gradient($bg_alt 25%, $dusk1 66%, $dusk2 90%, $dusk3); color: $fg;",
        "side_header": "background: none; border-color: transparent;",
        "row_hover": "background: $veil_hi; border-radius: 10px;",
        "row_on": "background: linear-gradient(112deg, $warm_hi 32%, $warm 32%); color: $accent_fg; font-weight: 700; border-radius: 10px;",
        "button": "background: $surface; color: $fg; border: none; border-radius: 10px; box-shadow: inset 2px -2px 0 alpha($warm, 0.75), inset -1px 1px 0 alpha($cool, 0.35);",
        "button_hover": "background: $pick;",
        "button_down": "background: $warm; color: $accent_fg;",
        "main": "background: linear-gradient(112deg, $warm_hi 32%, $warm 32%); color: $accent_fg; font-weight: 700; box-shadow: none;",
        "danger": "background: $red; color: $red_fg;",
        "entry": "background: $well; color: $fg; border: none; border-radius: 10px; box-shadow: none; outline: none;",
        "entry_focus": "box-shadow: inset 0 -2px 0 $warm;",
        "menu": "background: $surface; color: $fg; border-style: solid; border-width: 1px 1px 2px 2px; border-color: alpha($cool, 0.5) alpha($cool, 0.5) $warm $warm; "
                "border-radius: 14px; box-shadow: 0 8px 22px alpha($night, 0.7); padding: 6px;",
        "item": "border-radius: 9px;",
        "item_hover": "background: $warm; color: $accent_fg; font-weight: 700; border-radius: 9px;",
        "rule": "background: $veil_hi; min-height: 1px;",
        "card": "background: $surface; color: $fg; border-style: solid; border-width: 1px 1px 2px 2px; border-color: alpha($cool, 0.3) alpha($cool, 0.3) alpha($warm, 0.8) alpha($warm, 0.8); "
                "border-radius: 14px; box-shadow: none;",
        "tab_on": "background: linear-gradient(112deg, $veil_hi 34%, $veil 34%), $surface; color: $fg; font-weight: 700; box-shadow: inset 0 -2px 0 $warm; border-radius: 10px;",
        "thing_hover": "background: $veil; border-radius: 14px;",
        "thing_on": "background: linear-gradient(112deg, $veil_hi 30%, $veil 30%), $pick; box-shadow: inset 2px -2px 0 $warm; border-radius: 14px;",
        "mark": "background: $well; border: none; box-shadow: inset 0 0 0 1px $veil_hi;",
        "mark_on": "background: $warm; color: $accent_fg; border: none; box-shadow: none;",
        "switch": "background: $well; box-shadow: inset 0 0 0 1px $veil_hi;",
        "switch_on": "background: linear-gradient(90deg, $magenta, $warm);",
        "knob": "background: $fg; box-shadow: none; outline: none;",
        "trough": "background: $well; border-radius: 99px;",
        "fill": "background: linear-gradient(90deg, $magenta, $warm); border-radius: 99px;",
        "tip": "background: $fg; color: $bg; border: none; border-radius: 8px; box-shadow: none;",
        "toast": "background: $fg; color: $bg; border: none; border-radius: 12px; box-shadow: 0 8px 22px alpha($night, 0.6);",
        "control": "background: none; color: $fg; border: none; border-radius: 9px; box-shadow: none;",
        "control_hover": "background: $veil_hi;",
        "close": "background: $red; color: $red_fg;",
        "bar": "background: $bg; color: $fg; border-style: solid; border-width: 1px 1px 2px 2px; border-color: alpha($cool, 0.5) alpha($cool, 0.5) $warm $warm; border-radius: 14px;",
    }
    more4 = f"""{arrow("$surface", "1px solid $warm")}
{controls(24)}
gridview > child picture {{ transition: transform 220ms ease-out; }}
gridview > child:hover picture {{ transform: translateY(-3px); }}"""

    def tones(self, t: Tones, c: dict[str, str], dark: bool) -> None:
        glow = C.mix(c["accent"], c["red"], 0.45)
        lit = C.mix(c["accent"], "#ffffff", 0.28) if C.is_dark(c["accent_fg"]) else C.mix(c["accent"], "#000000", 0.18)  # the words on it stay readable
        t.update(warm=c["accent"], warm_hi=lit, cool=c["accent2"], dusk1=C.mix(c["bg_alt"], c["magenta"], 0.24),
                 dusk2=C.mix(c["bg_alt"], glow, 0.42), dusk3=C.mix(c["bg_alt"], glow, 0.56), veil=C.rgba("#ffffff" if dark else c["fg"], 0.09),
                 veil_hi=C.rgba("#ffffff" if dark else c["fg"], 0.14), well=C.rgba(c["bg_deep"] if not dark else C.mix(c["bg_alt"], "#000000", 0.3), 0.75))

    def faces(self, t: Tones, disc: Callable[..., str]) -> tuple[dict[str, str], str]:
        return {"": "background-image: none;", ".close": disc(t["red"]) + f" color: {t['red_fg']};", ":hover": disc(t["warm"]) + f" color: {t['accent_fg']};"}, t["fg"]

    def frame3(self, t: Tones) -> tuple[str, int]:
        return f"1px -1px 0 0 {t['cool']}, -2px 2px 0 0 {t['warm']}, 0 12px 30px alpha({t['night']}, 0.7)", 14

    def prompt(self, nerd: bool) -> Prompt:
        return Prompt([Bit("第{n}話", "accent", bold=True), Bit("「{dir}」", "cyan")], [Bit("{branch}", "magenta")],
                      [Bit("▶", "yellow")], [Bit("▶", "red")], [Bit("つづく… {code}", "red")])

    def bar(self, c: dict[str, str], t: Tones, dark: bool, on: Callable[[str], str]) -> Bar:
        """Speed lines, from the sun into the night."""
        back = t["night"] if dark else c["bg_alt"]
        warm, pink, violet = c["accent"], C.mix(c["accent"], c["magenta"], 0.6), C.mix(c["magenta"], back, 0.45)
        cool, far = c["accent2"], C.mix(c["accent2"], back, 0.55)
        return Bar(back, C.ensure_contrast(c["muted"], back, 4.5), "slant",
                   [Cell(" ▶ {session} ", c["accent_fg"], warm, True), Cell("", warm, pink), Cell("", warm, back), Cell("", warm, violet)],
                   [Cell("", cool, violet), Cell("", cool, back), Cell(" {date} ", on(far), far), Cell(" {clock} ", on(cool), cool, True)],
                   [Cell(" {n} {name} ", C.ensure_contrast(c["muted"], back, 4.5))], [Cell("", warm, pink), Cell(" {n} {name} ", c["fg"] if C.contrast(c["fg"], c["pick"]) >= 3 else C.best_fg(c["pick"], c["fg"], c["bg"]), c["pick"], True)],
                   Cell(" つぎは？ ", on(c["yellow"]), c["yellow"], True))

    ask = "next stop…"
    rofi_field = "border: 0 0 2px 0; border-color: $accent; border-radius: 10px 10px 2px 2px; background-color: $bg_alt;"
    rofi_on = "border: 0 0 0 3px; border-color: $accent2;"

    def rofi_title(self) -> str:
        return "次は"

    def lock(self, k: Lock) -> list[str]:
        """The clock low at the left, like the title of an episode."""
        c = k.c
        return [k.label("$TIME", 150, k.rgb("#ffffff"), 80, 250, "left", "bottom", k.title), k.label(k.day, 24, k.rgb(c["accent"]), 90, 210, "left", "bottom", k.ui),
                k.label('cmd[update:60000] echo "第$(date +%-j)話"', 20, k.rgb(c["accent2"]), 90, 172, "left", "bottom", k.ui),
                k.field(88, 96, 340, 52, "left", "bottom", rounding=12, outer=k.rgb(c["accent"]), inner=k.rgb(c["bg"], 0.86), font=k.ui)]

    def xfwm(self, b, name: str, over: bool, down: bool) -> None:
        cr, x, y, r = b.cr, b.x, b.y, b.r
        if name == "close" or over or down:
            b.use("red" if name == "close" else "warm" if down else "pick")
            q = 5
            cr.new_sub_path()
            for cx, cy, a in ((x + r - q, y - r + q, -1), (x + r - q, y + r - q, 0), (x - r + q, y + r - q, 1), (x - r + q, y - r + q, 2)):
                cr.arc(cx, cy, q, a * math.pi / 2, (a + 1) * math.pi / 2)
            cr.close_path()
            cr.fill()
        b.sign("red_fg" if name == "close" else "accent_fg" if down else "fg", 1.6)

    def folder(self, what: str) -> str:
        warm = "#ffb489"
        page = ('<path d="M25 6h34l17 17v50q0 5-5 5H25q-5 0-5-5V11q0-5 5-5Z" fill="#f5eeff"/><path d="M59 6v12q0 5 5 5h12Z" fill="#b9a8e8"/><path d="M20 60V11q0-5 5-5h12L20 40Z" fill="#ffffff"/>')
        rim = f'<path d="M20.900 72V11q0-4.100 4.100-4.100" fill="none" stroke="{warm}" stroke-width="1.8"/>'
        if what == "text":
            return page + ('<path d="M30 34h36M30 43h36M30 52h28M30 61h32" stroke="#6a62a8" stroke-width="2.6" stroke-linecap="round"/><path d="M30 24h18" stroke="#ff9466" stroke-width="4" '
                           'stroke-linecap="round"/>') + rim
        if what in ("audio", "video", "archive", "program"):
            sign = ON_PAPER[what]
            return page + (f'<g transform="translate(0 {0 if what == "archive" else -5})"><path d="{sign}" fill="{"#ff9466" if what == "video" else "none"}" stroke="#ff9466" stroke-width="4.5" '
                           f'stroke-linecap="round" stroke-linejoin="round"/>{notes("#ff9466") if what == "audio" else ""}</g>') + rim
        if what == "image":
            return ('<defs><linearGradient id="i" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3a3a94"/><stop offset=".6" stop-color="#e2709c"/><stop offset="1" stop-color="#ffd27a"/>'
                    '</linearGradient></defs><rect x="8" y="12" width="80" height="60" rx="7" fill="#f5eeff"/><rect x="13" y="17" width="70" height="50" rx="4" fill="url(#i)"/>'
                    '<circle cx="34" cy="55" r="8" fill="#fff3c9"/><path d="M13 67V58l16 2 20-5 34 6v6Z" fill="#33225f"/><path d="M66 62V30M58 35h16M60 41h12" stroke="#1b1440" stroke-width="2.2"/>'
                    '<path d="M13 17h30L20 67h-7Z" fill="#ffffff" opacity=".16"/>')
        if what.startswith("trash"):
            full = ('<path d="M30 28l-4-11 12-6 6 6 9-9 9 7 8-1 1 14Z" fill="#f5eeff"/><path d="M38 11l6 6 3 11M53 8l1 20M62 15l-8 13" stroke="#b9a8e8" stroke-width="1.6" fill="none"/>'
                    if what.endswith("full") else "")
            return (f'{full}<path d="M22 28h52l-5 46q-.5 5-6 5H33q-5.500 0-6-5Z" fill="#514a8c"/><path d="M22 28h20l-7 51h-2q-5.500 0-6-5Z" fill="#7c72c4"/>'
                    '<path d="M40 38v30M52 38v30M63 38l-2 30" stroke="#2b2856" stroke-width="3" stroke-linecap="round"/><path d="M18 20h60q3 0 3 3v3q0 3-3 3H18q-3 0-3-3v-3q0-3 3-3Z" fill="#8d82d8"/>'
                    + ("" if full else '<path d="M39 20v-4q0-3 3-3h12q3 0 3 3v4" fill="none" stroke="#8d82d8" stroke-width="3.5"/>')
                    + f'<path d="M23.500 31l4.600 43q.5 3.600 4.600 3.600h10" fill="none" stroke="{warm}" stroke-width="2"/>')
        a, b, d, inside = SKY[what]
        front = "M9 28h78q4.500 0 4.200 4.500L88.500 72q-.4 5-5.500 5H13q-5 0-5.500-5L4.800 32.500Q4.500 28 9 28Z"
        tab = "M8 40V15q0-6 6-6h20q4 0 6 3l4 6h38q6 0 6 6v16Z"
        return (f'<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{a}"/><stop offset=".55" stop-color="{b}"/><stop offset="1" stop-color="{d}"/></linearGradient>'
                f'<clipPath id="t"><path d="{front}"/></clipPath></defs><path d="{tab}" fill="{a}"/><path d="{tab}" fill="#ffffff" opacity=".16"/><path d="{front}" fill="url(#g)"/>'
                f'<g clip-path="url(#t)">{inside}<path d="M4 28h36L14 78H0Z" fill="#ffffff" opacity=".13"/><path d="M46 28h7L27 78h-7Z" fill="#ffffff" opacity=".13"/></g>'
                f'<path d="M9 28.900h78q3.300 0 3.200 3.500" fill="none" stroke="#ffffff" stroke-opacity=".55" stroke-width="1.6"/><path d="M5.700 32.500 8.400 72q.4 4.200 4.600 4.200" fill="none" '
                f'stroke="{warm}" stroke-width="2"/>')

    def app(self, cr: cairo.Context, s: cairo.ImageSurface, t: Callable[[str], str], seed: int) -> None:
        """A window onto the sky at some hour; the sun is low, and edges catch it."""
        warm, cool = t("#ff9466"), t("#7cd7ff")
        m, side, r = 8, S - 16, 42
        rounded(cr, m, m, side, side, r)
        cr.save()
        cr.clip()
        top, mid, low = (t(c) for c in HOURS[seed % len(HOURS)])
        g = cairo.LinearGradient(0, m, 0, S - m)
        for at, c in ((0, top), (0.55, mid), (1, low)):
            g.add_color_stop_rgb(at, *C.to_rgbf(c))
        cr.set_source(g)
        cr.paint()
        sx = S * (0.24 + 0.5 * (seed // 7 % 5) / 4)
        glow = cairo.RadialGradient(sx, S * 0.9, 4, sx, S * 0.9, S * 0.62)
        glow.add_color_stop_rgba(0, 1, 0.95, 0.85, 0.85)
        glow.add_color_stop_rgba(0.18, *C.to_rgbf(low), 0.7)
        glow.add_color_stop_rgba(1, *C.to_rgbf(low), 0)
        cr.set_source(glow)
        cr.paint()
        for i in range(7):  # first stars
            z = zlib.crc32(b"%d-%d" % (seed, i))
            cr.arc(m + z % 1000 / 1000 * side, m + z // 1000 % 1000 / 1000 * side * 0.45, 1.2 + z % 3 * 0.7, 0, math.tau)
            cr.set_source_rgba(1, 1, 1, 0.75)
            cr.fill()
        for y, a in ((0.8, 0.3), (0.88, 0.45)):  # hills, or clouds
            cr.move_to(0, S)
            cr.line_to(0, S * y)
            cr.curve_to(S * 0.3, S * (y - 0.12), S * 0.45, S * (y + 0.06), S * 0.7, S * (y - 0.03))
            cr.curve_to(S * 0.85, S * (y - 0.08), S, S * y, S, S * (y + 0.02))
            cr.line_to(S, S)
            use(cr, top, a)
            cr.fill()
        size, w = round(S * (0.66 if is_tile(s) else 0.68)), s.get_width()
        k = size / w
        cr.save()
        cr.translate((S - size) / 2, (S - size) / 2 - 1)
        cr.scale(k, k)
        use(cr, "#0b0a24", 0.34)
        for d in range(3, 12, 3):
            cr.mask_surface(s, 0, d / k)
        spread(cr, s, -2.6 / k, 2.6 / k, 2.6 / k, warm, 18)
        spread(cr, s, 2 / k, -2 / k, 2 / k, cool, 18)
        put(cr, s, 0, 0)
        veil = cairo.LinearGradient(0, 0, w * 0.5, w)
        veil.add_color_stop_rgba(0, *C.to_rgbf(cool), 0.05)
        veil.add_color_stop_rgba(1, *C.to_rgbf(warm), 0.3)
        cr.set_source(veil)
        cr.mask_surface(s)
        cr.restore()
        for a, b in ((0.60, 0.78), (0.82, 0.87)):  # light on the glass
            cr.move_to(S * a, 0)
            cr.line_to(S * b, 0)
            cr.line_to(S * (b - 0.46), S)
            cr.line_to(S * (a - 0.46), S)
            cr.close_path()
            cr.set_source_rgba(1, 1, 1, 0.13)
            cr.fill()
        cr.restore()
        for dx, dy, c, lw in ((0, 0, cool, 3), (-2, 2, warm, 6)):
            cr.save()
            rounded(cr, m - 4, m - 4, side + 8, side + 8, r + 4)
            cr.clip()
            cr.save()
            cr.move_to(0, 0) if c == cool else cr.move_to(0, 0)
            half = [(0, 0), (S, 0), (S, S)] if c == cool else [(0, 0), (0, S), (S, S)]
            for p in half:
                cr.line_to(*p)
            cr.close_path()
            cr.clip()
            rounded(cr, m, m, side, side, r)
            use(cr, c)
            cr.set_line_width(lw)
            cr.stroke()
            cr.restore()
            cr.restore()

    def plate(self, t: Tones, fill: str, bar: bool) -> str:
        r = 14 if bar else 17
        low = C.mix(fill, t["dusk2"], 0.55)
        return (f'<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset=".3" stop-color="{fill}"/><stop offset="1" stop-color="{low}"/></linearGradient>'
                f'<clipPath id="c"><path d="M0 0H{N}V{N}Z"/></clipPath></defs><path d="{box(0, 0, N, N, (r,) * 4)}" fill="{t["warm"]}"/>'
                f'<path d="{box(0, 0, N, N, (r,) * 4)}" fill="{C.mix(t["cool"], fill, 0.35)}" clip-path="url(#c)"/><path d="{box(2.4, 1, N - 1, N - 2.4, (r - 1.6,) * 4)}" fill="url(#g)"/>')
