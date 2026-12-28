"""Shells and prompts: Bash, Zsh, Oh My Zsh, Oh My Posh, Starship, Bash-it, Fish."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

from ..core import color as C
from ..core import fsutil, ports, runner
from ..core.actions import FileWrite, Plan
from ..core.paths import APP_CONFIG, CONFIG, HOME
from ..core.state import DRAWN
from .base import Context, Module, Option, official_option
from .drawn import CHOICES, by_look, lines as drawn_lines


def zshrc() -> Path:
    zd = os.environ.get("ZDOTDIR")
    return Path(zd) / ".zshrc" if zd and os.path.isabs(zd) else HOME / ".zshrc"


BASHRC = HOME / ".bashrc"


def omz_dir() -> Path | None:
    text = fsutil.read_text(zshrc()) or ""
    m = re.search(r'^\s*export\s+ZSH=["\']?([^"\'\n]+)', text, re.M)
    if m:
        p = Path(os.path.expandvars(m.group(1).replace("~", str(HOME)).replace("$HOME", str(HOME))))
        if p.is_dir():
            return p
    for cand in (HOME / ".oh-my-zsh", HOME / ".local/share/oh-my-zsh", Path("/usr/share/oh-my-zsh")):
        if (cand / "oh-my-zsh.sh").is_file():
            return cand
    return None


def omz_custom(base: Path) -> Path:
    text = fsutil.read_text(zshrc()) or ""
    m = re.search(r'^\s*(?:export\s+)?ZSH_CUSTOM=["\']?([^"\'\n]+)', text, re.M)
    if m:
        return Path(os.path.expandvars(m.group(1).replace("~", str(HOME)).replace("$HOME", str(HOME))))
    if base.is_relative_to(HOME):
        return base / "custom"
    return HOME / ".oh-my-zsh-custom"


def _has_outside(text: str | None, pattern: str, tag: str, comment=fsutil.HASH) -> bool:
    return bool(re.search(pattern, fsutil.remove_block(text or "", tag, comment), re.M))


def _shell_choices():
    return [("auto", "Auto (shells you use)"), ("zsh", "Zsh only"), ("bash", "Bash only"), ("both", "Bash and Zsh")]


def _targets(choice: str) -> list[tuple[str, Path]]:
    out = []
    if choice in ("zsh", "both") or (choice == "auto" and (zshrc().exists() or runner.which("zsh"))):
        out.append(("zsh", zshrc()))
    if choice in ("bash", "both") or (choice == "auto" and BASHRC.exists()):
        out.append(("bash", BASHRC))
    return out


def _tc(hex_: str) -> str:
    r, g, b = C.to_rgb(hex_)
    return f"38;2;{r};{g};{b}"


# ------------------------------------------------------------------ bash
class BashPrompt(Module):
    id = "bash"
    rice_default = False
    name = "Bash prompt"
    category = "shell"
    icon = "lr-shell-symbolic"
    description = "A palette-coloured PS1 with git branch, no plugins needed."
    binaries = ["bash"]
    options = [Option("style", "Prompt style", "choice", by_look("twoline", hud="hud", graffiti="graffiti"),
                      choices=[("minimal", "Minimal"), ("twoline", "Two-line"), ("hud", "HUD"),
                               ("graffiti", "Graffiti sticker"), ("classic", "Classic user@host"), *CHOICES])]
    apply_note = "Open a new terminal to see the prompt."

    def plan(self, ctx: Context) -> Plan:
        c = ctx.c
        E = lambda col: f"\\[\\e[{_tc(c[col])}m\\]"  # noqa: E731
        B = "\\[\\e[1m\\]"
        R = "\\[\\e[0m\\]"
        style = ctx.o["style"]
        if style in DRAWN:
            drawn = "\n".join("  " + ln for ln in drawn_lines.bash(style, c, ctx.dark, ctx.style.get("nerd_font", True)).splitlines())
            body = f'if [ -z "$STARSHIP_SHELL" ]; then\n{drawn}\nfi'
            return Plan("Bash prompt").add(FileWrite(BASHRC, lambda old: fsutil.upsert_block(old, "prompt", body)))
        git = '$(_lr_git)'
        K = lambda col: f"\\[\\e[{_tc(c[col]).replace('38;', '48;', 1)}m\\]"  # noqa: E731
        if style == "graffiti":
            sep = "\ue0bc" if ctx.style.get("nerd_font", True) else ""
            ps1 = (f"{K('accent')}{E('ink')}{B} ${{USER^^}} {R}{E('accent')}{sep}{R} {E('cyan')}{B}\\w{R}"
                   f"{E('yellow')}{git}{R}\\n{E('accent2')}{B}❯{R} ")
        elif style == "minimal":
            ps1 = f"{E('accent')}{B}\\W{R}{E('muted')}{git}{R} {E('accent2')}❯{R} "
        elif style == "hud":
            ps1 = (f"{E('red')}{B}//{R} {E('accent')}{B}\\u{R}{E('fg')}@\\h{R} {E('blue')}\\w{R}{E('yellow')}{git}{R}"
                   f"\\n{E('red')}{B}└─{E('accent')}❯{R} ")
        elif style == "classic":
            ps1 = f"{E('green')}{B}\\u@\\h{R}:{E('blue')}{B}\\w{R}{E('muted')}{git}{R}\\$ "
        else:
            ps1 = (f"{E('border')}╭─{R} {E('accent')}{B}\\u{R} {E('muted')}in{R} {E('accent2')}{B}\\w{R}"
                   f"{E('green')}{git}{R}\\n{E('border')}╰─{E('accent')}❯{R} ")
        body = ("_lr_git() { local b; b=$(git symbolic-ref --short HEAD 2>/dev/null) || return; printf ' (%s)' \"$b\"; }\n"
                f"if [ -z \"$STARSHIP_SHELL\" ]; then\n  PS1='{ps1}'\nfi")
        return Plan("Bash prompt").add(FileWrite(BASHRC, lambda old: fsutil.upsert_block(old, "prompt", body)))


# ------------------------------------------------------------------- zsh
def _zsh_default_prompt(ctx: Context) -> str:
    text = fsutil.read_text(zshrc()) or ""
    if omz_dir() or "starship init" in text or "powerlevel10k" in text or "oh-my-posh" in text:
        return "none"
    return by_look("twoline")(ctx)


class Zsh(Module):
    id = "zsh"
    name = "Zsh"
    category = "shell"
    icon = "lr-shell-symbolic"
    description = "Prompt plus colours for zsh-syntax-highlighting and zsh-autosuggestions."
    binaries = ["zsh"]
    packages = {"debian": ["zsh", "zsh-syntax-highlighting", "zsh-autosuggestions"],
                "arch": ["zsh", "zsh-syntax-highlighting", "zsh-autosuggestions"]}
    options = [Option("prompt", "Prompt", "choice", _zsh_default_prompt,
                      choices=[("none", "Keep my prompt"), ("minimal", "Minimal"), ("twoline", "Two-line"),
                               ("hud", "HUD"), ("graffiti", "Graffiti sticker"), *CHOICES],
                      subtitle="Choose 'Keep' when using Oh My Zsh, Starship or Powerlevel10k"),
               Option("highlight", "Syntax-highlighting colours", "bool", True),
               Option("autosuggest", "Autosuggestion colour", "bool", True),
               Option("ls_colors", "Colourful completion menu", "bool", True),
               official_option()]
    apply_note = "Open a new terminal (or run 'exec zsh') to see the changes."

    def plan(self, ctx: Context) -> Plan:
        c, o = ctx.c, ctx.o
        lines: list[str] = []
        if o["prompt"] in DRAWN:
            before, p, rp = drawn_lines.zsh(o["prompt"], c, ctx.dark, ctx.style.get("nerd_font", True), "git symbolic-ref --short HEAD 2>/dev/null")
            lines += ["setopt prompt_subst", *before, f"PROMPT=$'{p}'", f"RPROMPT=$'{rp}'"]
        elif o["prompt"] != "none":
            f = lambda col: f"%F{{{c[col]}}}"  # noqa: E731
            lines += ["autoload -Uz vcs_info add-zsh-hook", "add-zsh-hook precmd vcs_info", "setopt prompt_subst",
                      f"zstyle ':vcs_info:git:*' formats ' {f('green')}(%b)%f'"]
            k = lambda col: f"%K{{{c[col]}}}"  # noqa: E731
            vcs = "${vcs_info_msg_0_}"  # expanded at prompt time (prompt_subst)
            if o["prompt"] == "minimal":
                p = f"{f('accent')}%B%1~%b%f{vcs} {f('accent2')}❯%f "
                rp = ""
            elif o["prompt"] == "graffiti":
                sep = "\ue0bc" if ctx.style.get("nerd_font", True) else ""
                p = (f"{k('accent')}{f('ink')}%B ${{(U)USER}} %b%f%k{f('accent')}{sep}%f {f('cyan')}%B%~%b%f{vcs}"
                     f"\\n{f('accent2')}%B❯%b%f ")
                rp = f"%(?..{k('accent2')}{f('ink')}%B ✘ %? %b%f%k)"
            elif o["prompt"] == "hud":
                p = (f"{f('red')}%B//%b%f {f('accent')}%B%n%b%f{f('fg')}@%m%f {f('blue')}%~%f{vcs}"
                     f"\\n{f('red')}%B└─{f('accent')}❯%b%f ")
                rp = f"%(?.{f('accent')}READY.{f('red')}ERR:%?)%f {f('yellow')}%D{{%H:%M}}%f"
            else:
                p = (f"{f('border')}╭─%f {f('accent')}%B%n%b%f {f('muted')}in%f {f('accent2')}%B%~%b%f{vcs}"
                     f"\\n{f('border')}╰─{f('accent')}❯%f ")
                rp = f"%(?..{f('red')}✘ %?%f)"
            lines += [f"PROMPT=$'{p}'", f"RPROMPT=$'{rp}'"]
        official_hl = o["highlight"] and o["official"] and ports.text(ctx.p, "zsh_highlight")
        if official_hl:  # upstream file: ZSH_HIGHLIGHT_* assignments only
            lines.append(f"# {ports.label(ctx.p)} zsh-syntax-highlighting colours")
            lines += [ln for ln in official_hl.splitlines() if ln.startswith(("ZSH_HIGHLIGHT_", "typeset -gA ZSH_HIGHLIGHT"))]
        elif o["highlight"]:
            hl = {"default": "fg", "unknown-token": "red", "reserved-word": "magenta", "alias": "accent",
                  "builtin": "accent", "function": "accent", "command": "accent", "precommand": "accent2",
                  "commandseparator": "muted", "path": "fg,underline", "globbing": "yellow",
                  "single-hyphen-option": "yellow", "double-hyphen-option": "yellow",
                  "single-quoted-argument": "green", "double-quoted-argument": "green",
                  "dollar-quoted-argument": "green", "redirection": "cyan", "comment": "muted",
                  "arg0": "accent"}
            lines.append("typeset -gA ZSH_HIGHLIGHT_STYLES")
            for k, v in hl.items():
                role, _, extra = v.partition(",")
                lines.append(f"ZSH_HIGHLIGHT_STYLES[{k}]='fg={c[role]}{(',' + extra) if extra else ''}'")
        if o["autosuggest"]:
            lines.append(f"ZSH_AUTOSUGGEST_HIGHLIGHT_STYLE='fg={c['muted']}'")
        if o["ls_colors"]:
            lines.append("zstyle ':completion:*' menu select")
            lines.append(f"zstyle ':completion:*:descriptions' format '%F{{{c['accent']}}}-- %d --%f'")
        return Plan("Zsh").add(FileWrite(zshrc(), lambda old: fsutil.upsert_block(old, "zsh", "\n".join(lines))))


# ------------------------------------------------------------- oh my zsh
FOLLOW = r"""
# Added by LinuxRicer: a shell that is open reads this file again when a rice has changed it.
if [[ -z $_lr_theme ]]; then
  typeset -g _lr_theme=${${(%):-%x}:A} _lr_seen=
  zmodload -F zsh/stat b:zstat 2>/dev/null
  _lr_follow() {
    local -a now
    zstat -A now +mtime -- $_lr_theme 2>/dev/null || return 0
    if [[ $now[1] != $_lr_seen ]]; then
      [[ -n $_lr_seen ]] && { RPROMPT=; source $_lr_theme }
      _lr_seen=$now[1]
    fi
    return 0
  }
  autoload -Uz add-zsh-hook && add-zsh-hook precmd _lr_follow && _lr_follow
