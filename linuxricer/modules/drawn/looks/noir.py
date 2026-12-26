"""Film noir: folders are matchbooks from bars that do not exist, apps shine twice on wet asphalt, and the light comes through a blind."""

from __future__ import annotations

import math
from typing import Callable

import cairo

from ....core import color as C
from ....core.scenes.ink import Ink, dice
from .. import art
from ..kit import dress, fit, locked, moved, sign
from ..look import Bar, Bit, Cell, Cut, Hand, Key, Letters, Lock, Look, Nine, Prompt, Strip, Tones
from ..shapes import N
from ..signs import FILES, ON_PAPER
from ..stamp import S, put, rounded, spread, surface, use
from ..widgets import arrow, controls

AMBER, NEON, SMOKE, PAPER, NIGHT, STEEL, TEAL, GOLD, WINE, WOOD = "#f0a63c", "#ff4d5e", "#98a2b3", "#e9e4d6", "#10141c", "#2a3242", "#56b8c8", "#f2ce6b", "#8c2432", "#d8b98a"
# the bars: (cover, print, what is on it besides the sign)
BARS = {"folder": (WINE, PAPER, "hat"), "documents": (PAPER, NIGHT, "rules"), "download": ("#1e2a44", AMBER, "stairs"), "music": (NIGHT, AMBER, "keys"), "pictures": (STEEL, PAPER, "blind"), "videos": (NIGHT, PAPER, "film"),
        "projects": (AMBER, NIGHT, "rays"), "public": ("#22524f", GOLD, "glass"), "templates": (PAPER, WINE, "check"), "desktop": ("#1e2a44", TEAL, "skyline"), "home": (WINE, GOLD, "hotel"), "remote": ("#22524f", PAPER, "phone")}


def _ornament(kind: str, col: str) -> str:
    """The print of the house, behind its sign. The cover is 12..84 wide and 14..66 high."""
    line = f'fill="none" stroke="{col}"'
    if kind == "hat":
        return f'<path d="M15 37C26 48 70 48 81 37 74 39.500 64 39 63 37L60.500 24C59 17 53 18.500 48 21.500 43 18.500 37 17 35.500 24L33 37C32 39 22 39.500 15 37Z" fill="{col}"/><path d="M34 32Q48 36.500 62 32L63 37.500Q48 42 33 37.500Z" fill="{NIGHT}"/><path d="M48 21.500Q46.500 25 48 29" fill="none" stroke="{NIGHT}" stroke-width="1.600" stroke-linecap="round" opacity=".6"/>'
    if kind == "rules":
        return f'<path d="M17 19H79M17 21.500H79M17 62H79M17 59.500H79" {line} stroke-width="1.200"/>'
    if kind == "stairs":
        return f'<path d="M12 28H24V36H36V44H48V52H60V60H72V66" {line} stroke-width="2" opacity=".55"/>'
    if kind == "keys":
        return f'<path d="M12 52H84V66H12Z" fill="{PAPER}"/><path d="M20 52V66M28 52V66M36 52V66M44 52V66M52 52V66M60 52V66M68 52V66M76 52V66" stroke="{NIGHT}" stroke-width="1"/><path d="M17.500 52h5v8h-5zM25.500 52h5v8h-5zM41.500 52h5v8h-5zM49.500 52h5v8h-5zM57.500 52h5v8h-5zM73.500 52h5v8h-5z" fill="{NIGHT}"/>'
    if kind == "blind":
        return "".join(f'<path d="M12 {17 + i * 7}H84V{19.6 + i * 7}H12Z" fill="{AMBER}" opacity="{.75 - i * .08:.2f}"/>' for i in range(7))
    if kind == "film":
        return "".join(f'<path d="M{15 + i * 9} 17h5v4h-5zM{15 + i * 9} 59h5v4h-5z" fill="{col}"/>' for i in range(8))
    if kind == "rays":
        def edge(a: float) -> str:  # where a ray leaves the cover
            far = min(36 / max(1e-6, abs(math.cos(a))), 52 / max(1e-6, abs(math.sin(a))))
            return f"{48 + math.cos(a) * far:.1f} {66 + math.sin(a) * far:.1f}"
        return "".join(f'<path d="M48 66L{edge(a)} {edge(a + .13)}Z" fill="{NEON}" opacity=".55"/>' for a in (-math.pi + .13 + i * .27 for i in range(11)))
    if kind == "glass":
        return f'<path d="M22 20H40L31 31ZM31 31V42M25 42.500H37" {line} stroke-width="2.200" stroke-linejoin="round"/><circle cx="34" cy="23" r="2.200" fill="{NEON}"/><path d="M74 20H56L65 31ZM65 31V42M59 42.500H71" {line} stroke-width="2.200" stroke-linejoin="round"/><circle cx="62" cy="23" r="2.200" fill="{NEON}"/>'
    if kind == "check":
        return "".join(f'<path d="M{12 + i * 6} {14 + (i % 2) * 5}h6v5h-6zM{12 + i * 6} {56 + (i % 2) * 5}h6v5h-6z" fill="{col}"/>' for i in range(12))
    if kind == "skyline":
        return f'<path d="M12 66V48H20V40H28V52H34V30H42V24H45V30H50V50H57V38H67V54H73V44H84V66Z" fill="{NIGHT}"/><path d="M37 34v2M41 38v2M46 34v2M37 44v2M60 42v2M64 46v2M23 45v2M77 49v2" stroke="{GOLD}" stroke-width="2.200"/><circle cx="72" cy="24" r="5" fill="{PAPER}"/>'
    if kind == "hotel":
        return f'<path d="M19 18H77V28H19Z" fill="none" stroke="{NEON}" stroke-width="1.600"/><path d="M28 20.500v5M28 23h4.500M32.500 20.500v5M37 20.500h4.500v5h-4.500zM46 20.500h5M48.500 20.500v5M60 20.500h-4.500v5H60M55.500 23H59M64 20.500v5h4.500" fill="none" stroke="{col}" stroke-width="1.700"/>'
    return f'<path d="M22 27Q22 19 33 19H63Q74 19 74 27L64 28 62 24H34L32 28Z" fill="{col}"/><path d="M22 56h4m4 0h4m4 0h4m4 0h4m4 0h4m4 0h4m4 0h4" stroke="{col}" stroke-width="2"/>'


