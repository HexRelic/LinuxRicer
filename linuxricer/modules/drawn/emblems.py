"""The two buttons at the ends of a panel, in every look: the menu, and the one that shows the desktop.

Neither is a folder. The menu is a thing you would find in that world, and the
desktop is a view: a window, a screen, a stage. They are seen at 20 to 32
pixels, so each has one outline, few parts and nothing thinner than 3 of its 96
units. Same canvas and same colours as the folders: ``icons.tint`` moves them to
your palette.
"""

from __future__ import annotations

import math
from typing import Callable

INK = "#17151a"


def _p(d: str, fill: str = "none", line: str = "", w: float = 4, more: str = "") -> str:
    stroke = f' stroke="{line}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"' if line else ""
    return f'<path d="{d}" fill="{fill}"{stroke}{" " + more if more else ""}/>'


def _c(x: float, y: float, r: float, fill: str = "none", line: str = "", w: float = 4, more: str = "") -> str:
    stroke = f' stroke="{line}" stroke-width="{w}"' if line else ""
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}"{stroke}{" " + more if more else ""}/>'


def _r(x: float, y: float, w: float, h: float, r: float, fill: str = "none", line: str = "", lw: float = 4) -> str:
    stroke = f' stroke="{line}" stroke-width="{lw}"' if line else ""
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}"{stroke}/>'


def _ring(x: float, y: float, n: int, *radii: float, turn: float = -90.0) -> str:
    """A closed line around a middle, whose distance from it goes through ``radii`` again and again: stars, bursts, wheels."""
    out = []
    for i in range(n * len(radii)):
        a = math.radians(turn + 360 / (n * len(radii)) * i)
        out.append(f"{x + math.cos(a) * radii[i % len(radii)]:.1f} {y + math.sin(a) * radii[i % len(radii)]:.1f}")
    return "M" + "L".join(out) + "Z"


def _fade(name: str, *stops: str, round_: bool = False, across: bool = False) -> str:
    kind = "radialGradient" if round_ else "linearGradient"
    way = "" if round_ else ' x1="0" y1="0" x2="1" y2="0"' if across else ' x1="0" y1="0" x2="0" y2="1"'
    return f'<{kind} id="{name}"{way}>' + "".join(f'<stop offset="{i / (len(stops) - 1):.2f}" stop-color="{s}"/>' for i, s in enumerate(stops)) + f"</{kind}>"


def _clip(name: str, shape: str, inside: str) -> str:
    return f'<clipPath id="{name}">{shape}</clipPath><g clip-path="url(#{name})">{inside}</g>'


def _spin(n: int, what: str, x: float = 48, y: float = 42, turn: float = 0) -> str:
    return "".join(f'<g transform="rotate({turn + 360 / n * i:.1f} {x} {y})">{what}</g>' for i in range(n))


# ------------------------------------------------------------------------ ink
def fumetti() -> tuple[str, str]:
    burst = _ring(48, 42, 11, 45, 31, turn=-96)
    menu = (_p(burst, INK, INK, 3, 'transform="translate(3 3)"') + _p(burst, "#ffd21f", INK, 5) + _p("M43 16h13l-3 32h-7Z", INK) + _c(49.5, 59, 6, INK))
    page = "M12 2h68l4 80H16Z"
    show = (_p(page, INK, INK, 3, 'transform="translate(4 3)"') + _p(page, "#fbfbf6", INK, 5) + _p("M20 10h53l1.500 30H21.500Z", "#ffd21f", INK, 4) + _c(60, 22, 6.5, "#fbfbf6", INK, 3)
            + _p("M21.500 40V33l8-9 7 7 6-5 9 10 6-4 16 6V40Z", INK) + _p("M22 49h22l.700 24H23.500Z", INK) + _p("M53 49h22l1.500 24H53.500Z", "#fbfbf6", INK, 4)
            + _c(33, 60, 6.5, "#fbfbf6") + _p("M57 68 68 53M63 70 72 57", "none", INK, 3))
    return menu, show


def cartoon() -> tuple[str, str]:
    line = "#3a1b60"
    star = "M48-1c3 0 5 3 7 7l6 13c1 2 3 3 5 3l14 2c9 1 11 8 5 14L74 48c-2 2-2 3-2 5l3 15c1 9-5 13-13 9l-11-6c-2-1-4-1-6 0l-11 6c-8 4-14 0-13-9l3-15c0-2 0-3-2-5L11 38c-6-6-4-13 5-14l14-2c2 0 4-1 5-3l6-13c2-4 4-7 7-7Z"
    menu = (_p(star, "#ff7a6b", line, 5.5) + _p("M41 9c-3 7-5 13-9 17-4 2-9 2-14 4", "none", "#ffd0c4", 4.5) + _c(37, 38, 5.5, line) + _c(59, 38, 5.5, line) + _c(35.500, 36, 1.9, "#ffffff") + _c(57.5, 36, 1.9, "#ffffff")
            + _p("M37 50c5 12 17 12 22 0Z", "#ffffff", line, 4) + _c(28, 49, 4.5, "#ffb3a7") + _c(68, 49, 4.5, "#ffb3a7"))
    show = (_p("M34-1l13 15L62-3", "none", line, 5.5) + _c(34, -1, 4, "#ff7a6b", line, 3) + _c(62, -2, 4, "#ff7a6b", line, 3) + _p("M26 78l-5 9M70 78l5 9", "none", line, 7)
            + _r(8, 14, 80, 64, 17, "#25b07a", line, 5.5) + _r(17, 23, 48, 46, 13, "#fff4d6", line, 4.5) + _p("M27 45c1-7 9-7 10 0M46 45c1-7 9-7 10 0", "none", line, 4.5)
            + _p("M33 53c3 8 14 8 17 0Z", "#ff7a6b", line, 3.5) + _c(76.5, 34, 5, "#ffd23f", line, 3.5) + _c(76.5, 49, 5, "#ff7a6b", line, 3.5) + _p("M72 60h9M72 67h9", "none", line, 3.5))
    return menu, show


def anime() -> tuple[str, str]:
    petal = "M48 40C30 30 28 10 40-3l8 8 8-8c12 13 10 33-8 43Z"
    menu = ("<defs>" + _fade("a", "#ffd9e4", "#f58cb0", "#b05fc4") + "</defs>" + _spin(5, _p(petal, "url(#a)", "#5b3a9a", 3)) + _spin(5, _p("M48 38V21", "none", "#fff0d0", 3) + _c(48, 19, 3.2, "#ffd76a"), turn=36)
            + _c(48, 42, 6, "#ffd76a", "#5b3a9a", 2.5))
    frame = _r(7, 1, 82, 82, 18)
    show = ("<defs>" + _fade("a", "#33286f", "#8a5fc0", "#f07aa0", "#ffc29a") + _fade("b", "#e2709c", "#33286f") + "</defs>"
            + _clip("c", _r(7, 1, 82, 82, 18, "#000000"), _r(7, 1, 82, 60, 0, "url(#a)") + _c(48, 53, 19, "#fff0d0") + _r(7, 53, 82, 32, 0, "url(#b)") + _p("M34 60h28M39 67h18M43 74h10", "none", "#fff0d0", 3.5)
                    + _p("M7 53V44l9-5 9 6 9-3 5 11ZM89 53V38l-9 4-8-4-10 9-3 6Z", "#231b52") + _p("M20 12l12 12", "none", "#ffffff", 3) + _c(72, 15, 2.2, "#ffffff") + _c(57, 22, 1.8, "#ffffff"))
            + frame.replace('fill="none"', 'fill="none" stroke="#ffd9c9" stroke-width="4.5"'))
    return menu, show


