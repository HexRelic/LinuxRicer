#!/usr/bin/env python3
"""Developer tool: render the Oh My Zsh prompt styles LinuxRicer generates.

Usage: python3 tools/render_prompt.py OUT.png PRESET [style ...]

Each theme is sourced by `zsh -f` in a throw-away HOME with Oh My Zsh's git
helpers stubbed (a branch 'main', dirty), expanded with `print -P`, and the
resulting truecolour escape codes are painted with Cairo.
"""

import os
import re
import subprocess
import sys
import tempfile

OUT, PRESET = sys.argv[1], sys.argv[2]
STYLES = sys.argv[3:] or ["powerline", "bubbles", "blocks", "pure", "twoline", "hud", "graffiti", "arrow", "minimal"]
REAL = os.path.expanduser("~")
HOME = tempfile.mkdtemp(prefix="lr-prompt-home-")
os.environ.update(HOME=HOME, GSETTINGS_BACKEND="memory")
os.environ.pop("DBUS_SESSION_BUS_ADDRESS", None)
if os.path.isdir(os.path.join(REAL, ".local/share/fonts")):
    os.makedirs(os.path.join(HOME, ".local/share"), exist_ok=True)
    os.symlink(os.path.join(REAL, ".local/share/fonts"), os.path.join(HOME, ".local/share/fonts"))
os.makedirs(os.path.join(HOME, ".oh-my-zsh/custom/themes"), exist_ok=True)
open(os.path.join(HOME, ".oh-my-zsh/oh-my-zsh.sh"), "w").write("# stub\n")
open(os.path.join(HOME, ".zshrc"), "w").write('ZSH_THEME="robbyrussell"\n')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import cairo  # noqa: E402
import gi  # noqa: E402

gi.require_version("Pango", "1.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Pango, PangoCairo  # noqa: E402

from linuxricer import modules as M  # noqa: E402
from linuxricer.core import actions  # noqa: E402
from linuxricer.core import env as E  # noqa: E402
from linuxricer.core.state import BUILTIN_RICES, Rice, obsidian_rices  # noqa: E402

ALL = {d["name"]: d for d in BUILTIN_RICES + obsidian_rices()}
STUB = ("git_current_branch() { print main }\nparse_git_dirty() { print '*' }\n"
        "git_prompt_info() { print -n \"$ZSH_THEME_GIT_PROMPT_PREFIX\"main\"$ZSH_THEME_GIT_PROMPT_DIRTY$ZSH_THEME_GIT_PROMPT_SUFFIX\" }\n"
        "autoload -U colors && colors\n")


def expand(style: str) -> tuple[str, str]:
    rice = Rice()
    rice.load_dict(ALL[PRESET], trusted=True)
    rice.module_opts("ohmyzsh")["style"] = style
    rice.module_opts("ohmyzsh")["official"] = False
    plan = M.get("ohmyzsh").build(rice, E.detect())
    theme = next(a.content for a in plan.actions if str(getattr(a, "path", "")).endswith(".zsh-theme"))
    f = os.path.join(HOME, "t.zsh")
    open(f, "w").write(STUB + theme)
    out = subprocess.run(["zsh", "-f", "-c", f"cd ~; source {f}; print -P \"$PROMPT\"; print -n '\\x1e'; print -P \"$RPROMPT\""],
                         capture_output=True, text=True, env=dict(os.environ, COLORTERM="truecolor", TERM="xterm-256color"))
    left, _, right = out.stdout.partition("\x1e")
    if out.stderr.strip():
        left += "\n[stderr] " + out.stderr.strip()[:120]
    return left.rstrip("\n"), right.strip("\n")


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


def main():
    rice = Rice()
    rice.load_dict(ALL[PRESET], trusted=True)
    c = rice.palette.roles()
    base_bg = tuple(int(c["bg"][i:i + 2], 16) / 255 for i in (1, 3, 5))
    base_fg = tuple(int(c["fg"][i:i + 2], 16) / 255 for i in (1, 3, 5))
    rows = [(s, *expand(s)) for s in STYLES]
    cw, ch, cols = 9, 20, 110
    height = sum(18 + ch * (left.count("\n") + 1) + 8 for _s, left, _r in rows)
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, cols * cw, height)
    cr = cairo.Context(surf)
    cr.set_source_rgb(*base_bg)
    cr.paint()
    font = Pango.FontDescription.from_string("JetBrainsMono Nerd Font Mono 11")
    y = 0
    for style, left, right in rows:
        lay = PangoCairo.create_layout(cr)
        lay.set_font_description(Pango.FontDescription.from_string("Sans 8"))
        lay.set_text(f"{PRESET} · {style}", -1)
        cr.set_source_rgba(*base_fg, 0.5)
        cr.move_to(4, y + 2)
        PangoCairo.show_layout(cr, lay)
        y += 18
        lines = left.split("\n")
        for li, line_runs in enumerate(lines):
            x = 0
            for txt, fg, bg, bold in runs(line_runs):
                for chh in txt:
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
                    x += 1
            if li == len(lines) - 1 and right:
                rr = list(runs(right))
                x = cols - sum(len(t) for t, *_ in rr) - 1
                for txt, fg, bg, bold in rr:
                    for chh in txt:
                        if bg:
                            cr.set_source_rgb(*bg)
                            cr.rectangle(x * cw, y, cw, ch)
                            cr.fill()
                        lay = PangoCairo.create_layout(cr)
                        lay.set_font_description(font)
                        lay.set_text(chh, -1)
                        cr.set_source_rgb(*(fg or base_fg))
                        cr.move_to(x * cw, y + 1)
                        PangoCairo.show_layout(cr, lay)
                        x += 1
            y += ch
        y += 8
    surf.write_to_png(OUT)
    print("saved", OUT)


main()
