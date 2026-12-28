"""One small screen per app: what each target would look like in the rice.

Every target has a drawing here (tests/test_ui.py checks that). They follow
the options of the app, so a changed switch or slider can be seen at once.
"""

from __future__ import annotations

from copy import copy
from typing import Callable

from ..core import color as C
from ..core.state import DRAWN
from ..modules.cli import fcmgr_buttons, letters
from . import bowl
from .pen import Art, Box, Drawing, Gap, Live, Node, Pen, Pic, Text, col, row
from .pen import layout as measure
from .scene import Free, Kit
from .scene import kit as kit_for
from .skin import Skin

EM, U = 10.5, 0.8

# How much of the twelve columns a screen takes. Everything else takes four.
SPAN = {**dict.fromkeys(("tmux", "btop", "neovim", "vscode", "cava", "waybar", "openbar", "polybar", "xfce_panel", "zellij", "lazygit",
                         "yazi", "hyprland", "i3sway", "zed", "fcmgr", "tuios", "herdr", "thunderbird", "libreoffice"), 6), "dash_to_dock": 5, "plank": 5, "cursor_theme_gen": 3}

SCREENS: dict[str, Callable[[Kit], Node]] = {}


def screen(*ids: str):
    def keep(fn):
        for i in ids:
            SCREENS[i] = fn if len(ids) == 1 else (lambda k, i=i: fn(k, i))
        return fn
    return keep


def draw(mid: str, skin: Skin, w: float) -> Drawing:
    kit = kit_for(skin, EM, U)
    kit.width = w  # type: ignore[attr-defined]
    return Drawing(col(SCREENS[mid](kit), align="stretch"), w)


# ---------------------------------------------------------------- terminals
def _shell_line(k: Kit, cmd: str, mid: str = "", caret: bool = False) -> Node:
    return k.prompt(k.shell_preset(), cmd, 1, mid, caret=caret)


def _ls(k: Kit) -> Node:
    t = k.t
    return row(t("Rices", "bl", bold=True), t("Themes", "bl", bold=True), t("rice.toml"), t("run.sh", "gn"), gap=k.e(1.4))


def _log(k: Kit) -> Node:
    t = k.t
    return col(*(row(t(a, "yw"), t(b, grow=1), gap=k.e(0.7)) for a, b in (
        ("ac76d17", "Checks, repairs and undoes"), ("761aff9", "Bundled icons and fonts"), ("73d46f8", "Gaps that really apply"))))


def _tests(k: Kit) -> Node:
    return col(*(row(k.t("ok", "gn", bold=True), k.t(x), gap=k.e(0.7)) for x in ("164 tests", "packages", "bowl")))


def _tabs(k: Kit, style: str) -> Node | None:
    """Kitty's tab bar in the chosen style."""
    if style == "hidden":
        return None
    e = k.e(0.6)
    cut = {"powerline": lambda w, h: [(0, 0), (w - e, 0), (w, h / 2), (w - e, h), (0, h)],
           "slant": lambda w, h: [(0, 0), (w, 0), (w - e, h), (0, h)]}.get(style)
    out = []
    for i, name in enumerate(("1 rice", "2 logs", "3 ssh")):
        c = "ac" if not i else "sf"
        words = "on ac" if not i else "mu"
        bg = k.c(c)
        if style == "separator":
            bg, words = None, "ac" if not i else "mu"
        elif style == "fade":
            bg = [(0, (k.c(c), 0)), (0.2, k.c(c)), (0.8, k.c(c)), (1, (k.c(c), 0))]
        out.append(row(k.t(name, words, bold=not i, lh=1.8), pad=(0, k.e(1.1), 0, k.e(1.1)), bg=bg, cut=cut, r=99 if style == "round" else 0,
                       edges={"right": (1, k.c("bd"))} if style == "separator" else None))
    return row(*out, bg=k.c("bg2"), gap=k.e(0.2))


@screen("kitty", "alacritty", "ptyxis", "gnome_terminal", "xfce_terminal", "foot", "ghostty", "wezterm", "konsole", "tilix")
def terminal(k: Kit, mid: str) -> Node:
    line, top, e = lambda c, caret=False: _shell_line(k, c, mid, caret), None, k.e
    body: list[Node]
    title: str | None = "~/rice"
    foot = None
    if mid == "kitty":
        body, title, foot = [line("ls"), _ls(k), line("", True)], None, _tabs(k, k.skin_opt(mid, "tabs") or "powerline")
    elif mid == "alacritty":
        body = [line("git log"), _log(k)]
        title = None if k.skin_opt(mid, "decorations") == "None" else "Alacritty"
    elif mid in ("ptyxis", "gnome_terminal", "xfce_terminal"):
        body = [line("make test"), _tests(k)]
        title = {"ptyxis": "Ptyxis", "gnome_terminal": "Terminal", "xfce_terminal": "Xfce Terminal"}[mid]
        if mid == "xfce_terminal":
            top = row(*(k.t(x, "fg", 0.95, "ui") for x in ("File", "Edit", "View", "Tabs", "Help")), gap=e(1.1), pad=e(0.25, 1), bg=k.c("bg2"))
    elif mid == "foot":
        body, title = [line("ls"), _ls(k), line("git status"), k.t("nothing to commit", "mu")], None
    elif mid == "ghostty":
        body, title = [line("fastfetch"), k.fetch(0.92, "minimal")], "👻 ~/rice"
    elif mid == "wezterm":
        tabs = row(*(row(k.t(x, "on ac" if not i else "mu", 0.95, "ui"), pad=e(0.25, 1.1), bg=k.c("ac" if not i else "sf"), r=(5, 5, 0, 0))
                     for i, x in enumerate(("1: zsh", "2: nvim"))), k.t("+", "mu"), gap=e(0.3), pad=(e(0.4), e(0.6), 0, e(0.6)), bg=k.c("bg2"))
        body, title, top = [line("git log"), _log(k)], None, tabs
    elif mid == "konsole":
        body, title = [line("ls"), _ls(k), line("", True)], "~/rice : zsh, Konsole"
        foot = row(*(k.t(x, "ac" if not i else "mu", 0.95, "ui") for i, x in enumerate(("rice : zsh", "logs : journal"))), gap=e(1.6),
                   pad=e(0.35, 1), bg=k.c("bg2"))
    else:  # tilix: split panes
        op = k.skin_opt(mid, "opacity")
        panes = row(col(line("make"), _tests(k), gap=e(0.7), pad=e(1), grow=1), col(k.bars(16, 7), grow=1, edges={"left": (1, k.c("ac"))}),
                    align="stretch")
        return k.win(panes, line="ac", title=k.title("Tilix: 2 panes"), op=op)
    return k.term(*body, title=title, mid=mid, head=top, foot=foot)


def _skin_opt(self: Kit, mid: str, key: str):
    return self.k.opt(mid, key)


Kit.skin_opt = _skin_opt  # type: ignore[attr-defined]


# ------------------------------------------------------------------- shells
@screen("zsh", "ohmyzsh", "starship", "ohmyposh", "bash", "bashit", "fish")
def shell(k: Kit, mid: str) -> Node:
    t, o = k.t, k.skin_opt
    if mid == "zsh":
        first = k.prompt(o(mid, "prompt") or "none", "git", caret=False)
        body = [first if not isinstance(first, Box) or not first.col else first,
                row(t("❯", "gn"), t("git", "gn"), t("commit"), t('-m "new bowl"', "yw"),
                    t("--amend", "mu") if o(mid, "autosuggest") else None, k.caret(), gap=k.e(0.6))]
        return k.term(*body, title="zsh")
    if mid == "fish":
        return k.term(row(t("~/rice", "gn"), t("❯", "ac"), t("git", "bl"), t("commit", "cy"), t('"new bowl"', "yw"), k.caret(), gap=k.e(0.6)),
                      row(t("--amend", "ac"), t("--all", "ac"), t("--message", "ac"), gap=k.e(1.6)), title="fish")
    style = {"ohmyzsh": ("style", None), "starship": ("preset", None), "ohmyposh": ("style", None), "bash": ("style", None)}.get(mid)
    preset = o(mid, style[0]) if style else k.k.flavor if k.k.flavor in DRAWN else "minimal"
    cmd = {"ohmyzsh": "omz update", "starship": "cargo run", "ohmyposh": "npm start", "bash": "make", "bashit": "ls"}[mid]
    title = {"starship": None, "bash": "bash", "ohmyzsh": "Oh My Zsh", "ohmyposh": "Oh My Posh", "bashit": "Bash-it"}[mid]
    return k.term(k.prompt(preset, cmd), title=title)


# ------------------------------------------------------------ terminal apps
@screen("tmux")
def tmux(k: Kit) -> Node:
    bar, up = k.tmux(), k.skin_opt("tmux", "position") == "top"
    panes = row(col(k.prompt("minimal", "make"), _tests(k), gap=k.e(0.7), pad=k.e(1), grow=1),
                col(k.bars(18, 8), grow=1, edges={"left": (1, k.c("ac"))}, just="center"), align="stretch", grow=1)
    return k.win(bar if up else None, panes, None if up else bar, line="ac")