def shadow() -> tuple[str, str]:
    card = "#0a0608"
    menu = ("<defs>" + _fade("a", "#fff0b8", "#ffae52", "#d9542f", round_=True) + "</defs>" + _p("M48-5V6", "none", "#ffcf8a", 4) + _c(48, 42, 41, "#ffae52", more='fill-opacity=".22"')
            + '<ellipse cx="48" cy="42" rx="36" ry="30" fill="url(#a)"/>' + _p("M32 16C20 32 20 52 32 68M64 16c12 16 12 36 0 52M48 13v58", "none", "#8e2f1c", 3, 'stroke-opacity=".75"')
            + _r(29, 7, 38, 9, 4, card, "#ffcf8a", 2.5) + _r(29, 68, 38, 9, 4, card, "#ffcf8a", 2.5) + _p("M57 27a17 17 0 1 0 0 30 13.500 13.500 0 1 1 0-30Z", card) + _p("M48 78v10", "none", "#ffcf8a", 4.5))
    castle = "M30 84V52h-3V42h5v4h4v-4h5v4h2V34l5-14 5 14v12h2v-4h5v4h4v-4h5v10h-3v32Z"
    show = ("<defs>" + _fade("a", "#fff0b8", "#ffb65c", "#d9542f") + "</defs>" + _r(7, -1, 82, 84, 7, "url(#a)") + _c(65, 24, 9, "#fff7d8") + _p(castle, card) + _r(45, 38, 6, 8, 3, "#ffcf6a") + _p("M43 82V69q5-8 10 0v13Z", "#ffcf6a")
            + _p("M8 82V72c12-6 20-6 28-4M88 82V72c-12-6-20-6-28-4L36 82Z", card) + _p("M8 0h80v8c-5 6-11 6-16 0-5 6-11 6-16 0-5 6-11 6-16 0-5 6-11 6-16 0-5 6-11 6-16 0Z", "#8e2f1c") + _p("M8 0h11c2 24-1 44-11 58ZM88 0H77c-2 24 1 44 11 58Z", "#8e2f1c")
            + _r(7, -1, 82, 84, 7, "none", "#ffcf8a", 4.5))
    return menu, show


def fireworks() -> tuple[str, str]:
    gold = "#ffd45e"
    menu = ('<g transform="rotate(38 48 42)">' + _p("M58 50v44", "none", "#b98a3c", 5) + _p("M34 62l-9 14 12-4ZM62 62l9 14-12-4Z", "#a8283f", gold, 2.5) + _r(32, 14, 32, 50, 4, "#e2445c", gold, 3.5)
            + _p("M34 32 62 18M34 46l28-14M34 60l28-14", "none", "#fff2c2", 5) + _p("M28 15 48-14l20 29Z", gold, "#b98a3c", 2.5) + "</g>"
            + _p("M26 66 12 82M35 71l-6 14M22 57 7 65", "none", gold, 4.5) + _c(15, 76, 3, "#ffffff"))
    ray = _p("M48 27V13", "none", "{}", 4.5)
    show = ("<defs>" + _fade("a", "#0a1238", "#27357a") + "</defs>" + _c(48, 42, 42, "url(#a)", gold, 5) + _spin(10, ray.format(gold), 48, 34) + _spin(10, _c(48, 8.5, 2.6, "#ff7aa8"), 48, 34, 18) + _c(48, 34, 4, "#ffffff")
            + _clip("c", _c(48, 42, 39.5, "#000000"), _p("M4 90V66h10v-7h9v9h8V56h7v-6h6v18h7V60h11v-7h5v14h8v-8h9v7h8v24Z", "#060a20") + _p("M18 66v3M35 62v3M58 66v3M68 62v3M76 70v3", "none", gold, 3)))
    return menu, show


# ---------------------------------------------------------------------- paint
def _sticker(shape: str) -> str:
    return _p(shape, "#ffffff", "#ffffff", 11)


def wildstyle() -> tuple[str, str]:
    ink, lime, pink = "#05081a", "#c6ff3d", "#ff3d9e"
    can = "M30 26q0-10 10-10h20q10 0 10 10v52q0 6-6 6H36q-6 0-6-6Z"
    mist = "".join(_c(x, y, r, c) for x, y, r, c in ((24, -1, 3.4, pink), (14, 4, 2.6, pink), (17, -4, 2, "#22e6f2"), (9, -1, 2, "#ffd84d"), (25, 7, 2.2, "#22e6f2"), (6, 8, 1.8, pink)))
    menu = ('<g transform="rotate(8 48 42)">' + _sticker(can) + _sticker("M40 0h20v16H40Z") + _p(can, lime, ink, 4.5) + _p("M31 40h38v28H31Z", pink) + _p("M36 60l-2-15 8 6 6-9 6 9 8-6-2 15Z", "#ffd84d", ink, 3.5)
            + _p("M36 17h28v7H36Z", "#f2f5ff", ink, 4) + _r(41, 1, 18, 15, 4, "#22e6f2", ink, 4) + _c(41, 7, 2.6, ink) + _p("M36 30v44", "none", "#ffffff", 3.5, 'stroke-opacity=".75"')
            + _p("M58 82v5M50 82v8", "none", lime, 4.5) + "</g>" + mist)
    wall = "M11 6 84 1l3 74-73 6Z"
    star = _ring(49, 42, 5, 31, 14, turn=-98)
    bricks = "M12 24l73-5M13 42l73-5M13.500 60l73-5M34 5l1 17M61 3l1 17M24 24l1 17M48 22l1 17M73 20l1 17M36 41l1 17M62 39l1 17M26 60l1 17M51 58l1 17M75 56l1 17"
    show = (_sticker(wall) + _p(wall, "#3c4a8f", ink, 4.5) + _p(bricks, "none", "#232d63", 3) + _p(star, "#22e6f2", ink, 9, 'transform="translate(2.500 3)"') + _p(star, pink, ink, 4.5)
            + _p("M39 34l9-15", "none", "#ffffff", 3.5) + _p("M33 66v15M49 57v12M64 65v19", "none", pink, 4.5) + _p("M78-3l2 7 7 2-7 2-2 7-2-7-7-2 7-2Z", "#ffffff", ink, 2.5))
    return menu, show


