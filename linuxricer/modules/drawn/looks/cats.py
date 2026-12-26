"""Cats: every folder is a cardboard box, and every box is taken. Tails hang from the title bar, and the window has fur."""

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

GINGER, STRIPE, CREAM, PINK, CARD, CARD2, CARD3, TAPE, INK, TEAL = "#ff9e4a", "#d9651a", "#fff1dc", "#f2938c", "#c99a66", "#a87a48", "#8a6036", "#e6cda0", "#2b1a0e", "#5fc8be"
GREY, GREY2, COAL, COAL2 = "#a8a29c", "#7d766f", "#4a403a", "#2f2723"
COATS = {"ginger": (GINGER, STRIPE, CREAM), "cream": ("#ffd9a6", "#f0ac62", CREAM), "grey": (GREY, GREY2, "#efeae4"), "coal": (COAL, COAL2, CREAM), "patch": (CREAM, GINGER, CREAM)}
HEAD = "M-17 -4 L-16.500 -20 L-5.500 -12.500 Q0 -14 5.500 -12.500 L16.500 -20 L17 -4 C19 8 10 14 0 14 C-10 14 -19 8 -17 -4Z"


def _head(x: float, y: float, k: float = 1.0, mood: str = "open", coat: str = "ginger", turn: float = 0.0) -> str:
    """A cat's head around x, y, as SVG. Moods: open, asleep, wink, wide, cross, up; "back" is one that ignores you."""
    fur, stripe, white = COATS[coat]
    out = f'<g transform="translate({x} {y}) rotate({turn}) scale({k})"><path d="{HEAD}" fill="{fur}" stroke="{INK}" stroke-width="{1.8 / k:.2f}" stroke-linejoin="round"/>'
    if coat == "patch":
        out += f'<path d="M1 -13.500Q3 -13.500 5.500 -12.500L16.500 -20 17 -4C17.500 1 16 5 13 8 6 6 2 -2 1 -13.500Z" fill="{stripe}"/><path d="M-17 -4L-16.500 -20 -9 -15Q-9 -8 -17 -4Z" fill="{COAL}"/>'
    else:
        out += f'<path d="M0 -13V-6.500M-4.600 -12.500 -4 -8M4.600 -12.500 4 -8" fill="none" stroke="{stripe}" stroke-width="2.200" stroke-linecap="round"/>'
        out += f'<path d="M-17 1.500l5 .6M-16 6l4.500 -.8M17 1.500l-5 .6M16 6l-4.500 -.8" fill="none" stroke="{stripe}" stroke-width="1.900" stroke-linecap="round"/>'
    if mood == "back":
        return out + f'<path d="M-14.500 -16l1 9M14.500 -16l-1 9" stroke="{stripe}" stroke-width="2.200" stroke-linecap="round" fill="none"/><path d="M-6 0Q0 3 6 0M-7 6Q0 9 7 6" fill="none" stroke="{stripe}" stroke-width="2.400" stroke-linecap="round"/></g>'
    out += f'<path d="M-14.500 -8 -14.200 -15.500 -8.500 -11ZM14.500 -8 14.200 -15.500 8.500 -11Z" fill="{PINK}"/><ellipse cx="-3.700" cy="6.600" rx="5" ry="4.300" fill="{white}"/><ellipse cx="3.700" cy="6.600" rx="5" ry="4.300" fill="{white}"/>'
    out += f'<path d="M-2.400 2.600H2.400L0 5.200Z" fill="{PINK}" stroke="{INK}" stroke-width=".7"/><path d="M0 5.200V7M-3.600 7.600Q-1.600 9.600 0 7.200 1.600 9.600 3.600 7.600" fill="none" stroke="{INK}" stroke-width="1.100" stroke-linecap="round"/>'
    eye, shut = "#8fd46a" if coat != "coal" else "#ffd24a", f'fill="none" stroke="{INK}" stroke-width="1.700" stroke-linecap="round"'
    for d in (-1, 1):
        if mood == "asleep" or (mood == "wink" and d > 0):
            out += f'<path d="M{d * 7 - 3.4} -2.500Q{d * 7} 1 {d * 7 + 3.4} -2.500" {shut}/>'
        elif mood == "cross":
            out += f'<circle cx="{d * 7}" cy="-1.800" r="4" fill="{eye}" stroke="{INK}" stroke-width=".9"/><circle cx="{d * 5.2}" cy="-.6" r="2.100" fill="{INK}"/>'
        else:
            wide, tall, up = (3.0, 3.4, -.3) if mood == "wide" else (1.1, 3.4, 0) if mood == "open" else (1.8, 2.4, -1.6)
            out += f'<ellipse cx="{d * 7}" cy="-1.800" rx="4" ry="4.200" fill="{eye}" stroke="{INK}" stroke-width=".9"/><ellipse cx="{d * 7}" cy="{-1.8 + up}" rx="{wide}" ry="{tall}" fill="{INK}"/><circle cx="{d * 7 + 1.2}" cy="-3.400" r="1" fill="#ffffff"/>'
    return out + "</g>"


