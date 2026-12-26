"""Saturday Morning: flat cel paint with one thick outline."""

from __future__ import annotations

import math
from typing import Callable

import cairo

from ....core import color as C
from ..look import Bar, Bit, Cell, Cut, Hand, Key, Letters, Lock, Look, Prompt, Tones
from ..shapes import N, box
from ..stamp import S, put, rounded, spread, surface, use
from ..widgets import SMALL, WC, arrow, controls


P = "#3a1b60"
def _eye(x: float, y: float, dx: float = 0, dy: float = 0, r: float = 1) -> str:
    return (f'<ellipse cx="{x}" cy="{y}" rx="{6.2 * r:.2f}" ry="{8 * r:.2f}" fill="#ffffff" stroke="{P}" stroke-width="2.8"/>'
            f'<ellipse cx="{x + dx}" cy="{y + dy}" rx="{3 * r:.2f}" ry="{4.3 * r:.2f}" fill="{P}"/><circle cx="{x + dx - 1}" cy="{y + dy - 1.8:.1f}" r="1.2" fill="#ffffff"/>')


def _arcs(d: str, w: float = 3.2) -> str:
    return f'<path d="{d}" fill="none" stroke="{P}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'


def _mouth(d: str) -> str:
    return f'<path d="{d}" fill="#8a1240" stroke="{P}" stroke-width="3" stroke-linejoin="round"/>'


def _star(x: float) -> str:
    return (f'<path transform="translate({x} 49)" d="M0-11 3.300-4 11-3 5.400 2.300 6.800 10 0 6.300-6.800 10-5.400 2.300-11-3-3.300-4Z" fill="#ffffff" stroke="{P}" '
            'stroke-width="2.8" stroke-linejoin="round"/>')


_CHEEKS = '<ellipse cx="28" cy="60" rx="4.5" ry="3" fill="#ff4d7e"/><ellipse cx="69" cy="60" rx="4.5" ry="3" fill="#ff4d7e"/>'
_CUP = "".join(f'<rect x="{x}" y="40" width="13" height="22" rx="6" fill="#ff5c8a" stroke="{P}" stroke-width="3"/>' for x in (5, 78))
FACE: dict[str, tuple[str, str, str, Callable[[], str]]] = {  # colour, its light, its shade, who it is
    "folder": ("#3fd0c0", "#7fe8da", "#22a596", lambda: _eye(38, 49, 1.5, 0) + _eye(58, 49, -1.5, 0) + _arcs("M41 63q7 6 14 0")),
    "documents": ("#58c9ff", "#8fdcff", "#2ba4e6", lambda: _eye(37, 50, 1.5, 1) + _eye(59, 50, -1.5, 1) + "".join(
        f'<circle cx="{x}" cy="50" r="11.5" fill="none" stroke="{P}" stroke-width="3"/>' for x in (37, 59)) + _arcs("M42 67q6 3 12 0")),
    "download": ("#7ed957", "#aaf08a", "#4fb83a", lambda: _eye(38, 44, 0, -3) + _eye(58, 44, 0, -3) + _mouth("M33 57q15-5 30 0-1 17-15 17T33 57Z")
                 + '<path d="M39 69q9-7 18 0-4 5-9 5t-9-5Z" fill="#ff8aa8"/><path d="M36 57.500q12-3.500 24 0l-.7 3.500q-11-2.500-22.600 0Z" fill="#ffffff"/>'),
    "music": ("#ff8a2b", "#ffb163", "#e2661a", lambda: _arcs("M31 48q5-6 11 0") + _arcs("M54 48q5-6 11 0") + f'<ellipse cx="48" cy="63" rx="6" ry="7.5" fill="#8a1240" stroke="{P}" '
              'stroke-width="3"/>' + _arcs("M13 46Q14 6 48 6t35 40", 7) + '<path d="M13 46Q14 6 48 6t35 40" fill="none" stroke="#c01650" stroke-width="2.2"/>' + _CUP),
    "pictures": ("#ff7fb0", "#ffa9cb", "#e8508a", lambda: _eye(38, 49, 1, 0, 1.12) + _arcs("M53 50q6-5 12 1M66 44l3-3M68 49l4-1.500") + _arcs("M36 64q12 11 25-2") + _CHEEKS),
    "projects": ("#a57bff", "#c7a9ff", "#7f4fe0", lambda: _eye(38, 52, 2, 0) + _eye(58, 52, -2, 0) + _arcs("M28 40l15 5M68 40l-15 5", 4.5) + _arcs("M39 68q9-6 18 0")
                 + f'<g transform="rotate(-18 74 38)"><rect x="66" y="34" width="17" height="8" rx="4" fill="#ffd8b0" stroke="{P}" stroke-width="2.2"/></g>'),
    "videos": ("#ffd23b", "#ffe98a", "#efac12", lambda: _star(35) + _star(61) + _mouth("M36 63q12 3 24 0-2 12-12 12t-12-12Z")),
    "public": ("#ff5c8a", "#ff91af", "#d93367", lambda: _eye(31, 46, 2, 0, 0.8) + _eye(43, 46, -1, 0, 0.8) + _arcs("M32 58q5 4 10 0") + _eye(56, 53, 1, 0, 0.8) + _eye(68, 53, -2, 0, 0.8)
               + _arcs("M57 65q5 4 10 0")),
    "templates": ("#ffb07c", "#ffd0ad", "#e98b4e", lambda: _eye(38, 48, 0, 3) + _eye(58, 48, 0, 3) + '<path d="M33 66h30" stroke="#3a1b60" stroke-width="3" stroke-dasharray="5 4" '
                  'stroke-linecap="round"/>'),
    "desktop": ("#22b573", "#5fd9a0", "#178f59", lambda: _arcs("M28 47h18M50 47h18", 3) + f'<path d="M29 47q0 12 8.500 12T46 47ZM50 47q0 12 8.500 12T67 47Z" fill="{P}" stroke="{P}" '
                'stroke-width="2.5" stroke-linejoin="round"/>' + '<path d="M33 49l5 6M54 49l5 6" stroke="#ffffff" stroke-width="2" stroke-linecap="round"/>' + _arcs("M39 68q10 5 17-3")),
    "home": ("#ff7f6b", "#ffa99b", "#dd5744", lambda: _arcs("M32 50q5-7 11 0M53 50q5-7 11 0") + _mouth("M36 60q12 4 24 0-2 13-12 13T36 60Z") + _CHEEKS),
    "remote": ("#0f8fd6", "#54b8ec", "#086ba3", lambda: _eye(48, 48, 0, 0, 1.5) + _arcs("M41 68q7 4 14 0")),
}


