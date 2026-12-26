"""Halloween: every folder has dressed up, every app is a carved pumpkin, and something hangs from the title bar on a thread."""

from __future__ import annotations

import math
from typing import Callable

import cairo

from ....core import color as C
from ....core.scenes.ink import dice
from .. import art
from ..kit import dress, fit, locked, moved, sign
from ..look import Bar, Bit, Cell, Cut, Hand, Key, Letters, Lock, Look, Nine, Prompt, Strip, Tones
from ..shapes import N, box
from ..signs import FILES, ON_PAPER
from ..stamp import S, put, spread, use
from ..widgets import arrow, controls

PUMPKIN, RIND, GLOW, INK, BONE, VIOLET, GREEN, RED, NIGHT, STONE, MOSS, BLACK = "#f78c3c", "#c9621c", "#ffd86b", "#1c1226", "#f3e7d8", "#8f6fc9", "#9ac25a", "#d8484c", "#3a2b4d", "#8d8299", "#7f9a4c", "#241a30"
FRONT = "M5 33Q5 28 10 28H86Q91 28 91 33V73Q91 79 85 79H11Q5 79 5 73Z"
BACK = "M8 36V13Q8 8 13 8H33L40 16H83Q88 16 88 21V36Z"


def _eye(x: float, y: float, r: float, look: float = 0) -> str:
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="#ffffff" stroke="{INK}" stroke-width="1.200"/><circle cx="{x + look}" cy="{y + .5}" r="{r * .45:.1f}" fill="{INK}"/>'


def _body(front: str, back: str, inside: str = "", over: str = "", under: str = "", between: str = "") -> str:
    """A folder, with what it wears on it, over it and behind it, and what looks out of it."""
    return (f'<defs><clipPath id="c"><path d="{FRONT}"/></clipPath></defs>{under}<path d="{BACK}" fill="{back}" stroke="{INK}" stroke-width="2" stroke-linejoin="round"/>{between}<path d="{FRONT}" fill="{front}"/><g clip-path="url(#c)">{inside}</g>'
            f'<path d="{FRONT}" fill="none" stroke="{INK}" stroke-width="2.200" stroke-linejoin="round"/>{over}')


def _web(x: float, y: float, r: float, a0: float, a1: float, col: str, wide: float = 1.2, n: int = 4) -> str:
    rays = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
    d = "".join(f"M{x} {y}L{x + math.cos(a) * r:.1f} {y + math.sin(a) * r:.1f}" for a in rays)
    for q in (0.35, 0.62, 0.88):
        for a, b in zip(rays, rays[1:]):
            m, far = (a + b) / 2, r * q
            d += f"M{x + math.cos(a) * far:.1f} {y + math.sin(a) * far:.1f}Q{x + math.cos(m) * far * .78:.1f} {y + math.sin(m) * far * .78:.1f} {x + math.cos(b) * far:.1f} {y + math.sin(b) * far:.1f}"
    return f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{wide}" stroke-linecap="round"/>'


def _sweet(what: str) -> str:
    """The sign of the place, on a sweet at the corner."""
    if what == "folder":
        return ""
    return (f'<path d="M58 60 51 53 50 67ZM88 72 95 66 95 80Z" fill="{RED}" stroke="{INK}" stroke-width="1.400" stroke-linejoin="round"/><circle cx="73" cy="66" r="15.500" fill="{BONE}" stroke="{INK}" stroke-width="1.800"/>'
            f'<path d="M73 50.500a15.500 15.500 0 0 1 11 4.500q-6 2-9 8M59 74a15.500 15.500 0 0 0 8 6q-1-6 2-11" fill="{PUMPKIN}" opacity=".55"/>{moved(sign(what, INK, 6), 25, 11, .56)}')