@screen("zellij")
def zellij(k: Kit) -> Node:
    e, t = k.e, k.t
    top = row(t("Zellij (rice)", "fg", bold=True), row(t("Tab #1", "on gn", bold=True), pad=e(0, 0.8), bg=k.c("gn")),
              row(t("Tab #2", "fg"), pad=e(0, 0.8), bg=k.c("sf")), gap=e(0.6), pad=e(0.2, 0.7), bg=k.c("bg2"))

    def pane(name, c, *kids):
        return Box(col(*kids, gap=e(0.4), line=(1, k.c(c)), r=e(0.4), pad=e(1, 0.9, 0.7, 0.9), grow=1),
                   grow=1, over=[(row(t(name, c), pad=e(0, 0.4), bg=k.c("bg")), e(0.9), -e(0.25))], align="stretch")
    keys = row(*(row(row(t(a, "on ac", bold=True), pad=e(0, 0.5), bg=k.c("ac")), row(t(b, "fg"), pad=e(0, 0.5), bg=k.c("sf")))
                 for a, b in (("Ctrl p", "PANE"), ("Ctrl t", "TAB"), ("Ctrl s", "SCROLL"))), gap=e(0.5), pad=e(0.25, 0.6), bg=k.c("bg2"), clip=True)
    body = row(pane("Pane #1", "gn", _shell_line(k, "ls"), _ls(k)), pane("Pane #2", "bd", _tests(k)), gap=e(0.5), pad=e(0.9, 0.6, 0.6, 0.6), align="stretch")
    return k.win(top, body, keys, line="ac")


@screen("fastfetch")
def fastfetch(k: Kit) -> Node:
    return k.term(k.fetch(logo=7))


@screen("neofetch")
def neofetch(k: Kit) -> Node:
    return k.term(k.fetch(layout="classic", logo=7), title="neofetch")


@screen("btop")
def btop(k: Kit) -> Node:
    e, t = k.e, k.t
    r = e(0.7) if k.skin_opt("btop", "rounded") else 0

    def box(name, c, *kids, grow=1, **kw):
        return Box(col(*kids, line=(1, k.c("bd")), r=r, pad=e(0.9, 0.8, 0.6, 0.8), grow=1, **kw), grow=grow, align="stretch",
                   over=[(row(t(name, c, bold=True), pad=e(0, 0.5), bg=k.c("bg")), e(1), -e(0.8))])
    cols = [k.c(x) for x in ("gn", "yw", "rd")]
    cores = [row(Box(t(f"C{i}", "mu"), w=e(2.4)), Live("load", h=e(0.7), grow=1, i=i, bg=k.c("sf"), colours=cols[:2]), h=e(1.7)) for i in range(6)]
    mem = [Box(t(n, "fg"), bg=[(0, C.mix(k.k.p.bg, k.c(c), 0.55)), (v, C.mix(k.k.p.bg, k.c(c), 0.55)), (v + 0.001, k.c("sf")), (1, k.c("sf"))],
               h=e(1.35), pad=e(0, 0.4)) for n, c, v in (("Used", "gn", 0.62), ("Cached", "yw", 0.34), ("Swap", "ac2", 0.18))]
    left = col(box("cpu", "ac", Live("graph", h=e(7.4), grow=1, colours=cols), grow=1), box("mem", "ac", *mem, grow=0, gap=e(0.35)),
               gap=e(0.9), grow=1.6)
    body = row(left, box("cores", "ac", *cores, grow=1), gap=e(0.8), pad=e(1.3, 1, 1, 1), align="stretch", h=e(19))
    return k.win(body, line="ac", op=0.8 if k.skin_opt("btop", "transparent") else 1)


def _lettered(k: Kit, frame: str, c: str, c2: str, *kids: Node, grow: float = 1, head: Node | None = None) -> Box:
    """A pane inside a frame of letters (drawn.look.Letters), from one colour to another."""
    n, high = k.t("0").w, k.e(1.3)

    def paint(pen: Pen, b: Box) -> None:
        cols, rows = max(3, round(b.pw / n)), max(3, round(b.ph / high))
        dx, dy = b.pw / cols, b.ph / rows

        def put(i: int, j: int, letter: str) -> None:
            words, w, h = measure(letter, k.k.font["mono"], k.em * k.k.size["mono"])
            pen.text(words, b.x + i * dx + (dx - w) / 2, b.y + j * dy + (dy - h) / 2, C.mix(c, c2, (i / cols + j / rows) / 2))
        for i in range(cols):
            put(i, 0, frame[0] if not i else frame[2] if i == cols - 1 else frame[1])
            put(i, rows - 1, frame[6] if not i else frame[4] if i == cols - 1 else frame[5])
        for j in range(1, rows - 1):
            put(0, j, frame[7])
            put(cols - 1, j, frame[3])
    return col(*kids, pad=(high * 1.15, n * 1.8), gap=k.e(0.2), grow=grow, shadow=paint, over=[(head, n * 2, 0)] if head else [])


@screen("yazi")
def yazi(k: Kit) -> Node:
    e, t, sign = k.e, k.t, letters(k.k.rice.style).folder
    soft = C.ensure_contrast(k.c("ac"), k.c("sf"), 4.5)

    def items(names, hot):
        out = []
        for i, (name, d) in enumerate(names):
            c = "fg" if i == hot else "ac" if d else "mu"
            mark = Box(t(sign, c), w=e(1.1)) if d and sign and k.k.symbols else k.i("folder" if d else "note", c, 1)
            out.append(row(mark, t(name, "ac" if d and i != hot else "fg", grow=1, bold=i == hot), gap=e(0.5), pad=e(0.1, 0.5), bg=k.c("sel") if i == hot else None))
        return out
    left = col(*items((("Music", 1), ("Rices", 1), ("Videos", 1)), 1), grow=1)
    mid = col(*items((("walls", 1), ("bowl.py", 0), ("rice.py", 0), ("notes.md", 0)), 2), grow=1.2, edges={"left": (1, k.c("bd")), "right": (1, k.c("bd"))},
              pad=e(0, 0.5))
    right = col(row(t("def ", "mg"), t("serve", "bl"), t("():")), row(t("    return ", "mg"), t("bowl")), t("# hot", "mu", italic=True), grow=1.3)
    foot = row(k.chip(t("NOR", "on ac", bold=True), "ac"), k.chip(t("1.2K", soft), "sf"), t("rice.py"), Gap(grow=1), k.chip(t("75%", soft), "sf"),
               k.chip(t("3/4", "on ac", bold=True), "ac"), gap=e(0.3), pad=e(0.1, 0.3))
    return k.win(row(t("~/Rices", "ac2", bold=True, grow=1), k.chip(t("1", "on ac", bold=True), "ac"), pad=e(0.4, 0.5, 0.1, 1)),
                 row(left, mid, right, gap=e(0.4), pad=e(0.5, 0.7, 0.9, 0.7), align="start"), foot, line="ac", op=1)


@screen("tuios")
def tuios(k: Kit) -> Node:
    e, t, own, kind = k.e, k.t, letters(k.k.rice.style), k.skin_opt("tuios", "border")
    frame = {"rounded": "╭─╮│╯─╰│", "normal": "┌─┐│┘─└│", "thick": "┏━┓┃┛━┗┃", "double": "╔═╗║╝═╚║"}.get(kind, own.frame)

    def pane(hot: bool, *kids: Node) -> Box:
        c = k.c("ac" if hot else "bd")
        dots = row(*(Box(w=e(0.55), h=e(0.55), r=99, bg=k.c(x)) for x in ("rd", "yw", "gn")), gap=e(0.35), pad=e(0.35, 0.4), bg=k.c("bg"))
        return _lettered(k, frame, c, k.c("ac2") if hot and k.skin_opt("tuios", "gradient") else c, *kids, head=dots)
    top = row(k.chip(t("TERMINAL", "on ac", bold=True), "ac", "bg2"), t("1", "ac", bold=True), t("2", "mu"), t("+", "mu"), Gap(grow=1),
              Live("clock", e(4), e(1.5), px=e(1), font=k.k.font["mono"], c=k.c("fg")), gap=e(0.9), pad=e(0.15, 0.6, 0.15, 0.2), bg=k.c("bg2"))

    def agent(sign: str, c: str, name: str) -> Node:
        return row(Box(t(sign, c, bold=True), w=e(1.6)), t(name))
    rail = col(t("agents", "mu"), agent(own.states[1], "ac2", "cook"), agent(own.states[0], "yw", "wash"), agent(own.states[2], "gn", "shop"), gap=e(0.15), pad=e(0.6, 0.8), w=e(8),
               edges={"left": (1, k.c("bd"))})
    body = row(pane(True, row(t("❯", "gn"), t("make"), gap=e(0.5)), t("ok 164 tests"), row(t("❯", "gn"), k.caret(), gap=e(0.5))), pane(False, t("12:04 up", "mu"), t("12:05 served", "mu")),
               gap=e(0.5), pad=e(0.6), grow=1, align="stretch")
    return k.win(top, row(body, rail, align="stretch"), line="ac", op=1)


