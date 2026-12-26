"""Opera: an opera house built in water. Gilt mouldings and velvet swags outside, and everything inside a drop."""

from __future__ import annotations

import math
from typing import Callable

import cairo

from ....core import color as C
from ....core.scenes.ink import dice
from .. import art
from ..look import Bar, Bit, Cell, Cut, Hand, Key, Letters, Lock, Look, Nine, Parts, Prompt, Strip, Tones
from ..shapes import N, box
from ..signs import FILES, ON_PAPER, SIGN, SOLID, notes
from ..stamp import S, is_tile, put, rounded, spread, surface, use
from ..widgets import arrow, controls

GILT, GLEAM, OLD, DARK = "#d9b878", "#f7e8c4", "#8f6b35", "#3a2a14"
HYDRO, FOAM, ICE, NAVY, VELVET, ABYSS = "#4da3e8", "#cfeefb", "#6ecbe8", "#0c1430", "#1d3c8a", "#070c1d"
ROSE, LILAC, MINT, COPPER = "#e0708a", "#9b8ce0", "#6fcf9b", "#e0955c"
DROP = "M48 36C56 47 61 53 61 60A13 13 0 0 1 35 60C35 53 40 47 48 36Z"
# each folder is a tank from the aquarium below the stage: its water, how high it stands, and who lives in it
TANK = {"folder": (HYDRO, 46, ""), "documents": (ICE, 52, "weed"), "download": (HYDRO, 40, "bubbles"), "music": (LILAC, 47, "jelly"), "pictures": (ROSE, 50, "fish"), "videos": (HYDRO, 44, "fish"),
        "projects": (MINT, 48, "horse"), "public": (ICE, 46, "fish"), "templates": (MINT, 52, "weed"), "desktop": (HYDRO, 50, "star"), "home": (COPPER, 47, "bubbles"), "remote": (LILAC, 43, "jelly")}


def _wave(y: float, amp: float, col: str, a: float, phase: int = 0) -> str:
    d = f"M{-24 + phase} {y}" + "".join(f"q6 {-amp} 12 0t12 0" for _ in range(6)) + "V90H0Z"
    return f'<path d="{d}" fill="{col}" fill-opacity="{a}"/>'


def _guest(who: str) -> str:
    light = FOAM
    if who == "fish":
        return "".join(f'<g transform="translate({x} {y}) scale({k} {abs(k)})" opacity=".85"><path d="M0 0Q6-6 13 0 6 6 0 0ZM1 0L-5-4V4Z" fill="{c}"/><circle cx="9.500" cy="-1" r="1" fill="{NAVY}"/></g>' for x, y, k, c in ((14, 66, .9, GLEAM), (85, 58, -.8, light), (72, 70, .7, GLEAM)))
    if who == "jelly":
        return "".join(f'<g transform="translate({x} {y}) scale({k})" opacity=".8"><path d="M-7 0Q-7-9 0-9T7 0Q4-2 2.300 0 0-2-2.300 0-4-2-7 0Z" fill="{light}"/><path d="M-4 1q-2 5 0 9M0 1q2 5 0 11M4 1q2 5 0 9" fill="none" stroke="{light}" stroke-width="1.400" stroke-linecap="round"/></g>' for x, y, k in ((19, 62, .95), (79, 57, .75)))
    if who == "horse":
        return f'<path d="M77 52q6-4 8 1 1 4-3 5 4 4 1 9-3 5-8 4-3-1-2-4 2-2 4 0" fill="none" stroke="{light}" stroke-width="2.800" stroke-linecap="round" opacity=".85"/><path d="M77 53l-3 1" stroke="{light}" stroke-width="2" stroke-linecap="round" opacity=".85"/>'
    if who == "star":
        return f'<path d="M20 66l2 5 5 .500-4 3.500 1 5-4-2.500-4 2.500 1-5-4-3.500 5-.500Z" fill="{ROSE}"/>'
    if who == "weed":
        return "".join(f'<path d="M{x} 76q-3-5 0-10t0-9" fill="none" stroke="{MINT}" stroke-width="2.600" stroke-linecap="round" opacity=".8"/>' for x in (17, 22, 76, 81))
    if who == "bubbles":
        return "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="{light}" stroke-width="1.300" opacity=".8"/>' for x, y, r in ((18, 70, 2.600), (22, 60, 1.700), (77, 66, 3), (80, 56, 1.800), (74, 74, 1.500)))
    return ""


def _gold(d: str, solid: bool, wide: float = 4.4) -> str:
    """A gilt sign that stands in the water."""
    if solid:
        return (f'<path d="{d}" transform="translate(.8 1.600)" fill="{ABYSS}" stroke="{ABYSS}" stroke-width="4" stroke-linejoin="round" opacity=".55"/><path d="{d}" fill="url(#o)" stroke="{DARK}" stroke-width="3.600" stroke-linejoin="round"/>'
                f'<path d="{d}" fill="url(#o)" stroke="url(#o)" stroke-width="1.600" stroke-linejoin="round"/>')
    line = 'fill="none" stroke-linecap="round" stroke-linejoin="round"'
    return (f'<path d="{d}" transform="translate(.8 1.600)" {line} stroke="{ABYSS}" stroke-width="{wide + 2}" opacity=".55"/><path d="{d}" {line} stroke="{DARK}" stroke-width="{wide + 2}"/><path d="{d}" {line} stroke="{GILT}" stroke-width="{wide}"/>'
            f'<path d="{d}" transform="translate(-.4 -.9)" {line} stroke="{GLEAM}" stroke-width="{wide * .32:.1f}"/>')