def _costume(what: str) -> str:
    if what == "folder":  # a pumpkin
        ribs = f'<path d="M22 26Q12 54 22 82M37 26Q31 54 37 82M59 26Q65 54 59 82M74 26Q84 54 74 82" fill="none" stroke="{RIND}" stroke-width="2.600"/>'
        face = f'<path d="M24 50 32 37 40 50ZM56 50 64 37 72 50ZM44 56 48 49 52 56ZM18 58Q48 66 78 58Q76 74 48 75Q20 74 18 58Z" fill="{GLOW}" stroke="{RIND}" stroke-width="1.600" stroke-linejoin="round"/><path d="M30 61l3.500 6h6l1-4.500ZM56 62.500l1 4.500h6l3.500-6ZM42 74l2-5h8l2 5Z" fill="{PUMPKIN}"/>'
        return _body(PUMPKIN, RIND, ribs + face, "", f'<path d="M20 10Q16 0 24 -4L30 -2Q26 4 29 10Z" fill="{MOSS}" stroke="{INK}" stroke-width="1.800"/>')
    if what == "documents":  # a mummy
        bands = "".join(f'<path d="M0 {y}Q48 {y + a} 96 {y + b}" fill="none" stroke="#c8b492" stroke-width="2"/>' for y, a, b in ((34, 5, -2), (41, -3, 4), (53, 4, 0), (60, -2, 5), (67, 5, -1), (74, 0, 3)))
        return _body("#eadcc0", "#cdb994", f'{bands}<path d="M0 42Q48 37 96 46V54Q48 50 0 53Z" fill="{INK}"/>{_eye(33, 47, 5.5, 1)}{_eye(56, 47.5, 5.5, 1)}', '<path d="M5 60Q-1 66 3 76" fill="none" stroke="#eadcc0" stroke-width="4" stroke-linecap="round"/>')
    if what == "download":  # a spider lets itself down
        legs = "".join(f'<path d="M36 {48 + i * 3}Q{36 + q * 14} {36 + i * 7} {36 + q * 22} {47 + i * 9}" fill="none" stroke="{BONE}" stroke-width="2.200" stroke-linecap="round"/>' for q in (-1, 1) for i in range(3))
        return _body("#54407a", NIGHT, _web(4, 27, 50, 0, 90, "#b9a4e0", 1.2) + _web(92, 27, 34, 90, 180, "#b9a4e0", 1.1), f'<path d="M36 6V46" stroke="{BONE}" stroke-width="1.400"/>{legs}<ellipse cx="36" cy="55" rx="11" ry="10" fill="{BLACK}" stroke="{BONE}" stroke-width="1.500"/><path d="M36 58l-3.500-5h7Z" fill="{RED}"/>'
                     f'<circle cx="36" cy="44" r="5.500" fill="{BLACK}" stroke="{BONE}" stroke-width="1.500"/><circle cx="34" cy="44" r="1.300" fill="{GLOW}"/><circle cx="38" cy="44" r="1.300" fill="{GLOW}"/>')
    if what == "music":  # a ghost with a voice
        ghost = f'<path d="M14 70V24Q14 -3 38 -3T62 24V72L55 66 47 73 38 66 30 73 22 66Z" fill="#ffffff" stroke="{INK}" stroke-width="2" stroke-linejoin="round"/><path d="M54 24V66L61 71V24Q61 8 52 1Q55 10 54 24Z" fill="#d9d0ea"/>'
        return _body(VIOLET, "#6b4fa3") + f'{ghost}<ellipse cx="30" cy="22" rx="3.600" ry="5" fill="{INK}"/><ellipse cx="46" cy="22" rx="3.600" ry="5" fill="{INK}"/><ellipse cx="38" cy="37" rx="6" ry="8.500" fill="{INK}"/><path d="M34 42q4 4 8 0" stroke="{RED}" stroke-width="3" fill="none"/>'
    if what == "pictures":  # a black cat
        ears = f'<path d="M12 18 14 -3 32 10ZM84 18 82 -3 64 10Z" fill="{NIGHT}" stroke="{INK}" stroke-width="2" stroke-linejoin="round"/><path d="M17 12 18 4 26 10ZM79 12 78 4 70 10Z" fill="{VIOLET}"/>'
        eyes = "".join(f'<path d="M{x - 12} 47Q{x} 33 {x + 12} 47Q{x} 59 {x - 12} 47Z" fill="#c8e34f"/><ellipse cx="{x}" cy="47" rx="2.600" ry="6.500" fill="{INK}"/><circle cx="{x + 3}" cy="43" r="1.800" fill="#ffffff"/>' for x in (26, 58))
        return _body(NIGHT, BLACK, f'{eyes}<path d="M39 57h6l-3 4Z" fill="#e58aa6"/><path d="M42 61v3M42 64q-4 4-8 1M42 64q4 4 8 1" fill="none" stroke="{STONE}" stroke-width="1.600"/><path d="M6 58l20 2M6 66l19-2M78 58l-18 2" stroke="{STONE}" stroke-width="1.300"/>', "", ears)
    if what == "videos":  # a count
        cape = f'<path d="M2 34 -1 6 22 20ZM94 34 97 6 74 20Z" fill="{RED}" stroke="{INK}" stroke-width="2" stroke-linejoin="round"/>'
        return _body("#efe3ee", BLACK, f'<path d="M0 24H96V38Q72 34 62 40L48 56 34 40Q24 34 0 38Z" fill="{BLACK}"/><path d="M0 60 20 84H0Z" fill="{RED}"/>{_eye(28, 51, 5, 1.2)}{_eye(56, 51, 5, 1.2)}<path d="M21 43l12 4M63 43l-12 4" stroke="{INK}" stroke-width="2.600" stroke-linecap="round"/>'
                     f'<path d="M27 64Q41 71 55 64" fill="none" stroke="{INK}" stroke-width="2.200" stroke-linecap="round"/><path d="M32 66l2.500 7 2.500-5.500ZM45 67.500l2.500 5.500 2.500-7Z" fill="#ffffff" stroke="{INK}" stroke-width="1"/>', "", cape)
    if what == "projects":  # somebody made of parts
        bolts = f'<path d="M-2 46H6V56H-2ZM90 46H98V56H90Z" fill="{STONE}" stroke="{INK}" stroke-width="1.800"/>'
        return _body("#8fb45c", INK, f'<path d="M0 24H96V38L86 34 78 41 68 35 58 41 48 35 38 41 28 35 18 41 10 35 0 40Z" fill="{INK}"/>{_eye(29, 51, 5.5)}{_eye(54, 51, 5.5)}<path d="M20 45h16M46 45h16" stroke="{INK}" stroke-width="3"/><path d="M28 67h28M34 64v6M42 64v6M50 64v6" stroke="{INK}" stroke-width="2"/>'
                     f'<path d="M66 44l12 8M69 50l5-6M74 53l4-6" stroke="{RED}" stroke-width="1.800"/>', bolts)
    if what == "public":  # the bucket everybody may take from
        sweets = (f'<circle cx="24" cy="12" r="9" fill="{RED}" stroke="{INK}" stroke-width="1.800"/><path d="M18 8q6 3 12 8M24 21v10" stroke="{BONE}" stroke-width="2.400" fill="none"/><path d="M42 24 50 -2 60 24Z" fill="{BONE}" stroke="{INK}" stroke-width="1.800" stroke-linejoin="round"/><path d="M46.500 9h7.500l3.500 9h-13Z" fill="{PUMPKIN}"/><path d="M44 18h14l2 10H42Z" fill="{GLOW}"/>'
                  f'<path d="M66 14l-6-5v11ZM84 14l7-5v11Z" fill="{GREEN}" stroke="{INK}" stroke-width="1.600" stroke-linejoin="round"/><circle cx="75" cy="14" r="9.500" fill="{GREEN}" stroke="{INK}" stroke-width="1.800"/><path d="M70 8q3 6 0 12M77 6q3 8 0 16" stroke="{BONE}" stroke-width="2" fill="none"/>')
        return _body(PUMPKIN, INK, "".join(f'<path d="M{x} 24h9l-7 58h-9Z" fill="{BLACK}"/>' for x in range(4, 100, 19)), "", "", sweets)
    if what == "templates":  # a witch
        hat = f'<path d="M20 12 44 -5 40 2 62 14Z" fill="{BLACK}" stroke="{VIOLET}" stroke-width="1.600" stroke-linejoin="round"/>'
        return _body(GREEN, BLACK, f'<path d="M0 24H96V38Q48 48 0 38Z" fill="{BLACK}"/><path d="M0 35Q48 46 96 35V41Q48 52 0 41Z" fill="{VIOLET}"/><path d="M39 38h15v11H39Z" fill="none" stroke="{GLOW}" stroke-width="3"/><path d="M0 44Q8 58 3 82H0ZM8 46q6 16 0 34" fill="#e0752c" stroke="#e0752c" stroke-width="3"/>{_eye(27, 58, 4.5, 1)}{_eye(48, 58, 4.5, 1)}'
                     f'<path d="M36 60q9 4 4 9-5 1-6-3" fill="#7fa744" stroke="{INK}" stroke-width="1.400"/><circle cx="40" cy="67" r="1.400" fill="{INK}"/><path d="M26 73q10 5 20-1" fill="none" stroke="{INK}" stroke-width="1.800" stroke-linecap="round"/>', hat)
    if what == "desktop":  # a window somebody looks out of
        return _body("#6b5a80", NIGHT, "".join(f'<path d="M0 {y}H96" stroke="{NIGHT}" stroke-width="1.600"/>' for y in range(35, 80, 7)) + f'<path d="M20 78V48Q20 34 36 34T52 48V78Z" fill="{GLOW}" stroke="{INK}" stroke-width="3"/><path d="M36 34V78M20 56H52" stroke="{INK}" stroke-width="2.400"/>'
                     f'<path d="M4 38h11v36H4ZM57 38h11v36H57Z" fill="{NIGHT}" stroke="{INK}" stroke-width="1.600"/><path d="M6 44h7M6 50h7M6 56h7M59 44h7M59 50h7M59 56h7" stroke="{STONE}" stroke-width="1.300"/><path d="M24 78V64Q24 56 30 56T36 64V78Z" fill="{INK}"/><circle cx="28" cy="63" r="1.600" fill="#ffffff"/><circle cx="32.500" cy="63" r="1.600" fill="#ffffff"/>')
    if what == "home":  # it has been empty for years
        roof = (f'<path d="M-1 32 16 8 22 8V-4H31V4L47 -6 66 10 72 9 97 32Z" fill="{NIGHT}" stroke="{INK}" stroke-width="2" stroke-linejoin="round"/><path d="M47 5a6 6 0 0 1 0 12a6 6 0 0 1 0-12" fill="{GLOW}"/><path d="M47 5v12M41 11h12" stroke="{INK}" stroke-width="1.600"/><path d="M70 20l9 8M20 18l-6 9M60 16l3 8" stroke="{STONE}" stroke-width="1.300"/>')
        return _body("#7a5f96", NIGHT, "".join(f'<path d="M0 {y}H96" stroke="#5a4374" stroke-width="1.600"/>' for y in range(36, 80, 7)) + f'<path d="M12 40h15v16H12ZM42 40h15v16H42Z" fill="{GLOW}" stroke="{INK}" stroke-width="2.400"/><path d="M19.500 40v16M12 48h15M49.500 40v16M42 48h15" stroke="{INK}" stroke-width="1.800"/><path d="M38 45 60 38" stroke="{STONE}" stroke-width="3.500"/>'
                     f'<path d="M27 80V67Q27 60 34 60T41 67V80Z" fill="{INK}"/><circle cx="38" cy="71" r="1.500" fill="{GLOW}"/>', "", "", roof)
    wings = f'<path d="M12 38Q2 20 -2 16Q8 14 14 4Q22 10 26 24ZM84 38Q94 20 98 16Q88 14 82 4Q74 10 70 24Z" fill="{NIGHT}" stroke="{VIOLET}" stroke-width="1.600" stroke-linejoin="round"/>'  # a bat
    return _body("#5b4682", NIGHT, f'<path d="M0 24H96V32L84 30 74 36 62 31H34L22 36 12 30 0 32Z" fill="{NIGHT}"/>{_eye(28, 47, 6.5, 1.5)}{_eye(52, 47, 6.5, 1.5)}<path d="M37 55h6l-3 3Z" fill="{INK}"/><path d="M28 62Q40 69 52 62" fill="none" stroke="{INK}" stroke-width="2" stroke-linecap="round"/><path d="M33 64l2 6 2.500-5ZM43 65l2.500 5 2-6Z" fill="#ffffff"/>', "", wings)