fi
"""


def _omz_rich(ctx: Context, style: str) -> str:
    """Structurally different Oh My Zsh prompts (not just recoloured): powerline
    segments, icon bubbles, bracket blocks and Pure. Each defines its own small
    git segment from Oh My Zsh's git_current_branch / parse_git_dirty."""
    c = ctx.c
    nerd = ctx.style.get("nerd_font", True)
    ink = c["bg_deep"] if ctx.dark else c["bg"]
    F = lambda h: f"%F{{{h}}}"  # noqa: E731
    K = lambda h: f"%K{{{h}}}"  # noqa: E731
    br = "\ue0a0 " if nerd else ""
    if style == "powerline":
        sep, rsep = ("\ue0b0", "\ue0b2") if nerd else ("", "")
        git = (f"_lr_git() {{\n  local b=$(git_current_branch 2>/dev/null); [[ -z $b ]] && {{ print -n '%k{F(c['surface'])}{sep}%f'; return }}\n"
               f"  local col='{c['green']}'; [[ -n $(parse_git_dirty) ]] && col='{c['yellow']}'\n"
               f"  print -n \"%K{{$col}}{F(c['surface'])}{sep}{F(ink)} {br}$b %k%F{{$col}}{sep}%f\"\n}}\n")
        return (git + f"PROMPT='{K(c['accent'])}{F(ink)}%B %n %b{K(c['surface'])}{F(c['accent'])}{sep}"
                f"{F(c['fg'])} %~ $(_lr_git)%f%k\n%(?.{F(c['accent'])}.{F(c['red'])})❯%f '\n"
                f"RPROMPT='%(?..{F(c['red'])}{rsep}{K(c['red'])}{F(ink)} %? %k%f){F(c['surface'])}{rsep}"
                f"{K(c['surface'])}{F(c['muted'])} %D{{%H:%M}} %k%f'")
    if style == "bubbles":
        l, r = ("\ue0b6", "\ue0b4") if nerd else ("[", "]")
        ic = {"user": "\uf007 ", "dir": "\uf07c ", "git": "\ue0a0 ", "time": "\uf017 "} if nerd else \
            {"user": "", "dir": "", "git": "", "time": ""}

        def bub(col: str, icon: str, text: str) -> str:
            return f"{F(col)}{l}{K(col)}{F(ink)}{icon}{text}%k{F(col)}{r}%f"
        git = (f"_lr_git() {{\n  local b=$(git_current_branch 2>/dev/null); [[ -z $b ]] && return\n"
               f"  local col='{c['green']}'; [[ -n $(parse_git_dirty) ]] && col='{c['yellow']}'\n"
               f"  print -n \" %F{{$col}}{l}%K{{$col}}{F(ink)}{ic['git']}$b%k%F{{$col}}{r}%f\"\n}}\n")
        return (git + f"PROMPT='{bub(c['accent'], ic['user'], '%n')} {bub(c['accent2'], ic['dir'], '%2~')}$(_lr_git)\n"
                f"%(?.{F(c['accent'])}.{F(c['red'])})%B❯%b%f '\n"
                f"RPROMPT='%(?..{bub(c['red'], '', '%?')} ){bub(c['surface'], ic['time'], '%D{%H:%M}')}'")
    if style == "blocks":
        git = (f"_lr_git() {{\n  local b=$(git_current_branch 2>/dev/null); [[ -z $b ]] && return\n"
               f"  local d=''; [[ -n $(parse_git_dirty) ]] && d='{F(c['yellow'])}*'\n"
               f"  print -n \"{F(c['border'])}─[{F(c['green'])}git:$b$d{F(c['border'])}]%f\"\n}}\n")
        return (git + f"PROMPT='{F(c['border'])}┌─[{F(c['accent'])}%B%n%b{F(c['muted'])}@{F(c['accent2'])}%m{F(c['border'])}]"
                f"─[{F(c['fg'])}%~{F(c['border'])}]$(_lr_git)\n{F(c['border'])}└─[%(?.{F(c['green'])}.{F(c['red'])})"
                f"%#{F(c['border'])}]%f '\n"
                f"RPROMPT='{F(c['border'])}[{F(c['muted'])}%D{{%H:%M:%S}}{F(c['border'])}]%f'")
    if style == "pure":
        git = (f"_lr_git() {{\n  local b=$(git_current_branch 2>/dev/null); [[ -z $b ]] && return\n"
               f"  local d=''; [[ -n $(parse_git_dirty) ]] && d='{F(c['accent2'])}*'\n"
               f"  print -n \" {F(c['muted'])}$b$d%f\"\n}}\n")
        return (git + f"PROMPT=$'\\n{F(c['blue'])}%~%f$(_lr_git) {F(c['yellow'])}%(1j.%j.)%f\\n"
                f"%(?.{F(c['magenta'])}.{F(c['red'])})❯%f '\nRPROMPT=''")
    return ""


