"""Things that stand in more than one wallpaper: a ridge, stars, a bare tree, a bird, a cloud, rain on the glass."""

from __future__ import annotations

import math
import re
from typing import Callable, Iterator

from .ink import TAU, Ink

Point = tuple[float, float]
# Capitals made of single strokes, one high and about 0.6 wide: for neon, stamps and stencils. A drawing never needs a font.
LETTER = {
    "A": "M0 1L.3 0L.6 1M.1 .66L.5 .66", "B": "M0 0L0 1L.3 1C.66 1 .66 .5 .3 .5L0 .5M0 0L.27 0C.6 0 .6 .5 .27 .5", "C": "M.58 .18C.45 -.06 0 -.1 0 .5C0 1.1 .45 1.06 .58 .82", "D": "M0 0L0 1L.22 1C.72 1 .72 0 .22 0Z",
    "E": "M.55 0L0 0L0 1L.55 1M0 .5L.45 .5", "F": "M.55 0L0 0L0 1M0 .5L.45 .5", "G": "M.58 .18C.45 -.06 0 -.1 0 .5C0 1.1 .6 1.1 .6 .55L.34 .55", "H": "M0 0L0 1M.6 0L.6 1M0 .5L.6 .5", "I": "M.3 0L.3 1", "J": "M.5 0L.5 .7C.5 1.08 .02 1.08 0 .72",
    "K": "M0 0L0 1M.56 0L0 .58M.18 .42L.6 1", "L": "M0 0L0 1L.55 1", "M": "M0 1L0 0L.33 .6L.66 0L.66 1", "N": "M0 1L0 0L.6 1L.6 0", "O": "M.3 0C.72 0 .72 1 .3 1C-.12 1 -.12 0 .3 0", "P": "M0 1L0 0L.3 0C.66 0 .66 .54 .3 .54L0 .54",
    "Q": "M.3 0C.72 0 .72 1 .3 1C-.12 1 -.12 0 .3 0M.38 .7L.62 1.04", "R": "M0 1L0 0L.3 0C.66 0 .66 .52 .3 .52L0 .52M.3 .52L.6 1", "S": "M.55 .16C.42 -.06 .02 -.06 .03 .25C.04 .56 .57 .44 .57 .75C.57 1.06 .12 1.06 0 .82", "T": "M0 0L.6 0M.3 0L.3 1",
    "U": "M0 0L0 .66C0 1.11 .6 1.11 .6 .66L.6 0", "V": "M0 0L.3 1L.6 0", "W": "M0 0L.16 1L.36 .35L.56 1L.72 0", "X": "M0 0L.6 1M.6 0L0 1", "Y": "M0 0L.3 .5L.6 0M.3 .5L.3 1", "Z": "M0 0L.6 0L0 1L.6 1",
    "0": "M.3 0C.68 0 .68 1 .3 1C-.08 1 -.08 0 .3 0", "1": "M.1 .2L.34 0L.34 1", "2": "M.02 .24C.06 -.08 .56 -.08 .56 .27C.56 .5 .2 .7 0 1L.6 1", "3": "M.03 .14C.2 -.08 .56 -.02 .55 .25C.54 .45 .4 .48 .24 .48C.42 .48 .59 .54 .59 .75C.58 1.06 .14 1.06 0 .84",
    "4": "M.44 1L.44 0L0 .68L.6 .68", "5": "M.54 0L.08 0L.04 .46C.24 .32 .58 .38 .58 .68C.58 1.06 .14 1.06 0 .85", "6": "M.5 .06C.2 .06 .02 .4 .02 .68C.04 1.1 .58 1.1 .58 .68C.58 .34 .1 .34 .03 .66", "7": "M0 0L.58 0L.2 1", "8": "M.3 0C.6 0 .6 .47 .3 .47C0 .47 0 0 .3 0M.3 .47C.68 .47 .68 1 .3 1C-.08 1 -.08 .47 .3 .47",
    "9": "M.1 .94C.4 .94 .58 .6 .58 .32C.56 -.1 .02 -.1 .02 .32C.02 .66 .5 .66 .57 .34", "-": "M.08 .52L.5 .52", ".": "M.1 .96L.12 1", "?": "M.03 .22C.08 -.08 .58 -.06 .56 .27C.54 .5 .28 .46 .28 .72M.28 .96L.28 1", "!": "M.2 0L.2 .68M.2 .95L.2 1", "/": "M.5 0L.05 1", "&": "M.62 1L.12 .3C-.02 .02 .4 -.1 .4 .2C.4 .42 0 .46 0 .76C0 1.1 .5 1.08 .58 .56",
}