def christmas() -> tuple[str, str]:
    cream, red = "#fff4dc", "#dc535e"
    menu = (_c(48, 53, 33, "#fffdf6", "#c9dbe8", 4) + _p("M20 64c10 14 44 15 56 1 3 7 0 12-4 14-14 7-36 7-48 0-5-3-7-8-4-15Z", "#2f7a50", "#173e2b", 2.5) + _p("M62 72l10 17-13 1-7-15Z", "#2f7a50", "#173e2b", 2.5)
            + _c(36, 47, 4.5, "#4a2a18") + _c(59, 47, 4.5, "#4a2a18") + _p("M46 51l19 6-18 5Z", "#f08a3c", "#b9773f", 2) + _c(29, 57, 4, "#f0b3b8") + _p("M19 32C20 6 44-8 66 1c12 5 19 15 20 26L76 32Z", red, "#6f1720", 3)
            + _p("M60 2c9 6 13 15 15 29", "none", "#a8323c", 3.5) + _c(85, 31, 8, cream, "#e4cfa4", 2.5) + _r(12, 25, 64, 13, 6.5, cream, "#e4cfa4", 2.5))
    tree = "M48 9 60 26h-6l10 14h-7l11 15H28l11-15h-7l10-14h-6Z"
    show = ("<defs>" + _fade("a", "#dff1f7", "#8fbdd2", round_=True) + "</defs>" + _c(48, 37, 38, "url(#a)", "#ffffff", 4.5) + _clip("c", _c(48, 37, 35.5, "#000000"), _r(5, 53, 86, 30, 0, "#fffdf6") + _p(tree, "#2f7a50", "#173e2b", 2.5)
            + _p("M40 26c5 4 11 4 16 0M36 41c7 5 17 5 24 0", "none", "#f2c14e", 3)) + _p(_ring(48, 9, 5, 7, 3), "#f2c14e") + "".join(_c(x, y, 2.6, "#ffffff") for x, y in ((22, 27), (30, 14), (70, 19), (76, 35), (21, 44), (68, 45)))
            + _p("M22 20c4-7 9-10 15-12", "none", "#ffffff", 4.5) + _p("M20 66h56l7 20H13Z", "#b9773f", "#4a2a18", 3) + _p("M19 74h58", "none", "#fff4dc", 4.5, 'stroke-dasharray=".1 8.200"'))
    return menu, show


def netrunner() -> tuple[str, str]:
    red, cyan, yellow, plate = "#ff4056", "#68e4ed", "#ffe15a", "#171d29"
    pins = "".join(f"M{x}-3v12M{x} 75v12M3 {y}h12M81 {y}h12" for x, y in ((32, 26), (48, 42), (64, 58)))
    menu = (_p(pins, "none", cyan, 5) + _p("M26 9h50v45L65 75H15V20Z", plate, cyan, 4.5) + _p("M22 42q26-29 52 0-26 29-52 0Z", "#090b10", red, 4.5) + _c(48, 42, 11, red) + _c(48, 42, 4.5, "#ffffff") + _p("M20 66h18", "none", yellow, 4.5))
    grid = "M4 61h88M4 70h88M48 50v40M34 50 12 90M62 50l22 40M20 50-8 80M76 50l28 30"
    show = ("<defs>" + _fade("a", "#090b10", "#3a1430") + "</defs>" + _clip("c", _p("M20 1h70v58L74 83H6V17Z", "#000000"), _r(0, 0, 96, 50, 0, "url(#a)") + _c(48, 42, 22, yellow) + _p("M20 29h56M20 36h56M20 43h56", "none", "#1c0f1e", 3.5)
            + _r(0, 50, 96, 40, 0, "#0d1220") + _p(grid, "none", cyan, 3)) + _p("M4 50h88", "none", red, 4.5) + _p("M20 1h70v58L74 83H6V17Z", "none", red, 5) + _p("M80 83l12-18", "none", yellow, 5))
    return menu, show


# ---------------------------------------------------------------------- metal
def flight() -> tuple[str, str]:
    bone, gold, orange, crimson = "#eceae5", "#d9b36a", "#e8722a", "#a53838"
    menu = (_c(48, 42, 42, "#2e4e7e", bone, 5) + _c(48, 42, 35, "none", gold, 2.5, 'stroke-dasharray="4 4"') + _p("M12 58C30 74 68 66 86 30", "none", crimson, 7) + _p("M10 50c18 16 54 10 71-28", "none", gold, 4.5)
            + '<g transform="rotate(36 48 42)">' + _p("M40 60l8 20 8-20Z", orange) + _p("M35 46 24 62l12-2ZM61 46l11 16-12-2Z", crimson, bone, 2) + _p("M48 2c13 13 15 34 11 58H37C33 36 35 15 48 2Z", bone, "#171b1f", 2.5) + _c(48, 29, 6.5, "#4a78a8", "#171b1f", 2.5) + "</g>"
            + "".join(_c(x, y, 2.4, bone) for x, y in ((25, 24), (68, 64), (33, 14))))
    show = ("<defs>" + _fade("a", "#f0a860", "#e8722a", "#7c2f2c") + "</defs>" + _r(5, -1, 86, 86, 24, "#8f969d", "#171b1f", 3.5) + "".join(_c(x, y, 3.2, "#2b3036") for x, y in ((17, 11), (79, 11), (17, 73), (79, 73)))
            + _c(48, 42, 34, "#0b0f16", bone, 4.5) + _clip("c", _c(48, 42, 31.5, "#000000"), _c(62, 63, 33, "url(#a)") + _p("M28 58c20 8 40 2 66-14M30 72c20 6 40 0 60-10", "none", "#ffd9a0", 3.5) + "".join(_c(x, y, r, "#ffffff") for x, y, r in ((30, 26, 2.4), (46, 17, 1.8), (24, 44, 1.8), (62, 21, 2))))
            + _p("M24 33c3-8 8-13 15-16", "none", "#ffffff", 3.5, 'stroke-opacity=".7"'))
    return menu, show


def arcane() -> tuple[str, str]:
    brass, shine, bronze, dark = "#d5b15d", "#f6e3a8", "#7a5a26", "#13222b"
    wheel = "M" + "L".join(f"{48 + math.cos(math.radians(a)) * r:.1f} {42 + math.sin(math.radians(a)) * r:.1f}" for i in range(8) for a, r in ((i * 45 - 13, 35), (i * 45 - 9, 45), (i * 45 + 9, 45), (i * 45 + 13, 35))) + "Z"
    gem = "M48 19 65 33v18L48 65 31 51V33Z"
    menu = ("<defs>" + _fade("a", shine, brass, bronze) + "</defs>" + _p(wheel, "url(#a)", "#3d2c14", 3) + _c(48, 42, 28, dark, bronze, 3) + _p(gem, "#23d9ed", "#d6fbff", 3) + _p("M48 19 41 42l7 23M48 19l7 23-7 23M31 33l10 9 14 0 10-9", "none", "#d6fbff", 2.4)
            + _p("M35 34l12-11 0 0-5 17Z", "#ffffff", more='fill-opacity=".55"'))
    arch = "M14 84V37C14 13 30-1 48-1s34 14 34 38v47Z"
    show = ("<defs>" + _fade("a", "#0d5c70", "#23d9ed", "#d6fbff") + "</defs>" + _p(arch, "url(#a)", "#000000", 0) + _clip("c", _p(arch, "#000000"), _p("M48-4v60", "none", "#ffffff", 5) + _c(48, 35, 7, "#ffffff")
            + _p("M10 90V58h9V48l6-9 6 9v14h8V48l9-13 9 13v14h7V52l6-9 6 9v8h10v30Z", dark) + _p("M25 53v5M48 52v7M71 56v5M34 72v5M61 71v5", "none", shine, 3.5) + _p("M40 78h16", "none", "#ef4f91", 4))
            + _p(arch, "none", brass, 6.5) + _p(arch, "none", shine, 1.8) + _p("M8 85h80", "none", brass, 7) + _p("M41-4h14l-2 9h-10Z", "#ef4f91", shine, 2))
    return menu, show