def _omz_default(ctx: Context) -> str:
    if "nord" in ctx.p.name.lower().split() and ctx.style.get("flavor") not in DRAWN:
        return "agnoster"  # what people who use Nord have there
    style = by_look("powerline", soft="bubbles", retro="blocks", hud="hud", graffiti="graffiti")(ctx)
    if style == "powerline" and int(ctx.style.get("radius", 8)) <= 2:
        return "blocks"  # square rices get square prompts
    return style


def _agnoster(c: dict[str, str], dark: bool) -> str:
    """The agnoster theme that comes with Oh My Zsh, in these colours. Older copies of it know no
    names for them and take the ones of the terminal, which is in the same palette."""
    ground, words = c["bg_deep"] if dark else c["bg"], c["fg"]

    def on(k: str) -> str:
        return C.best_fg(c[k], ground, words)
    pairs = {"DIR": "blue", "GIT_CLEAN": "green", "GIT_DIRTY": "yellow", "BZR_CLEAN": "green", "BZR_DIRTY": "yellow", "HG_CLEAN": "green",
             "HG_CHANGED": "yellow", "HG_NEWFILE": "red", "VENV": "cyan", "AWS": "green", "AWS_PROD": "red"}
    set_ = {f"{k}_{x}": v for k, role in pairs.items() for x, v in (("BG", c[role]), ("FG", on(role)))}
    set_.update({"CONTEXT_BG": c["surface"], "CONTEXT_FG": c["fg"], "STATUS_BG": c["surface"], "STATUS_FG": c["fg"],
                 **{f"STATUS_{k}_FG": C.ensure_contrast(c[role], c["surface"], 3.5) for k, role in (("RETVAL", "red"), ("ROOT", "yellow"), ("JOB", "cyan"))}})
    return ("".join(f"AGNOSTER_{k}='{v}'\n" for k, v in set_.items())
            + f"CURRENT_FG='{ground}'\nRPROMPT=''\n[[ -r $ZSH/themes/agnoster.zsh-theme ]] && source $ZSH/themes/agnoster.zsh-theme")