def ridge(roll: Callable[[], float], x0: float, x1: float, y0: float, y1: float, amp: float, rough: float = 0.52, n: int = 7) -> list[Point]:
    """A line of hills from (x0, y0) to (x1, y1): halved again and again, each time a little off."""
    ys = [y0, y1]
    for _ in range(n):
        out = []
        for a, b in zip(ys, ys[1:]):
            out += [a, (a + b) / 2 + (roll() - 0.5) * amp]
        ys = [*out, ys[-1]]
        amp *= rough
    return [(x0 + (x1 - x0) * i / (len(ys) - 1), y) for i, y in enumerate(ys)]


def land(k: Ink, line: list[Point], floor: float) -> Ink:
    """The ground under a ridge, as a path."""
    return k.poly((line[0][0], floor), *line, (line[-1][0], floor))


def stars(k: Ink, roll: Callable[[], float], n: int, w: float, h: float, s: float, col: str) -> None:
    for _ in range(n):
        x, y, q = roll() * w, roll() * h, roll()
        k.dot(x, y, s * (0.0006 + 0.0018 * q ** 5)).fill(col, 0.25 + 0.7 * roll())


def bat(k: Ink, x: float, y: float, r: float, col: str, turn: float = 0.0) -> None:
    with k.at(x, y, r, turn=turn):
        k.svg("M0 -.16L.07 -.3L.1 -.14C.3 -.34 .6 -.42 1 -.3C.84 -.18 .8 -.02 .8 .1C.66 -.02 .5 0 .42 .16C.32 .06 .2 .1 .12 .26L0 .4L-.12 .26C-.2 .1 -.32 .06 -.42 .16C-.5 0 -.66 -.02 -.8 .1C-.8 -.02 -.84 -.18 -1 -.3C-.6 -.42 -.3 -.34 -.1 -.14L-.07 -.3Z").fill(col)


def bird(k: Ink, x: float, y: float, r: float, col: str, flap: float = 0.4) -> None:
    with k.at(x, y, r):
        k.svg(f"M-1 {-flap}C-.6 {-flap - .2} -.2 -.1 0 .1C.2 -.1 .6 {-flap - .2} 1 {-flap}C.6 {-flap + .06} .3 .05 0 .34C-.3 .05 -.6 {-flap + .06} -1 {-flap}Z").fill(col)


def branches(roll: Callable[[], float], x: float, y: float, far: float, a: float, wide: float, deep: int = 7) -> Iterator[tuple[float, float, float, float, float]]:
    """A bare tree: (x0, y0, x1, y1, width) of every piece."""
    if deep == 0 or far < 0.5:
        return
    x1, y1 = x + math.cos(a) * far, y + math.sin(a) * far
    yield x, y, x1, y1, wide
    for side in (-1, 1) if roll() < 0.86 else (0,):
        yield from branches(roll, x1, y1, far * (0.66 + roll() * 0.2), a + side * (0.22 + roll() * 0.5), wide * 0.66, deep - 1)


def tree(k: Ink, roll: Callable[[], float], x: float, y: float, far: float, col: str, wide: float, a: float = -math.pi / 2, deep: int = 8) -> list[Point]:
    """Draws a bare tree and says where its twigs end, for leaves, blossom or lanterns."""
    k.round()
    ends = []
    for x0, y0, x1, y1, w in branches(roll, x, y, far, a, wide, deep):
        k.line(x0, y0, x1, y1).stroke(col, max(w, wide * 0.05))
        if w < wide * 0.14:
            ends.append((x1, y1))
    return ends


def cloud(k: Ink, roll: Callable[[], float], x: float, y: float, r: float, col: str, a: float = 1.0, flat: float = 0.42, n: int = 9) -> None:
    """Puffs on a flat floor."""
    for i in range(n):
        q = i / (n - 1) * 2 - 1
        b = r * (0.24 + 0.3 * (1 - q * q)) * (0.75 + roll() * 0.5)
        k.oval(x + q * r, y - b * flat, b, b * (flat + 0.3))
    k.fill(col, a)