@screen("herdr")
def herdr(k: Kit) -> Node:
    e, t = k.e, k.t
    quiet = C.ensure_contrast(k.c("mu"), k.c("bg2"), 4.5)

    def agent(c: str, name: str, what: str, hot: bool = False) -> Node:
        return col(row(Box(w=e(0.6), h=e(0.6), r=99, bg=k.c(c)), t(name, "fg", bold=hot), gap=e(0.6)), row(Gap(e(0.6)), t(what, "fg" if hot else quiet), gap=e(0.6)),
                   pad=e(0.2, 0.7), bg=k.c("sel") if hot else None)
    side = col(row(t("agents", quiet, bold=True), pad=e(0, 0.7)), agent("yw", "cook", "needs you", True), agent("ac2", "wash", "working"), agent("gn", "shop", "done"), w=e(10.5), pad=e(0.6, 0),
               gap=e(0.15), bg=k.c("bg2"))
    tabs = row(row(t("1 rice", "on ac", bold=True), pad=e(0.05, 0.9), bg=k.c("ac")), row(t("2 logs", "mu"), pad=e(0.05, 0.9)), t("+", "mu"), gap=e(0.3))
    ask = col(t("Which bowl should I use?", bold=True), row(t("❯ 1.", "ac", bold=True), t("the blue one"), gap=e(0.5)), row(t("  2."), t("the big one"), gap=e(0.5)), gap=e(0.15), pad=e(0.6, 0.8),
              line=(1, k.c("ac")), grow=1)
    logs = col(t("12:04 up", "mu"), t("12:05 served", "mu"), pad=e(0.6, 0.8), line=(1, k.c("bd")), grow=0.7)
    return k.win(row(side, col(tabs, row(ask, logs, gap=e(0.5), pad=e(0.5), align="stretch", grow=1), grow=1), align="stretch"), line="ac",
                 op=1 if k.skin_opt("herdr", "solid") else None)


@screen("eza")
def eza(k: Kit) -> Node:
    t = k.t
    n = t("0").w
    ink = {"d": "ac", "r": "yw", "w": "rd", "x": "gn", "l": "ac2"}

    def line(perms: str, size: str, grade: str, c: str, name: str, bold: bool = False, more: Node | None = None) -> Node:
        return row(row(*(t(x, ink.get(x, "mu")) for x in perms)), Box(t(size, grade), w=4.5 * n, just="end"), row(t(name, c, bold=bold), more, gap=n), gap=n)
    return k.term(_shell_line(k, "eza -l"),
                  col(line("drwxr-xr-x", "-", "mu", "ac", "Rices", True), line(".rw-r--r--", "2.1M", "yw", "yw", "bowl.png"), line(".rw-r--r--", "38M", "yw", "mg", "rice.flac"),
                      line(".rw-r--r--", "4.0k", "gn", "rd", "walls.zip"), line(".rwxr-xr-x", "812", "mu", "gn", "serve.sh", True),
                      line("lrwxrwxrwx", "-", "mu", "ac2", "now", more=row(t("->", "mu"), t("serve.sh", "gn", bold=True), gap=n))), title="eza")


@screen("micro")
def micro(k: Kit) -> Node:
    e, t = k.e, k.t
    foot = row(t("rice.py"), t("(5,12) | ft:python", C.ensure_contrast(k.c("mu"), k.c("bg2"), 4.5)), Gap(grow=1), t("Ctrl-g: help", "fg"), gap=e(0.7), pad=e(0.1, 0.6),
               bg=k.c("bg2"), clip=True)
    handle = col(*(t(letters(k.k.rice.style).scroll[0], "ac", lh=1.1) for _ in range(3)), pad=e(0.7, 0.3, 0, 0)) if k.skin_opt("micro", "lines") else None
    page = k.code(1)
    page.kids[5].bg = C.mix(k.k.p.bg, k.k.p.fg, 0.08)  # type: ignore[attr-defined]  # the line you are in is fainter here
    return k.win(row(page, handle, align="start"), foot, line="ac", title=k.title("micro"))


@screen("bat")
def bat(k: Kit) -> Node:
    return k.term(k.code(1), title="bat rice.py", pad=False)


@screen("lazygit")
def lazygit(k: Kit) -> Node:
    e, t = k.e, k.t

    def pane(name, hot, *kids, grow=1):
        c = "ac" if hot else "bd"
        return Box(col(*kids, line=(1, k.c(c)), r=e(0.5), pad=e(0.8, 0.7, 0.5, 0.7), grow=1), grow=grow, align="stretch",
                   over=[(row(t(name, "ac" if hot else "fg", bold=hot), pad=e(0, 0.3), bg=k.c("bg")), e(0.8), -e(0.75))])
    files = [row(t("M", "gn"), t("rice.py", grow=1), gap=e(0.6), bg=k.c("sel")), row(t("A", "gn"), t("walls.py"), gap=e(0.6)), row(t("?", "rd"), t("notes.md"), gap=e(0.6))]
    diff = [t("@@ -4,2 +4,2 @@", "cy"), t('-  accent = "#777777"', "rd"), t(f'+  accent = "{k.k.p.accent}"', "gn"), t("   bowl.serve()")]
    left = col(pane("Files", True, *files, grow=0), pane("Branches", False, row(t("*", "gn"), t("main"), gap=e(0.6)), grow=0), gap=e(1), grow=1)
    return k.win(row(left, pane("Diff", False, *diff, grow=1.5), gap=e(0.6), pad=e(1.1, 0.7, 0.7, 0.7), align="stretch"), line="ac")


@screen("fzf")
def fzf(k: Kit) -> Node:
    e, t = k.e, k.t
    names = [("src/rice.py", True), ("docs/rices.md", False), ("walls/rice-field.png", False)]
    rows = []
    for n, hot in names:
        a, b = n.split("rice", 1)
        rows.append(row(Box(t("▌" if hot else " ", "ac2"), w=e(0.8)), t(a), t("rice", "ac", bold=True), t(b, grow=1), bg=k.c("sel") if hot else None))
    ask = [row(t("❯", "ac", bold=True), t("rice"), k.caret(), gap=e(0.5)), t("3/128", "yw")]
    border = k.skin_opt("fzf", "border")
    inside = [*ask, *rows] if k.skin_opt("fzf", "reverse") else [*rows, *reversed(ask)]
    return k.term(col(*inside, line=(1, k.c("bd")) if border != "none" else None, r=e(0.5) if border == "rounded" else 0, pad=e(0.4, 0.6)), title="fzf")


@screen("cava")
def cava(k: Kit) -> Node:
    return k.win(k.bars(34, 9.4), line="ac")


@screen("fcmgr")
def fcmgr(window: Kit) -> Node:
    k = copy(window)  # fcmgr moves a colour away from the background until words in it can be read, so it isn't always the one of the rice
    k.k = copy(window.k)
    k.k.c = {**k.k.c, **{x: C.ensure_contrast(k.c(x), k.c("bg"), 4.5) for x in ("mu", "ac", "gn", "yw", "rd")}}
    e, t = k.e, k.t
    n = t("0").w  # the columns of a terminal
    wide = k.width > 70 * n
    shape = fcmgr_buttons(k.skin_opt("fcmgr", "buttons"), k.k.rice.style)
    r = 99 if shape == "round" else 0
    side, gap = (1.5 * n, 2 * n) if shape == "block" else (2 * n, n)  # half blocks leave half a letter free at both ends

    def cell(text, c, w, bold=False, just="start"):
        return Box(t(text, c, bold=bold), w=w * n, just=just)

    def pill(label, c="fg", bg="sf", key="", bold=False):
        full = bg in ("ac", "gn", "rd")
        return row(t(key, f"on {bg}" if full else "ac", bold=True) if key else None, t(label, f"on {bg}" if full else c, bold=bold),
                   gap=n, pad=(e(0.12), side), bg=k.c(bg) if bg else None, r=r)

    def pane(name, *kids, note="", grow=1.0):
        over = [(row(t(name, "ac", bold=True), pad=(0, n), bg=k.c("bg")), e(0.8), -e(0.75))]
        if note:
            over.append((row(t(note, "mu"), pad=(0, n), bg=k.c("bg")), -e(0.8), -e(0.75)))
        return Box(col(*kids, line=(1, k.c("bd")), pad=e(1, 0.5, 0.6, 0.5), gap=e(0.12), grow=1), grow=grow, align="stretch", over=over)

    def vm(name, sign, c, state, cpu, mem, hot=False):
        return row(t(name, bold=True, grow=1), cell(f"{sign} {state}", "fg" if hot else c, 13, hot), cell(cpu, "fg", 4, just="end") if wide else None,
                   cell(mem, "fg", 10, just="end"), pad=(e(0.12), 1.5 * n), bg=k.c("sel") if hot else None, r=r)
    head = row(t("NAME", "mu", bold=True, grow=1), cell("STATE", "mu", 13, True), cell("vCPU", "mu", 4, True, "end") if wide else None, cell("MEMORY", "mu", 10, True, "end"),
               pad=(0, 1.5 * n, e(0.3), 1.5 * n), edges={"bottom": (1, k.c("bd"))})
    vms = pane("MicroVMs", head, vm("devbox", "●", "gn", "RUNNING", "4", "4096 MiB"), vm("arch-lab", "○", "mu", "STOPPED", "2", "2048 MiB", True),
               vm("runner", "●", "gn", "RUNNING", "8", "8192 MiB"), vm("broken", "!", "yw", "INCOMPLETE", "-", "-"), note="4 configured", grow=1.9)
    facts = [row(cell(a, "mu", 9), t(b, grow=1)) for a, b in (("Guest OS", "arch"), ("Disk", "20 GiB"), ("Login", "dev"))]
    one = pane("Instance", col(row(t("arch-lab", "ac", bold=True)), row(pill("○ STOPPED")), *facts, gap=e(0.2), pad=(0, n)))
    tabs = row(*(pill(x, bg="sf" if i else "ac", bold=not i) for i, x in enumerate(("Instances", "New VM", "Health", "Activity", "Help"))), gap=gap,
               pad=e(0.7, 0.8, 0.55, 0.8), edges={"bottom": (1, k.c("bd"))}, clip=True)
    # A stopped machine is selected: it can be started and deleted, but nobody can log in to it
    keys = row(pill("Start", bg="gn", key="↵"), pill("S SSH", "mu", ""), pill("Logs", key="L"), pill("Configure", key="C") if wide else None, pill("Delete", bg="rd", key="D"),
               gap=gap, pad=e(0.1, 0.8, 0.7, 0.8), clip=True)
    return window.win(tabs, row(vms, one, gap=e(0.7), pad=e(1.2, 0.8, 0.7, 0.8), align="stretch"), keys, line="ac", op=1)