class OhMyZsh(Module):
    id = "ohmyzsh"
    name = "Oh My Zsh"
    category = "shell"
    icon = "lr-shell-symbolic"
    description = "Generates a palette-matched Oh My Zsh theme and selects it."
    config_markers = [".oh-my-zsh"]
    install_note = ("LinuxRicer never runs remote install scripts. Install Oh My Zsh yourself from the official "
                    "project if you want it.")
    url = "https://ohmyz.sh"
    options = [Option("style", "Theme style", "choice", _omz_default,
                      choices=[("powerline", "Powerline segments"), ("agnoster", "Agnoster"), ("bubbles", "Rounded bubbles with icons"),
                               ("blocks", "Bracket blocks (square)"), ("pure", "Pure (airy, two lines)"),
                               ("twoline", "Two-line frame"), ("hud", "HUD"), ("graffiti", "Graffiti sticker"),
                               ("arrow", "Arrow"), ("minimal", "Minimal"), *CHOICES]),
               official_option()]
    apply_note = "Terminals you open from now on follow every rice. Those that were open before the first one need 'exec zsh' once."

    def detect(self, env):
        from .base import Detection
        d = omz_dir()
        return Detection(d is not None, ["config"] if d else [], str(d or ""))

    def plan(self, ctx: Context) -> Plan:
        base = omz_dir()
        plan = Plan("Oh My Zsh")
        if base is None:
            plan.notes.append("Oh My Zsh was not found.")
            return plan
        c = ctx.c
        f = lambda col: f"%F{{{c[col]}}}"  # noqa: E731
        git = (f"ZSH_THEME_GIT_PROMPT_PREFIX=' {f('muted')}git:({f('green')}'\n"
               f"ZSH_THEME_GIT_PROMPT_SUFFIX='%f{f('muted')})%f'\n"
               f"ZSH_THEME_GIT_PROMPT_DIRTY=' {f('yellow')}✗%f'\nZSH_THEME_GIT_PROMPT_CLEAN=' {f('green')}✓%f'\n")
        style = ctx.o["style"]
        prompt = _omz_rich(ctx, style)
        if prompt:
            git = ""
        elif style == "agnoster":
            git, prompt = "", _agnoster(c, ctx.dark)
        elif style in DRAWN:
            git = ""
            before, p, rp = drawn_lines.zsh(style, c, ctx.dark, ctx.style.get("nerd_font", True), "git_current_branch 2>/dev/null")
            prompt = "\n".join([*before, f"PROMPT=$'{p}'", f"RPROMPT=$'{rp}'"])
        elif style == "graffiti":
            k = lambda col: f"%K{{{c[col]}}}"  # noqa: E731
            sep = "\ue0bc" if ctx.style.get("nerd_font", True) else ""
            prompt = (f"PROMPT='{k('accent')}{f('ink')}%B ${{(U)USER}} %b%f%k{f('accent')}{sep}%f {f('cyan')}%B%~%b%f$(git_prompt_info)\n"
                      f"{f('accent2')}%B❯%b%f '\nRPROMPT='%(?..{k('accent2')}{f('ink')}%B ✘ %? %b%f%k)'")
        elif style == "hud":
            prompt = (f"PROMPT='{f('red')}%B//%b%f {f('accent')}%B%n%b%f{f('fg')}@%m%f {f('blue')}%~%f$(git_prompt_info)\n"
                      f"{f('red')}%B└─{f('accent')}❯%b%f '\n"
                      f"RPROMPT='%(?.{f('accent')}READY.{f('red')}ERR:%?)%f {f('yellow')}%D{{%H:%M}}%f'")
        elif style == "arrow":
            prompt = f"PROMPT='%(?.{f('green')}.{f('red')})➜%f {f('accent')}%B%c%b%f$(git_prompt_info) '"
        elif style == "minimal":
            prompt = f"PROMPT='{f('accent')}%1~%f$(git_prompt_info) {f('accent2')}❯%f '"
        elif not prompt:
            prompt = (f"PROMPT='{f('border')}╭─%f {f('accent')}%B%n%b%f {f('muted')}in%f {f('accent2')}%B%~%b%f$(git_prompt_info)\n"
                      f"{f('border')}╰─{f('accent')}❯%f '\nRPROMPT='%(?..{f('red')}✘ %?%f)'")
        theme = f"# LinuxRicer Oh My Zsh theme ({ctx.p.name}). Visual only.\nsetopt prompt_subst\n{git}{prompt}\n"
        official = ctx.o["official"] and ports.text(ctx.p, "ohmyzsh")
        if official:
            theme = f"# {ports.label(ctx.p)} Oh My Zsh theme, installed by LinuxRicer (unchanged upstream file)\n" + official
        plan.add(FileWrite(omz_custom(base) / "themes/linuxricer.zsh-theme", theme.rstrip("\n") + "\n" + FOLLOW),
                 FileWrite(zshrc(), lambda old: fsutil.replace_assignment(
                     old, r'^\s*ZSH_THEME=.*$', 'ZSH_THEME="linuxricer"', append_if_missing=False)))
        return plan