def mist(k: Ink, x: float, y: float, rx: float, ry: float, col: str, a: float) -> None:
    """A soft bank of fog."""
    with k.at(x, y, 1, ry / rx):
        k.glow(0, 0, rx, col, a)


def rain(k: Ink, roll: Callable[[], float], n: int, w: float, h: float, s: float, col: str, a: float = 0.3, lean: float = 0.18) -> None:
    k.round()
    for _ in range(n):
        x, y, q = roll() * w * 1.1, roll() * h, 0.4 + roll() * 0.9
        d = s * 0.045 * q
        k.line(x, y, x - d * lean, y + d).stroke(col, s * 0.0011 * q, a * (0.35 + 0.65 * roll()))


def wave(x0: float, x1: float, y: float, amp: float, long: float, at: float = 0.0, n: int = 90) -> list[Point]:
    return [(x0 + (x1 - x0) * i / n, y + math.sin(((x1 - x0) * i / n / long + at) * TAU) * amp) for i in range(n + 1)]


def words(text: str, high: float, x: float = 0.0, y: float = 0.0, gap: float = 0.28) -> tuple[str, float]:
    """A line of capitals as a path whose top left corner is (x, y), and how long it is. For Ink and for SVG files."""
    out, at = [], x
    for ch in text:
        d = LETTER.get(ch, "")
        nums = re.findall(r"[MLCQZ]|-?\d*\.?\d+", d)
        wide, piece, even = 0.0, [], True
        for q in nums:
            if q in "MLCQZ":
                piece.append(q)
                even = True
                continue
            v = float(q)
            if even:
                wide = max(wide, v)
            piece.append(f"{(at + v * high if even else y + v * high):.2f}")
            even = not even
        out.append(" ".join(piece))
        at += ((wide if ch not in "I1." else {"I": 0.6, "1": 0.45, ".": 0.2}[ch]) + gap) * high if d else 0.55 * high
    return "".join(out), at - gap * high - x


def pixels(rows: str, x: float, y: float, u: float, on: str = "#") -> str:
    """A picture made of squares, as a path: rows of characters with a slash between them. For Ink and for SVG files."""
    out = []
    for j, row in enumerate(rows.split("/")):
        i = 0
        while i < len(row):
            if row[i] != on:
                i += 1
                continue
            a = i
            while i < len(row) and row[i] == on:
                i += 1
            x0, x1, y0, y1 = x + a * u, x + i * u, y + j * u, y + (j + 1) * u
            out.append(f"M{x0:.2f} {y0:.2f}L{x1:.2f} {y0:.2f}L{x1:.2f} {y1:.2f}L{x0:.2f} {y1:.2f}Z")
    return "".join(out)


# Capitals five squares high: the rows of every letter, as numbers of three or five bits
_DOTS = {"A": "25755", "B": "65656", "C": "34443", "D": "65556", "E": "74647", "F": "74644", "G": "34553", "H": "55755", "I": "72227", "J": "11152", "K": "55655", "L": "44447", "M": "57755", "N": "65555", "O": "25552", "P": "65644", "Q": "25563", "R": "65655", "S": "34216",
         "T": "72222", "U": "55557", "V": "55552", "W": "55775", "X": "55255", "Y": "55222", "Z": "71247", "0": "75557", "1": "26227", "2": "61247", "3": "61216", "4": "55711", "5": "74616", "6": "34757", "7": "71122", "8": "75757", "9": "75716", ".": "00002", "?": "61202", "!": "22202",
         ">": "42124", "_": "00007", "-": "00700", ":": "02020", "=": "07070", "*": "05250", "/": "11244", "%": "51245", "'": "22000", ",": "00024", "+": "02720", "(": "12221", ")": "42224", "$": "36763", "#": "57575", "@": "75547"}


def dots(text: str, x: float, y: float, u: float) -> tuple[str, float]:
    """A line of text in squares, four of them to a letter, and how long it is."""
    rows = ["".join(format(int(_DOTS[ch][j]), "03b") + "0" if ch in _DOTS else "0000" for ch in text) for j in range(5)]
    return pixels("/".join(rows), x, y, u, "1"), (len(text) * 4 - 1) * u
