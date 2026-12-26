"""Prompts and tmux bars in the drawn looks: what a rice says in a terminal.

A prompt is a list of pieces (text, colour, background, bold), and so is a bar.
The looks write them (looks/); here each shell gets them in its own way.
"""

from __future__ import annotations

import datetime as dt
import re

from ...core import color as C
from . import tones
from .look import NOISES, Bar, Bit, Cell, Prompt
from .looks import LOOKS


def prompt(look: str, nerd: bool = True) -> Prompt:
    return LOOKS[look].prompt(nerd)


def colour(name: str, look: str, c: dict[str, str], dark: bool) -> str:
    if name.startswith("on:"):
        col = colour(name[3:], look, c, dark)
        return C.best_fg(col, "#ffffff", C.mix(c["bg"], "#000000", 0.3) if dark else "#000000")
    return c.get(name) or tones(look, c, dark)[name]


# ------------------------------------------------------------------------- zsh
def zsh(look: str, c: dict[str, str], dark: bool, nerd: bool, git: str) -> tuple[list[str], str, str]:
    """(lines before it, PROMPT, RPROMPT) for zsh with prompt_subst, both to go in plain quotes. ``git`` prints
    the branch, or nothing."""
    p = prompt(look, nerd)
    fill = {"dir": "%~", "user": "%n", "code": "%?", "n": "%!", "branch": "$_lr_b", "noise": "${_lr_noise[RANDOM%3+1]}"}

    def put(bits: list[Bit]) -> str:
        out = ""
        for b in bits:
            text = b.text.format(**fill)
            out += (f"%K{{{colour(b.bg, look, c, dark)}}}" if b.bg else "") + f"%F{{{colour(b.fg, look, c, dark)}}}" + (f"%B{text}%b" if b.bold else text) + "%f" + ("%k" if b.bg else "")
        return out
    before = [f"_lr_noise=({' '.join(repr(x) for x in NOISES)})", f"_lr_git() {{ local _lr_b=$({git}); _lr_b=${{_lr_b//\\%/%%}}; [[ -n $_lr_b ]] && print -rn -- \"{put(p.git)}\" }}"]
    return before, f"{put(p.top)}$(_lr_git)\n%(?.{_safe(put(p.good))}.{_safe(put(p.bad))}) ", f"%(?..{_safe(put(p.right))})"


def _safe(text: str) -> str:
    """Inside %(?.a.b) a closing bracket of our own would end the piece."""
    return text.replace(")", "%)")


# ------------------------------------------------------------------------ bash
def bash(look: str, c: dict[str, str], dark: bool, nerd: bool, hook: bool = True) -> str:
    """The lines that set PS1 (bash has no right side: what failed comes after the folder).

    PS1 gets the names of the variables, never what is in them: bash runs
    what it finds in PS1, and a branch can be called $(anything)."""
    p = prompt(look, nerd)
    fill = {"dir": "\\w", "user": "\\u", "code": "$_lr_code", "n": "\\!", "branch": "$_lr_b", "noise": "${_lr_noise[RANDOM%3]}"}

    def put(bits: list[Bit]) -> str:
        out = ""
        for b in bits:
            codes = "38;2;" + ";".join(map(str, C.to_rgb(colour(b.fg, look, c, dark)))) + (";1" if b.bold else "")
            if b.bg:
                codes += ";48;2;" + ";".join(map(str, C.to_rgb(colour(b.bg, look, c, dark))))
            out += f"\\[\\e[{codes}m\\]{b.text.format(**fill)}\\[\\e[0m\\]"
        return out
    lines = [f"_lr_noise=({' '.join(repr(x) for x in NOISES)})", "_lr_prompt() {", "  _lr_code=$?; local git=''",
             f"  _lr_b=$(git symbolic-ref --short HEAD 2>/dev/null) && git='{put(p.git)}'",
             f"  if [ $_lr_code -eq 0 ]; then PS1='{put(p.top)}'\"$git\"'\\n{put(p.good)} '",
             f"  else PS1='{put(p.top)}'\"$git\"' {put(p.right)}\\n{put(p.bad)} '; fi", "}"]
    if hook:
        lines.append('case ";$PROMPT_COMMAND;" in *";_lr_prompt;"*) ;; *) PROMPT_COMMAND="_lr_prompt${PROMPT_COMMAND:+;$PROMPT_COMMAND}";; esac')
    return "\n".join(lines)


# -------------------------------------------------------------------- starship
KEYS = ("dir", "user", "branch", "code", "n", "noise")