# --------------------------------------------------------------- starship
def _starship(ctx: Context) -> str:
    c, o = ctx.c, ctx.o
    nerd = ctx.style.get("nerd_font", True)
    if o["preset"] in DRAWN:
        return f"# LinuxRicer Starship preset '{o['preset']}' - {ctx.p.name}\n" + drawn_lines.starship(o["preset"], c, ctx.dark, nerd) + (
            "\n[palettes.linuxricer]\n" + "".join(f'{k} = "{c[k]}"\n' for k in ("bg", "surface", "fg", "muted", "accent", "accent2", "red", "green", "yellow", "blue")))
    pal = ["[palettes.linuxricer]"] + [f'{k} = "{c[k]}"' for k in (
        "bg", "bg_alt", "surface", "fg", "muted", "accent", "accent2", "accent_fg", "red", "green", "yellow",
        "blue", "magenta", "cyan", "orange", "ink")]
    preset = o["preset"]
    git_sym = "\ue0a0 " if nerd else ""  # as escapes: written out, these signs were lost once without a word
    dir_sym = "\uf07c " if nerd else ""
    if preset == "powerline" and nerd:
        fmt = ('format = """\n[\ue0b6](accent)$username[\ue0b0](bg:accent2 fg:accent)$directory[\ue0b0](fg:accent2 bg:surface)'
               '$git_branch$git_status[\ue0b0](fg:surface)$fill$cmd_duration$time\n$character"""')
        mods = f"""
[username]
show_always = true
style_user = "bg:accent fg:accent_fg bold"
style_root = "bg:accent fg:red bold"
format = "[ $user ]($style)"

[directory]
style = "bg:accent2 fg:bg bold"
format = "[ {dir_sym}$path ]($style)"
truncation_length = 3
truncation_symbol = "…/"

[git_branch]
symbol = "{git_sym}"
style = "bg:surface fg:fg"
format = "[ $symbol$branch ]($style)"

[git_status]
style = "bg:surface fg:yellow"
format = "[$all_status$ahead_behind ]($style)"

[fill]
symbol = " "

[time]
disabled = false
time_format = "%H:%M"
style = "fg:muted"
format = "[ $time]($style)"
"""
    elif preset == "graffiti":
        sl = "\ue0bc" if nerd else ""
        fmt = (f'format = """\n$username[{sl}](fg:accent bg:accent2)$directory[{sl}](fg:accent2 bg:cyan)'
               f'$git_branch$git_status[{sl}](fg:cyan)$fill$cmd_duration $time\n$character"""')
        mods = f"""
[username]
show_always = true
style_user = "bold bg:accent fg:ink"
style_root = "bold bg:red fg:ink"
format = "[ $user ]($style)"

[directory]
style = "bold bg:accent2 fg:ink"
format = "[ {dir_sym}$path ]($style)"
truncation_length = 3

[git_branch]
symbol = "{git_sym}"
style = "bold bg:cyan fg:ink"
format = "[ $symbol$branch ]($style)"

[git_status]
style = "bg:cyan fg:ink"
format = "[$all_status$ahead_behind ]($style)"

[fill]
symbol = " "

[time]
disabled = false
time_format = "%H:%M"
format = "[ $time ](bold bg:yellow fg:ink)"
"""
    elif preset == "pills" and nerd:
        fmt = ('format = """\n[\ue0b6](surface)[$directory](bg:surface)[\ue0b4](surface) $git_branch$git_status$fill$cmd_duration'
               '\n$character"""')
        mods = f"""
[directory]
style = "bg:surface fg:accent bold"
format = "[{dir_sym}$path]($style)"
truncation_length = 3

[git_branch]
symbol = "{git_sym}"
style = "fg:accent2"
format = "[\ue0b6](surface)[$symbol$branch]($style bg:surface)[\ue0b4](surface)"

[git_status]
style = "fg:yellow"
format = " [$all_status$ahead_behind]($style)"

[fill]
symbol = " "
"""
    elif preset == "hud":
        fmt = ('format = """\n[//](bold red) $username[@$hostname](fg) $directory$git_branch$git_status$fill$status $time'
               '\n[└─](bold red)$character"""')
        mods = """
[username]
show_always = true
style_user = "bold accent2"
format = "[$user]($style)"

[hostname]
ssh_only = false
format = "$hostname"

[directory]
style = "blue"
truncation_length = 4
format = "[$path]($style) "

[git_branch]
style = "yellow"
format = "[git:$branch]($style)"

[git_status]
style = "red"
format = "[ $all_status]($style)"

[status]
disabled = false
format = "[ERR:$status](bold red)"
success_symbol = "[READY](bold accent2)"

[fill]
symbol = " "

[time]
disabled = false
time_format = "%H:%M"
format = "[$time](yellow)"
"""
    else:
        fmt = 'format = "$directory$git_branch$git_status$cmd_duration$line_break$character"'
        mods = f"""
[directory]
style = "bold accent"
truncation_length = 3

[git_branch]
symbol = "{git_sym}"
style = "accent2"
format = "[$symbol$branch]($style) "

[git_status]
style = "yellow"
"""
    char = """
[character]
success_symbol = "[❯](bold accent)"
error_symbol = "[❯](bold red)"
vimcmd_symbol = "[❮](bold green)"

[cmd_duration]
style = "muted"
format = " [took $duration]($style)"
"""
    return (f"# LinuxRicer Starship preset '{preset}' - {ctx.p.name}\n"
            f"add_newline = true\npalette = \"linuxricer\"\n{fmt}\n{mods}{char}\n" + "\n".join(pal) + "\n")


