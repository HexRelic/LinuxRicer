"""A case file: folders with stamps, stains and red string, apps as photographs of the suspect, and most of the words blacked out."""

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
from ..shapes import N
from ..signs import FILES, ON_PAPER
from ..stamp import S, put, rounded, spread, use
from ..widgets import arrow, controls

MANILA, MANILA2, MANILA3, PAPER, INK, RED, TEAL, STEEL, COFFEE, TAPE = "#d9bd84", "#b8965a", "#8f7140", "#eee7d3", "#141414", "#d8201c", "#2f7f79", "#8d8a80", "#8a5a34", "#efe3b0"
FRONT, BACK = "M5 27H91V76Q91 79 88 79H8Q5 79 5 76Z", "M9 27V11Q9 8 12 8H38L44 15H84Q87 15 87 18V27Z"


def _stamp(text: str, x: float, y: float, high: float, col: str, turn: float, wide: float = 1.9) -> str:
    """A rubber stamp, hit once and hard."""
    d, long = words(text, high)
    pad = high * 0.42
    return (f'<g transform="translate({x} {y}) rotate({turn}) translate({-long / 2:.2f} {-high / 2})" fill="none" stroke="{col}" stroke-linecap="round" stroke-linejoin="round" opacity=".92"><path d="{d}" stroke-width="{wide}"/>'
            f'<path d="M{-pad:.2f} {-pad:.2f}H{long + pad:.2f}V{high + pad:.2f}H{-pad:.2f}Z" stroke-width="{wide * .85:.2f}"/></g>')


def _clip(x: float, y: float, turn: float = 0) -> str:
    d = "M-4 6V-8Q-4 -13 0 -13T4 -8V9Q4 12.500 1 12.500T-2 9V-6"
    return f'<g transform="translate({x} {y}) rotate({turn})" fill="none" stroke-linecap="round"><path d="{d}" stroke="{INK}" stroke-width="3" opacity=".35" transform="translate(.8 1)"/><path d="{d}" stroke="{STEEL}" stroke-width="2.200"/></g>'


def _bars(x: float, y: float, rows: list[tuple[float, ...]], h: float = 4, step: float = 7) -> str:
    """Lines somebody went over with a marker: (left, wide, left, wide, ...) of every line."""
    d = "".join(f"M{x + r[i]:g} {y + j * step:g}h{r[i + 1]:g}v{h}h-{r[i + 1]:g}z" for j, r in enumerate(rows) for i in range(0, len(r), 2))
    return f'<path d="{d}" fill="{INK}"/>'