class Noir(Look):
    """What is a folder here? The matchbook found in the dead man's pocket. What is an app? Something shiny on a wet street. What is a line? Light through a blind."""

    id, name = "noir", "Film noir (matchbooks, blinds, wet asphalt)"
    home, late = "Rain Noir", "Rain Noir (Light)"
    title_size, disc, knob = 1.45, 22, 24
    key = Key("badge", "sign", "ring", weight=1.2)  # the badge of a detective; notes with a broad pen
    hand = Hand("nib", 2.2, dot="bar", tip="solid", bars="short")
    letters = Letters("╒═╕│╛═╘│", "✕□-", "!●✓○×", "▸", "▪", "█≡", "\U000f0ba4")
    tabs, motion = "separator", "smooth"
    shape = {"line": "line", "wide": 1, "big": "4px", "small": "3px", "hot": "hot", "on_hot": "on_hot", "paper": "bg_alt", "bar": "bg_alt", "on": "neon", "on_on": "on_neon"}
    cuts = (Cut((30, 24, 30, 24), (16, 14, 16, 14)), Cut((12, 34, 16, 34), (0, 0, 0, 0)))
    parts = dress("3px", "4px", "1px solid $line", button="background: linear-gradient(180deg, $surface, $well); color: $fg; border: 1px solid $line; border-radius: 3px; box-shadow: none;", header="+ background: linear-gradient(180deg, $bg_alt, $deep);",
                  row_on="background: linear-gradient(90deg, $hot, $hot 70%, $hotwarm); color: $on_hot; font-weight: 700; border-radius: 2px; box-shadow: 0 0 14px alpha($hot, 0.35);", main="background: $hot; color: $on_hot; font-weight: 700; border: none; box-shadow: 0 0 16px alpha($hot, 0.45);",
                  menu="background: $bg_alt; color: $fg; border: 1px solid $line; border-top: 3px solid $hot; border-radius: 4px; box-shadow: 0 14px 34px alpha($night, 0.75); padding: 8px;", item_hover="background: $hot; color: $on_hot; font-weight: 700; border-radius: 2px;",
                  tab_on="background: $surface; color: $fg; font-weight: 700; box-shadow: inset 0 -2px 0 $neon, inset 0 -10px 12px -10px $neon; border-radius: 3px 3px 0 0;", switch_on="background: $neon;", knob="background: $paper; box-shadow: 0 1px 3px alpha($night, 0.7); outline: none;",
                  thing_on="background: alpha($hot, 0.16); color: $fg; box-shadow: inset 0 0 0 1px $hot, 0 0 18px alpha($hot, 0.25); border-radius: 4px;", fill="background: linear-gradient(90deg, $neon, $hot); border-radius: 99px;", tip="background: $paper; color: $soot; border: none; border-radius: 1px; box-shadow: 0 3px 8px alpha($night, 0.6); font-weight: 700;",
                  mark_on="background: $neon; color: $on_neon; border: 1px solid $neon; box-shadow: none;", bar="background: $bg_alt; color: $fg; border: none; border-bottom: 2px solid $hot; border-radius: 0; box-shadow: 0 2px 14px alpha($hot, 0.35);")
    more4 = f"""{arrow("$bg_alt", "1px solid $line")}
.sidebar-pane .title {{ color: $hotlit; }}
gridview {{ background: linear-gradient(105deg, alpha($hot, 0) 30%, alpha($hot, 0.08) 50%, alpha($hot, 0) 72%), repeating-linear-gradient(180deg, alpha($hot, 0.045), alpha($hot, 0.045) 9px, alpha($hot, 0) 9px, alpha($hot, 0) 22px), $bg; }}
{controls(24)}"""

    def tones(self, t: Tones, c: dict[str, str], dark: bool) -> None:
        hot, ink, neon = c["accent"], "#120d08", c["red"]
        t.update(hot=hot, on_hot=C.best_fg(hot, "#ffffff", ink), hotlit=C.ensure_contrast(hot, c["bg_alt"], 4.6), hotwarm=C.mix(hot, "#ffe0a0" if C.best_fg(hot, "#ffffff", ink) == ink else "#5a3400", 0.22), neon=neon, on_neon=C.best_fg(neon, "#ffffff", ink), neonlit=C.ensure_contrast(neon, c["bg"], 4.6),
                 coldlit=C.ensure_contrast(c["cyan"], c["bg"], 4.6), line=C.mix(c["border"], c["fg"], 0.12), paper="#e9e4d6", soot="#14100a", chrome="#a9b3c4", deep=C.mix(c["bg_alt"], "#000000", 0.35 if dark else 0.05), slat=C.mix(c["bg_alt"], "#000000", 0.45) if dark else "#8b8f94", light=C.mix(hot, "#ffe9b0", 0.35), steel=c["muted"],
                 well=C.mix(c["bg_alt"], "#000000", 0.35) if dark else "#ffffff", frame="#07090d" if dark else "#2b3038")

    # ------------------------------------------------------------- pictures
    def window(self, t: Tones) -> Nine:
        """A car door at night: black lacquer, one line of chrome, and the street lamp on its corner."""
        n, e = 112, 8
        surf, k = art.sheet(n, n)
        k.box(0, 0, n, n, 6).fill(t["frame"])
        k.shade(cairo.LinearGradient(0, 0, 0, n), [(0, t["steel"], 0.95), (0.35, t["steel"], 0.45), (1, t["steel"], 0.75)])
        k.box(1.2, 1.2, n - 2.4, n - 2.4, 5)
        k.c.set_line_width(1)
        k.c.stroke()
        for x, y, r, col, a in ((0, 0, 50, t["hot"], 1), (n, n, 42, t["neon"], 0.9)):
            k.box(0, 0, n, n, 6)
            with k.inside():
                k.shade(cairo.RadialGradient(x, y, 0, x, y, r), [(0, C.mix(col, "#ffffff", 0.35), a), (0.35, col, a * 0.75), (1, col, 0)])
                k.box(2.8, 2.8, n - 5.6, n - 5.6, 4)
                k.c.set_line_width(2.2)
                k.c.stroke()
        k.box(e - 1.2, e - 1.2, n - 2 * e + 2.4, n - 2 * e + 2.4, 3.2).fill(t["line"])
        art.hole(k, e, e, n - 2 * e, n - 2 * e)
        return Nine(art.png(surf), (104, 104, 104, 104), (52, 52, 52, 52))

    inset = (8, 8, 8, 8)

    def strip(self, t: Tones) -> Strip:
        """A venetian blind, half open, and the light behind it. One slat has been bent by two fingers."""
        w, h, gap = 320, 24, 6
        surf, k = art.sheet(w, h)
        k.box(0, 0, w, h).fill(t["bg"])
        k.shade(cairo.LinearGradient(0, 0, 0, h), [(0, t["light"], 1), (0.55, t["hot"], 0.72), (1, t["hot"], 0)])
        k.box(0, 0, w, h)
        k.c.fill()
        for i in range(3):
            y = 1.2 + i * gap
            if i == 1:  # somebody is looking out
                k.svg(f"M0 {y}L132 {y}Q146 {y + .4} 152 {y - 2.6}Q160 {y - 5.4} 168 {y - 2.6}Q174 {y + .4} 188 {y}L{w} {y}L{w} {y + 3.6}L188 {y + 3.6}Q174 {y + 3.8} 168 {y + .6}Q160 {y - 2} 152 {y + .6}Q146 {y + 3.8} 132 {y + 3.6}L0 {y + 3.6}Z").fill(t["slat"])
            elif i == 2:
                k.svg(f"M0 {y}L132 {y}Q146 {y} 152 {y + 2.4}Q160 {y + 4.6} 168 {y + 2.4}Q174 {y} 188 {y}L{w} {y}L{w} {y + 3.6}L188 {y + 3.6}Q174 {y + 3.4} 168 {y + 5.6}Q160 {y + 7.4} 152 {y + 5.6}Q146 {y + 3.4} 132 {y + 3.6}L0 {y + 3.6}Z").fill(t["slat"])
            else:
                k.box(0, y, w, 3.6).fill(t["slat"])
        for x in (155.6, 164.4):  # two eyes
            k.oval(x, 9.7, 2.5, 1.5).fill("#ffffff")
            k.dot(x + 0.4, 9.8, 1.2).fill("#0b0d12")
        for x in (60, 260):  # the cords
            k.line(x, 0, x, h - 5).stroke(t["slat"], 0.9)
            k.svg(f"M{x - 1.6} {h - 5}L{x + 1.6} {h - 5}L{x + 2.3} {h - 1.2}L{x - 2.3} {h - 1.2}Z").fill(t["slat"])
        k.box(0, 0, w, 1.4).fill(t["slat"])
        return Strip(art.png(surf), w, h)

    def control(self, t: Tones, name: str, over: bool = False) -> bytes:
        """A neon ring, a street lamp, and the ring a cigarette leaves in the air."""
        n = self.knob
        surf, k = art.sheet(n, n)
        k.round()
        c = n / 2
        if name == "close":
            col = t["neon"]
            k.dot(c, c, 10).fill(t["frame"])
            k.glow(c, c, 11.8 if over else 10.5, col, 0.85 if over else 0.5)
            k.dot(c, c, 7).stroke(col, 2.4)
            k.dot(c, c, 7).stroke(C.mix(col, "#ffffff", 0.7), 0.9)
            q = 3.1
            k.line(c - q, c - q, c + q, c + q).line(c - q, c + q, c + q, c - q).stroke(C.mix(col, "#ffffff", 0.75 if over else 0.25), 1.9 if over else 1.4)
        elif name == "max":
            col = t["hot"]
            k.dot(c, c, 10).fill(t["frame"])
            k.poly((c, 4.8), (c + 8.2 if over else c + 6.4, 20.4), (c - 8.2 if over else c - 6.4, 20.4)).fill(col, 0.85 if over else 0.45)
            k.glow(c, 5.8, 6, C.mix(col, "#ffffff", 0.4), 0.9)
            k.svg(f"M{c - 4.6} 6.6Q{c} .8 {c + 4.6} 6.6Z").fill(C.mix(col, "#ffffff", 0.2))
            k.oval(c, 7, 2.5, 1.5).fill("#fff6dc")
            k.dot(c, c, 9.4).stroke(C.mix(col, t["frame"], 0.35), 1.1)
            if over:
                k.box(c - 2.7, 13.4, 5.4, 5.4).stroke("#1a1208", 1.6)
        else:
            col = t["chrome"]
            k.dot(c, c, 10).fill(t["frame"])
            for i, (r, a) in enumerate(((7.4, 0.45), (6.4, 0.95))):
                k.oval(c + (0.8 if over else 0), c - 0.6 + i, r + (1.2 if over else 0), (r * 0.62) + (0.8 if over else 0), -0.12).stroke(col, 2.1 - i * 0.5, a)
            if over:
                k.line(c - 3, c, c + 3, c).stroke("#ffffff", 1.8)
            else:
                k.svg(f"M{c + 4} {c + 5.6}Q{c + 1} {c + 8.4} {c + 5} {c + 9.6}").stroke(col, 1, 0.55)
        return art.png(surf)

    def plate(self, t: Tones, fill: str, bar: bool) -> str:
        hot, neon, line, frame = t["hot"], t["neon"], t["line"], t["frame"]
        if bar:  # the shelf under a bottle light
            glow = "".join(f'<path d="M0 {N - 7 - i * 3}H{N}V{N - 2}H0Z" fill="{hot}" opacity=".07"/>' for i in range(3))
            return f'<path d="M0 0H{N}V{N}H0Z" fill="{fill}"/>{glow}<path d="M0 {N - 2.5}H{N}V{N}H0Z" fill="{hot}"/><path d="M0 {N - 2.5}H34V{N}H0ZM{N - 34} {N - 2.5}H{N}V{N}H{N - 34}Z" fill="{neon}"/><path d="M0 0H{N}V1H0Z" fill="{line}"/>'
        slats = "".join(f'<path d="M1 {5 + i * 7}H{N - 1}V{7.6 + i * 7}H1Z" fill="{hot}" opacity="{.34 - i * .1:.2f}"/>' for i in range(3))
        low = "".join(f'<path d="M1 {N - 7.6 - i * 7}H{N - 1}V{N - 5 - i * 7}H1Z" fill="{hot}" opacity="{.26 - i * .08:.2f}"/>' for i in range(3))
        return (f'<rect width="{N}" height="{N}" rx="4" fill="{frame}"/><rect x="1" y="1" width="{N - 2}" height="{N - 2}" rx="3" fill="{fill}"/>{slats}{low}<rect x=".5" y=".5" width="{N - 1}" height="{N - 1}" rx="3.500" fill="none" stroke="{line}"/>'
                f'<path d="M0 20V4Q0 0 4 0H20" fill="none" stroke="{hot}" stroke-width="3"/><path d="M{N} {N - 20}V{N - 4}Q{N} {N} {N - 4} {N}H{N - 20}" fill="none" stroke="{neon}" stroke-width="3"/>')

    # ------------------------------------------------------------- GTK 3, Xfwm4
    def gtk3(self, p, t: Tones) -> None:
        p["header"] += f" border-bottom: 2px solid {t['hot']};"

    def faces(self, t: Tones, disc: Callable[..., str]) -> tuple[dict[str, str], str]:
        return {"": disc(t["chrome"], t["frame"]), ".close": disc(t["neon"], t["frame"]), ".maximize": disc(t["hot"], t["frame"]), ":hover": disc(t["paper"], t["frame"])}, "#0b0d12"

    def frame3(self, t: Tones) -> tuple[str, int]:
        return f"0 0 0 1px {t['line']}, 0 0 0 5px {t['frame']}, 0 0 0 6px {t['hot']}, 0 14px 34px 4px alpha(#000000, 0.6)", 3

    def xfwm(self, b, name: str, over: bool, down: bool) -> None:
        if name in self.known:
            b.disc("frame", b.r + 1)
            b.disc({"close": "neon", "hide": "chrome"}.get(name, "hot"))
            b.sign("#0b0d12", 2.2 if over or down else 1.6)
        else:
            b.sign("fg", 1.6)

    # ---------------------------------------------------------------- icons
    def folder(self, what: str) -> str:
        if what in FILES:
            return self._print(what)
        if what.startswith("trash"):
            return self._ashtray(what.endswith("full"))
        cover, ink, kind = BARS[what]
        heads = "".join(f'<path d="M{15.2 + i * 7.4:.1f} 6h4.200V20h-4.200z" fill="{WOOD}"/><ellipse cx="{17.3 + i * 7.4:.1f}" cy="3.500" rx="3" ry="4.200" fill="{NEON if (i * 5 + len(what)) % 9 else NIGHT}"/>' for i in range(9))
        place, k = {"hat": (2, .5), "keys": (-17, .62), "glass": (0, .62), "hotel": (-6, .72), "skyline": (0, 0), "phone": (-11, .72), "film": (-14, .82)}.get(kind, (-13, .84))
        mark = f'<g transform="translate(0 0)">{moved(sign(what, ink, 5), 0, place, k)}</g>' if k else ""
        if kind == "skyline":
            mark = moved(sign(what, ink, 6), -8, -19, .56)
        return (f'<path d="M12 12Q12 8 14 8H82Q84 8 84 12V70H12Z" fill="{C.mix(cover, "#000000", .45)}"/>{heads}<path d="M12 14H84V68H12Z" fill="{cover}"/>{_ornament(kind, ink)}{mark}'
                f'<path d="M10 66H86V77Q86 79 84 79H12Q10 79 10 77Z" fill="{C.mix(cover, "#000000", .28)}"/><path d="M13 69.500H83V75.500H13Z" fill="#3a2a26"/><path d="M15 71h3m2 2h3m3-2h3m1 2.500h3m3-2.500h3m2 2h3m3-2h3m1 2.500h3m3-2.500h3m2 2h3m3-2h3" stroke="#6d5248" stroke-width="1"/>'
                f'<path d="M46 66.500h4v2h-4z" fill="{SMOKE}"/><path d="M12 14H84" stroke="{C.mix(cover, "#ffffff", .35)}" stroke-width="1.400"/><path d="M12 14V68M84 14V68M10 66V77Q10 79 12 79H84Q86 79 86 77V66" fill="none" stroke="{SMOKE}" stroke-width="1" opacity=".75"/>')

    @staticmethod
    def _print(what: str) -> str:
        """Evidence: a photograph, still wet, on the line."""
        peg = f'<path d="M-2 5Q48 11 98 4" stroke="{SMOKE}" stroke-width="1.600" fill="none"/><path d="M44.500 -3h7v14h-7z" fill="{WOOD}"/><path d="M44.500 5.500h7" stroke="{SMOKE}" stroke-width="1.600"/>'
        out = f'<g transform="rotate(-2 48 8)"><path d="M18 8H78V79H18Z" fill="{PAPER}" stroke="{NIGHT}" stroke-width="1.300"/>'
        if what == "text":
            return out + f'<path d="M25 17h26" stroke="{NIGHT}" stroke-width="4"/><path d="M25 27h46M25 35h46M25 43h40M25 51h46M25 59h30" stroke="{SMOKE}" stroke-width="3"/><path d="M58 66q6-7 9 0t8-3" stroke="{WINE}" stroke-width="2" fill="none"/></g>{peg}'
        dark = f'<path d="M23 14H73V65H23Z" fill="{NIGHT}"/>'
        if what == "image":  # him, under the lamp
            return out + dark + f'<path d="M58 14L73 60V65H36L54 14Z" fill="{AMBER}" opacity=".55"/><path d="M34 65C34 50 38 45 42 43L41 38H54L53 43C58 45 62 50 62 65Z" fill="#05070a"/><path d="M34 34Q48 39.500 62 34 60 38 48 38.500 36 38 34 34ZM39.500 34C39.500 25 43 23 46 25 49 26 50 25 52 24.500 56 24 57 28 57 34Q48 37 39.500 34Z" fill="#05070a"/><path d="M53 46h9" stroke="{PAPER}" stroke-width="1.600"/><circle cx="62.500" cy="46" r="1.600" fill="{NEON}"/></g>{peg}'
        mark = sign("music", AMBER, 5) if what == "audio" else f'<path d="{ON_PAPER[what]}" fill="{AMBER if what == "video" else "none"}" stroke="{AMBER}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>'
        return out + dark + f'<g transform="translate(0 {1 if what == "archive" else -14})">{mark}</g></g>{peg}'

    @staticmethod
    def _ashtray(full: bool) -> str:
        smoke = f'<path d="M58 28C52 18 66 14 59 4 56 -1 60 -4 62 -6" fill="none" stroke="{SMOKE}" stroke-width="2.600" stroke-linecap="round" opacity=".8"/>' if full else ""
        ends = "".join(f'<g transform="translate({x} {y}) rotate({a})"><path d="M-3.300 0h6.600v13h-6.600z" fill="{WOOD}"/><path d="M-3.300 -12h6.600v12h-6.600z" fill="{PAPER}"/><path d="M-3.300 -14h6.600v3h-6.600z" fill="#5c5f66"/></g>' for x, y, a in ((30, 34, 28), (44, 30, -14), (66, 36, -42), (55, 36, 12))) if full else ""
        lit = f'<circle cx="58" cy="28" r="3" fill="{NEON}"/>' if full else ""
        glass = C.mix(TEAL, NIGHT, .45)
        return (f'{smoke}<ellipse cx="48" cy="44" rx="42" ry="13" fill="{C.mix(glass, "#ffffff", .25)}"/><ellipse cx="48" cy="45" rx="34" ry="9" fill="{NIGHT}"/>{ends}{lit}<path d="M6 44C8 62 18 78 30 79H66C78 78 88 62 90 44 86 53 68 57 48 57S10 53 6 44Z" fill="{glass}"/>'
                f'<path d="M14 54l8 16M26 57l5 20M40 58l2 20M56 58l-2 20M70 57l-5 20M82 54l-8 16" stroke="{C.mix(glass, "#ffffff", .45)}" stroke-width="2.200"/><path d="M6 44C10 53 28 57 48 57S86 53 90 44" fill="none" stroke="{C.mix(glass, "#ffffff", .6)}" stroke-width="1.800"/>')

    def app(self, cr: cairo.Context, s: cairo.ImageSurface, t: Callable[[str], str], seed: int) -> None:
        """The street after rain: whatever stands there is there twice."""
        roll = dice(seed)
        k = Ink(cr, type("T", (), {"of": staticmethod(t)})())  # type: ignore[arg-type]
        shine = (AMBER, NEON, AMBER, TEAL, AMBER)[seed % 5]
        x0, y0, n, r, line = 12, 12, S - 24, 26, 121
        rounded(cr, x0, y0 + 3, n, n, r)
        use(cr, "#000000", 0.4)
        cr.fill()
        rounded(cr, x0, y0, n, n, r)
        with k.inside():
            k.shade(cairo.LinearGradient(0, y0, 0, y0 + n), [(0, "#1c2331"), (0.62, NIGHT), (1, "#0a0d13")])
            cr.paint()
            cone = (0.30 + 0.4 * roll()) * n + x0  # the lamp is outside the picture
            k.poly((cone - 7, y0), (cone + 7, y0), (cone + 66, line + 6), (cone - 66, line + 6))
            k.shade(cairo.LinearGradient(0, y0, 0, line), [(0, shine, 0.75), (1, shine, 0.16)])
            cr.fill()
            k.shade(cairo.LinearGradient(0, line, 0, y0 + n), [(0, shine, 0.42), (0.5, shine, 0.13), (1, shine, 0.04)])
            cr.rectangle(x0, line, n, n)
            cr.fill()
        flat, fx, fy = fit(s, 84, 96, 74)
        size = flat.get_width()
        rounded(cr, x0, y0, n, n, r)
        with k.inside():
            cr.rectangle(0, line, S, S)
            with k.inside():  # the other one, in the water
                img, g = surface(size, size)
                g.translate(0, size)
                g.scale(1, -1)
                put(g, flat, 0, 0)
                foot = fy + size
                top = max(line, foot) + 1
                for row in range(0, S - int(top)):
                    off = math.sin(row * 0.55 + seed) * (0.8 + row * 0.055)
                    cr.save()
                    cr.rectangle(0, top + row, S, 1.02)
                    cr.clip()
                    cr.set_source_surface(img, fx + off, top)
                    cr.paint_with_alpha(max(0.0, 0.62 - row * 0.0085))
                    cr.restore()
            k.round()
            for _ in range(17):  # it has not stopped
                x, y, far = x0 + roll() * n, y0 + roll() * 100, 9 + roll() * 15
                k.line(x, y, x - far * 0.2, y + far).stroke(PAPER, 1.3, 0.16 + 0.2 * roll())
            for _ in range(5):
                x, y, q = x0 + 12 + roll() * (n - 24), line + 14 + roll() * 38, 4 + roll() * 7
                k.oval(x, y, q, q * 0.32).stroke(PAPER, 1.1, 0.32)
        spread(cr, flat, fx, fy + 3, 3, "#000000", 14)
        spread(cr, flat, fx, fy, 1.9, "#e9e4d6", 16)
        put(cr, flat, fx, fy)
        rounded(cr, x0 + 1, y0 + 1, n - 2, n - 2, r - 1)
        k.shade(cairo.LinearGradient(0, y0, 0, y0 + n), [(0, SMOKE, 0.95), (0.5, SMOKE, 0.45), (1, SMOKE, 0.75)])
        cr.set_line_width(2.4)
        cr.stroke()

    # ---------------------------------------------------------------- words
    def prompt(self, nerd: bool) -> Prompt:
        return Prompt([Bit("▌", "neonlit", bold=True), Bit("{dir}", "hotlit", bold=True)], [Bit(" / ", "muted"), Bit("{branch}", "coldlit")],
                      [Bit("▌", "neonlit", bold=True), Bit("❯", "hotlit", bold=True)], [Bit("▌", "red", bold=True), Bit("❯", "red", bold=True)], [Bit("case closed, badly ({code})", "red")])

    def bar(self, c: dict[str, str], t: Tones, dark: bool, on: Callable[[str], str]) -> Bar:
        back = c["bg_alt"]
        dim = C.ensure_contrast(c["muted"], back, 4.5)
        return Bar(back, dim, "slant", [Cell(" {session} ", t["on_hot"], t["hot"], True), Cell("", t["frame"], t["frame"]), Cell("", t["hot"], t["hot"]), Cell("", t["frame"], t["frame"])],
                   [Cell("case no. {day} ", dim), Cell("", t["neon"], t["neon"]), Cell(" {dir} ", c["fg"], c["surface"]), Cell(" {clock} ", "#14100a", t["paper"], True)],
                   [Cell(" {n} {name} ", dim)], [Cell(" take {n}: {name} ", t["on_neon"], t["neon"], True)], Cell(" TALK ", "#14100a", t["paper"], True))

    ask, rofi_size = "who wants to know?", 26
    rofi_field = "border: 0 0 2px 0; border-color: $hot; background-color: $well;"
    rofi_on = "border: 0 0 0 4px; border-color: $neon;"

    def rofi_title(self) -> str:
        return "THE USUAL SUSPECTS"

    def lock(self, k: Lock) -> list[str]:
        t = k.t
        slats = [k.shape(600, 9, 0, y, k.rgb(t["hot"], 0.10 + i * 0.03), k.rgb(t["hot"], 0), 0, thick=0) for i, y in enumerate((-96, -72, -48, 130, 154, 178))]
        return [*locked(k, t["neon"], t["hot"], k.c["bg_alt"], 4, "it was raining. it is always raining", 1), *slats]
