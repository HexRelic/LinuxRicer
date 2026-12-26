"""A sound system in the middle of the street: folders are speakers, apps hang on the wall as neon signs, and the title bar shows how loud it is.

The rice Neon Riot keeps its own shell prompt and tmux bar (``state._KEPT``); the ones here are close relatives, for everybody else."""

from __future__ import annotations

import math
from typing import Callable

import cairo

from ....core import color as C
from ....core.scenes.ink import Ink, dice
from .. import art
from ..kit import dress, fit, locked, moved, sign
from ..look import Bar, Bit, Cell, Cut, Hand, Key, Letters, Lock, Look, Nine, Prompt, Strip, Tones
from ..shapes import N, box
from ..signs import FILES, ON_PAPER
from ..stamp import S, put, spread
from ..widgets import arrow, controls

CYAN, BLUE, VIOLET, PINK, LIME, SUN, ORANGE = "#08c7ff", "#257bff", "#8a6bff", "#ff4db8", "#79e981", "#ffe14d", "#ff8a3d"
WHITE, NIGHT, BOX, BOX2, BOX3, STEEL, STEEL2, BRICK = "#f4f8ff", "#050b18", "#1a2440", "#0a1020", "#2b3755", "#8fa2c8", "#4c5d85", "#16213c"
# (the tube around it, the sign, what stands on top)
STACK = {"folder": (CYAN, PINK, "handle"), "documents": (PINK, SUN, "flyers"), "download": (LIME, CYAN, "cable"), "music": (VIOLET, LIME, "phones"), "pictures": (SUN, PINK, "disco"), "videos": (PINK, CYAN, "lights"),
         "projects": (ORANGE, SUN, "cone"), "public": (CYAN, SUN, "horn"), "templates": (LIME, PINK, "marker"), "desktop": (BLUE, LIME, "decks"), "home": (SUN, ORANGE, "plant"), "remote": (VIOLET, CYAN, "mast")}


def _tube(d: str, col: str, wide: float = 3.0, more: str = "") -> str:
    """A neon tube along a line: glow, glass, gas."""
    end = f'fill="none" stroke-linecap="round" stroke-linejoin="round" {more}'
    return (f'<path d="{d}" stroke="{col}" stroke-width="{wide * 2.6:.1f}" opacity=".28" {end}/><path d="{d}" stroke="{col}" stroke-width="{wide:.1f}" {end}/><path d="{d}" stroke="{C.mix(col, "#ffffff", .72)}" stroke-width="{wide * .42:.1f}" {end}/>')


