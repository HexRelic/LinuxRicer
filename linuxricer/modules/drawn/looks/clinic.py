"""The emergency room: folders are X-rays of what people have swallowed, every app is a pill in its blister, and the title bar has a pulse.

There is no red cross on white here, and there must not be: that emblem is protected by the Geneva Conventions. Hearts will do."""

from __future__ import annotations

import math
from typing import Callable

import cairo

from ....core import color as C
from ....core.scenes.bits import words
from ....core.scenes.ink import Ink, dice
from .. import art
from ..kit import dress, fit, locked, moved, sign
from ..look import Bar, Bit, Cell, Cut, Hand, Key, Letters, Lock, Look, Nine, Prompt, Strip, Tones
from ..shapes import N, box
from ..signs import FILES, ON_PAPER
from ..stamp import S, put, spread
from ..widgets import arrow, controls

FILM, FILM2, BONE, METAL, LIGHT, STEEL, STEEL2, TEAL, TEAL2, RED, YELLOW, GREEN, SKIN, PAD, INK = (
    "#0b1a26", "#16303f", "#7fb4c8", "#f2fcff", "#dff6fa", "#a9bcc4", "#6c828c", "#2fa9b2", "#1b737a", "#e0525f", "#f2c14e", "#4fb286", "#e3ab82", "#f3d9c1", "#12222b")
HEART = "M48 72C30 58 24 50 27 41 30 33 42 33 48 42 54 33 66 33 69 41 72 50 66 58 48 72Z"