# ------------------------------------------------------------------ editors
def _status(k: Kit, mode: str, *mid: str, size: float = 1) -> Box:
    e, t = k.e, k.t
    return row(row(t(mode, "on ac", bold=True, lh=1.8), pad=e(0, 0.9), bg=k.c("ac")), *(row(t(x), pad=e(0, 0.9)) for x in mid[:-1]), Gap(grow=1),
               row(t(mid[-1]), pad=e(0, 0.9)), row(t("6:14", "on ac2", bold=True, lh=1.8), pad=e(0, 0.9), bg=k.c("ac2")), bg=k.c("sf"))


@screen("vim", "neovim")
def vim(k: Kit, mid: str) -> Node:
    e, t = k.e, k.t
    line = _status(k, "NORMAL" if mid == "vim" else "INSERT", "rice.py" if mid == "vim" else "main", "utf-8" if mid == "vim" else "python") \
        if k.skin_opt(mid, "statusline") else None
    op = min(k.k.op, 0.8) if k.skin_opt(mid, "transparent") else 1
    if mid == "vim":
        return k.win(k.code(1), line, line="ac", title=k.title("vim"), op=op)
    tree = col(t("rice", "ac", bold=True), *(row(t(n, "fg" if n == "rice.py" else "mu"), pad=(0, 0, 0, e(0.8)), bg=k.c("sel") if n == "rice.py" else None)
                                             for n in ("bowl.py", "rice.py", "wall.py")), w=e(9), pad=e(0.8), gap=e(0.25), bg=k.c("bg2"))
    return k.win(row(tree, k.code(1), align="stretch"), line, line="ac", title=k.title("nvim"), op=op)


@screen("vscode", "zed", "sourceview", "mdpad")
def editor(k: Kit, mid: str) -> Node:
    e, t = k.e, k.t
    if mid == "sourceview":
        return k.win(k.code(1), title=k.title("rice.py, Text Editor"), op=1)
    if mid == "mdpad":
        left = col(t("# Rice notes", "ac", bold=True), t("Pick **one** accent.", "fg"), t("- palette", "yw"), t("- fonts", "yw"), t("`make serve`", "gn"),
                   pad=e(1), gap=e(0.2), grow=1)
        right = col(t("Rice notes", "ac", 1.5, "ui", bold=True), row(t("Pick ", size=1.05, font="ui"), t("one", size=1.05, font="ui", bold=True), t(" accent.", size=1.05, font="ui")),
                    t("•  palette", size=1.05, font="ui"), t("•  fonts", size=1.05, font="ui"), pad=e(1), gap=e(0.2), grow=1, edges={"left": (1, k.c("bd"))})
        return k.win(row(left, right, align="stretch"), title=k.title("notes.md, mdpad"), op=1)
    tabs = row(*(row(t(n, "fg" if not i else "mu", 1, "ui"), pad=e(0.4, 1.2), bg=k.c("bg") if not i else None, edges={"top": (2, k.c("ac"))} if not i else None)
                 for i, n in enumerate(("rice.py", "bowl.py"))), bg=k.c("bg2"))
    if mid == "zed":
        tree = col(*(row(k.i("folder" if d else "code", "mu", 1), t(n, "fg" if hot else "mu", 1, "ui"), gap=e(0.5), pad=e(0.15, 0.6), r=4,
                         bg=k.c("sel") if hot else None) for n, d, hot in (("kitchen", 1, 0), ("bowl.py", 0, 0), ("rice.py", 0, 1), ("walls", 1, 0))),
                   w=e(10), pad=e(0.7, 0.4), bg=k.c("bg2"))
        foot = row(k.i("git", "mu", 1), t("main", "mu", 0.95, "ui"), Gap(grow=1), t("Python", "mu", 0.95, "ui"), gap=e(0.5), pad=e(0.25, 0.8), bg=k.c("bg2"))
        return k.win(row(tree, col(tabs, k.code(1), grow=1), align="stretch"), foot, title=k.title("rice, Zed"), op=1)
    rail = col(*(k.i(n, "ac" if not i else "mu", 1.55) for i, n in enumerate(("folder", "search", "git", "puzzle"))), align="center", bg=k.c("bg2"),
               w=e(3.6), pad=(e(1.1), 0), gap=e(1.3))
    foot = row(t("main", "on ac", 1, "ui"), Gap(grow=1), t("Python 3.14", "on ac", 1, "ui"), pad=e(0.15, 1), bg=k.c("ac"))
    return k.win(row(rail, col(tabs, k.code(1), grow=1), align="stretch"), foot, title=k.title("rice.py"), op=1)


@screen("obsidian", "joplin")
def notes(k: Kit, mid: str) -> Node:
    e = k.e

    def t(s, c="fg", size=1.05, **kw):
        return k.t(s, c, size, "ui", **kw)
    side = col(*(row(t(n, "fg" if n == "Ricing notes" else "mu"), pad=e(0.2, 0.7), r=k.r(0.5), bg=k.c("sel") if n == "Ricing notes" else None)
                 for n in ("Recipes", "Ricing notes", "Reading", "Inbox")), w=e(10), pad=e(1, 0.8), gap=e(0.25), bg=k.c("bg2"))

    def tick(name, done):
        box = Box(k.i("check", "on ac", 0.7) if done else None, w=e(0.95), h=e(0.95), r=3, just="center", bg=k.c("ac") if done else None,
                  line=None if done else (1.4, k.c("mu")))
        return row(box, t(name, "mu" if done else "fg", strike=done), gap=e(0.6))
    call = row(t("Undo is always one click away."), pad=e(0.45, 0.8), bg=(k.c("ac2"), 0.14), edges={"left": (e(0.3), k.c("ac2"))})
    note = col(t("Ricing notes", "ac", 1.6, bold=True, lh=1.25),
               row(t("Pick "), row(t("one accent"), bg=(k.c("yw"), 0.35)), t(" and let it "), t("do the work", "ac2", under=True), t(".")), Gap(h=e(0.5)), call,
               Gap(h=e(0.5)), tick("Palette", True), tick("Fonts", True), tick("Cursor", False), pad=e(1.1, 1.3), grow=1, clip=True)
    if mid == "obsidian":
        return k.win(row(side, note, align="stretch"), op=1)
    lst = col(*(row(t(n, "fg" if not i else "mu"), pad=e(0.45, 0.7), bg=k.c("sel") if not i else None, edges={"bottom": (1, k.c("bd"))})
                for i, n in enumerate(("Ricing notes", "Soup", "Books"))), w=e(8.5))
    return k.win(row(col(*(t(n, "mu") for n in ("Notebooks", "Rice", "Kitchen")), w=e(7.5), pad=e(0.9, 0.7), bg=k.c("bg2")), lst,
                     col(*note.kids[:3], *note.kids[5:8], pad=e(0.9), grow=1, clip=True, edges={"left": (1, k.c("bd"))}), align="stretch"),
                 title=k.title("Joplin"), op=1)


# --------------------------------------------------------- desktop and windows
def _switch(k: Kit, is_on: bool) -> Node:
    e = k.e
    return Free(e(3.4), e(1.9), (k.dress(Box(bg=k.c("ac" if is_on else "sf"), r=99), "on" if is_on else "off"), 0, 0, e(3.4), e(1.9)),
                (k.dress(Box(bg=k.c("on ac" if is_on else "fg"), r=99), "knob"), e(1.75 if is_on else 0.25), e(0.25), e(1.4), e(1.4)))


def _slider(k: Kit, v: float, w: float = 9) -> Node:
    e = k.e

    def draw(pen, x, y, ww, h):
        cy = y + h / 2
        pen.fill(x, cy - e(0.25), ww, e(0.5), k.c("sf"), 9)
        pen.fill(x, cy - e(0.25), ww * v, e(0.5), k.c("ac"), 9)
        pen.fill(x + ww * v - e(0.7), cy - e(0.7), e(1.4), e(1.4), k.c("fg"), 9)
    return Art(e(w), e(1.5), draw)


def _ui(k: Kit, s: str, c="fg", size: float = 1.05, **kw) -> Text:
    return k.t(s, c, size, "ui", **kw)


