"""Arcane: two cities in one window. Brass, facets and right angles from the one above; chalk scribbles from the one below."""

from __future__ import annotations

import math
from typing import Callable

import cairo

from ....core import color as C
from ....core.scenes.ink import dice
from .. import art
from ..look import Bar, Bit, Cell, Cut, Hand, Key, Letters, Lock, Look, Nine, Parts, Prompt, Strip, Tones
from ..shapes import N
from ..signs import FILES, ON_PAPER, SIGN, SOLID, notes
from ..stamp import S, is_tile, put, rounded, spread, surface, use
from ..widgets import controls

BRASS, SHINE, BRONZE, SHADE = "#d5b15d", "#f6e3a8", "#7a5a26", "#3d2c14"
GEM, GLOW, DEEP = "#23d9ed", "#d6fbff", "#0d5c70"
PINK, ACID, VIOLET, PLATE, VOID = "#ef4f91", "#79d878", "#c45df4", "#13222b", "#070a10"
# what glows inside each case, and what somebody scribbled on it
CASE = {"folder": (GEM, "crown"), "documents": (GEM, ""), "download": (ACID, "drip"), "music": (PINK, "zig"), "pictures": (VIOLET, "eyes"), "videos": (PINK, "teeth"),
        "projects": (GEM, "bang"), "public": (ACID, ""), "templates": (GEM, "zig"), "desktop": (VIOLET, ""), "home": (BRASS, "heart"), "remote": (GEM, "")}
CRYSTAL = "M48 37 60 47V61L48 72 36 61V47Z"


def _chalk(kind: str, col: str) -> str:
    """Whoever drew this was in a hurry."""
    d = {"crown": "M60 21 62 9 68 17 73 7 78 16 85 8 85 20M60 23 86 22", "zig": "M58 74 63 66 68 75 73 66 78 75 83 67 87 73", "eyes": "M61 12l8 8M69 11l-8 9M75 11l8 8M83 10l-8 9M62 26q10 5 20-1",
         "teeth": "M57 68q15 6 31-1M57 68l4 8 4-6 4 8 4-7 4 7 4-8 4 6 3-10", "bang": "M82 7 79 18M79 22l0 1M88 9 84 18M83 22l0 1M72 9q-6-2-8 4", "heart": "M74 22C62 14 65 6 70 8q3 1 4 5 2-5 5-5c6-1 6 7-5 14Z",
         "drip": "M62 72v9M68 72v14M75 72v7M82 72v11"}.get(kind, "")
    line = f'<path d="{d}" fill="none" stroke-linecap="round" stroke-linejoin="round"'
    return f'{line} stroke="{VOID}" stroke-width="5" opacity=".55"/>{line} stroke="{col}" stroke-width="2.600"/>' if d else ""


def _lit(d: str, solid: bool, col: str, wide: float = 4.4) -> str:
    """A sign cut into the plate, with a crystal behind it."""
    white = C.mix(col, "#ffffff", 0.72)
    if solid:
        return "".join(f'<path d="{d}" fill="{c}" fill-opacity="{a}" stroke="{c}" stroke-opacity="{a}" stroke-width="{w}" stroke-linejoin="round"/>' for c, a, w in ((col, .22, 13), (col, .4, 7), (col, 1, 2.4), (white, 1, 0)))
    return "".join(f'<path d="{d}" fill="none" stroke="{c}" stroke-opacity="{a}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'
                   for c, a, w in ((col, .2, wide + 9), (col, .38, wide + 4), (col, 1, wide), (white, 1, wide * .42)))


def _gem(x: float, y: float, r: float, col: str) -> str:
    """Six sides, and each catches the light in its own way."""
    pts = [(x + math.sin(i / 6 * math.tau) * r, y - math.cos(i / 6 * math.tau) * r) for i in range(6)]
    tones = (0.62, 0.05, -0.3, -0.45, -0.15, 0.4)
    return "".join(f'<path d="M{x} {y}L{pts[i][0]:.1f} {pts[i][1]:.1f}L{pts[(i + 1) % 6][0]:.1f} {pts[(i + 1) % 6][1]:.1f}Z" fill="{C.mix(col, "#ffffff" if q > 0 else "#000000", abs(q))}"/>' for i, q in enumerate(tones)) + \
        '<path d="M' + "L".join(f"{a:.1f} {b:.1f}" for a, b in pts) + f'Z" fill="none" stroke="{SHADE}" stroke-width="1.200"/>'