def solarpunk() -> tuple[str, str]:
    forest = "#1d4b37"
    menu = (_spin(8, _p("M48 18C39 11 40 2 48-6c8 8 9 17 0 24Z", "#94d47c", forest, 3) + _p("M48 15V3", "none", forest, 2.4)) + _spin(8, _p("M48 19v-8", "none", "#f08a72", 5), turn=22.5) + _c(48, 42, 22, "#f1bd4f", forest, 4)
            + _p("M48 20a22 22 0 0 1 19 11L48 42ZM67 53a22 22 0 0 1-19 11V42Z", "#f7d88a") + _p("M48 20v44M29 31l38 22M29 53l38-22", "none", forest, 3) + _c(48, 42, 5, "#f08a72", forest, 2.5))
    dome = "M9 66C9 32 25 8 48 8s39 24 39 58Z"
    show = ("<defs>" + _fade("a", "#bfeee8", "#83d9cf", "#f7e3a4") + "</defs>" + _p(dome, "url(#a)") + _p("M48 65V36M48 50c-13 1-19-6-20-16 12 0 20 6 20 16ZM48 42c0-11 7-17 18-18 0 12-6 18-18 18ZM34 65c-2-9-8-12-15-11 1 7 6 11 15 11ZM62 65c1-9 7-13 15-12 0 8-6 12-15 12Z", "#5fa564", forest, 3)
            + _p("M48 8C34 22 28 42 28 66M48 8c14 14 20 34 20 58M14 42h68", "none", "#5fa564", 3) + _p(dome, "none", "#f0f5e7", 5.5) + _r(4, 65, 88, 17, 5, "#f08a72", forest, 4) + _p("M13 73h70", "none", "#ffd0bf", 3) + _p("M48 8V0", "none", "#f0f5e7", 4.5) + _c(48, -1, 4.5, "#f1bd4f"))
    return menu, show


def opera() -> tuple[str, str]:
    gilt, gleam, navy, velvet = "#d9b878", "#f7e8c4", "#0c1430", "#1d3c8a"
    mask = "M8 20C22 14 36 16 48 22c12-6 26-8 40-2 2 24-6 40-20 42-9 1-14-6-20-12-6 6-11 13-20 12C14 60 6 44 8 20Z"
    menu = ("<defs>" + _fade("a", gleam, gilt, "#8f6b35") + "</defs>" + _p("M70 16C69 4 76-5 88-6c1 10-3 19-13 26ZM60 15c-3-9 0-17 8-21 4 8 2 16-4 23Z", "#4da3e8", navy, 2.5) + _p(mask, "url(#a)", "#3a2a14", 3.5)
            + _p("M19 36c6-9 17-9 22 2-7 8-17 7-22-2ZM77 36c-6-9-17-9-22 2 7 8 17 7 22-2Z", navy, "#3a2a14", 2.5) + _p("M48 60c6 9 10 14 10 20a10 10 0 0 1-20 0c0-6 4-11 10-20Z", "#6ecbe8", navy, 3) + _p("M43 80c0 3 2 5 5 5", "none", "#ffffff", 2.6)
            + _p("M15 26c8-4 18-4 26 0", "none", "#ffffff", 2.6, 'stroke-opacity=".8"') + _c(48, 30, 4.5, "#e0708a", "#3a2a14", 2))
    show = ("<defs>" + _fade("a", "#cfeefb", "#4da3e8", "#0c2a66") + "</defs>" + _r(8, 4, 80, 74, 3, "url(#a)") + _p("M30 40c6-5 12-5 18 0s12 5 18 0", "none", "#ffffff", 3.5) + _c(48, 24, 6, "none", "#ffffff", 3) + _c(58, 57, 4.5, "none", "#cfeefb", 3) + _c(41, 63, 3, "#cfeefb")
            + _p("M8 6h27c1 21-6 34-16 41l5 31H8ZM88 6H61c-1 21 6 34 16 41l-5 31h16Z", velvet, navy, 3) + _p("M17 10c1 14-2 24-5 32M26 10c0 14-4 24-9 32M79 10c-1 14 2 24 5 32M70 10c0 14 4 24 9 32", "none", "#4a72d0", 2.8)
            + _p("M12 47h15M69 47h15", "none", gilt, 5) + _p("M4-3h88v12c-7 8-15 8-22 0-7 8-15 8-22 0-7 8-15 8-22 0-7 8-15 8-22 0Z", gilt, "#3a2a14", 3) + _r(3, 76, 90, 10, 3, gilt, "#3a2a14", 3))
    return menu, show


# ---------------------------------------------------------------------- night
def blood() -> tuple[str, str]:
    bone, red, dark, gold = "#efe0d0", "#c41e1e", "#741414", "#d9a441"
    menu = (_p("M46 58h4v18h-4Z", gold, "#3a1416", 2.5) + _p("M27 86c2-9 11-10 21-10s19 1 21 10Z", gold, "#3a1416", 3) + _c(48, 66, 6.5, gold, "#3a1416", 2.5) + _p("M17 7h62c2 30-10 51-31 51S15 37 17 7Z", gold, "#3a1416", 3.5)
            + _p("M23 13h50c1 25-9 39-25 39S22 38 23 13Z", dark) + _p("M22.500 21c9-5 16 3 26-1 9-4 16-3 24.500 0 0 21-10 32-25 32S23 42 22.500 21Z", red) + _p("M69 8v23a4.500 4.500 0 0 0 9 0V8Z", red, "#3a1416", 2.5) + _p("M30 26c1 8 4 14 8 17", "none", "#ff9a8a", 3.5)
            + _p("M15 7h66", "none", "#f6d58a", 4.5))
    arch = "M13 84V35C13 18 28 6 48-5c20 11 35 23 35 40v49Z"
    bat = "M48 40c2-3 3-4 5-4l1-4 3 4c7-2 13 0 19 6-6-1-9 1-10 5-4-3-7-2-9 2-3-3-6-3-9 1-3-4-6-4-9-1-2-4-5-5-9-2-1-4-4-6-10-5 6-6 12-8 19-6l3-4 1 4c2 0 3 1 5 4Z"
    show = ("<defs>" + _fade("a", "#3d0d12", "#8c1d1d", "#d9582f") + "</defs>" + _p(arch, "url(#a)") + _c(50, 35, 19, bone) + _c(44, 29, 3.5, "#d8c2a6") + _p(bat, "#1c0a0c") + _p("M14 84V68l9-9 7 9 6-6 5 7v15ZM82 84V64l-8-7-8 11-6-4-6 8v12Z", "#1c0a0c")
            + _p("M48-4v88M14 58h68", "none", "#2a1013", 4.5) + _p(arch, "none", "#c2a585", 6.5) + _p("M7 85h82", "none", "#c2a585", 7))
    return menu, show


