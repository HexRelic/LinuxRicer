"""Blood and wax: the post of somebody who never opens the curtains. Letters with wax seals, thorns, and what drips."""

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

BONE, PAPER, SHADE, INK, RED, DARK, NIGHT, GOLD = "#efe0d0", "#e3cfb4", "#c2a585", "#3a1416", "#c41e1e", "#741414", "#1c0a0c", "#d9a441"
WAX = {"red": (RED, "#e8564c", DARK), "black": ("#3b1a20", "#7a4048", "#1a090c"), "wine": ("#7c1a2c", "#b8485a", "#430c17"), "bone": ("#d8bf9c", "#fbefdc", "#9a7c5a"), "gold": ("#b98534", "#efc877", "#73501a")}
# paper, wax, what is in the letter or on it
POST = {"folder": (PAPER, "red", "rose"), "documents": (BONE, "red", "pages"), "download": ("#d9bfa0", "black", "twine"), "music": (BONE, "wine", "staff"), "pictures": ("#d3b2a2", "gold", "portrait"),
        "videos": ("#5a2a30", "bone", "tickets"), "projects": (PAPER, "black", "plans"), "public": ("#ead9c4", "gold", "cards"), "templates": (BONE, "wine", "quill"), "desktop": ("#4b2228", "gold", "ribbon"),
        "home": ("#dcc3a4", "red", "key"), "remote": (PAPER, "wine", "wings")}
DROP = "M48 38C54 48 61 54 61 62A13 13 0 0 1 35 62C35 54 42 48 48 38Z"


def _blob(x: float, y: float, r: float, seed: int, much: float = 0.07) -> str:
    """Wax that ran where it wanted."""
    roll, n = dice(seed), 11
    pts = [(x + math.cos(i / n * math.tau) * r * (1 + (roll() - 0.4) * much * 2), y + math.sin(i / n * math.tau) * r * (1 + (roll() - 0.4) * much * 2)) for i in range(n)]
    mid = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(pts, [*pts[1:], pts[0]])]
    return f"M{mid[-1][0]:.1f} {mid[-1][1]:.1f}" + "".join(f"Q{p[0]:.1f} {p[1]:.1f} {m[0]:.1f} {m[1]:.1f}" for p, m in zip(pts, mid)) + "Z"


def _seal(x: float, y: float, r: float, wax: str, seed: int, inside: str) -> str:
    col, light, deep = WAX[wax]
    run = f"M{x - r * .5:.1f} {y + r * .7:.1f}v{r * .75:.1f}q{r * .16:.1f} {r * .2:.1f} {r * .32:.1f} 0v-{r * .7:.1f}Z" if seed % 3 else f"M{x + r * .2:.1f} {y + r * .7:.1f}v{r * .6:.1f}q{r * .15:.1f} {r * .2:.1f} {r * .3:.1f} 0v-{r * .7:.1f}Z"
    return (f'<path d="{_blob(x, y + 1.6, r + .8, seed)}" fill="{NIGHT}" opacity=".35"/><path d="{run}" fill="{col}"/><path d="{_blob(x, y, r, seed)}" fill="{col}"/><circle cx="{x}" cy="{y}" r="{r * .76:.1f}" fill="{deep}" opacity=".55"/>'
            f'<circle cx="{x}" cy="{y + .8}" r="{r * .72:.1f}" fill="{col}"/>{inside}<path d="M{x - r * .82:.1f} {y - r * .2:.1f}A{r * .86:.1f} {r * .86:.1f} 0 0 1 {x - r * .1:.1f} {y - r * .84:.1f}" fill="none" stroke="{light}" stroke-width="{r * .13:.1f}" stroke-linecap="round"/>')


def _rose(x: float, y: float, r: float) -> str:
    return (f'<circle cx="{x}" cy="{y}" r="{r}" fill="{RED}"/><path d="M{x - r} {y}a{r} {r} 0 0 0 {2 * r} 0q-{r} {r * .6:.1f} -{2 * r} 0Z" fill="{DARK}"/>'
            f'<path d="M{x - r * .5:.1f} {y - r * .1:.1f}q{r * .5:.1f} -{r * .9:.1f} {r:.1f} 0q-{r * .4:.1f} {r * .7:.1f} -{r * .8:.1f} .4q.6 -{r * .5:.1f} {r * .5:.1f} -{r * .2:.1f}" fill="none" stroke="{DARK}" stroke-width="1.500" stroke-linecap="round"/>')


