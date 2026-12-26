"""A machine room in 1979: every folder is a terminal that shows what it is for, logos glow in phosphor, and the title bar is punched tape."""

from __future__ import annotations

import colorsys
import math
from typing import Callable

import cairo

from ....core import color as C
from ....core.scenes.bits import dots, pixels
from ....core.scenes.ink import Ink, dice
from .. import art
from ..kit import dress, locked
from ..look import Bar, Bit, Cell, Cut, Hand, Key, Letters, Lock, Look, Nine, Prompt, Strip, Tones
from ..shapes import N
from ..signs import FILES
from ..stamp import S, own_colour, surface
from ..widgets import arrow, controls

GREEN, AMBER, CYAN, PINK, WHITE, RED = "#4aff5c", "#ffb52e", "#4fe3e1", "#ff7ab8", "#d4ffd4", "#ff6a55"
GLASS, INK, BEIGE, BEIGE2, BEIGE3, GREY, GREY2, OLIVE, OLIVE2, COAL, COAL2, SHEET, BAND = "#07130a", "#0a0f0a", "#d8cfb4", "#b3a884", "#ece5cf", "#9aa39a", "#737d74", "#6d7a55", "#4f5a3c", "#333b34", "#232924", "#f3f8ee", "#bfe3c0"
CASES = {"beige": (BEIGE, BEIGE2, BEIGE3), "grey": (GREY, GREY2, "#bcc4bb"), "olive": (OLIVE, OLIVE2, "#8d9a72"), "coal": (COAL, COAL2, "#4d574e")}
# what is on the screens, 15 squares wide and 11 high
PICTURE = {
    "folder": ".####........../#....#........./#.....########./#.............#/#.............#/#..#...........#/#...#..........#/#..#....####...#/#..............#/#..............#/.##############.",
    "documents": "###############/.............../##########...../.............../#############../.............../#######......../.............../############.../.............../####...........",
    "download": "......###....../......###....../......###....../......###....../..###########../...#########.../....#######..../.....#####...../......###....../#......#......#/###############",
    "music": ".....##########/.....##########/.....#........#/.....#........#/.....#........#/.....#........#/.....#......###/.....#.....####/..####.....####/.#####......##./.#####.........",
    "pictures": "###############/#.............#/#..........##.#/#..........##.#/#....#........#/#...###.......#/#..#####...#..#/#.#######.###.#/##############/###############/###############",
    "videos": "###############/#.#.#.#.#.#.#.#/#.............#/#....##.......#/#....####.....#/#....######...#/#....####.....#/#....##.......#/#.............#/#.#.#.#.#.#.#.#/###############",
    "projects": ".......####..../......####...../.....####....../....####......./...#########.../..........###../.......####..../......###....../.....###......./....##........./...#...........",
    "public": "..........####./..........####./........######./.......#..####./.####.#......../.#####........./.####.#......../.......#..####./........######./..........####./..........####.",
    "templates": "...........##../..........####./.........####.#/........####.../.......####..../......####...../.....####....../....####......./...####......../..###........../..#............",
    "desktop": "###############/#.............#/#.##..........#/#.#.#.........#/#.##..####....#/#.............#/#.............#/###############/......###....../......###....../...#########...",
    "home": ".......#......./......###....../.....#####...../....#######..../...#########.../..###########../.#############./...###...###.../...###...###.../...###...###.../...###...###...",
    "remote": ".....#####...../...##..#..##.../..#...#.#...#../.#...#...#...#./.#############./.#...#...#...#./.#############./.#...#...#...#./..#...#.#...#../...##..#..##.../.....#####.....",
}
# (phosphor, case, what is special about this machine)
MACHINE = {"folder": (GREEN, "beige", "keys"), "documents": (WHITE, "grey", "keys"), "download": (CYAN, "olive", "dish"), "music": (AMBER, "coal", "keys"), "pictures": (PINK, "beige", "disk"), "videos": (RED, "coal", "ears"),
           "projects": (AMBER, "olive", "keys"), "public": (GREEN, "grey", "dish"), "templates": (CYAN, "beige", "disk"), "desktop": (WHITE, "coal", "keys"), "home": (AMBER, "beige", "ears"), "remote": (GREEN, "olive", "dish")}
