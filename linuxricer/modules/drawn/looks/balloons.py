"""Cappadocia: every folder is a kilim with a pattern of its own, every app goes up in a balloon, and blue glass keeps an eye on the buttons."""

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

INK, MADDER, MADDER2, INDIGO, INDIGO2, OCHRE, CREAM, CREAM2, SAGE, MOSS, PLUM, TEAL, SKY, CLAY, CLAY2, WICKER, WICKER2 = (
    "#3a231b", "#b5432f", "#8c2f22", "#2f5379", "#1f3a58", "#dd9c39", "#f8ead0", "#e3cda6", "#7f9467", "#5b7443", "#7a4467", "#3a9096", "#8fc3dd", "#c97a4e", "#a55c36", "#b98548", "#8a5d2e")
COLS, ROWS, U = 26, 22, 3  # a kilim, in knots


def _saw(v: int, p: int) -> int:
    return abs(v % p - p // 2)


# What is woven: the field and the sign on it, the border and its teeth, the wools at both ends, and which knot gets which
# (x, y from the middle, r the row)
WEAVE: dict[str, tuple[str, str, str, str, tuple[str, ...], Callable[[int, int, int], int]]] = {
    "folder": (MADDER, CREAM, INDIGO2, OCHRE, (MADDER, CREAM, INDIGO, OCHRE), lambda x, y, r: (0, 1, 2, 2, 1, 0, 3, 3)[(x // 2 + y // 2) % 8]),
    "documents": (CREAM, INDIGO2, INDIGO, SKY, (INDIGO, CREAM, MADDER, SKY), lambda x, y, r: (2, 2, 1, 0, 0, 1, 3, 3, 1)[r % 9]),
    "download": (TEAL, CREAM, INDIGO2, OCHRE, (OCHRE, CREAM, INDIGO2), lambda x, y, r: (0, 0, 1, 2, 2, 1)[(r + abs(x - 9)) % 6]),
    "music": (PLUM, CREAM, "#54304a", OCHRE, (OCHRE, "#54304a", CREAM), lambda x, y, r: (0, 0, 1, 1, 2, 1)[(r + x) % 6]),
    "pictures": (MOSS, CREAM, INK, CREAM, (OCHRE, MADDER, CREAM), lambda x, y, r: 1 if abs(x - 9) + abs(r % 6 - 2) < 1 else 2 if abs(x - 9) + abs(r % 6 - 2) < 3 else 0),
    "videos": (INDIGO2, CREAM, MADDER, CREAM, (MADDER, CREAM), lambda x, y, r: ((x - 1) // 2 + r // 2) % 2),
    "projects": (OCHRE, MADDER2, MADDER, CREAM, (MADDER, CREAM, INDIGO2), lambda x, y, r: 2 if x == 9 and r % 6 == 2 else 1 if x == 9 and r % 6 in (1, 2, 3) or r % 6 == 2 and 7 < x < 11 else 0),
    "public": (CLAY, CREAM, INDIGO2, CREAM, (CREAM, INDIGO2), lambda x, y, r: 1 if abs(x - 9) <= r % 4 else 0),
    "templates": (SKY, INDIGO2, INDIGO, CREAM, (INDIGO, CREAM, MADDER), lambda x, y, r: 1 if (x, r % 6) in ((7, 1), (7, 2), (7, 3), (8, 1), (9, 1), (9, 2), (11, 4), (11, 5), (11, 0), (10, 4), (9, 4)) else 0),
    "desktop": (MADDER2, CREAM, OCHRE, MADDER2, (TEAL, CREAM, OCHRE, MADDER), lambda x, y, r: (1, 0, 0, 1, 2)[(x - 7) % 5]),
    "remote": (INDIGO, CREAM, INDIGO2, SKY, (INDIGO2, CREAM, OCHRE), lambda x, y, r: 2 if (x, r % 7) == (9, 3) else 1 if abs(x - 9) == abs(r % 7 - 3) < 3 or abs(x - 9) + abs(r % 7 - 3) < 3 and (x - 9) * (r % 7 - 3) == 0 else 0),
}


def _kilim(what: str) -> str:
    """Woven from the middle outwards, so that both ends agree."""
    field, _, edge, tooth, wool, knot = WEAVE[what]
    rows: list[list[str]] = []
    for j in range(ROWS):
        row = []
        for i in range(COLS):
            x, y, rim = int(abs(i - 12.5)), int(abs(j - 10.5)), min(i, j, COLS - 1 - i, ROWS - 1 - j)
            if rim == 0:
                col = edge
            elif rim == 1:
                col = tooth if ((i if j in (1, ROWS - 2) else j) // 2) % 2 else edge
            elif what == "folder" or x > 6:
                col = wool[knot(x, y, j)]
            elif x == 6:
                col = edge
            elif y > 7:
                col = wool[0] if (x + y) % 2 and wool[0] != field else field
            else:
                col = field
            row.append(col)
        rows.append(row)
    runs: dict[str, str] = {}
    for j, row in enumerate(rows):
        i = 0
        while i < COLS:
            n = i
            while n < COLS and row[n] == row[i]:
                n += 1
            runs[row[i]] = runs.get(row[i], "") + f"M{9 + i * U} {4 + j * U}h{(n - i) * U}v{U}h-{(n - i) * U}z"
            i = n
    threads = "".join(f"M{x} {6.500 + i * 5.200:.1f}l{d * (6.500 if i % 2 else 5.5)} {0.8 if i % 2 else -0.6}" for x, d in ((9, -1), (87, 1)) for i in range(13))
    cloth = "".join(f'<path d="{d}" fill="{col}" stroke="{col}" stroke-width=".4"/>' for col, d in runs.items())
    folds = '<path d="M9 4H22V70H9ZM74 4H87V70H74Z" fill="#000000" opacity=".10"/><path d="M30 4H38V70H30Z" fill="#ffffff" opacity=".10"/><path d="M9 62H87V70H9Z" fill="#000000" opacity=".12"/>'
    return f'<path d="{threads}" fill="none" stroke="{INK}" stroke-width="4.200" stroke-linecap="round"/><path d="{threads}" fill="none" stroke="{CREAM2}" stroke-width="2.200" stroke-linecap="round"/><path d="M7.500 2.500H88.500V71.500H7.500Z" fill="{INK}"/>{cloth}{folds}'


class Balloons(Look):
    """What is a folder here? Something your grandmother wove. What is an app? What you see at five in the morning. What is a line? A rope."""

    id, name = "balloons", "Cappadocia (kilims, balloons, blue glass)"
    home, late = "Cappadocia Dawn", "Cappadocia Dawn (Light)"
    title_size, disc, knob = 1.35, 23, 24
    key = Key("stairs", trim="ring", weight=1.6)  # a knot of a kilim; woven, so all corners
    hand = Hand(w=1.9, round=False, lens="diamond", bars="short", tip="solid", dot="diamond")
    letters = Letters("◉─◉│┘─└│", "✕◇-", "!▲✓△×", "▸", "◆", "┃│", "\U000f001c")
    tabs, motion = "round", "smooth"
    shape = {"line": "line", "wide": 2, "big": "12px", "small": "7px", "hot": "hot", "on_hot": "on_hot", "paper": "bg_alt", "bar": "bg_alt", "on": "warm", "on_on": "on_warm"}
    cuts = (Cut((34, 34, 34, 34), (17, 17, 17, 17)), Cut((15, 26, 15, 26), (0, 0, 0, 0)))
    keep = frozenset({INK, MADDER, MADDER2, INDIGO, INDIGO2, OCHRE, CREAM, CREAM2, SAGE, PLUM, TEAL, SKY, CLAY, CLAY2, WICKER, WICKER2, "#ffffff"})
    parts = dress("7px", "12px", "2px solid $line", row_on="background: $hot; color: $on_hot; font-weight: 700; border-radius: 7px; box-shadow: inset 5px 0 0 $warm;", main="background: $warm; color: $on_warm; font-weight: 700; border-radius: 7px; box-shadow: inset 0 -3px 0 alpha(#000000, 0.22);",
                  menu="background: $bg_alt; color: $fg; border: 2px solid $line; border-radius: 12px; box-shadow: inset 0 0 0 3px $bg_alt, inset 0 0 0 4px $warm, 0 8px 22px alpha($night, 0.45); padding: 11px;", thing_on="background: $pick; color: $fg; box-shadow: inset 0 0 0 2px $warm; border-radius: 7px;", switch_on="background: $warm;",
                  knob="background: radial-gradient(circle at 50% 50%, #17233a 0%, #17233a 17%, #6fb7e0 19%, #6fb7e0 32%, #ffffff 34%, #ffffff 52%, #1f55a8 54%, #1f55a8 100%); box-shadow: 0 1px 2px alpha($night, 0.5); outline: none;", mark_on="background: $warm; color: $on_warm; border: 2px solid $warm; box-shadow: none;",
                  tip="background: $soot; color: $cream; border: none; border-radius: 7px; box-shadow: none; font-weight: 700;", fill="background: repeating-linear-gradient(90deg, $warm 0px, $warm 10px, $ochre 10px, $ochre 13px, $hot 13px, $hot 23px, $ochre 23px, $ochre 26px); border-radius: 99px;", card="background: $surface; color: $fg; border: 2px solid $line; border-radius: 12px; box-shadow: inset 0 -4px 0 alpha($warm, 0.55);",
                  toast="background: $bg_alt; color: $fg; border: 2px solid $warm; border-radius: 12px; box-shadow: none;")
    more4 = f"""{arrow("$bg_alt", "2px solid $line")}
.sidebar-pane .title {{ color: $warmlit; }}
gridview {{ background: radial-gradient(ellipse at 50% 108%, alpha($warm, 0.26), alpha($warm, 0) 60%), $bg; }}
{controls(24)}"""

    def tones(self, t: Tones, c: dict[str, str], dark: bool) -> None:
        ink = "#22130d"
        blue, clay = (c["accent"], c["accent2"]) if dark else (c["accent2"], c["accent"])

        def firm(col: str) -> str:
            return col if C.contrast(col, ink) >= 4.7 else C.ensure_contrast(col, "#ffffff", 4.7)
        hot, warm = firm(blue), firm(clay)
        t.update(hot=hot, on_hot=C.best_fg(hot, "#ffffff", ink), hotlit=C.ensure_contrast(hot, c["bg_alt"], 4.6), warm=warm, on_warm=C.best_fg(warm, "#ffffff", ink), warmlit=C.ensure_contrast(clay, c["bg_alt"], 4.6), line=C.mix(c["border"], warm, 0.30), soot=ink, cream=CREAM, ochre=OCHRE,
                 well=C.mix(c["bg"], "#000000", 0.22) if dark else "#fffdf8", edge="#0a101d" if dark else "#6b4936", rope="#d9bd8a" if dark else "#a87c49")

    # ------------------------------------------------------------- pictures
    def window(self, t: Tones) -> Nine:
        """The window is a kilim: borders all around, and its fringe hangs over the edge."""
        n, side = 144, 36
        surf, k = art.sheet(n, n)
        edge, foot = t["edge"], n - 8.5
        for i in range(24):  # the fringe: six threads to a knot, the same after every 72
            x = 3 + i * 6
            k.round()
            k.svg(f"M{x} {foot - 1}Q{x + (1 if i % 2 else -1)} {foot + 4} {x + (0.8 if i % 2 else -0.8)} {n - 1.6}").stroke(edge, 3.4)
            k.svg(f"M{x} {foot - 1}Q{x + (1 if i % 2 else -1)} {foot + 4} {x + (0.8 if i % 2 else -0.8)} {n - 1.6}").stroke(CREAM2 if i % 3 else OCHRE, 1.7)
        k.box(0, 0, n, foot, 5).fill(edge)
        k.box(1.2, 1.2, n - 2.4, foot - 2.4, 4)
        with k.inside():
            k.use(MADDER)
            k.c.paint()
            for x in range(0, n, 12):  # teeth above and below
                k.poly((x, 1), (x + 12, 1), (x + 6, 6.6)).fill(CREAM)
                k.poly((x + 3, 1), (x + 9, 1), (x + 6, 3.8)).fill(INDIGO)
                k.poly((x, foot - 1), (x + 12, foot - 1), (x + 6, foot - 7)).fill(CREAM)
                k.poly((x + 3, foot - 1), (x + 9, foot - 1), (x + 6, foot - 4)).fill(INDIGO)
                k.poly((x + 6, foot - 8.6), (x + 12, foot - 8.6), (x + 15, foot - 11.4), (x + 9, foot - 11.4)).fill(OCHRE)
            for y in range(0, n, 12):  # and a chain at the sides
                for x in (4.2, n - 4.2):
                    k.poly((x, y + 1), (x + 2.6, y + 6), (x, y + 11), (x - 2.6, y + 6)).fill(OCHRE)
                    k.poly((x, y + 4), (x + 1.2, y + 6), (x, y + 8), (x - 1.2, y + 6)).fill(INDIGO)
            for x in (0, n - 22):  # a star where they meet
                for y in (0, foot - 22):
                    cx, cy = x + (9.5 if x == 0 else 12.5), y + (9.5 if y == 0 else 12.5)
                    k.box(cx - 9.5, cy - 9.5, 19, 19).fill(INDIGO2)
                    for a in (0, math.pi / 4):
                        with k.at(cx, cy, turn=a):
                            k.box(-5.6, -5.6, 11.2, 11.2).fill(CREAM)
                    with k.at(cx, cy, turn=math.pi / 4):
                        k.box(-3.7, -3.7, 7.4, 7.4).fill(MADDER)
                        k.box(-1.5, -1.5, 3, 3).fill(OCHRE)
        k.box(7.4, 7.4, n - 14.8, foot - 19.8, 3).fill(edge)
        art.hole(k, 8.4, 8.4, n - 16.8, foot - 21.8)
        return Nine(art.png(surf), (72, 72, 72, 72), (36, 36, 36, 36), "round")

    inset = (9, 9, 22, 9)

    def strip(self, t: Tones) -> Strip:
        """A rope, and what the market hangs on it."""
        w, h = 288, 30
        surf, k = art.sheet(w, h)
        k.box(0, 0, w, h).fill(t["bg"])
        k.box(0, 0, w, 1.6).fill(t["line"])
        k.round()

        def rope(x: float) -> float:
            return 3.4 + 5.2 * math.sin((x % 72) / 72 * math.pi) ** 0.9
        pts = [(x, rope(x)) for x in range(0, w + 1, 3)]
        k.poly(*pts, close=False).stroke(t["edge"], 4)
        k.poly(*pts, close=False).stroke(t["rope"], 2.4)
        for x in range(0, w, 6):
            k.line(x + 1, rope(x + 1) + 0.9, x + 3.4, rope(x + 3) - 0.9).stroke(t["edge"], 0.7, 0.7)

        def eye(x: float, y: float, r: float) -> None:
            k.dot(x, y, r + 0.9).fill(t["edge"])
            for q, col in ((1, "#1f55a8"), (0.62, "#ffffff"), (0.40, "#6fb7e0"), (0.20, "#17233a")):
                k.dot(x, y + (1 - q) * r * 0.12, r * q).fill(col)
            k.oval(x - r * 0.38, y - r * 0.55, r * 0.26, r * 0.14, -0.6).fill("#ffffff", 0.7)

        def tassel(x: float, col: str, band: str, long: float) -> None:
            y = rope(x) + 1.4
            k.svg(f"M{x - 2.2} {y + 3}L{x - 3.6} {y + long}L{x + 3.6} {y + long}L{x + 2.2} {y + 3}Z").stroke(t["edge"], 1.8)
            k.svg(f"M{x - 2.2} {y + 3}L{x - 3.6} {y + long}L{x + 3.6} {y + long}L{x + 2.2} {y + 3}Z").fill(col)
            for i in (-1.5, 0, 1.5):
                k.line(x + i * 0.7, y + 6, x + i * 1.5, y + long - 0.4).stroke(INK, 0.5, 0.45)
            k.dot(x, y + 2, 2.7).fill(t["edge"])
            k.dot(x, y + 2, 1.9).fill(band)
            k.line(x - 2.4, y + 5, x + 2.4, y + 5).stroke(band, 1.4)

        def pot(x: float, body: str, band: str) -> None:
            y = rope(x) + 1
            k.line(x, y, x, y + 4).stroke(t["rope"], 1)
            d = f"M{x - 2} {y + 4}L{x + 2} {y + 4}L{x + 1.7} {y + 6}C{x + 6.6} {y + 8} {x + 5.4} {y + 14} {x + 2} {y + 15.6}L{x - 2} {y + 15.6}C{x - 5.4} {y + 14} {x - 6.6} {y + 8} {x - 1.7} {y + 6}Z"
            k.svg(d).stroke(t["edge"], 1.8)
            k.svg(d)
            with k.inside():
                k.use(body)
                k.c.paint()
                k.box(x - 8, y + 9.4, 16, 2.6).fill(band)
                for i in range(-3, 4):
                    k.poly((x + i * 2.4 - 1.2, y + 12), (x + i * 2.4 + 1.2, y + 12), (x + i * 2.4, y + 9.4)).fill(CREAM)
        for x, r in ((36, 7.0), (108, 5.4), (180, 7.0), (252, 5.4)):
            k.line(x, rope(x), x, rope(x) + 4).stroke(t["rope"], 1.2)
            eye(x, rope(x) + 4 + r, r)
        for x, col, band, long in ((14, MADDER, OCHRE, 15), (58, TEAL, CREAM, 13), (86, OCHRE, MADDER, 14), (130, PLUM, OCHRE, 15), (158, INDIGO, CREAM, 14), (202, MADDER, CREAM, 13), (230, TEAL, OCHRE, 15), (274, OCHRE, INDIGO, 14)):
            tassel(x, col, band, long)
        for x, body, band in ((72, CLAY, INDIGO2), (216, INDIGO, MADDER2)):
            pot(x, body, band)
        return Strip(art.png(surf), w, h)

    def control(self, t: Tones, name: str, over: bool = False) -> bytes:
        """Blue glass against the evil eye, and two of its cousins. They look at you until you come near."""
        n = self.knob
        surf, k = art.sheet(n, n)
        k.round()
        c = n / 2
        glass, dark = {"close": ("#c23b2c", "#8a2219"), "max": ("#1f55a8", "#143a78")}.get(name, ("#e09a2e", "#a86c14"))
        k.dot(c, c, 10.6).fill(t["edge"])
        k.dot(c, c, 9.6).fill(dark)
        k.dot(c, c - 0.5, 9.1).fill(glass)
        if over:
            k.dot(c, c, 6.6).fill("#ffffff")
            col = "#17233a"
            if name == "close":
                k.line(c - 2.8, c - 2.8, c + 2.8, c + 2.8).line(c - 2.8, c + 2.8, c + 2.8, c - 2.8).stroke(col, 2.2)
            elif name == "max":
                k.box(c - 2.9, c - 2.9, 5.8, 5.8, 0.8).stroke(col, 2)
            else:
                k.line(c - 3.2, c, c + 3.2, c).stroke(col, 2.3)
        else:
            k.dot(c, c + 0.5, 5.9).fill("#ffffff")
            k.dot(c, c + 0.8, 4.0).fill("#6fb7e0")
            k.dot(c, c + 0.9, 2.1).fill("#17233a")
        k.oval(c - 4.4, c - 6.4, 2.6, 1.2, -0.62).fill("#ffffff", 0.75)
        return art.png(surf)

    def plate(self, t: Tones, fill: str, bar: bool) -> str:
        line, warm, hot = t["line"], t["warm"], t["hot"]
        if bar:  # the two selvedges of a runner
            ends = "".join(f'<path d="M{x} 1.800H{x + q}V{N - 1.8}H{x}Z" fill="{col}"/>' for x, q, col in ((6, 3, MADDER), (9, 1.5, OCHRE), (10.5, 4.5, INDIGO), (15, 1.5, CREAM2), (16.5, 2.5, MADDER), (N - 9, 3, MADDER), (N - 10.5, 1.5, OCHRE), (N - 15, 4.5, INDIGO), (N - 16.5, 1.5, CREAM2), (N - 19, 2.5, MADDER)))
            return f'<path d="{box(0, 0, N, N, (7,) * 4)}" fill="{line}"/><path d="{box(1.8, 1.8, N - 1.8, N - 1.8, (5.5,) * 4)}" fill="{fill}"/>{ends}'
        r = 12
        steps = "".join(f'<g transform="translate({x} {y}) scale({a} {b})"><path d="M7 7H27V11H23V15H19V19H15V23H11V27H7Z" fill="{warm}"/><path d="M7 7H19V11H15V15H11V19H7Z" fill="{hot}"/><path d="M7 7H11V11H7Z" fill="{t["ochre"]}"/></g>' for x, a in ((0, 1), (N, -1)) for y, b in ((0, 1), (N, -1)))
        return (f'<path d="{box(0, 0, N, N, (r,) * 4)}" fill="{line}"/><path d="{box(2, 2, N - 2, N - 2, (r - 1.8,) * 4)}" fill="{fill}"/><path d="{box(6, 6, N - 6, N - 6, (4,) * 4)}" fill="none" stroke="{warm}" stroke-width="1.500"/>{steps}')

    # ------------------------------------------------------------- GTK 3, Xfwm4
    def gtk3(self, p, t: Tones) -> None:
        p["header"] += f" border-bottom: 4px solid {t['warm']};"

    def faces(self, t: Tones, disc: Callable[..., str]) -> tuple[dict[str, str], str]:
        return {"": disc("#e09a2e", INK), ".close": disc("#c23b2c", INK), ".maximize": disc("#2f6cc4", INK), ":hover": disc("#ffffff", INK)}, INK

    def frame3(self, t: Tones) -> tuple[str, int]:
        return f"0 0 0 3px {MADDER}, 0 0 0 5px {OCHRE}, 0 0 0 7px {t['edge']}, 0 12px 28px 4px alpha(#000000, 0.38)", 9

    def xfwm(self, b, name: str, over: bool, down: bool) -> None:
        if name in self.known:
            b.disc(t_edge := INK, b.r + 1)
            b.disc({"close": "#c23b2c", "hide": "#e09a2e"}.get(name, "#2f6cc4"))
            b.disc("#ffffff", b.r * 0.66)
            b.sign(t_edge, 2.0 if over or down else 1.6)
        else:
            b.sign("fg", 1.6)

    # ---------------------------------------------------------------- icons
    def folder(self, what: str) -> str:
        if what in FILES:
            return self._sheet(what)
        if what.startswith("trash"):
            return self._jar(what.endswith("full"))
        if what == "home":
            return self._chimney()
        return _kilim(what) + (moved(sign(what, WEAVE[what][1], 6), 0, -18, 0.96) if what != "folder" else "")

    @staticmethod
    def _chimney() -> str:
        """People have lived in these for a very long time. There is still a light on."""
        s = f'stroke="{INK}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"'
        return (f'<path d="M4 78C8 66 14 62 20 60 22 40 26 28 32 20L46 18C52 28 56 40 58 54 62 46 66 40 70 38L78 38C84 48 88 62 92 78Z" fill="{CLAY}" {s}/><path d="M46 18C52 28 56 40 58 54 60 62 60 70 58 78H44C48 60 46 36 40 19ZM78 38C84 48 88 62 92 78H78C80 62 78 48 74 38Z" fill="{CLAY2}" opacity=".75"/>'
                f'<path d="M24 22C24 14 30 4 40 1 48 4 54 12 55 20 46 25 32 26 24 22Z" fill="{WICKER2}" {s}/><path d="M64 40C64 34 68 28 74 26 80 28 84 34 85 39 78 43 70 43 64 40Z" fill="{WICKER2}" {s}/><path d="M30 14Q34 7 40 5" fill="none" stroke="{CREAM2}" stroke-width="2.200" stroke-linecap="round" opacity=".7"/>'
                f'<path d="M27 78V62Q27 53 35 53T43 62V78Z" fill="{INK}"/><path d="M29.500 78V62.500Q29.500 55.500 35 55.500T40.500 62.500V78Z" fill="{TEAL}"/><path d="M35 56V78" stroke="{INK}" stroke-width="1.300"/><circle cx="37.500" cy="68" r="1.200" fill="{OCHRE}"/>'
                f'<path d="M31 45V39Q31 35 34.500 35T38 39V45Z" fill="#ffd978" {s}/><path d="M69 58V53Q69 49.500 72 49.500T75 53V58Z" fill="#ffd978" {s}/><path d="M48 60h4M48 66h4M66 66h3M71 66h3M76 66h3" stroke="{INK}" stroke-width="2.600" stroke-linecap="round"/>'
                f'<path d="M22 78H48V82H22Z" fill="{MADDER}" stroke="{INK}" stroke-width="1.500"/><path d="M27 80h3M33 80h3M39 80h3" stroke="{CREAM}" stroke-width="1.800"/>')

    @staticmethod
    def _sheet(what: str) -> str:
        """Paper with a woven end, fringe and all."""
        fringe = "".join(f"M{x} 75v6" for x in range(22, 77, 5))
        teeth = "".join(f"M{19 + i * 9.67:.2f} 74l4.830-7.500 4.830 7.500z" for i in range(6))
        page = (f'<path d="{fringe}" stroke="{INK}" stroke-width="4" stroke-linecap="round"/><path d="{fringe}" stroke="{CREAM2}" stroke-width="2" stroke-linecap="round"/><path d="M20 2H63L77 16V76H19V4Q19 2 20 2Z" fill="{CREAM}" stroke="{INK}" stroke-width="1.700" stroke-linejoin="round"/>'
                f'<path d="M19.800 62H76.200V75.200H19.800Z" fill="{MADDER}"/><path d="{teeth}" fill="{OCHRE}"/><path d="M19.800 63.500H76.200" stroke="{INDIGO}" stroke-width="3"/><path d="M63 2V13Q63 16 66 16H77Z" fill="{SKY}" stroke="{INK}" stroke-width="1.500" stroke-linejoin="round"/>')
        if what == "text":
            return f'{page}<path d="M28 16h24M28 26h40M28 36h40M28 46h28" stroke="{INDIGO}" stroke-width="3.400" stroke-linecap="round"/>'
        if what == "image":
            return (f'{page}<path d="M26 21H70V56H26Z" fill="{SKY}" stroke="{INK}" stroke-width="1.500"/><path d="M26.800 55.200V47L33 40 37 43 42 34 47 43 53 39 59 46 64 42 69.200 47V55.200Z" fill="{CLAY}"/><path d="M56 25C61 25 63 29 62.500 32 62 35 58.500 38 58 39H54C53.500 38 50 35 49.500 32 49 29 51 25 56 25Z" fill="{MADDER}" stroke="{INK}" stroke-width="1.200"/><path d="M56 25V39" stroke="{OCHRE}" stroke-width="2.600"/><path d="M54.500 40.500h3v2.500h-3z" fill="{INK}"/><circle cx="33" cy="28" r="3.200" fill="{CREAM}"/>')
        body = sign("music", MADDER, 5) if what == "audio" else f'<path d="{ON_PAPER[what]}" fill="{MADDER if what == "video" else "none"}" stroke="{MADDER}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>'
        return f'{page}<g transform="translate(0 {3 if what == "archive" else -19})">{body}</g>'

    @staticmethod
    def _jar(full: bool) -> str:
        """From the wheels at the red river. The lid is somewhere."""
        s = f'stroke="{INK}" stroke-width="2" stroke-linejoin="round"'
        wool = ""
        if full:
            for x, y, r, col in ((32, 14, 11, MADDER), (62, 13, 11.5, INDIGO), (47, 8, 12, OCHRE)):
                wool += f'<circle cx="{x}" cy="{y}" r="{r}" fill="{col}" {s}/><path d="M{x - r * .8:.1f} {y}Q{x} {y - r * .7:.1f} {x + r * .8:.1f} {y}M{x - r * .6:.1f} {y + r * .5:.1f}Q{x} {y - r * .1:.1f} {x + r * .8:.1f} {y + r * .4:.1f}M{x - r * .5:.1f} {y - r * .6:.1f}Q{x + r * .1:.1f} {y - r * .9:.1f} {x + r * .6:.1f} {y - r * .5:.1f}" fill="none" stroke="{CREAM}" stroke-width="1.300" opacity=".8"/>'
            wool += f'<path d="M73 18C84 20 80 34 88 36 92 38 90 44 86 44" fill="none" stroke="{INK}" stroke-width="3.600" stroke-linecap="round"/><path d="M73 18C84 20 80 34 88 36 92 38 90 44 86 44" fill="none" stroke="{INDIGO}" stroke-width="1.900" stroke-linecap="round"/>'
        mouth = "" if full else f'<ellipse cx="48" cy="16" rx="20" ry="5.500" fill="{INK}"/><ellipse cx="48" cy="17.500" rx="15" ry="3.200" fill="{CLAY2}" opacity=".7"/>'
        pot = "M27 16H69L66 26C82 32 86 46 80 60 76 70 68 78 62 80H34C28 78 20 70 16 60 10 46 14 32 30 26Z"
        teeth = "".join(f"M{12 + i * 9} 50l4.500-8 4.500 8z" for i in range(8))
        eyes = "".join(f'<circle cx="{x}" cy="59" r="3.600" fill="{CREAM}"/><circle cx="{x}" cy="59" r="1.500" fill="{INDIGO2}"/>' for x in (26, 37, 48, 59, 70))
        return (f'<defs><clipPath id="p"><path d="{pot}"/></clipPath></defs>{wool}<path d="{pot}" fill="{CLAY}"/><g clip-path="url(#p)"><path d="M8 40H90V66H8Z" fill="{INDIGO}"/><path d="{teeth}" fill="{OCHRE}"/><path d="M8 40H90M8 66H90" stroke="{CREAM}" stroke-width="2.600"/>{eyes}<path d="M66 20C90 34 88 66 62 82H80L96 40Z" fill="#000000" opacity=".16"/><path d="M24 34Q18 42 20 52" fill="none" stroke="#ffffff" stroke-width="3.600" stroke-linecap="round" opacity=".45"/></g>'
                f'<path d="{pot}" fill="none" {s}/><path d="M24 13H72V19H24Z" fill="{CLAY2}" {s} opacity="{1 if full else 0}"/>{mouth}')

    def app(self, cr: cairo.Context, s: cairo.ImageSurface, t: Callable[[str], str], seed: int) -> None:
        """Up before the sun, all of them."""
        k = Ink(cr, type("T", (), {"of": staticmethod(t)})(), keep=self.keep)  # type: ignore[arg-type]
        k.round()
        one, two = ((MADDER, OCHRE), (INDIGO, SKY), (TEAL, CREAM2), (OCHRE, MADDER), (PLUM, CLAY), (SAGE, CREAM2))[seed % 6]
        m, cy, r = S / 2, 80, 75

        def skin() -> None:
            cr.new_path()
            cr.move_to(m - 21, 157)
            cr.curve_to(m - 30, 142, m - r - 4, 122, m - r, cy)
            cr.curve_to(m - r, cy - 41, m - 41, cy - r, m, cy - r)
            cr.curve_to(m + 41, cy - r, m + r, cy - 41, m + r, cy)
            cr.curve_to(m + r + 4, 122, m + 30, 142, m + 21, 157)
            cr.close_path()
        for d in (-1, 1):  # ropes, and what they carry
            k.line(m + d * 19, 155, m + d * 13, 172).stroke(INK, 5)
            k.line(m + d * 19, 155, m + d * 13, 172).stroke(CREAM2, 1.8)
        k.box(m - 18, 168, 36, 21, 5).fill(INK)
        k.box(m - 15, 171, 30, 15, 3).fill(WICKER)
        for i in range(4):
            k.line(m - 15, 174.5 + i * 3.6, m + 15, 174.5 + i * 3.6).stroke(WICKER2, 1.2)
        k.box(m - 16, 169.5, 32, 4, 2).fill(MADDER2)
        k.svg(f"M{m} 146C{m + 9} 156 {m + 6} 165 {m} 165C{m - 6} 165 {m - 9} 156 {m} 146Z").fill("#ff9a3d")
        k.svg(f"M{m} 153C{m + 5} 159 {m + 3} 164 {m} 164C{m - 3} 164 {m - 5} 159 {m} 153Z").fill("#ffe08a")
        skin()
        k.stroke(INK, 7)
        skin()
        with k.inside():
            k.use(one)
            cr.paint()
            for a, b in ((-0.98, -0.72), (-0.40, -0.13), (0.13, 0.40), (0.72, 0.98)):  # gores
                cr.new_path()
                cr.move_to(m, cy - r - 2)
                cr.curve_to(m + a * r * 1.04, cy - r * 0.86, m + a * r * 1.10, cy + 24, m + a * 22, 160)
                cr.line_to(m + b * 22, 160)
                cr.curve_to(m + b * r * 1.10, cy + 24, m + b * r * 1.04, cy - r * 0.86, m, cy - r - 2)
                k.fill(two)

            def belt(y0: float, y1: float, col: str, bend: float = 9) -> None:
                k.svg(f"M0 {y0}Q{m} {y0 + bend * 2} {S} {y0}L{S} {y1}Q{m} {y1 + bend * 2} 0 {y1}Z").fill(col)
            top, low = cy - 44, cy + 34
            belt(top - 13, low + 13, INK)
            belt(top - 10.5, low + 10.5, one if one != OCHRE else MADDER)
            for i in range(17):  # the same teeth as on the rugs
                x = m + (i - 8) * 10.5
                lift = 18 * (1 - ((x - m) / m) ** 2) * 0.5
                k.poly((x - 5.25, top - 1 + lift), (x + 5.25, top - 1 + lift), (x, top - 9 + lift)).fill(CREAM)
                k.poly((x - 5.25, low + 1 + lift), (x + 5.25, low + 1 + lift), (x, low + 9 + lift)).fill(CREAM)
            belt(top - 2, low + 2, INK)
            belt(top, low, CREAM)
            k.shade(cairo.LinearGradient(m - r, 0, m + r, 0), [(0, INK, 0.30), (0.20, INK, 0), (0.72, INK, 0), (1, INK, 0.42)])
            cr.paint()
            k.svg(f"M{m - 56} {cy - 28}C{m - 50} {cy - 48} {m - 34} {cy - 62} {m - 16} {cy - 67}").stroke("#ffffff", 5, 0.55)
        k.box(m - 21, 154, 42, 5, 2).fill(INK)
        flat, x, y = fit(s, 70, 78, cy + 4)
        spread(cr, flat, x, y + 1.6, 1.4, "#cdb48a", 12)
        put(cr, flat, x, y)
        roll = dice(seed)
        if seed % 3 == 0:  # sand, for later
            for d in (-1, 1):
                k.line(m + d * 17, 172, m + d * 24, 176).stroke(INK, 2)
                k.oval(m + d * 25, 181, 5, 6.5).fill(INK)
                k.oval(m + d * 25, 181, 3.2, 4.700).fill(OCHRE)
        elif seed % 3 == 1:  # another one, far behind
            d = 1 if roll() < 0.5 else -1
            x, y = m + d * 72, 150
            k.dot(x, y, 14).fill(INK)
            k.poly((x - 11, y + 7), (x + 11, y + 7), (x + 4, y + 20), (x - 4, y + 20)).fill(INK)
            k.dot(x, y, 11).fill(two)
            k.poly((x - 9, y + 6), (x + 9, y + 6), (x + 3, y + 17), (x - 3, y + 17)).fill(two)
            k.oval(x, y + 1, 4, 11).fill(MADDER if two != MADDER else CREAM)
            k.box(x - 4, y + 22, 8, 7, 1.5).fill(INK)
            k.box(x - 2.5, y + 23.5, 5, 4, 1).fill(WICKER)

    # ---------------------------------------------------------------- words
    def prompt(self, nerd: bool) -> Prompt:
        return Prompt([Bit("◈ ", "warmlit"), Bit("{dir}", "hotlit", bold=True)], [Bit(" ◆ ", "muted"), Bit("{branch}", "green")],
                      [Bit("◆", "warmlit"), Bit("❯", "hotlit", bold=True)], [Bit("◆", "red"), Bit("❯", "red", bold=True)], [Bit("landed in a vineyard: {code}", "red")])

    def bar(self, c: dict[str, str], t: Tones, dark: bool, on: Callable[[str], str]) -> Bar:
        back = c["bg_alt"]
        dim = C.ensure_contrast(c["muted"], back, 4.5)
        return Bar(back, dim, "point", [Cell(" ◉ {session} ", t["on_hot"], t["hot"], True)],
                   [Cell("baskets: {windows} ", dim), Cell(" {dir} ", c["fg"], c["surface"]), Cell(" {sun} {clock} ", t["on_warm"], t["warm"], True)],
                   [Cell(" {n} {name} ", dim)], [Cell(" ◈ {n} {name} ", t["on_warm"], t["warm"], True)], Cell(" LIFT-OFF ", t["soot"], OCHRE, True), " ")

    ask, rofi_size = "where to?", 24
    rofi_field = "border: 2px; border-color: $line; border-radius: 7px; background-color: $well;"
    rofi_on = "border-radius: 7px;"

    def rofi_title(self) -> str:
        return "Kapadokya"

    def lock(self, k: Lock) -> list[str]:
        t = k.t
        beads = []
        for x in (-250, 250):  # they never sleep
            for r, col in ((44, "#1f55a8"), (27, "#ffffff"), (18, "#6fb7e0"), (9, "#17233a")):
                beads.append(k.shape(r, r, x, 100, k.rgb(col), k.rgb(col), 99, thick=0))
        return [*locked(k, t["warm"], t["hot"], k.c["bg_alt"], 12, "bend your knees for the landing", 3), k.shape(600, 10, 0, -112, k.rgb(MADDER), k.rgb(MADDER), 0, thick=0), k.shape(600, 4, 0, -103, k.rgb(OCHRE), k.rgb(OCHRE), 0, thick=0), *beads]