class Starship(Module):
    id = "starship"
    name = "Starship"
    category = "shell"
    icon = "lr-prompt-symbolic"
    description = "Cross-shell prompt. Generates a palette-based preset in its own file."
    binaries = ["starship"]
    packages = {"debian": ["starship"], "arch": ["starship"], "fedora": ["starship"]}
    options = [Option("preset", "Preset", "choice",
                      by_look("powerline", hud="hud", soft="pills", retro="minimal", graffiti="graffiti"),
                      choices=[("powerline", "Powerline (Nerd Font)"), ("pills", "Rounded pills (Nerd Font)"),
                               ("graffiti", "Graffiti stickers"), ("hud", "HUD"), ("minimal", "Minimal"), *CHOICES]),
               Option("shells", "Enable in", "choice", "auto", choices=_shell_choices()),
               Option("init", "Add starship init to shell", "bool", True,
                      subtitle="Skipped automatically if your rc file already initialises Starship"),
               official_option()]
    apply_note = "Open a new terminal to see the prompt."

    def plan(self, ctx: Context) -> Plan:
        cfg = APP_CONFIG / "starship.toml"
        official = ctx.o["official"] and ports.text(ctx.p, "starship")
        plan = Plan("Starship").add(FileWrite(cfg, official or _starship(ctx)))
        for sh, rc in _targets(ctx.o["shells"]):
            def edit(old, sh=sh):
                body = f'export STARSHIP_CONFIG="{cfg}"'
                if ctx.o["init"] and not _has_outside(old, r"starship\s+init", "starship"):
                    body += f'\ncommand -v starship >/dev/null 2>&1 && eval "$(starship init {sh})"'
                return fsutil.upsert_block(old, "starship", body)
            plan.add(FileWrite(rc, edit))
        if CONFIG.joinpath("fish/config.fish").exists() and runner.which("fish"):
            plan.add(FileWrite(CONFIG / "fish/conf.d/linuxricer-starship.fish",
                               f'set -gx STARSHIP_CONFIG "{cfg}"\n'))
        return plan