@screen("gtk_colors", "qt", "cosmic", "kde", "flatpak_apps")
def prefs(k: Kit, mid: str) -> Node:
    e = k.e
    name = {"gtk_colors": "Preferences", "qt": "Qt Settings", "cosmic": "COSMIC Settings", "kde": "System Settings", "flatpak_apps": "Any other app"}[mid]
    own = mid in ("gtk_colors", "flatpak_apps")
    rows = [row(_ui(k, "Night light"), Gap(grow=1), _switch(k, True)), row(_ui(k, "Volume"), Gap(grow=1), _slider(k, 0.6)),
            row(_ui(k, "Sound effects"), Gap(grow=1), _switch(k, False))]

    def button(s, hot, r):
        part = "main" if hot else "button"
        b = row(_ui(k, s, k.text_on(part) if own else "on ac" if hot else "fg"), pad=e(0.35, 1.3), r=r, bg=k.c("ac" if hot else "sf"),
                line=(1, k.c("bd")) if mid in ("qt", "kde") and not hot else None)
        return k.dress(b, part) if own else b
    r = k.r(0.8) if own or mid == "kde" else 3 if mid == "qt" else k.skin_opt("cosmic", "radius") * U
    foot = row(button("Cancel", False, r), button("Save", True, r), gap=e(0.7), just="end")
    body = col(*rows, foot, gap=e(0.9), pad=e(1.1, 1.4, 1.2, 1.4), grow=1)
    if mid in ("kde", "cosmic"):
        side = col(*(row(k.i(i, "on ac" if not n and mid == "kde" else "ac" if not n else "mu", 1.1), _ui(k, s, "on ac" if not n and mid == "kde" else "fg", 1),
                         gap=e(0.5), pad=e(0.35, 0.6), r=2 if mid == "kde" else 99, bg=k.c("ac") if not n and mid == "kde" else k.c("sf") if not n else None)
                     for n, (i, s) in enumerate((("palette", "Colours"), ("font", "Fonts"), ("desktop", "Displays")))), w=e(9), pad=e(0.8, 0.5), bg=k.c("bg2"))
        return k.win(row(side, body, align="stretch"), title=k.title(name), op=1, r=r if mid == "cosmic" else None)
    return k.win(body, title=k.title(name), op=1)


@screen("gtk_theme")
def gtk_theme(k: Kit) -> Node:
    return col(k.files("Thunar", ("Home", "Desktop", "Bin"), own={}, grow=1, wide=8), h=k.e(13))


@screen("icon_recolor")
def folders(k: Kit) -> Node:
    return Box(*(Kit.folder(k, n) for n in ("Documents", "Music", "Rices", "Projects")), just="around", pad=k.e(1.2, 0.4))


@screen("drawn_icons")
def drawn_folders(k: Kit) -> Node:
    """What the rice draws; a rice that draws nothing leaves your own folders."""
    look = k.skin_opt("drawn_icons", "look")
    if look not in DRAWN:
        return Box(k.folders(4, label_c="fg"), pad=k.e(0.6, 0))
    from .drawn import icon
    w = k.e(4.6)

    def line(*names: str) -> Node:
        return row(*(Pic(icon(look, n, k.k.p), w, w) for n in names), just="around")
    from . import appicons
    apps = list(appicons.get(look, k.k.p, k.k.app).values())[:5] if k.skin_opt("drawn_icons", "apps") else []
    return col(line("documents", "download", "music", "pictures", "videos"), line("home", "projects", "trash-full", "text", "image"),
               row(*(Pic(a, w, w) for a in apps), just="around") if apps else None, gap=k.e(0.4), pad=k.e(0.6, 0))


@screen("sky")
def over_the_desktop(k: Kit) -> Node:
    from .scene import sky
    kind = k.k.rice.style.get("sky", "none")
    over = sky(k, "fireworks" if kind == "fireworks" else "snow")
    over.grow = 1
    over.h = k.e(15)
    return k.wall(over, h=k.e(15), align="stretch", just="start", dark=0.25)


@screen("cursor_theme_gen")
def pointers(k: Kit) -> Node:
    dark = k.skin_opt("cursor_theme_gen", "style") != "light"
    fill = C.mix(k.k.p.bg, "#000000", 0.2) if dark else "#ffffff"
    shapes = ("M4 2L28 14L18 17L14 28Z", "M12 3V15L9 13L6 16L13 26H23L26 17L21 14L16 12V3Z", "M4 16L10 10V14H22V10L28 16L22 22V18H10V22Z")

    def one(d, i):
        def paint(pen, x, y, w, h):
            pen.s.save()
            from .pen import point
            pen.s.translate(point(x, y))
            pen.s.scale(w / 32, w / 32)
            if i < 3:
                pen.shape(bowl._path(d), fill)
            pen.stroke(bowl._path(d), k.c("ac2" if i == 3 else "ac"), 2.4)
            pen.s.restore()
        return Art(k.e(3.2), k.e(3.2), paint)
    return row(*(one(d, i) for i, d in enumerate((*shapes, "M10 3H22M10 29H22M16 3V26"))), just="around", h=k.e(5.4))


@screen("gnome_shell")
def quick_settings(k: Kit) -> Node:
    e = k.e
    r = k.skin_opt("gnome_shell", "radius")

    def pill(name, glyph, hot):
        c = k.text_on("tile_on") if hot else "fg"
        return k.dress(row(k.i(glyph, c, 1.2), _ui(k, name, c, weight=600, grow=1), gap=e(0.7), pad=e(0.75, 1), r=99, bg=k.c("ac" if hot else "sf"), grow=1), "tile_on" if hot else "tile")
    panel = col(row(pill("Wi-Fi", "browser", True), pill("Bluetooth", "bell", True), gap=e(0.7)),
               row(pill("Dark", "moon", False), pill("Cast", "desktop", False), gap=e(0.7)), Gap(h=e(0.2)),
               Art(e(9), e(1.5), lambda pen, x, y, w, h: _slide(k, pen, x, y, w, h, 0.6)), Art(e(9), e(1.5), lambda pen, x, y, w, h: _slide(k, pen, x, y, w, h, 0.35)),
               gap=e(0.7), pad=e(1.2), bg=(k.c("bg2"), 1), r=r * U * 1.2, line=(1, k.c("bd")))
    return k.dress(panel, "menu")


def _slide(k: Kit, pen, x, y, w, h, v) -> None:
    s = _slider(k, v, 1)
    s.place(x, y, w, h)
    s.paint(pen)


def _plain(k: Kit, name: str, c: str = "bd", op: float = 1, r: float | None = None, lines: int = 3, bw: float | None = None, bare: bool = False) -> Box:
    """A window with nothing much in it, for screens that are about windows."""
    e = k.e
    body = col(*(Box(h=e(0.55), w=e((9, 7, 8, 5)[i % 4]), r=9, bg=(k.c("mu"), 0.5)) for i in range(lines)), gap=e(0.7), pad=e(1), align="start", grow=1)
    w = k.win(body, title=None if bare else k.title(name), op=op, r=r, line=c)
    if bw is not None:
        w.line = (bw * U, k.c(c)) if bw else None
    return w


@screen("xfwm", "picom")
def windows(k: Kit, mid: str) -> Node:
    e, w = k.e, k.width
    if mid == "xfwm":
        dim, r = (k.skin_opt(mid, "inactive_opacity") or 100) / 100, None
    else:
        dim, r = k.skin_opt(mid, "inactive") or 1, k.skin_opt(mid, "radius") * U
    back, front = _plain(k, "Behind", op=dim, r=r), _plain(k, "In front", "ac", r=r)
    return k.wall(Free(w, e(15), (back, e(1.4), e(1.2), w * 0.6, e(9)), (front, w * 0.33, e(4.6), w * 0.6, e(9))), h=e(15), align="stretch", just="start")


@screen("hyprland", "i3sway")
def tiles(k: Kit, mid: str) -> Node:
    e, w, h, o = k.e, k.width, k.e(16), k.skin_opt
    if mid == "hyprland":
        inner, outer, r, bw = o(mid, "gaps_in") * U * 1.6, o(mid, "gaps_out") * U * 1.2, o(mid, "rounding") * U, o(mid, "border")
    else:
        inner, outer, r, bw = o(mid, "gap_inner") * U, o(mid, "gap_outer") * U * 1.2, o(mid, "rounding") * U, o(mid, "border")
    half, tall = (w - 2 * outer - inner) / 2, h - 2 * outer
    a, b, c = _plain(k, "", "ac", r=r, bw=0, bare=True, lines=6), _plain(k, "", r=r, bw=bw, bare=True, lines=2), _plain(k, "", r=r, bw=bw, bare=True, lines=2)
    ring = bw * U

    def glow(pen, x, y, ww, hh):
        if ring:
            end = "ac2" if mid == "hyprland" and o(mid, "gradient") else "ac"
            pen.shade(x, y, ww, hh, [(0, k.c("ac")), (1, k.c(end))], r + ring)
    return k.wall(Free(w, h, (Art(0, 0, glow), outer, outer, half, tall), (a, outer + ring, outer + ring, half - 2 * ring, tall - 2 * ring),
                       (b, outer + half + inner, outer, half, (tall - inner) / 2), (c, outer + half + inner, outer + (tall + inner) / 2, half, (tall - inner) / 2)),
                  h=h, align="stretch", just="start")


