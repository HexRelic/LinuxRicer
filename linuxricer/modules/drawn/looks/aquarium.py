"""The aquarium: twelve animals carry the folders, every app is a pearl in its shell, and each window is a tank with sand on the floor."""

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

INK, NAVY, FOAM, BLUE, BLUE2, AQUA, SAND, SAND2, CORAL, ORANGE, YELLOW, VIOLET, PINK, GREEN, GREEN2, GREY, GREY2 = (
    "#0b2536", "#3b5f80", "#f4fbff", "#2f8fd8", "#1c67a8", "#4fd0e0", "#f0d9a8", "#cfae74", "#ff6f61", "#ff9a3d", "#ffd35c", "#9a7bea", "#ff9ec4", "#58b978", "#2f8a5c", "#8fa9ba", "#5f7d92")


def _eye(x: float, y: float, r: float = 4.0, shut: bool = False) -> str:
    if shut:
        return f'<path d="M{x - r} {y}Q{x} {y + r} {x + r} {y}" fill="none" stroke="{INK}" stroke-width="2" stroke-linecap="round"/>'
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{INK}"/><circle cx="{x + r * .32:.1f}" cy="{y - r * .36:.1f}" r="{r * .36:.1f}" fill="#ffffff"/>'


def _animal(what: str) -> tuple[str, str, tuple[float, float, float]]:
    """The animal, the colour of the sign on it, and where the sign goes (x, y from the middle of a folder, size)."""
    s = f'stroke="{INK}" stroke-width="1.900" stroke-linejoin="round" stroke-linecap="round"'
    t = f'fill="none" stroke="{INK}" stroke-width="1.900" stroke-linecap="round" stroke-linejoin="round"'
    if what == "documents":  # a manta ray, as wide as a desk
        return (f'<path d="M48 64Q52 72 47 77T52 85" fill="none" stroke="{INK}" stroke-width="5.400" stroke-linecap="round"/><path d="M48 64Q52 72 47 77T52 85" fill="none" stroke="{BLUE}" stroke-width="2.400" stroke-linecap="round"/><path d="M41 12Q37 2 42 -3 45 4 46 10ZM55 12Q59 2 54 -3 51 4 50 10Z" fill="{BLUE2}" {s}/><path d="M48 8C57 8 62 13 65 20 78 24 93 36 97 55 84 49 72 53 62 63 56 68 52 68 48 68 44 68 40 68 34 63 24 53 12 49 -1 55 3 36 18 24 31 20 34 13 39 8 48 8Z" fill="{BLUE}" {s}/>'
                f'<path d="M10 43Q22 34 32 36M86 43Q74 34 64 36" fill="none" stroke="{AQUA}" stroke-width="3" stroke-linecap="round" opacity=".7"/>{_eye(37, 20, 3.4)}{_eye(59, 20, 3.4)}<path d="M44 26Q48 29 52 26" {t}/>', FOAM, (0, -9, .74))
    if what == "download":  # a pufferfish, filled to the brim
        spikes = "".join(f"M{48 + math.cos(a) * 31:.1f} {44 + math.sin(a) * 29:.1f}L{48 + math.cos(a + .09) * 39.5:.1f} {44 + math.sin(a + .09) * 37:.1f} {48 + math.cos(a + .18) * 31:.1f} {44 + math.sin(a + .18) * 29:.1f}Z" for a in (i * math.tau / 16 for i in range(16)))
        return (f'<path d="M78 40L94 30Q91 43 94 56Z" fill="{ORANGE}" {s}/><path d="{spikes}" fill="{YELLOW}" {s}/><ellipse cx="48" cy="44" rx="33" ry="31" fill="{YELLOW}" {s}/><path d="M17 50C20 66 34 74.500 48 74.500S76 66 79 50Q48 60 17 50Z" fill="{FOAM}"/><path d="M30 19q3 3 6 1M46 15.500q3 3 6 0M61 19q3 2 6-1" fill="none" stroke="{ORANGE}" stroke-width="3" stroke-linecap="round"/>'
                f'{_eye(29, 33, 5.4)}{_eye(65, 33, 5.4)}<ellipse cx="47" cy="37" rx="4" ry="3" fill="{CORAL}" {s}/>', INK, (0, 4, .72))
    if what == "music":  # a jellyfish, which has no bones and all the rhythm
        arms = "".join(f'<path d="M{x} 44Q{x - 6} 54 {x} 62T{x - 1} {end}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round"/>' for x, end, c, w in ((24, 80, VIOLET, 3.4), (35, 84, PINK, 5), (48, 82, VIOLET, 3.4), (61, 84, PINK, 5), (72, 80, VIOLET, 3.4)))
        return (f'{arms}<path d="M12 42C10 12 28 -2 48 -2S86 12 84 42Q80 50 74 44 68 51 61 45 55 52 48 45 41 52 35 45 28 51 22 44 16 50 12 42Z" fill="{VIOLET}" {s}/><path d="M20 26Q24 8 40 4" fill="none" stroke="{FOAM}" stroke-width="3.600" stroke-linecap="round" opacity=".7"/><path d="M14 38Q48 48 82 38" fill="none" stroke="{PINK}" stroke-width="2.600" opacity=".8"/>', FOAM, (0, -31, .74))
    if what == "pictures":  # everybody wants a photograph of this one
        return (f'<path d="M80 42L95 26Q98 42 95 60Z" fill="{ORANGE}" {s}/><path d="M36 16Q50 2 66 15L62 22H38ZM40 68Q50 80 62 70L58 64H42Z" fill="{ORANGE}" {s}/><path d="M3 44C8 24 28 13 50 14 70 15 82 28 85 43 82 58 70 71 50 72 28 73 8 63 3 44Z" fill="{ORANGE}" {s}/><path d="M25 18.500Q18 43 26 67.500L36 71Q27 44 35.500 15.500ZM66 17.500Q74 43 66 69L74.500 63Q81 43 74 23Z" fill="{FOAM}" {s}/>'
                f'{_eye(15, 38, 4)}<path d="M6 51Q11 53 14 50" {t}/>', INK, (4, -11, .74))
    if what == "videos":  # the star of every film about him
        return (f'<path d="M44 18L58 -4Q64 6 66 21Z" fill="{GREY2}" {s}/><path d="M82 36L95 12Q98 24 91 38 97 46 94 60 86 52 80 46Z" fill="{GREY2}" {s}/><path d="M2 40C10 22 32 14 52 17 70 20 80 30 88 39 78 54 62 66 40 66 34 66 26 64 20 60L25 54 14 55Q6 49 2 40Z" fill="{GREY}" {s}/><path d="M20 60C30 66 60 68 78 50 60 55 44 55 25 54Z" fill="{FOAM}"/><path d="M14 55l3.500-5 4 4.500 3.500-5 3.500 4.800 3-4.600" fill="{FOAM}" {s}/>'
                f'<path d="M44 62L38 80Q52 76 58 62Z" fill="{GREY2}" {s}/><path d="M34 34v11M38 33v13" {t}/>{_eye(20, 36, 3.4)}<path d="M15 30l9 1.500" {t}/>', FOAM, (9, -17, .60))
    if what == "projects":  # eight things at once
        arms = f'<path d="M24 52C14 56 8 50 9 42M30 60C22 72 10 72 4 64M38 64C36 78 24 82 18 77M58 64C60 78 72 82 78 77M66 60C74 72 86 72 92 64M72 52C82 56 88 50 87 42"'
        spots = "".join(f'<circle cx="{x}" cy="{y}" r="1.700" fill="{PINK}"/>' for x, y in ((9, 62), (15, 69), (81, 69), (87, 62), (28, 77), (68, 77)))
        return (f'{arms} fill="none" stroke="{INK}" stroke-width="12" stroke-linecap="round"/>{arms} fill="none" stroke="{CORAL}" stroke-width="8.400" stroke-linecap="round"/><path d="M48 -3C72 -3 82 16 77 36 74 48 74 56 66 64 58 70 38 70 30 64 22 56 22 48 19 36 14 16 24 -3 48 -3Z" fill="{CORAL}" {s}/><path d="M27 18Q30 7 41 4" fill="none" stroke="{PINK}" stroke-width="3.600" stroke-linecap="round"/>{spots}'
                f'{_eye(37, 50, 4.600)}{_eye(59, 50, 4.600)}<path d="M43 57Q48 61 53 57" {t}/>', FOAM, (0, -32, .74))
    if what == "public":  # knows everybody
        return (f'<path d="M18 40C8 48 6 58 8 66 16 62 22 58 24 50ZM78 40C88 48 90 58 88 66 80 62 74 58 72 50Z" fill="{NAVY}" {s}/><path d="M48 -4C66 -4 74 10 74 28 78 40 80 52 76 62 70 76 58 79 48 79S26 76 20 62C16 52 18 40 22 28 22 10 30 -4 48 -4Z" fill="{NAVY}" {s}/><path d="M48 24C40 10 27 14 28 27 30 33 24 40 24 52 24 68 34 75 48 75S72 68 72 52C72 40 66 33 68 27 69 14 56 10 48 24Z" fill="{FOAM}"/>'
                f'{_eye(38, 21, 3.4)}{_eye(58, 21, 3.4)}<path d="M41 27H55L48 34Z" fill="{ORANGE}" {s}/><path d="M28 78q6-6 14 0q-7 5-14 0zM54 78q8-6 14 0q-7 5-14 0z" fill="{ORANGE}" {s}/>', INK, (0, 1, .64))
    if what == "templates":  # nobody has ever drawn one right the first time
        return (f'<path d="M66 34Q84 28 86 42 82 54 68 50Z" fill="{GREEN}" {s}/><path d="M50 -2C62 -4 70 4 69 14 68 22 62 25 60 29 74 36 78 52 68 64 60 73 50 72 46 78 42 84 50 86 53 82L57 85Q48 92 39 86C30 78 38 68 36 62 26 56 22 42 32 32 34 28 34 24 32 21L14 22Q9 20 12 15L31 11C34 4 42 -1 50 -2Z" fill="{YELLOW}" {s}/><path d="M50 -2l-3-5 7 2 4-4 3 6 6 0-1 6 5 3-4 5 2 5" fill="{ORANGE}" {s}/><path d="M63 40q-4 1-6-2M69 48q-4 2-7-1M69 57q-4 1-7-2" fill="none" stroke="{ORANGE}" stroke-width="2.200" stroke-linecap="round"/>'
                f'{_eye(43, 11, 3.8)}', INK, (-1, -7, .60))
    if what == "desktop":  # sits on everything
        return (f'<path d="M20 44C6 40 0 28 4 16 2 6 12 -3 22 1L16 11 27 12Q29 24 18 28 20 36 27 39ZM76 44C90 40 96 28 92 16 94 6 84 -3 74 1L80 11 69 12Q67 24 78 28 76 36 69 39Z" fill="{CORAL}" {s}/><path d="M18 62Q8 64 5 74M24 68Q15 72 14 80M78 62Q88 64 91 74M72 68Q81 72 82 80" fill="none" stroke="{INK}" stroke-width="6.500" stroke-linecap="round"/><path d="M18 62Q8 64 5 74M24 68Q15 72 14 80M78 62Q88 64 91 74M72 68Q81 72 82 80" fill="none" stroke="{CORAL}" stroke-width="3.400" stroke-linecap="round"/>'
                f'<path d="M37 32V20M59 32V20" {t}/><circle cx="37" cy="17" r="6" fill="{FOAM}" {s}/><circle cx="59" cy="17" r="6" fill="{FOAM}" {s}/>{_eye(38, 17.500, 3)}{_eye(58, 17.500, 3)}<path d="M12 50C12 36 28 28 48 28S84 36 84 50C84 66 68 76 48 76S12 66 12 50Z" fill="{CORAL}" {s}/><path d="M20 44Q28 34 42 32.500" fill="none" stroke="{PINK}" stroke-width="3.400" stroke-linecap="round"/>', FOAM, (0, -2, .82))
    if what == "home":  # brings it along
        plates = f'<path d="M34 24L48 17 62 24 65 40 48 48 31 40ZM48 17V8M62 24L73 17M65 40L82 42M48 48V60M31 40L14 42M34 24L23 17" {t} opacity=".45"/>'
        return (f'<path d="M14 56Q2 60 3 72 14 74 24 64ZM80 57Q88 62 88 73 78 74 70 64Z" fill="{GREEN}" {s}/><path d="M76 34C84 22 97 26 97 38 96 48 86 52 78 50Z" fill="{GREEN}" {s}/>{_eye(88, 36, 3)}<path d="M88 44Q92 45 94 42" {t}/><path d="M8 57C6 26 24 6 48 6S88 26 84 57Q48 70 8 57Z" fill="{GREEN2}" {s}/>{plates}<path d="M6 55Q48 70 86 55Q90 62 82 65 48 76 12 66 3 62 6 55Z" fill="{SAND}" {s}/>', FOAM, (0, -19, .72))
    if what == "remote":  # calls from far away
        return (f'<path d="M44 14L53 -5Q62 4 62 16Z" fill="{BLUE2}" {s}/><path d="M4 54C2 50 6 46 12 45 18 22 38 10 58 14 76 18 86 34 87 54 90 60 94 64 97 72 88 72 84 70 82 68 78 72 72 74 66 72 70 66 74 62 76 58 70 48 62 46 54 48 42 52 28 58 14 57 9 57 6 56 4 54Z" fill="{AQUA}" {s}/><path d="M14 57C28 58 42 52 54 48 44 44 24 46 10 51Z" fill="{FOAM}"/><path d="M40 46L36 66Q50 60 54 46Z" fill="{BLUE2}" {s}/>{_eye(23, 41, 3)}<path d="M8 52Q16 53 22 49" {t}/><path d="M6 18q4 4 0 9M-1 14q8 8 0 17" fill="none" stroke="{BLUE}" stroke-width="2.400" stroke-linecap="round" transform="translate(4 4)"/>', INK, (3, -25, .58))
    spout = f'<path d="M36 10C36 2 30 -3 22 -2M36 10C36 0 44 -5 51 -2M36 10V-3" fill="none" stroke="{AQUA}" stroke-width="3" stroke-linecap="round"/>'
    return (f'{spout}<path d="M76 46C86 42 89 32 85 20 91 23 95 20 97 13 101 26 97 36 89 45L84 60Z" fill="{BLUE}" {s}/><path d="M4 45C4 22 26 11 48 12 72 13 86 27 88 45 90 64 70 78 46 78 20 78 4 66 4 45Z" fill="{BLUE}" {s}/><path d="M5 52C10 70 28 78 46 78 58 78 70 74 78 67 56 70 30 66 5 52Z" fill="{FOAM}"/><path d="M14 62Q34 72 60 72M22 68Q38 75 54 75.500" fill="none" stroke="{GREY}" stroke-width="1.300"/>'
            f'<path d="M5 51.500Q14 60 28 59" {t}/>{_eye(20, 44, 4)}<path d="M13 28Q22 18 34 16.500" fill="none" stroke="{AQUA}" stroke-width="3.400" stroke-linecap="round" opacity=".8"/>', FOAM, (0, 0, 0))