def starship(look: str, c: dict[str, str], dark: bool, nerd: bool) -> str:
    """A starship.toml without its palette. Starship doesn't know how many commands there were, so an episode is a day of the year."""
    p = prompt(look, nerd)

    def put(bits: list[Bit], **fill: str) -> str:
        out = ""
        for b in bits:
            text = "".join("\\\\" + ch if ch in "[]()$" else ch for ch in b.text)  # its own signs, escaped for TOML as well
            for k in KEYS:
                text = text.replace("{" + k + "}", fill.get(k, ""))
            style = f"{'bold ' if b.bold else ''}fg:{colour(b.fg, look, c, dark)}" + (f" bg:{colour(b.bg, look, c, dark)}" if b.bg else "")
            out += f"[{text}]({style})"
        return out
    # who, then where: each module writes its own part of the first line
    cut = next(i for i, b in enumerate(p.top) if "{dir}" in b.text)
    if any("{user}" in b.text for b in p.top) and nerd:
        cut -= 1  # the round end of the pill goes with the folder
    head, here = p.top[:cut], p.top[cut:]
    first = "$username" if any("{user}" in b.text for b in head) else "$time" if any("{n}" in b.text for b in head) else ""
    if head and not first:
        here, head = p.top, []
    return f"""add_newline = true
palette = "linuxricer"
format = "{first}$directory$git_branch$fill$status$line_break$character"

[username]
show_always = true
format = "{put(head, user="$user") if first == "$username" else ""}"

[time]
disabled = {"false" if first == "$time" else "true"}
time_format = "%-j"
format = "{put(head, n="$time") if first == "$time" else ""}"

[directory]
truncation_length = 4
truncate_to_repo = false
format = "{put(here, dir="$path")}"

[git_branch]
format = "{put(p.git, branch="$branch")}"

[fill]
symbol = " "

[status]
disabled = false
format = "{put(p.right, code="$status", noise=NOISES[0])}"

[character]
success_symbol = "{put(p.good)}"
error_symbol = "{put(p.bad)}"
vimcmd_symbol = "{put(p.good)}"
"""


# ------------------------------------------------------------------ oh my posh
def ohmyposh(look: str, c: dict[str, str], dark: bool, nerd: bool) -> list[dict]:
    """The blocks of an Oh My Posh theme. An episode is a day of the year here too."""
    p = prompt(look, nerd)
    fill = {"dir": "{{ .PWD }}", "user": "{{ .UserName }}", "branch": "{{ .HEAD }}", "code": "{{ .Code }}", "n": '{{ now | date "2" }}', "noise": NOISES[0]}

    def seg(b: Bit, when: str = "") -> dict:
        text = b.text
        for k in KEYS:
            text = text.replace("{" + k + "}", fill[k])
        out = {"type": "git" if "{branch}" in b.text else "text", "style": "plain", "foreground": colour(b.fg, look, c, dark),
               "template": ("<b>" + text + "</b>" if b.bold else text) if not when else "{{ if " + when + " }}" + text + "{{ end }}"}
        if b.bg:
            out["background"] = colour(b.bg, look, c, dark)
        return out
    return [{"type": "prompt", "alignment": "left", "segments": [seg(b) for b in (*p.top, *p.git)]},
            {"type": "prompt", "alignment": "right", "segments": [seg(b, "ne .Code 0") for b in p.right]},
            {"type": "prompt", "alignment": "left", "newline": True,
             "segments": [*(seg(b, "eq .Code 0") for b in p.good), *(seg(b, "ne .Code 0") for b in p.bad), {"type": "text", "style": "plain", "template": " "}]}]


# ------------------------------------------------------------------------ tmux
# what the shapes are called in fonts with symbols: (it begins, it ends)
EDGES = {"slant": ("\ue0ba", "\ue0bc"), "round": ("\ue0b6", "\ue0b4"), "point": ("\ue0b2", "\ue0b0"), "back": ("\ue0be", "\ue0b8"), "pixel": ("\ue0c5", "\ue0c4")}
JOINED = ("slant", "back")  # one slanted cut between two pieces, instead of an end and a beginning
_LEAP, _NEXT = "#{e|m:%Y,4}", "#{e|m:#{e|+:%Y,1},4}"
_XMAS = f"#{{?{_LEAP},359,360}}"  # which day of the year it is
# What the text of a bar may hold, as tmux says it
WORDS = {
    "session": "#S", "n": "#I", "name": "#W", "dir": "#{b:pane_current_path}", "clock": "%H:%M", "windows": "#{session_windows}", "day": "%j", "date": "%-m月%-d日",
    "left": "#{e|-:#{?#{e|m:%Y,4},366,367},%j}", "year": "#{e|+:%Y,1}", "fuse": "#{=/#{e|-:13,%m}/;l:┈┈┈┈┈┈┈┈┈┈┈┈}",
    "sleeps": f"#{{?#{{e|==:%j,{_XMAS}}},merry Christmas!,sleeps left: #{{?#{{e|>:%j,{_XMAS}}},#{{e|-:#{{?{_LEAP},#{{?{_NEXT},724,725}},725}},%j}},#{{e|-:{_XMAS},%j}}}}}}",
    "act": "#{?#{e|<:%H,12},I,#{?#{e|<:%H,18},II,III}}", "sun": "#{?#{e|<:%H,7},☾,#{?#{e|<:%H,19},☀,☾}}",
    "count": "#{?#{e|<:%H,6},at large,#{?#{e|<:%H,18},asleep,at large}}",
    "shift": "#{?#{e|<:%H,6},night,#{?#{e|<:%H,14},early,#{?#{e|<:%H,22},late,night}}}",
}