# ------------------------------------------------------------- oh my posh
class OhMyPosh(Module):
    id = "ohmyposh"
    name = "Oh My Posh"
    category = "shell"
    icon = "lr-prompt-symbolic"
    description = "Prompt engine. Generates a palette-driven config and init line."
    binaries = ["oh-my-posh"]
    install_note = "Oh My Posh is not in Debian's repositories. Install it from the official project if you want it."
    url = "https://ohmyposh.dev"
    options = [Option("shells", "Enable in", "choice", "auto", choices=_shell_choices()),
               Option("style", "Style", "choice", by_look("powerline"),
                      choices=[("powerline", "Powerline (Nerd Font)"), ("diamond", "Diamond"), ("plain", "Plain"), *CHOICES])]

    def plan(self, ctx: Context) -> Plan:
        c = ctx.c
        style = ctx.o["style"]
        seg_style = {"powerline": "powerline", "diamond": "diamond"}.get(style, "plain")
        sym = "" if style != "plain" else ""

        def seg(kind, fg, bg, template, extra=None):
            s = {"type": kind, "style": seg_style, "foreground": fg, "background": bg, "template": template}
            if seg_style == "powerline":
                s["powerline_symbol"] = sym
            elif seg_style == "diamond":
                s["leading_diamond"] = ""
                s["trailing_diamond"] = ""
            if seg_style == "plain":
                s.pop("background")
            if extra:
                s.update(extra)
            return s

        conf = {
            "version": 3, "final_space": True,
            "palette": {k: c[k] for k in ("bg", "surface", "fg", "muted", "accent", "accent2", "accent_fg", "red",
                                          "green", "yellow", "blue", "magenta", "cyan")},
            "blocks": [
                {"type": "prompt", "alignment": "left", "segments": [
                    seg("session", "p:accent_fg", "p:accent", " {{ .UserName }} "),
                    seg("path", "p:bg", "p:accent2", " {{ .Path }} ", {"properties": {"style": "folder"}}),
                    seg("git", "p:fg", "p:surface", " {{ .HEAD }}{{ if .Working.Changed }} *{{ end }} "),
                ]},
                {"type": "prompt", "alignment": "left", "newline": True, "segments": [
                    {"type": "status", "style": "plain", "foreground": "p:accent",
                     "foreground_templates": ["{{ if gt .Code 0 }}p:red{{ end }}"], "template": "❯",
                     "properties": {"always_enabled": True}}]},
            ],
        }
        if style in DRAWN:
            conf["blocks"] = drawn_lines.ohmyposh(style, c, ctx.dark, ctx.style.get("nerd_font", True))
        cfg = APP_CONFIG / "ohmyposh.omp.json"
        plan = Plan("Oh My Posh").add(FileWrite(cfg, json.dumps(conf, indent=2, ensure_ascii=False) + "\n"))
        for sh, rc in _targets(ctx.o["shells"]):
            plan.add(FileWrite(rc, lambda old, sh=sh: fsutil.upsert_block(
                old, "ohmyposh",
                f'command -v oh-my-posh >/dev/null 2>&1 && eval "$(oh-my-posh init {sh} --config \'{cfg}\')"')))
        return plan