def _on_top(what: str, col: str) -> str:
    """Stands on the box: from y = -5 to 11."""
    line = f'stroke="{NIGHT}" stroke-width="1.500" stroke-linejoin="round" stroke-linecap="round"'
    if what == "flyers":
        return f'<path d="M20 -3L38 -5 40 12H22Z" fill="{SUN}" {line}/><path d="M42 -2L62 -4 63 12H43Z" fill="{WHITE}" {line}/><path d="M25 1l10-1M25.500 5l8-1M47 2h11M47 6h8" stroke="{NIGHT}" stroke-width="2.200"/>'
    if what == "cable":
        return f'<path d="M30 12C28 -2 48 -8 52 3S72 4 88 -3" fill="none" stroke="{NIGHT}" stroke-width="6"/><path d="M30 12C28 -2 48 -8 52 3S72 4 88 -3" fill="none" stroke="{LIME}" stroke-width="3"/><path d="M25 8h10v5h-10z" fill="{STEEL}" {line}/>'
    if what == "phones":
        return f'<path d="M27 12C26 -8 70 -8 69 12" fill="none" stroke="{NIGHT}" stroke-width="6.500"/><path d="M27 12C26 -8 70 -8 69 12" fill="none" stroke="{STEEL}" stroke-width="3.400"/><path d="M20 4h11v14H20q-4-7 0-14zM76 4H65v14h11q4-7 0-14z" fill="{col}" {line}/>'
    if what == "disco":
        return f'<circle cx="48" cy="4" r="10.500" fill="{STEEL}" {line}/><path d="M38 1H58M37.500 6H58.500M40 -3.500H56M43 -6Q40 4 43 14M48 -6.500V14M53 -6Q56 4 53 14" stroke="{NIGHT}" stroke-width="1" fill="none"/><path d="M43.500 -3h4v3.500h-4zM53 1.500h4V6h-4zM40 6.500h3v4h-3z" fill="{WHITE}"/><path d="M66 -4l1.500 4 4 1.500-4 1.500-1.500 4-1.500-4-4-1.500 4-1.500z" fill="{SUN}"/>'
    if what == "lights":
        return "".join(f'<path d="M{x} 11L{x + dx} -5h9L{x + 9} 11Z" fill="{c}" opacity=".45"/><path d="M{x - 1} 5h11v7h-11z" fill="{BOX3}" {line}/>' for x, dx, c in ((18, -8, CYAN), (43, 0, PINK), (68, 8, SUN)))
    if what == "cone":
        return f'<path d="M35 12L43 -5H53L61 12Z" fill="{ORANGE}" {line}/><path d="M40.500 0.500H55.500L57.500 5H38.500Z" fill="{WHITE}"/><path d="M29 9.500H67V13H29Z" fill="{ORANGE}" {line}/>'
    if what == "horn":
        return f'<path d="M34 1L58 -5V13L34 8Z" fill="{PINK}" {line}/><path d="M26 0H34V9H26Z" fill="{WHITE}" {line}/><ellipse cx="58" cy="4" rx="4" ry="9.500" fill="{C.mix(PINK, "#000000", .35)}" {line}/><path d="M67 -1l6-3M68 4h7M67 9l6 3" stroke="{SUN}" stroke-width="2.200" stroke-linecap="round"/>'
    if what == "marker":
        return f'<g transform="rotate(-9 48 4)"><path d="M20 0H58V9H20Z" fill="{PINK}" {line}/><path d="M58 -1H66V10H58Z" fill="{WHITE}" {line}/><path d="M66 1.500L74 3V6L66 7.500Z" fill="{NIGHT}"/><path d="M25 4.500h20" stroke="{WHITE}" stroke-width="2.200"/></g>'
    if what == "decks":
        return f'<path d="M16 5H80V12H16Z" fill="{BOX3}" {line}/><ellipse cx="32" cy="4.500" rx="13" ry="4.200" fill="{NIGHT}" stroke="{STEEL}" stroke-width="1"/><ellipse cx="64" cy="4.500" rx="13" ry="4.200" fill="{NIGHT}" stroke="{STEEL}" stroke-width="1"/><ellipse cx="32" cy="4.500" rx="4" ry="1.500" fill="{PINK}"/><ellipse cx="64" cy="4.500" rx="4" ry="1.500" fill="{LIME}"/><path d="M48 -3V9" stroke="{SUN}" stroke-width="2.200"/>'
    if what == "plant":
        return f'<path d="M48 8Q34 6 30 -4 44 -5 48 8ZM48 8Q62 6 66 -4 52 -5 48 8ZM48 8Q43 0 48 -6 53 0 48 8Z" fill="{LIME}" {line}/><path d="M40 7H56L54 13H42Z" fill="{ORANGE}" {line}/>'
    if what == "mast":
        return f'<path d="M48 12V-3" stroke="{NIGHT}" stroke-width="5"/><path d="M48 12V-3" stroke="{STEEL}" stroke-width="2.600"/><circle cx="48" cy="-2" r="3" fill="{PINK}" {line}/><path d="M39 -5Q35 0 39 5M57 -5Q61 0 57 5M33 -5Q27 1 33 8M63 -5Q69 1 63 8" fill="none" stroke="{CYAN}" stroke-width="2.200" stroke-linecap="round"/>'
    return f'<path d="M34 12V3Q34 0 37 0H59Q62 0 62 3V12" fill="none" stroke="{NIGHT}" stroke-width="7"/><path d="M34 12V3Q34 0 37 0H59Q62 0 62 3V12" fill="none" stroke="{STEEL}" stroke-width="3.800"/>'


