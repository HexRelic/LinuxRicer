"""What a drawn look is made of.

A look is one class in ``looks/``: its colours, how the parts of a window are
drawn, its frames, folders, app icons, prompt, tmux bar, launcher and lock
screen. The modules next to this one (css.py, icons.py, apps.py, plates.py,
lines.py, borders.py, screens.py) know the toolkits and ask the look for what
goes into them. So a new look is a new file, and nothing else has to know it.

Everything in this class has an answer that works. A look replaces what it has
its own idea about.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any, Callable, NamedTuple

from ...core import color as C

Parts = dict[str, str]
Tones = dict[str, str]
NOISES = ("SBAM!", "SDENG!", "CRASH!")


def narrator() -> str:
    """The caption of the fumetti prompt speaks your language, if that is Italian."""
    lang = os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG") or ""
    return "Intanto, in" if lang.lower().startswith("it") else "Meanwhile, in"


# ------------------------------------------------------------- terminal things
@dataclass(frozen=True)
class Bit:
    """A piece of a prompt. ``text`` may hold {dir}, {user}, {branch}, {code} and {n}, the number of the command."""
    text: str
    fg: str = "fg"
    bg: str = ""
    bold: bool = False


@dataclass(frozen=True)
class Prompt:
    top: list[Bit]
    git: list[Bit]  # only inside a repository
    good: list[Bit]  # before what you type, after a command that worked
    bad: list[Bit]
    right: list[Bit] = field(default_factory=list)  # at the right, after one that didn't


@dataclass(frozen=True)
class Cell:
    """A piece of the tmux bar. No ``bg``: words on the bar itself. Without words it is a stripe, as wide as its own edge.
    What the text may hold is in lines.WORDS."""
    text: str
    fg: str
    bg: str = ""
    bold: bool = False


@dataclass(frozen=True)
class Bar:
    bg: str
    fg: str
    edge: str  # how the pieces end: one of lines.EDGES
    left: list[Cell]
    right: list[Cell]
    tab: list[Cell]  # another window
    here: list[Cell]  # the one you are in
    prefix: Cell  # while tmux waits for a key
    between: str = ""  # windows
    apart: bool = False  # each piece is an island


@dataclass(frozen=True)
class Letters:
    """What the look draws with in programs that only have letters. Each is one column wide in any font, and none is an emoji."""
    frame: str = "╭─╮│╯─╰│"  # around a pane, clockwise from the top left corner
    keys: str = "✕□-"  # close, enlarge, put away
    states: str = "▲●✓○×"  # needs you, works, is done, rests, went wrong
    here: str = "›"  # before what is chosen
    dot: str = "•"
    scroll: str = "█│"  # the handle, and what it runs on
    folder: str = ""  # of a Nerd Font; "" is the one the program has


# -------------------------------------------------------------------- pictures
class Cut(NamedTuple):
    """How far in from each side a frame stops stretching, and how far in the content starts."""
    slices: tuple[int, int, int, int]  # top, right, bottom, left
    pad: tuple[int, int, int, int]


class Nine(NamedTuple):
    """A picture with a border: its corners stay, its sides repeat or stretch. Drawn at twice its size."""
    png: bytes
    slices: tuple[int, int, int, int]  # in the picture, which is twice as large
    wide: tuple[int, int, int, int]  # on the screen
    sides: str = "stretch"  # or round


class Strip(NamedTuple):
    """A picture that repeats along the lower edge of a title bar. Drawn at twice its size."""
    png: bytes
    w: int
    h: int


@dataclass(frozen=True)
class Key:
    """A button in a title bar (keys.py): a shape, and what makes it that thing."""
    shape: str  # one of keys.SHAPES
    wide: str = ""  # for the path bar and double buttons, if not the same
    trim: str = ""  # see keys._details
    line: str = ""  # a tone; "" is the line of a plain button
    weight: float = 1.5
    shadow: str = ""  # a tone: a hard one below it
    nudge: tuple[float, float] = (0, 0)  # where the middle of the shape is not the middle of the box
    face: int = 0  # which colour of a gradient its face has
    field: str = ""  # a tone: what the path bar is filled with; "" is what a field has


@dataclass(frozen=True)
class Hand:
    """How the symbols of a title bar and a side bar are written (symbols.py)."""
    way: str = "plain"  # one of symbols.WAYS
    w: float = 1.7
    round: bool = True  # the ends of a line
    lens: str = "round"  # of the magnifier
    bars: str = "even"  # the three lines of the menu
    tip: str = "chevron"  # back and forward
    dot: str = "round"


class Look:
    """See above. ``t`` is always the result of drawn.tones(): the roles of the palette and the colours the look added."""

    id = ""
    name = ""  # in the lists of choices
    home = late = ""  # the palette it was painted for, and the one of its other half

    # ---------------------------------------------------------------- colours
    def tones(self, t: Tones, c: dict[str, str], dark: bool) -> None:
        """Adds the colours the look is drawn with, by what they are in the picture."""

    # ---------------------------------------------------------------- windows
    parts: Parts = {}
    parts4: Parts = {}  # after ``parts``, for programs that can read pictures out of a style sheet (GTK 4)
    more4 = ""  # what only GTK 4 has room for
    title_size = 1.1
    strip_tone = "bg_alt"  # the bars above and below a list
    slap = 0.0  # Obsidian: how much of the hard shadow of a sticker
    under = 8  # Waybar: room for what hangs below

    def pictures(self, t: Tones) -> dict[str, str]:
        """{name: url(…)} for the parts."""
        return {}

    def window(self, t: Tones) -> Nine | None:
        """The frame around a window. None: the part called window says all there is."""
        return None

    inset: tuple[float, float, float, float] = (0, 0, 0, 0)  # how wide that frame is. The window covers whatever is drawn further in

    def strip(self, t: Tones) -> Strip | None:
        """What hangs from a title bar."""
        return None

    def control(self, t: Tones, name: str, over: bool = False) -> bytes | None:
        """The button that closes (min, max) a window, as a picture of 2 x ``knob`` pixels."""
        return None

    knob = 22

    key = Key("disc")
    hand = Hand()
    letters = Letters()

    # ------------------------------------------------------------------ GTK 3
    disc = 25  # pixels: the round picture in the middle of a window button

    def gtk3(self, p: Parts, t: Tones) -> None:
        """GTK 3 can't have pictures, so a part may need other words there."""

    def faces(self, t: Tones, disc: Callable[..., str]) -> tuple[dict[str, str], str]:
        """The buttons of a window ("" for all, ".close", ".maximize", ".minimize", ":hover") and the colour of their signs."""
        return {"": disc(t["surface"], t["border"]), ".close": disc(t["red"]) + f" color: {t['red_fg']};",
                ":hover": disc(t["accent"]) + f" color: {t['accent_fg']};"}, t["fg"]

    def frame3(self, t: Tones) -> tuple[str, int]:
        """The edge of a window as shadows (one without blur is a line), and the radius of its corners."""
        return f"0 0 0 1px {t['border']}, 0 10px 26px alpha(#000000, 0.4)", 10

    # ----------------------------------------------- frames of plain programs
    # line: outline. wide: its width. big, small: corners. hot, on_hot: what is chosen. paper: menus. bar: the top bar, the dock.
    # on, on_on: switched on. box: corners of cards. tile: of an app in the grid. pill: of round buttons.
    shape: dict[str, Any] = {}
    wall = "bg"  # behind the overview of GNOME
    head = ""  # the colour of a title bar where it can only be flat; "" is that of the bar

    # ------------------------------------------------------ GNOME Shell: plates
    cuts: tuple[Cut, Cut] = (Cut((16, 16, 16, 16), (12, 12, 12, 12)), Cut((12, 12, 12, 12), (0, 0, 0, 0)))  # menus; bars

    def plate(self, t: Tones, fill: str, bar: bool) -> str:
        """The inside of an SVG of 120 x 120: what menus, or bars and the dock, are painted on."""
        return f'<path d="M0 0H120V120H0Z" fill="{fill}"/>'

    # ------------------------------------------------------------------ icons
    keep: frozenset[str] = frozenset()  # colours of ``home`` that no palette changes: brass is brass, gingerbread is brown
    sticker = False  # dark lines: on something dark an app icon needs a light edge

    def folder(self, what: str) -> str:
        """The inside of an SVG of 96 x 96 (it begins at y = -6), in the colours of ``home``."""
        raise NotImplementedError

    def app(self, cr: Any, s: Any, t: Callable[[str], str], seed: int) -> None:
        """Paints the logo ``s`` on 192 x 192. ``t`` turns a colour of ``home`` into that of the palette."""
        raise NotImplementedError

    # ------------------------------------------------------------------- words
    def prompt(self, nerd: bool) -> Prompt:
        raise NotImplementedError

    def bar(self, c: dict[str, str], t: Tones, dark: bool, on: Callable[[str], str]) -> Bar:
        """The tmux bar. ``on``: black or white, whichever can be read on a colour."""
        raise NotImplementedError

    tabs = "separator"  # Kitty's tab bar, one of its own styles
    motion = "smooth"  # how windows move in Hyprland, one of the choices there

    # --------------------------------------------------------------- launchers
    ask = "search…"  # what Rofi says before you type
    rofi_size = 20
    rofi_head = "text-color: $accent;"  # the title, the field and the chosen row; $line, $paper, $dim and every tone
    rofi_field = "border: 1px; border-color: $line; background-color: $bg;"
    rofi_on = ""

    def rofi_title(self) -> str:
        return self.name

    def lock(self, k: "Lock") -> list[str]:
        """The widgets of Hyprlock."""
        t = k.t
        return [k.label("$TIME", 120, k.rgb(t["fg"]), 0, 90, font=k.title), k.label(k.day, 20, k.rgb(t["accent"]), 0, 0, font=k.ui),
                k.field(0, -90, 340, 54, rounding=12, outer=k.line, inner=k.paper, font=k.ui)]

    # ------------------------------------------------------------------- Xfwm4
    known = ("close", "hide", "maximize", "maximize-toggled")

    def xfwm(self, b: Any, name: str, over: bool, down: bool) -> None:
        """A button of a title bar, painted with ``b`` (borders.Button)."""
        if name in self.known:
            b.disc({"close": "red", "hide": "yellow"}.get(name, "green"))
            if over or down:
                b.sign("bg", 2)
        else:
            b.sign("fg", 1.6)


@dataclass
class Lock:
    """What a lock screen is made of (modules/wayland.py has the building blocks)."""
    t: Tones
    c: dict[str, str]
    ui: str
    mono: str
    title: str
    line: str
    paper: str
    label: Callable[..., str]
    shape: Callable[..., str]
    field: Callable[..., str]
    day: str = 'cmd[update:60000] date +"%A, %d %B"'

    @staticmethod
    def rgb(col: str, a: float | None = None) -> str:
        return f"rgb({C.bare(col)})" if a is None else f"rgba({C.bare(col)}{round(a * 255):02x})"