@screen("gdm", "lightdm", "sddm", "plasmalogin", "regreet", "hyprlock")
def login(k: Kit, mid: str) -> Node:
    e = k.e
    big = Live("clock", e(12), e(4.4), px=e(3.6), font=k.k.font["ui"], c="#ffffff", weight=700)
    field = row(k.i("lock", "ac", 1.1), k.t("••••••", "fg", 1.1), gap=e(0.7), pad=e(0.5, 1), w=e(15), r=k.r(), bg=(k.c("bg"), 0.8), line=(1.5, k.c("ac")))
    if mid == "gdm":
        top = row(Gap(grow=1), Live("clock", e(9), e(1.6), px=e(1.05), font=k.k.font["ui"], c=k.c("fg"), weight=600, date=True), Gap(grow=1), k.i("settings", "fg", 1.1),
                  pad=e(0.3, 0.9), bg=(k.c("bg2"), 0.75))
        card = col(Box(k.i("terminal", "ac", 1.8), bg=k.c("sf"), w=e(4.6), h=e(4.6), r=99, line=(1.5, k.c("ac")), align="center", just="center"), _ui(k, "you", "fg", 1.2, bold=True), field,
                   align="center", gap=e(0.8), pad=e(1.2, 1.6), bg=(k.c("bg"), 0.8), r=k.r())
        return k.wall(top, Gap(grow=1), row(card, just="center"), Gap(grow=1), h=e(19), align="stretch", just="start", dark=0.2)
    if mid in ("sddm", "plasmalogin", "regreet"):
        enter = row(_ui(k, "GNOME", "mu", 0.95, grow=1), row(_ui(k, "Login", "on ac", bold=True), pad=e(0.4, 1), r=k.r(), bg=k.c("ac")), gap=e(0.6), w=e(15), align="center")
        card = col(_ui(k, "you", bold=True), field, enter, gap=e(0.7), pad=e(1.1), bg=(k.c("bg2"), 0.95), r=k.r())
        return k.wall(big, Gap(h=e(1)), card, h=e(19), dark=0.2)
    if mid == "lightdm":
        top = row(_ui(k, "desk", "fg", 1, weight=600), Gap(grow=1), Live("clock", e(4), e(1.6), px=e(1.1), font=k.k.font["ui"], c=k.c("fg"), weight=600), Gap(grow=1),
                  k.i("settings", "fg", 1.1), pad=e(0.3, 0.9), bg=(k.c("bg2"), 0.9))
        card = col(row(Box(bg=k.c("ac"), w=e(3), h=e(3), r=99), col(_ui(k, "you", bold=True), _ui(k, "GNOME", "mu", 0.95)), gap=e(0.9)), field, gap=e(0.8), pad=e(1.1),
                   bg=(k.c("bg"), 0.9), r=k.r())
        return k.wall(top, Gap(grow=1), row(card, just="center"), Gap(grow=1), h=e(17), align="stretch", just="start", dark=0.15)
    layout = k.skin_opt(mid, "layout")
    side = {"sidebar": "start", "hud": "start", "anime": "start"}.get(layout, "center")
    if layout in DRAWN and k.k.flavor in DRAWN:
        big = Live("clock", e(12), e(4.4), px=e(3.6), font=k.k.font["title"], c=k.c("fg") if layout != "anime" else "#ffffff", weight=400)
        k.dress(field, "entry")
        card = col(big, field, align="center", gap=e(0.5), pad=e(0.8, 2))
        return k.wall(card if layout == "anime" else k.dress(card, "menu"), h=e(17), align="start" if side == "start" else "center", just="end" if layout == "anime" else "center", dark=0.1)
    if layout == "hud":
        field.r = 0
    elif layout == "sticker":
        field.turn = -2
    elif layout == "minimal":
        field.line, field.bg = None, None
    return k.wall(col(big, Gap(h=e(0.6)), field, align=side, pad=e(1.6, 2)), h=e(17), align="start" if side == "start" else "center", dark=0.4)


@screen("grub")
def grub(k: Kit) -> Node:
    e, w = k.e, k.width
    menu = col(*(row(_ui(k, s, "on ac" if not i else "fg", 1.05, weight=500, grow=1), pad=e(0.35, 0.8), r=4, bg=k.c("ac") if not i else None)
                 for i, s in enumerate(("Linux", "Advanced options", "UEFI settings"))), w=w * (k.skin_opt("grub", "width") or 50) / 100, pad=e(0.7), gap=e(0.2),
               r=6, bg=(k.c("bg"), 0.8))
    return k.wall(menu, h=w * 9 / 16, dark=k.skin_opt("grub", "darken") or 0)


@screen("plymouth")
def plymouth(k: Kit) -> Node:
    e, w = k.e, k.width
    bar = Box(w=w * 0.3, h=e(0.4), r=9, bg=[(0, k.c("ac")), (0.45, k.c("ac")), (0.451, k.c("sf")), (1, k.c("sf"))])
    return k.wall(bowl.as_node(k.k.p, w * 0.24), Gap(h=e(1.6)), bar, h=w * 9 / 16, dark=k.skin_opt("plymouth", "darken") or 0)


# ---------------------------------------------------------- bars and launchers
@screen("openbar")
def openbar(k: Kit) -> Node:
    o = k.skin_opt
    bar = k.topbar(o("openbar", "bartype"), op=o("openbar", "opacity"), r=o("openbar", "radius") * U)
    m = 0 if o("openbar", "bartype") in ("Mainland", "Default") else k.e(0.7)
    return k.wall(Box(bar, col=True, pad=m), h=k.e(5.6), align="stretch", just="start")


@screen("waybar", "polybar", "xfce_panel")
def bar(k: Kit, mid: str) -> Node:
    e, o = k.e, k.skin_opt
    if mid == "waybar":
        style = o(mid, "style")
        r, op = o(mid, "radius") * U, o(mid, "opacity")
        if style == "pills" or style in DRAWN:
            b = k.topbar("Islands", op=op, r=r, spaces=3, square=True, icons=("music", "bell"))
        elif style == "graffiti":
            b = k.topbar("Islands", op=1, r=2, spaces=3, square=True, icons=("music", "bell"))
            for x in b.kids:
                inner = x.kids[0] if isinstance(x, Box) and x.kids and isinstance(x.kids[0], Box) else x
                if isinstance(inner, Box) and inner.bg:
                    inner.shadow, inner.turn = k.slap(e(0.3)), -1
        else:
            b = k.topbar("Floating" if style == "solid" else "Default", op=op if style == "solid" else 0, r=r, spaces=3, square=True, icons=("music", "bell"))
        return Box(b, col=True, pad=e(0.6, 0))
    if mid == "polybar":
        ws = row(*(row(k.t(str(i + 1), "ac" if i == 1 else "mu", bold=i == 1), pad=e(0.35, 0.7), edges={"bottom": (2, k.c("ac"))} if i == 1 else None) for i in range(4)))
        parts = row(k.t("cpu 12%", "gn"), k.t("mem 38%", "yw"), Live("clock", e(3.4), e(1.6), px=e(1), font=k.k.font["mono"], c=k.c("ac2")), gap=e(1.2))
        return Box(row(ws, Gap(grow=1), parts, bg=k.c("bg"), pad=e(0, 0.8)), col=True, pad=e(0.8, 0))
    return Box(k.taskbar(), col=True, pad=e(0.7, 0))


@screen("dash_to_dock", "plank")
def dock(k: Kit, mid: str) -> Node:
    o = k.skin_opt
    icons = min(1.1, (o(mid, "icon_size") or 48) / 48, (k.width / k.em - 2) / 35.5)  # all seven fit
    row_ = k.dock_row(icons=icons, op=o(mid, "opacity"), indicator="DOTS", r=(o(mid, "radius") or 0) * U) if mid == "plank" else k.dock_row(icons=icons)
    return row(row_, just="center", h=k.e(7.6))


@screen("rofi", "wofi", "fuzzel", "ulauncher")
def launcher(k: Kit, mid: str) -> Node:
    e, o = k.e, k.skin_opt
    layout = (o(mid, "layout") if mid == "rofi" else "spotlight") or "spotlight"
    r = o(mid, "radius") * U
    apps = (("Firefox", "browser"), ("Files", "folder"), ("Terminal", "terminal"), ("Obsidian", "note"), ("Settings", "settings"), ("Music", "music"))
    hud, drawn = layout == "hud", layout in DRAWN or mid != "rofi"

    def item(i, name, glyph, upright=False):
        hot = i == 0
        c = ("ac" if hud else k.text_on("hot") if drawn else "on ac") if hot else "fg"
        bg = (k.c("ac"), 0.16) if hud and hot else k.c("ac") if hot else None
        b = Box(k.i(glyph, c if hot else "ac", 1.4), _ui(k, name, c), col=upright, gap=e(0.4 if upright else 0.9), pad=e(0.5, 0.9), r=0 if hud else r * 0.7, bg=bg,
                align="center", edges={"left": (e(0.25), k.c("ac" if hot else "bd"))} if hud else None, grow=1 if upright else 0)
        return k.dress(b, "hot") if hot and drawn else b
    find = row(k.i("search", "ac", 1.2), row(_ui(k, "fi", size=1.15), k.caret()), gap=e(0.7), pad=e(0.6, 0.9), r=0 if hud else r * 0.8, bg=None if hud else k.c("sf"))
    if drawn:
        k.dress(find, "entry")
    if layout == "grid":
        body = col(*(row(*(item(a * 3 + b, *apps[a * 3 + b], upright=True) for b in range(3)), align="stretch") for a in range(2)), gap=e(0.3))
    else:
        body = col(*(item(i, *a) for i, a in enumerate(apps[:4])), gap=e(0.2))
    box = k.win(col(find, body, gap=e(0.7), pad=e(1)), op=o(mid, "opacity") or 1, r=0 if hud or layout == "list" else r * 1.2, line="ac" if hud or mid == "fuzzel" else None)
    return row(box, Gap(grow=1), align="stretch") if layout == "list" else box