def now(t: dt.datetime, **own: str) -> dict[str, str]:
    """The same words as they would be shown at this moment."""
    leap, xmas = t.year % 4 == 0, dt.date(t.year, 12, 25)
    until = ((xmas if t.date() <= xmas else dt.date(t.year + 1, 12, 25)) - t.date()).days
    return {"session": "work", "n": "1", "name": "zsh", "dir": "rice", "clock": f"{t:%H:%M}", "windows": "3", "day": f"{t:%j}", "date": f"{t.month}月{t.day}日",
            "left": str(366 + leap - int(f"{t:%j}")), "year": str(t.year + 1), "fuse": "┈" * (13 - t.month), "sleeps": f"sleeps left: {until}" if until else "merry Christmas!",
            "act": "I" if t.hour < 12 else "II" if t.hour < 18 else "III", "sun": "☀" if 7 <= t.hour < 19 else "☾",
            "count": "asleep" if 6 <= t.hour < 18 else "at large", "shift": "early" if 6 <= t.hour < 14 else "late" if 14 <= t.hour < 22 else "night", **own}


def bar(look: str, c: dict[str, str], dark: bool) -> Bar:
    def on(col: str) -> str:
        return C.best_fg(col, "#ffffff", C.mix(c["bg"], "#000000", 0.3) if dark else "#000000")
    return LOOKS[look].bar(c, tones(look, c, dark), dark, on)


def ends(look: str, c: dict[str, str], dark: bool) -> tuple[str, str]:
    """How a button begins and ends in the look: like the pieces of its tmux bar. Needs a Nerd Font."""
    return EDGES[bar(look, c, dark).edge]


Edge = tuple[str, str, str, bool]  # shape, colour of the shape, what is behind it, and whether it begins something


def steps(b: Bar, cells: list[Cell], first: bool = False, last: bool = False) -> list[Cell | Edge]:
    """The pieces with the edges between them. ``first``, ``last``: this is where the screen begins or ends."""
    out: list[Cell | Edge] = []
    before = ""  # colour on the left of what comes; nothing is the bar
    for i, cell in enumerate(cells):
        solo = b.edge not in JOINED
        if cell.bg != before or (solo and cell.bg):
            if solo and before:
                out.append((b.edge, before, b.bg if b.apart or not cell.bg else cell.bg, False))
            if solo and before and cell.bg and b.apart:
                out.append(Cell(" ", b.fg))
            if solo and cell.bg:
                if not before or b.apart:
                    if not (first and i == 0 and b.edge == "point"):
                        out.append((b.edge, cell.bg, b.bg, True))
            elif not solo and not (first and i == 0):
                out.append((b.edge, before or b.bg, cell.bg or b.bg, False))
        if cell.text:
            out.append(cell)
        before = cell.bg
    if before and not (last and b.edge != "round"):
        out.append((b.edge, before, b.bg, False))
    return out


def tmux(look: str, c: dict[str, str], dark: bool, nerd: bool) -> list[str]:
    b = bar(look, c, dark)

    def put(cells: list[Cell], first: bool = False, last: bool = False) -> str:
        out = ""
        for x in steps(b, cells, first, last):
            if isinstance(x, tuple):
                if nerd:
                    out += f"#[fg={x[1]},bg={x[2]},nobold]{EDGES[x[0]][not x[3]]}"
            else:
                text = x.text if nerd or not x.bg or x.text.startswith(" ") else f" {x.text} "
                for k, v in WORDS.items():
                    text = text.replace("{" + k + "}", v)
                out += f"#[fg={x.fg},bg={x.bg or b.bg},{'bold' if x.bold else 'nobold'}]{text}"
        return out + "#[default]"

    def inside(text: str) -> str:
        """In a condition the commas between colours have to be marked."""
        return re.sub(r"#\[[^]]*\]", lambda m: m.group(0).replace(",", "#,"), text)
    left = f"#{{?client_prefix,{inside(put([b.prefix, *b.left], True))},{inside(put(b.left, True))}}} "
    t = tones(look, c, dark)
    note = (t["marker"], t["on_marker"]) if LOOKS[look].shape.get("on") == "marker" else (c["accent"], c["accent_fg"])
    return ["set -g status on", "set -g status-justify left", f"set -g status-style 'bg={b.bg},fg={b.fg}'", f"set -g status-left '{left}'",
            "set -g status-right-length 120", "set -g status-left-length 90", f"set -g status-right '{put(b.right, last=True)}'",
            f"setw -g window-status-separator '{b.between}'", f"setw -g window-status-format '{put(b.tab)}'", f"setw -g window-status-current-format '{put(b.here)}'",
            f"set -g message-style 'bg={note[0]},fg={note[1]},bold'"]