class Opera(Look):
    """Tanks with gilt frames for folders; every app floats in a bubble."""

    id, name = "opera", "Opera (water and gold)"
    home, late = "Fontaine", "Fontaine (Light)"
    tabs, motion = "round", "fluid"
    title_size, disc, knob = 1.25, 24, 24
    key = Key("drop", "disc", "shine", weight=1.1, nudge=(0, 2))  # a drop of water; ripples
    hand = Hand(w=1.25, lens="drop", bars="wave", dot="round")
    letters = Letters("╒═╕│╛═╘│", "✕◇~", "!≈✓~×", "♪", "◦", "┃│", "\U000f058c")
    shape = {"line": "gilt", "wide": 1, "big": "16px", "small": "99px", "hot": "hydro", "on_hot": "on_hydro", "paper": "bg_alt", "bar": "bg_alt", "on": "hydro", "on_on": "on_hydro", "box": "14px", "tile": "18px", "app": "16px",
             "row": "99px"}
    cuts = (Cut((34, 38, 34, 38), (18, 17, 18, 17)), Cut((16, 30, 16, 30), (0, 0, 0, 0)))
    keep = frozenset((GILT, GLEAM, OLD, DARK))
    parts: Parts = {
        "header": "background: $bg_alt; color: $fg; border: none; box-shadow: none;",
        "side": "background: linear-gradient($bg_alt 40%, $deep1 78%, $deep2); color: $fg; border-right: 1px solid $gilt;",
        "side_header": "background: none; border-color: transparent;",
        "row_hover": "background: alpha($hydro, 0.14); border-radius: 99px;",
        "row_on": "background: linear-gradient($hydro_hi, $hydro 60%); color: $on_hydro; font-weight: 700; border-radius: 99px; box-shadow: inset 0 0 0 1px $gilt;",
        "button": "background: linear-gradient($glass_hi, $glass 50%); color: $fg; border: 1px solid $gilt; border-radius: 99px; box-shadow: inset 0 1px 0 alpha(#ffffff, 0.2); transition: 200ms;",
        "button_hover": "background: linear-gradient($glass_hi, $wet 60%); color: $fg; border-color: $gleam; box-shadow: inset 0 1px 0 alpha(#ffffff, 0.35), 0 0 10px alpha($hydro, 0.35);",
        "button_down": "background: $hydro; color: $on_hydro;",
        "main": "background: linear-gradient($hydro_hi, $hydro 60%); color: $on_hydro; font-weight: 700; border: 1px solid $gilt;",
        "danger": "background: $red; color: $red_fg;",
        "entry": "background: $well; color: $fg; border: 1px solid $rule; border-radius: 99px; box-shadow: none; outline: none;",
        "entry_focus": "border-color: $gilt; box-shadow: 0 0 0 3px alpha($hydro, 0.3);",
        "menu": "background: $bg_alt; color: $fg; border: 1px solid $gilt; border-radius: 16px; box-shadow: inset 0 0 0 3px $bg_alt, inset 0 0 0 4px alpha($gilt, 0.35), 0 10px 26px alpha($night, 0.6); padding: 10px;",
        "item": "border-radius: 99px;",
        "item_hover": "background: linear-gradient($hydro_hi, $hydro 60%); color: $on_hydro; font-weight: 700; border-radius: 99px;",
        "rule": "background: linear-gradient(90deg, alpha($gilt, 0), $gilt 50%, alpha($gilt, 0)); min-height: 1px;",
        "card": "background: $surface; color: $fg; border: 1px solid $gilt; border-radius: 16px; box-shadow: inset 0 0 0 3px $surface, inset 0 0 0 4px alpha($gilt, 0.25);",
        "tab_on": "background: $surface; color: $fg; font-weight: 700; box-shadow: inset 0 -2px 0 $gilt; border-radius: 12px 12px 0 0;",
        "thing_hover": "background: alpha($hydro, 0.12); border-radius: 18px;",
        "thing_on": "background: $pick; color: $fg; box-shadow: inset 0 0 0 1px $gilt; border-radius: 18px;",
        "mark": "background: $well; border: 1px solid $gilt; box-shadow: none;",
        "mark_on": "background: $hydro; color: $on_hydro; border: 1px solid $gilt; box-shadow: 0 0 8px alpha($hydro, 0.55);",
        "switch": "background: $well; border: 1px solid $gilt; box-shadow: none;",
        "switch_on": "background: linear-gradient(90deg, $hydro, $ice);",
        "knob": "background: radial-gradient(circle at 38% 32%, #ffffff, $pearl 70%); box-shadow: 0 1px 4px alpha(#000000, 0.35); outline: none;",
        "trough": "background: $well; box-shadow: inset 0 0 0 1px $rule; border-radius: 99px;",
        "fill": "background: linear-gradient(90deg, $hydro, $ice); border-radius: 99px;",
        "tip": "background: $pearl; color: $ink; border: none; border-radius: 9px; box-shadow: none; font-weight: 700;",
        "toast": "background: $bg_alt; color: $fg; border: 1px solid $gilt; border-radius: 99px; box-shadow: 0 8px 22px alpha($night, 0.6);",
        "control": "border: none; border-radius: 50%; box-shadow: none; background: none; color: transparent;",
        "bar": "background: $bg_alt; color: $fg; border: 1px solid $gilt; border-radius: 99px; box-shadow: none;",
    }
    more4 = f"""{arrow("$bg_alt", "1px solid $gilt")}
headerbar button.image-button, headerbar menubutton > button {{ min-width: 26px; min-height: 26px; padding: 2px; }}
.sidebar-pane .title {{ color: $giltlit; }}
gridview {{ background: radial-gradient(ellipse at 50% 115%, alpha($hydro, 0.32), alpha($hydro, 0) 62%), radial-gradient(ellipse at 20% 110%, alpha($ice, 0.16), alpha($ice, 0) 40%), $bg; }}
{controls(24)}
@keyframes lr-float {{ 50% {{ transform: translateY(-5px); }} }}
gridview > child:hover picture, gridview > child:hover image {{ animation: lr-float 1.8s ease-in-out infinite; }}"""

    def tones(self, t: Tones, c: dict[str, str], dark: bool) -> None:
        hydro = c["accent"]
        ink = "#0a1226"
        gilt = GILT if dark else "#a67c3a"
        on = C.best_fg(hydro, "#ffffff", ink)
        t.update(hydro=hydro, on_hydro=on, hydro_hi=C.mix(hydro, "#ffffff", 0.3) if on != "#ffffff" else C.mix(hydro, "#000000", 0.14), gilt=gilt, gleam=GLEAM if dark else "#c9a05c", old=C.mix(gilt, "#000000", 0.45),
                 giltlit=C.ensure_contrast(gilt, c["bg_alt"], 4.5), glass=c["surface"], glass_hi=C.mix(c["surface"], "#ffffff", 0.13 if dark else 0.75), wet=C.mix(c["surface"], hydro, 0.3), ice=c["cyan"],
                 deep1=C.mix(c["bg_alt"], hydro, 0.13), deep2=C.mix(c["bg_alt"], hydro, 0.34 if dark else 0.24), rule=C.mix(c["border"], gilt, 0.35), well=C.mix(c["bg_alt"], "#000000", 0.35) if dark else "#ffffff",
                 pearl="#eef6fc", ink=ink, velvet=C.lit(hydro, 0.27, 0.62) if dark else C.lit(hydro, 0.4, 0.6), velvet_hi=C.lit(hydro, 0.42, 0.62) if dark else C.lit(hydro, 0.56, 0.6), velvet_lo=C.lit(hydro, 0.13, 0.62) if dark else C.lit(hydro, 0.25, 0.6))

    # ------------------------------------------------------------- pictures
    def window(self, t: Tones) -> Nine:
        """A gilt moulding with a shell in each corner."""
        n, e = 140, 10
        surf, k = art.sheet(n, n)
        gilt, gleam, old = t["gilt"], t["gleam"], t["old"]
        k.box(0, 0, n, n, 12).fill(old)
        k.box(0.9, 0.9, n - 1.8, n - 1.8, 11.2)
        k.shade(cairo.LinearGradient(0, 0, 0, n), [(0, gleam), (0.05, gilt), (0.5, C.mix(gilt, old, 0.3)), (0.95, gilt), (1, old)])
        k.c.fill()
        k.box(3, 3, n - 6, n - 6, 9).fill(old)
        k.box(3.7, 3.7, n - 7.4, n - 7.4, 8.4).fill(t["bg_alt"])
        k.box(e - 2, e - 2, n - 2 * e + 4, n - 2 * e + 4, 2).fill(gilt)
        k.box(e - 1, e - 1, n - 2 * e + 2, n - 2 * e + 2, 1).fill(old)
        for x in (31.5 + i * 7 for i in range(12)):  # pearls along the moulding: twelve, so that it repeats
            for a, b in ((x, 5.9), (x, n - 5.9), (5.9, x), (n - 5.9, x)):
                k.dot(a, b, 1.15).fill(gilt)
                k.dot(a - 0.3, b - 0.3, 0.45).fill(gleam)
        for turn in range(4):
            with k.at(n / 2, n / 2, turn=turn * math.pi / 2):
                with k.at(-n / 2, -n / 2):
                    k.svg("M0 0 L25 0 Q22 4 24 9.6 L9.6 9.6 L9.6 24 Q4 22 0 25Z").fill(old)
                    k.svg("M1.4 1.4 L22.4 1.4 Q19.6 4.6 21.4 8.4 L8.4 8.4 L8.4 21.4 Q4.6 19.6 1.4 22.4Z")
                    k.shade(cairo.RadialGradient(3, 3, 1, 6, 6, 20), [(0, gleam), (0.5, gilt), (1, C.mix(gilt, old, 0.5))])
                    k.c.fill()
                    for i in range(5):  # the ribs of a shell
                        a = 0.08 + i * 0.35
                        k.line(2.2, 2.2, 2.2 + math.cos(a) * (17 - 6.5 * math.sin(2 * a)), 2.2 + math.sin(a) * (17 - 6.5 * math.sin(2 * a))).stroke(old, 0.9, 0.85)
                    k.dot(3.6, 3.6, 2.1).fill(t["pearl"])
                    k.dot(3.1, 3.1, 0.8).fill("#ffffff")
        art.hole(k, e, e, n - 2 * e, n - 2 * e)
        return Nine(art.png(surf), (56, 56, 56, 56), (28, 28, 28, 28), "round")

    inset = (10, 10, 10, 10)

    def strip(self, t: Tones) -> Strip:
        """The curtain, taken up in swags, with a gold fringe."""
        w, h = 200, 21
        surf, k = art.sheet(w, h)
        k.box(0, 0, w, h).fill(t["bg"])
        n = 4
        for i in range(n):
            x0, x1 = i * w / n, (i + 1) * w / n
            m = (x0 + x1) / 2

            def swag(top: float, low: float) -> None:
                k.c.move_to(x0, 0)
                k.c.line_to(x0, top)
                k.c.curve_to(x0 + 8, low, x1 - 8, low, x1, top)
                k.c.line_to(x1, 0)
                k.c.close_path()
            swag(4.5, 21.5)
            k.fill(t["old"])
            for j in range(23):  # fringe
                u = (j + 0.5) / 23
                y = 4.5 * (1 - u) ** 3 + 3 * 20.4 * (1 - u) ** 2 * u + 3 * 20.4 * (1 - u) * u * u + 4.5 * u ** 3
                x = x0 * (1 - u) ** 3 + 3 * (x0 + 8) * (1 - u) ** 2 * u + 3 * (x1 - 8) * (1 - u) * u * u + x1 * u ** 3
                k.line(x, y - 1.6, x, y + 1.7).stroke(t["gleam"] if j % 2 else t["gilt"], 1)
            swag(3.2, 17.6)
            k.shade(cairo.LinearGradient(x0, 0, x1, 0), [(0, t["velvet_lo"]), (0.22, t["velvet"]), (0.5, t["velvet_hi"]), (0.78, t["velvet"]), (1, t["velvet_lo"])])
            k.c.fill()
            for d, a in ((2.6, 0.55), (6.2, 0.45), (10, 0.35)):  # folds
                k.c.move_to(x0, 2)
                k.c.curve_to(x0 + 10, d + 3, x1 - 10, d + 3, x1, 2)
                k.stroke(t["velvet_lo"], 1.1, a)
                k.c.move_to(x0 + 6, 3)
                k.c.curve_to(x0 + 14, d + 3.4, x1 - 14, d + 3.4, x1 - 6, 3)
                k.stroke("#ffffff", 0.7, a * 0.3)
            k.c.move_to(x0, 3.4)
            k.c.curve_to(x0 + 8, 17.8, x1 - 8, 17.8, x1, 3.4)
            k.stroke(t["gilt"], 1.2)
            assert m > x0
        for i in range(n + 1):  # rosettes hold it up
            x = i * w / n
            k.dot(x, 3.4, 3.6).fill(t["old"])
            k.dot(x, 3.2, 2.9).fill(t["gilt"])
            k.dot(x - 0.8, 2.5, 1.1).fill(t["gleam"])
        k.box(0, 0, w, 1.3).fill(t["gilt"])
        return Strip(art.png(surf), w, h)

    def control(self, t: Tones, name: str, over: bool = False) -> bytes:
        """A bubble in a gilt ring."""
        n = self.knob
        surf, k = art.sheet(n, n)
        c = n / 2
        col = {"close": C.lit(t["red"], 0.6), "max": t["hydro"] if not C.is_dark(t["hydro"]) else C.lit(t["hydro"], 0.52), "min": t["gleam"]}[name]
        if over:
            k.glow(c, c, c, col, 0.9)
        k.dot(c, c, 9.6).fill(t["old"])
        k.dot(c, c, 9).fill(t["gilt"])
        k.dot(c, c, 7.6).fill(t["old"])
        k.shade(cairo.RadialGradient(c, c + 5, 1, c, c, 7.6), [(0, C.mix(col, "#ffffff", 0.72 if over else 0.5)), (0.6, col), (1, C.mix(col, "#000000", 0.45))])
        k.dot(c, c, 7.1)
        k.c.fill()
        k.oval(c - 1.8, c - 3.6, 2.9, 1.6, -0.45).fill("#ffffff", 0.88)
        k.dot(c + 3.2, c + 2.8, 0.9).fill("#ffffff", 0.7)
        return art.png(surf)

    def plate(self, t: Tones, fill: str, bar: bool) -> str:
        gilt, gleam, old = t["gilt"], t["gleam"], t["old"]
        if bar:
            r = 16
            return (f'<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{gleam}"/><stop offset=".4" stop-color="{gilt}"/><stop offset="1" stop-color="{old}"/></linearGradient>'
                    f'<linearGradient id="w" x1="0" y1="0" x2="0" y2="1"><stop offset=".35" stop-color="{fill}"/><stop offset="1" stop-color="{C.mix(fill, t["hydro"], .3)}"/></linearGradient></defs>'
                    f'<path d="{box(0, 0, N, N, (r,) * 4)}" fill="url(#g)"/><path d="{box(1.6, 1.6, N - 1.6, N - 1.6, (r - 1.6,) * 4)}" fill="{old}"/><path d="{box(2.3, 2.3, N - 2.3, N - 2.3, (r - 2.3,) * 4)}" fill="url(#w)"/>'
                    f'<path d="{box(4.6, 4.6, N - 4.6, N - 4.6, (r - 4.6,) * 4)}" fill="none" stroke="{gilt}" stroke-opacity=".32"/>')
        r = 20
        out = (f'<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{gleam}"/><stop offset=".3" stop-color="{gilt}"/><stop offset="1" stop-color="{C.mix(gilt, old, .6)}"/></linearGradient>'
               f'<linearGradient id="w" x1="0" y1="0" x2="0" y2="1"><stop offset=".45" stop-color="{fill}"/><stop offset="1" stop-color="{C.mix(fill, t["hydro"], .24)}"/></linearGradient></defs>'
               f'<path d="{box(2, 2, N - 2, N - 2, (r,) * 4)}" fill="{old}"/><path d="{box(2.8, 2.8, N - 2.8, N - 2.8, (r - .8,) * 4)}" fill="url(#g)"/><path d="{box(5.4, 5.4, N - 5.4, N - 5.4, (r - 3.4,) * 4)}" fill="{old}"/>'
               f'<path d="{box(6.2, 6.2, N - 6.2, N - 6.2, (r - 4.2,) * 4)}" fill="url(#w)"/><path d="{box(9.5, 9.5, N - 9.5, N - 9.5, (r - 7.5,) * 4)}" fill="none" stroke="{gilt}" stroke-opacity=".42"/>')
        scroll = "M4 34C2 26 5 22 9 22 13 22 14 27 10.500 27.500M34 4C26 2 22 5 22 9 22 13 27 14 27.500 10.500M7 22Q7 7 22 7"
        for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
            out += (f'<g transform="translate({0 if sx > 0 else N} {0 if sy > 0 else N}) scale({sx} {sy})"><path d="{scroll}" fill="none" stroke="{old}" stroke-width="4.200" stroke-linecap="round"/><path d="{scroll}" fill="none" stroke="{gilt}" stroke-width="2.600" stroke-linecap="round"/>'
                    f'<path d="{scroll}" fill="none" stroke="{gleam}" stroke-width=".9" stroke-linecap="round" transform="translate(-.4 -.5)"/><circle cx="10" cy="10" r="4.400" fill="{old}"/><circle cx="10" cy="10" r="3.500" fill="{t["ice"]}"/><circle cx="9" cy="8.900" r="1.200" fill="#ffffff"/></g>')
        return out

    # ------------------------------------------------------------- GTK 3, Xfwm4
    def gtk3(self, p: Parts, t: Tones) -> None:
        p["header"] += f" border-bottom: 3px solid {t['gilt']};"

    def faces(self, t: Tones, disc: Callable[..., str]) -> tuple[dict[str, str], str]:
        def drop(col: str) -> str:
            return f"background-image: radial-gradient(circle closest-side at 38% 32%, #ffffff 0%, {col} 40%, {C.mix(col, '#000000', 0.25)} 84%, {t['gilt']} 90%, {t['gilt']} 108%, alpha({t['gilt']}, 0) 118%);"
        return {"": drop(t["gleam"]), ".close": drop(C.lit(t["red"], 0.6)), ".maximize": drop(C.lit(t["hydro"], 0.58)), ":hover": f"color: {t['ink']};"}, f"alpha({t['ink']}, 0)"

    def frame3(self, t: Tones) -> tuple[str, int]:
        return f"0 0 0 1px {t['old']}, 0 0 0 3px {t['gilt']}, 0 0 0 6px {t['bg_alt']}, 0 0 0 7px {t['gilt']}, 0 12px 28px 4px alpha({t['night']}, 0.6)", 9

    def xfwm(self, b, name: str, over: bool, down: bool) -> None:
        if name not in self.known:
            b.sign("fg", 1.7)
            return
        col = {"close": C.lit(b.t["red"], 0.6), "hide": b.t["gleam"]}.get(name, C.lit(b.t["hydro"], 0.58))
        b.disc("gilt", b.r + 0.8)
        b.disc("old", b.r - 0.6)
        b.disc(col, b.r - 1.3)
        b.use("#ffffff", 0.9)
        b.cr.arc(b.x - b.r * 0.28, b.y - b.r * 0.36, b.r * 0.22, 0, math.tau)
        b.cr.fill()
        if over or down:
            b.sign("ink", 1.8)

    # ---------------------------------------------------------------- icons
    def folder(self, what: str) -> str:
        if what in FILES:
            return self._score(what)
        if what.startswith("trash"):
            return self._shell(what.endswith("full"))
        water, level, who = TANK[what]
        deep = C.mix(water, NAVY, 0.55)
        front = "M10 27H86Q91 27 91 32V72Q91 78 85 78H11Q5 78 5 72V32Q5 27 10 27Z"
        glass = "M14 33H82Q85 33 85 36V69Q85 72 82 72H14Q11 72 11 69V36Q11 33 14 33Z"
        sign = SIGN[what] or DROP
        extra = {"music": f'<g stroke="{DARK}" stroke-width="1.600">{notes(GILT)}</g>', "public": "".join(f'<circle cx="{x}" cy="{y}" r="6.200" fill="{DARK}"/><circle cx="{x}" cy="{y}" r="5" fill="{GILT}"/><circle cx="{x - 1.4}" cy="{y - 1.6}" r="1.400" fill="{GLEAM}"/>' for x, y in ((37, 55), (59, 45), (59, 65))),
                 "pictures": f'<circle cx="60" cy="45" r="4.200" fill="{GILT}" stroke="{DARK}" stroke-width="1.200"/>'}.get(what, "")
        swag = "".join(f'<path d="M{x} 17q6.500 8 13 0v-5h-13Z" fill="{VELVET}"/><path d="M{x} 17q6.500 8 13 0" fill="none" stroke="{GILT}" stroke-width="1.700"/>' for x in (43, 56, 69))
        return (f'<defs><linearGradient id="o" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{GLEAM}"/><stop offset=".35" stop-color="{GILT}"/><stop offset="1" stop-color="{OLD}"/></linearGradient>'
                f'<linearGradient id="w" x1="0" y1="0" x2="0" y2="1"><stop offset=".3" stop-color="{water}"/><stop offset="1" stop-color="{deep}"/></linearGradient><clipPath id="t"><path d="{glass}"/></clipPath></defs>'
                f'<path d="M9 36V14Q9 9 14 9H33Q37 9 39 12H82Q87 12 87 17V36Z" fill="{NAVY}" stroke="{DARK}" stroke-width="1.400"/><path d="M10.500 30V15Q10.500 10.500 15 10.500H32.500Q36 10.500 38 13.500" fill="none" stroke="{GILT}" stroke-width="1.700"/>{swag}'
                f'<path d="{front}" fill="url(#o)" stroke="{DARK}" stroke-width="1.500"/><path d="{glass}" fill="{NAVY}" stroke="{DARK}" stroke-width="1.500"/>'
                f'<g clip-path="url(#t)"><path d="M11 33H85V{level}H11Z" fill="{C.mix(NAVY, water, .2)}"/>{_wave(level - 1, 3, FOAM, .5, 5)}{_wave(level + 1, 3, "url(#w)", 1)}{_guest(who)}<path d="M11 33h24L20 72H11Z" fill="#ffffff" opacity=".13"/><path d="M42 33h7L34 72h-7Z" fill="#ffffff" opacity=".1"/></g>'
                + "".join(f'<circle cx="{x}" cy="{y}" r="3.700" fill="url(#o)" stroke="{DARK}" stroke-width="1"/><circle cx="{x}" cy="{y}" r="1.700" fill="{ICE}"/>' for x, y in ((8.5, 30.5), (87.5, 30.5), (8.5, 74.5), (87.5, 74.5)))
                + f'{_gold(sign, what in SOLID or what == "folder", 3.2 if what == "remote" else 4.4)}{extra}')

    @staticmethod
    def _score(what: str) -> str:
        """A page of the libretto."""
        paper, ink = "#f4f8fd", "#24407a"
        page = (f'<path d="M22 6H60L76 21V74Q76 79 71 79H24Q19 79 19 74V9Q19 6 22 6Z" fill="{paper}" stroke="{GILT}" stroke-width="2"/><path d="M60 6V17Q60 21 64 21H76Z" fill="{GILT}" stroke="{OLD}" stroke-width="1"/><path d="M24 11H55M71 26V74H24V11" fill="none" stroke="{GILT}" stroke-width="1"/>')
        if what == "text":
            return page + (f'<path d="M37 20q-7-1-7 5t7 5" fill="none" stroke="{HYDRO}" stroke-width="3.400" stroke-linecap="round"/><path d="M42 22h12M42 29h22M30 38h35M30 45h35M30 52h26" stroke="{ink}" stroke-width="2.200" stroke-linecap="round"/>'
                           f'<path d="M57 70l-3 8 4-2 4 2-2-8Z" fill="{ROSE}"/><circle cx="58" cy="65" r="6.500" fill="{ROSE}"/><circle cx="58" cy="65" r="3.600" fill="none" stroke="#ffffff" stroke-width="1.200"/><path d="M30 60h16M30 67h12" stroke="{ink}" stroke-width="2.200" stroke-linecap="round"/>')
        if what == "image":
            return (f'<defs><linearGradient id="o" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{GLEAM}"/><stop offset=".4" stop-color="{GILT}"/><stop offset="1" stop-color="{OLD}"/></linearGradient></defs><path d="M10 9H86V75H10Z" fill="url(#o)" stroke="{DARK}" stroke-width="1.500"/>'
                    + "".join(f'<circle cx="{x}" cy="{y}" r="5" fill="url(#o)" stroke="{DARK}" stroke-width="1.200"/>' for x, y in ((11, 10), (85, 10), (11, 74), (85, 74)))
                    + f'<ellipse cx="48" cy="42" rx="31" ry="25" fill="{NAVY}" stroke="{DARK}" stroke-width="1.500"/><clipPath id="e"><ellipse cx="48" cy="42" rx="30" ry="24"/></clipPath><g clip-path="url(#e)"><path d="M10 10H86V52H10Z" fill="#16306a"/><circle cx="48" cy="38" r="13" fill="{FOAM}"/>'
                    f'<path d="M34 53V41h4v-4h4v-6q6-7 12 0v6h4v4h4v12Z" fill="{NAVY}"/><path d="M48 25v-5" stroke="{GILT}" stroke-width="1.600"/><path d="M41 44v5M48 42v7M55 44v5" stroke="{GILT}" stroke-width="2.200"/><path d="M10 52H86V70H10Z" fill="{HYDRO}"/><path d="M30 56h16M52 59h14M36 63h20" stroke="{FOAM}" stroke-width="1.700" stroke-linecap="round"/></g>')
        col = {"audio": LILAC, "video": ROSE, "archive": OLD, "program": "#2e8eb0"}[what]
        return page + (f'<g transform="translate(-1 {2 if what == "archive" else -4})"><path d="{ON_PAPER[what]}" fill="{col if what == "video" else "none"}" stroke="{col}" stroke-width="4.400" stroke-linecap="round" stroke-linejoin="round"/>{notes(col) if what == "audio" else ""}</g>')

    @staticmethod
    def _shell(full: bool) -> str:
        """A clam. It keeps what you give it."""
        ribs = "".join(f"M48 74Q{48 + (x - 48) * .6:.0f} 58 {x} {y}" for x, y in ((20, 47), (33, 41), (48, 39), (63, 41), (76, 47)))
        lower = f'<path d="M10 52Q12 80 48 80T86 52Q80 46 74 51 66 44 60 49 52 42 48 47 44 42 36 49 30 44 22 51 16 46 10 52Z" fill="{HYDRO}" stroke="{NAVY}" stroke-width="2"/><path d="{ribs}" fill="none" stroke="{FOAM}" stroke-width="2" opacity=".6"/>'
        if not full:
            return (f'<path d="M12 50Q12 18 48 16T84 50Q78 56 72 51 66 57 59 52 53 58 48 53 43 58 37 52 30 57 24 51 18 56 12 50Z" fill="{LILAC}" stroke="{NAVY}" stroke-width="2"/><path d="M48 17V50M36 19Q30 34 30 50M60 19Q66 34 66 50M25 24Q18 36 19 48M71 24Q78 36 77 48" fill="none" stroke="{FOAM}" stroke-width="2" opacity=".6"/>'
                    f'{lower}<path d="M20 62Q26 72 38 75" fill="none" stroke="#ffffff" stroke-width="2.600" stroke-linecap="round" opacity=".6"/>')
        return (f'<path d="M10 34Q12-2 48-2T86 34Q80 40 73 35 66 41 59 36 53 42 48 37 43 42 37 36 30 41 23 35 16 40 10 34Z" fill="{LILAC}" stroke="{NAVY}" stroke-width="2"/><path d="M48-1V34M36 1Q29 18 29 34M60 1Q67 18 67 34M24 7Q17 20 18 32M72 7Q79 20 78 32" fill="none" stroke="{FOAM}" stroke-width="2" opacity=".6"/>'
                f'<path d="M12 34Q48 46 84 34L80 56Q48 66 16 56Z" fill="{ROSE}"/>' + "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{FOAM}" stroke="{NAVY}" stroke-width="1.200"/><circle cx="{x - r * .3}" cy="{y - r * .35}" r="{r * .28:.1f}" fill="#ffffff"/>' for x, y, r in ((30, 47, 6), (44, 45, 8), (60, 47, 7), (72, 47, 4.500))) + lower)

    def app(self, cr: cairo.Context, s: cairo.ImageSurface, t: Callable[[str], str], seed: int) -> None:
        """A bubble with a gilt collar; the logo floats in it, and the water stands as high as it stands."""
        roll = dice(seed)
        water = t((HYDRO, ICE, LILAC, HYDRO, MINT, ROSE)[seed % 6])
        navy, foam = t(NAVY), t(FOAM)
        c, cy, r = S / 2, S / 2 - 4, 78.0

        def gilt(y0: float, y1: float) -> None:
            g = cairo.LinearGradient(0, y0, 0, y1)
            for at, col in ((0, GLEAM), (0.35, GILT), (0.75, OLD), (1, C.mix(OLD, GILT, 0.4))):
                g.add_color_stop_rgb(at, *C.to_rgbf(col))
            cr.set_source(g)
        # the foot it stands on
        for grow, col in ((2.5, DARK), (0, None)):
            cr.move_to(c - 44 - grow, S - 5 + grow * 0.6)
            cr.curve_to(c - 40 - grow, S - 24 - grow, c - 26, S - 18 - grow, c - 24, S - 32)
            cr.line_to(c + 24, S - 32)
            cr.curve_to(c + 26, S - 18 - grow, c + 40 + grow, S - 24 - grow, c + 44 + grow, S - 5 + grow * 0.6)
            cr.close_path()
            use(cr, col) if col else gilt(S - 30, S - 4)
            cr.fill()
        for q, col in ((r + 3.5, DARK), (r + 2, None)):
            use(cr, col) if col else gilt(cy - r, cy + r)
            cr.arc(c, cy, q, 0, math.tau)
            cr.fill()
        use(cr, DARK)
        cr.arc(c, cy, r - 3, 0, math.tau)
        cr.fill()
        cr.save()
        cr.arc(c, cy, r - 4.4, 0, math.tau)
        cr.clip()
        g = cairo.LinearGradient(0, cy - r, 0, cy + r)
        for at, col in ((0, C.mix(navy, water, 0.5)), (0.5, C.mix(navy, water, 0.22)), (1, navy)):
            g.add_color_stop_rgb(at, *C.to_rgbf(col))
        cr.set_source(g)
        cr.paint()
        level = cy + 10 + (seed // 6 % 5) * 6

        def sea(y: float, amp: float, phase: float) -> None:
            cr.move_to(0, S)
            for x in range(0, S + 4, 4):
                cr.line_to(x, y + math.sin(x / 26 + phase) * amp)
            cr.line_to(S, S)
            cr.close_path()
        sea(level - 5, 4.5, 2.2)
        use(cr, foam, 0.38)
        cr.fill()
        sea(level, 4.5, 0.2)
        g = cairo.LinearGradient(0, level - 4, 0, cy + r)
        g.add_color_stop_rgb(0, *C.to_rgbf(C.mix(water, "#ffffff", 0.25)))
        g.add_color_stop_rgb(0.3, *C.to_rgbf(water))
        g.add_color_stop_rgb(1, *C.to_rgbf(C.mix(water, navy, 0.6)))
        cr.set_source(g)
        cr.fill()
        tile, w = is_tile(s), s.get_width()
        size = 84 if tile else 102
        k = size / w
        flat, f = surface(size, size)
        f.scale(k, k)
        if tile:
            rounded(f, 0, 0, w, w, w * 0.24)
            f.clip()
        put(f, s, 0, 0)
        x, y = c - size / 2, cy - size / 2 - 2
        cr.push_group()
        spread(cr, flat, x, y, 7, C.mix(water, "#ffffff", 0.6), 22)
        cr.pop_group_to_source()
        cr.paint_with_alpha(0.3)
        spread(cr, flat, x, y + 3, 2, navy, 10)
        put(cr, flat, x, y)
        sea(level + 6, 4.5, 1.2)  # a little of the water is in front of it
        g = cairo.LinearGradient(0, level, 0, cy + r)
        g.add_color_stop_rgba(0, *C.to_rgbf(C.mix(water, "#ffffff", 0.3)), 0.2)
        g.add_color_stop_rgba(1, *C.to_rgbf(water), 0.62)
        cr.set_source(g)
        cr.fill()
        for _ in range(9):
            q = 1.6 + roll() * 3.6
            bx, by = c + (roll() - 0.5) * 120, level + 12 + roll() * 46
            use(cr, "#ffffff", 0.65)
            cr.set_line_width(1.4)
            cr.arc(bx, by, q, 0, math.tau)
            cr.stroke()
            cr.arc(bx - q * 0.3, by - q * 0.35, q * 0.25, 0, math.tau)
            cr.fill()
        # what the glass does with the light
        g = cairo.RadialGradient(c, cy, r * 0.72, c, cy, r)
        g.add_color_stop_rgba(0, 1, 1, 1, 0)
        g.add_color_stop_rgba(1, *C.to_rgbf(C.mix(water, "#ffffff", 0.5)), 0.6)
        cr.set_source(g)
        cr.paint()
        cr.restore()
        cr.save()
        cr.translate(c - 30, cy - 47)
        cr.rotate(-0.55)
        cr.scale(27, 11)
        g = cairo.LinearGradient(0, -1, 0, 1)
        g.add_color_stop_rgba(0, 1, 1, 1, 0.92)
        g.add_color_stop_rgba(1, 1, 1, 1, 0.12)
        cr.set_source(g)
        cr.arc(0, 0, 1, 0, math.tau)
        cr.fill()
        cr.restore()
        use(cr, "#ffffff", 0.7)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.set_line_width(4)
        cr.arc(c, cy, r - 13, 0.35, 0.95)
        cr.stroke()
        # the clasp
        for q, col in ((12, DARK), (10.6, GILT), (7.6, DARK), (6.6, water)):
            use(cr, col)
            cr.arc(c, cy + r + 1, q, 0, math.tau)
            cr.fill()
        use(cr, "#ffffff", 0.9)
        cr.arc(c - 2, cy + r - 1.4, 2, 0, math.tau)
        cr.fill()

    # ---------------------------------------------------------------- words
    def prompt(self, nerd: bool) -> Prompt:
        return Prompt([Bit("❧ ", "yellow"), Bit("{dir}", "accent", bold=True)], [Bit(" ~ ", "muted"), Bit("{branch}", "cyan")],
                      [Bit("≋", "accent", bold=True)], [Bit("≋", "red", bold=True)], [Bit("the court finds you guilty, {code}", "red")])

    def bar(self, c: dict[str, str], t: Tones, dark: bool, on: Callable[[str], str]) -> Bar:
        """The programme: which scene this is, and which act of the day."""
        back = c["bg_alt"]
        dim = C.ensure_contrast(c["muted"], back, 4.5)
        gold = C.ensure_contrast(t["gilt"], back, 4.5)
        return Bar(back, dim, "round", [Cell("❧ {session}", on(t["gilt"]), t["gilt"], True), Cell(" ≈≈≈ ", C.ensure_contrast(t["ice"], back, 3))],
                   [Cell("{dir} ", dim), Cell("≈≈≈ ", C.ensure_contrast(t["ice"], back, 3)), Cell("Act {act}  ", gold, "", True), Cell("{clock}", on(t["gilt"]), t["gilt"], True)],
                   [Cell(" {n} {name} ", dim)], [Cell("{n} {name}", t["on_hydro"], t["hydro"], True)], Cell("bravo!", on(C.lit(c["red"], 0.62)), C.lit(c["red"], 0.62), True), "", True)

    ask, rofi_size = "who takes the stage?", 24
    rofi_head = "text-color: $giltlit; horizontal-align: 0.5;"
    rofi_field = "border: 1px; border-color: $line; border-radius: 99px; background-color: $well;"
    rofi_on = "border: 1px; border-color: $gilt;"

    def rofi_title(self) -> str:
        return "Act One"

    def lock(self, k: Lock) -> list[str]:
        t, c = k.t, k.c
        gilt = k.rgb(t["gilt"])
        return [k.shape(620, 350, 0, 50, k.rgb(c["bg_alt"], 0.92), gilt, 34, thick=5), k.shape(596, 326, 0, 50, k.rgb(c["bg_alt"], 0.0), k.rgb(t["gilt"], 0.45), 24, thick=1), k.shape(596, 90, 0, -66, k.rgb(t["hydro"], 0.35), k.rgb(t["hydro"], 0.0), 24, thick=0),
                k.label("$TIME", 122, k.rgb(c["fg"]), 0, 116, font=k.title), k.label(k.day, 20, k.rgb(t["giltlit"]), 0, 22, font=k.ui), k.field(0, -62, 380, 54, rounding=27, outer=gilt, inner=k.rgb(t["well"], 0.95), thick=2, font=k.ui)]