def _paw(x: float, y: float, coat: str = "ginger", h: float = 9) -> str:
    fur, stripe, white = COATS[coat]
    return f'<path d="M{x - 5} {y}V{y + h - 4}Q{x - 5} {y + h} {x} {y + h}T{x + 5} {y + h - 4}V{y}Z" fill="{white}" stroke="{INK}" stroke-width="1.500"/><path d="M{x - 5} {y}H{x + 5}V{y + 1.5}H{x - 5}Z" fill="{fur}"/><path d="M{x - 1.7} {y + h - 4}v3M{x + 1.7} {y + h - 4}v3" stroke="{INK}" stroke-width="1" fill="none"/>'


def _tail(d: str, coat: str = "ginger", wide: float = 7) -> str:
    """A tail along a line, with its rings."""
    fur, stripe, white = COATS[coat]
    end = 'fill="none" stroke-linecap="round"'
    return f'<path d="{d}" stroke="{INK}" stroke-width="{wide + 3}" {end}/><path d="{d}" stroke="{fur}" stroke-width="{wide}" {end}/><path d="{d}" stroke="{stripe}" stroke-width="{wide}" fill="none" stroke-dasharray="3 6"/>'


def _cat(what: str) -> tuple[str, str]:
    """Who lives in this box: (behind its front, before it)."""
    if what == "documents":  # asleep on the paperwork
        return "", (f'<path d="M18 38C14 22 34 12 54 13 74 13 88 22 86 38Z" fill="{GINGER}" stroke="{INK}" stroke-width="1.800"/><path d="M48 13.500Q46 20 49 25M58 13.500Q57 20 60 26M68 15.500Q68 22 71 27M77 20Q78 25 80 29" fill="none" stroke="{STRIPE}" stroke-width="3" stroke-linecap="round"/>'
                    + _tail("M82 36C92 40 92 52 84 58") + _head(28, 22, .92, "asleep") + f'<path d="M14 38q0-7 7-7h12q6 0 6 7z" fill="{CREAM}" stroke="{INK}" stroke-width="1.500"/>')
    if what == "download":  # something was at the bottom of it
        return (_tail("M52 14C54 2 64 6 62 -2") + f'<path d="M26 40C22 18 34 9 49 9 66 9 75 20 71 40Z" fill="{GINGER}" stroke="{INK}" stroke-width="1.800"/><path d="M27 25q7 3 10 0M71 25q-7 3-10 0M27 32q8 3 12 0M70 32q-8 3-12 0" fill="none" stroke="{STRIPE}" stroke-width="3" stroke-linecap="round"/>'
                + f'<path d="M20 26q-3-11 5-13 8 0 8 11l-2 9zM77 26q3-11-5-13-8 0-8 11l2 9z" fill="{GINGER}" stroke="{INK}" stroke-width="1.600"/><path d="M21 16q4-5 9 0M67 16q4-5 9 0" fill="none" stroke="{CREAM}" stroke-width="4" stroke-linecap="round"/>', "")
    if what == "music":
        return (_head(48, 19, 1.12, "asleep") + f'<path d="M28 18C26 -8 70 -8 68 18" fill="none" stroke="{INK}" stroke-width="5.500"/><path d="M28 18C26 -8 70 -8 68 18" fill="none" stroke="{TEAL}" stroke-width="2.800"/><path d="M23 13h8v15h-8q-4-7 0-15zM73 13h-8v15h8q4-7 0-15z" fill="{TEAL}" stroke="{INK}" stroke-width="1.600"/>', _paw(34, 34) + _paw(62, 34))
    if what == "pictures":
        return (_head(48, 20, 1.12, "wink", "patch", -8), f'<path d="M48 39 37 33V45ZM48 39 59 33V45Z" fill="{TEAL}" stroke="{INK}" stroke-width="1.400" stroke-linejoin="round"/><circle cx="48" cy="39" r="3" fill="{CREAM}" stroke="{INK}" stroke-width="1.200"/>')
    if what == "videos":  # the back of a critic
        return _tail("M74 34C84 26 72 16 82 6") + _head(44, 20, 1.15, "back"), ""
    if what == "projects":  # yarn
        return (_head(38, 20, 1.08, "cross"), f'<path d="M66 34C54 44 30 28 22 40S30 74 14 71" fill="none" stroke="{TEAL}" stroke-width="2"/><circle cx="72" cy="27" r="11" fill="{TEAL}" stroke="{INK}" stroke-width="1.600"/><path d="M63 22q9-5 17 3M62 28q9-7 19 1M64 34q6-9 16-1M70 16.500q-6 10 0 21M77 17.500q-7 10-1 20" fill="none" stroke="{INK}" stroke-width="1" opacity=".55"/>' + _paw(56, 31))
    if what == "public":
        return _head(64, 21, .95, "open", "grey", 6) + _head(32, 19, .98, "open", "ginger", -6), _paw(24, 34, "ginger", 8) + _paw(40, 34, "ginger", 8) + _paw(57, 34, "grey", 8) + _paw(72, 34, "grey", 8)
    if what == "templates":  # if I fits, I sits
        return (f'<path d="M12 36C6 22 16 14 26 17L70 17C80 14 90 22 84 36Z" fill="{COATS["cream"][0]}" stroke="{INK}" stroke-width="1.800"/><path d="M13 26q6 1 9-2M83 26q-6 1-9-2" fill="none" stroke="{COATS["cream"][1]}" stroke-width="2.800" stroke-linecap="round"/>' + _head(48, 18, 1.0, "asleep", "cream"),
                f'<path d="M7 35C6 45 14 48 18 42 22 50 30 50 33 42 38 47 44 46 46 40 52 48 60 47 63 41 67 49 76 49 78 42 83 47 90 44 89 35Z" fill="{COATS["cream"][0]}" stroke="{INK}" stroke-width="1.600" stroke-linejoin="round"/><path d="M7 33H89V37H7Z" fill="{COATS["cream"][0]}"/>')
    if what == "desktop":  # on top, where a cat belongs
        return "", (_tail("M64 32C78 34 82 24 76 16", "coal") + f'<path d="M32 37C30 24 36 16 48 16 60 16 66 24 64 37Z" fill="{COAL}" stroke="{INK}" stroke-width="1.600"/><path d="M42 37C40 28 44 22 48 22S56 28 54 37Z" fill="{CREAM}"/>' + _head(48, 7, .82, "wide", "coal") + f'<path d="M38 37q0-5 4.500-5t4.500 5zM49 37q0-5 4.500-5t4.500 5z" fill="{CREAM}" stroke="{INK}" stroke-width="1.300"/>')
    if what == "home":  # a circle, fast asleep
        return "", (f'<path d="M12 38Q12 26 24 27H72Q84 26 84 38Z" fill="{TEAL}" stroke="{INK}" stroke-width="1.600"/><ellipse cx="48" cy="20" rx="29" ry="15" fill="{GINGER}" stroke="{INK}" stroke-width="1.800"/><path d="M44 5.500Q42 12 45 16M54 5.500Q53 12 57 16M64 8Q63 14 67 18M71 13Q71 18 74 21" fill="none" stroke="{STRIPE}" stroke-width="3" stroke-linecap="round"/>'
                    + _head(30, 20, .78, "asleep", turn=-14) + _tail("M75 24C66 34 48 35 34 31", wide=6.5))
    if what == "remote":  # looks out of it as if there were a window
        return _tail("M22 34C10 30 20 18 12 8") + _head(50, 19, 1.12, "up", "grey", 8), _paw(38, 34, "grey") + _paw(64, 34, "grey")
    return _head(48, 21, 1.15, "wide"), _paw(32, 34) + _paw(64, 34)