def _inside(what: str) -> str:
    """What looks out of the letter."""
    lines = f'<path d="M22 13h44M22 19h52M22 25h48" stroke="{INK}" stroke-width="2" opacity=".55"/>'
    return {
        "rose": f'<path d="M66 34Q64 20 60 10" stroke="#4f6b3f" stroke-width="3" fill="none"/><path d="M63 22q10-6 14 0q-7 6-14 0Z" fill="#4f6b3f"/>{_rose(59, 7, 8.5)}',
        "pages": f'<path d="M13 9 78 4 82 40H15Z" fill="{SHADE}"/><path d="M16 5H80V40H16Z" fill="{BONE}"/>{lines}<path d="M22 9h12" stroke="{RED}" stroke-width="3"/>',
        "staff": f'<path d="M14 4H82V40H14Z" fill="{BONE}"/><path d="M14 10h68M14 14h68M14 18h68M14 22h68" stroke="{INK}" stroke-width="1" opacity=".6"/><path d="M28 20V8l12-2v12M58 20V8" stroke="{INK}" stroke-width="2.200" fill="none"/>'
                 f'<circle cx="25" cy="20" r="3.400" fill="{INK}"/><circle cx="37" cy="18" r="3.400" fill="{INK}"/><circle cx="55" cy="20" r="3.400" fill="{RED}"/>',
        "portrait": f'<ellipse cx="48" cy="17" rx="23" ry="20" fill="{GOLD}"/><ellipse cx="48" cy="17" rx="18.500" ry="16" fill="{NIGHT}"/><path d="M34 27q3-9 14-9t14 9Z" fill="{RED}"/><circle cx="48" cy="12" r="6.500" fill="{BONE}"/><path d="M40.500 12q0-9 7.500-9t7.500 9q-3-5-7.500-5t-7.500 5Z" fill="{INK}"/>',
        "tickets": f'<g transform="rotate(-9 48 20)"><path d="M18 6H60V36H18Z" fill="{GOLD}"/><path d="M50 6v30" stroke="{INK}" stroke-width="1.500" stroke-dasharray="3 2.500"/><path d="M24 14h20M24 20h14" stroke="{INK}" stroke-width="2.200"/></g><g transform="rotate(7 60 20)"><path d="M38 4H80V34H38Z" fill="{RED}"/><path d="M44 12h22M44 18h16" stroke="{BONE}" stroke-width="2.200"/><path d="M71 4v30" stroke="{BONE}" stroke-width="1.500" stroke-dasharray="3 2.500"/></g>',
        "plans": f'<path d="M20 6H76V36H20Z" fill="#33586a"/><path d="M26 30V16l9-6 9 6v14M44 22h12v8M56 30V13h12v17" fill="none" stroke="{BONE}" stroke-width="2"/><rect x="14" y="2" width="68" height="8" rx="4" fill="{BONE}"/><circle cx="78" cy="6" r="2" fill="{SHADE}"/>',
        "cards": "".join(f'<g transform="rotate({a} 48 44)"><path d="M32 4H64V44H32Z" fill="{f}" stroke="{SHADE}" stroke-width="1"/><path d="M48 9l4 5-4 5-4-5Z" fill="{c}"/></g>' for a, f, c in ((-22, PAPER, INK), (18, PAPER, INK), (-3, BONE, RED))),
        "quill": f'<path d="M34 40Q44 18 70 -3Q72 14 58 24Q50 30 40 34L36 41Z" fill="{DARK}" stroke="{SHADE}" stroke-width="1.400"/><path d="M34 41Q48 20 68 0" stroke="{SHADE}" stroke-width="1.300" fill="none"/><path d="M58 12l6 5M52 18l6 5M46 24l5 4" stroke="{SHADE}" stroke-width="1" opacity=".7"/>',
        "key": f'<circle cx="62" cy="8" r="8" fill="none" stroke="{GOLD}" stroke-width="4"/><circle cx="62" cy="8" r="2" fill="{RED}"/><path d="M62 16V40" stroke="{GOLD}" stroke-width="4"/>',
        "wings": f'<path d="M48 26Q44 14 33 13Q30 5 20 4Q22 12 14 13Q8 7 2 9Q8 17 6 27Q14 22 20 28Q28 22 34 30H62Q68 22 76 28Q82 22 90 27Q88 17 94 9Q88 7 82 13Q74 12 76 4Q66 5 63 13Q52 14 48 26Z" fill="{DARK}" stroke="{SHADE}" stroke-width="1.400" stroke-linejoin="round"/><path d="M33 13l3 14M14 13l6 13M63 13l-3 14M82 13l-6 13" stroke="{SHADE}" stroke-width="1.300"/>',
    }.get(what, "")