# ----------------------------------------------------------------- bash-it
def bashit_dir() -> Path | None:
    text = fsutil.read_text(BASHRC) or ""
    m = re.search(r'^\s*export\s+BASH_IT=["\']?([^"\'\n]+)', text, re.M)
    if m:
        p = Path(m.group(1).replace("$HOME", str(HOME)).replace("~", str(HOME)))
        if p.is_dir():
            return p
    p = HOME / ".bash_it"
    return p if p.is_dir() else None


class BashIt(Module):
    id = "bashit"
    name = "Bash-it"
    category = "shell"
    icon = "lr-shell-symbolic"
    description = "Bash framework. Adds a custom 'linuxricer' theme and selects it."
    config_markers = [".bash_it"]
    install_note = "Install Bash-it from the official project; LinuxRicer does not run its installer."
    url = "https://github.com/Bash-it/bash-it"

    def detect(self, env):
        from .base import Detection
        d = bashit_dir()
        return Detection(d is not None, ["config"] if d else [], str(d or ""))

    def plan(self, ctx: Context) -> Plan:
        base = bashit_dir()
        plan = Plan("Bash-it")
        if base is None:
            plan.notes.append("Bash-it was not found.")
            return plan
        c = ctx.c
        E = lambda col: f"\\[\\e[{_tc(c[col])}m\\]"  # noqa: E731
        R = "\\[\\e[0m\\]"
        theme = f"""# LinuxRicer Bash-it theme ({ctx.p.name}). Visual only.
SCM_THEME_PROMPT_DIRTY=" {E('yellow')}✗{R}"
SCM_THEME_PROMPT_CLEAN=" {E('green')}✓{R}"
SCM_THEME_PROMPT_PREFIX=" {E('muted')}("
SCM_THEME_PROMPT_SUFFIX="{E('muted')}){R}"

function _linuxricer_prompt() {{
    PS1="{E('border')}╭─{R} {E('accent')}\\u{R} {E('muted')}in{R} {E('accent2')}\\w{R}$(scm_prompt_info)\\n{E('border')}╰─{E('accent')}❯{R} "
}}

safe_append_prompt_command _linuxricer_prompt
"""
        look = ctx.style.get("flavor")
        if look in DRAWN:
            theme = (f"# LinuxRicer Bash-it theme ({ctx.p.name}). Visual only.\n" + drawn_lines.bash(look, c, ctx.dark, ctx.style.get("nerd_font", True), hook=False)
                     + "\nsafe_append_prompt_command _lr_prompt\n")
        plan.add(FileWrite(base / "custom/themes/linuxricer/linuxricer.theme.bash", theme),
                 FileWrite(BASHRC, lambda old: fsutil.replace_assignment(
                     old, r"^\s*export\s+BASH_IT_THEME=.*$", "export BASH_IT_THEME='linuxricer'",
                     append_if_missing=False)))
        return plan


# -------------------------------------------------------------------- fish
class Fish(Module):
    id = "fish"
    name = "Fish"
    category = "shell"
    icon = "lr-shell-symbolic"
    description = "Syntax and pager colours for the friendly interactive shell."
    binaries = ["fish"]
    packages = {"debian": ["fish"], "arch": ["fish"], "fedora": ["fish"]}

    def plan(self, ctx: Context) -> Plan:
        c = ctx.c
        b = C.bare
        m = {"normal": b(c["fg"]), "command": b(c["accent"]), "keyword": b(c["magenta"]), "quote": b(c["green"]),
             "redirection": b(c["cyan"]), "end": b(c["accent2"]), "error": b(c["red"]), "param": b(c["fg"]),
             "option": b(c["yellow"]), "comment": b(c["muted"]), "operator": b(c["cyan"]), "escape": b(c["magenta"]),
             "autosuggestion": b(c["muted"]), "cancel": b(c["red"]), "host": b(c["accent2"]), "user": b(c["accent"]),
             "cwd": b(c["accent2"]), "valid_path": "--underline", "search_match": f"{b(c['sel_fg'])} --background={b(c['selection'])}",
             "selection": f"{b(c['sel_fg'])} --background={b(c['selection'])}"}
        lines = [f"# LinuxRicer fish colours ({ctx.p.name})"] + [f"set -g fish_color_{k} {v}" for k, v in m.items()]
        lines += [f"set -g fish_pager_color_prefix {b(c['accent'])} --bold", f"set -g fish_pager_color_completion {b(c['fg'])}",
                  f"set -g fish_pager_color_description {b(c['muted'])}", f"set -g fish_pager_color_progress {b(c['accent2'])}",
                  f"set -g fish_pager_color_selected_background --background={b(c['sel_tint'])}"]
        return Plan("Fish").add(FileWrite(CONFIG / "fish/conf.d/linuxricer.fish", "\n".join(lines) + "\n"))


MODULES = [Zsh, OhMyZsh, Starship, OhMyPosh, BashPrompt, BashIt, Fish]