class Aquarium(Look):
    """What is a folder here? Somebody who swims. What is an app? A pearl. What is a line? The surface of the water."""

    id, name = "aquarium", "Aquarium (sea animals, shells, tanks)"
    home, late = "Sea Aquarium", "Sea Aquarium (Light)"
    title_size, disc, knob = 1.2, 23, 24
    key = Key("shell", "waves", "ribs", weight=1.6, nudge=(0, 1))  # a shell; waves
    hand = Hand(w=1.7, bars="wave", tip="chevron")
    letters = Letters("○─○│○─○│", "✕○-", "!◉✓○×", "◉", "◦", "┃┊", "\U000f0f01")
    tabs, motion = "round", "fluid"
    shape = {"line": "line", "wide": 2, "big": "18px", "small": "12px", "hot": "hot", "on_hot": "on_hot", "paper": "bg_alt", "bar": "bg_alt", "on": "coral", "on_on": "on_coral"}
    cuts = (Cut((30, 34, 36, 34), (16, 16, 22, 16)), Cut((15, 28, 17, 28), (0, 0, 0, 0)))
    keep = frozenset({FOAM, SAND, SAND2, CORAL, ORANGE, YELLOW, PINK, GREEN, GREEN2, GREY, GREY2, "#ffffff"})
    parts = dress("12px", "18px", "2px solid $line", header="+ background: linear-gradient(180deg, $bg_alt, $shallow);", row_on="background: $hot; color: $on_hot; font-weight: 700; border-radius: 99px;", row_hover="background: alpha($hot, 0.14); border-radius: 99px;", item_hover="background: $hot; color: $on_hot; font-weight: 700; border-radius: 99px;",
                  button="background: $surface; color: $fg; border: 2px solid $line; border-radius: 99px; box-shadow: none;", main="background: $hot; color: $on_hot; font-weight: 700; border-radius: 99px; box-shadow: inset 0 2px 0 alpha(#ffffff, 0.35);",
                  menu="background: $bg_alt; color: $fg; border: 2px solid $line; border-bottom: 7px solid $sand; border-radius: 18px; box-shadow: 0 8px 22px alpha($night, 0.4); padding: 8px;", thing_on="background: $pick; color: $fg; box-shadow: inset 0 0 0 3px $hot; border-radius: 18px;", switch_on="background: $coral;", knob="background: radial-gradient(circle at 35% 30%, #ffffff, $pearl 60%); box-shadow: 0 1px 2px alpha($night, 0.5); outline: none;",
                  mark_on="background: $coral; color: $on_coral; border: 2px solid $coral; box-shadow: none;", tip="background: $sand; color: $soot; border: none; border-radius: 12px; box-shadow: none; font-weight: 700;", fill="background: linear-gradient(90deg, $deep, $hot 70%, $foam); border-radius: 99px;",
                  bar="background: $bg_alt; color: $fg; border: 2px solid $line; border-radius: 17px; box-shadow: none;")
    more4 = f"""{arrow("$bg_alt", "2px solid $line")}
.sidebar-pane .title {{ color: $hotlit; }}
gridview {{ background: linear-gradient(104deg, alpha($foam, 0) 20%, alpha($foam, 0.07) 24%, alpha($foam, 0) 33%, alpha($foam, 0) 46%, alpha($foam, 0.055) 51%, alpha($foam, 0) 62%), radial-gradient(ellipse at 50% 112%, alpha($deep, 0.38), alpha($deep, 0) 58%), $bg; }}
{controls(24)}"""

    def tones(self, t: Tones, c: dict[str, str], dark: bool) -> None:
        ink = "#06202f"
        hot = c["accent"] if C.contrast(c["accent"], ink) >= 4.6 else C.ensure_contrast(c["accent"], "#ffffff", 4.6)
        t.update(hot=hot, on_hot=C.best_fg(hot, "#ffffff", ink), hotlit=C.ensure_contrast(hot, c["bg_alt"], 4.6), coral="#ff6f61" if dark else "#cc3a27", on_coral=C.best_fg("#ff6f61" if dark else "#cc3a27", "#ffffff", ink), corallit=C.ensure_contrast("#ff8a7a" if dark else "#cc3a27", c["bg"], 4.6), line=C.mix(c["border"], hot, 0.40), sand="#e8cf9c", soot=ink, pearl="#dfe9f5",
                 deep=C.mix(hot, "#0a3a78", 0.62), shallow=C.mix(c["bg_alt"], hot, 0.10), foam="#f4fbff", water=C.mix(c["bg_alt"], hot, 0.55), well=C.mix(c["bg_alt"], "#000000", 0.28) if dark else "#ffffff", glass=C.mix(c["border"], "#ffffff", 0.30) if dark else "#8fb8d8", edge="#04141f" if dark else "#3d6c8f")

    # ------------------------------------------------------------- pictures
    def window(self, t: Tones) -> Nine:
        """A tank: waves above, glass at the sides, sand, pebbles and something that grows below."""
        n, side, roll = 144, 38, dice(12)
        surf, k = art.sheet(n, n)
        edge, glass, sand = t["edge"], t["glass"], t["sand"]
        k.round()
        k.box(0, 0, n, n, 12).fill(edge)
        k.box(1.3, 1.3, n - 2.6, n - 2.6, 10.8).fill(glass)
        k.box(1.3, 1.3, n - 2.6, n - 2.6, 10.8)
        with k.inside():
            k.box(2.6, 0, 1.3, n).box(n - 5, 0, 1.3, n).fill("#ffffff", 0.45)
            k.box(0, 0, n, 9).fill(t["deep"])
            step = (n - 2 * side) / 4
            d = f"M{-step} 9"
            for i in range(-1, int(n / step) + 2):
                x = side + (i - 3) * step
                d += f"L{x} 9Q{x + step * .15} 3 {x + step * .5} 2.8Q{x + step * .82} 3 {x + step * .72} 6.2Q{x + step * .9} 8.6 {x + step} 9"
            k.svg(d + f"L{n + step} 12L{-step} 12Z").fill(t["water"])
            k.svg(d).stroke(t["foam"], 1.2)
            k.box(0, n - 17, n, 17).fill(sand)
            k.box(0, n - 17, n, 1.6).fill(C.mix(sand, "#ffffff", 0.5))
            for i in range(-1, 4):  # ripples and pebbles, the same after every 68
                for q, y, r, col in ((9, n - 8, 2.8, SAND2), (24, n - 5.4, 2.1, "#9fb4c0"), (37, n - 9.5, 1.7, "#ffffff"), (50, n - 6.4, 3.1, "#b9917a"), (61, n - 10.4, 1.4, SAND2)):
                    k.oval(side + (i - 1) * 68 + q, y, r, r * 0.68).fill(col)
                k.svg(f"M{side + (i - 1) * 68 + 12} {n - 12.5}Q{side + (i - 1) * 68 + 18} {n - 14.5} {side + (i - 1) * 68 + 24} {n - 12.5}").stroke(SAND2, 1)
            for x, d2 in ((0, 1), (n, -1)):
                with k.at(x, n - 6, d2, 1):
                    for q, high, col in ((3.4, 27, GREEN2), (6.0, 21, GREEN)):  # weed, along the glass
                        k.svg(f"M{q} 0C{q - 3} {-high * .35} {q + 3} {-high * .6} {q - .6} {-high}").stroke(col, 2.6)
                    for a, far in ((-1.9, 9), (-1.35, 11), (-0.8, 10), (-0.35, 8)):  # coral, along the sand
                        ex, ey = 16 + math.cos(a) * far, math.sin(a) * far
                        k.line(16, 2, ex, max(ey, -8.4)).stroke(CORAL, 2.8)
                        k.dot(ex, max(ey, -8.4), 1.9).fill(CORAL)
                    k.dot(16 + 13, 1.2, 0.1).fill(CORAL)
            for x, y, r in ((5.0, 46, 1.9), (3.4, 38, 1.2), (n - 4.6, 50, 1.6), (n - 5.2, 41, 2.2)):
                k.dot(x, y, r).stroke("#ffffff", 0.8, 0.9)
        k.box(7.4, 8.4, n - 14.8, n - 24.6, 5).fill(edge)
        art.hole(k, 8.4, 9.4, n - 16.8, n - 26.6)
        roll()
        return Nine(art.png(surf), (60, 76, 76, 76), (30, 38, 38, 38), "round")

    inset = (10, 9, 17, 9)

    def strip(self, t: Tones) -> Strip:
        """Three rows of waves, one fin, and somebody small who has not seen it."""
        w, h = 288, 26
        surf, k = art.sheet(w, h)
        k.box(0, 0, w, h).fill(t["bg"])
        k.round()

        def row(y: float, step: float, at: float, col: str, foam: float) -> None:
            n = round(w / step)
            d = f"M{-step * 2} 0"
            for i in range(-2, n + 2):
                x = i * step + at
                d += f"L{x} {y - 3}Q{x + step * .18} {y + 3.4} {x + step * .52} {y + 3.2}Q{x + step * .86} {y + 2.8} {x + step * .76} {y - .8}Q{x + step * .92} {y - 2.6} {x + step} {y - 3}"
            k.svg(d + f"L{w + step * 2} 0Z").fill(col)
            k.svg(d).stroke(t["foam"], 1.1, foam)
        row(19, 36, 10, C.mix(t["bg"], t["hot"], 0.32), 0.35)
        with k.at(186, 11.5):  # upside down, as the whole sea is
            k.svg("M-9 0C-5 1 -1 5 1 9.500C4 7 5 3 5 0Z").fill(t["deep"])
            k.svg("M-9 0C-5 1 -1 5 1 9.500").stroke(t["foam"], 0.8, 0.7)
        row(13.4, 24, 0, C.mix(t["bg"], t["hot"], 0.60), 0.55)
        with k.at(222, 21.6):
            k.svg("M-5 0Q0 -4 5 0Q0 4 -5 0ZM4 0L8 -3L8 3Z").fill(ORANGE)
            k.svg("M-1 -2.3Q.4 0 -1 2.3").stroke("#ffffff", 1.1)
            k.dot(-3, -0.4, 0.8).fill(INK)
        for x, y, r in ((214, 19, 0.9), (211.5, 21.4, 0.6), (60, 22.6, 1.1), (64, 20.4, 0.7), (120, 23, 0.9)):
            k.dot(x, y, r).stroke(t["hot"], 0.7, 0.9)
        row(7, 18, 6, t["hot"], 0.95)
        k.box(0, 0, w, 2).fill(t["deep"])
        return Strip(art.png(surf), w, h)

    def control(self, t: Tones, name: str, over: bool = False) -> bytes:
        """A starfish, a sand dollar, and a puffer that takes it personally."""
        n = self.knob
        surf, k = art.sheet(n, n)
        k.round()
        c = n / 2
        if name == "close":
            col = "#ff4f45" if over else CORAL
            pts = []
            for i in range(10):
                a, r = -math.pi / 2 + i * math.pi / 5 + (0.16 if over else 0), 10.2 if i % 2 == 0 else 4.9
                pts.append((c + math.cos(a) * r, c + 0.7 + math.sin(a) * r))
            k.poly(*pts).stroke(INK, 5)
            k.poly(*pts).fill(INK)
            k.poly(*pts).stroke(col, 2.6)
            k.poly(*pts).fill(col)
            if over:
                k.line(c - 2.7, c - 2, c + 2.7, c + 3.4).line(c - 2.7, c + 3.4, c + 2.7, c - 2).stroke("#ffffff", 2)
            else:
                for i in range(5):
                    a = -math.pi / 2 + i * math.tau / 5
                    for r in (3.4, 6.2):
                        k.dot(c + math.cos(a) * r, c + 0.7 + math.sin(a) * r, 0.75).fill("#ffd3c4")
                k.dot(c, c + 0.7, 0.9).fill("#ffd3c4")
        elif name == "max":
            k.dot(c, c, 10).fill(INK)
            k.dot(c, c, 8.8).fill(SAND if not over else "#fff3d6")
            if over:
                k.box(c - 3.4, c - 3.4, 6.8, 6.8, 1).stroke(INK, 1.8)
            else:
                for i in range(5):
                    with k.at(c, c, turn=i * math.tau / 5):
                        k.svg("M0 -1.4Q-2.500 -4.400 0 -7Q2.500 -4.400 0 -1.4Z").stroke("#a9834d", 1.05)
                k.dot(c, c, 0.9).fill("#a9834d")
        else:
            r = 8.2 if over else 6.4
            k.svg(f"M{c + r - 1} {c}L{c + r + 3.4} {c - 3.4}L{c + r + 3.4} {c + 3.4}Z" if not over else f"M{c} {c}L{c} {c}Z").fill(INK)
            if over:
                for i in range(12):
                    a = i / 12 * math.tau
                    k.poly((c + math.cos(a - 0.17) * r, c + math.sin(a - 0.17) * r), (c + math.cos(a) * 11.6, c + math.sin(a) * 11.6), (c + math.cos(a + 0.17) * r, c + math.sin(a + 0.17) * r)).fill(INK)
            k.dot(c, c, r + 1.2).fill(INK)
            k.dot(c, c, r).fill(YELLOW)
            k.c.new_path()
            k.c.arc(c, c, r, 0.35, math.pi - 0.35)
            k.c.close_path()
            k.fill(FOAM)
            if over:
                k.line(c - 3.4, c + 2.4, c + 3.4, c + 2.4).stroke(INK, 1.8)
                for d in (-1, 1):
                    k.dot(c + d * 3.6, c - 2.4, 1.9).fill(FOAM)
                    k.dot(c + d * 3.6, c - 2.4, 1).fill(INK)
            else:
                k.dot(c - 3, c - 1.6, 1.4).fill(INK)
                k.dot(c - 2.6, c - 2, 0.5).fill("#ffffff")
                k.dot(c - 5.6, c + 0.8, 0.9).fill(CORAL)
        return art.png(surf)

    def plate(self, t: Tones, fill: str, bar: bool) -> str:
        line, hot, sand, foam = t["line"], t["hot"], t["sand"], t["foam"]
        if bar:  # a tube of water, seen from the side
            r = 15
            ends = "".join(f'<circle cx="{x}" cy="{y}" r="{q}" fill="none" stroke="{hot}" stroke-width="1.300"/>' for x, y, q in ((9, 11, 2.2), (14.5, 7.5, 1.4), (18.5, 11, 1), (N - 9, 11.5, 1.7), (N - 15, 8.5, 2.6), (N - 20, 12.5, 1.1)))
            return (f'<path d="{box(0, 0, N, N, (r,) * 4)}" fill="{line}"/><path d="{box(1.8, 1.8, N - 1.8, N - 1.8, (r - 1.5,) * 4)}" fill="{fill}"/><path d="M4 {N - 13}Q9 {N - 5} 15 {N - 5}H{N - 15}Q{N - 9} {N - 5} {N - 4} {N - 13}" fill="none" stroke="{hot}" stroke-width="2.200" stroke-linecap="round" opacity=".75"/>{ends}')
        r = 18
        weed = "".join(f'<g transform="translate({x} {N - 7}) scale({d} 1)"><path d="M9 0C5 -9 13 -14 8 -26M14 0C18 -7 11 -11 15 -18" fill="none" stroke="{GREEN}" stroke-width="3.200" stroke-linecap="round"/><path d="M23 0V-9M23 -4L18.500 -8M23 -3L28 -7" fill="none" stroke="{CORAL}" stroke-width="3.200" stroke-linecap="round"/></g>' for x, d in ((0, 1), (N, -1)))
        drops = "".join(f'<circle cx="{x}" cy="{y}" r="{q}" fill="none" stroke="{hot}" stroke-width="1.400"/>' for x, y, q in ((N - 14, 15, 3.4), (N - 22, 10, 2), (N - 12, 25, 1.7), (12, 13, 2.4)))
        return (f'<path d="{box(0, 0, N, N, (r,) * 4)}" fill="{line}"/><path d="{box(2, 2, N - 2, N - 2, (r - 1.6,) * 4)}" fill="{fill}"/><path d="M2 {N - 12}H{N - 2}V{N - 18}Q{N - 2} {N - 2} {N - 18} {N - 2}H18Q2 {N - 2} 2 {N - 18}Z" fill="{sand}"/><path d="M2 {N - 12}H{N - 2}" stroke="{foam}" stroke-width="1.200" opacity=".7"/>{weed}{drops}')

    # ------------------------------------------------------------- GTK 3, Xfwm4
    def gtk3(self, p, t: Tones) -> None:
        p["header"] += f" border-bottom: 4px solid {t['hot']};"

    def faces(self, t: Tones, disc: Callable[..., str]) -> tuple[dict[str, str], str]:
        return {"": disc(YELLOW, INK), ".close": disc(CORAL, INK), ".maximize": disc(SAND, INK), ":hover": disc("#ffffff", INK)}, INK

    def frame3(self, t: Tones) -> tuple[str, int]:
        return f"0 0 0 5px {t['glass']}, 0 0 0 7px {t['edge']}, 0 12px 28px 4px alpha(#000000, 0.38)", 12

    def xfwm(self, b, name: str, over: bool, down: bool) -> None:
        if name in self.known:
            b.disc(INK, b.r + 1)
            b.disc({"close": CORAL, "hide": YELLOW}.get(name, SAND))
            b.sign(INK, 2.2 if over or down else 1.6)
        else:
            b.sign("fg", 1.6)

    # ---------------------------------------------------------------- icons
    def folder(self, what: str) -> str:
        if what in FILES:
            return self._sheet(what)
        if what.startswith("trash"):
            return self._bucket(what.endswith("full"))
        body, col, (x, y, k) = _animal(what)
        if not k:  # the whale is the folder itself
            return body
        under = INK if col == FOAM else FOAM
        return f'{body}<g opacity=".30">{moved(sign(what, under, 9.500), x, y + 1, k)}</g>{moved(sign(what, col, 6.200), x, y, k)}'

    @staticmethod
    def _sheet(what: str) -> str:
        """Paper that has been under water, and what came up with it."""
        page = f'<path d="M20 2H63L77 16V72Q72 79 67 74T57 75 47 75 37 75 28 75 19 73V4Q19 2 20 2Z" fill="{FOAM}" stroke="{INK}" stroke-width="1.700" stroke-linejoin="round"/><path d="M63 2V13Q63 16 66 16H77Z" fill="{AQUA}" stroke="{INK}" stroke-width="1.500" stroke-linejoin="round"/>'
        star = f'<path transform="translate(68 64) rotate(14) scale(.95)" d="M0 -11L3 -3.600 11 -3 5 2.400 7 10 0 6 -7 10 -5 2.400 -11 -3 -3 -3.600Z" fill="{CORAL}" stroke="{INK}" stroke-width="1.500" stroke-linejoin="round"/>'
        weed = f'<path d="M25 76C20 66 30 62 25 52M32 77C36 70 30 66 33 60" fill="none" stroke="{INK}" stroke-width="6" stroke-linecap="round"/><path d="M25 76C20 66 30 62 25 52M32 77C36 70 30 66 33 60" fill="none" stroke="{GREEN}" stroke-width="3.300" stroke-linecap="round"/>'
        if what == "text":
            wave = "".join(f"M27 {y}q4.200-4.500 8.400 0t8.400 0 8.400 0{' 8.400 0 8.400 0' if y > 20 else ''}" for y in (16, 27, 38, 49, 60))
            return f'{page}<path d="{wave}" fill="none" stroke="{BLUE}" stroke-width="3.200" stroke-linecap="round"/>{star}'
        if what == "image":
            return (f'{page}<path d="M25 20H71V62H25Z" fill="{AQUA}" stroke="{INK}" stroke-width="1.400"/><path d="M25.700 52Q32 47 38 52T50 52 62 52L70.300 51V61.300H25.700Z" fill="{BLUE2}"/><circle cx="62" cy="28" r="4.500" fill="{YELLOW}"/><path d="M37 45C40 33 54 32 58 44 60 41 63 40 66 41 65 46 62 49 58 49 50 52 40 51 37 45Z" fill="{BLUE}" stroke="{INK}" stroke-width="1.300"/><circle cx="43" cy="43" r="1.500" fill="{INK}"/><path d="M47 33q-1-4-4-4M47 33q1-4 4-4" fill="none" stroke="{FOAM}" stroke-width="1.700" stroke-linecap="round"/>{star}')
        body = sign("music", BLUE2, 5.2) if what == "audio" else f'<path d="{ON_PAPER[what]}" fill="{BLUE2 if what == "video" else "none"}" stroke="{BLUE2}" stroke-width="5.200" stroke-linecap="round" stroke-linejoin="round"/>'
        return f'{page}<g transform="translate(0 {4 if what == "archive" else -12})">{body}</g>{star if what in ("audio", "archive") else weed}'

    @staticmethod
    def _bucket(full: bool) -> str:
        """Feeding is at eleven and at three."""
        def fish(x: float, y: float, a: float, col: str) -> str:
            return f'<g transform="translate({x} {y}) rotate({a})"><path d="M-7 22Q-9 6 -2.500 -2L-9 -12Q0 -8 9 -12L2.500 -2Q9 6 7 22Z" fill="{col}" stroke="{INK}" stroke-width="1.600" stroke-linejoin="round"/><path d="M-3 9q3 3 6 0M-4 15q4 3 8 0" fill="none" stroke="{INK}" stroke-width="1.200" opacity=".6"/></g>'
        out = fish(30, 10, -20, GREY) + fish(66, 10, 20, AQUA) + fish(48, 6, 2, ORANGE) if full else ""
        inside = "" if full else f'<ellipse cx="48" cy="25" rx="31" ry="7" fill="{GREY2}" stroke="{INK}" stroke-width="1.700"/>'
        handle = "" if full else f'<path d="M17 25C18 -4 78 -4 79 25" fill="none" stroke="{INK}" stroke-width="5"/><path d="M17 25C18 -4 78 -4 79 25" fill="none" stroke="{GREY}" stroke-width="2.200"/>'
        mark = f'<path d="M33 55Q45 43 58 54L66 47V63L58 57Q45 67 33 55Z" fill="{FOAM}" stroke="{INK}" stroke-width="1.500" stroke-linejoin="round"/><circle cx="41" cy="53" r="1.800" fill="{INK}"/>'
        return f'{handle}{out}<path d="M17 25H79L72 75Q71.500 79 67 79H29Q24.500 79 24 75Z" fill="{BLUE}" stroke="{INK}" stroke-width="1.900"/><path d="M21 33L26 73" stroke="{AQUA}" stroke-width="3" stroke-linecap="round"/>{inside}<path d="M14 24H82V32H14Z" fill="{BLUE2}" stroke="{INK}" stroke-width="1.700" opacity="{1 if full else 0}"/>{mark}'

    def app(self, cr: cairo.Context, s: cairo.ImageSurface, t: Callable[[str], str], seed: int) -> None:
        """A scallop, open, with a very large pearl."""
        roll = dice(seed)
        k = Ink(cr, type("T", (), {"of": staticmethod(t)})(), keep=self.keep)  # type: ignore[arg-type]
        k.round()
        one, two = ((CORAL, "#ffb7a6"), (SAND, "#fff4d8"), (VIOLET, "#d6c6ff"), (AQUA, "#cdf5f8"), (PINK, "#ffdcea"), (YELLOW, "#fff1bf"))[seed % 6]
        m, hx, hy = S / 2, S / 2, 172
        ribs, a0, a1 = 9, math.radians(-171), math.radians(-9)
        far = 160

        def rim(i: float) -> tuple[float, float]:
            a = a0 + (a1 - a0) * i / ribs
            side = abs(a + math.pi / 2)
            r = far * (1 - 0.10 * (side / 1.41) ** 2)
            return hx + math.cos(a) * r * 0.57, hy + math.sin(a) * r

        def shell(grow: float = 0.0) -> None:
            cr.new_path()
            cr.move_to(hx - 15, hy + 7 + grow)
            x, y = rim(0)
            cr.line_to(x - grow, y)
            for i in range(ribs):
                (xa, ya), (xb, yb) = rim(i), rim(i + 1)
                mx, my = (xa + xb) / 2 - hx, (ya + yb) / 2 - 100
                d = math.hypot(mx, my) or 1
                px, py = mx / d * (17 + grow), my / d * (17 + grow)
                cr.curve_to(xa + px, ya + py, xb + px, yb + py, xb, yb)
            cr.line_to(hx + 15, hy + 7 + grow)
            cr.close_path()
        k.poly((hx - 34, hy - 12), (hx + 34, hy - 12), (hx + 24, hy + 11), (hx - 24, hy + 11)).stroke(INK, 9)
        k.poly((hx - 34, hy - 12), (hx + 34, hy - 12), (hx + 24, hy + 11), (hx - 24, hy + 11)).fill(C.mix(one, INK, 0.2))
        shell()
        k.stroke(INK, 8)
        shell()
        with k.inside():
            k.shade(cairo.RadialGradient(hx, hy, 12, hx, hy - 40, 128), [(0, C.mix(one, INK, 0.22)), (0.5, one), (1, two)])
            cr.paint()
            for i in range(1, ribs):
                x, y = rim(i)
                k.line(hx + (i - ribs / 2) * 2, hy + 4, x, y).stroke(C.mix(one, INK, 0.38), 3.4, 0.8)
            for i in range(ribs):
                x, y = rim(i + 0.5)
                k.line(hx + (i + 0.5 - ribs / 2) * 7, hy - 24, hx + (x - hx) * 1.03, hy + (y - hy) * 1.03).stroke("#ffffff", 3.6, 0.42)
        cy, r = 90, 56
        k.dot(m, cy + 5, r + 1).fill(INK, 0.38)
        k.dot(m, cy, r + 1.4).fill(INK)
        k.dot(m, cy, r - 1)
        k.shade(cairo.RadialGradient(m - 20, cy - 24, 6, m, cy, r), [(0, "#ffffff"), (0.6, "#f6f9ff"), (0.84, "#e2e6fa"), (0.93, "#f6dfee"), (1, "#cfe6f4")])
        cr.fill()
        flat, x, y = fit(s, 72, 84, cy)
        spread(cr, flat, x, y + 1.4, 1.4, "#b9c7de", 12)
        put(cr, flat, x, y)
        cr.new_path()
        cr.arc(m, cy, r - 7, 3.55, 4.5)
        k.stroke("#ffffff", 6, 0.9)
        k.dot(m + math.cos(4.68) * (r - 7), cy + math.sin(4.68) * (r - 7), 3).fill("#ffffff", 0.9)
        if seed % 3 == 1:  # a visitor
            sx = m + (58 if roll() < 0.5 else -58)
            pts = [(sx + math.cos(-math.pi / 2 + i * math.pi / 5) * (17 if i % 2 == 0 else 7.6), 156 + math.sin(-math.pi / 2 + i * math.pi / 5) * (17 if i % 2 == 0 else 7.6)) for i in range(10)]
            col = CORAL if one != CORAL else ORANGE
            k.poly(*pts).stroke(INK, 9.5)
            k.poly(*pts).stroke(col, 4.6)
            k.poly(*pts).fill(col)
            for i in range(5):
                k.dot(sx + math.cos(-math.pi / 2 + i * math.tau / 5) * 8.6, 156 + math.sin(-math.pi / 2 + i * math.tau / 5) * 8.6, 1.7).fill("#ffd3c4")
        elif seed % 3 == 2:
            for _ in range(4):
                bx, by, q = m - 66 + roll() * 132, 18 + roll() * 22, 3.4 + roll() * 4.4
                k.dot(bx, by, q).stroke(INK, 4)
                k.dot(bx, by, q).stroke(FOAM, 1.9)

    # ---------------------------------------------------------------- words
    def prompt(self, nerd: bool) -> Prompt:
        return Prompt([Bit("><(((°> ", "corallit"), Bit("{dir}", "hotlit", bold=True)], [Bit(" ~ ", "muted"), Bit("{branch}", "green")],
                      [Bit("~~", "hotlit"), Bit("❯", "corallit", bold=True)], [Bit("~~", "red"), Bit("❯", "red", bold=True)], [Bit("V(°,,°)V it pinched: {code}", "red")])

    def bar(self, c: dict[str, str], t: Tones, dark: bool, on: Callable[[str], str]) -> Bar:
        back = c["bg_alt"]
        dim = C.ensure_contrast(c["muted"], back, 4.5)
        return Bar(back, dim, "round", [Cell(" ><(°> {session} ", t["on_hot"], t["hot"], True)],
                   [Cell("tanks: {windows} ", dim), Cell(" {dir} ", c["fg"], c["surface"]), Cell(" {clock} ", t["on_coral"], t["coral"], True)],
                   [Cell(" {n} {name} ", dim)], [Cell(" tank {n}: {name} ", t["on_coral"], t["coral"], True)], Cell(" SPLASH ", INK, YELLOW, True), " ")

    ask, rofi_size = "who swims here?", 22
    rofi_field = "border: 2px; border-color: $line; border-radius: 99px; background-color: $well;"
    rofi_on = "border-radius: 99px;"

    def rofi_title(self) -> str:
        return "Sea Aquarium"

    def lock(self, k: Lock) -> list[str]:
        t = k.t
        bubbles = [k.shape(r, r, x, y, "rgba(00000000)", k.rgb(t["hot"], 0.8), 99, thick=2) for r, x, y in ((26, 250, 120), (16, 232, 158), (12, 262, 164), (20, -254, -60), (12, -236, -30))]
        return [*locked(k, t["coral"], t["hot"], k.c["bg_alt"], 34, "please do not tap on the glass", 3), k.shape(600, 16, 0, -117, k.rgb(t["sand"]), k.rgb(t["sand"]), 8, thick=0), *bubbles]