def _case(what: str) -> tuple[str, str]:
    """What has happened to this file: (sticking out of it, on its cover)."""
    small = lambda k=.72, x=0, y=0: moved(sign(what, INK, 5, "square"), x, y, k)  # noqa: E731
    if what == "documents":
        return "", _bars(15, 35, [(0, 30, 34, 32), (0, 12, 16, 50), (0, 44), (0, 20, 24, 42), (0, 38)], 4.4, 8)
    if what == "download":
        return "", small(.86, -16) + _stamp("IN", 66, 55, 13, TEAL, -9, 2.6)
    if what == "music":  # the tap on the line
        reel = "".join(f'<circle cx="{x}" cy="54" r="12.500" fill="{INK}"/><circle cx="{x}" cy="54" r="9.500" fill="none" stroke="{STEEL}" stroke-width="1.200"/><circle cx="{x}" cy="54" r="3" fill="{PAPER}"/>'
                       + "".join(f'<circle cx="{x + math.cos(a) * 6.4:.1f}" cy="{54 + math.sin(a) * 6.4:.1f}" r="2.100" fill="{MANILA}"/>' for a in (0, 2.094, 4.189)) for x in (30, 66))
        return "", f'<path d="M22 64Q48 76 74 64" fill="none" stroke="{COFFEE}" stroke-width="2.400"/>{reel}'
    if what == "pictures":  # it was a weather balloon
        return "", (f'<g transform="rotate(-5 48 52)"><path d="M23 33H73V72H23Z" fill="{PAPER}" stroke="{INK}" stroke-width="1"/><path d="M27 37H69V64H27Z" fill="#7d8a8c"/><path d="M27 57Q38 52 48 56T69 54V64H27Z" fill="#3e4644"/><ellipse cx="49" cy="46" rx="12" ry="3.600" fill="#23282a"/><path d="M42.500 45Q43 39.500 49 39.500T55.500 45Z" fill="#23282a"/><path d="M42 49 39 56H59L56 49Z" fill="{PAPER}" opacity=".4"/></g>'
                    + f'<ellipse cx="49" cy="46" rx="18" ry="9.500" fill="none" stroke="{RED}" stroke-width="2.400" transform="rotate(-12 49 46)"/>' + _clip(30, 34, -8))
    if what == "videos":  # camera 3
        return "", f'<path d="M20 36H76V72H20Z" fill="{INK}"/><path d="M42 45v18l16-9Z" fill="{PAPER}"/><path d="M24 44V40H28M68 40H72V44M72 64V68H68M28 68H24V64" fill="none" stroke="{PAPER}" stroke-width="1.600"/><circle cx="66" cy="45" r="2.600" fill="{RED}"/>'
    if what == "projects":  # it is all connected
        pins = ((16, 36), (40, 48), (30, 70), (62, 36), (82, 52), (66, 70))
        way = "M16 36L40 48 62 36 82 52 66 70 40 48 30 70"
        return "", small(1.05, 5, 0) + f'<path d="{way}" fill="none" stroke="{RED}" stroke-width="1.800"/>' + "".join(f'<circle cx="{x}" cy="{y}" r="3.200" fill="{RED}" stroke="{INK}" stroke-width=".8"/><circle cx="{x - 1}" cy="{y - 1}" r="1" fill="{PAPER}"/>' for x, y in pins)
    if what == "public":  # thirty years later
        return "", small(.7, 0, -7) + _stamp("DECLASSIFIED", 48, 67, 6.4, TEAL, -4, 1.6)
    if what == "templates":  # form 27-B
        boxes = "".join(f'<path d="M17 {36 + i * 12}h8v8h-8z" fill="{PAPER}" stroke="{INK}" stroke-width="1.600"/>' for i in range(3))
        return "", boxes + f'<path d="M30 40h18M30 52h12M30 64h20" stroke="{INK}" stroke-width="2.600"/><path d="M17.500 48l3 4 6-9" fill="none" stroke="{RED}" stroke-width="2.600" stroke-linecap="round"/>' + small(.95, 18, 0)
    if what == "desktop":  # it had stood there for one second
        ring = f'<path d="M83 50A15 15 0 1 0 78 63" fill="none" stroke="{COFFEE}" stroke-width="3.400" opacity=".62" stroke-linecap="round"/><path d="M80.500 52A12 12 0 1 0 75 61" fill="none" stroke="{COFFEE}" stroke-width="1" opacity=".5"/><circle cx="58" cy="71" r="1.800" fill="{COFFEE}" opacity=".6"/>'
        return "", ring + small(.98, -14, 0)
    if what == "home":  # the safe one
        return "", small(1.0, 0, 0) + f'<path d="M36 40L60 68M60 40L36 68" stroke="{RED}" stroke-width="3.400" stroke-linecap="round"/><path d="M12 72Q22 62 30 66" fill="none" stroke="{RED}" stroke-width="2" stroke-dasharray="4 3"/>'
    if what == "remote":  # seen from above
        return "", small(.92) + f'<path d="M48 32V42M48 68V77M22 55H31M65 55H74" stroke="{RED}" stroke-width="2.400"/><circle cx="48" cy="55" r="19" fill="none" stroke="{RED}" stroke-width="2"/>'
    return "", _bars(16, 35, [(0, 20, 24, 14), (0, 32)], 4, 7.5) + _stamp("SECRET", 52, 61, 11, RED, -7, 2.5)