class Arcane(Look):
    """Cases of brass with a crystal inside, medallions for apps, and pink chalk on both."""

    id, name = "arcane", "Arcane (brass and crystal)"
    home, late = "Arcane Rift", "Arcane Rift (Light)"
    tabs, motion = "slant", "smooth"
    title_size, disc, knob = 1.3, 24, 24
    key = Key("octagon", trim="ring", weight=1.3)  # a brass bezel; cut lines and rhombs
    hand = Hand(w=1.45, round=False, lens="diamond", bars="short", tip="double", dot="diamond")
    letters = Letters("◆═◆║◆═◆║", "✕◇═", "!⬢✓⬡×", "◈", "◇", "█║", "\U000f02d8")
    keep = frozenset((BRASS, SHINE, BRONZE, SHADE, "#eadfc3", "#7c6a4c"))
    shape = {"line": "brass", "wide": 2, "big": "3px", "small": "3px", "hot": "gem", "on_hot": "on_gem", "paper": "bg_alt", "bar": "bg_alt", "on": "brass", "on_on": "on_brass", "pill": "99px"}
    cuts = (Cut((36, 36, 36, 36), (18, 18, 18, 18)), Cut((15, 30, 15, 30), (0, 0, 0, 0)))
    parts: Parts = {
        "header": "background: $bg_alt; color: $fg; border: none; box-shadow: none;",
        "side": "background: linear-gradient($bg_alt 55%, $under); color: $fg; border-right: 1px solid $brass;",
        "side_header": "background: none; border-color: transparent; color: $brasslit;",
        "row_hover": "background: alpha($gem, 0.12); border-radius: 3px;",
        "row_on": "background: linear-gradient(90deg, $gem_hi, $gem 60%); color: $on_gem; font-weight: 700; border-radius: 3px; box-shadow: inset 4px 0 0 $brass, inset 0 0 0 1px $brass;",
        "button": "background: linear-gradient($plate_hi, $plate); color: $fg; border: 1px solid $brass; border-radius: 3px; box-shadow: inset 0 0 0 2px $plate, inset 0 0 0 3px alpha($brass, 0.35);",
        "button_hover": "background: linear-gradient($plate_hi, $plate_hi); color: $gemlit; border-color: $gem; box-shadow: 0 0 12px alpha($gem, 0.45), inset 0 0 0 2px $plate, inset 0 0 0 3px alpha($gem, 0.5);",
        "button_down": "background: $gem; color: $on_gem;",
        "main": "background: linear-gradient($brass_hi, $brass 50%, $brass_lo); color: $on_brass; font-weight: 700; border: 1px solid $brass_lo; box-shadow: inset 0 0 0 2px $brass, inset 0 0 0 3px alpha($on_brass, 0.35);",
        "danger": "background: $red; color: $red_fg; border-color: $red; box-shadow: none;",
        "entry": "background: $well; color: $fg; border: 1px solid alpha($brass, 0.7); border-radius: 3px; box-shadow: none; outline: none;",
        "entry_focus": "border-color: $gem; box-shadow: 0 0 10px alpha($gem, 0.45);",
        "menu": "background: $bg_alt; color: $fg; border: 2px solid $brass; border-radius: 4px; box-shadow: inset 0 0 0 3px $bg_alt, inset 0 0 0 4px alpha($brass, 0.4), 0 10px 24px alpha($night, 0.65); padding: 10px;",
        "item": "border-radius: 2px;",
        "item_hover": "background: linear-gradient(90deg, $gem_hi, $gem 60%); color: $on_gem; font-weight: 700; border-radius: 2px;",
        "rule": "background: linear-gradient(90deg, alpha($brass, 0), $brass 40%, $brass 60%, alpha($brass, 0)); min-height: 1px;",
        "card": "background: $plate; color: $fg; border: 1px solid $brass; border-radius: 3px; box-shadow: inset 0 0 0 3px $plate, inset 0 0 0 4px alpha($brass, 0.3);",
        "tab_on": "background: linear-gradient($plate_hi, $plate); color: $fg; font-weight: 700; box-shadow: inset 0 2px 0 $brass; border-radius: 3px 3px 0 0;",
        "thing_hover": "background: alpha($gem, 0.1); border-radius: 4px;",
        "thing_on": "background: $pick; color: $fg; box-shadow: inset 0 0 0 1px $gem, 0 0 14px alpha($gem, 0.35); border-radius: 4px;",
        "mark": "background: $well; border: 1px solid $brass; box-shadow: none;",
        "mark_on": "background: $gem; color: $on_gem; border: 1px solid $brass; box-shadow: 0 0 10px alpha($gem, 0.6);",
        "switch": "background: $well; border: 1px solid $brass; box-shadow: none;",
        "switch_on": "background: linear-gradient(90deg, $shimmer, $gem);",
        "knob": "background: linear-gradient($brass_hi, $brass_lo); box-shadow: 0 0 0 1px $brass_lo; outline: none;",
        "trough": "background: $well; box-shadow: inset 0 0 0 1px alpha($brass, 0.6); border-radius: 2px;",
        "fill": "background: linear-gradient(90deg, $shimmer, $gem); border-radius: 2px;",
        "tip": "background: $brass; color: $on_brass; border: none; border-radius: 2px; box-shadow: none; font-weight: 700;",
        "toast": "background: $bg_alt; color: $fg; border: 2px solid $brass; border-radius: 4px; box-shadow: inset 0 0 0 3px $bg_alt, inset 0 0 0 4px alpha($brass, 0.4);",
        "control": "border: none; border-radius: 0; box-shadow: none; background: none; color: transparent;",
        "bar": "background: $bg_alt; color: $fg; border: 2px solid $brass; border-radius: 3px; box-shadow: none;",
    }
    more4 = f"""popover > arrow {{ background: $bg_alt; border: 2px solid $brass; }}
headerbar button.image-button, headerbar menubutton > button {{ min-width: 26px; min-height: 26px; padding: 2px; }}
.sidebar-pane .title {{ color: $brasslit; }}
gridview {{ background: radial-gradient(ellipse at 50% 108%, alpha($shimmer, 0.17), alpha($shimmer, 0) 55%), radial-gradient(ellipse at 50% -12%, alpha($brass, 0.15), alpha($brass, 0) 50%), $bg; }}
{controls(24)}
gridview > child picture {{ transition: filter 220ms; }}
gridview > child:hover picture {{ filter: drop-shadow(0 0 10px alpha($gem, 0.75)); }}"""

    def tones(self, t: Tones, c: dict[str, str], dark: bool) -> None:
        gem = c["accent"]
        h, light, much = C.to_hls(c["yellow"])  # as light as the yellow of the palette, but always metal
        brass = C.from_hls(max(0.095, min(0.122, h)), max(0.56, min(0.64, light)) if dark else 0.47, min(0.62, much))
        ink = "#0b0f14"
        t.update(gem=gem, on_gem=C.best_fg(gem, "#ffffff", ink), gem_hi=C.mix(gem, "#ffffff", 0.45) if C.best_fg(gem, "#ffffff", ink) != "#ffffff" else C.mix(gem, "#000000", 0.22), gemlit=C.ensure_contrast(gem, c["surface"], 4.5),
                 brass=brass, on_brass=C.best_fg(brass, "#ffffff", ink), brass_hi=C.mix(brass, "#ffffff", 0.42) if C.best_fg(brass, "#ffffff", ink) != "#ffffff" else C.mix(brass, "#000000", 0.12),
                 brass_lo=C.mix(brass, "#000000", 0.4) if C.best_fg(brass, "#ffffff", ink) == "#ffffff" else C.mix(brass, "#000000", 0.05), brasslit=C.ensure_contrast(brass, c["bg_alt"], 4.6),
                 rim_hi=C.mix(brass, "#ffffff", 0.55), rim_lo=C.mix(brass, "#000000", 0.55), shimmer=c["accent2"], plate=c["surface"], plate_hi=C.mix(c["surface"], brass, 0.14),
                 under=C.mix(c["bg_alt"], c["accent2"], 0.2), well=C.mix(c["surface"], "#000000", 0.35) if dark else "#ffffff")

    # ------------------------------------------------------------- pictures
    @staticmethod
    def _facets(k, x: float, y: float, r: float, col: str, line: str) -> None:
        pts = [(x + math.sin(i / 6 * math.tau) * r, y - math.cos(i / 6 * math.tau) * r) for i in range(6)]
        for i, q in enumerate((0.62, 0.05, -0.3, -0.45, -0.15, 0.4)):
            k.poly((x, y), pts[i], pts[(i + 1) % 6]).fill(C.mix(col, "#ffffff" if q > 0 else "#000000", abs(q)))
        k.poly(*pts).stroke(line, 0.9)

    def window(self, t: Tones) -> Nine:
        """A brass rail, and in every corner a crystal that holds it."""
        n, e = 132, 9
        surf, k = art.sheet(n, n)
        hi, mid, lo = t["rim_hi"], t["brass"], t["rim_lo"]
        k.poly((10, 0), (n - 10, 0), (n, 10), (n, n - 10), (n - 10, n), (10, n), (0, n - 10), (0, 10)).fill(lo)
        k.poly((10.4, 1), (n - 10.4, 1), (n - 1, 10.4), (n - 1, n - 10.4), (n - 10.4, n - 1), (10.4, n - 1), (1, n - 10.4), (1, 10.4))
        k.shade(cairo.LinearGradient(0, 0, 0, n), [(0, hi), (0.07, mid), (0.5, C.mix(mid, lo, 0.25)), (0.93, mid), (1, lo)])
        k.c.fill()
        for i, col, a in ((3.4, lo, 0.75), (4.4, hi, 0.6), (e - 0.9, lo, 0.9)):
            k.box(i, i, n - 2 * i, n - 2 * i).stroke(col, 0.9, a)
        art.hole(k, e, e, n - 2 * e, n - 2 * e)
        for turn in range(4):
            with k.at(n / 2, n / 2, turn=turn * math.pi / 2):
                with k.at(-n / 2, -n / 2):
                    k.poly((0, 4.5), (4.5, 0), (24, 0), (21, 2.6), (21, e), (e, e), (e, 21), (2.6, 21), (0, 24)).fill(mid)
                    for q, wide, a in ((21, 1.0, 1.0), (17, 0.8, 0.7), (13.5, 0.8, 0.45)):
                        k.line(q, 1, q, e - 1).line(1, q, e - 1, q).stroke(lo, wide, a)
                    self._facets(k, 5.4, 5.4, 4.6, t["gem"] if turn % 2 == 0 else t["shimmer"], lo)
        return Nine(art.png(surf), (56, 56, 56, 56), (28, 28, 28, 28))

    inset = (9, 9, 9, 9)

    def strip(self, t: Tones) -> Strip:
        """A rail of brass with crystals, and what leaks through from below."""
        w, h = 196, 15
        surf, k = art.sheet(w, h)
        k.box(0, 0, w, h).fill(t["bg_alt"])
        k.shade(cairo.LinearGradient(0, 4, 0, 10), [(0, t["rim_hi"]), (0.4, t["brass"]), (1, t["rim_lo"])])
        k.box(0, 5, w, 1.4)
        k.box(0, 8.6, w, 1.4)
        k.c.fill()
        for i in range(-1, 3):
            x = i * w / 2 + w / 4
            for d in range(4):  # a sunburst of steps, as on a lift door
                k.box(x - 40 + d * 7, 5 - d * 0.0, 1.2, 5).box(x + 39 - d * 7, 5, 1.2, 5).fill(t["brass"], 0.9)
            k.poly((x - 15, 7.5), (x - 7, 2.5), (x + 7, 2.5), (x + 15, 7.5), (x + 7, 12.5), (x - 7, 12.5)).fill(t["rim_lo"])
            k.poly((x - 13.4, 7.5), (x - 6.4, 3.4), (x + 6.4, 3.4), (x + 13.4, 7.5), (x + 6.4, 11.6), (x - 6.4, 11.6)).fill(t["brass"])
            col = t["gem"] if i % 2 == 0 else t["shimmer"]
            k.glow(x, 7.5, 13, col, 0.6)
            self._facets(k, x, 7.5, 5.4, col, t["rim_lo"])
        return Strip(art.png(surf), w, h)

    def control(self, t: Tones, name: str, over: bool = False) -> bytes:
        n = self.knob
        surf, k = art.sheet(n, n)
        col = {"close": t["shimmer"], "max": t["gem"], "min": t["brass"]}[name]
        c = n / 2
        if over:
            k.glow(c, c, c, col, 1)
        pts = [(c + math.sin(i / 6 * math.tau) * 10, c - math.cos(i / 6 * math.tau) * 10) for i in range(6)]
        k.poly(*pts).fill(t["rim_lo"])
        k.poly(*((c + (x - c) * 0.9, c + (y - c) * 0.9) for x, y in pts)).fill(t["brass"] if name != "min" else t["rim_hi"])
        self._facets(k, c, c, 7.2, C.mix(col, "#ffffff", 0.25) if over else col, t["rim_lo"])
        return art.png(surf)

    def plate(self, t: Tones, fill: str, bar: bool) -> str:
        hi, mid, lo = t["rim_hi"], t["brass"], t["rim_lo"]
        q = 8 if bar else 12

        def deck(i: float, z: float) -> str:
            a, b = i, N - i
            return f"M{a + z} {a}H{b - z}L{b} {a + z}V{b - z}L{b - z} {b}H{a + z}L{a} {b - z}V{a + z}Z"
        g = f'<defs><linearGradient id="b" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{hi}"/><stop offset=".3" stop-color="{mid}"/><stop offset="1" stop-color="{C.mix(mid, lo, .55)}"/></linearGradient></defs>'
        out = g + f'<path d="{deck(0, q)}" fill="{lo}"/><path d="{deck(.8, q - .4)}" fill="url(#b)"/><path d="{deck(3.4, q - 1.4)}" fill="{lo}"/><path d="{deck(4.2, q - 1.8)}" fill="{fill}"/>'
        if bar:
            ends = "".join(f'<path d="M{x} 5V{N - 5}" stroke="{mid}" stroke-width="1.200" stroke-opacity="{a}"/>' for x, a in ((10.5, .9), (14.5, .6), (18.5, .35), (N - 10.5, .9), (N - 14.5, .6), (N - 18.5, .35)))
            return out + ends
        out += f'<path d="{deck(8, q - 3)}" fill="none" stroke="{mid}" stroke-width="1" stroke-opacity=".5"/>'
        for x, y, col in ((9, 9, t["gem"]), (N - 9, 9, t["shimmer"]), (N - 9, N - 9, t["gem"]), (9, N - 9, t["shimmer"])):
            sx, sy = (1 if x < 60 else -1), (1 if y < 60 else -1)
            out += "".join(f'<path d="M{x + sx * d} {y - sy * 4}V{y + sy * 1}L{x + sx * 1} {y + sy * d}H{x - sx * 4}" fill="none" stroke="{mid}" stroke-width="1.300" stroke-opacity="{a}"/>' for d, a in ((22, .45), (17, .7), (12.5, 1)))
            out += _gem(x, y, 7, col)
        return out

    # ------------------------------------------------------------- GTK 3, Xfwm4
    def gtk3(self, p: Parts, t: Tones) -> None:
        p["header"] += f" border-bottom: 3px double {t['brass']};"

    def faces(self, t: Tones, disc: Callable[..., str]) -> tuple[dict[str, str], str]:
        def gem(col: str) -> str:
            return f"background-image: radial-gradient(circle closest-side at 42% 38%, {C.mix(col, '#ffffff', 0.7)} 0%, {col} 45%, {C.mix(col, '#000000', 0.4)} 72%, {t['brass']} 76%, {t['brass']} 96%, alpha({t['brass']}, 0) 104%);"
        return {"": gem(t["brass"]), ".close": gem(t["shimmer"]), ".maximize": gem(t["gem"]), ":hover": f"color: {t['bg_deep']};"}, f"alpha({t['bg_deep']}, 0)"

    def frame3(self, t: Tones) -> tuple[str, int]:
        return f"0 0 0 1px {t['rim_lo']}, 0 0 0 3px {t['brass']}, 0 0 0 4px {t['rim_lo']}, 0 0 0 6px {t['brass']}, 0 0 26px 5px alpha({t['gem']}, 0.25)", 0

    def xfwm(self, b, name: str, over: bool, down: bool) -> None:
        if name not in self.known:
            b.sign("fg", 1.7)
            return
        col = b.t[{"close": "shimmer", "hide": "brass"}.get(name, "gem")]
        x, y, r = b.x, b.y, b.r + 0.6
        for q, fill in ((r, "rim_lo"), (r - 1, "rim_hi" if name == "hide" else "brass")):
            b.use(fill)
            for i in range(6):
                (b.cr.line_to if i else b.cr.move_to)(x + math.sin(i / 6 * math.tau) * q, y - math.cos(i / 6 * math.tau) * q)
            b.cr.close_path()
            b.cr.fill()
        for i, m in enumerate((0.62, 0.05, -0.3, -0.45, -0.15, 0.4)):
            b.use(C.mix(col, "#ffffff" if m > 0 else "#000000", abs(m)))
            b.cr.move_to(x, y)
            for j in (i, i + 1):
                b.cr.line_to(x + math.sin(j / 6 * math.tau) * (r - 2.6), y - math.cos(j / 6 * math.tau) * (r - 2.6))
            b.cr.close_path()
            b.cr.fill()
        if over or down:
            b.sign("#ffffff", 2)

    # ---------------------------------------------------------------- icons
    def folder(self, what: str) -> str:
        if what in FILES:
            return self._plan(what)
        if what.startswith("trash"):
            return self._vat(what.endswith("full"))
        lamp, scribble = CASE[what]
        back = "M8 36V15L13 10H34L40 17H83L88 22V36Z"
        front = "M9 27H87L92 32V72L85 79H11L4 72V32Z"
        inner = "M12 33H84L86 35V69L82 73H14L10 69V35Z"
        rays = "".join(f"M48 55L{48 + math.cos(a) * 60:.1f} {55 + math.sin(a) * 60:.1f}L{48 + math.cos(a + .13) * 60:.1f} {55 + math.sin(a + .13) * 60:.1f}Z" for a in (i / 12 * math.tau for i in range(12)))
        rivets = "".join(f'<circle cx="{x}" cy="{y}" r="1.700" fill="{SHINE}"/><circle cx="{x + .4}" cy="{y + .6}" r="1.100" fill="{BRONZE}"/>' for x, y in ((7.5, 40), (7.5, 64), (88.5, 40), (88.5, 64)))
        sign = SIGN[what] or CRYSTAL
        col = lamp
        extra = {"music": notes(C.mix(col, "#ffffff", 0.5)), "public": "".join(f'<circle cx="{x}" cy="{y}" r="6" fill="{col}"/><circle cx="{x}" cy="{y}" r="3.400" fill="{GLOW}"/>' for x, y in ((37, 55), (59, 45), (59, 65))),
                 "pictures": f'<circle cx="60" cy="45" r="4" fill="{GLOW}"/>'}.get(what, "")
        heart = _gem(48, 54.5, 17, col) if what == "folder" else _lit(sign, what in SOLID, col, 3.2 if what == "remote" else 4.4) + extra
        return (f'<defs><linearGradient id="b" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{SHINE}"/><stop offset=".25" stop-color="{BRASS}"/><stop offset="1" stop-color="{BRONZE}"/></linearGradient>'
                f'<radialGradient id="g" cx=".5" cy=".52" r=".55"><stop offset="0" stop-color="{lamp}" stop-opacity=".75"/><stop offset="1" stop-color="{lamp}" stop-opacity="0"/></radialGradient><clipPath id="i"><path d="{inner}"/></clipPath></defs>'
                f'<path d="{back}" fill="{BRONZE}" stroke="{SHADE}" stroke-width="1.800" stroke-linejoin="round"/><path d="M13 13H33L39 20H82" fill="none" stroke="{BRASS}" stroke-width="1.800"/><path d="M50 21v6M56 21v6M62 21v6M68 21v6" stroke="{SHADE}" stroke-width="1.800"/>'
                f'<path d="{front}" fill="url(#b)" stroke="{SHADE}" stroke-width="1.800" stroke-linejoin="round"/><path d="{inner}" fill="{PLATE}" stroke="{SHADE}" stroke-width="1.600"/>'
                f'<g clip-path="url(#i)"><path d="{rays}" fill="{lamp}" opacity=".13"/><path d="M8 30H88V76H8Z" fill="url(#g)"/></g>'
                f'<path d="M12 43V35H20M76 35H84V43M84 63V71H76M20 71H12V63" fill="none" stroke="{BRASS}" stroke-width="1.700"/>{rivets}{heart}'
                f'<path d="M42 27H54L51 32H45Z" fill="{SHINE}" stroke="{SHADE}" stroke-width="1.200"/>{_chalk(scribble, PINK if lamp != PINK else GEM)}')

    @staticmethod
    def _plan(what: str) -> str:
        """A page from a notebook of inventions."""
        sheet, line = "#eadfc3", "#7c6a4c"
        page = (f'<path d="M20 7H64L76 19V79H20Z" fill="{sheet}" stroke="{BRONZE}" stroke-width="1.600" stroke-linejoin="round"/><path d="M64 7V19H76Z" fill="{BRASS}" stroke="{BRONZE}" stroke-width="1.400" stroke-linejoin="round"/>'
                f'<path d="M24 11H60M24 75H72V24M24 11V75" fill="none" stroke="{BRASS}" stroke-width="1"/>')
        ink, blue = "#2a3a44", "#1d7f95"
        if what == "text":
            return page + (f'<path d="M30 21h20" stroke="{blue}" stroke-width="4"/><path d="M30 31h36M30 38h32M30 45h36" stroke="{ink}" stroke-width="2.200"/><circle cx="43" cy="61" r="8" fill="none" stroke="{blue}" stroke-width="1.700"/><path d="M43 50v22M32 61h22M35.500 53.500l15 15M50.500 53.500l-15 15" '
                           f'stroke="{blue}" stroke-width="1.100"/><path d="M57 60l4 3 7-9" fill="none" stroke="{PINK}" stroke-width="2.600" stroke-linecap="round" stroke-linejoin="round"/>')
        if what == "image":
            return (f'<path d="M7 11H89V73H7Z" fill="{BRASS}" stroke="{SHADE}" stroke-width="1.800"/><path d="M12 16H84V68H12Z" fill="{BRONZE}"/><path d="M14 18H82V66H14Z" fill="#1c5468"/><path d="M14 18H82V44H14Z" fill="#e9b872"/><circle cx="60" cy="38" r="8" fill="#fff1c9"/>'
                    f'<path d="M14 46h8V30l4-8 4 8v16h6V36h6v10h8V26l3-8 3 8v20h10v-9h5v9h11v6H14Z" fill="#8a5a3a"/><path d="M14 66V54h9v-4h7v5h10v-7h6v7h14v-5h8v6h14v10Z" fill="{VOID}"/><path d="M26 58v3M43 52v3M44 59v3M64 54v3M73 60v3" stroke="{ACID}" stroke-width="2.200"/><path d="M34 60v3M55 60v3" stroke="{PINK}" stroke-width="2.200"/>')
        col = {"audio": PINK, "video": "#1d7f95", "archive": BRONZE, "program": "#3f8f4a"}[what]
        return page + (f'<g transform="translate(0 {2 if what == "archive" else -4})"><path d="{ON_PAPER[what]}" fill="{col if what == "video" else "none"}" stroke="{col}" stroke-width="4.400" stroke-linecap="round" stroke-linejoin="round"/>{notes(col) if what == "audio" else ""}</g>'
                       f'<path d="M30 72h{34 if what != "archive" else 10}" stroke="{line}" stroke-width="1.600" stroke-dasharray="5 3"/>')

    @staticmethod
    def _vat(full: bool) -> str:
        """A tank from the lanes. Better not look what is in it."""
        level = 36 if full else 66
        ooze = "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{C.mix(ACID, "#ffffff", .45)}" opacity=".85"/>' for x, y, r in (((36, 60, 3), (54, 50, 4), (45, 70, 2.400), (60, 66, 3), (40, 46, 2)) if full else ((40, 71, 2), (56, 70, 2.400))))
        over = f'<path d="M32 21q-3-9 5-9 1-9 11-7 8-4 11 4 9 0 6 12Z" fill="{ACID}"/><circle cx="43" cy="12" r="2.400" fill="#ffffff" opacity=".7"/><path d="M27 25v14q0 3 2.400 3t2.400-3V25Z" fill="{ACID}"/>' if full else ""
        return (f'<defs><linearGradient id="v" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{BRONZE}"/><stop offset=".3" stop-color="{SHINE}"/><stop offset=".6" stop-color="{BRASS}"/><stop offset="1" stop-color="{BRONZE}"/></linearGradient></defs>'
                f'<path d="M24 28H72V74H24Z" fill="{PLATE}"/><path d="M24 {level}q12-4 24 0t24 0V74H24Z" fill="{ACID}"/><path d="M24 {level}q12-4 24 0t24 0" fill="none" stroke="#ffffff" stroke-opacity=".6" stroke-width="1.600"/>{ooze}'
                f'<path d="M29 32v38" stroke="#ffffff" stroke-opacity=".35" stroke-width="3.400" stroke-linecap="round"/><path d="M24 28V74M72 28V74M40 28V74M56 28V74" stroke="url(#v)" stroke-width="0"/><path d="M21 28h6v46h-6ZM69 28h6v46h-6Z" fill="url(#v)" stroke="{SHADE}" stroke-width="1.200"/>'
                f'<path d="M17 73H79V82H17Z" fill="url(#v)" stroke="{SHADE}" stroke-width="1.600"/><path d="M17 20H79V29H17Z" fill="url(#v)" stroke="{SHADE}" stroke-width="1.600"/>'
                + (over or f'<path d="M36 20V13H60V20" fill="none" stroke="{BRASS}" stroke-width="4"/>') + f'<path d="M58 56l8 8M66 55l-8 9" stroke="{PINK}" stroke-width="2.800" stroke-linecap="round"/>')

    def app(self, cr: cairo.Context, s: cairo.ImageSurface, t: Callable[[str], str], seed: int) -> None:
        """A medallion: a wheel of brass, a dark plate lit from behind, the logo, a crystal, and sometimes chalk."""
        roll = dice(seed)
        lamp = t((GEM, PINK, GEM, ACID, VIOLET, GEM, BRASS)[seed % 7])
        shine, brass, bronze, shade = t(SHINE), t(BRASS), t(BRONZE), t(SHADE)
        c, r = S / 2, 77.0

        def hexagon(q: float, dy: float = 0) -> None:
            for i in range(6):
                (cr.line_to if i else cr.move_to)(c + math.sin(i / 6 * math.tau) * q, c + dy - math.cos(i / 6 * math.tau) * q)
            cr.close_path()

        def metal(y0: float, y1: float) -> None:
            g = cairo.LinearGradient(c - 40, y0, c + 40, y1)
            for at, col in ((0, shine), (0.3, brass), (0.62, bronze), (0.8, brass), (1, shade)):
                g.add_color_stop_rgb(at, *C.to_rgbf(col))
            cr.set_source(g)
        for dy, how in ((4, None), (0, 1)):  # teeth
            for i in range(18):
                a = i / 18 * math.tau + (seed % 5) * 0.07
                cr.save()
                cr.translate(c, c + dy)
                cr.rotate(a)
                cr.move_to(-7.5, -r + 2)
                cr.line_to(-5, -r - 10)
                cr.line_to(5, -r - 10)
                cr.line_to(7.5, -r + 2)
                cr.close_path()
                cr.restore()
            cr.new_sub_path()
            cr.arc(c, c + dy, r, 0, math.tau)
            if how:
                metal(10, S - 10)
                cr.fill_preserve()
                use(cr, shade)
                cr.set_line_width(2)
                cr.stroke()
            else:
                use(cr, "#000000", 0.4)
                cr.fill()
        cr.arc(c, c, r, 0, math.tau)
        metal(10, S - 10)
        cr.fill()
        cr.arc(c, c, r - 5, 0, math.tau)
        use(cr, shade)
        cr.fill()
        cr.arc(c, c, r - 7, 0, math.tau)
        g = cairo.RadialGradient(c, c, 5, c, c, r - 7)
        for at, col in ((0, C.mix(t(PLATE), lamp, 0.62)), (0.6, C.mix(t(PLATE), lamp, 0.24)), (1, t(VOID))):
            g.add_color_stop_rgb(at, *C.to_rgbf(col))
        cr.set_source(g)
        cr.fill()
        cr.save()
        cr.arc(c, c, r - 7, 0, math.tau)
        cr.clip()
        use(cr, lamp, 0.15)
        for i in range(12):
            a = i / 12 * math.tau + 0.1
            cr.move_to(c, c)
            cr.arc(c, c, r, a, a + 0.24)
            cr.close_path()
        cr.fill()
        cr.restore()
        for q, a, w in ((r - 11, 0.9, 1.8), (r - 15, 0.4, 1.2)):
            use(cr, brass, a)
            cr.set_line_width(w)
            cr.arc(c, c, q, 0, math.tau)
            cr.stroke()
        tile, w = is_tile(s), s.get_width()
        size = 82 if tile else 100
        k = size / w
        flat, f = surface(size, size)
        f.scale(k, k)
        if tile:
            rounded(f, 0, 0, w, w, w * 0.22)
            f.clip()
        put(f, s, 0, 0)
        x = y = c - size / 2
        for q, a in ((8, 0.10), (5.5, 0.16), (3.6, 0.3)):  # it is lit from behind
            cr.push_group()
            spread(cr, flat, x, y, q, C.mix(lamp, "#ffffff", 0.25), 22)
            cr.pop_group_to_source()
            cr.paint_with_alpha(a * 2)
        spread(cr, flat, x, y + 2.5, 1.5, "#000000", 10)
        put(cr, flat, x, y)
        # the crystal that drives it
        gx, gy, gr = c, S - 17, 13
        for q, col in ((gr + 4.5, shade), (gr + 3, brass)):
            use(cr, col)
            for i in range(6):
                (cr.line_to if i else cr.move_to)(gx + math.sin(i / 6 * math.tau) * q, gy - math.cos(i / 6 * math.tau) * q)
            cr.close_path()
            cr.fill()
        for i, m in enumerate((0.7, 0.15, -0.25, -0.4, -0.1, 0.45)):
            use(cr, C.mix(lamp, "#ffffff" if m > 0 else "#000000", abs(m)))
            cr.move_to(gx, gy)
            for j in (i, i + 1):
                cr.line_to(gx + math.sin(j / 6 * math.tau) * gr, gy - math.cos(j / 6 * math.tau) * gr)
            cr.close_path()
            cr.fill()
        if seed % 3 == 0:  # someone was here
            chalk = t(PINK if (GEM, PINK, GEM, ACID, VIOLET, GEM, BRASS)[seed % 7] != PINK else GEM)
            kind, left = seed // 3 % 4, seed % 2
            cr.save()
            cr.translate(S - 40 if not left else 40, 38)
            cr.rotate((roll() - 0.5) * 0.5)
            cr.set_line_cap(cairo.LINE_CAP_ROUND)
            cr.set_line_join(cairo.LINE_JOIN_ROUND)
            lines = {0: (((-24, 10), (-20, -14), (-8, 2), (0, -18), (8, 2), (20, -14), (24, 10), (-24, 12)),), 1: (((-20, -12), (-4, 6)), ((-4, -12), (-20, 6)), ((6, -12), (22, 6)), ((22, -12), (6, 6))),
                     2: (((-22, 8), (-14, -10), (-6, 8), (2, -10), (10, 8), (18, -10), (24, 6)),), 3: (((0, 14), (-18, -4), (-12, -14), (-2, -10), (0, -2), (4, -11), (14, -14), (18, -3), (0, 14)),)}[kind]
            for wide, col, a in ((9, t(VOID), 0.7), (4.6, chalk, 1)):
                use(cr, col, a)
                cr.set_line_width(wide)
                for one in lines:
                    for i, p in enumerate(one):
                        (cr.line_to if i else cr.move_to)(*p)
                    cr.stroke()
            cr.restore()

    # ---------------------------------------------------------------- words
    def prompt(self, nerd: bool) -> Prompt:
        return Prompt([Bit("⬢ ", "accent"), Bit("{dir}", "brasslit", bold=True)], [Bit(" ◇ ", "accent2"), Bit("{branch}", "accent2")],
                      [Bit("◈", "accent", bold=True)], [Bit("✖", "accent2", bold=True)], [Bit("boom! {code}", "accent2", bold=True)])

    def bar(self, c: dict[str, str], t: Tones, dark: bool, on: Callable[[str], str]) -> Bar:
        """Cut like stones, set in brass."""
        back = c["bg_alt"]
        dim = C.ensure_contrast(c["muted"], back, 4.5)
        rail = Cell("━◇━", C.ensure_contrast(t["brass"], back, 2.6))
        return Bar(back, dim, "point", [Cell(" ⬢ {session} ", t["on_brass"], t["brass"], True), Cell("", t["gem"], t["gem"]), rail],
                   [Cell("{dir} ", C.ensure_contrast(t["shimmer"], back, 4.5)), rail, Cell("", t["gem"], t["gem"]), Cell(" {clock} ", t["on_brass"], t["brass"], True)],
                   [Cell(" {n} {name} ", dim)], [Cell(" {n} {name} ", t["on_gem"], t["gem"], True)], Cell(" ✖‿✖ ", on(t["shimmer"]), t["shimmer"], True))

    ask, rofi_size = "progress, or chaos?", 26
    rofi_head = "text-color: $brasslit; horizontal-align: 0.5;"
    rofi_field = "border: 1px; border-color: $line; background-color: $well;"
    rofi_on = "border: 0 0 0 5px; border-color: $brass;"

    def rofi_title(self) -> str:
        return "Two Cities"

    def lock(self, k: Lock) -> list[str]:
        """The gate: a ring of brass, a ring of light."""
        t, c = k.t, k.c
        brass, gem = k.rgb(t["brass"]), k.rgb(t["gem"])
        return [k.shape(480, 480, 0, 50, k.rgb(c["bg_alt"], 0.9), brass, 240, thick=10), k.shape(440, 440, 0, 50, k.rgb(c["bg_alt"], 0.0), gem, 220, thick=3), k.shape(424, 424, 0, 50, k.rgb(c["bg_alt"], 0.0), k.rgb(t["brass"], 0.5), 212, thick=1),
                k.label("$TIME", 108, k.rgb(t["brasslit"]), 0, 84, font=k.title), k.label(k.day, 19, k.rgb(c["fg"]), 0, 0, font=k.ui),
                k.field(0, -256, 340, 52, rounding=3, outer=f"rgba({C.bare(t['gem'])}ff) rgba({C.bare(t['shimmer'])}ff) 45deg", inner=k.rgb(t["well"], 0.95), thick=2, font=k.ui)]
