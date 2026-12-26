"""Fumetti: an Italian pocket comic. Ink, paper, and one yellow."""

from __future__ import annotations

import math
from typing import Callable

import cairo

from ....core import color as C
from .. import art
from ..look import Bar, Bit, Cell, Cut, Hand, Key, Letters, Lock, Look, Prompt, Tones, narrator
from ..shapes import N, wavy
from ..signs import FILES, ON_PAPER, SIGN, SOLID, notes
from ..stamp import S, is_tile, put, ramp, spread, use
from ..widgets import SMALL, arrow, controls


INK = "#17151a"
WOBBLY = "26px 30px 28px 24px / 28px 24px 30px 26px"


class Fumetti(Look):
    """Panels, balloons and captions; what is chosen is marked in yellow."""

    id, name = "fumetti", "Fumetti (ink and captions)"
    home, late = "Fumetti", "Fumetti Night"
    tabs, motion = "separator", "snappy"
    title_size, strip_tone, disc, sticker = 1.5, "paper", 27, True
    key = Key("balloon", "wobble", weight=2, nudge=(0, -2), field="marker")  # a speech balloon, and a caption for the path; the pen of the frame
    hand = Hand("shaky", 1.9, tip="arrow")
    letters = Letters("┏━┓┃┛━┗┃", "✖■▬", "!✶✔…✖", "▶", "•", "█░", "\uf075")
    shape = {"line": "ink", "wide": 3, "big": "26px 30px 28px 24px", "small": "14px 16px 13px 15px", "hot": "ink", "on_hot": "paper", "paper": "paper", "bar": "paper",
             "on": "marker", "on_on": "on_marker", "tile": "16px 19px 15px 18px"}
    cuts = (Cut((16, 16, 16, 16), (15, 14, 15, 14)), Cut((12, 12, 12, 12), (0, 0, 0, 0)))

    parts = {
        "window": "border: 12px solid $ink; border-image: $frame 24 / 12px stretch; border-radius: 0; box-shadow: none;",
        "header": "background: $paper; color: $ink; border-bottom: 3px solid $ink; box-shadow: none;",
        "side": "background: $margin; color: $on_margin;",
        "side_header": "background: none; border-color: transparent; color: $marker;",
        "row_hover": "background: none; box-shadow: inset 0 0 0 2px currentColor;",
        "row_on": "background: $marker; color: $on_marker; font-weight: 700; box-shadow: none; border-radius: 3px;",
        "button": "background: $paper; color: $ink; border: 2px solid $ink; border-radius: 17px 19px 16px 18px / 16px 18px 17px 19px; box-shadow: none;",
        "button_hover": "background: $marker; color: $on_marker;",
        "button_down": "background: $ink; color: $paper;",
        "main": "background: $accent; color: $accent_fg; border: 2px solid $ink; font-weight: 700;",
        "danger": "background: $red; color: $red_fg; border: 2px solid $ink;",
        "entry": "background: $paper; color: $ink; border: 2px solid $ink; border-radius: 18px 22px 20px 16px / 16px 15px 18px 17px; box-shadow: none; outline: none;",
        "entry_focus": "box-shadow: inset 0 -4px 0 $marker;",
        "menu": f"background: $paper; color: $ink; border: 3px solid $ink; border-radius: {WOBBLY}; box-shadow: none; padding: 9px 8px;",
        "item": "border-radius: 13px;",
        "item_hover": "background: $ink; color: $paper; border-radius: 13px;",
        "rule": "background: $ink; min-height: 2px;",
        "card": "background: $paper; color: $ink; border: 3px solid $ink; border-radius: 3px; box-shadow: 5px 5px 0 $dots;",
        "tab_on": "background: $marker; color: $on_marker; font-weight: 700; box-shadow: inset 0 0 0 2px $ink; border-radius: 2px;",
        "thing_hover": "background: $paper; box-shadow: inset 0 0 0 2px $ink; border-radius: 2px;",
        "thing_on": "background: $ink; color: $paper; border-radius: 2px;",
        "mark": "background: $paper; border: 2px solid $ink; box-shadow: none;",
        "mark_on": "background: $ink; color: $marker; border: 2px solid $ink; box-shadow: none;",
        "switch": "background: $paper; border: 2px solid $ink; box-shadow: none;",
        "switch_on": "background: $marker;",
        "knob": "background: $ink; box-shadow: none; outline: none;",
        "trough": "background: $paper; box-shadow: inset 0 0 0 2px $ink;",
        "fill": "background: $ink;",
        "tip": "background: $marker; color: $on_marker; border: 2px solid $ink; border-radius: 1px; box-shadow: none; font-weight: 700;",
        "toast": "background: $marker; color: $on_marker; border: 3px solid $ink; border-radius: 1px; box-shadow: none; font-weight: 700;",
        "control": "background: $paper; color: $ink; border: 2px solid $ink; border-radius: 50%; box-shadow: none;",
        "control_hover": "background: $ink; color: $paper;",
        "close": "background: $accent; color: $accent_fg;",
        "bar": "background: $paper; color: $ink; border: 3px solid $ink; border-radius: 3px; box-shadow: none;",
    }
    more4 = f"""{SMALL}
{arrow("$paper", "3px solid $ink")}
.sidebar-pane .title {{ color: $marker; }}
.sidebar-pane headerbar button {{ box-shadow: 0 0 0 1px $on_margin; }}
gridview {{ background: linear-gradient(200deg, $paper 40%, alpha($paper, 0) 95%), radial-gradient(circle, $dots 1px, alpha($ink, 0) 1.6px) 0 0 / 8px 8px, $paper; }}
{controls(22)}"""

    def tones(self, t: Tones, c: dict[str, str], dark: bool) -> None:
        t.update(ink=c["fg"], paper=c["surface"], dots=C.rgba(c["fg"], 0.2), margin=c["bg_alt"] if dark else c["fg"], on_margin=c["fg"] if dark else c["surface"])

    def pictures(self, t: Tones) -> dict[str, str]:
        return {"frame": art.pen_frame(t["ink"], t["paper"])}

    def faces(self, t: Tones, disc: Callable[..., str]) -> tuple[dict[str, str], str]:
        return {"": disc(t["paper"], t["ink"]), ".close": disc(t["accent"], t["ink"]) + f" color: {t['accent_fg']};",
                ":hover": disc(t["ink"], t["ink"]) + f" color: {t['paper']};"}, t["ink"]

    def frame3(self, t: Tones) -> tuple[str, int]:
        return f"0 0 0 3px {t['ink']}, 0 0 0 7px {t['paper']}, 0 0 0 9px {t['ink']}", 0

    def prompt(self, nerd: bool) -> Prompt:
        return Prompt([Bit(f" {narrator()} {{dir}}… ", "on_marker", "marker", True)], [Bit(" "), Bit("{branch}", "cyan")],
                      [Bit("❯", "red", bold=True)], [Bit("❯", "red", bold=True)], [Bit(" {noise} {code} ", "accent_fg", "accent", True)])

    def bar(self, c: dict[str, str], t: Tones, dark: bool, on: Callable[[str], str]) -> Bar:
        """A strip of comic: the number of the issue is the day of the year."""
        back, ink, paper, mark = (c["bg_alt"], c["bg"], c["fg"], t["marker"]) if dark else (t["ink"], t["ink"], t["paper"], t["marker"])
        grey = C.mix(back, paper, 0.26)
        return Bar(back, paper, "slant", [Cell(" N. {day} ", t["on_marker"], mark, True), Cell("", paper, paper), Cell(" {session} ", c["accent_fg"], c["accent"], True), Cell("", paper, paper)],
                   [Cell(" {dir} ", C.ensure_contrast(paper, grey, 4.5), grey), Cell("", paper, paper), Cell(" {clock} ", t["on_marker"], mark, True)],
                   [Cell(" {n} {name} ", C.mix(paper, back, 0.15))], [Cell(" {n} {name} ", ink, paper, True)], Cell(" SBAM! ", c["accent_fg"], c["accent"], True))

    ask, rofi_size = "who goes there?", 26
    rofi_head = "text-color: $on_marker; background-color: $marker; border: 2px; border-color: $line; padding: 4px 12px;"
    rofi_field = "border: 2px; border-color: $line; border-radius: 18px 22px 20px 16px; background-color: $paper;"

    def rofi_title(self) -> str:
        return narrator().split(",")[0] + "…"

    def lock(self, k: Lock) -> list[str]:
        """A caption, a panel, a balloon."""
        ink, mark = k.rgb(k.c["fg"]), k.rgb(k.t["marker"])
        return [k.shape(620, 330, 0, 30, k.paper, ink, 4, thick=6), k.shape(300, 56, -160, 195, mark, ink, 2, thick=4),
                k.label(f'cmd[update:60000] echo "{narrator().split(",")[0]}, $(date +"%d %B")…"', 17, k.rgb(k.t["on_marker"]), -160, 195, font=k.ui),
                k.label("$TIME", 130, ink, 0, 60, font=k.title), k.field(0, -78, 360, 58, rounding=26, outer=ink, inner=k.paper, thick=4, font=k.ui)]

    def xfwm(self, b, name: str, over: bool, down: bool) -> None:
        fill = "accent" if name == "close" else "paper"
        b.disc("ink", b.r + 1.2)
        b.disc("ink" if over or down else fill, b.r - 0.9)
        b.sign("paper" if over or down else "accent_fg" if name == "close" else "ink", 2)

    def folder(self, what: str) -> str:
        """A yellow cover, a black spine, shade made of pen strokes."""
        paper = (f'<path d="M22 6 62 5 77 20 75 79 21 78Z" fill="#ffffff" stroke="{INK}" stroke-width="3.6" stroke-linejoin="round"/>'
                 f'<path d="M62 5 61 21 77 20Z" fill="{INK}" stroke="{INK}" stroke-width="2" stroke-linejoin="round"/>')
        if what == "text":
            return paper + (f'<path d="M31 33h34M31 42.500h36M31 52h31M31 61.500h34M31 70h16" stroke="{INK}" stroke-width="2.2" stroke-linecap="round"/>'
                            '<path d="M30 23h20" stroke="#c4122b" stroke-width="5"/>')
        if what == "image":
            return (f'<path d="M10 13 87 11 86 73 11 74Z" fill="{INK}"/><path d="M16 19 81 17 80 67 17 68Z" fill="#ffffff"/>'
                    f'<circle cx="62" cy="32" r="9" fill="#ffd21f" stroke="{INK}" stroke-width="2.2"/><path d="M17 68 33 40 45 56 55 46 80 67Z" fill="{INK}"/>'
                    f'<path d="M22 26h16M22 31h10" stroke="{INK}" stroke-width="2"/>')
        if what in FILES:
            sign = ON_PAPER[what]
            y = 0 if what == "archive" else -4
            return paper + (f'<g transform="translate(0 {y})"><path d="{sign}" fill="{INK if what == "video" else "none"}" stroke="{INK}" stroke-width="5" '
                            f'stroke-linejoin="round" stroke-linecap="round"/>{notes(INK) if what == "audio" else ""}</g>'
                            + ('<path d="M42 56h12v12H42Z" fill="#ffd21f" stroke="#17151a" stroke-width="3"/>' if what == "archive" else ""))
        if what.startswith("trash"):
            hatch = "".join(f"M{58 + i * 4} 76l{1 + i * .3} {-10 - i * 5}" for i in range(4))
            full = (f'<path d="M30 27 24 14l10 2 6-10 7 8 9-6 3 9 11-1-7 11Z" fill="#ffffff" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>'
                    f'<path d="M36 18l6 6M50 16l-3 7M60 20l-6 5" stroke="{INK}" stroke-width="1.8"/>') if what.endswith("full") else ""
            return (f'{full}<path d="M21 28 76 26.500 71 78.500 27 79Z" fill="#ffd21f" stroke="{INK}" stroke-width="3.6" stroke-linejoin="round"/>'
                    f'<path d="M36 38l3 31M48 37.500v31.500M60 37l-2.500 32" stroke="{INK}" stroke-width="4.500" stroke-linecap="round"/><path d="{hatch}" stroke="{INK}" stroke-width="1.6"/>'
                    f'<path d="M15 21.500 82 19.500 81 28.500 16 30Z" fill="{INK}" stroke="{INK}" stroke-width="2" stroke-linejoin="round"/>'
                    + ("" if full else f'<path d="M39 20q9-11 18-.5" fill="none" stroke="{INK}" stroke-width="4"/>'))
        solid = what in SOLID
        hatch = "".join(f"M{58 + i * 4} 78l{7 + i * 1.7:.1f} {-9 - i * 2.4:.1f}" for i in range(9))
        front = "M5 32 91 28.500 87.500 75q-.3 3.500-4 3.500L13 80q-3.500 0-3.700-3.500Z"
        return (f'<clipPath id="f"><path d="{front}"/></clipPath><path d="M8 70 7 19q0-6 6-6.500l20-1q4 0 6 3l4 5.500 41-1.500q6 0 6 6L89 68Z" fill="{INK}"/>'
                f'<path d="M15 24.500 82 21l1 40-66 2Z" fill="#ffffff" stroke="{INK}" stroke-width="1.6"/><path d="M22 27.500l52-2.700" stroke="{INK}" stroke-width="1.3"/>'
                f'<path d="{front}" fill="#ffd21f" stroke="{INK}" stroke-width="3.6" stroke-linejoin="round"/>'
                f'<g clip-path="url(#f)"><path d="{hatch}" stroke="{INK}" stroke-width="1.7" stroke-linecap="round"/><path d="M12 38l66-2.700" stroke="#ffffff" stroke-width="2.6" stroke-linecap="round"/></g>'
                + (f'<path d="{SIGN[what]}" fill="{INK if solid else "none"}" stroke="{INK}" stroke-width="{2 if solid else 5 if what != "remote" else 3}" stroke-linejoin="round" stroke-linecap="round"/>' if SIGN[what] else "")
                + {"music": notes(INK), "pictures": f'<circle cx="59" cy="45" r="4" fill="{INK}"/>',
                   "public": "".join(f'<circle cx="{x}" cy="{y}" r="6" fill="{INK}"/>' for x, y in ((37, 55), (59, 45), (59, 65)))}.get(what, ""))

    def app(self, cr: cairo.Context, s: cairo.ImageSurface, t: Callable[[str], str], seed: int) -> None:
        """A panel of a comic: the logo in ink on yellow, with the dots of cheap print."""
        ink, white, yellow, red = t("#17151a"), t("#ffffff"), t("#ffd21f"), t("#c4122b")
        tile = is_tile(s)
        tilt = [(-3, 2, 2, -2), (2, -2, -2, 3), (0, 3, 3, 0)][seed % 3]
        frame = [(9, 11 + tilt[0]), (S - 9, 9 + tilt[1]), (S - 11, S - 11 + tilt[2]), (11, S - 9 + tilt[3])]

        def panel() -> None:
            cr.move_to(*frame[0])
            for p in frame[1:]:
                cr.line_to(*p)
            cr.close_path()
        cr.set_line_join(cairo.LINE_JOIN_MITER)
        panel()
        use(cr, yellow if not tile else white)
        cr.fill()
        cr.save()
        panel()
        cr.clip()
        if not tile:  # light from one side, printed in dots
            for gy in range(0, S + 10, 11):
                for gx in range(0, S + 10, 11):
                    far = (gx + gy) / (2 * S)
                    r = max(0.0, (far - 0.42) * 10)
                    if r > 0.4:
                        cr.arc(gx + (5.5 if gy // 11 % 2 else 0), gy, min(5.6, r), 0, math.tau)
                        use(cr, white)
                        cr.fill()
        size = S if tile else round(S * 0.7)
        w = s.get_width()
        art = ramp(s, 0.5, [(0, ink), (0.34, red), (0.5, yellow), (0.74, white)], hard=True, dots=True)
        if tile:
            cr.translate(S / 2, S / 2)
            cr.scale(size / w * 0.98, size / w * 0.98)
            put(cr, art, -w / 2, -w / 2)
        else:
            k = size / w
            cr.translate((S - size) / 2, (S - size) / 2)
            cr.scale(k, k)
            spread(cr, s, 0, 0, 7 / k, ink)
            spread(cr, s, 0, 0, 2.5 / k, white)
            put(cr, art, 0, 0)
        cr.restore()
        panel()
        use(cr, ink)
        cr.set_line_width(11)
        cr.stroke()

    def plate(self, t: Tones, fill: str, bar: bool) -> str:
        ink, paper = t["ink"], t["paper"]
        if bar:  # a panel cut out of the page: a white edge, a thick line
            return (f'<path d="{wavy(0.8, 0.4, 0.5)}" fill="{paper}"/><path d="{wavy(2.8, 0.4)}" fill="{ink}"/><path d="{wavy(6.2, 2.1)}" fill="{fill}"/>')
        return (f'<path d="M0 0H{N}V{N}H0Z" fill="{ink}"/><path d="M1.5 1.5H{N - 1.5}V{N - 1.5}H1.5Z" fill="{paper}"/><path d="{wavy(5.6, 0.4)}" fill="{ink}"/>'
                f'<path d="{wavy(9.4, 2.1)}" fill="{fill}"/>')