def _bones(part: str) -> str:
    """What the rays did not go through, dim, behind the thing that was swallowed."""
    line = f'fill="none" stroke="{BONE}" stroke-linecap="round" stroke-linejoin="round"'
    blunt = f'fill="none" stroke="{BONE}"'
    if part == "ribs":
        ribs = "".join(f"M46 {20 + i * 9}C{34 - i} {15 + i * 9} {20 - i * .6:.1f} {20 + i * 9} {19 - i * .4:.1f} {31 + i * 8.6:.1f}M50 {20 + i * 9}C{62 + i} {15 + i * 9} {76 + i * .6:.1f} {20 + i * 9} {77 + i * .4:.1f} {31 + i * 8.6:.1f}" for i in range(5))
        return f'<path d="{ribs}" {line} stroke-width="3.600" opacity=".62"/><path d="M48 12V74" {blunt} stroke-width="6" stroke-dasharray="4.500 5" opacity=".75"/><path d="M46 14Q32 9 21 15M50 14Q64 9 75 15" {line} stroke-width="3" opacity=".7"/>'
    if part == "hand":
        fingers = "".join(f"M{x0} {y0}L{x1} {y1}M{x1 + dx * .18:.1f} {y1 + dy * .18:.1f}L{x1 + dx:.1f} {y1 + dy:.1f}M{x1 + dx * 1.18:.1f} {y1 + dy * 1.18:.1f}L{x1 + dx * 1.75:.1f} {y1 + dy * 1.75:.1f}" for x0, y0, x1, y1, dx, dy in ((37, 58, 30, 42, -3.5, -9), (43, 56, 40, 38, -1.5, -11), (49, 55, 50, 37, 0.5, -12), (55, 57, 60, 40, 2, -10), (34, 66, 23, 57, -6, -6)))
        return f'<path d="{fingers}" {line} stroke-width="4.200" opacity=".7"/><path d="M38 66h3M45 65h3M52 66h3M41 70h12" {line} stroke-width="4.600" opacity=".65"/><path d="M42 76v4M52 76v4" {line} stroke-width="6" opacity=".7"/>'
    if part == "skull":
        return (f'<path d="M48 10C28 10 21 24 22 37 23 45 27 48 29 52L31 62 36 64 37 72H59L60 64 65 62 67 52C69 48 73 45 74 37 75 24 68 10 48 10Z" fill="{BONE}" opacity=".5"/><ellipse cx="38" cy="41" rx="7.500" ry="7" fill="{FILM}"/><ellipse cx="58" cy="41" rx="7.500" ry="7" fill="{FILM}"/>'
                f'<path d="M48 47l-3.500 7h7z" fill="{FILM}"/><path d="M39 63v8M43.500 63.500v8M48 64v8M52.500 63.500v8M57 63v8" stroke="{FILM}" stroke-width="1.600"/>')
    if part == "spine":
        return "".join(f'<path d="M{41 - i * .4:.1f} {12 + i * 9.4:.1f}h{14 + i * .8:.1f}v6.400h-{14 + i * .8:.1f}z" fill="{BONE}" opacity=".62"/><path d="M{40 - i * .4:.1f} {15 + i * 9.4:.1f}l-7 2.500M{56 + i * .4:.1f} {15 + i * 9.4:.1f}l7 2.500" {line} stroke-width="2.800" opacity=".55"/>' for i in range(7))
    if part == "teeth":
        up = "".join(f'<path d="M{17 + i * 8} 13h7v12q0 6-1.500 10-1-6-2-6t-2 6q-1.500-4-1.500-10z" fill="{BONE}" opacity="{.75 if i not in (2, 5) else 1}"/>' for i in range(8))
        low = "".join(f'<path d="M{17 + i * 8} 76h7V64q0-6-1.500-10-1 6-2 6t-2-6q-1.500 4-1.500 10z" fill="{BONE}" opacity=".7"/>' for i in range(8))
        return up + low
    if part == "foot":
        toes = "".join(f"M{45 + i * 6.5:.1f} {52 + i * 2.5:.1f}L{57 + i * 5:.1f} {61 + i * 1.6:.1f}" for i in range(4))
        return f'<path d="M35 8V36M42 8V34" {line} stroke-width="6" opacity=".6"/><path d="M22 57Q20 46 31 43T48 50Q44 60 34 63 24 65 22 57Z" fill="{BONE}" opacity=".62"/><path d="{toes}" {line} stroke-width="4" opacity=".62"/><path d="M60 65l8 3M67 67l8 3M73 69l6 2" {line} stroke-width="3.400" opacity=".62"/>'
    if part == "arm":  # it will be fine by summer
        return f'<path d="M20 20Q17 13 24 13 27 9 31 14L50 38M55 44L72 64Q79 65 77 71 73 76 68 72" {line} stroke-width="7.500" opacity=".62"/><path d="M34 10L56 34M62 41L82 62" {line} stroke-width="5" opacity=".5"/><path d="M48 41L51 38 53 43 57 41" {line} stroke-width="1.800"/>'
    if part == "pelvis":
        return f'<path d="M48 12V34" {blunt} stroke-width="9" stroke-dasharray="5.500 3" opacity=".7"/><path d="M44 38C32 24 16 28 18 44 20 56 32 56 36 64 40 72 46 70 48 64 50 70 56 72 60 64 64 56 76 56 78 44 80 28 64 24 52 38Q48 42 44 38Z" fill="{BONE}" opacity=".52"/><ellipse cx="38.500" cy="61" rx="4.500" ry="5.500" fill="{FILM}"/><ellipse cx="57.500" cy="61" rx="4.500" ry="5.500" fill="{FILM}"/><path d="M20 58V78M76 58V78" {line} stroke-width="7" opacity=".6"/>'
    if part == "cat":  # wrong department
        return (f'<path d="M22 36Q20 26 24 22L26 13 32 19H40L46 13 47 23Q51 32 45 39 40 45 34 45 26 44 22 36Z" fill="{BONE}" opacity=".62"/><circle cx="30" cy="30" r="3.600" fill="{FILM}"/><circle cx="40" cy="30" r="3.600" fill="{FILM}"/><path d="M44 42Q62 38 72 50 82 62 78 74" {blunt} stroke-width="4.600" stroke-dasharray="4 2.600" opacity=".7"/>'
                f'<path d="M50 43q-4 9 0 16M56 42q-4 11 1 18M62 43q-2 11 3 17M42 46L38 74M48 58L46 76M72 56L64 76M76 62L74 77" {line} stroke-width="2.800" opacity=".6"/>')
    # a fish, by mistake
    return f'<path d="M20 44Q30 28 46 32L48 56Q30 60 20 44Z" fill="{BONE}" opacity=".6"/><circle cx="31" cy="41" r="3.400" fill="{FILM}"/><path d="M46 44H74M74 44L82 32M74 44L82 56" {line} stroke-width="3.600" opacity=".7"/><path d="M52 32V56M58 33V55M64 35V53M70 38V50" {line} stroke-width="2.800" opacity=".6"/>'


XRAY = {"folder": "ribs", "documents": "hand", "download": "pelvis", "music": "ribs", "pictures": "skull", "videos": "teeth", "projects": "arm", "public": "cat", "templates": "foot", "desktop": "skull", "home": "spine", "remote": "fish"}