class Halloween(Look):
    """Costumes for folders, pumpkins for apps."""

    id, name = "halloween", "Halloween (costumes and pumpkins)"
    home, late = "Halloween", "Halloween (Light)"
    keep = frozenset({"#ffffff", "#eadcc0", "#cdb994", "#c8b492", "#e58aa6"})
    title_size, disc, knob = 1.35, 23, 24
    key = Key("tomb", trim="ring", weight=1.4, nudge=(0, 1))  # a gravestone; bones
    hand = Hand("bones", 1.8, tip="arrow")
    letters = Letters("╓─╖║╜─╙║", "✕□-", "!☾✓·✝", "☾", "•", "┃│", "\U000f02a0")
    tabs, motion = "round", "bouncy"
    shape = {"line": "copper", "wide": 2, "big": "14px", "small": "10px", "hot": "hot", "on_hot": "on_hot", "paper": "bg_alt", "bar": "bg_alt", "on": "spook", "on_on": "on_spook"}
    cuts = (Cut((36, 36, 30, 30), (16, 16, 16, 16)), Cut((16, 30, 16, 30), (0, 0, 0, 0)))
    parts = dress("10px", "14px", "1px solid $copper", side="background: linear-gradient(180deg, $bg_alt, $dusk); color: $fg; border-right: 1px solid alpha($copper, 0.7);", row_hover="background: alpha($spook, 0.18); border-radius: 10px;",
                  button="background: $surface; color: $fg; border: 1px solid $copper; border-radius: 10px; box-shadow: inset 0 -2px 0 alpha($copper, 0.45);", button_hover="background: alpha($hot, 0.22); color: $fg;",
                  main="background: radial-gradient(ellipse at 50% 120%, $flame, $hot 65%); color: $on_hot; font-weight: 700; border: 1px solid $copper; box-shadow: 0 0 10px alpha($hot, 0.4);", row_on="background: linear-gradient(90deg, $hot, $hot 60%, $flame); color: $on_hot; font-weight: 700; border-radius: 10px;",
                  mark_on="background: $slime; color: $on_slime; border: 1px solid $copper; box-shadow: none;", switch_on="background: $slime;", knob="background: radial-gradient(circle at 50% 60%, $flame, $hot 70%); box-shadow: none; outline: 1px solid $copper;",
                  fill="background: linear-gradient(90deg, $spook, $hot); border-radius: 99px;", tip="background: $spook; color: $on_spook; border: none; border-radius: 8px; box-shadow: none; font-weight: 700;", card="+ border: 1px solid alpha($copper, 0.6);",
                  tab_on="background: $surface; color: $fg; font-weight: 700; box-shadow: inset 0 -3px 0 $hot, inset 0 1px 0 $copper; border-radius: 10px 10px 0 0;")
    more4 = f"""{arrow("$bg_alt", "1px solid $copper")}
.sidebar-pane .title {{ color: $hotlit; }}
gridview {{ background: radial-gradient(circle at 92% 4%, alpha($hot, 0.16), alpha($hot, 0) 30%), radial-gradient(ellipse at 20% 110%, alpha($spook, 0.14), alpha($spook, 0) 45%), $bg; }}
{controls(24)}"""

    def tones(self, t: Tones, c: dict[str, str], dark: bool) -> None:
        hot, ink = c["accent"], "#1c1226"
        spook, slime = c["accent2"] if dark else c["magenta"], c["green"] if dark else "#7ea33c"
        t.update(hot=hot, on_hot=C.best_fg(C.mix(hot, "#ffe27a", 0.4), "#ffffff", ink), hotlit=C.ensure_contrast(hot, c["bg_alt"], 4.6), flame=C.mix(hot, "#ffe27a", 0.5), spook=spook, on_spook=C.best_fg(spook, "#ffffff", ink), slime=slime,
                 on_slime=C.best_fg(slime, "#ffffff", ink), copper=C.mix(c["border"], hot, 0.42), line=C.mix(c["border"], hot, 0.42), dusk=C.mix(c["bg_alt"], spook, 0.10), well=C.mix(c["bg_alt"], "#000000", 0.35) if dark else "#fffdf6",
                 bone=C.mix(c["fg"], "#ffffff", 0.1) if dark else "#fffaf0", boneshade=C.mix(c["fg"], c["border"], 0.45) if dark else "#d5bd9b", boneline=C.mix(c["bg_alt"], "#000000", 0.4) if dark else "#5d4460",
                 thread=C.mix(c["fg"], c["bg"], 0.42), spider=spook if dark else "#3a2440", catlit=C.ensure_contrast(c["green"], c["bg"], 4.5), spooklit=C.ensure_contrast(spook, c["bg"], 4.5))

    # ------------------------------------------------------------- pictures
    def window(self, t: Tones) -> Nine:
        """Bones, and a skull at each corner."""
        n, e = 136, 11
        surf, k = art.sheet(n, n)
        k.box(0, 0, n, n, 9).fill(t["boneline"])
        k.box(1, 1, n - 2, n - 2, 8).fill(t["bg_alt"])
        m, a, b = 5.6, 17.5, n - 17.5
        for turn in range(4):
            with k.at(n / 2, n / 2, turn=turn * math.pi / 2):
                with k.at(-n / 2, -n / 2):
                    for grow, col in ((1.1, t["boneline"]), (0, t["bone"])):
                        k.box(a, m - 1.9 - grow, b - a, 3.8 + 2 * grow)
                        for x in (a, b):
                            k.dot(x, m - 2, 2.6 + grow).dot(x, m + 2, 2.6 + grow)
                        k.fill(col)
                    k.box(a + 2, m + 0.6, b - a - 4, 1.2).fill(t["boneshade"], 0.8)
        for x, y in ((6.6, 6.6), (n - 6.6, 6.6), (6.6, n - 6.6), (n - 6.6, n - 6.6)):
            for grow, col in ((1, t["boneline"]), (0, t["bone"])):
                k.dot(x, y - 0.6, 4.7 + grow).box(x - 2.8 - grow, y + 1, 5.6 + 2 * grow, 4 + grow, 1).fill(col)
            for d in (-1.9, 1.9):
                k.dot(x + d, y - 0.3, 1.35).fill(t["boneline"])
            k.poly((x - 0.7, y + 2.4), (x, y + 1.2), (x + 0.7, y + 2.4)).fill(t["boneline"])
            for d in (-1, 1):
                k.line(x + d, y + 3.4, x + d, y + 5).stroke(t["boneline"], 0.6)
        art.hole(k, e, e, n - 2 * e, n - 2 * e)
        return Nine(art.png(surf), (52, 52, 52, 52), (26, 26, 26, 26))

    inset = (11, 11, 11, 11)

    def strip(self, t: Tones) -> Strip:
        """Cobwebs, and who made them."""
        w, h = 280, 25
        surf, k = art.sheet(w, h)
        k.box(0, 0, w, h).fill(t["bg"])
        k.round()
        posts = (0, 58, 104, 172, 222, 280)
        for a, b in zip(posts, posts[1:]):
            m, wide = (a + b) / 2, b - a
            size = 0.75 + wide / 200
            for q, deep in enumerate((3.5, 7.5, 12)):
                k.c.move_to(a + q, 2)
                k.quad(m, 2 + deep * size * 1.9, b - q, 2).stroke(t["thread"], 0.9, 0.85 - q * 0.15)
            for u in (0.25, 0.5, 0.75):  # the rays
                x = a + wide * u
                k.line(m + (x - m) * 0.25, 2, x, 2 + 2 * u * (1 - u) * 12 * size * 1.9).stroke(t["thread"], 0.8, 0.6)
        k.box(0, 0, w, 2.4).fill(t["copper"])
        for x, y, r in ((82, 18.5, 2.7), (247, 13.5, 2.1), (137, 10.5, 1.6)):
            k.line(x, 2, x, y).stroke(t["thread"], 0.9)
            for q in (-1, 1):
                for j in range(4):
                    k.poly((x, y), (x + q * r * 1.7, y - r * (1.3 - j * 0.6)), (x + q * r * 2.3, y + r * (0.2 + j * 0.62)), close=False).stroke(t["spider"], r * 0.28)
            k.dot(x, y + r * 0.35, r).fill(t["spider"])
            k.dot(x, y - r * 0.85, r * 0.6).fill(t["spider"])
            for q in (-1, 1):
                k.dot(x + q * r * 0.25, y - r * 0.9, r * 0.18).fill(t["flame"])
        for x, r in ((30, 3.4), (197, 2.8)):  # and a bat or two that sleep
            y = 3
            k.svg(f"M{x - r} {y}Q{x - r * 1.15} {y + r * 2} {x} {y + r * 3}Q{x + r * 1.15} {y + r * 2} {x + r} {y}Q{x} {y + r * .8} {x - r} {y}Z").fill(t["spider"])
            k.dot(x, y + r * 2.7, r * 0.55).fill(t["spider"])
            for q in (-1, 1):
                k.poly((x + q * r * 0.1, y + r * 3), (x + q * r * 0.6, y + r * 3.7), (x + q * r * 0.55, y + r * 2.7)).fill(t["spider"])
                k.dot(x + q * r * 0.22, y + r * 2.7, r * 0.13).fill(t["flame"])
        return Strip(art.png(surf), w, h)

    def control(self, t: Tones, name: str, over: bool = False) -> bytes:
        """A pumpkin, the eye of a cat, a ghost. The pointer wakes them."""
        n = self.knob
        surf, k = art.sheet(n, n)
        c, ink = n / 2, t["boneline"]
        k.round()
        if name == "close":
            if over:
                k.glow(c, c, c, t["flame"], 1)
            k.svg(f"M{c - 1.6} 5L{c - .6} 1.6L{c + 2} 2.2L{c + 1.6} 5Z").fill(t["slime"])
            k.oval(c, 13, 9.4, 7.8).fill(t["copper"])
            for d, rx in ((-4.6, 4.6), (4.6, 4.6), (0, 5)):
                k.oval(c + d, 13, rx, 7.6).fill(t["hot"], keep=True)
                k.stroke(t["copper"], 0.8)
            face = t["flame"] if over else ink
            for q in (-1, 1):
                k.poly((c + q * 5.4, 13), (c + q * 3.4, 9), (c + q * 1.6, 13)).fill(face)
            k.svg(f"M{c - 5.6} 15L{c - 2.6} 16.2L{c - 1.4} 15.6L{c} 16.6L{c + 1.4} 15.6L{c + 2.6} 16.2L{c + 5.6} 15Q{c} 21.6 {c - 5.6} 15Z").fill(face)
        elif name == "max":
            if over:
                k.glow(c, c, c, t["slime"], 0.9)
            k.svg(f"M2.4 {c}Q{c} {c - 13.6} {n - 2.4} {c}Q{c} {c + 13.6} 2.4 {c}Z").fill(t["slime"], keep=True)
            k.stroke(ink, 1.6)
            k.box(c - 3.2, c - 3.2, 6.4, 6.4, 1).fill(ink) if over else k.oval(c, c, 1.7, 5).fill(ink)
            k.dot(c + 2.6, c - 2.8, 1.1).fill("#ffffff")
        else:
            if over:
                k.glow(c, c, c, t["spook"], 0.9)
            y = -1 if over else 0
            k.svg(f"M4.6 {21 + y}L4.6 {10.5 + y}C4.6 {.6 + y} 19.4 {.6 + y} 19.4 {10.5 + y}L19.4 {21 + y}L16.4 {18.6 + y}L14.2 {21 + y}L12 {18.6 + y}L9.8 {21 + y}L7.6 {18.6 + y}Z").fill("#ffffff", keep=True)
            k.stroke(ink, 1.2)
            for q in (-1, 1):
                k.oval(c + q * 2.9, 9.4 + y, 1.25, 1.8).fill(ink)
            k.line(c - 2.6, 14 + y, c + 2.6, 14 + y).stroke(ink, 1.7) if over else k.oval(c, 14 + y, 1.2, 1.5).fill(ink)
        return art.png(surf)

    def plate(self, t: Tones, fill: str, bar: bool) -> str:
        r, line, web = 14, t["copper"], t["thread"]
        out = f'<path d="{box(1, 1, N - 1, N - 1, (r,) * 4)}" fill="{fill}" stroke="{line}" stroke-width="2"/>'
        clip = f'<defs><clipPath id="c"><path d="{box(1, 1, N - 1, N - 1, (r,) * 4)}"/></clipPath></defs>'
        if bar:
            return f'{clip}{out}<g clip-path="url(#c)" opacity=".7">{_web(0, 0, 26, 0, 90, web, 1, 3)}{_web(N, 0, 26, 90, 180, web, 1, 3)}</g>'
        x, y = N - 13, 27
        spider = f'<path d="M{x} 2V{y}" stroke="{web}" stroke-width="1"/><path d="M{x} {y}l-5-3-2 4M{x} {y}l5-3 2 4M{x} {y + 1}l-5 1-1 4M{x} {y + 1}l5 1 1 4" fill="none" stroke="{t["spider"]}" stroke-width="1.100"/><circle cx="{x}" cy="{y + 1.5}" r="2.800" fill="{t["spider"]}"/><circle cx="{x}" cy="{y - 2}" r="1.700" fill="{t["spider"]}"/>'
        return f'{clip}{out}<g clip-path="url(#c)"><g opacity=".75">{_web(N, 0, 34, 90, 180, web, 1.1)}{_web(0, N, 26, -90, 0, web, 1, 3)}</g>{spider}</g>'

    # ------------------------------------------------------------- GTK 3, Xfwm4
    def gtk3(self, p, t: Tones) -> None:
        p["header"] += f" border-bottom: 3px solid {t['copper']};"

    def faces(self, t: Tones, disc: Callable[..., str]) -> tuple[dict[str, str], str]:
        ink = t["boneline"]
        return {"": disc("#ffffff", ink) + " color: #1c1226;", ".close": disc(t["hot"], ink) + f" color: {t['on_hot']};", ".maximize": disc(t["slime"], ink) + f" color: {t['on_slime']};", ":hover": disc(t["flame"], ink) + " color: #1c1226;"}, "#1c1226"

    def frame3(self, t: Tones) -> tuple[str, int]:
        return f"0 0 0 1px {t['boneline']}, 0 0 0 4px {t['bone']}, 0 0 0 5px {t['boneline']}, 0 12px 28px 3px alpha(#000000, 0.45)", 9

    def xfwm(self, b, name: str, over: bool, down: bool) -> None:
        if name in self.known:
            b.disc("boneline", b.r + 1)
            b.disc({"close": "hot", "hide": "#ffffff"}.get(name, "slime"))
            b.sign("#1c1226", 2 if over or down else 1.5)
        else:
            b.sign("fg", 1.6)

    # ---------------------------------------------------------------- icons
    def folder(self, what: str) -> str:
        if what in FILES:
            return self._grave(what)
        if what.startswith("trash"):
            return self._pot(what.endswith("full"))
        return _costume(what) + _sweet(what)

    @staticmethod
    def _grave(what: str) -> str:
        """Here rests a file."""
        stone = f'<path d="M22 78V28Q22 4 48 4T74 28V78Z" fill="{STONE}" stroke="{INK}" stroke-width="2.200"/><path d="M66 78V28Q66 10 54 5Q74 6 74 28V78Z" fill="#6b607a"/><path d="M28 78V29Q28 10 48 10" fill="none" stroke="#b3a9c0" stroke-width="2"/><path d="M64 12l-5 8 4 4-3 7" fill="none" stroke="#5a4f69" stroke-width="1.600"/>'
        grass = f'<path d="M12 80Q14 70 18 78Q20 68 24 78Q27 72 30 78Q34 70 37 78Q41 73 44 78Q48 69 51 78Q55 73 58 78Q62 69 65 78Q69 72 72 78Q76 68 79 78Q82 71 85 80Z" fill="{MOSS}" stroke="{INK}" stroke-width="1.400" stroke-linejoin="round"/>'
        guest = f'<path d="M78 80V66h7v14Z" fill="{BONE}"/><path d="M81.500 66q-4-5 0-10 4 5 0 10Z" fill="{PUMPKIN}"/>' if what == "image" else ""
        if what == "text":
            body = f'<path d="M35 26h26M35 35h26M35 44h20M35 53h26" stroke="{INK}" stroke-width="3.400"/>'
        elif what == "image":
            body = f'<ellipse cx="47" cy="37" rx="15" ry="18" fill="{INK}"/><path d="M36 48q2-10 11-10t11 10q-4 6-11 6t-11-6Z" fill="{VIOLET}"/><circle cx="47" cy="31" r="7" fill="{BONE}"/><circle cx="44.500" cy="31" r="1.700" fill="{INK}"/><circle cx="49.500" cy="31" r="1.700" fill="{INK}"/><path d="M45 35h4" stroke="{INK}" stroke-width="1.400"/>'
        else:
            body = f'<g transform="translate(-1 {0 if what == "archive" else -15})">' + (sign("music", INK) if what == "audio" else f'<path d="{ON_PAPER[what]}" fill="{INK if what == "video" else "none"}" stroke="{INK}" stroke-width="4.600" stroke-linecap="round" stroke-linejoin="round"/>') + "</g>"
        return f"{stone}{body}{guest}{grass}"

    @staticmethod
    def _pot(full: bool) -> str:
        brew = (f'<path d="M58 24 70 4" stroke="{BONE}" stroke-width="5"/><circle cx="68" cy="2" r="4" fill="{BONE}"/><circle cx="73" cy="5" r="4" fill="{BONE}"/><path d="M18 26Q48 12 78 26Q80 34 74 33Q71 44 66 34 58 30 52 35 47 46 42 35 32 30 26 34 18 38 18 26Z" fill="{GREEN}" stroke="{INK}" stroke-width="1.800"/>'
                f'<circle cx="36" cy="14" r="5" fill="{GREEN}" stroke="{INK}" stroke-width="1.500"/><circle cx="49" cy="5" r="3.500" fill="{GREEN}" stroke="{INK}" stroke-width="1.400"/>') if full else f'<ellipse cx="48" cy="28" rx="26" ry="4" fill="{INK}"/>'
        ember = PUMPKIN if full else INK
        return (f'<path d="M26 70 20 80M70 70 76 80" stroke="{NIGHT}" stroke-width="6" stroke-linecap="round"/><path d="M20 32Q6 54 24 72Q48 86 72 72Q90 54 76 32Z" fill="#4a3d5c" stroke="{INK}" stroke-width="2.200"/><path d="M24 40Q16 54 26 66" fill="none" stroke="{STONE}" stroke-width="3" stroke-linecap="round"/>'
                f'<path d="M15 24H81V33H15Z" fill="#5d4e72" stroke="{INK}" stroke-width="2.200" stroke-linejoin="round"/>{brew}<path d="M34 52l5-4 5 4M52 52l5-4 5 4M38 62q10 6 20 0" stroke="{ember}" stroke-width="2.600" fill="none" stroke-linecap="round"/>')

    def app(self, cr: cairo.Context, s: cairo.ImageSurface, t: Callable[[str], str], seed: int) -> None:
        """A pumpkin with a hole cut into it, a candle behind the logo, and every one grown a little differently."""
        roll, m, cy, r = dice(seed), S / 2, 106.0, 56.0
        skin, rib = ((t(PUMPKIN), t(RIND)), (t(PUMPKIN), t(RIND)), (t("#efe3cf"), t("#c2ad8d")), (t("#e0702a"), t("#a94a14")), (t("#6f5a94"), t("#4b3a69")), (t("#8fae55"), t("#637f33")))[seed % 6]
        ink, lean = t(INK), (roll() - 0.5) * 26
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.move_to(m - 13, 44)  # the stem
        cr.curve_to(m - 8, 26, m - 14 + lean, 16, m - 6 + lean, 7)
        cr.line_to(m + 10 + lean, 11)
        cr.curve_to(m + 6 + lean * 0.6, 22, m + 10, 34, m + 14, 44)
        cr.close_path()
        use(cr, ink)
        cr.set_line_width(9)
        cr.stroke_preserve()
        use(cr, t(MOSS))
        cr.fill()
        tall = 72 + roll() * 6
        lobes = ((-52, 36, 0.86), (52, 36, 0.86), (-27, 38, 0.96), (27, 38, 0.96), (0, 38, 1.0))

        def lobe(dx: float, rx: float, f: float, grow: float = 0) -> None:
            cr.new_sub_path()
            cr.save()
            cr.translate(m + dx, cy)
            cr.scale(rx + grow, tall * f + grow)
            cr.arc(0, 0, 1, 0, math.tau)
            cr.restore()
        for q in lobes:
            lobe(*q, 4.5)
            use(cr, ink)
            cr.fill()
        for dx, rx, f in lobes:
            lobe(dx, rx, f)
            g = cairo.RadialGradient(m + dx * 0.9 - 8, cy - tall * 0.5, 4, m + dx, cy, tall * 1.1)
            for at, col in ((0, C.mix(skin, "#ffffff", 0.28)), (0.5, skin), (1, rib)):
                g.add_color_stop_rgb(at, *C.to_rgbf(col))
            cr.set_source(g)
            cr.fill_preserve()
            use(cr, rib)
            cr.set_line_width(2.6)
            cr.stroke()
        n = 40  # the hole has teeth all around
        pts = []
        for i in range(n):
            a, q = i / n * math.tau - math.pi / 2, (r - (7 if i % 2 else 0)) * (1 + 0.03 * math.sin(i * 1.9 + seed))
            pts.append((math.cos(a) * q * 1.08, math.sin(a) * q * 0.98))

        def cut(grow: float) -> None:
            for i, (x, y) in enumerate(pts):
                (cr.line_to if i else cr.move_to)(m + x * grow, cy + y * grow)
            cr.close_path()
        cut(1.07)
        use(cr, rib)
        cr.fill()
        cut(1)
        g = cairo.RadialGradient(m, cy + 24, 6, m, cy, 66)
        for at, col in ((0, "#fff4c4"), (0.4, t(GLOW)), (0.85, t(PUMPKIN)), (1, t(RIND))):
            g.add_color_stop_rgb(at, *C.to_rgbf(col))
        cr.set_source(g)
        cr.fill_preserve()
        use(cr, ink)
        cr.set_line_width(2.6)
        cr.stroke()
        flat, x, y = fit(s, 72, 82, cy)
        spread(cr, flat, x, y + 1, 4.2, ink, 20)
        put(cr, flat, x, y)
        if seed % 4 == 1:  # a tendril
            cr.move_to(m + 16, 40)
            cr.curve_to(m + 50, 20, m + 64, 40, m + 48, 44)
            cr.curve_to(m + 38, 46, m + 42, 32, m + 60, 34)
            use(cr, t(MOSS))
            cr.set_line_width(4)
            cr.stroke()

    # ---------------------------------------------------------------- words
    def prompt(self, nerd: bool) -> Prompt:
        return Prompt([Bit("☾ ", "spooklit", bold=True), Bit("{dir}", "hotlit", bold=True)], [Bit(" ⌇ ", "muted"), Bit("{branch}", "spooklit")],
                      [Bit("treat ", "catlit"), Bit("❯", "hotlit", bold=True)], [Bit("trick ", "red"), Bit("❯", "red", bold=True)], [Bit(" BOO! ", "on_hot", "hot", True), Bit(" {code}", "red")])

    def bar(self, c: dict[str, str], t: Tones, dark: bool, on: Callable[[str], str]) -> Bar:
        back = c["bg_alt"]
        dim = C.ensure_contrast(c["muted"], back, 4.5)
        return Bar(back, dim, "point", [Cell(" ☾ {session} ", t["on_hot"], t["hot"], True)], [Cell("doors knocked: {windows} ", dim), Cell(" {dir} ", t["on_spook"], t["spook"]), Cell(" {clock} ", t["on_hot"], t["hot"], True)],
                   [Cell(" {n} {name} ", dim)], [Cell(" {n} {name} ", t["on_slime"], t["slime"], True)], Cell(" BOO ", t["on_spook"], t["spook"], True))

    ask, rofi_size = "who is at the door?", 26
    rofi_on = "border: 0 0 0 5px; border-color: $slime;"

    def rofi_title(self) -> str:
        return "Trick or treat"

    def lock(self, k: Lock) -> list[str]:
        return locked(k, k.t["spook"], k.t["hot"], k.c["bg_alt"], 16, "knock three times")
