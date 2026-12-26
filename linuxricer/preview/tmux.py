"""tmux status-line preview: tmux itself expands the generated bar in a private
server, and the resulting #[style] runs are painted with Cairo.

python3 -m linuxricer.preview.tmux OUT.png RICE.json
"""

import os
import re
import subprocess
import tempfile

from ._env import HOME, args

import cairo  # noqa: E402
import gi  # noqa: E402

gi.require_version("Pango", "1.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Pango, PangoCairo  # noqa: E402

from .. import modules as M  # noqa: E402
from ..core import actions, executor, history  # noqa: E402
from ..core import env as E  # noqa: E402
from ..core.state import Rice  # noqa: E402

COLS, CW, CH = 150, 9, 20
NAMES = ["black", "red", "green", "yellow", "blue", "magenta", "cyan", "white"]


def status_runs(data: dict):
    rice = Rice()
    rice.load_dict(data, trusted=True)
    plan = M.get("tmux").build(rice, E.detect())
    plan.actions = [a for a in plan.actions if isinstance(a, actions.FileWrite)]
    res = executor.Executor().apply([plan], "preview tmux")
    sock = tempfile.mkdtemp(prefix="lr-tmux-sock-")
    env = dict(os.environ, TMUX_TMPDIR=sock)
    env.pop("TMUX", None)

    def t(*a):
        return subprocess.run(["tmux", "-f", "/dev/null", *a], env=env, capture_output=True, text=True,
                              timeout=10).stdout
    t("new-session", "-d", "-s", "work", "-n", "nvim", "-x", str(COLS), "-y", "10", "-c", HOME)
    t("new-window", "-d", "-n", "zsh")
    t("new-window", "-d", "-n", "htop")
    t("source-file", os.path.join(HOME, ".config/tmux/linuxricer.conf"))
    base = t("show", "-gv", "status-style").strip()
    left = t("display", "-p", "#{T:status-left}").rstrip("\n")
    wins = []
    for w in t("list-windows", "-F", "#{window_index}").split():
        cur = t("display", "-p", "-t", f":{w}", "#{window_active}").strip() == "1"
        fmt = "window-status-current-format" if cur else "window-status-format"
        wins.append(t("display", "-p", "-t", f":{w}", "#{T:" + fmt + "}").rstrip("\n"))
    sep = t("show", "-gwv", "window-status-separator").rstrip("\n")
    right = t("display", "-p", "#{T:status-right}").rstrip("\n")
    t("kill-server")
    if res.txn_id:
        history.restore(next(x for x in history.list_transactions() if x.id == res.txn_id))
    return [("L", parse(left, base)), ("W", parse(sep.join(wins), base)), ("R", parse(right, base))], base, \
        list(rice.palette.ansi)


def style(spec: str, cur: dict) -> dict:
    cur = dict(cur)
    for part in spec.split(","):
        part = part.strip()
        if part.startswith("fg="):
            cur["fg"] = part[3:]
        elif part.startswith("bg="):
            cur["bg"] = part[3:]
        elif part in ("bold", "nobold"):
            cur["bold"] = part == "bold"
        elif part in ("reverse", "noreverse"):
            cur["rev"] = part == "reverse"
        elif part == "none":
            cur["bold"], cur["rev"] = False, False
        elif part == "default":
            cur = {"fg": None, "bg": None, "bold": False}
    return cur


def parse(text: str, base: str) -> list:
    cur = style(base, {"fg": None, "bg": None, "bold": False})
    out = []
    for m in re.finditer(r"#\[([^\]]*)\]|([^#]+|#(?!\[))", text):
        if m.group(1) is not None:
            cur = style(m.group(1), cur)
        else:
            st = dict(cur)
            if st.get("rev"):
                st["fg"], st["bg"] = st.get("bg") or "#000000", st.get("fg")
            out.append((m.group(2), st))
    return out


def rgb(c, fallback, ansi):
    if c and not c.startswith("#"):
        c = c.lower().replace("colour", "color")
        idx = NAMES.index(c[6:]) + 8 if c.startswith("bright") and c[6:] in NAMES else \
            NAMES.index(c) if c in NAMES else int(c[5:]) if c.startswith("color") and c[5:].isdigit() and int(c[5:]) < 16 else None
        c = ansi[idx] if idx is not None else None
    c = c if c and c.startswith("#") else fallback
    return tuple(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))


def paint(rows: list, out: str, labels: bool = True) -> None:
    """rows = [(label, data)]"""
    rendered = [(name, *status_runs(data)) for name, data in rows]
    gap = 22 if labels else 0
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, COLS * CW, len(rendered) * (CH + gap))
    cr = cairo.Context(surf)
    cr.set_source_rgb(0.12, 0.12, 0.12)
    cr.paint()
    font = Pango.FontDescription.from_string("JetBrainsMono Nerd Font Mono 11")
    for r, (name, parts, base, ansi) in enumerate(rendered):
        y = r * (CH + gap) + (18 if labels else 0)
        bg0 = style(base, {"fg": None, "bg": None, "bold": False})
        cr.set_source_rgb(*rgb(bg0["bg"], "#000000", ansi))
        cr.rectangle(0, y, COLS * CW, CH)
        cr.fill()
        if labels:
            lay = PangoCairo.create_layout(cr)
            lay.set_font_description(Pango.FontDescription.from_string("Sans 9"))
            lay.set_text(name, -1)
            cr.set_source_rgb(0.85, 0.85, 0.85)
            cr.move_to(4, y - 16)
            PangoCairo.show_layout(cr, lay)
        segs = dict(parts)
        width = lambda runs: sum(len(t) for t, _ in runs)  # noqa: E731
        for key, x0 in (("L", 0), ("W", width(segs["L"])), ("R", COLS - width(segs["R"]))):
            x = x0
            for txt, st in segs[key]:
                for ch in txt:
                    cr.set_source_rgb(*rgb(st["bg"], bg0["bg"] or "#000000", ansi))
                    cr.rectangle(x * CW, y, CW, CH)
                    cr.fill()
                    lay = PangoCairo.create_layout(cr)
                    fd = font.copy()
                    if st["bold"] and ord(ch) < 0xE000:  # Nerd glyphs live in the regular face only
                        fd.set_weight(Pango.Weight.BOLD)
                    lay.set_font_description(fd)
                    lay.set_text(ch, -1)
                    cr.set_source_rgb(*rgb(st["fg"], bg0["fg"] or "#ffffff", ansi))
                    cr.move_to(x * CW, y + 1)
                    PangoCairo.show_layout(cr, lay)
                    x += 1
    surf.write_to_png(out)


if __name__ == "__main__":
    OUT, DATA, _extra = args()
    paint([(DATA.get("name", "Rice"), DATA)], OUT, labels=False)
