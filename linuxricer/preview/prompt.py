"""Shell prompt preview: the generated Oh My Zsh theme is expanded by zsh itself
(`print -P`), with Oh My Zsh's git helpers stubbed (branch 'main', dirty), and the
truecolour escape codes are painted with Cairo.

python3 -m linuxricer.preview.prompt OUT.png RICE.json [style]
"""

import os
import re
import subprocess

from ._env import HOME, args

import cairo  # noqa: E402
import gi  # noqa: E402

gi.require_version("Pango", "1.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Pango, PangoCairo  # noqa: E402

from .. import modules as M  # noqa: E402
from ..core import env as E  # noqa: E402
from ..core.state import Rice  # noqa: E402

STUB = ("git_current_branch() { print main }\nparse_git_dirty() { print '*' }\n"
        "git_prompt_info() { print -n \"$ZSH_THEME_GIT_PROMPT_PREFIX\"main\"$ZSH_THEME_GIT_PROMPT_DIRTY"
        "$ZSH_THEME_GIT_PROMPT_SUFFIX\" }\nautoload -U colors && colors\n")
os.makedirs(os.path.join(HOME, ".oh-my-zsh", "custom", "themes"), exist_ok=True)
with open(os.path.join(HOME, ".oh-my-zsh", "oh-my-zsh.sh"), "w") as _fh:
    _fh.write("# stub so the target finds an Oh My Zsh install\n")
with open(os.path.join(HOME, ".zshrc"), "w") as _fh:
    _fh.write('ZSH_THEME="robbyrussell"\n')


def expand(data: dict, style: str = "") -> tuple[str, str]:
    rice = Rice()
    rice.load_dict(data, trusted=True)
    if style:
        rice.module_opts("ohmyzsh")["style"] = style
    plan = M.get("ohmyzsh").build(rice, E.detect())
    theme = next(a.content for a in plan.actions if str(getattr(a, "path", "")).endswith(".zsh-theme"))
    f = os.path.join(HOME, "t.zsh")
    with open(f, "w") as fh:
        fh.write(STUB + theme)
    out = subprocess.run(["zsh", "-f", "-c", f"cd ~; source {f}; print -P \"$PROMPT\"; print -n '\\x1e'; "
                          "print -P \"$RPROMPT\""], capture_output=True, text=True, timeout=10,
                         env=dict(os.environ, COLORTERM="truecolor", TERM="xterm-256color", USER="you"))
    left, _, right = out.stdout.partition("\x1e")
    return left.rstrip("\n").replace(HOME, "~"), right.strip("\n")


def runs(text: str):
    fg = bg = None
    bold = False
    for m in re.finditer(r"\x1b\[([\d;]*)m|([^\x1b]+)", text):
        if m.group(2) is not None:
            yield m.group(2), fg, bg, bold
            continue
        codes = [int(x) for x in (m.group(1) or "0").split(";") if x != ""] or [0]
        i = 0
        while i < len(codes):
            k = codes[i]
            if k == 0:
                fg = bg = None
                bold = False
            elif k == 1:
                bold = True
            elif k == 22:
                bold = False
            elif k == 39:
                fg = None
            elif k == 49:
                bg = None
            elif k in (38, 48) and i + 4 < len(codes) + 1 and codes[i + 1] == 2:
                col = tuple(c / 255 for c in codes[i + 2:i + 5])
                fg, bg = (col, bg) if k == 38 else (fg, col)
                i += 4
            i += 1


def paint(rows: list, out: str, labels: bool = True) -> None:
    """rows = [(label, data, style)]"""
    first = Rice()
    first.load_dict(rows[0][1], trusted=True)
    c = first.palette.roles()
    base_bg = tuple(int(c["bg"][i:i + 2], 16) / 255 for i in (1, 3, 5))
    base_fg = tuple(int(c["fg"][i:i + 2], 16) / 255 for i in (1, 3, 5))
    done = [(label, *expand(data, style)) for label, data, style in rows]
    cw, ch, cols = 9, 20, 96
    height = sum((18 if labels else 6) + ch * (left.count("\n") + 1) + 8 for _l, left, _r in done)
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, cols * cw, height)
    cr = cairo.Context(surf)
    cr.set_source_rgb(*base_bg)
    cr.paint()
    font = Pango.FontDescription.from_string("JetBrainsMono Nerd Font Mono 11")

    def cell(x, y, chh, fg, bg, bold):
        if bg:
            cr.set_source_rgb(*bg)
            cr.rectangle(x * cw, y, cw, ch)
            cr.fill()
        lay = PangoCairo.create_layout(cr)
        fd = font.copy()
        if bold and ord(chh) < 0xE000:
            fd.set_weight(Pango.Weight.BOLD)
        lay.set_font_description(fd)
        lay.set_text(chh, -1)
        cr.set_source_rgb(*(fg or base_fg))
        cr.move_to(x * cw, y + 1)
        PangoCairo.show_layout(cr, lay)

    y = 0
    for label, left, right in done:
        if labels:
            lay = PangoCairo.create_layout(cr)
            lay.set_font_description(Pango.FontDescription.from_string("Sans 8"))
            lay.set_text(label, -1)
            cr.set_source_rgba(*base_fg, 0.5)
            cr.move_to(4, y + 2)
            PangoCairo.show_layout(cr, lay)
            y += 18
        else:
            y += 6
        lines = left.split("\n")
        for li, line in enumerate(lines):
            x = 1
            for txt, fg, bg, bold in runs(line):
                for chh in txt:
                    cell(x, y, chh, fg, bg, bold)
                    x += 1
            if li == len(lines) - 1:
                for chh in "ls -la":
                    cell(x + 1, y, chh, None, None, False)
                    x += 1
                if right:
                    rr = list(runs(right))
                    x = cols - sum(len(t) for t, *_ in rr) - 1
                    for txt, fg, bg, bold in rr:
                        for chh in txt:
                            cell(x, y, chh, fg, bg, bold)
                            x += 1
            y += ch
        y += 8
    surf.write_to_png(out)


if __name__ == "__main__":
    OUT, DATA, STYLE = args()
    paint([(DATA.get("name", "Rice"), DATA, STYLE)], OUT, labels=False)