@screen("mako", "dunst")
def notification(k: Kit, mid: str) -> Node:
    e = k.e
    r = k.skin_opt(mid, "radius") * U

    def one(title, text, c, glyph):
        b = row(Box(k.i(glyph, f"on {c}", 1.5), w=e(3.2), h=e(3.2), r=r * 0.7, bg=k.c(c), just="center"),
                col(_ui(k, title, bold=True), _ui(k, text, "mu", 1), grow=1), gap=e(0.9), pad=e(0.8), r=r, bg=(k.c("bg"), k.k.op), line=(max(1, k.k.bw * U), k.c(c)))
        return k.dress(b, "menu")
    return col(one("Rice is ready", "17 apps, all checked", "ac", "check"), one("Low battery", "12% left", "rd", "warning") if mid == "dunst" else
               one("Now playing", "Rain on the roof", "ac2", "music"), gap=e(1.7 if k.k.flavor in DRAWN else 0.7), pad=e(0.7 if k.k.flavor in DRAWN else 0.4))


@screen("conky")
def conky(k: Kit) -> Node:
    e, layout = k.e, k.skin_opt("conky", "layout")
    clock = Live("clock", e(13), e(4), px=e(3.4), font=k.k.font["ui"], c=k.c("fg"), weight=700)
    if layout == "clock":
        body = col(clock, _ui(k, "Have a good bowl", "ac", 1.2), align="center", pad=e(1.4))
    else:
        cols = [k.c("ac"), k.c("ac2")]
        rows = [row(Box(k.t(n, "mu"), w=e(4)), Live("load", h=e(0.6), grow=1, i=i, bg=k.c("sf"), colours=cols), h=e(1.8)) for i, n in enumerate(("cpu", "ram", "disk"))]
        body = col(row(clock, just="center"), *rows, pad=e(1), w=e(18), bg=(k.c("bg"), 0.8), r=0 if layout == "hud" else k.r(),
                   edges={"left": (e(0.3), k.c("ac"))} if layout == "hud" else None)
    pos = k.skin_opt("conky", "position") or "top_right"
    return k.wall(row(body, just="end" if "right" in pos else "start" if "left" in pos else "center", pad=e(0.9)), h=e(15), align="stretch",
                  just="start" if "top" in pos else "end" if "bottom" in pos else "center")


# ----------------------------------------------------------- AI assistants
def _diff(k: Kit, size: float = 1) -> Node:
    """Two changed lines, on the backgrounds the assistants give them."""
    def line(sign, text, c):
        return row(k.t(f"{sign} {text}", "fg", size), bg=C.mix(k.k.p.bg, k.c(c), 0.2), pad=k.e(0, 0.5))
    return col(line("-", "radius = 10", "rd"), line("+", "radius = 14", "gn"), grow=1)


@screen("claude_code")
def claude_code(k: Kit) -> Node:
    e, t = k.e, k.t
    return k.term(row(t("> make the bowl rounder", "fg"), bg=k.c("sf"), pad=e(0, 0.5)),
                  col(row(t("●", "gn"), t("Edit", "fg", bold=True), t("bowl.py", "mu"), gap=e(0.6)), row(_diff(k), pad=(0, 0, 0, e(1.2))), gap=e(0.2)),
                  row(t("✻", "ac"), t("Simmering…", "ac"), gap=e(0.6)),
                  row(t(">", "mu"), k.caret(), gap=e(0.6), pad=e(0.25, 0.7), r=e(0.4), line=(1, k.c("mu"))), title="claude")


@screen("claude_desktop")
def claude_desktop(k: Kit) -> Node:
    e, dark = k.e, k.k.dark
    page, card = k.c("bg"), C.mix(k.c("bg"), k.c("sf") if dark else "#ffffff", 0.5)
    side = col(_ui(k, "Sessions", "mu", 0.95), *(row(_ui(k, n, "fg" if not i else "mu"), pad=e(0.25, 0.6), r=e(0.5), bg=card if not i else None)
                                                 for i, n in enumerate(("Rounder bowl", "New icons", "Release notes"))), w=e(9.5), gap=e(0.25), pad=e(0.9, 0.6),
               edges={"right": (1, k.c("bd"))})
    said = row(Gap(grow=1), row(_ui(k, "Make the bowl rounder"), pad=e(0.35, 0.9), r=e(0.9), bg=C.mix(page, k.c("ac"), 0.2)))
    talk = col(said, _ui(k, "Done. The bowl is rounder now."), row(_diff(k, 0.92), r=e(0.5), clip=True), Gap(grow=1),
               row(_ui(k, "Reply…", "mu", grow=1), row(k.i("go-next", "on ac", 0.9), w=e(1.7), h=e(1.7), r=99, bg=k.c("ac"), just="center"),
                   pad=e(0.4, 0.5, 0.4, 0.9), r=e(0.9), bg=card, line=(1, k.c("bd"))), gap=e(0.7), pad=e(0.9), grow=1)
    return k.win(row(side, talk, align="stretch"), op=1)


@screen("chatgpt")
def chatgpt(k: Kit) -> Node:
    e, page = k.e, k.c("bg")
    side = C.mix(page, k.c("fg"), 0.05)
    left = col(row(k.i("edit", "fg", 1.1), _ui(k, "New chat"), gap=e(0.5), pad=e(0.25, 0.6)), row(k.i("search", "mu", 1), _ui(k, "Search", "mu"), gap=e(0.5), pad=e(0.25, 0.6)),
               row(_ui(k, "Projects", "mu", 0.9), pad=e(0.5, 0.6, 0.1, 0.6)),
               *(row(_ui(k, n, "fg" if not i else "mu"), pad=e(0.25, 0.6), r=e(0.6), bg=C.mix(page, k.c("fg"), 0.13) if not i else None) for i, n in enumerate(("Bowls", "Recipes"))),
               w=e(9), gap=e(0.2), pad=e(0.8, 0.5), bg=side)
    ask = col(_ui(k, "Make the bowl rounder"), row(k.i("plus", "mu", 1), Gap(grow=1), _ui(k, "High", "mu", 0.95), row(k.i("upload", page, 0.9), w=e(1.7), h=e(1.7), r=99, bg=k.c("fg"), just="center"), gap=e(0.7)),
              gap=e(0.7), pad=e(0.7, 0.8, 0.5, 0.9), r=e(1.2), bg=C.mix(page, k.c("fg"), 0.06), line=(1, C.mix(page, k.c("fg"), 0.14)), align="stretch")
    main = col(Gap(grow=1), row(_ui(k, "What are we making?", "fg", 1.35), just="center"), ask, row(_diff(k, 0.92), r=e(0.5), clip=True), Gap(grow=1), gap=e(0.8), pad=e(0.9), grow=1, align="stretch")
    return k.win(row(left, main, align="stretch"), op=1)


@screen("opencode")
def opencode(k: Kit) -> Node:
    e, t = k.e, k.t
    ask = row(t("make the bowl rounder", "fg"), bg=k.c("bg2"), pad=e(0.35, 0.9), edges={"left": (e(0.3), k.c("ac"))})
    box = col(row(t("Ask anything…", "mu", grow=1), k.caret()), row(t("Build", "ac"), t("rice-1", "mu"), gap=e(0.8)), gap=e(0.2), bg=k.c("sf"), pad=e(0.45, 0.9),
              edges={"left": (e(0.3), k.c("ac"))})
    body = col(ask, row(t("Edit", "ac2"), t("bowl.py", "mu"), gap=e(0.6)), _diff(k), box, gap=e(0.6), pad=e(0.9), align="stretch")
    foot = row(t("~/rice:main", "mu", 0.92, grow=1), t("ctrl+p", "fg", 0.92), t("commands", "mu", 0.92), gap=e(0.6), pad=e(0, 0.9, 0.4, 0.9))
    return k.win(body, foot, line="ac", title=k.title("OpenCode"), op=k.k.op if k.skin_opt("opencode", "transparent") else 1)


@screen("hermes")
def hermes(k: Kit) -> Node:
    e, t = k.e, k.t
    head = col(t("Hermes Agent", "ac", bold=True), row(t("tools", "ac2"), t("terminal, web, files", "mu"), gap=e(0.6)), line=(1, k.c("bd")), r=e(0.4), pad=e(0.45, 0.9))
    answer = Box(col(t("The bowl is rounder now."), line=(1, k.c("ac")), r=e(0.4), pad=e(0.6, 0.9, 0.45, 0.9), grow=1), align="stretch",
                 over=[(row(t(" Hermes ", "ac", bold=True), bg=k.c("bg")), e(0.9), -e(0.75))])
    bar_ = row(t("rice-1", C.ensure_contrast(k.c("ac"), k.c("bg2"), 4.5), bold=True), t("12%", "gn"), t("2m", "mu", grow=1), t("3 tools", "mu"), gap=e(0.9), pad=e(0.1, 0.9), bg=k.c("bg2"))
    return k.win(col(head, row(t("❯", "fg"), t("make the bowl rounder"), gap=e(0.6)), answer, gap=e(0.75), pad=e(0.9), align="stretch"), bar_, line="ac",
                 title=k.title("hermes"))