class Cartoon(Look):
    """Buttons go down when you press them, and every folder is somebody."""

    id, name = "cartoon", "Cartoon (thick outlines)"
    home, late = "Saturday Morning", "Saturday Night"
    tabs, motion = "round", "elastic"
    title_size, strip_tone, disc, sticker, slap, under = 1.0, "sky", 25, True, 0.6, 13
    key = Key("cloud", "disc", weight=2.8, shadow="line", nudge=(0, 1))  # a cloud; as fat as the outlines
    hand = Hand(w=2.7, tip="solid", bars="short")
    letters = Letters("╭─╮│╯─╰│", "✖●━", "!★✔○✖", "●", "●", "●┆", "\U000f0c71")
    shape = {"line": "line", "wide": 4, "big": "24px", "small": "99px", "hot": "marker", "on_hot": "on_marker", "paper": "surface", "bar": "bg_alt", "on": "marker", "on_on": "on_marker",
             "box": "18px", "tile": "18px", "app": "18px", "row": "99px"}
    wall = head = "sky"
    cuts = (Cut((34, 34, 38, 34), (13, 13, 20, 13)), Cut((17, 24, 17, 24), (0, 0, 4, 0)))

    parts = {
        "window": "border: 4px solid $line; border-radius: 26px 24px 28px 25px; box-shadow: 0 8px 0 $drop;",
        "header": "background: linear-gradient($sky_hi 36%, $sky 36%); color: $fg; border-bottom: 4px solid $line; box-shadow: none;",
        "side": "background: $bg_alt; color: $fg; border-right: 4px solid $line;",
        "side_header": "background: none; border-color: transparent; color: $accent;",
        "row_hover": "background: alpha($surface, 0.6); border-radius: 99px;",
        "row_on": "background: linear-gradient($rose_hi 42%, $rose 42%); color: $fg; font-weight: 700; box-shadow: inset 0 0 0 3px $line; border-radius: 99px;",
        "button": "background: linear-gradient($surface 55%, $blush 55%); color: $fg; border: 3px solid $line; border-radius: 14px; box-shadow: 0 4px 0 $line; margin-top: 0; "
                  "margin-bottom: 4px; transition: 80ms;",
        "button_hover": "background: $marker; color: $on_marker;",
        "button_down": "background: $marker; color: $on_marker; box-shadow: inset 0 4px 0 alpha($line, 0.3), 0 4px 0 $line;",
        "main": "background: $accent; color: $accent_fg; font-weight: 700;",
        "danger": "background: $red; color: $red_fg;",
        "entry": "background: $surface; color: $fg; border: 3px solid $line; border-radius: 99px; box-shadow: none; outline: none;",
        "entry_focus": "box-shadow: 0 0 0 3px $marker;",
        "menu": "background: $surface; color: $fg; border: 4px solid $line; border-radius: 24px; box-shadow: 0 7px 0 $line; padding: 8px;",
        "item": "border-radius: 99px;",
        "item_hover": "background: $marker; color: $on_marker; border-radius: 99px;",
        "rule": "background: alpha($line, 0.35); min-height: 3px;",
        "card": "background: $surface; color: $fg; border: 4px solid $line; border-radius: 22px; box-shadow: 0 5px 0 $line;",
        "tab_on": "background: $surface; color: $fg; font-weight: 700; box-shadow: inset 0 0 0 3px $line; border-radius: 99px;",
        "thing_hover": "background: alpha($surface, 0.7); border-radius: 22px;",
        "thing_on": "background: $marker; color: $on_marker; box-shadow: inset 0 0 0 3px $line; border-radius: 22px;",
        "mark": "background: $surface; border: 3px solid $line; box-shadow: none;",
        "mark_on": "background: $accent; color: $accent_fg; border: 3px solid $line; box-shadow: none;",
        "switch": "background: $surface; border: 3px solid $line; box-shadow: none;",
        "switch_on": "background: $grass;",
        "knob": "background: $marker; box-shadow: 0 0 0 3px $line; outline: none;",
        "trough": "background: $surface; box-shadow: inset 0 0 0 2px $line; border-radius: 99px;",
        "fill": "background: $accent; box-shadow: inset 0 0 0 2px $line; border-radius: 99px;",
        "tip": "background: $marker; color: $on_marker; border: 3px solid $line; border-radius: 14px; box-shadow: none;",
        "toast": "background: $sky; color: $fg; border: 4px solid $line; border-radius: 99px; box-shadow: 0 5px 0 $line; font-weight: 700;",
        "control": "background: $surface; color: $fg; border: 3px solid $line; border-radius: 50%; box-shadow: none; margin: 0;",
        "control_hover": "box-shadow: inset 0 0 0 2px $surface;",
        "close": "background: $cherry; color: $fg;", "max": "background: $grass; color: $fg;", "min": "background: $marker; color: $on_marker;",
        "bar": "background: $bg_alt; color: $fg; border: 4px solid $line; border-radius: 22px; box-shadow: 0 5px 0 $line;",
    }
    more4 = f"""{SMALL}
{arrow("$surface", "4px solid $line")}
{controls(18)}
{WC}:not(:hover) > image {{ color: transparent; }}
@keyframes lr-squash {{ 25% {{ transform: scale(1.12, 0.84); }} 55% {{ transform: scale(0.92, 1.12); }} 78% {{ transform: scale(1.04, 0.96); }} }}
gridview > child:hover picture, gridview > child:hover image {{ animation: lr-squash 0.5s; transform-origin: 50% 100%; }}"""

    def tones(self, t: Tones, c: dict[str, str], dark: bool) -> None:
        sky, loud = c["accent2"], 0.62 if dark else 1.0  # at night the same paint is quieter
        t.update(line=c["border"] if C.contrast(c["border"], c["bg"]) > 2.2 or dark and C.luminance(c["border"]) < C.luminance(c["bg"]) else C.mix(c["border"], c["fg"], 0.35), drop=C.mix(c["border"], "#000000", 0.4),
                 sky=C.lit(sky, 0.31 if dark else 0.72, loud), sky_hi=C.lit(sky, 0.38 if dark else 0.83, loud), rose=C.lit(c["accent"], 0.37 if dark else 0.79, loud),
                 rose_hi=C.lit(c["accent"], 0.45 if dark else 0.86, loud), blush=C.mix(c["surface"], c["accent"], 0.12), grass=C.lit(c["green"], 0.36 if dark else 0.6),
                 cherry=C.lit(c["red"], 0.42 if dark else 0.67))

    def faces(self, t: Tones, disc: Callable[..., str]) -> tuple[dict[str, str], str]:
        return {"": disc(t["surface"], t["line"]), ".close": disc(t["cherry"], t["line"]), ".maximize": disc(t["grass"], t["line"]),
                ".minimize": disc(t["marker"], t["line"]) + f" color: {t['on_marker']};", ":hover": disc(t["surface"], t["line"])}, t["fg"]

    def frame3(self, t: Tones) -> tuple[str, int]:
        return f"0 0 0 4px {t['line']}, 0 8px 0 4px {t['drop']}", 18

    def prompt(self, nerd: bool) -> Prompt:
        cap = ("\ue0b6", "\ue0b4") if nerd else ("", "")

        def pill(text: str, col: str) -> list[Bit]:
            body = Bit(text if nerd else f" {text} ", f"on:{col}", col, True)
            return [Bit(cap[0], col), body, Bit(cap[1], col)] if nerd else [body]
        return Prompt([*pill("{user}", "blue"), Bit(" "), *pill("{dir}", "magenta")], [Bit(" "), *pill("{branch}", "green")],
                      [Bit("(•‿•)", "accent", bold=True)], [Bit("(×_×)", "red", bold=True)], pill("oops {code}", "red"))

    def bar(self, c: dict[str, str], t: Tones, dark: bool, on: Callable[[str], str]) -> Bar:
        back = c["bg_alt"]
        idle = C.mix(back, "#ffffff" if not dark else c["fg"], 0.55 if not dark else 0.16)
        return Bar(back, c["fg"], "round", [Cell("(•‿•) {session}", on(c["accent"]), c["accent"], True)],
                   [Cell("{dir}", on(c["green"]), c["green"], True), Cell("{clock}", on(c["red"]), c["red"], True)],
                   [Cell("{n} {name}", C.ensure_contrast(c["fg"], idle, 4.5), idle)], [Cell("{n} {name}", on(c["blue"]), c["blue"], True)],
                   Cell("(°o°) hey!", on(c["magenta"]), c["magenta"], True), " ", True)

    ask = "what shall we play?"
    rofi_field = "border: 3px; border-color: $line; border-radius: 99px; background-color: $sky_hi;"
    rofi_on = "border: 3px; border-color: $line;"

    def rofi_title(self) -> str:
        return "Let's go!"

    def lock(self, k: Lock) -> list[str]:
        t, plum = k.t, k.rgb(k.t["line"])
        return [k.shape(560, 210, 0, 112, k.rgb(t["drop"]), k.rgb(t["drop"]), 60, thick=0), k.shape(560, 210, 0, 122, k.rgb(t["marker"]), plum, 60, thick=8),
                k.label("$TIME", 104, plum, 0, 122, font=k.title), k.label(k.day, 22, k.rgb("#ffffff"), 0, -12, font=k.ui),
                k.field(0, -90, 360, 64, rounding=32, outer=plum, inner=k.rgb(k.c["surface"]), thick=6, font=k.ui), k.label("(•‿•)", 26, plum, 0, -168, font=k.mono)]

    def xfwm(self, b, name: str, over: bool, down: bool) -> None:
        paint = {"close": "cherry", "hide": "marker", "maximize": "grass", "maximize-toggled": "grass"}
        b.disc("line", b.r + 1.5)
        b.disc(paint.get(name, "surface"), b.r - 1.5)
        if over or down or name not in self.known:
            b.sign("line", 2.4)
        else:  # the glint of a toy
            b.use("#ffffff", 0.9)
            b.cr.arc(b.x - b.r * 0.32, b.y - b.r * 0.36, b.r * 0.2, 0, math.tau)
            b.cr.fill()

    def folder(self, what: str) -> str:
        """Every folder is somebody."""
        page = (f'<path d="M24 7q18-2 34 0 3 0 5 2l11 11q2 2 2 5 1 25-1 48 0 5-5 5-23 2-45 0-5 0-5-5-2-30-1-61 0-5 5-5Z" fill="#ffffff" stroke="{P}" stroke-width="4" stroke-linejoin="round"/>'
                f'<path d="M60 8q-1 8 0 13 7 1 15 0" fill="#ffe56b" stroke="{P}" stroke-width="3" stroke-linejoin="round"/>')
        if what == "text":
            return page + _eye(38, 42, 1, 1, .9) + _eye(56, 42, 1, 1, .9) + _arcs("M40 57q7 5 14 0") + _arcs("M31 68h34", 3)
        if what == "audio":
            return page + _arcs("M32 42q5-6 10 0M51 42q5-6 10 0") + f'<ellipse cx="46.5" cy="57" rx="6" ry="7" fill="#8a1240" stroke="{P}" stroke-width="3"/>' + _arcs("M71 47V33l9-3v13M71 47a3 3 0 1 1-1-2", 3)
        if what == "video":
            return page + '<g transform="translate(9 2) scale(.8)">' + _star(35) + _star(61) + "</g>" + _mouth("M37 58q10 3 20 0-2 11-10 11T37 58Z")
        if what == "archive":
            return page + _arcs("M31 42l9 4M63 42l-9 4") + _arcs("M30 60h34M35 56v8M41 56v8M47 56v8M53 56v8M59 56v8", 2.6)
        if what == "program":
            return page + _eye(38, 44, 2, 0, .9) + _eye(56, 44, 2, 0, .9) + f'<circle cx="47" cy="62" r="7" fill="#7ed957" stroke="{P}" stroke-width="3"/>' + _arcs("M47 58v4l3 2", 2.2)
        if what == "image":
            return (f'<path d="M14 13q34-3 68 0 6 1 6 7 2 22 0 45-1 6-7 7-33 3-66 0-6-1-7-7-2-23 0-45 0-6 6-7Z" fill="#ff8a2b" stroke="{P}" stroke-width="4"/>'
                    f'<path d="M20 23q28-2 56 0 2 0 2 2 1 17 0 36 0 2-2 2-28 2-56 0-2 0-2-2-1-18 0-36 0-2 2-2Z" fill="#8fdcff" stroke="{P}" stroke-width="3"/>'
                    f'<circle cx="62" cy="34" r="6" fill="#ffef7a" stroke="{P}" stroke-width="2.5"/><path d="M19 58q12-20 24-8 8-9 34 9l-1 4q-28 2-56 0Z" fill="#7ed957" stroke="{P}" '
                    'stroke-width="3" stroke-linejoin="round"/>')
        if what.startswith("trash"):
            full = what.endswith("full")
            lid = (f'<path d="M26 27q-9-7-3-14 5-7 12-2 3-9 13-7 8 2 8 8 9-3 13 4 3 7-4 12Z" fill="#ffffff" stroke="{P}" stroke-width="4" stroke-linejoin="round"/>' + _arcs("M36 16q5 1 6 6M58 15q-4 2-4 6", 2.6)
                   if full else f'<g transform="rotate(-9 48 20)"><path d="M41 13q1-7 7-7t7 7" fill="none" stroke="{P}" stroke-width="4"/><path d="M19 14h58q5 0 5 5t-5 5H19q-5 0-5-5t5-5Z" '
                   f'fill="#b9a2e0" stroke="{P}" stroke-width="4"/></g>')
            face = _arcs("M34 48q5-6 11 0M52 48q5-6 11 0") + _mouth("M36 59q12 4 24 0-2 13-12 13T36 59Z") if full else _eye(39, 49, 0, 2) + _eye(57, 49, 0, 2) + _arcs("M42 67q6-5 12 0")
            return (f'{lid}<path d="M20 30q28-3 56 0l-4 43q-1 6-7 7-17 2-34 0-6-1-7-7Z" fill="#a57bff" stroke="{P}" stroke-width="4" stroke-linejoin="round"/>'
                    f'<path d="M23 34q25-3 50 0l-.8 7Q48 38 23.700 42Z" fill="#c7a9ff"/>{face}')
        base, hi, lo, face_ = FACE[what]
        front = "M12 27Q48 23 84 27q7 1 7 8 1 18-1 36-1 7-8 8-34 3-68 0-7-1-8-8-2-18-1-36 0-7 7-8Z"
        return (f'<clipPath id="s"><path d="{front}"/></clipPath><path d="M9 40Q7 26 10 15q1-5 7-5 9-1 17 0 4 0 6 4l3 6q20-1 38 1 6 1 6 7v12Z" fill="{lo}" stroke="{P}" stroke-width="4" '
                f'stroke-linejoin="round"/><path d="{front}" fill="{base}"/><g clip-path="url(#s)"><path d="M0 20h96v14Q48 27 3 38Z" fill="{hi}"/><path d="M0 84V72q48 9 96-2v14Z" fill="{lo}"/></g>'
                f'<path d="{front}" fill="none" stroke="{P}" stroke-width="4" stroke-linejoin="round"/>{face_()}')

    def app(self, cr: cairo.Context, s: cairo.ImageSurface, t: Callable[[str], str], seed: int) -> None:
        """The logo is somebody: thick outline, boots, and a glove that waves."""
        line, white, boot = t("#3a1b60"), t("#ffffff"), t(["#ff5b8a", "#ff8a2b", "#58c9ff", "#7ed957"][seed % 4])
        size, w = 128, s.get_width()
        x, y = (S - size) / 2 + 2, 10
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        left = -1 if seed % 2 else 1
        # legs and arms first: they come from behind
        for i, foot in enumerate((-1, 1)):
            fx = S / 2 + foot * 26
            cr.move_to(fx, y + size - 14)
            cr.curve_to(fx + foot * 2, y + size + 6, fx - foot * 4, y + size + 12, fx + foot * 1, S - 24)
            use(cr, line)
            cr.set_line_width(10)
            cr.stroke()
            cr.save()
            cr.translate(fx + foot * 6, S - 20)
            cr.scale(foot, 1)
            cr.move_to(-13, 9)
            cr.curve_to(-15, -13, 0, -14, 6, -8)
            cr.curve_to(20, -8, 24, 4, 21, 9)
            cr.close_path()
            cr.restore()
            use(cr, boot)
            cr.fill_preserve()
            use(cr, line)
            cr.set_line_width(7)
            cr.stroke()
        k = size / w
        cr.save()
        cr.translate(x - 2, y)
        cr.scale(k, k)
        spread(cr, s, 0, 7 / k, 9 / k, line)
        spread(cr, s, 0, 0, 9 / k, line)
        spread(cr, s, 0, 0, 3.2 / k, white)
        body, b = surface(w, w)
        put(b, s, 0, 0)
        b.set_operator(cairo.OPERATOR_ATOP)  # cel paint: louder colours, one band of shade, one of light
        b.set_operator(cairo.OPERATOR_OVERLAY)
        b.set_source_rgba(0.62, 0.62, 0.62, 0.45)
        b.mask_surface(s)
        b.set_operator(cairo.OPERATOR_ATOP)
        b.arc(w * 0.42, w * 0.36, w * 0.66, 0, math.tau)
        b.rectangle(w, 0, -w, w)
        b.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        use(b, line, 0.24)
        b.fill()
        b.save()
        b.translate(w * 0.5, w * 0.5)
        b.rotate(-0.72)
        rounded(b, -w * 0.22, -w * 0.45, w * 0.44, w * 0.075, w * 0.037)
        b.restore()
        use(b, "#ffffff", 0.78)
        b.fill()
        put(cr, body, 0, 0)
        cr.restore()
        # the glove
        hx, hy = S / 2 + left * (size / 2 + 13), y + size * 0.42
        cr.move_to(S / 2 + left * (size / 2 - 2), y + size * 0.66)
        cr.curve_to(hx + left * 2, y + size * 0.72, hx + left * 4, hy + 24, hx, hy + 10)
        use(cr, line)
        cr.set_line_width(9)
        cr.stroke()
        for dx, dy, r in ((-7, -7, 6.5), (0, -11, 6.5), (7, -7, 6.5), (0, 1, 11)):
            cr.arc(hx + dx, hy + dy, r + 4.5, 0, math.tau)
            cr.fill()
        use(cr, white)
        for dx, dy, r in ((-7, -7, 5), (0, -11, 5), (7, -7, 5), (0, 1, 9)):
            cr.arc(hx + dx, hy + dy, r, 0, math.tau)
            cr.fill()

    def plate(self, t: Tones, fill: str, bar: bool) -> str:
        line, r, wide, drop = t["line"], 16 if bar else 28, 3.5 if bar else 4, 4 if bar else 7
        low = N - drop
        shine = C.mix(fill, "#ffffff", 0.5)
        inner = r - wide
        return (f'<path d="{box(0, 0, N, N, (r,) * 4)}" fill="{line}"/><path d="{box(wide, wide, N - wide, low - wide, (inner,) * 4)}" fill="{C.mix(fill, line, 0.12)}"/>'
                f'<path d="{box(wide, wide, N - wide, low - wide - (3 if bar else 5), (inner,) * 4)}" fill="{fill}"/>'
                + (f'<path d="M{wide + 5} {r + 1}A{inner - 4} {inner - 4} 0 0 1 {r + 1} {wide + 5}" fill="none" stroke="{shine}" stroke-width="{3 if bar else 4}" stroke-linecap="round"/>'))