def lava() -> tuple[str, str]:
    hot, core, rock, black = "#ff5a1f", "#ffd76a", "#4a3d31", "#0b0806"
    menu = (_p("M20 13C11 11 12-2 22-2 25-9 39-9 43-3c5-5 17-4 19 3 10-2 14 12 4 14-5 3-10 1-12-1-3 4-10 4-13 0-6 5-17 5-21 0Z", "#8a7a68", black, 3) + _c(30, 6, 3.4, core) + _c(48, 1, 4, hot) + _c(63, 8, 3.2, core) + _p("M31 18h34l27 66H4Z", rock, black, 4) + _p("M31 18h34l3 7c-3 4-7 2-8-1-3 5-8 5-11 0-3 5-9 4-10-1-3 4-7 4-11 1Z", hot)
            + _p("M43 22c-1 12 7 17 3 29-3 9-13 14-14 33h12c1-13 11-17 14-29 3-11-5-20-4-33Z", hot) + _p("M49 24c-1 11 5 17 2 28-3 9-11 15-13 31", "none", core, 4) + _p("M66 44c-2 9 7 14 9 26M24 50c2 8-6 12-8 22", "none", "#a82c0c", 4) + _p("M31 18h34", "none", core, 5))
    show = ("<defs>" + _fade("a", "#1c0f0a", "#7a200a", "#ff7a2a") + "</defs>" + _clip("c", _r(7, 0, 82, 82, 14, "#000000"), _r(5, -2, 86, 54, 0, "url(#a)") + _c(48, 47, 17, core) + _p("M5 52V36l12-10 13 17 9 9ZM91 52V30l-13-8-12 20-11 10Z", "#322920") + _p("M17 26l6 8-4 6M78 22l-4 10 4 6", "none", hot, 3.5)
            + _r(5, 52, 86, 32, 0, black) + _p("M5 60l20-5 12 9 18-8 14 9 22-7M25 55l-4 13 14 16M55 56l4 14-9 14M69 65l5 19", "none", hot, 4.5) + _p("M37 64l3 20", "none", core, 3)) + _r(7, 0, 82, 82, 14, "none", "#8a7a68", 5) + _p("M20 0h20", "none", "#d8c8b4", 3.5))
    return menu, show


def halloween() -> tuple[str, str]:
    ink, bone, glow = "#1c1226", "#f3e7d8", "#ffd86b"
    body = "M48-3c21 0 32 15 32 36v45c0 7-7 8-10 2-4-6-9-6-12 0-4 7-14 7-18 0-3-6-9-6-12 0-4 7-12 5-12-3V33C16 12 27-3 48-3Z"
    menu = (_p(body, bone, ink, 4.5) + _p("M16 48C5 48 1 55 3 63c7 2 12-1 13-5ZM80 48c11 0 15 7 13 15-7 2-12-1-13-5Z", bone, ink, 4) + '<ellipse cx="37" cy="29" rx="6" ry="8.5" fill="#1c1226"/><ellipse cx="59" cy="29" rx="6" ry="8.5" fill="#1c1226"/>'
            + _c(39, 26, 2.2, "#ffffff") + _c(61, 26, 2.2, "#ffffff") + '<ellipse cx="48" cy="47" rx="6.5" ry="7.5" fill="#1c1226"/>' + _p("M43 50c2-3 8-3 10 0 0 3-2 5-5 5s-5-2-5-5Z", "#d8484c") + _c(27, 41, 4.5, "#f78c3c", more='fill-opacity=".75"') + _c(69, 41, 4.5, "#f78c3c", more='fill-opacity=".75"')
            + _p("M26 21c2-8 6-13 12-16", "none", "#ffffff", 4))
    house = "M27 84V50h-6l12-15 5 5V24h-4L46 8l12 16h-4v14l6-6 14 18h-6v34Z"
    show = (_c(48, 40, 42, "#3a2b4d", "#8f6fc9", 5) + _c(56, 31, 25, glow) + _c(63, 24, 4, "#efc04f") + _c(50, 39, 3, "#efc04f") + _clip("c", _c(48, 40, 39.5, "#000000"), _p("M0 90V73c26-9 66-9 96 0v17Z", ink) + _p(house, ink, ink, 2))
            + _r(42.500, 27, 7, 9, 2, "#f78c3c") + _r(34, 52, 8, 10, 2, "#f78c3c") + _r(53, 52, 8, 10, 2, "#f78c3c") + _p("M44 81V70q4-6 8 0v11Z", "#f78c3c") + _p("M14 27c4-4 6-3 8 1 2-4 5-5 8-1-3 0-5 1-8 6-3-5-5-6-8-6Z", ink, bone, 1.6))
    return menu, show


def noir() -> tuple[str, str]:
    paper, neon, steel = "#e9e4d6", "#ff4d5e", "#4a566d"
    crown = "M24 49C22 27 27 8 38 6c5-1 8 4 13 4s9-6 14-4c9 4 11 24 9 43Z"
    menu = (_p("M2 53c16 11 76 11 92 0 2 11-14 23-46 23S0 64 2 53Z", steel, paper, 3.5) + _p(crown, steel, paper, 3.5) + _p("M40 12c3 7 17 7 21 0", "none", paper, 3) + _p("M23.500 38c14 6 37 6 51 0l-.500 14c-14 6-36 6-50 0Z", neon) + _p("M63 41l8-14 5 2-6 15Z", paper) + _p("M12 62c20 9 52 9 72 0", "none", "#98a2b3", 3))
    slats = "".join(_r(12, y, 72, 5, 0, "#10141c") for y in (9, 19, 29, 39))
    show = ("<defs>" + _fade("a", "#f2ce6b", "#f0a63c", "#8c4a2a") + "</defs>" + _r(9, 1, 78, 78, 2, "url(#a)") + _c(64, 22, 9, "#fff3cf") + _p("M10 79V54h9V41h12v11h7V32h13v18h8v-6h9v12h8V46h11v33Z", "#10141c") + _p("M24 48v4M44 40v4M44 50v4M63 52v4", "none", "#f2ce6b", 3.5) + slats
            + _p("M77 9v44", "none", paper, 3) + _c(77, 56, 3.5, paper) + _r(9, 1, 78, 78, 2, "none", paper, 5.5) + _p("M4 83h88", "none", paper, 7) + _p("M52 64h16", "none", neon, 5))
    return menu, show