# "HELLO WORLD " as a teleprinter punches it (ITA2, lowest bit at the top)
TAPE = (0x14, 0x01, 0x12, 0x12, 0x18, 0x04, 0x13, 0x18, 0x0A, 0x12, 0x09, 0x04)


class Phosphor(Look):
    """What is a folder here? A terminal that is switched on. What is an app? A picture of forty lines. What is a line? A row of squares."""

    id, name = "phosphor", "Machine room (terminals, pixels, punched tape)"
    home, late = "Phosphor-Grid", "Phosphor-Grid (Light)"
    title_size, disc, knob = 1.5, 20, 24
    key = Key("box", trim="brackets", line="hot", weight=2)  # [ ] on a terminal; pixels
    hand = Hand("pixels", 1.6, False, tip="solid", dot="square")
    letters = Letters("▗▄▖▌▘▀▝▐", "×▪▁", "!▶■▫×", "▶", "▪", "█░", "\U000f018d")
    tabs, motion = "separator", "retro"
    shape = {"line": "line", "wide": 2, "big": "0px", "small": "0px", "hot": "hot", "on_hot": "on_hot", "paper": "bg_alt", "bar": "bg_alt"}
    cuts = (Cut((28, 28, 28, 28), (18, 16, 18, 16)), Cut((14, 28, 14, 28), (0, 0, 0, 0)))
    keep = frozenset({BEIGE, BEIGE2, BEIGE3, GREY, GREY2, COAL, COAL2, OLIVE, OLIVE2, SHEET, INK})
    parts = dress("0", "0", "2px solid $line", row_on="background: $hot; color: $on_hot; font-weight: 700; border-radius: 0;", main="background: $hot; color: $on_hot; font-weight: 700; border: none; box-shadow: 4px 4px 0 alpha($hot, 0.28);",
                  button_hover="background: $hot; color: $on_hot; border-color: $hot;", menu="background: $bg_alt; color: $fg; border: 2px solid $hot; border-radius: 0; box-shadow: 6px 6px 0 alpha($night, 0.5); padding: 8px;", item="border-radius: 0;",
                  rule="background: repeating-linear-gradient(90deg, $line, $line 4px, alpha($line, 0) 4px, alpha($line, 0) 8px); min-height: 2px;", switch="background: $well; border: 2px solid $line; border-radius: 0; box-shadow: none;", knob="background: $fg; box-shadow: none; outline: none; border-radius: 0;",
                  trough="background: $well; box-shadow: inset 0 0 0 1px $line; border-radius: 0;", fill="background: repeating-linear-gradient(90deg, $hot, $hot 6px, alpha($hot, 0.25) 6px, alpha($hot, 0.25) 8px); border-radius: 0;", mark="background: $well; border: 2px solid $line; border-radius: 0; box-shadow: none;",
                  mark_on="background: $hot; color: $on_hot; border: 2px solid $hot; border-radius: 0; box-shadow: none;", tab_on="background: $hot; color: $on_hot; font-weight: 700; box-shadow: none; border-radius: 0;", tip="background: $hot; color: $on_hot; border: none; border-radius: 0; box-shadow: none; font-weight: 700;",
                  bar="background: $bg_alt; color: $fg; border: 2px solid $line; border-radius: 0; box-shadow: none;")
    more4 = f"""{arrow("$bg_alt", "2px solid $hot")}
.sidebar-pane .title {{ color: $hotlit; }}
gridview {{ background: repeating-linear-gradient(0deg, alpha($night, 0.13), alpha($night, 0.13) 1px, alpha($night, 0) 1px, alpha($night, 0) 3px), repeating-linear-gradient(0deg, alpha($hot, 0.055), alpha($hot, 0.055) 1px, alpha($hot, 0) 1px, alpha($hot, 0) 32px), repeating-linear-gradient(90deg, alpha($hot, 0.055), alpha($hot, 0.055) 1px, alpha($hot, 0) 1px, alpha($hot, 0) 32px), $bg; }}
{controls(24)}"""

    def tones(self, t: Tones, c: dict[str, str], dark: bool) -> None:
        hot, ink = c["accent"], "#061008"
        t.update(hot=hot, on_hot=C.best_fg(hot, "#ffffff", ink), hotlit=C.ensure_contrast(hot, c["bg_alt"], 4.6), line=C.mix(c["border"], hot, 0.38), case=C.mix(c["surface"], c["fg"], 0.13) if dark else BEIGE, case_lo="#0c110c" if dark else "#a89d7a", case_hi=C.mix(c["surface"], c["fg"], 0.36) if dark else "#f3eddb",
                 amberlit=C.ensure_contrast(c["yellow"], c["bg"], 4.6), cyanlit=C.ensure_contrast(c["cyan"], c["bg"], 4.6), tape=C.mix(c["bg"], hot, 0.72) if dark else "#cfe6c4", glass="#07130a", well=C.mix(c["bg_alt"], "#000000", 0.4) if dark else "#ffffff")

    # ------------------------------------------------------------- pictures
    def window(self, t: Tones) -> Nine:
        """The case around the tube: a ruler for eighty columns, four screws, and light on its inner edge."""
        n, e = 128, 12
        surf, k = art.sheet(n, n)
        case, lo, hi, hot = t["case"], t["case_lo"], t["case_hi"], t["hot"]
        k.box(0, 0, n, n, 7).fill(lo)
        k.box(1, 1, n - 2, n - 2, 6).fill(hi)
        k.box(1, 2.4, n - 2, n - 3.4, 6).fill(case)
        for turn in range(4):
            with k.at(n / 2, n / 2, turn=turn * math.pi / 2):
                for i in range(16):
                    k.box(-32 + i * 4 - 0.4, -n / 2 + 4.6, 0.8, 4 if i % 8 == 0 else 2.6 if i % 4 == 0 else 1.6).fill(lo if turn in (0, 2) else C.mix(lo, case, 0.35))
        for x, y in ((8, 8), (n - 8, 8), (8, n - 8), (n - 8, n - 8)):
            k.dot(x, y, 3.4).fill(lo)
            k.dot(x, y - 0.3, 2.5).fill(hi)
            with k.at(x, y - 0.3, turn=x + y):
                k.line(-1.9, 0, 1.9, 0).stroke(lo, 0.9)
        k.box(22, n - 8.6, 6, 3).fill(hot)  # it is on
        k.box(e - 2, e - 2, n - 2 * e + 4, n - 2 * e + 4, 4).fill("#050805")
        k.box(e - 0.6, e - 0.6, n - 2 * e + 1.2, n - 2 * e + 1.2, 3).stroke(hot, 1.1)
        art.hole(k, e, e, n - 2 * e, n - 2 * e)
        return Nine(art.png(surf), (64, 64, 64, 64), (32, 32, 32, 32), "round")

    inset = (12, 12, 12, 12)

    def strip(self, t: Tones) -> Strip:
        """Paper tape. Whoever can read it is greeted."""
        step, h = 9, 23
        w = step * len(TAPE) * 2
        surf, k = art.sheet(w, h)
        k.box(0, 0, w, h).fill(t["bg"])
        k.box(0, 0, w, 19.5).fill(C.mix(t["tape"], "#000000", 0.45))
        k.box(0, 0, w, 18.4).fill(t["tape"])
        hole = C.mix(t["bg"], "#000000", 0.35) if C.is_dark(t["bg"]) else "#4a5a48"
        for i in range(len(TAPE) * 2):
            x, code = (i + 0.5) * step, TAPE[i % len(TAPE)]
            for bit in range(5):
                y = 2.7 + bit * 3 + (1.4 if bit > 1 else 0)
                if code >> bit & 1:
                    k.dot(x, y, 1.32).fill(hole)
            k.dot(x, 7.6, 0.62).fill(hole)
        return Strip(art.png(surf), w, h)

    def control(self, t: Tones, name: str, over: bool = False) -> bytes:
        """Twelve by twelve squares each: the mains switch, a window, and the cursor."""
        n = self.knob
        surf, k = art.sheet(n, n)
        col = {"close": t["red"], "max": t["hot"], "min": t["yellow"]}[name]
        face = "#07130a"
        k.svg(pixels(".##########./" + "############/" * 10 + ".##########.", 0, 0, 2)).fill(col if over else C.mix(col, face, 0.45))
        k.svg(pixels("............/.##########./" + ".##########./" * 9 + "............", 0, 0, 2)).fill(face if not over else C.mix(col, face, 0.82))
        art_ = {"close": "............/............/.....##...../...#.##.#.../..#..##..#../..#..##..#../..#..##..#../..#......#../...#....#.../....####..../............/............",
                "max": "............/............/............/..########../..########../..#......#../..#......#../..#......#../..########../............/............/............",
                "min": "............/............/............/............/............/............/............/............/...######.../...######.../............/............"}[name]
        if over:
            art_ = {"close": "............/............/..##....##../..###..###../...######.../....####..../....####..../...######.../..###..###../..##....##../............/............",
                    "max": "............/............/..########../..########../..########../..#......#../..#......#../..#......#../..#......#../..########../............/............",
                    "min": "............/............/............/............/............/..########../..########../............/............/............/............/............"}[name]
        k.glow(n / 2, n / 2, 9, col, 0.45)
        k.svg(pixels(art_, 0, 0, 2)).fill(C.mix(col, "#ffffff", 0.45 if over else 0.1))
        return art.png(surf)

    def plate(self, t: Tones, fill: str, bar: bool) -> str:
        """A box made of characters: double corners, single sides."""
        hot, line = t["hot"], t["line"]
        if bar:
            ends = "".join(f'<g transform="translate({x} {y}) scale({a} {b})"><path d="M0 0H20V3H3V12H0Z" fill="{hot}"/><path d="M6 6H14V9H9V12H6Z" fill="{hot}" opacity=".55"/></g>' for x, y, a, b in ((0, 0, 1, 1), (N, 0, -1, 1), (0, N, 1, -1), (N, N, -1, -1)))
            return f'<path d="M0 0H{N}V{N}H0Z" fill="{fill}"/><path d="M1 1H{N - 1}V{N - 1}H1Z" fill="none" stroke="{line}" stroke-width="2"/>{ends}'
        ends = "".join(f'<g transform="translate({x} {y}) scale({a} {b})"><path d="M0 0H28V3H3V28H0Z" fill="{hot}"/><path d="M7 7H25V10H10V25H7Z" fill="{hot}"/><path d="M13 13H17V17H13Z" fill="{t["yellow"]}"/></g>' for x, y, a, b in ((0, 0, 1, 1), (N, 0, -1, 1), (0, N, 1, -1), (N, N, -1, -1)))
        return f'<path d="M0 0H{N}V{N}H0Z" fill="{fill}"/><path d="M1.500 1.500H{N - 1.5}V{N - 1.5}H1.500Z" fill="none" stroke="{line}" stroke-width="3"/>{ends}'

    # ------------------------------------------------------------- GTK 3, Xfwm4
    def gtk3(self, p, t: Tones) -> None:
        p["header"] += f" border-bottom: 4px solid {t['hot']};"

    def faces(self, t: Tones, disc: Callable[..., str]) -> tuple[dict[str, str], str]:
        face = "#07130a"
        square = " border-radius: 0;"
        return {"": disc(t["yellow"], face) + square, ".close": disc(t["red"], face) + square, ".maximize": disc(t["hot"], face) + square, ":hover": disc(t["fg"], t["bg"]) + f" color: {t['bg']};{square}"}, face

    def frame3(self, t: Tones) -> tuple[str, int]:
        return f"0 0 0 2px {t['hot']}, 0 0 0 8px {t['case']}, 0 0 0 9px {t['case_lo']}, 8px 10px 0 8px alpha(#000000, 0.25)", 0

    def xfwm(self, b, name: str, over: bool, down: bool) -> None:
        if name in self.known:
            b.sign({"close": "red", "hide": "yellow"}.get(name, "hot"), 3 if over or down else 2.2)
        else:
            b.sign("fg", 1.8)

    # ---------------------------------------------------------------- icons
    def folder(self, what: str) -> str:
        if what in FILES:
            return self._medium(what)
        if what.startswith("trash"):
            return self._bin(what.endswith("full"))
        glow, kind, extra = MACHINE[what]
        base, low, high = CASES[kind]
        behind = {"dish": f'<path d="M76 -5C90 -3 95 9 88 19Z" fill="{high}" stroke="{INK}" stroke-width="1.400"/><path d="M82 7L92 -3" stroke="{INK}" stroke-width="1.800"/><circle cx="92" cy="-3" r="2.200" fill="{glow}"/><path d="M80 9L72 20" stroke="{INK}" stroke-width="3"/>',
                  "ears": f'<path d="M46 6L28 -5M50 6L70 -5" stroke="{INK}" stroke-width="3.400" stroke-linecap="round"/><path d="M46 6L28 -5M50 6L70 -5" stroke="{GREY}" stroke-width="1.500" stroke-linecap="round"/>'}.get(extra, "")
        case = (f'<path d="M12 4H84Q89 4 89 9V60Q89 64 85 65L82 70H14L11 65Q7 64 7 60V9Q7 4 12 4Z" fill="{base}" stroke="{INK}" stroke-width="1.800" stroke-linejoin="round"/><path d="M12 5.400H84Q87.500 5.400 87.500 9" fill="none" stroke="{high}" stroke-width="1.600"/><path d="M9 57V60Q9 63 12 63H84Q87 63 87 60V57Z" fill="{low}"/>')
        x1 = 70 if extra == "disk" else 82
        glass = f'<path d="M18 9H{x1 - 4}Q{x1} 9 {x1} 13V52Q{x1} 56 {x1 - 4} 56H18Q14 56 14 52V13Q14 9 18 9Z" fill="{low}" stroke="{INK}" stroke-width="1"/><path d="M20 12.500Q{(14 + x1) / 2} 10.500 {x1 - 6} 12.500 {x1 - 3} 13 {x1 - 3.2} 17 {x1 - 2} 32 {x1 - 3.2} 48 {x1 - 3} 52 {x1 - 6} 52.500 {(14 + x1) / 2} 54.500 20 52.500 17 52 17.200 48 16 32 17.200 17 17 13 20 12.500Z" fill="{GLASS}"/>'
        u = 2.9 if extra != "disk" else 2.7
        px, py = (14 + x1) / 2 - 7.5 * u, 32.5 - 5.5 * u
        shape = pixels(PICTURE[what], px, py, u)
        shown = f'<path d="{shape}" fill="{glow}" opacity=".28" stroke="{glow}" stroke-width="3.400" stroke-linejoin="round"/><path d="{shape}" fill="{C.mix(glow, "#ffffff", .18)}"/>'
        lines = "".join(f"M16.500 {y:.1f}H{x1 - 2.5}" for y in (14 + i * 2.9 for i in range(14)))
        shine = f'<path d="{lines}" stroke="{GLASS}" stroke-width=".7" opacity=".45"/><path d="M21 17Q23 15 30 14.800L22 27Q20 21 21 17Z" fill="#ffffff" opacity=".16"/>'
        slot = f'<path d="M74 12H85V28H74ZM74 32H85V48H74Z" fill="{INK}"/><path d="M75.500 19.500h8M75.500 39.500h8" stroke="{GREY}" stroke-width="1.700"/><path d="M75.500 25h2.500M75.500 45h2.500" stroke="{RED}" stroke-width="1.700"/>' if extra == "disk" else ""
        lamp = f'<path d="M77 58.500h5v3h-5z" fill="{glow}"/><path d="M14 60h14" stroke="{INK}" stroke-width="1.700" opacity=".6"/>'
        keys = "".join(f"M{10 + i * 6.4 + j * 1.2:.1f} {72.4 + j * 3.2:.1f}h4.600v2.200h-4.600z" for j in range(2) for i in range(12))
        board = f'<path d="M7 70H89L93 79H3Z" fill="{low}" stroke="{INK}" stroke-width="1.600" stroke-linejoin="round"/><path d="{keys}" fill="{high}"/>'
        return f"{behind}{case}{glass}{shown}{shine}{slot}{lamp}{board}"

    @staticmethod
    def _medium(what: str) -> str:
        """Everything a file has been written on."""
        line = f'stroke="{INK}" stroke-width="1.500" stroke-linejoin="round"'
        if what == "archive":  # five inches and a quarter
            return (f'<path d="M15 4H81V79H15Z" fill="{COAL}" {line}/><path d="M22 8H58V26H22Z" fill="{SHEET}"/><path d="M26 13h26M26 18h18" stroke="{GREY2}" stroke-width="2"/><path d="M22 8H58V11H22Z" fill="{AMBER}"/><circle cx="48" cy="47" r="12.500" fill="{INK}" stroke="{GREY2}" stroke-width="1"/><circle cx="48" cy="47" r="7" fill="{COAL2}" stroke="{AMBER}" stroke-width="1.800"/>'
                    f'<path d="M44.500 62H51.500V75H44.500Z" fill="{INK}" stroke="{GREY2}" stroke-width="1"/><circle cx="66" cy="42" r="2.200" fill="{INK}"/><path d="M81 18h-5v7h5z" fill="{INK}"/>')
        if what == "audio":  # loads in twenty minutes
            return (f'<path d="M7 16H89V70H7Z" fill="{BEIGE}" {line}/><path d="M13 21H83V52H13Z" fill="{SHEET}" stroke="{INK}" stroke-width="1"/><path d="M13 21H83V27H13Z" fill="{RED}"/><path d="M26 33H70V48H26Z" fill="{INK}"/>' + "".join(f'<circle cx="{x}" cy="40.500" r="5.800" fill="{SHEET}"/><circle cx="{x}" cy="40.500" r="2.400" fill="{INK}"/>' for x in (34, 62))
                    + f'<path d="M41 36h14v9h-14z" fill="{COAL}"/><path d="M22 70L26 57H70L74 70Z" fill="{BEIGE2}" stroke="{INK}" stroke-width="1.200"/><circle cx="35" cy="64.500" r="1.800" fill="{INK}"/><circle cx="61" cy="64.500" r="1.800" fill="{INK}"/><path d="M19 24h20" stroke="{SHEET}" stroke-width="1.800"/>')
        if what == "program":  # one card of four hundred. Do not drop them
            roll = dice(80)
            holes = "".join(f"M{15 + i * 4.1:.1f} {20 + int(roll() * 11) * 5}h2.300v3.600h-2.300z" for i in range(17) for _ in range(2 if roll() < .7 else 1))
            return f'<path d="M20 9H88V79H8V21Z" fill="{BEIGE3}" {line}/><path d="M12 14l9-3" stroke="{INK}" stroke-width="0"/><path d="{holes}" fill="{INK}"/><path d="M24 14h58" stroke="{GREY2}" stroke-width="1.600" stroke-dasharray="2.400 1.700"/>'
        paper = (f'<path d="M14 3H82V79H14Z" fill="{SHEET}" {line}/>' + "".join(f'<path d="M22 {8 + i * 14}H74V{15 + i * 14}H22Z" fill="{BAND}"/>' for i in range(5)) + "".join(f'<circle cx="{x}" cy="{9 + i * 9.4:.1f}" r="1.700" fill="{GREY2}"/>' for x in (18, 78) for i in range(8))
                 + f'<path d="M22 3V79M74 3V79" stroke="{GREY2}" stroke-width=".8" stroke-dasharray="1.500 1.500"/>')
        if what == "text":
            return paper + f'<path d="M27 11.500h30M27 18.500h40M27 25.500h22M27 32.500h36M27 39.500h40M27 46.500h12M27 53.500h33M27 60.500h40M27 67.500h20" stroke="{INK}" stroke-width="3" stroke-dasharray="6 1.500 3.500 1.500 8 1.500"/>'
        if what == "image":  # a photograph, printed on a machine for numbers
            rocket = "......#....../.....###...../.....###...../....#####..../....#.#.#..../....#####..../....#####..../...#######.../..#########../..#..###..#../.....#.#...../....#.#.#..../......#......"
            return paper + f'<path d="{pixels(rocket, 25.2, 14, 3.5)}" fill="{INK}"/><path d="M28 67.500h26" stroke="{INK}" stroke-width="3" stroke-dasharray="6 1.500 3.500 1.500"/>'
        return paper + f'<path d="M25 15H71V60H25Z" fill="{INK}"/><path d="{pixels("##......./####...../######.../########./######.../####...../##.......", 34, 24, 3.9)}" fill="{GREEN}"/><path d="M28 67.500h34" stroke="{INK}" stroke-width="3" stroke-dasharray="3 1.500"/>'

    @staticmethod
    def _bin(full: bool) -> str:
        paper = (f'<path d="M20 26L14 2 30 8 34 -5 50 5 62 -4 66 9 82 3 77 26Z" fill="{SHEET}" stroke="{INK}" stroke-width="1.500" stroke-linejoin="round"/><path d="M18 12l14 4 4 10h-15zM40 0l9 6-3 20h-8zM60 4l5 7-4 15h-8zM78 10l-10 6 0 10h9z" fill="{BAND}"/>' if full else "")
        mesh = "".join(f"M{22 + i * 6.5:.1f} 30L{25 + i * 5.7:.1f} 76" for i in range(9)) + "".join(f"M{20.5 + j * .8:.1f} {38 + j * 9}H{75.5 - j * .8:.1f}" for j in range(5))
        return f'{paper}<path d="M18 26H78L72 77Q71.700 79 69 79H27Q24.300 79 24 77Z" fill="{COAL}" stroke="{INK}" stroke-width="1.600"/><path d="{mesh}" stroke="{GREEN if not full else AMBER}" stroke-width="1.500" fill="none" opacity=".8"/><path d="M14 22H82V28H14Z" fill="{GREY}" stroke="{INK}" stroke-width="1.500"/>'

    def app(self, cr: cairo.Context, s: cairo.ImageSurface, t: Callable[[str], str], seed: int) -> None:
        """Forty lines, one phosphor. Which one, the logo decides: the fox is amber on every screen of the world."""
        k = Ink(cr, type("T", (), {"of": staticmethod(t)})(), keep=self.keep)  # type: ignore[arg-type]
        h, light, sat = colorsys.rgb_to_hls(*C.to_rgbf(own_colour(s, "#d4ffd4")))
        deg = h * 360
        glow = t(WHITE if sat < 0.18 or light > 0.93 else RED if deg < 13 or deg > 345 else AMBER if deg < 62 else GREEN if deg < 165 else CYAN if deg < 255 else PINK)
        base, low, high = CASES[("beige", "coal", "grey", "beige", "olive")[seed % 5]]
        k.box(10, 14, 172, 166, 20).fill("#000000", 0.35)
        k.box(10, 10, 172, 166, 20).fill(base)
        k.box(12.5, 12.5, 167, 161, 18).stroke(high, 3)
        k.box(10, 10, 172, 166, 20).stroke(INK, 3)
        k.box(20, 19, 152, 128, 15).fill(low)
        glass = "M34 26C70 22 122 22 158 26C164 27 166 30 166 36C168 66 168 100 166 130C166 136 164 139 158 140C122 144 70 144 34 140C28 139 26 136 26 130C24 100 24 66 26 36C26 30 28 27 34 26Z"
        k.svg(glass).fill(GLASS)
        k.svg(glass)
        with k.inside():
            cr.set_source_rgba(*C.to_rgbf(C.mix(GLASS, glow, 0.10)), 1)
            cr.paint()
            n, u = 38, 2.9  # how many squares the logo has, and how large they are
            small, f = surface(n, n)
            f.scale(n / s.get_width(), n / s.get_height())
            f.set_source_surface(s, 0, 0)
            f.get_source().set_filter(cairo.FILTER_BEST)
            f.paint()
            small.flush()
            data, stride = bytes(small.get_data()), small.get_stride()
            lum = {}
            for y in range(n):
                for x in range(n):
                    b, g, r, a = data[y * stride + x * 4:y * stride + x * 4 + 4]
                    if a > 88:
                        lum[x, y] = (0.30 * r + 0.55 * g + 0.15 * b) / a
            if lum:
                order = sorted(lum.values())
                lo, hi = order[len(order) // 50], order[-1 - len(order) // 50]
                span = max(hi - lo, 0.12)
                steps: dict[int, list[tuple[int, int]]] = {}
                for (x, y), v in lum.items():
                    q = min(1.0, max(0.0, (v - lo) / span))
                    steps.setdefault(round(q * 4 + (0.24 if (x + y) % 2 else -0.24)), []).append((x, y))  # between two steps, a chequerboard
                x0, y0 = S / 2 - n * u / 2, 83 - n * u / 2
                for (x, y) in lum:
                    cr.rectangle(x0 + x * u - 2, y0 + y * u - 2, u + 4, u + 4)
                cr.set_source_rgba(*C.to_rgbf(glow), 0.17)
                cr.fill()
                for q, at in steps.items():
                    q = min(4, max(0, q))
                    cr.set_source_rgb(*C.to_rgbf(C.mix(C.mix(GLASS, glow, (0.36, 0.60, 0.82, 1.0, 1.0)[q]), "#ffffff", (0, 0, 0.04, 0.16, 0.55)[q])))
                    for x, y in at:
                        cr.rectangle(x0 + x * u, y0 + y * u, u - 0.35, u - 0.35)
                    cr.fill()
            for y in range(24, 144, 3):
                cr.rectangle(20, y, 152, 1)
            cr.set_source_rgba(0, 0, 0, 0.13)
            cr.fill()
            cr.set_source_rgba(1, 1, 1, 0.09)
            k.svg("M26 30L92 24C66 56 46 96 38 142L20 142Z")
            cr.fill()
        k.svg(glass).stroke(INK, 2.4)
        d, long = dots(("ON", "RUN", "TTY", "CRT", "I/O")[seed % 5], 30, 154, 2.6)
        k.svg(d).fill(INK, 0.75)
        for i in range(5):
            k.box(92 + i * 9, 153, 4.4, 14, 1).fill(INK, 0.55)
        k.box(146, 153, 18, 14, 2).fill(INK)
        k.box(149, 156, 12, 8).fill(glow)

    # ---------------------------------------------------------------- words
    def prompt(self, nerd: bool) -> Prompt:
        return Prompt([Bit("10 ", "muted"), Bit("{dir}", "hotlit", bold=True)], [Bit(" : ", "muted"), Bit("{branch}", "cyanlit")],
                      [Bit("20 ", "muted"), Bit("❯", "hotlit", bold=True)], [Bit("20 ", "muted"), Bit("❯", "red", bold=True)], [Bit("?ERROR {code}", "red")])

    def bar(self, c: dict[str, str], t: Tones, dark: bool, on: Callable[[str], str]) -> Bar:
        back = c["bg_alt"]
        dim = C.ensure_contrast(c["muted"], back, 4.5)
        return Bar(back, dim, "pixel", [Cell(" {session} ", t["on_hot"], t["hot"], True)],
                   [Cell("JOBS {windows} ", dim), Cell(" {dir} ", c["fg"], c["surface"]), Cell(" {clock} ", on(c["yellow"]), c["yellow"], True)],
                   [Cell(" {n} {name} ", dim)], [Cell(" RUN {n} {name} ", t["on_hot"], t["hot"], True)], Cell(" ESC ", on(c["red"]), c["red"], True), " ")

    ask, rofi_size = "PRESS PLAY ON TAPE", 26
    rofi_field = "border: 2px; border-color: $hot; background-color: $well;"
    rofi_on = "border: 0 0 0 8px; border-color: $yellow;"

    def rofi_title(self) -> str:
        return "DIRECTORY"

    def lock(self, k: Lock) -> list[str]:
        t = k.t
        lines = [k.shape(596, 1, 0, y, k.rgb(t["hot"], 0.10), k.rgb(t["hot"], 0), 0, thick=0) for y in range(-110, 200, 24)]
        return [*locked(k, t["yellow"], t["hot"], k.c["bg_alt"], 0, "LOGIN:", 3), *lines]