class Riot(Look):
    """What is a folder here? A speaker with something to say. What is an app? A neon sign. What is a line? The truss that holds the lights."""

    id, name = "riot", "Sound system (speakers, neon, truss)"
    home, late = "Neon Riot", "Neon Riot (Light)"
    title_size, disc, knob = 1.35, 21, 24
    key = Key("plectrum", "slant", "neon", line="hot", weight=1.6, nudge=(0, -3))  # a plectrum in neon; tubes of glass
    hand = Hand("tube", 2.7, tip="chevron")
    letters = Letters("╔═╗║╝═╚║", "✕□═", "!★✓☆×", "»", "•", "█║", "\U000f140b")
    tabs, motion = "slant", "elastic"
    shape = {"line": "line", "wide": 2, "big": "10px", "small": "6px", "hot": "hot", "on_hot": "on_hot", "paper": "bg_alt", "bar": "bg_alt", "on": "pink", "on_on": "on_pink"}
    cuts = (Cut((28, 28, 28, 28), (16, 14, 16, 14)), Cut((14, 28, 16, 28), (0, 0, 0, 0)))
    parts = dress("6px", "10px", "2px solid $line", row_on="background: $hot; color: $on_hot; font-weight: 700; border-radius: 6px; box-shadow: 0 0 16px alpha($hot, 0.45);", main="background: $pink; color: $on_pink; font-weight: 700; border: none; box-shadow: 0 0 16px alpha($pink, 0.5);",
                  button_hover="background: $pick; color: $fg; border-color: $hot; box-shadow: 0 0 10px alpha($hot, 0.45);", menu="background: $bg_alt; color: $fg; border: 2px solid $hot; border-radius: 10px; box-shadow: 0 0 22px alpha($hot, 0.35); padding: 8px;", tab_on="background: $surface; color: $fg; font-weight: 700; box-shadow: inset 0 -3px 0 $pink, inset 0 -12px 14px -12px $pink; border-radius: 6px 6px 0 0;",
                  thing_on="background: alpha($hot, 0.16); color: $fg; box-shadow: inset 0 0 0 2px $hot, 0 0 18px alpha($hot, 0.35); border-radius: 10px;", switch_on="background: $pink; box-shadow: 0 0 10px alpha($pink, 0.6);", fill="background: linear-gradient(90deg, $hot, $violet 55%, $pink); border-radius: 99px;",
                  mark_on="background: $pink; color: $on_pink; border: 2px solid $pink; box-shadow: 0 0 8px alpha($pink, 0.6);", rule="background: linear-gradient(90deg, $hot, $violet, $pink); min-height: 2px;", tip="background: $sun; color: $soot; border: none; border-radius: 4px; box-shadow: none; font-weight: 700;",
                  bar="background: $bg_alt; color: $fg; border: 2px solid $hot; border-radius: 10px; box-shadow: 0 0 14px alpha($hot, 0.4);")
    more4 = f"""{arrow("$bg_alt", "2px solid $hot")}
.sidebar-pane .title {{ color: $pinklit; }}
gridview {{ background: radial-gradient(ellipse at 12% 104%, alpha($hot, 0.22), alpha($hot, 0) 46%), radial-gradient(ellipse at 92% 100%, alpha($pink, 0.18), alpha($pink, 0) 44%), radial-gradient(ellipse at 52% -8%, alpha($violet, 0.14), alpha($violet, 0) 46%), $bg; }}
{controls(24)}"""

    def tones(self, t: Tones, c: dict[str, str], dark: bool) -> None:
        hot, ink = c["accent"], "#060c1a"
        pink = "#ff4db8" if dark else "#d6267f"
        t.update(hot=hot, on_hot=C.best_fg(hot, "#ffffff", ink), hotlit=C.ensure_contrast(hot, c["bg_alt"], 4.6), pink=pink, on_pink=C.best_fg(pink, "#ffffff", ink), pinklit=C.ensure_contrast(pink, c["bg_alt"], 4.6), violet="#8a6bff" if dark else "#6a45e8", lime="#79e981" if dark else "#1f9c46", sun="#ffe14d", soot=ink,
                 orangelit=C.ensure_contrast("#e9973f", c["bg"], 4.6), greenlit=C.ensure_contrast(c["green"], c["bg"], 4.6), line=C.mix(c["border"], hot, 0.35), metal=C.mix(c["surface"], "#9fb4dc", 0.42) if dark else "#8c9cbd", metal_lo="#03070f" if dark else "#33405f", metal_hi="#cfdcf6" if dark else "#f4f7ff", back=C.mix(c["bg_alt"], "#000000", 0.35) if dark else "#cfdaf0",
                 well=C.mix(c["bg_alt"], "#000000", 0.35) if dark else "#ffffff")

    # ------------------------------------------------------------- pictures
    def window(self, t: Tones) -> Nine:
        """Stage truss, bolted at the corners, and a tube of light along its inside: cyan above, pink below."""
        n, e = 128, 13
        surf, k = art.sheet(n, n)
        lo, metal, hi = t["metal_lo"], t["metal"], t["metal_hi"]
        k.box(0, 0, n, n, 6).fill(lo)
        k.box(1, 1, n - 2, n - 2, 5).fill(t["back"])
        k.round()
        for turn in range(4):
            with k.at(n / 2, n / 2, turn=turn * math.pi / 2):
                y0, y1 = -n / 2 + 2.6, -n / 2 + 8.4
                pts = [(-60 + i * 5, y0 if i % 2 else y1) for i in range(25)]
                k.poly(*pts, close=False).stroke(lo, 2.8)
                k.poly(*pts, close=False).stroke(metal, 1.5)
                for y in (y0, y1):
                    k.line(-64, y, 64, y).stroke(lo, 3.2)
                    k.line(-64, y, 64, y).stroke(metal, 2)
                    k.line(-64, y - 0.4, 64, y - 0.4).stroke(hi, 0.7)
        for x, y in ((0, 0), (n, 0), (0, n), (n, n)):
            cx, cy = x + (6.4 if x == 0 else -6.4), y + (6.4 if y == 0 else -6.4)
            k.box(cx - 6, cy - 6, 12, 12, 2.4).fill(lo)
            k.box(cx - 5, cy - 5, 10, 10, 1.8).fill(metal)
            k.box(cx - 5, cy - 5, 10, 1.2, 0.6).fill(hi)
            k.dot(cx, cy, 2.5).fill(lo)
            k.dot(cx, cy, 1.5).fill(t["hot"] if y == 0 else t["pink"])
        q = e - 1.3
        k.box(q - 1.3, q - 1.3, n - 2 * q + 2.6, n - 2 * q + 2.6, 4).fill(lo)
        for wide, a, white in ((4.4, 0.40, 0), (2.1, 1, 0), (0.8, 1, 0.75)):
            k.box(q, q, n - 2 * q, n - 2 * q, 3)
            k.shade(cairo.LinearGradient(0, q, 0, n - q), [(0, C.mix(t["hot"], "#ffffff", white), a), (0.28, C.mix(t["hot"], "#ffffff", white), a), (0.5, C.mix(t["violet"], "#ffffff", white), a), (0.72, C.mix(t["pink"], "#ffffff", white), a), (1, C.mix(t["pink"], "#ffffff", white), a)])
            k.c.set_line_width(wide)
            k.c.stroke()
        art.hole(k, e, e, n - 2 * e, n - 2 * e)
        return Nine(art.png(surf), (66, 66, 66, 66), (33, 33, 33, 33))

    inset = (13, 13, 13, 13)

    def strip(self, t: Tones) -> Strip:
        """How loud it is, upside down, because the speakers hang."""
        w, h, step = 336, 24, 6
        surf, k = art.sheet(w, h)
        k.box(0, 0, w, h).fill(t["bg"])
        n = w // step
        for i in range(n):
            q = i / n * math.tau
            v = 0.42 + 0.26 * math.sin(q * 3 + 0.6) + 0.20 * math.sin(q * 7 + 1.9) + 0.13 * math.sin(q * 13)
            high = max(1, round(v * 7))
            a = abs(i / n * 2 - 1)  # cyan at both ends, pink in the middle, so that it repeats
            col = C.mix(t["pink"], t["violet"], a * 2) if a < 0.5 else C.mix(t["violet"], t["hot"], a * 2 - 1)
            for j in range(high):
                k.box(i * step + 1, 3.4 + j * 2.7, step - 2, 1.8, 0.4).fill(col, 1 - 0.55 * j / 7)
            k.box(i * step + 1, 3.4 + (high + 0.5) * 2.7, step - 2, 1.2, 0.4).fill(t["sun"] if C.is_dark(t["bg"]) else t["pink"])
        k.shade(cairo.LinearGradient(0, 0, w, 0), [(0, t["hot"]), (0.25, t["violet"]), (0.5, t["pink"]), (0.75, t["violet"]), (1, t["hot"])])
        k.c.rectangle(0, 0, w, 2.2)
        k.c.fill()
        return Strip(art.png(surf), w, h)

    def control(self, t: Tones, name: str, over: bool = False) -> bytes:
        """Three pads: off, louder, quieter."""
        n = self.knob
        surf, k = art.sheet(n, n)
        k.round()
        c, ink = n / 2, "#060c1a"
        col = {"close": t["pink"], "max": t["lime"], "min": t["hot"]}[name]
        k.box(1.2, 1.2, n - 2.4, n - 2.4, 6).fill(ink)
        k.glow(c, c, 13, col, 0.85 if over else 0.40)
        k.box(3, 3, n - 6, n - 6, 4.4).fill(col if over else C.mix(col, ink, 0.76))
        k.box(3, 3, n - 6, n - 6, 4.4).stroke(col, 1.7)
        k.box(3, 3, n - 6, n - 6, 4.4).stroke(C.mix(col, "#ffffff", 0.7), 0.6)
        tone = ink if over else C.mix(col, "#ffffff", 0.55)
        q = 3.5
        if name == "close":
            k.line(c - q, c - q, c + q, c + q).line(c - q, c + q, c + q, c - q).stroke(tone, 2.4)
        elif name == "max":
            k.poly((c, c - 3.8), (c + 4.3, c + 3), (c - 4.3, c + 3)).fill(tone, keep=True)
            k.stroke(tone, 1.2)
        else:
            k.poly((c, c + 3.8), (c + 4.3, c - 3), (c - 4.3, c - 3)).fill(tone, keep=True)
            k.stroke(tone, 1.2)
        return art.png(surf)

    def plate(self, t: Tones, fill: str, bar: bool) -> str:
        hot, pink, violet, ink = t["hot"], t["pink"], t["violet"], "#060c1a"
        if bar:  # a level meter at each end: only upright things survive in a bar
            meter = "".join(f'<path d="M{5.5 + i * 4.8:.1f} 9V{N - 10}" stroke="{(hot, violet, pink)[i]}" stroke-width="3.400" stroke-linecap="round"/>' for i in range(3))
            ends = "".join(f'<g transform="translate({x} 0) scale({d} 1)"><path d="M10 0H19.500V{N}H10Q0 {N} 0 {N - 10}V10Q0 0 10 0Z" fill="{t["back"]}"/>{meter}</g>' for x, d in ((0, 1), (N, -1)))
            return f'<rect width="{N}" height="{N}" rx="10" fill="{fill}"/>{ends}<path d="M10 {N - 1.5}H{N - 10}" stroke="{hot}" stroke-width="3"/><path d="M10 .75H{N - 10}" stroke="{pink}" stroke-width="1.500"/>'
        way = f"M26 4H{N - 34}M{N - 26} 4H{N - 14}Q{N - 4} 4 {N - 4} 14V{N - 14}Q{N - 4} {N - 4} {N - 14} {N - 4}H34M26 {N - 4}H14Q4 {N - 4} 4 {N - 14}V14Q4 4 14 4H18"
        ramp = f'<linearGradient id="g" x1="0" y1="0" x2="0" y2="{N}" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="{hot}"/><stop offset=".5" stop-color="{violet}"/><stop offset="1" stop-color="{pink}"/></linearGradient>'
        ends = "".join(f'<path d="M{x - 2.2} {y - 3}h4.400v6h-4.400z" fill="{t["metal"]}" stroke="{ink}" stroke-width="1"/>' for x, y in ((18, 4), (26, 4), (N - 34, 4), (N - 26, 4), (26, N - 4), (34, N - 4)))
        return f'<defs>{ramp}</defs><rect width="{N}" height="{N}" rx="10" fill="{fill}"/><path d="{way}" fill="none" stroke="url(#g)" stroke-width="6.500" opacity=".28" stroke-linecap="round"/><path d="{way}" fill="none" stroke="url(#g)" stroke-width="2.800" stroke-linecap="round"/>{ends}'

    # ------------------------------------------------------------- GTK 3, Xfwm4
    def gtk3(self, p, t: Tones) -> None:
        p["header"] += f" border-bottom: 3px solid {t['hot']};"

    def faces(self, t: Tones, disc: Callable[..., str]) -> tuple[dict[str, str], str]:
        ink, square = "#060c1a", " border-radius: 6px;"
        return {"": disc(t["hot"], ink) + square, ".close": disc(t["pink"], ink) + f" color: {t['on_pink']};{square}", ".maximize": disc(t["lime"], ink) + square, ":hover": disc(t["sun"], ink) + square}, ink

    def frame3(self, t: Tones) -> tuple[str, int]:
        return f"0 0 0 2px {t['hot']}, 0 0 0 7px {t['metal']}, 0 0 0 8px {t['metal_lo']}, 0 0 26px 6px alpha({t['hot']}, 0.35)", 8

    def xfwm(self, b, name: str, over: bool, down: bool) -> None:
        if name in self.known:
            b.disc("#060c1a", b.r + 1)
            b.disc({"close": "pink", "hide": "hot"}.get(name, "lime"))
            b.sign("on_pink" if name == "close" else "#060c1a", 2.4 if over or down else 1.8)
        else:
            b.sign("fg", 1.6)

    # ---------------------------------------------------------------- icons
    def folder(self, what: str) -> str:
        if what in FILES:
            return self._poster(what)
        if what.startswith("trash"):
            return self._drum(what.endswith("full"))
        tube, tone, top = STACK[what]
        case = (f'<path d="M12 11H84Q90 11 90 17V73Q90 79 84 79H12Q6 79 6 73V17Q6 11 12 11Z" fill="{BOX}" stroke="{NIGHT}" stroke-width="1.800"/><path d="M12 12.500H84Q88.500 12.500 88.500 17V73Q88.500 77.500 84 77.500H12Q7.500 77.500 7.500 73V17Q7.500 12.500 12 12.500Z" fill="none" stroke="{STEEL2}" stroke-width="1.300"/>'
                + "".join(f'<path d="M0 0H11L0 11Z" transform="translate({x} {y}) scale({a} {b})" fill="{STEEL2}"/><circle cx="{x + a * 3.6}" cy="{y + b * 3.6}" r="1.200" fill="{NIGHT}"/>' for x, y, a, b in ((7, 12, 1, 1), (89, 12, -1, 1), (7, 78, 1, -1), (89, 78, -1, -1))))
        tweeters = "".join(f'<circle cx="{x}" cy="22" r="5" fill="{NIGHT}"/><circle cx="{x}" cy="22" r="3.300" fill="{BOX3}"/><circle cx="{x}" cy="22" r="1.300" fill="{STEEL}"/>' for x in (25, 71)) + f'<path d="M36 18.500H60V25.500H36Z" fill="{NIGHT}"/><path d="M39 22h18" stroke="{STEEL2}" stroke-width="4.500" stroke-dasharray="1.600 1.600"/>'
        cone = f'<circle cx="48" cy="52" r="25" fill="{NIGHT}"/><circle cx="48" cy="52" r="20.500" fill="{BOX2}"/><circle cx="48" cy="52" r="17.500" fill="none" stroke="{BOX3}" stroke-width="1.200"/><circle cx="48" cy="52" r="14" fill="none" stroke="{BOX3}" stroke-width="1"/>'
        ring = _tube("M48 28.500A23.500 23.500 0 1 1 47.900 28.500", tube, 2.8)
        if what == "folder":  # the loudest one of all has a face
            inner = _tube("M39 47L43 51M43 47L39 51M53 47L57 51M57 47L53 51M38 58Q48 66 58 58", tone, 3)
        else:
            y, k = -3, .84
            inner = f'<g opacity=".32">{moved(sign(what, tone, 12), 0, y, k)}</g>{moved(sign(what, tone, 5.6), 0, y, k)}' + (moved(sign(what, C.mix(tone, "#ffffff", .75), 2), 0, y, k) if what not in ("pictures", "projects", "videos", "public", "music") else "")
        led = f'<circle cx="80" cy="33" r="1.800" fill="{tube}"/><circle cx="80" cy="39" r="1.800" fill="{LIME}"/>'
        return f"{_on_top(top, tube)}{case}{tweeters}{cone}{ring}{inner}{led}"

    @staticmethod
    def _poster(what: str) -> str:
        """On the wall since yesterday, over the one from last week."""
        roll = dice(len(what) * 7)
        old = f'<path d="M26 8L82 4 85 70 72 74Z" fill="{STEEL2}" stroke="{NIGHT}" stroke-width="1.300"/>'
        col, tone = {"text": (SUN, NIGHT), "image": (PINK, NIGHT), "audio": (CYAN, NIGHT), "video": (VIOLET, WHITE), "archive": (ORANGE, NIGHT), "program": (NIGHT, LIME)}[what]
        page = f'<path d="M16 3L74 1 77 77 58 79 19 78Z" fill="{col}" stroke="{NIGHT}" stroke-width="1.700" stroke-linejoin="round"/>'
        dots = "".join(f'<circle cx="{22 + i * 5.2:.1f}" cy="{76 - j * 5}" r="{max(0.3, 2.3 - j * .42):.2f}" fill="{NIGHT if col != NIGHT else LIME}" opacity=".32"/>' for j in range(5) for i in range(10))
        tape = f'<path d="M36 -3L58 -4 59 5 37 6Z" fill="{WHITE}" opacity=".78"/><path d="M68 70L77 77 66 78.500Z" fill="{WHITE}" stroke="{NIGHT}" stroke-width="1.200"/>'
        if what == "text":
            return f'{old}{page}{dots}<path d="M24 11H69V24H24Z" fill="{NIGHT}"/><path d="M28 17.500H65" stroke="{SUN}" stroke-width="5" stroke-dasharray="6 2 9 2 4 2"/><path d="M25 32H68M25 40H60M25 48H68M25 56H52" stroke="{NIGHT}" stroke-width="4"/>{tape}'
        if what == "image":  # wanted: for dancing
            return f'{old}{page}{dots}<path d="M29 66C29 50 38 48 40 46V40C32 34 32 16 47 15S62 34 54 40V46C58 48 66 50 66 66Z" fill="{NIGHT}"/><path d="M31 32H63L60 41Q47 48 34 41Z" fill="{CYAN}"/><path d="M36 26.500l7 2M58 26.500l-7 2" stroke="{SUN}" stroke-width="3.400" stroke-linecap="round"/><path d="M34 36l5 7M42 34l4 10M52 34l3 9" stroke="{NIGHT}" stroke-width="1.300"/>{tape}'
        body = sign("music", tone, 6) if what == "audio" else f'<path d="{ON_PAPER[what]}" fill="{tone if what == "video" else "none"}" stroke="{tone}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>'
        spray = "".join(f'<circle cx="{30 + roll() * 36:.1f}" cy="{14 + roll() * 46:.1f}" r="{.5 + roll() * 1.3:.1f}" fill="{tone}" opacity=".6"/>' for _ in range(12))
        return f'{old}{page}{dots}{spray}<g transform="translate(-1 {2 if what == "archive" else -12})">{body}</g>{tape}'

    @staticmethod
    def _drum(full: bool) -> str:
        """Everybody meets here. ``full``: it is warm."""
        fire = f'<path d="M22 26C14 10 28 8 26 -6 40 0 40 8 45 10 44 0 50 -6 56 -10 54 2 66 6 65 14 69 12 71 8 70 3 80 10 82 20 74 28Z" fill="{ORANGE}" stroke="{NIGHT}" stroke-width="1.500"/><path d="M32 27C27 17 37 14 38 6 46 12 46 18 50 19 52 12 56 10 58 6 60 16 68 18 64 27Z" fill="{SUN}"/><path d="M41 27C40 21 46 19 48 14 52 20 56 21 54 27Z" fill="{WHITE}"/><circle cx="18" cy="2" r="1.700" fill="{SUN}"/><circle cx="84" cy="-1" r="1.500" fill="{ORANGE}"/><circle cx="76" cy="-5" r="1.300" fill="{SUN}"/>' if full else ""
        hole = "" if full else f'<ellipse cx="48" cy="22" rx="30" ry="7" fill="{NIGHT}" stroke="{STEEL}" stroke-width="2.600"/>'
        rim = f'<path d="M18 24Q48 34 78 24V30Q48 40 18 30Z" fill="{STEEL}" stroke="{NIGHT}" stroke-width="1.500"/>' if full else ""
        return (f'<path d="M18 22V72Q48 86 78 72V22Q48 34 18 22Z" fill="{BLUE}" stroke="{NIGHT}" stroke-width="1.800"/><path d="M18 40Q48 51 78 40M18 57Q48 68 78 57" fill="none" stroke="{NIGHT}" stroke-width="4"/><path d="M18 39.500Q48 50.500 78 39.500M18 56.500Q48 67.500 78 56.500" fill="none" stroke="{CYAN}" stroke-width="1.700"/>'
                f'<path d="M34 42l4 8-6 4 5 8" fill="none" stroke="{PINK}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/><path d="M58 48l5 5M63 48l-5 5M66 47l5 5M71 47l-5 5M58 59q6 5 12-1" fill="none" stroke="{SUN}" stroke-width="2.200" stroke-linecap="round"/><path d="M24 30V70" stroke="{WHITE}" stroke-width="2" opacity=".3"/>{fire}{hole}{rim}')

    def app(self, cr: cairo.Context, s: cairo.ImageSurface, t: Callable[[str], str], seed: int) -> None:
        """A sign on a wet brick wall, switched on, with paint behind it that nobody asked for."""
        roll = dice(seed)
        k = Ink(cr, type("T", (), {"of": staticmethod(t)})())  # type: ignore[arg-type]
        k.round()
        one, two = ((CYAN, PINK), (PINK, SUN), (LIME, VIOLET), (SUN, CYAN), (VIOLET, LIME), (ORANGE, CYAN))[seed % 6]
        m = S / 2
        k.box(10, 14, 172, 170, 34).fill("#000000", 0.38)
        k.box(10, 10, 172, 170, 34)
        with k.inside():
            k.use(NIGHT)
            cr.paint()
            for j in range(11):
                for i in range(-1, 6):
                    k.box(10 + i * 36 + (18 if j % 2 else 0), 11 + j * 15.6, 33.4, 13, 1.6).fill(C.mix(BRICK, STEEL2, 0.05 + 0.24 * roll()))
            a0, n = roll() * math.tau, 13
            pts = []
            for i in range(n):  # what the bucket did
                a = a0 + i / n * math.tau
                pts.append((a, 50 + roll() * 15))
            cr.new_path()
            for i in range(n):
                (a, r), (b, q) = pts[i], pts[(i + 1) % n]
                b = b if b > a else b + math.tau
                if i == 0:
                    cr.move_to(m + math.cos(a) * r, m - 1 + math.sin(a) * r)
                mid = (a + b) / 2
                cr.curve_to(m + math.cos(a + 0.12) * r * 1.13, m - 1 + math.sin(a + 0.12) * r * 1.13, m + math.cos(mid) * 41, m - 1 + math.sin(mid) * 41, m + math.cos(b) * q, m - 1 + math.sin(b) * q)
            k.fill(two, 0.92)
            for _ in range(15):
                a, r = roll() * math.tau, 64 + roll() * 30
                k.dot(m + math.cos(a) * r, m + math.sin(a) * r, 1 + roll() * 3.8).fill(two, 0.92)
            for _ in range(4):
                x, y, far = m - 36 + roll() * 72, m + 38, 14 + roll() * 34
                k.line(x, y, x, y + far).stroke(two, 4 + roll() * 2.4, 0.92)
            k.glow(m, m, 96, one, 0.36, light=True)
        k.box(10, 10, 172, 170, 34).stroke(NIGHT, 3)
        ring = seed % 3
        way = {0: lambda: k.dot(m, m - 1, 74), 1: lambda: k.box(23, 22, 146, 146, 24), 2: lambda: k.poly(*[(m + math.cos(i * math.pi / 3 + math.pi / 6) * 80, m - 1 + math.sin(i * math.pi / 3 + math.pi / 6) * 80) for i in range(6)])}[ring]
        for wide, a, white in ((17, 0.16, 0), (10.5, 0.30, 0), (5.6, 1, 0), (2.1, 1, 0.8)):
            way()
            k.stroke(C.mix(one, "#ffffff", white), wide, a)
        x0, y0 = {0: (m, m - 75), 1: (m, 22), 2: (m, m - 81)}[ring]
        for d in (-1, 1):  # its clamps
            k.box(x0 + d * 13 - 4, y0 - 6 + (6 if ring == 2 else 0), 8, 13, 2).fill(NIGHT)
            k.box(x0 + d * 13 - 2.6, y0 - 4.6 + (6 if ring == 2 else 0), 5.2, 10, 1.4).fill(STEEL)
        flat, x, y = fit(s, 82, 96, m - 1)
        for r, a in ((9, 0.12), (6, 0.22)):
            cr.push_group()
            spread(cr, flat, x, y, r, t(one), 16)
            cr.pop_group_to_source()
            cr.paint_with_alpha(a * 2)
        spread(cr, flat, x + 1.5, y + 3.5, 3.4, t(NIGHT), 16)
        spread(cr, flat, x, y, 2.7, WHITE, 18)
        put(cr, flat, x, y)

    # ---------------------------------------------------------------- words
    def prompt(self, nerd: bool) -> Prompt:
        return Prompt([Bit("┏━ ", "hotlit", bold=True), Bit("{dir}", "hotlit", bold=True)], [Bit(" on ", "muted"), Bit("{branch}", "pinklit", bold=True)],
                      [Bit("┗━", "hotlit", bold=True), Bit("❯", "orangelit", bold=True)], [Bit("┗━", "red", bold=True), Bit("❯", "red", bold=True)], [Bit("somebody pulled the plug ({code})", "red")])

    def bar(self, c: dict[str, str], t: Tones, dark: bool, on: Callable[[str], str]) -> Bar:
        back = c["bg_alt"]
        dim = C.ensure_contrast(c["muted"], back, 4.5)
        orange = "#e9973f"
        return Bar(back, dim, "point", [Cell(" {session} ", t["on_hot"], t["hot"], True)],
                   [Cell("speakers: {windows} ", dim), Cell(" {dir} ", c["fg"], c["surface"]), Cell(" {clock} ", on(c["cyan"]), c["cyan"], True)],
                   [Cell(" {n} {name} ", dim)], [Cell(" {n} {name} ", on(orange), orange, True)], Cell(" DROP ", "#060c1a", t["sun"], True), " ")

    ask, rofi_size = "what do we play?", 24
    rofi_field = "border: 2px; border-color: $hot; border-radius: 6px; background-color: $well;"
    rofi_on = "border: 0 0 0 5px; border-color: $pink; border-radius: 6px;"

    def rofi_title(self) -> str:
        return "Neon Riot"

    def lock(self, k: Lock) -> list[str]:
        t = k.t
        bars = [k.shape(12, 18 + int(70 * abs(math.sin(i * 0.9 + 0.5))), -275 + i * 22, -190, k.rgb(C.mix(t["hot"], t["pink"], i / 25)), k.rgb(t["hot"], 0), 2, thick=0) for i in range(26)]
        return [*locked(k, t["pink"], t["hot"], k.c["bg_alt"], 14, "the neighbours are asleep. for now", 3), *bars]