class Blood(Look):
    """Letters for folders, seals for apps."""

    id, name = "blood", "Blood and wax (seals and thorns)"
    home, late = "Sanguis", "Sanguis (Light)"
    keep = frozenset({GOLD, "#b98534", "#efc877", "#73501a"})
    title_size, disc, knob = 1.35, 23, 24
    key = Key("seal", trim="ring", weight=1.2)  # a wax seal; a quill
    hand = Hand("nib", 2.4, tip="arrow", dot="diamond")
    letters = Letters("†─†│┘─└│", "✕□-", "!†✓○×", "†", "•", "┃│", "\U000f0cec")
    tabs, motion = "round", "smooth"
    shape = {"line": "line", "wide": 2, "big": "12px", "small": "7px", "hot": "hot", "on_hot": "on_hot", "paper": "bg_alt", "bar": "bg_alt", "pill": "99px"}
    cuts = (Cut((34, 34, 30, 34), (18, 16, 16, 16)), Cut((16, 26, 16, 26), (0, 0, 0, 0)))
    parts = dress("7px", "12px", side="background: linear-gradient(180deg, $bg_alt, $clot); color: $fg; border-right: 1px solid $line;", row_on="+ background: linear-gradient(180deg, $hotup, $hot 45%, $hotdown); text-shadow: none;",
                  main="+ background: linear-gradient(180deg, $hotup, $hot 45%, $hotdown); border: 1px solid $clotline;", button="+ box-shadow: inset 0 1px 0 alpha($bone, 0.1);",
                  knob="background: radial-gradient(circle at 35% 30%, $gleam, $hot 45%, $hotdown); box-shadow: 0 1px 2px alpha($night, 0.6); outline: none;", switch_on="background: $clotline;",
                  fill="background: linear-gradient(180deg, $gleam, $hot 35%, $hotdown); border-radius: 99px;", entry_focus="border-color: $hot; box-shadow: 0 0 0 1px $hot, 0 0 10px alpha($hot, 0.4);",
                  tip="background: $bone; color: $boneink; border: none; border-radius: 3px; box-shadow: inset 0 -2px 0 $hot; font-weight: 700;", thing_hover="+ box-shadow: inset 0 0 0 1px alpha($hot, 0.4);")
    more4 = f"""{arrow("$bg_alt", "1px solid $line")}
.sidebar-pane .title {{ color: $hotlit; }}
gridview {{ background: radial-gradient(ellipse at 50% 0%, alpha($hot, 0.16), alpha($hot, 0) 55%), radial-gradient(ellipse at 100% 100%, alpha($hot, 0.14), alpha($hot, 0) 45%), $bg; }}
{controls(24)}"""

    def tones(self, t: Tones, c: dict[str, str], dark: bool) -> None:
        hot, bone = c["accent"], c["fg"] if dark else C.mix(c["bg_alt"], "#ffffff", 0.4)
        t.update(hot=hot, on_hot=C.best_fg(hot, "#ffffff", "#1a0506"), hotlit=C.ensure_contrast(hot, c["bg_alt"], 4.6), line=C.mix(c["border"], hot, 0.45), bone=bone, boneink=C.best_fg(bone, "#ffffff", "#3a1416"),
                 hotup=C.mix(hot, "#ffffff", 0.06), hotdown=C.mix(hot, "#000000", 0.22), gleam=C.mix(hot, "#ffffff", 0.5), clot=C.mix(c["bg_alt"], hot, 0.07), clotline=C.mix(hot, "#000000", 0.4),
                 well=C.mix(c["bg_alt"], "#000000", 0.35) if dark else "#fffaf0", vein=C.ensure_contrast(c["yellow"], c["bg"], 4.5), stem="#4f6b3f" if dark else "#5d7a48")

    # ------------------------------------------------------------- pictures
    def window(self, t: Tones) -> Nine:
        """Thorns all around, and a rose in each corner."""
        n, e, a = 132, 11, 5.6
        surf, k = art.sheet(n, n)
        k.box(0, 0, n, n, 9).fill(t["line"])
        k.box(1.2, 1.2, n - 2.4, n - 2.4, 8).fill(t["bg_alt"])
        k.round()
        for turn in range(4):
            with k.at(n / 2, n / 2, turn=turn * math.pi / 2):
                with k.at(-n / 2, -n / 2):
                    pts = [(6 + i * 2, a + math.sin((6 + i * 2 - 36) / 30 * math.tau) * 1.7) for i in range(61)]
                    k.poly(*pts, close=False).stroke(t["stem"], 1.6)
                    for x in range(21, 116, 15):  # thorns, now up and now down
                        up = 1 if (x // 15) % 2 else -1
                        y = a + math.sin((x - 36) / 30 * math.tau) * 1.7
                        k.poly((x - 1.6, y), (x + 1.4, y), (x + 2.2, y + 3.4 * up)).fill(t["stem"])
                    k.oval(43.5, a + 2.3, 2.6, 1.3, 0.5).oval(88.5, a - 2.3, 2.6, 1.3, 0.5).fill(t["stem"])
        for x, y in ((7, 7), (n - 7, 7), (7, n - 7), (n - 7, n - 7)):
            k.dot(x, y, 5.2).fill(t["hot"])
            for q, r in enumerate((3.9, 2.6, 1.3)):
                k.c.new_sub_path()
                k.c.arc(x, y, r, q * 2.1, q * 2.1 + 4.3)
                k.stroke(t["hotdown"], 1.0)
            k.dot(x - 1.6, y - 2, 0.9).fill(t["gleam"], 0.8)
        art.hole(k, e, e, n - 2 * e, n - 2 * e)
        return Nine(art.png(surf), (72, 72, 72, 72), (36, 36, 36, 36), "round")

    inset = (11, 11, 11, 11)

    def strip(self, t: Tones) -> Strip:
        """It drips."""
        w, h = 260, 21
        surf, k = art.sheet(w, h)
        k.box(0, 0, w, h).fill(t["bg"])
        runs = ((12, 9, 3.2), (27, 4, 2.4), (41, 14, 2.6), (58, 6, 3.6), (80, 3, 2.2), (96, 11, 2.2), (109, 7, 3.4), (128, 16, 2.4), (143, 4, 3), (163, 9, 2.8), (178, 13, 2), (190, 5, 3.2), (212, 3, 2.4), (229, 11, 2.8), (246, 5, 2.4))
        k.c.move_to(0, 0)
        k.c.line_to(0, 3)
        for x, y, r in runs:
            k.c.curve_to(x - r * 1.5, 3, x - r, 3.4, x - r, 3 + y * 0.5)
            k.c.line_to(x - r, 2 + y)
            k.c.arc_negative(x, 2 + y, r, math.pi, 0)
            k.c.line_to(x + r, 3 + y * 0.5)
            k.c.curve_to(x + r, 3.4, x + r * 1.5, 3, x + r * 2.2, 3)
        k.c.line_to(w, 3)
        k.c.line_to(w, 0)
        k.c.close_path()
        k.fill(t["hot"])
        k.box(0, 0, w, 1).fill(t["hotdown"])
        k.round()
        for x, y, r in runs:
            if y > 5:
                k.line(x - r * 0.35, 5, x - r * 0.35, 1 + y).stroke(t["gleam"], r * 0.3, 0.6)
        for x, y in ((41.4, 19.2), (229, 17.8)):  # and it falls
            k.svg(f"M{x} {y - 2.4}C{x + 1} {y - .8} {x + 1.5} {y - .2} {x + 1.5} {y + .4}C{x + 1.5} {y + 2} {x - 1.5} {y + 2} {x - 1.5} {y + .4}C{x - 1.5} {y - .2} {x - 1} {y - .8} {x} {y - 2.4}Z").fill(t["hot"])
        return Strip(art.png(surf), w, h)

    def control(self, t: Tones, name: str, over: bool = False) -> bytes:
        """Three phials: full, half full, nearly empty. The pointer fills them."""
        n = self.knob
        surf, k = art.sheet(n, n)
        c, r, full = n / 2, 8.4, {"close": 0.0, "max": 0.5, "min": 0.76}[name] * (0.25 if over else 1)
        if over:
            k.glow(c, c, c, t["hot"], 0.85)
        k.dot(c, c, r).fill(t["well"])
        k.dot(c, c, r - 1)
        with k.inside():
            top = c - r + 2 * r * full
            k.poly((0, n), (0, top + 1), *((x, top + math.sin(x / 4.2) * 0.9) for x in range(0, n + 1)), (n, n)).fill(t["hot"])
            k.oval(c, n - 3.4, 7, 3).fill(t["hotdown"], 0.7)
        k.dot(c, c, r).stroke(C.mix(t["bone"], t["line"], 0.35), 1.5)
        k.c.new_sub_path()
        k.c.arc(c, c, r - 2.6, 3.5, 4.6)
        k.round().stroke("#ffffff", 1.4, 0.75)
        if over or name == "close":
            q, ink = 2.9, t["on_hot"]
            if name == "close":
                k.line(c - q, c - q, c + q, c + q).line(c - q, c + q, c + q, c - q)
            elif name == "max":
                k.box(c - q, c - q, 2 * q, 2 * q, 0.8)
            else:
                k.line(c - q, c + 1, c + q, c + 1)
            k.stroke(ink, 1.6)
        return art.png(surf)

    def plate(self, t: Tones, fill: str, bar: bool) -> str:
        r, line = 14 if bar else 12, t["line"]
        out = f'<path d="{box(0, 0, N, N, (r,) * 4)}" fill="{line}"/><path d="{box(2, 2, N - 2, N - 2, (r - 2,) * 4)}" fill="{fill}"/>'
        if bar:
            return out + "".join(f'<path d="M{x} 2h7v4.500a3.500 3.500 0 0 1-7 0Z" fill="{t["hot"]}"/>' for x in (7, N - 19)) + f'<path d="M15 2h4v8a2 2 0 0 1-4 0ZM{N - 11} 2h4v9a2 2 0 0 1-4 0Z" fill="{t["hot"]}"/>'
        runs = "".join(f'<path d="M{x} 2h{2 * q}v{y}a{q} {q} 0 0 1-{2 * q} 0Z" fill="{t["hot"]}"/>' for x, y, q in ((9, 7, 2.5), (15, 16, 2), (20, 4, 3), (27, 10, 1.5), (N - 31, 5, 2), (N - 25, 13, 2.5), (N - 18, 6, 2), (N - 13, 10, 1.5)))
        return out + runs + f'<path d="M12 {N - 7}H{N - 12}" stroke="{line}" stroke-width="1" stroke-opacity=".6"/>' + "".join(f'<circle cx="{x}" cy="{N - 7}" r="2.600" fill="{t["hot"]}"/>' for x in (12, N - 12))

    # ------------------------------------------------------------- GTK 3, Xfwm4
    def gtk3(self, p, t: Tones) -> None:
        p["header"] += f" border-bottom: 3px solid {t['hot']};"

    def faces(self, t: Tones, disc: Callable[..., str]) -> tuple[dict[str, str], str]:
        pale = C.mix(t["bone"], t["line"], 0.35)
        return {"": disc(t["well"], pale), ".close": disc(t["hot"], pale) + f" color: {t['on_hot']};", ".maximize": disc(t["clotline"], pale) + " color: #ffffff;", ":hover": disc(t["gleam"], pale) + " color: #1a0506;"}, t["fg"]

    def frame3(self, t: Tones) -> tuple[str, int]:
        return f"0 0 0 1px {t['clotline']}, 0 0 0 4px {t['bg_alt']}, 0 0 0 6px {t['line']}, 0 10px 28px 4px alpha({t['hotdown']}, 0.4)", 8

    def xfwm(self, b, name: str, over: bool, down: bool) -> None:
        if name in self.known:
            b.disc("line")
            b.disc({"close": "hot", "hide": "well"}.get(name, "clotline"), b.r - 1.5)
        b.sign("fg" if name == "hide" or name not in self.known else "on_hot", 2 if over or down else 1.5)

    # ---------------------------------------------------------------- icons
    def folder(self, what: str) -> str:
        if what in FILES:
            return self._page(what)
        if what.startswith("trash"):
            return self._coffin(what.endswith("full"))
        paper, wax, more = POST[what]
        seed = sum(map(ord, what))
        dark = C.is_dark(paper)
        edge, fold = C.mix(paper, NIGHT, 0.42), C.mix(paper, "#ffffff", 0.05 if dark else 0.35)
        ink = WAX[wax][2] if wax != "black" else "#e0a99c"
        inside = _inside(more)
        over = (f'<path d="M48 27V79" stroke="{RED}" stroke-width="7"/>' if more == "ribbon" else f'<path d="M5 60H91M30 27V79" stroke="{INK}" stroke-width="2"/><path d="M5 60H91M30 27V79" stroke="{GOLD}" stroke-width="1.200" stroke-dasharray="3 2"/>' if more == "twine" else "")
        sig = moved(sign(what, ink, 5), 0, -.5, 0.62) if what != "folder" else moved(f'<path d="{DROP}" fill="{ink}"/><path d="M41 62q0 6 6 7" stroke="{WAX[wax][1]}" stroke-width="2.500" stroke-linecap="round" fill="none"/>', 0, -1, 0.72)
        return (f'{inside}<path d="M5 27H91V74Q91 79 86 79H10Q5 79 5 74Z" fill="{paper}"/><path d="M5 76 38 50H58L91 76V74Q91 79 86 79H10Q5 79 5 74Z" fill="{C.mix(paper, NIGHT, .1)}"/><path d="M6 77.500 40 50M90 77.500 56 50" stroke="{edge}" stroke-width="1.300" fill="none"/>{over}'
                f'<path d="M5 28 44 59Q48 62 52 59L91 28Z" fill="{NIGHT}" opacity=".22"/><path d="M5 27 44 56Q48 59 52 56L91 27Q90 25 86 25H10Q6 25 5 27Z" fill="{fold}" stroke="{edge}" stroke-width="1.200" stroke-linejoin="round"/>'
                f'<path d="M5 27V74Q5 79 10 79H86Q91 79 91 74V27" fill="none" stroke="{edge}" stroke-width="1.600"/>{_seal(48, 53, 19, wax, seed, sig)}')

    @staticmethod
    def _page(what: str) -> str:
        page = f'<path d="M21 4Q34 7 46 4T74 5Q72 24 75 42T74 79Q60 76 48 79T21 78Q24 60 21 42T21 4Z" fill="{PAPER}" stroke="{SHADE}" stroke-width="1.600"/>'
        if what == "text":
            return page + f'<path d="M29 14h11v11h-11Z" fill="{RED}"/><path d="M32 22l2.500-6 2.500 6M33 20h3" stroke="{BONE}" stroke-width="1.500" fill="none"/><path d="M45 16h21M45 23h18M30 33h36M30 40h33M30 47h36M30 54h26" stroke="{INK}" stroke-width="2.200" opacity=".75"/>{_seal(62, 66, 8.500, "red", 5, "")}'
        if what == "image":
            return page + f'<ellipse cx="48" cy="38" rx="19" ry="23" fill="{GOLD}"/><ellipse cx="48" cy="38" rx="15.500" ry="19.500" fill="{NIGHT}"/><path d="M36 50q2-11 12-11t12 11q-5 7-12 7t-12-7Z" fill="{RED}"/><circle cx="48" cy="32" r="7" fill="{BONE}"/><path d="M40 32q0-10 8-10t8 10q-3-5-8-5t-8 5Z" fill="{DARK}"/>{_seal(66, 68, 7, "red", 4, "")}'
        return page + f'<g transform="translate(0 {0 if what == "archive" else -8})">{sign(what if what == "audio" else "", RED) or ""}<path d="{ON_PAPER[what]}" fill="{RED if what == "video" else "none"}" stroke="{RED}" stroke-width="4.500" stroke-linecap="round" stroke-linejoin="round"/>' + (
            "".join(f'<ellipse cx="{x}" cy="{y}" rx="5.500" ry="4.200" fill="{RED}" transform="rotate(-18 {x} {y})"/>' for x, y in ((38.5, 64.5), (55.5, 59.5))) if what == "audio" else "") + f'</g><path d="M30 14h36" stroke="{INK}" stroke-width="2" opacity=".5"/>{_seal(64, 70, 7.500, "wine", 7, "")}'

    @staticmethod
    def _coffin(full: bool) -> str:
        """Whoever sleeps here does not mind the paper."""
        body = "M36 4H60L76 26L64 80H32L20 26Z"
        lid = f'<path d="{body}" fill="#5a2a22" stroke="{INK}" stroke-width="2.200" stroke-linejoin="round"/><path d="M39 9H57L70 27L60 75H36L26 27Z" fill="none" stroke="#8a4a38" stroke-width="2"/><path d="M48 18V50M39 28H57" stroke="{GOLD}" stroke-width="4.500" stroke-linecap="round"/><circle cx="31" cy="27" r="1.800" fill="{GOLD}"/><circle cx="65" cy="27" r="1.800" fill="{GOLD}"/>'
        if not full:
            return lid
        return (f'<path d="{body}" fill="{NIGHT}" stroke="{INK}" stroke-width="2.200" transform="translate(-10 0)"/><path d="M30 8H48L62 27L52 74H26L16 27Z" fill="{RED}" transform="translate(-1 0)"/><path d="M14 22 34 8 44 26 24 40ZM10 44l22-6 4 18-22 6ZM18 62l18-6 3 14-17 4Z" fill="{BONE}" stroke="{SHADE}" stroke-width="1"/>'
                f'<path d="M20 25l13-9M15 50l14-4" stroke="{INK}" stroke-width="2"/><g transform="translate(15 2) rotate(7 48 40)">{lid}</g>')

    def app(self, cr: cairo.Context, s: cairo.ImageSurface, t: Callable[[str], str], seed: int) -> None:
        """A seal: wax that ran over its edge, and the logo pressed into it."""
        wax = ("red", "black", "wine", "red", "bone", "wine", "red", "black")[seed % 8]
        col, light, deep = (t(x) for x in WAX[wax])
        roll, cx, cy, r = dice(seed), S / 2, S * 0.47, 78.0
        n = 13
        pts = [(cx + math.cos(i / n * math.tau) * r * (0.96 + roll() * 0.13), cy + math.sin(i / n * math.tau) * r * (0.96 + roll() * 0.13)) for i in range(n)]
        runs = [(cx + r * x, 5 + roll() * 3, y) for x, y in ((-0.52 + roll() * 0.2, 12 + roll() * 14), (0.1 + roll() * 0.3, 8 + roll() * 6), (0.62, 14 + roll() * 12))]

        def blob(dx: float = 0, dy: float = 0) -> None:
            mid = [((a[0] + b[0]) / 2 + dx, (a[1] + b[1]) / 2 + dy) for a, b in zip(pts, [*pts[1:], pts[0]])]
            x0, y0 = mid[-1]
            cr.move_to(x0, y0)
            for (x, y), (mx, my) in zip(pts, mid):
                x, y = x + dx, y + dy
                cr.curve_to(x0 + (x - x0) * 2 / 3, y0 + (y - y0) * 2 / 3, mx + (x - mx) * 2 / 3, my + (y - my) * 2 / 3, mx, my)
                x0, y0 = mx, my
            cr.close_path()
            for x, q, far in runs:
                bottom = cy + math.sqrt(max(0, r * r - (x - cx) ** 2)) + far - q
                cr.new_sub_path()
                cr.arc(x + dx, min(S - q - 3, bottom) + dy, q, 0, math.pi)
                cr.line_to(x - q + dx, cy + dy)
                cr.line_to(x + q + dx, cy + dy)
                cr.close_path()
        for d, a in ((6, 0.16), (3, 0.2)):
            blob(0, d)
            use(cr, "#000000", a)
            cr.fill()
        blob()
        g = cairo.RadialGradient(cx - 30, cy - 40, 6, cx, cy, r * 1.35)
        g.add_color_stop_rgb(0, *C.to_rgbf(C.mix(col, light, 0.45)))
        g.add_color_stop_rgb(0.55, *C.to_rgbf(col))
        g.add_color_stop_rgb(1, *C.to_rgbf(deep))
        cr.set_source(g)
        cr.fill()
        for q, a, tone in ((62, 1, deep), (60.5, 1, C.mix(col, deep, 0.35))):  # the pressed middle, darker along its upper edge
            cr.arc(cx, cy, q, 0, math.tau)
            use(cr, tone, a)
            cr.fill()
        g = cairo.LinearGradient(0, cy - 60, 0, cy + 60)
        g.add_color_stop_rgba(0, 0, 0, 0, 0.35)
        g.add_color_stop_rgba(0.35, 0, 0, 0, 0)
        g.add_color_stop_rgba(1, *C.to_rgbf(light), 0.25)
        cr.arc(cx, cy, 60, 0, math.tau)
        cr.set_source(g)
        cr.fill()
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        for a0, a1, w, a in ((3.5, 4.5, 7, 0.7), (4.75, 4.9, 6, 0.6), (0.5, 1.2, 3, 0.35)):
            cr.new_sub_path()
            cr.arc(cx, cy, r - 7, a0, a1)
            use(cr, light, a)
            cr.set_line_width(w)
            cr.stroke()
        for x, q, _far in runs:
            cr.move_to(x - q * 0.35, cy + r * 0.86)
            cr.line_to(x - q * 0.35, min(S - 14, cy + r + 4))
            use(cr, light, 0.45)
            cr.set_line_width(2.4)
            cr.stroke()
        flat, x, y = fit(s, 78, 88, cy)
        spread(cr, flat, x, y + 1.5, 5, t(C.mix(deep, "#000000", 0.25)) if wax != "bone" else deep, 22)
        spread(cr, flat, x, y, 3.4, t(BONE), 20)
        put(cr, flat, x, y)

    # ---------------------------------------------------------------- words
    def prompt(self, nerd: bool) -> Prompt:
        full, empty = ("\uf004", "\uf08a") if nerd else ("♥", "♡")
        return Prompt([Bit("† ", "accent", bold=True), Bit("{dir}", "hotlit", bold=True)], [Bit(" ❧ ", "muted"), Bit("{branch}", "vein")],
                      [Bit(full, "hotlit", bold=True)], [Bit(empty, "red", bold=True)], [Bit("it clots: {code}", "red")])

    def bar(self, c: dict[str, str], t: Tones, dark: bool, on: Callable[[str], str]) -> Bar:
        back = c["bg_alt"]
        dim = C.ensure_contrast(c["muted"], back, 4.5)
        return Bar(back, dim, "round", [Cell("† {session}", t["on_hot"], t["hot"], True)], [Cell("the count is {count} ", dim), Cell("{dir}", c["fg"], C.mix(back, t["hot"], 0.28)), Cell("{clock}", t["boneink"], t["bone"], True)],
                   [Cell(" {n} {name} ", dim)], [Cell("{n} {name}", t["on_hot"], t["hot"], True)], Cell("bite", on(c["yellow"]), c["yellow"], True), "", True)

    ask, rofi_size = "whom may I call?", 24
    rofi_on = "border: 0 0 0 5px; border-color: $gleam;"

    def rofi_title(self) -> str:
        return "Sealed"

    def lock(self, k: Lock) -> list[str]:
        t = k.t
        return [*locked(k, t["hotlit"], t["hot"], k.c["bg_alt"], 12, "do not wake before sunset"), *(k.shape(q, y, x, 205 - y // 2, k.rgb(t["hot"]), k.rgb(t["hot"]), q // 2, thick=0) for x, y, q in ((-250, 60, 14), (-226, 34, 10), (-196, 82, 12), (214, 46, 12), (246, 70, 14)))]