class Clinic(Look):
    """What is a folder here? An X-ray on the light box, and what it shows. What is an app? A pill. What is a line? A heartbeat."""

    id, name = "clinic", "Emergency room (X-rays, pills, heartbeats)"
    home, late = "ER Shift", "ER Shift (Light)"
    title_size, disc, knob = 1.15, 23, 24
    key = Key("heart", "disc", line="hot", weight=1.4)  # a heart; a heartbeat for a menu
    hand = Hand(w=1.6, bars="beat", tip="double", dot="round")
    letters = Letters("♥─╮│╯─╰│", "✕□-", "!♥✓○×", "♥", "•", "┃│", "\U000f05f6")
    tabs, motion = "round", "smooth"
    shape = {"line": "line", "wide": 1, "big": "14px", "small": "9px", "hot": "hot", "on_hot": "on_hot", "paper": "bg_alt", "bar": "bg_alt", "on": "hot", "on_on": "on_hot"}
    cuts = (Cut((36, 30, 26, 30), (22, 14, 14, 14)), Cut((15, 28, 17, 28), (0, 0, 0, 0)))
    keep = frozenset({SKIN, PAD, METAL, LIGHT, STEEL, STEEL2, YELLOW, INK})
    parts = dress("9px", "14px", "1px solid $line", row_on="background: $hot; color: $on_hot; font-weight: 700; border-radius: 99px;", row_hover="background: alpha($hot, 0.14); border-radius: 99px;", item_hover="background: $hot; color: $on_hot; font-weight: 700; border-radius: 99px;",
                  button="background: $surface; color: $fg; border: 1px solid $line; border-radius: 99px; box-shadow: none;", main="background: $hot; color: $on_hot; font-weight: 700; border-radius: 99px; box-shadow: inset -9px 0 0 $pulse;", rule="background: linear-gradient(90deg, $line 0, $line 42%, $pulse 42%, $pulse 58%, $line 58%); min-height: 1px;",
                  menu="background: $bg_alt; color: $fg; border: 1px solid $line; border-top: 5px solid $hot; border-radius: 14px; box-shadow: 0 8px 22px alpha($night, 0.4); padding: 8px;", tab_on="background: $surface; color: $fg; font-weight: 700; box-shadow: inset 0 -3px 0 $pulse; border-radius: 9px 9px 0 0;",
                  switch_on="background: linear-gradient(90deg, $pulse 50%, #ffffff 50%);", knob="background: $steel; box-shadow: 0 1px 2px alpha($night, 0.5); outline: none;", tip="background: $plaster; color: $soot; border: none; border-radius: 99px; box-shadow: none; font-weight: 700;", fill="background: $pulse; border-radius: 99px;")
    more4 = f"""{arrow("$bg_alt", "1px solid $line")}
.sidebar-pane .title {{ color: $hotlit; }}
gridview {{ background: repeating-linear-gradient(0deg, alpha($hot, 0.10), alpha($hot, 0.10) 1px, alpha($hot, 0) 1px, alpha($hot, 0) 40px), repeating-linear-gradient(90deg, alpha($hot, 0.10), alpha($hot, 0.10) 1px, alpha($hot, 0) 1px, alpha($hot, 0) 40px), repeating-linear-gradient(0deg, alpha($hot, 0.045), alpha($hot, 0.045) 1px, alpha($hot, 0) 1px, alpha($hot, 0) 8px), repeating-linear-gradient(90deg, alpha($hot, 0.045), alpha($hot, 0.045) 1px, alpha($hot, 0) 1px, alpha($hot, 0) 8px), $bg; }}
{controls(24)}"""

    def tones(self, t: Tones, c: dict[str, str], dark: bool) -> None:
        hot, ink, pulse = c["accent"], "#0c1a20", c["accent2"]
        t.update(hot=hot, on_hot=C.best_fg(hot, "#ffffff", ink), hotlit=C.ensure_contrast(hot, c["bg_alt"], 4.6), pulse=pulse, on_pulse=C.best_fg(pulse, "#ffffff", ink), pulselit=C.ensure_contrast(pulse, c["bg"], 4.6), greenlit=C.ensure_contrast(c["green"], c["bg"], 4.6), line=C.mix(c["border"], hot, 0.22), plaster=SKIN, pad=PAD, soot=INK,
                 steel="#eaf3f5", tape=C.mix(c["surface"], "#cfe3e6", 0.34) if dark else "#ffffff", weave=C.mix(c["surface"], "#cfe3e6", 0.20) if dark else "#cbd9dd", trace=C.lit(hot, 0.5) if not dark else hot, well=C.mix(c["bg_alt"], "#000000", 0.3) if dark else "#ffffff")

    # ------------------------------------------------------------- pictures
    def window(self, t: Tones) -> Nine:
        """Surgical tape all the way round, and a plaster where it hurts."""
        n, e = 128, 11
        surf, k = art.sheet(n, n)
        tape, weave, edge = t["tape"], t["weave"], C.mix(t["weave"], "#000000", 0.35)
        k.box(0, 0, n, n, 9).fill(edge)
        k.box(1, 1, n - 2, n - 2, 8).fill(tape)
        k.box(1, 1, n - 2, n - 2, 8)
        with k.inside():
            for i in range(-n // 4, n // 2):
                k.line(i * 4, 0, i * 4 + n, n).line(i * 4 + n, 0, i * 4, n)
            k.stroke(weave, 0.7)
        k.box(e - 1, e - 1, n - 2 * e + 2, n - 2 * e + 2, 2).fill(edge)
        for x, y, a in ((0, 0, -1), (n, 0, 1), (n, n, -1), (0, n, 1)):
            cx, cy = x + (8.4 if x == 0 else -8.4), y + (8.4 if y == 0 else -8.4)
            with k.at(cx, cy, turn=a * math.pi / 4):
                k.box(-16, -6.2, 32, 12.4, 6).fill(C.mix(t["plaster"], "#5a2a10", 0.45))
                k.box(-15.2, -5.4, 30.4, 10.8, 5.4).fill(t["plaster"])
                k.box(-5, -4.4, 10, 8.8, 1.4).fill(t["pad"])
                for sx in (-1, 1):
                    for i in range(3):
                        for j in range(3):
                            k.dot(sx * (7.6 + i * 2.2), -2.6 + j * 2.6, 0.5).fill(C.mix(t["plaster"], "#5a2a10", 0.4))
        art.hole(k, e, e, n - 2 * e, n - 2 * e)
        return Nine(art.png(surf), (60, 60, 60, 60), (30, 30, 30, 30), "round")

    inset = (11, 11, 11, 11)

    def strip(self, t: Tones) -> Strip:
        """Four beats. The third one is in love."""
        w, h, y = 320, 25, 15.5
        surf, k = art.sheet(w, h)
        k.box(0, 0, w, h).fill(t["bg"])
        for i in range(w // 5):
            k.line(i * 5, 0, i * 5, h - 1).stroke(t["hot"], 0.5, 0.26 if i % 4 == 0 else 0.10)
        for i in range(5):
            k.line(0, 3 + i * 5, w, 3 + i * 5).stroke(t["hot"], 0.5, 0.14)
        beat = "L{a} {y}Q{b} {p} {c} {y}L{d} {y}L{e} {q}L{f} {r}L{g} {s}L{h} {y}L{i} {y}Q{j} {u} {k} {y}"
        d = f"M0 {y}"
        for n, x in enumerate((0, 80, 160, 240)):
            if n == 2:  # a heart, in one line
                d += f"L{x + 28} {y}C{x + 32} {y} {x + 35} {y + 2} {x + 40} {h - 2.6}C{x + 33} {y + 3} {x + 27} {y - 3} {x + 30} {y - 7.8}C{x + 32.5} {y - 11.4} {x + 38} {y - 10.6} {x + 40} {y - 6}C{x + 42} {y - 10.6} {x + 47.5} {y - 11.4} {x + 50} {y - 7.8}C{x + 53} {y - 3} {x + 47} {y + 3} {x + 40} {h - 2.6}C{x + 45} {y + 2} {x + 48} {y} {x + 52} {y}L{x + 80} {y}"
                continue
            v = {"a": x + 14, "b": x + 19, "c": x + 24, "d": x + 30, "e": x + 32.5, "f": x + 37, "g": x + 41.5, "h": x + 44, "i": x + 51, "j": x + 58, "k": x + 65, "y": y, "p": y - 5, "q": y + 2.6, "r": 3.4, "s": h - 3, "u": y - 7}
            d += beat.format(**v) + f"L{x + 80} {y}"
        k.round()
        k.svg(d).stroke(t["trace"], 5, 0.16)
        k.svg(d).stroke(t["trace"], 1.7)
        k.box(0, 0, w, 2).fill(t["hot"])
        return Strip(art.png(surf), w, h)

    def control(self, t: Tones, name: str, over: bool = False) -> bytes:
        """The light on the ambulance, a heart that beats, and something to calm down."""
        n = self.knob
        surf, k = art.sheet(n, n)
        k.round()
        c, line = n / 2, "#12222b"
        if name == "close":
            col = "#ff4d5e" if over else t["pulse"]
            if over:
                for a in (-2.75, -2.15, -1.57, -0.99, -0.39):
                    k.line(c + math.cos(a) * 8.6, 13 + math.sin(a) * 8.6, c + math.cos(a) * 11.4, 13 + math.sin(a) * 11.4).stroke(col, 1.7)
                k.glow(c, 12, 11.5, col, 0.7)
            k.svg(f"M{c - 6.6} 17.5L{c - 6.6} 11.5C{c - 6.6} 3.2 {c + 6.6} 3.2 {c + 6.6} 11.5L{c + 6.6} 17.5Z").fill(line)
            k.svg(f"M{c - 5.4} 17.5L{c - 5.4} 11.5C{c - 5.4} 4.8 {c + 5.4} 4.8 {c + 5.4} 11.5L{c + 5.4} 17.5Z").fill(col)
            k.svg(f"M{c - 3} 14L{c - 3} 11.2Q{c - 2.8} 8.6 {c - .6} 7.8").stroke("#ffffff", 1.4, 0.85)
            k.box(c - 8.6, 17, 17.2, 4.4, 1.6).fill(line)
            k.box(c - 7.6, 18, 15.2, 2.4, 0.9).fill("#cfdde1")
        elif name == "max":
            z = 0.31 if over else 0.27
            for grow, col in ((1.18, line), (1.0, "#4fb286" if not over else "#6fe0ab")):
                with k.at(c, c + 0.4, z * grow), k.at(-48, -53):
                    k.svg("M48 78C28 62 22 53 25 42C28 31 42 31 48 42C54 31 68 31 71 42C74 53 68 62 48 78Z").fill(col)
            if over:
                k.line(c - 2.8, c, c + 2.8, c).line(c, c - 2.8, c, c + 2.8).stroke("#ffffff", 2.1)
            else:
                k.svg(f"M{c - 5} {c}L{c - 1.8} {c}L{c - .6} {c - 2.8}L{c + 1} {c + 2.6}L{c + 2} {c}L{c + 5} {c}").stroke("#ffffff", 1.2)
        else:
            with k.at(c, c, turn=-0.5 if not over else 0):
                gap = 1.5 if over else 0
                for side, col in ((-1, YELLOW), (1, "#ffffff")):
                    k.svg(f"M{side * gap} -5.200L{side * (5 + gap)} -5.200C{side * (12 + gap)} -5.200 {side * (12 + gap)} 5.200 {side * (5 + gap)} 5.200L{side * gap} 5.200Z").fill(line)
                    k.svg(f"M{side * (gap + .5)} -4L{side * (4.8 + gap)} -4C{side * (10.3 + gap)} -4 {side * (10.3 + gap)} 4 {side * (4.8 + gap)} 4L{side * (gap + .5)} 4Z").fill(col)
                k.line(-6.5, -2, -3 - gap, -2).stroke("#ffffff", 1.2, 0.8)
                if over:
                    for i in range(3):
                        k.dot(0, -2.6 + i * 2.6, 0.8).fill(t["fg"])
        return art.png(surf)

    def plate(self, t: Tones, fill: str, bar: bool) -> str:
        hot, line, pulse = t["hot"], t["line"], t["pulse"]
        if bar:  # one beat at the left, a heart at the right
            r = 14
            y = N - 5
            return (f'<path d="{box(0, 0, N, N, (r,) * 4)}" fill="{line}"/><path d="{box(1.2, 1.2, N - 1.2, N - 1.2, (r - 1,) * 4)}" fill="{fill}"/><path d="M7 {y}H9.500L11 {y - 2.6} 12.500 {y}H14L15.400 {y + 1.4} 17.600 {y - 11} 19.800 {y + 2} 21 {y}H{N - 23}" fill="none" stroke="{hot}" stroke-width="1.500" stroke-linejoin="round" stroke-linecap="round"/>'
                    f'<path transform="translate({N - 14} {N - 9.5}) scale(.20) translate(-48 -53)" d="M48 78C28 62 22 53 25 42 28 31 42 31 48 42 54 31 68 31 71 42 74 53 68 62 48 78Z" fill="{pulse}"/>')
        r = 14
        return (f'<path d="{box(0, 0, N, N, (r,) * 4)}" fill="{line}"/><path d="{box(1.2, 1.2, N - 1.2, N - 1.2, (r - 1,) * 4)}" fill="{fill}"/><path d="M1.200 14.200Q1.200 1.200 14.200 1.200H{N - 14.2}Q{N - 1.2} 1.200 {N - 1.2} 14.200V15H1.200Z" fill="{hot}"/>'
                f'<path transform="translate(17 8.400) scale(.20) translate(-48 -53)" d="M48 78C28 62 22 53 25 42 28 31 42 31 48 42 54 31 68 31 71 42 74 53 68 62 48 78Z" fill="{t["on_hot"]}"/><path d="M{N - 12} 8.200h.1M{N - 18} 8.200h.1M{N - 24} 8.200h.1" stroke="{t["on_hot"]}" stroke-width="3" stroke-linecap="round" opacity=".7"/>')

    # ------------------------------------------------------------- GTK 3, Xfwm4
    def gtk3(self, p, t: Tones) -> None:
        p["header"] += f" border-bottom: 3px solid {t['hot']};"

    def faces(self, t: Tones, disc: Callable[..., str]) -> tuple[dict[str, str], str]:
        return {"": disc(YELLOW, INK), ".close": disc(t["pulse"], INK), ".maximize": disc("#4fb286", INK), ":hover": disc("#ffffff", INK)}, INK

    def frame3(self, t: Tones) -> tuple[str, int]:
        return f"0 0 0 5px {t['tape']}, 0 0 0 6px {t['line']}, 0 0 0 8px {t['hot']}, 0 12px 28px 4px alpha(#000000, 0.35)", 10

    def xfwm(self, b, name: str, over: bool, down: bool) -> None:
        if name in self.known:
            b.disc(INK, b.r + 1)
            b.disc({"close": "pulse", "hide": YELLOW}.get(name, "#4fb286"))
            b.sign(INK if name != "close" else "on_pulse", 2.2 if over or down else 1.6)
        else:
            b.sign("fg", 1.6)

    # ---------------------------------------------------------------- icons
    def folder(self, what: str) -> str:
        if what in FILES:
            return self._chart(what)
        if what.startswith("trash"):
            return self._sharps(what.endswith("full"))
        part = XRAY[what]
        case = f'<path d="M7 0H89Q92 0 92 3V77Q92 80 89 80H7Q4 80 4 77V3Q4 0 7 0Z" fill="{LIGHT}" stroke="{INK}" stroke-width="1.500"/><path d="M4 3Q4 0 7 0H89Q92 0 92 3V7H4Z" fill="{STEEL}" stroke="{INK}" stroke-width="1.500"/><path d="M8 2.500H88" stroke="{METAL}" stroke-width="1.200"/>'
        film = f'<path d="M10 5H86V72L82 76H10Z" fill="{FILM}"/><path d="M10 5H86V72L82 76H10Z" fill="none" stroke="{TEAL}" stroke-width="1" opacity=".7"/>'
        halo = f'<ellipse cx="48" cy="42" rx="32" ry="31" fill="{FILM2}"/><ellipse cx="48" cy="42" rx="24" ry="24" fill="{TEAL2}" opacity=".35"/>'
        side, _ = words("R" if len(what) % 2 else "L", 6.5, 78 - 2, 9.5)
        tag = f'<path d="{side}" fill="none" stroke="{METAL}" stroke-width="1.400" stroke-linecap="round" stroke-linejoin="round"/><path d="M14 71h13M14 67.500h8" stroke="{BONE}" stroke-width="1.500"/>'
        clips = "".join(f'<path d="M{x} -1h9v8h-9z" fill="{STEEL2}" stroke="{INK}" stroke-width="1"/>' for x in (20, 67))
        if what == "folder":
            thing = f'<path d="{HEART}" fill="{RED}" opacity=".3" transform="translate(5 -3) translate(48 53) scale(.80) translate(-48 -53)"/><path d="{HEART}" fill="{RED}" transform="translate(5 -3) translate(48 53) scale(.62) translate(-48 -53)"/><path d="M41 46q-1-6 5-6" fill="none" stroke="{METAL}" stroke-width="2.200" stroke-linecap="round" opacity=".9"/>'
        else:
            y, k = {"skull": (7, .70), "cat": (4, .78)}.get(part, (-8, .88))
            if what == "pictures":
                y, k = -14, .001  # the skull is the picture
            glow = moved(sign(what, TEAL, 11), 0, y, k)
            thing = f'<g opacity=".38">{glow}</g>' + moved(sign(what, METAL, 5.6), 0, y, k)
            if what == "pictures":  # it had forgotten to take them off
                thing = f'<path d="M29 41a9 8 0 1 0 18 0a9 8 0 1 0-18 0M49 41a9 8 0 1 0 18 0a9 8 0 1 0-18 0M47 40q1-2 2 0M29 39l-7-3M67 39l7-3" fill="none" stroke="{METAL}" stroke-width="2.600"/>' + moved(sign(what, METAL, 5), 26, 9, .46)
        return f"{case}{film}{halo}{_bones(part)}{thing}{tag}{clips}"

    @staticmethod
    def _chart(what: str) -> str:
        """The clipboard at the end of the bed."""
        board = f'<path d="M20 5H76Q80 5 80 9V76Q80 80 76 80H20Q16 80 16 76V9Q16 5 20 5Z" fill="{TEAL2}" stroke="{INK}" stroke-width="1.600"/><path d="M21 12H75V75H21Z" fill="{METAL}"/><path d="M34 9V4Q34 2 36 2H42Q43 -4 48 -4T54 2H60Q62 2 62 4V9Q62 12 59 12H37Q34 12 34 9Z" fill="{STEEL}" stroke="{INK}" stroke-width="1.500"/><circle cx="48" cy="1.500" r="2.200" fill="{INK}"/>'
        if what == "text":
            grid = "".join(f"M21 {20 + i * 4}H75" for i in range(6)) + "".join(f"M{25 + i * 5} 18V42" for i in range(11))
            return board + f'<path d="{grid}" stroke="{TEAL}" stroke-width=".6" opacity=".4"/><path d="M22 33H33L36 29 39 33H42L44 35 48 19 52 41 54 33H60L64 29 67 33H74" fill="none" stroke="{RED}" stroke-width="2.400" stroke-linejoin="round" stroke-linecap="round"/><path d="M27 50h42M27 58h34M27 66h42" stroke="{STEEL2}" stroke-width="3.600" stroke-linecap="round"/>'
        if what == "image":  # congratulations
            return board + f'<path d="M25 17H71V70H25Z" fill="{INK}"/><path d="M43 20H53L69 58Q48 74 27 58Z" fill="{FILM2}"/><path d="M34 55C31 44 42 37 51 41 60 45 60 56 52 60 44 63 36 61 34 55Z" fill="{INK}"/><path d="M42 47a5.500 5.500 0 1 1 8 5q4 0 5 3-4 5-10 3-5-2-4-7 0-2 1-4Z" fill="{BONE}"/><path d="M29 24h8M29 28h5" stroke="{YELLOW}" stroke-width="1.700"/><path d="M41 28l14 0M37 36l22 0" stroke="{BONE}" stroke-width="1" opacity=".5" stroke-dasharray="2 2"/>'
        body = sign("music", TEAL2, 5) if what == "audio" else f'<path d="{ON_PAPER[what]}" fill="{TEAL2 if what == "video" else "none"}" stroke="{TEAL2}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>'
        return board + f'<path d="M27 18h24" stroke="{STEEL}" stroke-width="3" stroke-linecap="round"/><g transform="translate(0 {8 if what == "archive" else -7})">{body}</g><path d="M27 69H36L39 65 42 72 44 69H69" fill="none" stroke="{RED}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>'

    @staticmethod
    def _sharps(full: bool) -> str:
        """Yellow, and nobody puts a hand into it."""
        def needle(x: float, y: float, a: float) -> str:
            return (f'<g transform="translate({x} {y}) rotate({a})"><path d="M0 -21V-15" stroke="{STEEL2}" stroke-width="3"/><path d="M-6 -22h12" stroke="{INK}" stroke-width="3.400" stroke-linecap="round"/><path d="M-4.500 -15h9v26h-9z" fill="{METAL}" stroke="{INK}" stroke-width="1.400"/><path d="M-3.600 -3h7.200v13h-7.200z" fill="{TEAL}"/><path d="M-4 -10h4M-4 -6h4M-4 -2h4" stroke="{INK}" stroke-width="1"/></g>')
        out = needle(33, 24, -22) + needle(63, 24, 22) + needle(48, 21, 2) if full else ""
        lid = f'<path d="M14 24H82V34H14Z" fill="{RED}" stroke="{INK}" stroke-width="1.700"/>' + ("" if full else f'<path d="M30 14H66Q70 14 70 18V24H26V18Q26 14 30 14Z" fill="{RED}" stroke="{INK}" stroke-width="1.700"/><path d="M36 19H60" stroke="{INK}" stroke-width="3" stroke-linecap="round" opacity=".6"/>')
        heart = f'<path transform="translate(48 55) scale(.50) translate(-48 -53)" d="M48 78C28 62 22 53 25 42 28 31 42 31 48 42 54 31 68 31 71 42 74 53 68 62 48 78Z" fill="{INK}" opacity=".85"/><path d="M41 53h4l2-4 3 8 2-4h4" fill="none" stroke="{YELLOW}" stroke-width="1.800" stroke-linejoin="round"/>'
        return f'{out}<path d="M18 32H78L73 76Q72.600 79 70 79H26Q23.400 79 23 76Z" fill="{YELLOW}" stroke="{INK}" stroke-width="1.700"/>{lid}{heart}'

    def app(self, cr: cairo.Context, s: cairo.ImageSurface, t: Callable[[str], str], seed: int) -> None:
        """One, after meals."""
        roll = dice(seed)
        k = Ink(cr, type("T", (), {"of": staticmethod(t)})(), keep=self.keep)  # type: ignore[arg-type]
        k.round()
        m, cy = S / 2, 92
        k.box(12, 15, 168, 168, 20).fill("#000000", 0.34)
        k.box(12, 10, 168, 168, 20)
        with k.inside():
            k.shade(cairo.LinearGradient(12, 10, 180, 178), [(0, "#f4fafb"), (0.45, STEEL), (0.6, "#dbe6ea"), (1, STEEL2)])
            cr.paint()
            for i in range(-15, 32):  # the foil
                k.line(i * 9, 0, i * 9 + 190, 190)
            k.stroke("#ffffff", 1.4, 0.35)
            for i in range(-15, 32):
                k.line(i * 9 + 190, 0, i * 9, 190)
            k.stroke(STEEL2, 1, 0.28)
            k.box(12, 160, 168, 20).fill((TEAL, RED, TEAL, GREEN, YELLOW)[seed % 5])  # what it is called, if anybody could read it
            d, long = words(("50 MG", "1X DAILY", "NO REFILL", "10 PCS", "ASK A DR.")[seed % 5], 9)
            with k.at(m - long / 2, 164.5):
                k.svg(d).stroke(METAL if seed % 5 != 4 else INK, 1.9)
        k.box(12, 10, 168, 168, 20).stroke(INK, 2.6)
        k.dot(m, cy + 1, 71).fill(INK, 0.22)
        k.dot(m, cy, 69).fill(STEEL2, 0.75)
        k.dot(m, cy, 67.5)
        k.shade(cairo.RadialGradient(m, cy, 30, m, cy, 68), [(0, "#c3d3d8"), (0.8, "#b0c3ca"), (1, "#eef6f8")])
        cr.fill()
        ground = ("#fbfeff", "#fbfeff", "#d8f3f2", "#ffe3e0", "#fff3cf")[int(roll() * 5)]
        k.dot(m + 2, cy + 6, 56).fill(INK, 0.32)
        k.dot(m, cy + 2.5, 56).fill(C.mix(ground, STEEL2, 0.55))
        k.dot(m, cy, 56).fill(ground)
        k.dot(m, cy, 50.5).stroke(C.mix(ground, STEEL2, 0.35), 2)
        flat, x, y = fit(s, 70, 82, cy)
        spread(cr, flat, x, y + 1.3, 1.4, C.mix(ground, STEEL2, 0.6), 12)
        put(cr, flat, x, y)
        k.dot(m, cy, 67.5)
        with k.inside():  # the bubble
            k.shade(cairo.RadialGradient(m - 14, cy - 20, 30, m, cy, 68), [(0, "#ffffff", 0), (0.86, "#ffffff", 0.05), (1, "#ffffff", 0.55)])
            cr.paint()
        cr.new_path()
        cr.arc(m, cy, 59, 3.45, 4.55)
        k.stroke("#ffffff", 7.5, 0.80)
        cr.new_path()
        cr.arc(m, cy, 59, 4.75, 4.88)
        k.stroke("#ffffff", 7.5, 0.80)
        cr.new_path()
        cr.arc(m, cy, 60, 0.5, 1.15)
        k.stroke("#ffffff", 4, 0.5)
        k.dot(m, cy, 68.5).stroke(INK, 1.6, 0.55)

    # ---------------------------------------------------------------- words
    def prompt(self, nerd: bool) -> Prompt:
        return Prompt([Bit("♥ ", "pulselit"), Bit("{dir}", "hotlit", bold=True)], [Bit(" + ", "muted"), Bit("{branch}", "greenlit")],
                      [Bit("-^v-", "greenlit", bold=True), Bit("❯", "hotlit", bold=True)], [Bit("----", "red", bold=True), Bit("❯", "red", bold=True)], [Bit("code blue: {code}", "red")])

    def bar(self, c: dict[str, str], t: Tones, dark: bool, on: Callable[[str], str]) -> Bar:
        back = c["bg_alt"]
        dim = C.ensure_contrast(c["muted"], back, 4.5)
        return Bar(back, dim, "round", [Cell(" ♥ {session} ", t["on_pulse"], t["pulse"], True), Cell("  ", INK, "#ffffff")],
                   [Cell("{shift} shift ", dim), Cell(" {dir} ", c["fg"], c["surface"]), Cell(" {clock} ", t["on_hot"], t["hot"], True)],
                   [Cell(" bed {n}: {name} ", dim)], [Cell(" bed {n}: {name} ", t["on_hot"], t["hot"], True)], Cell(" CLEAR! ", INK, YELLOW, True), " ")

    ask, rofi_size = "where does it hurt?", 20
    rofi_field = "border: 1px; border-color: $line; border-radius: 99px; background-color: $well;"
    rofi_on = "border-radius: 99px;"

    def rofi_title(self) -> str:
        return "Reception"

    def lock(self, k: Lock) -> list[str]:
        t = k.t
        return [*locked(k, t["pulse"], t["hot"], k.c["bg_alt"], 24, "♥  visiting hours are over", 2), k.shape(600, 10, 0, 200, k.rgb(t["hot"]), k.rgb(t["hot"]), 5, thick=0)]