class Cats(Look):
    """What is a folder here? A box somebody is in. What is an app? A cat with a mark on its belly. What is a line? A tail."""

    id, name = "cats", "Cats (boxes, paws, ginger fur)"
    home, late = "Orange Cats", "Orange Cats (Light)"
    title_size, disc, knob = 1.15, 23, 24
    key = Key("cat", trim="ears", line="fur", weight=1.8, nudge=(0, 1))  # the head of a cat; three tails for a menu
    hand = Hand(w=1.9, lens="cat", bars="tails", dot="round")
    letters = Letters("◢─◣│╯─╰│", "✕□-", "!◕✓◡×", "›", "•", "┃│", "\U000f011b")
    tabs, motion = "round", "bouncy"
    shape = {"line": "fur", "wide": 2, "big": "18px", "small": "12px", "hot": "hot", "on_hot": "on_hot", "paper": "bg_alt", "bar": "bg_alt", "on": "teal", "on_on": "on_teal"}
    cuts = (Cut((36, 36, 26, 36), (22, 16, 14, 16)), Cut((15, 24, 15, 24), (0, 0, 0, 0)))
    keep = frozenset({CARD, CARD2, CARD3, TAPE, GREY, GREY2, COAL, COAL2, "#ffffff"})
    parts = dress("12px", "18px", "2px solid $line", header="+ padding-top: 2px;", button_hover="background: $pick; color: $fg; border-color: $fur;", main="background: $hot; color: $on_hot; font-weight: 700; border: 2px solid $stripe;",
                  row_on="background: $hot; color: $on_hot; font-weight: 700; border-radius: 14px 14px 14px 5px;", item_hover="background: $hot; color: $on_hot; font-weight: 700; border-radius: 14px 14px 14px 5px;",
                  menu="background: $bg_alt; color: $fg; border: 3px solid $fur; border-radius: 18px; box-shadow: 0 8px 22px alpha($night, 0.5); padding: 8px;", rule="background: $line; min-height: 2px; border-radius: 2px;",
                  switch_on="background: $teal;", knob="background: $cream; box-shadow: 0 1px 2px alpha($night, 0.5); outline: none;", mark_on="background: $teal; color: $on_teal; border: 2px solid $teal; box-shadow: none;",
                  thing_on="background: $pick; color: $fg; box-shadow: inset 0 0 0 3px $hot; border-radius: 18px;", tip="background: $cream; color: $soot; border: none; border-radius: 12px 12px 12px 4px; box-shadow: none; font-weight: 700;",
                  fill="background: repeating-linear-gradient(90deg, $hot 0, $hot 12px, $stripe 12px, $stripe 17px); border-radius: 99px;", bar="background: $bg_alt; color: $fg; border: 2px solid $fur; border-radius: 16px; box-shadow: none;")
    more4 = f"""{arrow("$bg_alt", "3px solid $fur")}
.sidebar-pane .title {{ color: $hotlit; }}
gridview {{ background: linear-gradient(118deg, alpha($sun, 0) 18%, alpha($sun, 0.13) 18.200%, alpha($sun, 0.13) 40%, alpha($sun, 0) 40.200%, alpha($sun, 0) 46%, alpha($sun, 0.10) 46.200%, alpha($sun, 0.10) 62%, alpha($sun, 0) 62.200%), $bg; }}
{controls(24)}"""

    def tones(self, t: Tones, c: dict[str, str], dark: bool) -> None:
        hot, ink, teal = c["accent"], "#241406", c["accent2"]
        t.update(hot=hot, on_hot=C.best_fg(hot, "#fffaf1", ink), hotlit=C.ensure_contrast(hot, c["bg_alt"], 4.6), teal=teal, on_teal=C.best_fg(teal, "#fffaf1", ink), teallit=C.ensure_contrast(teal, c["bg"], 4.6), fur=hot if dark else C.mix(hot, "#ffb870", 0.35),
                 stripe=C.mix(hot, "#8a2f00", 0.42), cream="#fff1dc", soot="#2b1a0e", pink="#f2938c", outline="#170e06" if dark else "#5a3413", line=C.mix(c["border"], hot, 0.28), sun="#ffc46b" if dark else "#ffa63d", well=C.mix(c["bg_alt"], "#000000", 0.3) if dark else "#fffdf8")

    # ------------------------------------------------------------- pictures
    def window(self, t: Tones) -> Nine:
        """Fur: ginger, with tabby stripes from the outside in, and a white sock at every corner."""
        n, e, roll = 128, 11, dice(5)
        surf, k = art.sheet(n, n)
        fur, stripe, line = t["fur"], t["stripe"], t["outline"]
        k.box(0, 0, n, n, 17).fill(line)
        k.box(1.3, 1.3, n - 2.6, n - 2.6, 15.8).fill(fur)
        k.round()
        for turn in range(4):  # the stripes stand on the same places on every side, so that they repeat
            with k.at(n / 2, n / 2, turn=turn * math.pi / 2):
                for i in range(6):
                    x = -30 + i * 10 + 5
                    long = 5.4 if i % 2 else 7.6
                    k.svg(f"M{x - 2.2} {-n / 2 + 1.3}Q{x - .6} {-n / 2 + 4} {x + roll() - .5} {-n / 2 + 1.3 + long}Q{x + .9} {-n / 2 + 4} {x + 2.4} {-n / 2 + 1.3}Z").fill(stripe)
        for x, y, a in ((0, 0, 0), (n, 0, 1), (n, n, 2), (0, n, 3)):
            with k.at(x, y, turn=a * math.pi / 2):
                k.svg("M1.3 24C1.3 6 6 1.3 24 1.3L24 9C22 11 18 9.600 17 11C15 13 14 14 13 16.500C10 18 11 22 9 24Z").fill(t["cream"])
                k.svg("M10.5 6.2L13.6 10.6M6.2 10.5L10.6 13.6").stroke(line, 1.3)
        k.box(e - 1.3, e - 1.3, n - 2 * e + 2.6, n - 2 * e + 2.6, 9.4).fill(line)
        art.hole(k, e, e, n - 2 * e, n - 2 * e)
        return Nine(art.png(surf), (68, 68, 68, 68), (34, 34, 34, 34), "round")

    inset = (11, 11, 11, 11)

    def strip(self, t: Tones) -> Strip:
        """Somebody lies on every title bar. What hangs down is a tail, or a paw."""
        w, h = 288, 24
        surf, k = art.sheet(w, h)
        k.box(0, 0, w, h).fill(t["bg"])
        k.round()
        coats = {"g": (t["fur"], t["stripe"], t["cream"]), "s": (GREY, GREY2, "#efeae4"), "b": (COAL, COAL2, "#fff1dc"), "c": ("#ffd9a6", "#f0ac62", "#fff1dc")}

        def tail(x: float, y: float, curl: float, coat: str) -> None:
            fur, stripe, _ = coats[coat]
            d = f"M{x} -2C{x} {y * .5} {x + curl * .2} {y} {x + curl * .6} {y}C{x + curl} {y} {x + curl * 1.1} {y - 5} {x + curl * .8} {y - 7}"
            for col, wide in ((t["outline"], 7.2), (fur, 5)):
                k.svg(d).stroke(col, wide)
            k.c.set_dash([2, 5])
            k.c.set_line_cap(cairo.LINE_CAP_BUTT)
            k.svg(d).stroke(stripe, 5)
            k.c.set_dash([])
            k.round()

        def paw(x: float, y: float, coat: str) -> None:
            fur, stripe, white = coats[coat]
            k.box(x - 4.8, -8, 9.6, y + 8, 4.8).fill(t["outline"])
            k.box(x - 3.7, -8, 7.4, y + 6.9, 3.7).fill(white)
            k.box(x - 3.7, -8, 7.4, y + 1).fill(fur)
            for d in (-1.3, 1.3):
                k.line(x + d, y - 4.4, x + d, y - 2).stroke(t["outline"], 0.9)
        tail(26, 19, 13, "g")
        paw(66, 14, "g")
        paw(80, 17, "g")
        tail(118, 17, -12, "b")
        paw(150, 13, "s")
        paw(164, 13, "s")
        tail(200, 20, 12, "c")
        paw(236, 18, "g")
        tail(270, 15, -9, "s")
        k.box(0, 0, w, 3.6).fill(t["outline"])
        k.box(0, 0, w, 2.4).fill(t["fur"])
        return Strip(art.png(surf), w, h)

    def control(self, t: Tones, name: str, over: bool = False) -> bytes:
        """A paw (it has claws), an eye that opens wide, and a ball of yarn."""
        n = self.knob
        surf, k = art.sheet(n, n)
        k.round()
        c, line = n / 2, t["outline"]
        if name == "close":
            if over:
                for x, y, a in ((4.4, 7.6, -0.5), (9.3, 3.6, -0.15), (14.7, 3.6, 0.15), (19.6, 7.6, 0.5)):
                    with k.at(x, y, turn=a):
                        k.svg("M-1.9 0Q-.6 -5.200 1.200 -6.800Q1 -3 1.900 0Z").fill(t["fg"])
            for grow, col in ((1.3, line), (0, t["red"] if over else t["pink"])):
                for x, y in ((4.4, 9.6), (9.3, 5.8), (14.7, 5.8), (19.6, 9.6)):
                    k.oval(x, y, 2.3 + grow, 2.9 + grow)
                k.svg(f"M{c} {10.4 - grow}C{15.6 + grow} {10.4 - grow} {18.6 + grow} {15.5 - grow} {17.8 + grow} {18.6 + grow}C{16.6 + grow} {21.4 + grow} {14 + grow} {19.8 + grow} {c} {19.8 + grow}C{10 - grow} {19.8 + grow} {7.4 - grow} {21.4 + grow} {6.2 - grow} {18.6 + grow}C{5.4 - grow} {15.5 - grow} {8.4 - grow} {10.4 - grow} {c} {10.4 - grow}Z").fill(col)
            return art.png(surf)
        if name == "max":
            k.dot(c, c, 10).fill(line)
            k.dot(c, c, 8.7).fill("#8fd46a")
            k.dot(c, c, 8.7)
            with k.inside():
                k.dot(c, c + 5, 8).fill("#c8ec8e", 0.7)
            k.oval(c, c, 5.8 if over else 1.7, 6.2 if over else 7).fill("#1c1208")
            k.dot(c + 2.6, c - 3.4, 1.9).fill("#ffffff")
            return art.png(surf)
        turn = 0.9 if over else 0
        k.dot(c, c, 9.6).fill(line)
        k.dot(c, c, 8.4).fill(t["teal"])
        k.dot(c, c, 8.4)
        with k.inside(), k.at(c, c, turn=turn):
            for i in range(-3, 4):
                k.c.move_to(-9, i * 2.7 - 2)
                k.quad(0, i * 2.7 + 2.5, 9, i * 2.7 - 2).stroke(line, 0.9, 0.7)
            for i in range(3):
                k.c.move_to(-7 + i * 3, -9)
                k.quad(-1 + i * 3, 0, -7 + i * 3, 9).stroke(line, 0.9, 0.7)
        if over:
            k.line(c - 4, c, c + 4, c).stroke(t["cream"], 2.4)
        else:
            k.c.move_to(c + 6.4, c + 6.6)
            k.quad(c + 9.8, c + 10.6, c + 11, c + 8).stroke(t["teal"], 1.6)
        return art.png(surf)

    def plate(self, t: Tones, fill: str, bar: bool) -> str:
        fur, line, stripe = t["fur"], t["outline"], t["stripe"]
        if bar:  # a cat that is very, very long
            stripes = "".join(f'<path d="M{x} 1.500q1.500 4 0 8M{x} {N - 1.5}q1.500-4 0-8" stroke="{stripe}" stroke-width="3" fill="none" stroke-linecap="round"/>' for x in (12, 19, N - 19, N - 12))
            return f'<path d="{box(0, 0, N, N, (15,) * 4)}" fill="{line}"/><path d="{box(1.2, 1.2, N - 1.2, N - 1.2, (14,) * 4)}" fill="{fur}"/><path d="{box(3.6, 3.6, N - 3.6, N - 3.6, (12,) * 4)}" fill="{fill}"/><g clip-path="none">{stripes}</g>'
        ears = "".join(f'<g transform="translate({x} 0) scale({d} 1)"><path d="M5 26Q3 6 6 2 8 -1 12 3L27 14Z" fill="{fur}" stroke="{line}" stroke-width="2.400" stroke-linejoin="round"/><path d="M9 15Q8 9 9.500 7L18 13.500Z" fill="{t["pink"]}"/></g>' for x, d in ((0, 1), (N, -1)))
        whisk = "".join(f'<path d="M{x} {y}h{d * 7}" stroke="{stripe}" stroke-width="2.600" stroke-linecap="round"/>' for x, d in ((3.5, 1), (N - 3.5, -1)) for y in (N - 24, N - 18))
        return f'{ears}<path d="{box(1.2, 11, N - 1.2, N - 1.2, (20,) * 4)}" fill="{fur}" stroke="{line}" stroke-width="2.400"/><path d="{box(5, 15, N - 5, N - 5, (16,) * 4)}" fill="{fill}"/>{whisk}'

    # ------------------------------------------------------------- GTK 3, Xfwm4
    def gtk3(self, p, t: Tones) -> None:
        p["header"] += f" border-bottom: 4px solid {t['fur']};"

    def faces(self, t: Tones, disc: Callable[..., str]) -> tuple[dict[str, str], str]:
        return {"": disc(t["teal"], t["outline"]), ".close": disc(t["pink"], t["outline"]), ".maximize": disc("#8fd46a", t["outline"]), ":hover": disc(t["fur"], t["outline"])}, "#1c1208"

    def frame3(self, t: Tones) -> tuple[str, int]:
        return f"0 0 0 1px {t['outline']}, 0 0 0 6px {t['fur']}, 0 0 0 7px {t['outline']}, 0 12px 28px 4px alpha(#000000, 0.4)", 12

    def xfwm(self, b, name: str, over: bool, down: bool) -> None:
        if name in self.known:
            b.disc("outline", b.r + 1)
            b.disc({"close": "pink", "hide": "teal"}.get(name, "#8fd46a"))
            b.sign("#1c1208", 2.2 if over or down else 1.6)
        else:
            b.sign("fg", 1.6)

    # ---------------------------------------------------------------- icons
    def folder(self, what: str) -> str:
        if what in FILES:
            return self._paper(what)
        if what.startswith("trash"):
            return self._bin(what.endswith("full"))
        behind, before = _cat(what)
        flaps = f'<path d="M7 36 -1 24 20 25 26 36Z" fill="{CARD2}" stroke="{INK}" stroke-width="1.400" stroke-linejoin="round"/><path d="M89 36 97 24 76 25 70 36Z" fill="{CARD2}" stroke="{INK}" stroke-width="1.400" stroke-linejoin="round"/>' if what not in ("documents", "home", "desktop") else ""
        hole = f'<path d="M7 27H89V40H7Z" fill="{CARD3}" stroke="{INK}" stroke-width="1.400"/>' if flaps else ""
        front = f'<path d="M6 36H90V76Q90 79 87 79H9Q6 79 6 76Z" fill="{CARD}" stroke="{INK}" stroke-width="1.800"/><path d="M41 36.900H55V46L52.500 44.500 50 46.500 47 44.500 44 46.500 41 45Z" fill="{TAPE}"/><path d="M7 72H89V76Q89 78 87 78H9Q7 78 7 76Z" fill="{CARD2}"/><path d="M12 41v26M84 41v26" stroke="{CARD2}" stroke-width="1.200" stroke-dasharray="2 2"/>'
        mark = f'<g transform="translate(48 60) scale(.27)"><ellipse cx="-24" cy="-14" rx="10" ry="14"/><ellipse cx="-9" cy="-30" rx="10" ry="14"/><ellipse cx="13" cy="-30" rx="10" ry="14"/><ellipse cx="28" cy="-14" rx="10" ry="14"/><path d="M2-10C18-10 32 14 26 26 20 38 10 28 2 28S-16 38-22 26C-28 14-14-10 2-10Z"/></g>'
        print_ = f'<g fill="{INK}" opacity=".88">{mark}</g>' if what == "folder" else f'<g opacity=".88">{moved(sign(what, INK, 4.8), 0, 4, .72)}</g>'
        back = "" if flaps else f'<path d="M8 36 13 31H83L88 36Z" fill="{CARD2}" stroke="{INK}" stroke-width="1.400" stroke-linejoin="round"/>'
        return f"{hole}{flaps}{behind}{back}{front}{print_}{before}"

    @staticmethod
    def _paper(what: str) -> str:
        """A sheet with ears. The tail has been on the ink pad."""
        out = _tail("M72 70C90 72 92 56 82 48", wide=6) + f'<path d="M19 24 20 3 36 13H60L76 3 77 24V74Q77 79 72 79H24Q19 79 19 74Z" fill="{CREAM}" stroke="{INK}" stroke-width="1.800" stroke-linejoin="round"/><path d="M23.500 17 24 9 31 13.500ZM72.500 17 72 9 65 13.500Z" fill="{PINK}"/>'
        if what == "text":
            return out + f'<path d="M29 28h38M29 38h38M29 48h27" stroke="{GINGER}" stroke-width="4.200" stroke-linecap="round"/><g fill="{PINK}" transform="translate(62 64) scale(.17) rotate(14)"><ellipse cx="-24" cy="-14" rx="10" ry="14"/><ellipse cx="-9" cy="-30" rx="10" ry="14"/><ellipse cx="13" cy="-30" rx="10" ry="14"/><ellipse cx="28" cy="-14" rx="10" ry="14"/><path d="M2-10C18-10 32 14 26 26 20 38 10 28 2 28S-16 38-22 26C-28 14-14-10 2-10Z"/></g>'
        if what == "image":
            return out + f'<path d="M27 22H69V68H27Z" fill="{TEAL}" stroke="{INK}" stroke-width="1.500"/><circle cx="60" cy="31" r="4.500" fill="{TAPE}"/><path d="M27.800 60h40.400v7.300h-40.400z" fill="{CARD}"/>' + _head(46, 51, .92, "open")
        inner = notes_ if (notes_ := sign("music", STRIPE, 4.8)) and what == "audio" else f'<path d="{ON_PAPER.get(what, "")}" fill="{STRIPE if what == "video" else "none"}" stroke="{STRIPE}" stroke-width="4.800" stroke-linecap="round" stroke-linejoin="round"/>'
        return out + f'<g transform="translate(0 {8 if what == "archive" else -6})">{inner}</g>'

    @staticmethod
    def _bin(full: bool) -> str:
        """The bin, sharpened. Full, it smells wonderful."""
        bones = "".join(f'<path d="M56 30V-2M47 8h18M48 15h16M49 22h14" fill="none" stroke="{col}" stroke-width="{3.2 + more}" stroke-linecap="round"/><path d="M56 0C48 0 47 -9 56 -12 65 -9 64 0 56 0Z" fill="{col}" stroke="{col}" stroke-width="{more}"/>' for col, more in ((INK, 3), (CREAM, 0)))
        fish = (f'<g transform="translate(6 7) rotate(18 56 24) scale(.92)">{bones}<circle cx="58" cy="-6" r="1.600" fill="{INK}"/></g>' + _head(33, 19, .92, "wide")) if full else ""
        lid = "" if full else f'<path d="M40 12Q40 6 48 6T56 12" fill="none" stroke="{INK}" stroke-width="3.400"/><path d="M15 20Q17 12 26 12H70Q79 12 81 20Z" fill="{TEAL}" stroke="{INK}" stroke-width="1.800"/>'
        return f'{fish}{lid}<path d="M19 26H77L72 75Q71.500 79 67 79H29Q24.500 79 24 75Z" fill="{TEAL}" stroke="{INK}" stroke-width="1.800"/><path d="M14 20H82V28H14Z" fill="{TEAL}" stroke="{INK}" stroke-width="1.800"/><path d="M36 38q3 12-1 27M45 36q3 14-1 31M54 38q3 12-1 27" fill="none" stroke="{INK}" stroke-width="2.600" stroke-linecap="round" opacity=".75"/>'

    def app(self, cr: cairo.Context, s: cairo.ImageSurface, t: Callable[[str], str], seed: int) -> None:
        """A cat that has settled down. Its belly is the best place for a logo."""
        roll = dice(seed)
        k = Ink(cr, type("T", (), {"of": staticmethod(t)})(), keep=self.keep)  # type: ignore[arg-type]
        k.round()
        fur, stripe, white = COATS[("ginger", "cream", "ginger", "grey", "ginger", "coal", "patch")[seed % 7]]
        side = 1 if roll() < 0.5 else -1
        with k.at(S / 2, 0, side, 1):  # the tail, behind
            d = "M62 170C96 172 100 130 84 118C76 112 72 120 76 126"
            k.svg(d).stroke(INK, 20)
            k.svg(d).stroke(fur, 14.5)
            k.c.set_dash([7, 14])
            k.c.set_line_cap(cairo.LINE_CAP_BUTT)
            k.svg(d).stroke(stripe, 14.5)
            k.c.set_dash([])
            k.round()
        body = "M22 72L24 20Q25 12 32 16L64 38Q96 31 128 38L160 16Q167 12 168 20L170 72C176 100 176 130 168 152Q160 180 132 180L60 180Q32 180 24 152C16 130 16 100 22 72Z"
        k.svg(body).stroke(INK, 7)
        k.svg(body)
        with k.inside():
            g = cairo.LinearGradient(0, 14, 0, 180)
            k.shade(g, [(0, C.mix(fur, "#ffffff", 0.12)), (0.6, fur), (1, C.mix(fur, stripe, 0.35))])
            k.c.paint()
            if seed % 7 == 6:  # three colours, so she is a lady
                k.svg("M100 0L192 0L192 96C160 98 120 80 100 0Z").fill(GINGER)
                k.svg("M0 0L62 0C64 40 40 64 0 66Z").fill(COAL)
                k.oval(168, 166, 34, 26).fill(COAL)
            else:
                for x, far in ((-15, 15), (0, 20), (15, 15)):
                    k.line(96 + x, 34, 96 + x * 0.8, 34 + far).stroke(stripe, 7)
                for y in (88, 108, 128, 148):
                    for d in (-1, 1):
                        k.c.move_to(96 + d * 84, y)
                        k.quad(96 + d * 74, y + 4, 96 + d * 66, y + 1).stroke(stripe, 7)
        for d in (-1, 1):
            k.poly((96 + d * 64, 52), (96 + d * 63, 27), (96 + d * 42, 42)).fill(PINK)
        k.dot(96, 110, 59).fill(INK, 0.22)
        k.dot(96, 108, 58).fill(white)
        for d in (-1, 1):  # what holds it
            k.oval(96 + d * 30, 176, 19, 12).stroke(INK, 5)
            k.oval(96 + d * 30, 176, 19, 12).fill(white)
            for q in (-6, 6):
                k.line(96 + d * 30 + q, 176, 96 + d * 30 + q, 184).stroke(INK, 2.4)
        flat, x, y = fit(s, 80, 94, 107)
        spread(cr, flat, x, y + 2, 2.6, C.mix(t(stripe), "#000000", 0.35), 16)
        spread(cr, flat, x, y, 1.8, "#ffffff", 14)
        put(cr, flat, x, y)

    # ---------------------------------------------------------------- words
    def prompt(self, nerd: bool) -> Prompt:
        return Prompt([Bit("=^.^= ", "hotlit", bold=True), Bit("{dir}", "hotlit", bold=True)], [Bit(" on ", "muted"), Bit("{branch}", "teallit")],
                      [Bit("≡", "teallit", bold=True), Bit("❯", "hotlit", bold=True)], [Bit("≡", "red", bold=True), Bit("❯", "red", bold=True)], [Bit("knocked it off the table: {code}", "red")])

    def bar(self, c: dict[str, str], t: Tones, dark: bool, on: Callable[[str], str]) -> Bar:
        back = c["bg_alt"]
        dim = C.ensure_contrast(c["muted"], back, 4.5)
        return Bar(back, dim, "round", [Cell(" =^.^= {session} ", t["on_hot"], t["hot"], True), Cell("", t["stripe"], t["stripe"]), Cell("", t["cream"], t["cream"])],
                   [Cell("boxes: {windows}, all taken ", dim), Cell(" {dir} ", c["fg"], c["surface"]), Cell(" {clock} ", t["on_teal"], t["teal"], True)],
                   [Cell(" {n} {name} ", dim)], [Cell(" {n} {name} ", t["on_hot"], t["hot"], True)], Cell(" PSPSPS ", on(t["pink"]), t["pink"], True), " ")

    ask, rofi_size = "pspspsps", 22
    rofi_field = "border: 2px; border-color: $line; border-radius: 14px; background-color: $well;"
    rofi_on = "border-radius: 14px 14px 5px 14px;"

    def rofi_title(self) -> str:
        return "what is in the box?"

    def lock(self, k: Lock) -> list[str]:
        t = k.t
        ears = [k.shape(110, 110, x, 196, k.rgb(k.c["bg_alt"], 0.92), k.rgb(t["fur"]), 26, thick=4) for x in (-222, 222)]
        return [*ears, *locked(k, t["teal"], t["hot"], k.c["bg_alt"], 60, "the human is away. the box is mine", 4)]