def redacted() -> tuple[str, str]:
    card, ink, red, line = "#dcbf86", "#1d1b18", "#c8352b", "#8a6f3f"
    tag = "M10 18 28-2h40l18 20v62q0 5-5 5H15q-5 0-5-5Z"
    menu = (_p(tag, card, line, 4) + _c(48, 10, 6, "#fffaf0", red, 4) + _p("M18 45q30-27 60 0-30 27-60 0Z", "#fffaf0", ink, 4.5) + _c(48, 44, 12.5, ink) + _c(44, 40, 3.6, "#fffaf0") + _p("M12 58 84 28", "none", red, 7) + _p("M22 73h30M60 73h13", "none", ink, 7))
    ufo = "M24 32c4-9 40-9 44 0 10 2 10 9-4 11-11 2-25 2-36 0-14-2-14-9-4-11Z"
    show = ('<g transform="rotate(-5 48 42)">' + _r(9, -1, 78, 85, 3, "#f4efe2", line, 3.5) + _r(16, 7, 64, 56, 1, "#5f7f86") + _p("M34 45h28l12 18H22Z", "#f3e6a4", more='fill-opacity=".85"') + _p("M16 63V53c13-8 23 2 34-2 11-5 19-5 30 0v12Z", "#22302c") + _p(ufo, "#2a2d30", "#f4efe2", 2.5)
            + _p("M35 28c1-11 21-11 22 0Z", "#b9d6d2", "#f4efe2", 2.5) + _p("M20 74h28M55 74h20", "none", ink, 7) + "</g>" + _c(50, 0, 6.5, red, "#7a1a14", 2.5) + _c(48, -2, 1.9, "#ffffff"))
    return menu, show


# --------------------------------------------------------------------- places
def koi() -> tuple[str, str]:
    white, orange, teal, pond = "#fdf6ec", "#ff6b3d", "#35c9b5", "#0f2a2d"
    fish = "M72 14C54-2 25 5 17 29c-7 21 5 42 25 48 3-7 0-11-6-14 8 2 13-1 14-7-10 1-19-6-18-17 1-12 13-18 23-12 9 6 21 3 24-6 0-2-3-5-7-7Z"
    menu = (_c(48, 42, 43, pond, teal, 4.5) + _p("M74 47c-1 9-6 17-14 21M64 38c1 5 0 10-4 14", "none", teal, 4) + _p(fish, white, "#0a1a1d", 3) + _p("M66 11c-8-6-19-6-27-2 1 9 9 13 17 13 4-2 8-6 10-11ZM19 25c-6 11-5 23 1 33 7-3 11-9 12-16 0-8-5-14-13-17Z", orange) + _c(69, 20, 3, "#0a1a1d")
            + _p("M41 28c-1 7 3 11 9 12 1-6-2-10-9-12Z", orange, "#0a1a1d", 2.5) + _p("M36 63c-3-1-6-2-9-5l15 19c1-6-1-11-6-14Z", orange))
    petal = "M48 58C38 48 37 30 48 14c11 16 10 34 0 44Z"
    show = (_p("M4 62c0-10 20-17 44-17s44 7 44 17-20 19-44 19S4 72 4 62Z", "#1f7a5c", "#0a1a1d", 3.5) + _p("M48 63 88 53M48 63 12 72M48 63l24 15", "none", teal, 3) + "".join(f'<g transform="rotate({a} 48 60)">{_p(petal, f, "#8c2f57", 2.8)}</g>' for a, f in ((-64, "#f58cab"), (64, "#f58cab"), (-34, "#ffb3c7"), (34, "#ffb3c7"), (0, "#ffe0e8")))
            + _c(48, 56, 6, "#ffd76a", "#8c2f57", 2.5))
    return menu, show


def styx() -> tuple[str, str]:
    clay, black, light = "#e8863a", "#120b08", "#ffd9a0"
    menu = (_p("M22 14C30-6 74-9 84 22c4 12 3 28-4 42l-9-7c5-12 5-23 0-32C64 13 44 9 33 18Z", "#b8431f", black, 3) + _p("M29 18l-5-9M40 12 38 1M52 10l2-11M64 14l6-9M73 22l9-5M77 33l10-1M77 46l9 3", "none", black, 3.5)
            + _p("M18 40c0-17 13-27 28-27s27 10 27 27c0 10-3 18-3 28 0 8 2 13 5 17H56L51 61l-5-12-6 7-2 24-9 5C19 72 18 57 18 40Z", clay, black, 4) + _p("M21 41c8-7 18-7 25 0-7 8-17 9-24 5ZM52 41c6-6 13-6 19-1-5 6-11 7-18 5Z", black) + _p("M46 14v26", "none", light, 3.5) + _p("M59 57c4 3 6 9 6 16", "none", light, 3))
    keys = "".join(f'<g transform="rotate({i * 30} 48 42)">{_p("M41 4.500h14v7h-7", "none", clay, 3)}</g>' for i in range(12))
    show = (_c(48, 42, 44, black, clay, 3.5) + keys + _c(48, 42, 30, clay) + _clip("c", _c(48, 42, 30, "#000000"), _c(48, 45, 12, light) + _r(14, 45, 68, 32, 0, black) + _p("M18 52c5-5 9-5 13 0s9 5 13 0 9-5 13 0 9 5 13 0 7-5 9-3M22 61c5-5 9-5 13 0s9 5 13 0 9-5 13 0 9 5 13 0", "none", clay, 3.5)
            + _p("M29 45c-4-9-3-18 0-26 4 8 4 17 1 26ZM67 45c-4-9-3-18 0-26 4 8 4 17 1 26Z", black, black, 3)))
    return menu, show


def cats() -> tuple[str, str]:
    fur, stripe, ink, cream = "#f39a3d", "#c9661c", "#3a1f10", "#fff0d8"
    head = "M12 47C10 28 9 10 14-1c9 2 17 7 23 13 7-2 15-2 22 0 6-6 14-11 23-13 5 11 4 29 2 48 1 21-14 36-36 36S11 68 12 47Z"
    menu = (_p(head, fur, ink, 4.5) + _p("M19 10c5 2 9 5 12 8-5 2-9 6-11 10-2-6-2-12-1-18ZM77 10c-5 2-9 5-12 8 5 2 9 6 11 10 2-6 2-12 1-18Z", "#f5b9a0") + _p("M48 12v14M38 14l3 11M58 14l-3 11M13 50l11 2M15 62l10-2M83 50l-11 2M81 62l-10-2", "none", stripe, 4.5)
            + _p("M34 62c0-8 6-11 14-11s14 3 14 11c0 9-7 14-14 14s-14-5-14-14Z", cream) + '<ellipse cx="33" cy="42" rx="7" ry="8" fill="#b9dc5a" stroke="#3a1f10" stroke-width="2.6"/><ellipse cx="63" cy="42" rx="7" ry="8" fill="#b9dc5a" stroke="#3a1f10" stroke-width="2.6"/>'
            + _p("M33 37v10M63 37v10", "none", ink, 4) + _p("M43 54h10l-5 6Z", "#e0705c", ink, 2) + _p("M48 60c-1 6-7 7-9 3M48 60c1 6 7 7 9 3", "none", ink, 3))
    show = ("<defs>" + _fade("a", "#6fb7d9", "#ffd9a8") + "</defs>" + _r(9, 0, 78, 74, 3, "url(#a)") + _c(68, 22, 9, "#fff3c4") + _p("M12 27c4-7 11-7 14-2 6-3 11 1 10 6H12Z", "#ffffff") + _p("M48 2v70M11 38h74", "none", "#8a5a33", 4) + _r(9, 0, 78, 74, 3, "none", "#8a5a33", 6)
            + _p("M30 73c-3-18 2-28 9-31-3-7-3-14-1-19 4 1 7 3 9 5h4c2-2 5-4 9-5 2 5 2 12-1 19 7 3 12 13 9 31Z", fur, ink, 3.5) + _p("M49 48v9M42 53l3 7M56 53l-3 7", "none", stripe, 3.5) + _p("M66 71c10 2 13 7 10 12-3 4-9 3-9-1", "none", ink, 9) + _p("M66 71c10 2 13 7 10 12-3 4-9 3-9-1", "none", fur, 4.5)
            + _r(3, 72, 90, 8, 3, "#b67d4a", ink, 3) + _p("M68 72c8 2 10 6 8 10", "none", fur, 4.5))
    return menu, show