class Redacted(Look):
    """What is a folder here? A file they say does not exist. What is an app? A photograph with a red circle. What is a line? Something you may not read."""

    id, name = "redacted", "Case file (stamps, photographs, black bars)"
    home, late = "Redacted", "Redacted (Light)"
    title_size, disc, knob = 1.15, 22, 24
    key = Key("disc", "soft", "typed", weight=1.6)  # the key of a typewriter; stencilled on a crate
    hand = Hand("stencil", 2.0, False, bars="censored", tip="dart", dot="square")
    letters = Letters("+-+|+-+|", "x#_", "!*+.x", ">", "-", "█|", "\U000f0f2d")
    tabs, motion = "separator", "snappy"
    shape = {"line": "line", "wide": 2, "big": "3px", "small": "2px", "hot": "hot", "on_hot": "on_hot", "paper": "bg_alt", "bar": "bg_alt", "on": "hot", "on_on": "on_hot"}
    cuts = (Cut((36, 30, 24, 40), (22, 14, 14, 14)), Cut((14, 24, 14, 24), (0, 0, 0, 0)))
    keep = frozenset({MANILA, MANILA2, MANILA3, PAPER, COFFEE, TAPE, STEEL, INK})
    parts = dress("2px", "3px", "1px solid $line", button="background: $surface; color: $fg; border: 1px solid $line; border-bottom-width: 3px; border-radius: 2px; box-shadow: none;", row_on="background: $black; color: $chalk; font-weight: 700; border-radius: 0; box-shadow: inset 5px 0 0 $hot;",
                  row_hover="background: alpha($fg, 0.10); border-radius: 0; box-shadow: inset 5px 0 0 alpha($hot, 0.5);", item_hover="background: $black; color: $chalk; font-weight: 700; border-radius: 0; box-shadow: inset 5px 0 0 $hot;", main="background: $hot; color: $on_hot; font-weight: 700; border: none; border-radius: 2px; box-shadow: inset 0 0 0 2px $hot, inset 0 0 0 3px $on_hot;",
                  menu="background: $bg_alt; color: $fg; border: 1px solid $line; border-top: 6px solid $black; border-radius: 2px; box-shadow: 3px 4px 0 alpha($night, 0.45); padding: 8px;", card="background: $surface; color: $fg; border: 1px dashed $line; border-radius: 2px; box-shadow: none;",
                  tab_on="background: $manila; color: $soot; font-weight: 700; box-shadow: none; border-radius: 7px 7px 0 0;", rule="background: repeating-linear-gradient(90deg, $line, $line 8px, alpha($line, 0) 8px, alpha($line, 0) 13px); min-height: 1px;", knob="background: $chalk; box-shadow: none; outline: none; border-radius: 1px;",
                  switch="background: $well; border: 1px solid $line; border-radius: 2px; box-shadow: none;", tip="background: $manila; color: $soot; border: none; border-radius: 1px; box-shadow: 2px 3px 0 alpha($night, 0.5); font-weight: 700;", mark="background: $well; border: 2px solid $line; border-radius: 0; box-shadow: none;", mark_on="background: $hot; color: $on_hot; border: 2px solid $hot; border-radius: 0; box-shadow: none;",
                  fill="background: $hot; border-radius: 0;", trough="background: $well; box-shadow: inset 0 0 0 1px $line; border-radius: 0;", bar="background: $bg_alt; color: $fg; border: 1px solid $line; border-radius: 0; box-shadow: none;")
    more4 = f"""{arrow("$bg_alt", "1px solid $line")}
.sidebar-pane .title {{ color: $hotlit; }}
gridview {{ background: repeating-linear-gradient(0deg, alpha($line, 0.16), alpha($line, 0.16) 1px, alpha($line, 0) 1px, alpha($line, 0) 26px), linear-gradient(90deg, alpha($hot, 0) 21px, alpha($hot, 0.35) 21px, alpha($hot, 0.35) 22px, alpha($hot, 0) 22px), $bg; }}
{controls(24)}"""

    def tones(self, t: Tones, c: dict[str, str], dark: bool) -> None:
        hot, ink = c["accent"], "#141414"
        hot = C.mix(hot, "#000000", 0.10)
        t.update(hot=hot, on_hot=C.best_fg(hot, "#ffffff", ink), hotlit=C.ensure_contrast(hot, c["bg_alt"], 4.6), line=C.mix(c["border"], c["fg"], 0.22), black="#0a0a0a" if dark else "#171512", chalk="#eee7d3", manila=MANILA, manila2=MANILA2, soot="#171512", teallit=C.ensure_contrast(c["cyan"], c["bg"], 4.6),
                 well=C.mix(c["bg_alt"], "#000000", 0.32) if dark else "#fbf7ea", sheet="#e2dac4" if dark else "#fbf7ea")

    # ------------------------------------------------------------- pictures
    def window(self, t: Tones) -> Nine:
        """The scale that is laid beside the evidence: black and white, a tick for every step, a cross in every corner."""
        n, e = 128, 11
        surf, k = art.sheet(n, n)
        k.box(0, 0, n, n, 2).fill(t["black"])
        k.box(1.2, 1.2, n - 2.4, n - 2.4).fill(t["chalk"])
        for turn in range(4):
            with k.at(n / 2, n / 2, turn=turn * math.pi / 2):
                for i in range(-2, 8):
                    x = -30 + i * 10
                    if i % 2 == 0:
                        k.box(x, -n / 2 + 1.2, 10, 3.6).fill(t["black"])
                    for q in range(5):
                        k.box(x + q * 2 - 0.35, -n / 2 + 5.4, 0.7, 4 if q == 0 else 2.2).fill(t["black"])
        for x, y in ((0, 0), (n, 0), (0, n), (n, n)):
            cx, cy = x + (7 if x == 0 else -7), y + (7 if y == 0 else -7)
            k.box(cx - 5.8, cy - 5.8, 11.6, 11.6).fill(t["chalk"])
            for a in (0, 2):
                k.c.move_to(cx, cy)
                k.c.arc(cx, cy, 4, a * math.pi / 2, (a + 1) * math.pi / 2)
                k.c.close_path()
            k.fill(t["black"])
            k.dot(cx, cy, 4).stroke(t["black"], 0.9)
        k.box(e - 1, e - 1, n - 2 * e + 2, n - 2 * e + 2).fill(t["black"])
        art.hole(k, e, e, n - 2 * e, n - 2 * e)
        return Nine(art.png(surf), (68, 68, 68, 68), (34, 34, 34, 34), "round")

    inset = (11, 11, 11, 11)

    def strip(self, t: Tones) -> Strip:
        """The page they gave you."""
        w, h, roll = 340, 20, dice(27)
        surf, k = art.sheet(w, h)
        k.box(0, 0, w, h).fill(t["bg"])
        edge = [(i * 10, 15.4 + (roll() - 0.5) * 3.4) for i in range(w // 10)]
        torn = [*edge, (w, edge[0][1])]
        k.poly((0, 0), *[(x, y + 1.6) for x, y in torn], (w, 0)).fill("#000000", 0.35)
        k.poly((0, 0), *torn, (w, 0)).fill(t["sheet"])
        for y, line in ((3, ((8, 46), (60, 22), (88, 64), (196, 30), (232, 52), (290, 42))), (9.2, ((8, 24), (38, 74), (118, 34), (158, 20), (184, 62), (252, 18), (276, 50)))):
            for x, wide in line:
                k.box(x, y, wide, 4.3).fill("#0d0d0d")
        k.round()
        d, _ = words("THE", 3.6, 160, 3.4, 0.35)  # what was left standing
        k.svg(d).stroke("#0d0d0d", 0.75)
        k.oval(166, 5.2, 11.5, 4.2, -0.06).stroke(t["hot"], 1.1)
        k.box(0, 0, w, 1.2).fill(t["black"])
        return Strip(art.png(surf), w, h)

    def control(self, t: Tones, name: str, over: bool = False) -> bytes:
        """A rubber stamp, a punched hole, and a black bar."""
        n = self.knob
        surf, k = art.sheet(n, n)
        k.round()
        c = n / 2
        if name == "close":
            with k.at(c, c, turn=-0.16):
                k.dot(0, 0, 10).fill(t["hot"] if over else t["chalk"])
                col = t["chalk"] if over else t["hot"]
                k.dot(0, 0, 8.6).stroke(col, 1.5)
                k.line(-3.6, -3.6, 3.6, 3.6).line(-3.6, 3.6, 3.6, -3.6).stroke(col, 2.7)
        elif name == "max":
            k.dot(c, c, 10).fill(MANILA if not over else t["chalk"])
            k.dot(c, c, 9.4).stroke(MANILA3, 1.1)
            k.dot(c, c, 5.6 if not over else 6.6).fill("#0d0d0d")
            if over:
                k.box(c - 2.7, c - 2.7, 5.4, 5.4).stroke(t["chalk"], 1.6)
            else:
                k.c.arc(c, c, 7.4, 3.4, 4.8)
                k.stroke("#ffffff", 1.1, 0.7)
        else:
            k.dot(c, c, 10).fill(t["chalk"])
            k.dot(c, c, 9.4).stroke(STEEL, 1.1)
            k.box(c - 8 + (0 if over else 1.4), c - 2.8, 16 - (0 if over else 2.8), 5.6).fill("#0d0d0d")
            if over:
                k.line(c - 3.6, c, c + 3.6, c).stroke(t["chalk"], 1.8)
        return art.png(surf)

    def plate(self, t: Tones, fill: str, bar: bool) -> str:
        line, black, hot = t["line"], t["black"], t["hot"]
        if bar:  # the name at both ends of the sentence has been removed
            ends = "".join(f'<g transform="translate({x} 0) scale({d} 1)"><path d="M0 0H5V{N}H0Z" fill="{hot}"/><path d="M5 0H15V{N}H5Z" fill="{black}"/><path d="M17 0H19V{N}H17Z" fill="{black}"/></g>' for x, d in ((0, 1), (N, -1)))
            return f'<path d="M0 0H{N}V{N}H0Z" fill="{fill}"/><path d="M0 .75H{N}M0 {N - .75}H{N}" stroke="{line}" stroke-width="1.500"/>{ends}'
        clip = "M14 20V6Q14 1.500 18 1.500T22 6V24Q22 27.500 19 27.500T16 24V9"
        return (f'<path d="M1 7H{N - 1}V{N - 1}H1Z" fill="{fill}" stroke="{line}" stroke-width="1.500"/><path d="M1 7H{N - 1}V13H1Z" fill="{black}"/><path d="M{N - 22} 7H{N - 1}V13H{N - 22}Z" fill="{hot}"/><path d="M{N - 18} {N - 1}L{N - 1} {N - 18}V{N - 1}Z" fill="{t["manila"]}"/><path d="M{N - 18} {N - 1}L{N - 1} {N - 18}" stroke="{line}" stroke-width="1.500"/>'
                f'<path d="{clip}" fill="none" stroke="#000000" stroke-width="3" opacity=".4" transform="translate(1 1)" stroke-linecap="round"/><path d="{clip}" fill="none" stroke="#c9c5b8" stroke-width="2.200" stroke-linecap="round"/>')

    # ------------------------------------------------------------- GTK 3, Xfwm4
    def gtk3(self, p, t: Tones) -> None:
        p["header"] += f" border-bottom: 5px solid {t['black']};"

    def faces(self, t: Tones, disc: Callable[..., str]) -> tuple[dict[str, str], str]:
        return {"": disc(t["chalk"], "#0d0d0d"), ".close": disc(t["hot"], t["chalk"]) + f" color: {t['on_hot']};", ".maximize": disc(MANILA, "#0d0d0d"), ":hover": disc(t["chalk"], t["hot"])}, "#0d0d0d"

    def frame3(self, t: Tones) -> tuple[str, int]:
        return f"0 0 0 1px {t['black']}, 0 0 0 5px {t['chalk']}, 0 0 0 7px {t['black']}, 4px 12px 24px 4px alpha(#000000, 0.45)", 1

    def xfwm(self, b, name: str, over: bool, down: bool) -> None:
        if name in self.known:
            b.disc("#0d0d0d", b.r + 1)
            b.disc({"close": "hot", "hide": "chalk"}.get(name, MANILA))
            b.sign("on_hot" if name == "close" else "#0d0d0d", 2.4 if over or down else 1.8)
        else:
            b.sign("fg", 1.6)

    # ---------------------------------------------------------------- icons
    def folder(self, what: str) -> str:
        if what in FILES:
            return self._sheet(what)
        if what.startswith("trash"):
            return self._shredder(what.endswith("full"))
        _, cover = _case(what)
        page = f'<path d="M14 12H82V30H14Z" fill="{PAPER}" stroke="{STEEL}" stroke-width="1" transform="rotate(-1.500 48 20)"/>{_bars(19, 17.500, [(0, 16, 20, 26, 50, 10), (0, 30)], 3.200, 5)}'
        return (f'<path d="{BACK}" fill="{MANILA2}" stroke="{INK}" stroke-width="1.400"/><path d="M13 11.500H34" stroke="{INK}" stroke-width="2.600"/>{page}<path d="{FRONT}" fill="{MANILA}" stroke="{INK}" stroke-width="1.600" stroke-linejoin="round"/>'
                f'<path d="M6 28.300H90" stroke="{TAPE}" stroke-width="1.200"/><path d="M6 76.500H90" stroke="{MANILA2}" stroke-width="2"/>{cover}')

    @staticmethod
    def _sheet(what: str) -> str:
        page = f'<path d="M19 4H66L77 15V79H19Z" fill="{PAPER}" stroke="{INK}" stroke-width="1.500" stroke-linejoin="round"/><path d="M66 4V15H77Z" fill="{STEEL}" stroke="{INK}" stroke-width="1.200" stroke-linejoin="round"/>'
        if what == "text":
            return page + _bars(26, 13, [(0, 22), (0, 12, 15, 24), (0, 43), (0, 26, 30, 13), (0, 8, 11, 32), (0, 43), (0, 18)], 4.200, 7.4) + _stamp("NO", 62, 66, 8, RED, -12, 2.2)
        if what == "image":
            return page + f'<path d="M25 20H71V60H25Z" fill="#7d8a8c"/><path d="M25 50Q36 45 48 49T71 47V60H25Z" fill="#3e4644"/><path d="M34 60L40 40 46 60ZM40 40V34" fill="#23282a" stroke="#23282a" stroke-width="1.500"/><ellipse cx="55" cy="33" rx="10" ry="3" fill="#23282a"/><path d="M50 32Q50 27.500 55 27.500T60 32Z" fill="#23282a"/><ellipse cx="55" cy="32" rx="14.500" ry="8" fill="none" stroke="{RED}" stroke-width="2.200"/>' + _bars(25, 66, [(0, 16, 20, 24)], 4.4) + _clip(33, 7)
        body = sign("music", INK, 5, "square") if what == "audio" else f'<path d="{ON_PAPER[what]}" fill="{INK if what == "video" else "none"}" stroke="{INK}" stroke-width="5"/>'
        return page + f'<g transform="translate(0 {4 if what == "archive" else -10})">{body}</g>' + _bars(26, 66, [(0, 22, 26, 17)], 4.6) + (f'<circle cx="69" cy="26" r="3" fill="{RED}"/>' if what in ("video", "audio") else "")

    @staticmethod
    def _shredder(full: bool) -> str:
        """It was always company policy."""
        roll = dice(9)
        strips = "".join(f'<path d="M{17 + i * 5.2:.1f} 34q{(roll() - .5) * 7:.1f} {10 + roll() * 6:.1f} 0 {24 + roll() * 9:.1f}" fill="none" stroke="{PAPER if i % 3 else INK}" stroke-width="3.400"/>' for i in range(13)) if full else ""
        page = f'<path d="M26 -4H70V20H26Z" fill="{PAPER}" stroke="{INK}" stroke-width="1.400"/>{_bars(31, 1, [(0, 18, 22, 12), (0, 10, 14, 20)], 3.600, 7)}' if full else ""
        return (f'<path d="M14 32H82L78 77Q77.500 79 75 79H21Q18.500 79 18 77Z" fill="#5d5b55" stroke="{INK}" stroke-width="1.600"/>' + (f'<path d="M17 34H79L75.500 74H20.500Z" fill="#2c2b28"/>' if full else f'<path d="M30 42h36M31 52h34M32 62h32" stroke="{INK}" stroke-width="3" opacity=".5"/>') + strips +
                page + f'<path d="M8 18Q8 14 12 14H84Q88 14 88 18V34H8Z" fill="{STEEL}" stroke="{INK}" stroke-width="1.600"/><path d="M20 18.500H76V22.500H20Z" fill="{INK}"/><circle cx="78" cy="28.500" r="2.400" fill="{RED if full else TEAL}"/><path d="M14 28.500h20" stroke="{INK}" stroke-width="2.400"/>')

    def app(self, cr: cairo.Context, s: cairo.ImageSurface, t: Callable[[str], str], seed: int) -> None:
        """Photographed from a parked car, clipped to a file, circled in red."""
        roll = dice(seed)
        k = Ink(cr, type("T", (), {"of": staticmethod(t)})(), keep=self.keep)  # type: ignore[arg-type]
        k.round()
        rounded(cr, 14, 27, 164, 154, 8)
        use(cr, INK, 0.45)
        cr.fill()
        k.svg("M20 40L20 24Q20 17 27 17L70 17Q76 17 80 22L86 29L165 29Q172 29 172 36L172 60L20 60Z").fill(MANILA2)
        k.box(14, 34, 164, 143, 7).fill(MANILA)
        k.box(14, 34, 164, 143, 7).stroke(INK, 2.2)
        for i in range(4):  # what can still be read of the file
            k.box(24, 146 + i * 7.4, (34, 22, 40, 28)[(i + seed) % 4], 4.2).fill(INK, 0.9)
        with k.at(S / 2 + 2, 92, turn=(roll() - 0.5) * 0.17):
            k.box(-60, -66, 124, 146).fill(INK, 0.35)
            k.box(-62, -69, 124, 146).fill("#faf6ea")
            k.box(-62, -69, 124, 146).stroke(STEEL, 1.4)
            k.box(-55, -62, 110, 112)
            k.shade(cairo.LinearGradient(0, -62, 0, 50), [(0, "#e4e6e2"), (1, "#a9aeaa")])
            cr.fill()
            k.box(-55, -62, 110, 112)
            with k.inside():  # the grain of a long lens
                for _ in range(130):
                    k.dot((roll() - 0.5) * 110, -62 + roll() * 112, 0.5 + roll() * 0.8).fill(INK, 0.16)
            for i, wide in enumerate((44, 20)):
                k.box(-52 + (0 if i == 0 else 50), 58, wide, 9).fill(INK)
            flat, x, y = fit(s, 76, 88, -6, 0)
            spread(cr, flat, x + 1.5, y + 3, 2.4, C.mix(INK, "#a9aeaa", 0.35), 14)
            spread(cr, flat, x, y, 1.6, "#ffffff", 14)
            put(cr, flat, x, y)
            mark = seed % 4
            if mark != 3:
                a0 = roll() * 6
                for lap in range(2):  # round it twice, in a hurry
                    for i in range(41):
                        a = a0 + i / 40 * 6.5
                        r = 1 + 0.035 * math.sin(a * 2 + lap * 2) + lap * 0.045
                        (cr.line_to if i else cr.move_to)(math.cos(a) * 54 * r, -6 + math.sin(a) * 51 * r)
                    k.stroke(RED, 3.6 - lap * 1.2, 0.95 - lap * 0.25)
            else:
                k.svg("M-52 47L-30 26M-30 26L-43 27M-30 26L-31 39").stroke(RED, 4.6)
                k.svg("M-53 -48L-38 -48M-53 -40L-43 -40").stroke(RED, 3.4)
            if mark == 1:
                d, long = words("?", 24)
                with k.at(41, 53, turn=0.15):
                    k.svg(d).stroke(RED, 4.6)
        with k.at(56, 24, 2.1, turn=-0.12):  # what holds it
            d = "M-4 6L-4 -4C-4 -11 4 -11 4 -4L4 11C4 15 -2 15 -2 11L-2 -3"
            with k.at(0.7, 0.9):
                k.svg(d).stroke(INK, 2.4, 0.35)
            k.svg(d).stroke("#c9c5b8", 2)
            k.svg(d).stroke("#ffffff", 0.6, 0.7)

    # ---------------------------------------------------------------- words
    def prompt(self, nerd: bool) -> Prompt:
        return Prompt([Bit("███ ", "fg"), Bit("{dir}", "fg", bold=True)], [Bit(" re: ", "muted"), Bit("{branch}", "teallit")],
                      [Bit("█", "fg"), Bit("❯", "hotlit", bold=True)], [Bit("█", "red"), Bit("❯", "red", bold=True)], [Bit("can neither confirm nor deny {code}", "red")])

    def bar(self, c: dict[str, str], t: Tones, dark: bool, on: Callable[[str], str]) -> Bar:
        back = c["bg_alt"]
        dim = C.ensure_contrast(c["muted"], back, 4.5)
        return Bar(back, dim, "slant", [Cell(" file: {session} ", "#171512", MANILA, True), Cell("", t["black"], t["black"]), Cell("", t["hot"], t["hot"])],
                   [Cell("██████ {windows} ██ ", dim), Cell("", t["black"], t["black"]), Cell(" {dir} ", c["fg"], c["surface"]), Cell(" {clock} ", t["on_hot"], t["hot"], True)],
                   [Cell(" {n} {name} ", dim)], [Cell(" exhibit {n}: {name} ", t["chalk"], t["black"], True)], Cell(" EYES ONLY ", t["on_hot"], t["hot"], True))

    ask, rofi_size = "state your business", 20
    rofi_field = "border: 0 0 0 6px; border-color: $hot; background-color: $well;"
    rofi_on = "border: 0 0 0 6px; border-color: $hot;"

    def rofi_title(self) -> str:
        return "File no. ██-███"

    def lock(self, k: Lock) -> list[str]:
        t = k.t
        bars = [k.shape(w, 14, x, y, k.rgb("#0a0a0a"), k.rgb("#0a0a0a"), 0, thick=0) for w, x, y in ((210, -170, 178), (120, 20, 178), (90, 150, 178))]
        return [*locked(k, t["hot"], t["hot"], k.c["bg_alt"], 2, "", 2), *bars, k.label("you were never here", 16, k.rgb(C.ensure_contrast(t["hot"], k.c["bg_alt"], 4.5)), 0, -140, font=k.ui)]