# --------------------------------------------------------------------- apps
@screen("firefox", "chromium")
def browser(k: Kit, mid: str) -> Node:
    e, fox = k.e, mid == "firefox"
    r = (k.skin_opt("firefox", "radius") if fox else k.k.rad) * U
    tabs = row(row(_ui(k, "New tab" if fox else "Start"), pad=e(0.5, 1.4), r=(r * 0.8, r * 0.8, 0, 0) if not fox else r * 0.7, bg=k.c("sf")),
               row(_ui(k, "Dotfiles", "mu"), pad=e(0.5, 1.4)), Gap(grow=1), k.dots(), gap=e(0.3), pad=(e(0.6), e(0.8), e(0.35) if fox else 0, e(0.8)), bg=k.c("bg2"))
    bar_ = row(k.i("history" if fox else "refresh", "fg", 1.2), row(k.i("lock" if fox else "search", "mu", 1), _ui(k, "Search or enter address" if fox else "Search the web", "mu"),
                                                                    gap=e(0.6), pad=e(0.35, 1), r=r if fox else 99, bg=k.c("bg"), grow=1), gap=e(0.8), pad=e(0.55, 0.9), bg=k.c("sf"))
    if fox:
        page = row(*(Box(w=e(3.6), h=e(3.6), r=e(0.9), bg=k.c(c)) for c in ("ac", "ac2", "gn", "mg")), just="center", gap=e(1.2), h=e(8.6), bg=k.c("bg"))
    else:
        page = row(row(k.i("search", "ac", 1.2), _ui(k, "", "mu"), gap=e(0.6), pad=e(0.7, 1), w=k.width * 0.6, r=99, bg=k.c("sf")), just="center", h=e(8.6), bg=k.c("bg"))
    return k.win(tabs, bar_, page, op=1)


@screen("thunderbird")
def mail(k: Kit) -> Node:
    e = k.e
    r = k.skin_opt("thunderbird", "radius") * U
    spaces = col(*(row(k.i(i, "on ac" if not n else "mu", 1.2), pad=e(0.45), r=min(r, e(1)), bg=k.c("ac") if not n else None) for n, i in enumerate(("mail", "history", "check", "settings"))),
                 gap=e(0.4), pad=e(0.6, 0.4), align="center", bg=k.c("bg2"))

    def box(i, name, n="", hot=False):
        c = k.text_on("hot") if hot else "fg"
        b = row(k.i(i, c if hot else "ac", 1.1), _ui(k, name, c, grow=1, bold=hot), _ui(k, n, c, 0.9) if n else None, gap=e(0.6), pad=e(0.35, 0.7), r=r * 0.6, bg=k.c("ac") if hot else None)
        return k.dress(b, "hot") if hot else b
    write = row(_ui(k, "New Message", k.text_on("main"), bold=True), pad=e(0.4, 0.9), r=r, bg=k.c("ac"), just="center")
    boxes = col(k.dress(write, "main"), Gap(h=e(0.3)), box("mail", "Inbox", "2", True), box("edit", "Drafts"), box("folder", "Recipes"), box("trash", "Bin"), w=e(12), pad=e(0.8, 0.7), gap=e(0.15), bg=k.c("bg2"))

    def card(who, what, when, hot=False, new=False):
        quiet = "fg" if hot else "mu"
        return col(row(_ui(k, who, "fg", bold=new, grow=1), _ui(k, when, quiet, 0.9)), _ui(k, what, "fg" if new else quiet, 0.95), pad=e(0.45, 0.8), gap=e(0.05), r=r * 0.6,
                   line=(1, k.c("ac" if hot else "bd")), bg=k.c("sel") if hot else k.c("sf") if new else None)
    cards = col(card("Aya", "Dinner on Thursday", "11:01", True), card("Pottery on the hill", "The new bowls are here", "12:02", new=True), card("Marta", "Which rice for a risotto?", "14:04"), grow=1,
                pad=e(0.7), gap=e(0.4))
    find = row(row(k.i("search", "mu", 1), _ui(k, "Search…", "mu"), gap=e(0.6), pad=e(0.25, 0.9), r=99, bg=k.c("bg"), line=(1, k.c("bd")), w=k.width * 0.45), Gap(grow=1), k.dots(), pad=e(0.5, 0.9), bg=k.c("bg2"))
    return k.win(find, row(spaces, boxes, cards, align="stretch"), op=1)


@screen("libreoffice")
def office(k: Kit) -> Node:
    e = k.e
    paper = k.k.p.bg if k.skin_opt("libreoffice", "page") else "#ffffff"
    ink, link = C.best_fg(paper), C.ensure_contrast(k.k.p.accent, paper, 4.5)
    menu = row(*(_ui(k, x, size=0.95) for x in ("File", "Edit", "View", "Insert", "Format", "Table")), gap=e(1.1), pad=e(0.35, 0.9), bg=k.c("bg2"), clip=True)
    tools = row(*(k.i(i, "fg", 1.1) for i in ("document", "folder", "download")), Box(w=1, h=e(1.3), bg=k.c("bd")),
                row(_ui(k, "Default", size=0.95, grow=1), k.i("go-down", "fg", 0.9), w=e(8), pad=e(0.2, 0.6), r=k.r(0.4), bg=k.c("sf"), line=(1, k.c("bd"))),
                k.t("B", "fg", 1.1, "ui", bold=True), k.t("I", "fg", 1.1, "ui", italic=True), k.t("U", "fg", 1.1, "ui", under=True), k.i("palette", "ac", 1.1), gap=e(0.8), pad=e(0.45, 0.9), clip=True)
    wide = k.width * 0.5

    def words(share: float, c: str = "") -> Node:
        return Box(w=wide * share, h=e(0.42), r=1, bg=c or C.mix(paper, ink, 0.62))
    page = col(k.t("How to wash rice", ink, 1.5, "doc", bold=True), words(1), words(0.94), row(words(0.3), words(0.24, link), words(0.3), gap=e(0.4)), Gap(h=e(0.2)), words(0.97),
               words(0.6), bg=paper, line=(1, k.c("bd")), pad=e(1.4, 2, 1.6, 2), gap=e(0.55), align="start")
    foot = row(_ui(k, "Page 1 of 1", "mu", 0.9), _ui(k, "38 words", "mu", 0.9), Gap(grow=1), _ui(k, "100%", "mu", 0.9), gap=e(1.4), pad=e(0.3, 0.9), bg=k.c("bg2"))
    return k.win(menu, tools, row(page, just="center", align="start", pad=(e(1), 0, 0, 0), bg=k.k.p.roles()["bg_deep"], clip=True), foot, title=k.title("rice.odt"), op=1)


@screen("vesktop")
def chat(k: Kit) -> Node:
    e = k.e
    servers = col(*(Box(w=e(2.8), h=e(2.8), r=e(0.9) if not i else 99, bg=k.c(c)) for i, c in enumerate(("ac", "sf", "ac2"))), gap=e(0.6), pad=e(0.8, 0.5), bg=k.c("bg2"))
    rooms = col(_ui(k, "Kitchen", bold=True), *(row(_ui(k, "#  " + n, "fg" if not i else "mu"), pad=e(0.25, 0.5), r=4, bg=k.c("sel") if not i else None)
                                                for i, n in enumerate(("ricing", "walls", "help"))), w=e(8.5), pad=e(0.8, 0.5), gap=e(0.2), bg=C.mix(k.k.p.bg, k.k.p.bg_alt, 0.5))

    def msg(who, c, text):
        return row(Box(w=e(2.2), h=e(2.2), r=99, bg=k.c(c)), col(_ui(k, who, c, bold=True), _ui(k, text)), gap=e(0.7))
    talk = col(msg("mori", "ac", "New rice is up"), msg("tomo", "ac2", "Which font is that?"), Gap(grow=1),
               row(_ui(k, "Message #ricing", "mu"), pad=e(0.45, 0.8), r=k.r(0.7), bg=k.c("sf")), gap=e(0.7), pad=e(0.8), grow=1)
    return k.win(row(servers, rooms, talk, align="stretch"), op=1)


@screen("spicetify")
def player(k: Kit) -> Node:
    e = k.e
    side = col(*(row(k.i(i, "ac" if not n else "mu", 1.1), _ui(k, s, "fg" if not n else "mu"), gap=e(0.6)) for n, (i, s) in
                 enumerate((("home", "Home"), ("search", "Search"), ("layers", "Library")))), w=e(8.5), gap=e(0.6), pad=e(0.9, 0.8), bg=k.c("bg2"))
    songs = col(_ui(k, "Slow cooking", "fg", 1.5, bold=True, lh=1.3), *(row(_ui(k, str(i + 1), "ac" if not i else "mu"), _ui(k, s, "ac" if not i else "fg", grow=1), _ui(k, d, "mu"), gap=e(0.9))
                                                                         for i, (s, d) in enumerate((("Rain on the roof", "3:12"), ("First steam", "2:48"), ("Night market", "4:01")))),
                gap=e(0.3), pad=e(0.9), grow=1)
    foot = row(Box(k.i("music", "on ac", 1), w=e(2.2), h=e(2.2), r=99, bg=k.c("ac"), just="center"),
               Box(grow=1, h=e(0.35), r=9, bg=[(0, k.c("ac")), (0.4, k.c("ac")), (0.401, k.c("sf")), (1, k.c("sf"))]), _ui(k, "1:17", "mu", 0.95), gap=e(0.8), pad=e(0.6, 0.9), bg=k.c("sf"))
    return k.win(row(side, songs, align="stretch"), foot, op=1)