def library() -> tuple[str, str]:
    paper, leather, gold, green = "#f6ead0", "#8a4a26", "#d9a441", "#2f6b4f"
    menu = (_p("M4 16c16-8 32-6 44 3 12-9 28-11 44-3v58c-16-7-32-5-44 4-12-9-28-11-44-4Z", leather, "#2c160b", 4) + _p("M11 13c13-5 27-3 37 5v52c-11-7-24-8-37-4ZM85 13c-13-5-27-3-37 5v52c11-7 24-8 37-4Z", paper, "#c9b48a", 2.5) + _p("M19 26c7-1 14 0 21 4M19 37c7-1 14 0 21 4M19 48c7-1 14 0 21 4M56 30c7-4 14-5 21-4M56 41c7-4 14-5 21-4", "none", "#9a7d52", 3.5)
            + _p("M58 11v36l6-6 7 4V8Z", "#b03a2e", "#5c1a14", 2.5) + _p("M48 18v54", "none", "#c9b48a", 3))
    land = "M25 18c9-7 17-3 16 4-1 5-8 5-9 11-1 6-7 5-10 0-3-6-2-11 3-15ZM50 27c5-7 17-5 20 3 3 9-3 11-6 19-3 7-9 6-10-1-1-5-7-13-4-21ZM32 47c6-1 9 4 6 9-3 4-9 0-6-9Z"
    show = (_p("M21-2C-3 18 1 61 34 69M34 69c8 2 17 1 24-2", "none", gold, 5.5) + _c(48, 34, 29, "#3f7fa0", "#2c160b", 3.5) + _p(land, "#d9c07a", "#8a6a35", 2) + _p("M30 20c5-6 11-9 18-9", "none", "#ffffff", 3.5, 'stroke-opacity=".7"') + _c(22, -1, 4.5, gold, "#2c160b", 2.5) + _p("M44 69h8v9h-8Z", gold, "#2c160b", 2.5)
            + _p("M22 87c1-8 10-10 26-10s25 2 26 10Z", leather, "#2c160b", 3.5) + _p("M29 82h38", "none", green, 3))
    return menu, show


def phosphor() -> tuple[str, str]:
    green, glass, case = "#4aff5c", "#061008", "#cbbf9d"
    dots = lambda cells, x, y, n, col: "".join(f'<rect x="{x + a * n}" y="{y + b * n}" width="{n - 1}" height="{n - 1}" fill="{col}"/>' for a, b in cells)  # noqa: E731
    menu = (_p("M12 6q0-7 7-7h58q7 0 7 7l7 70q0 8-8 8H13q-8 0-8-8Z", "#8f8468", "#2c2820", 3.5) + _r(15, 2, 66, 64, 9, "#2a2d27", case, 4.5) + dots(((0, 0), (1, 1), (2, 2), (3, 3), (2, 4), (1, 5), (0, 6)), 23, 13, 6, green) + dots(((0, 0), (1, 0), (2, 0), (3, 0)), 49, 49, 6, green))
    sky = [(a, 5 - h) for a, h in enumerate((1, 2, 3, 2, 1, 2, 3, 4, 3, 2)) if h]
    ground = [(a, 6) for a in range(10)] + [(a, 8) for a in range(0, 10, 2)] + [(a, 7) for a in (1, 4, 7)]
    show = (_r(5, -1, 86, 84, 15, case, "#2c2820", 3.5) + _r(13, 7, 70, 68, 12, glass, "#8f8468", 4) + dots([(6, 0), (7, 0), (6, 1), (7, 1), (1, 0), (3, 1)], 18, 12, 6, "#ffb52e") + dots(sky, 18, 18, 6, green) + dots(ground, 18, 18, 6, "#1f9a34") + _p("M22 14c3-2 7-3 12-3", "none", "#d4ffd4", 3, 'stroke-opacity=".6"'))
    return menu, show


def clinic() -> tuple[str, str]:
    glow, white, film = "#6fe3f0", "#eafcff", "#07222b"
    heart = "M48 83C20 62 5 46 6 26 7 10 19 0 32 1c7 0 13 4 16 11C51 5 57 1 64 1c13-1 25 9 26 25 1 20-14 36-42 57Z"
    menu = ("<defs>" + _fade("a", "#2a7f90", film) + "</defs>" + _p(heart, "url(#a)", glow, 5.5) + _p("M10 41h20l6-14 11 32 8-24 5 6h26", "none", white, 6))
    show = (_p("M48 66v15M30 84h36", "none", glow, 6) + _r(4, 1, 88, 65, 10, film, glow, 5.5) + _p("M14 20h68M14 34h68M14 48h68M30 11v45M48 11v45M66 11v45", "none", "#17505e", 2.4) + _p("M11 38h20l6-15 10 32 9-37 6 20h23", "none", white, 5.5) + _c(79, 14, 4.5, "#ff6a6a"))
    return menu, show


def riot() -> tuple[str, str]:
    cyan, pink, lime, night = "#08c7ff", "#ff4db8", "#79e981", "#0b1030"
    horn = "M18 32h16L66 9v60L34 48H18Z"
    menu = (_c(46, 42, 43, night, "#2a3a80", 3.5) + _p(horn, "none", pink, 11, 'stroke-opacity=".3"') + _p(horn, "#1c1440", pink, 5) + _p("M25 49l5 20h11l-4-18", "none", pink, 5) + _p("M75 30c5 5 5 13 0 18M82 22c9 9 9 25 0 34", "none", cyan, 5) + _p("M34 32v16", "none", lime, 5))
    lines = "M18 32h60M14 45h68M18 58h60M48 11c-13 14-13 54 0 68M48 11c13 14 13 54 0 68M31 15c-19 16-19 44 0 60M65 15c19 16 19 44 0 60"
    show = ("<defs>" + _fade("a", "#ffffff", "#8a6bff", "#257bff", round_=True) + "</defs>" + _p("M10 8l3 8 8 3-8 3-3 8-3-8-8-3 8-3ZM86 62l2.500 7 7 2.500-7 2.500-2.500 7-2.500-7-7-2.500 7-2.500Z", lime) + _p("M83 8l2 5 5 2-5 2-2 5-2-5-5-2 5-2Z", "#ffe14d") + _p("M48 11V-6", "none", cyan, 4.5) + _c(48, 45, 34, "url(#a)") + _p(lines, "none", night, 3) + _c(48, 45, 34, "none", pink, 4.5)
            + _p("M35 27l2.500 7 7 2.500-7 2.500-2.500 7-2.500-7-7-2.500 7-2.500Z", "#ffffff") + _r(41, 6, 14, 8, 2, "#ffe14d", night, 2.5))
    return menu, show


def aquarium() -> tuple[str, str]:
    sun, deep, foam, coral = "#ffc83d", "#0b3550", "#d8f6ff", "#ff7363"
    menu = (_p("M50 20V1h15", "none", deep, 10) + _p("M50 20V1h15", "none", sun, 5) + _p("M36 32V22q0-4 4-4h20q4 0 4 4v10Z", "#e8a21c", deep, 3.5) + _p("M12 40 2 27v42l10-13Z", coral, deep, 3.5) + _p("M11 49c0-14 14-20 37-20 26 0 43 8 43 21S74 71 48 71c-23 0-37-8-37-22Z", sun, deep, 4)
            + "".join(_c(x, 48, 7.5, "#7fd8f0", deep, 3.5) + _p(f"M{x - 3} 46q1-3 4-3", "none", "#ffffff", 2.4) for x in (33, 53, 73)) + _p("M16 60c18 7 46 8 66 0", "none", "#e8a21c", 3.5) + _c(20, 80, 4, "none", foam, 3) + _c(31, 85, 2.6, foam) + _c(12, 86, 2.4, foam))
    bowl = "M27 9h42c-1 5 1 8 6 12 13 10 16 25 10 41-3 9-10 19-19 21H30c-9-2-16-12-19-21C5 46 8 31 21 21c5-4 7-7 6-12Z"
    show = ("<defs>" + _fade("a", "#7fd8f0", "#1c7fa8") + "</defs>" + _clip("c", _p(bowl, "#000000"), _r(0, 0, 96, 90, 0, "#d8f6ff") + _p("M0 34c8-5 16-5 24 0s16 5 24 0 16-5 24 0 16 5 24 0v60H0Z", "url(#a)") + _p("M0 76c20-6 70-6 96 0v20H0Z", "#ffe0a0")
            + _p("M24 80c-6-10 4-14-1-26M31 80c4-8-3-12 1-20", "none", "#2f9a63", 5)) + _p("M36 56c6-11 22-12 31-3l10-8-2 11 2 11-10-7c-9 9-25 7-31-4Z", coral, deep, 3) + _c(45, 53, 2.8, deep) + _p("M55 48c3 5 3 11 0 16", "none", "#ffffff", 3) + _c(37, 42, 2.8, foam)
            + _p(bowl, "none", foam, 5) + _p("M25 8h46", "none", foam, 6))
    return menu, show


def balloons() -> tuple[str, str]:
    red, cream, gold, blue, ink = "#c8452f", "#ffe9c4", "#f2b84a", "#2f8f9d", "#3a1d16"
    bag = "M48-5C24-5 9 11 9 31c0 18 17 27 29 41h20c12-14 29-23 29-41C87 11 72-5 48-5Z"
    menu = (_p("M39 71l2 9M57 71l-2 9", "none", ink, 3) + _clip("c", _p(bag, "#000000"), _r(0, -6, 96, 90, 0, red) + _p("M48-6C32 4 27 24 34 50l6 24h16l6-24c7-26 2-46-14-56Z", gold) + _p("M48-6c-8 14-8 48-3 80h6c5-32 5-66-3-80Z", cream) + _r(0, 25, 96, 13, 0, blue) + _p("M4 31.500h88", "none", cream, 4, 'stroke-dasharray=".1 9"'))
            + _p(bag, "none", ink, 4) + _p("M37 79h22l-2 10H39Z", "#b9773f", ink, 3.5))
    arch = "M10 84V38C10 14 27 0 48 0s38 14 38 38v46Z"
    chimney = lambda x, y, k: _p(f"M{x - 9 * k} 86C{x - 8 * k} {y + 22 * k} {x - 5 * k} {y + 14 * k} {x - 5 * k} {y + 6 * k}h{10 * k}c0 {8 * k} {3 * k} {16 * k} {4 * k} {80 - y}Z", "#d98f5c", ink, 2.6) + _p(f"M{x - 8 * k} {y + 7 * k}C{x - 6 * k} {y - 3 * k} {x - 2 * k} {y - 8 * k} {x} {y - 8 * k}s{6 * k} {5 * k} {8 * k} {15 * k}Z", "#8a4a2e", ink, 2.6)  # noqa: E731
    show = ("<defs>" + _fade("a", "#4a4f96", "#e0708a", "#ffc98a") + "</defs>" + _p(arch, "url(#a)") + _clip("c", _p(arch, "#000000"), _c(62, 50, 13, "#fff0c0") + chimney(30, 46, 1.35) + chimney(50, 60, 1) + chimney(71, 56, 1.15) + _p("M0 80c30-6 70-6 96 0v12H0Z", "#6b3a2a"))
            + _p("M50 9c7 0 11 5 11 10 0 5-5 8-8 12h-6c-3-4-8-7-8-12 0-5 4-10 11-10Z", red, ink, 2.6) + _p("M47 34h6v5h-6Z", "#b9773f", ink, 2) + _p(arch, "none", blue, 7) + _p(arch, "none", cream, 2.6, 'stroke-dasharray=".1 8"') + _p("M5 85h86", "none", blue, 6))
    return menu, show


_DRAWN: dict[str, Callable[[], tuple[str, str]]] = {f.__name__: f for f in (
    fumetti, cartoon, anime, shadow, fireworks, wildstyle, christmas, netrunner, flight, arcane, solarpunk, opera, blood, lava, halloween, noir, redacted, koi, styx, cats, library, phosphor, clinic, riot, aquarium, balloons)}


def emblem(look: str, what: str) -> str:
    """The body of an svg like those of the folders. ``what``: menu or show."""
    return _DRAWN[look]()[what == "show"]


def plain(what: str, tone: dict[str, str]) -> str:
    """For the rices that are not drawn: four tiles, and a screen, in the colours of the palette."""
    if what == "menu":
        return "".join(_r(x, y, 38, 38, 10, tone[k]) for x, y, k in ((7, 1, "accent"), (51, 1, "accent2"), (7, 45, "blue"), (51, 45, "magenta")))
    return (_r(5, 3, 86, 60, 11, tone["accent"]) + _r(13, 11, 70, 44, 5, tone["bg"]) + _c(66, 25, 6, tone["accent2"]) + _p("M13 55V44l15-14 15 13 10-8 30 20Z", tone["accent"], more='fill-opacity=".75"') + _p("M48 63v14M30 80h36", "none", tone["accent"], 8))
