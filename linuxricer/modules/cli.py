"""Terminal applications: tmux, zellij, fetch tools, monitors, file managers, git, fzf..."""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

from ..core import color as C
from ..core import fetch, fsutil, ports, runner
from ..core.actions import Command, FileWrite, Plan
from ..core.paths import APP_CONFIG, CACHE, CONFIG, HOME
from ..core.state import DRAWN
from .base import Context, Module, Option, by_flavor, official_option
from .drawn import CHOICES, LOOKS, by_look, lines as drawn_lines
from .drawn.look import Letters
from .shells import BASHRC, _targets, zshrc
from .terminals import header


def sharp(style: dict[str, Any]) -> bool:
    """A rice whose bars and buttons have no round ends."""
    return int(style.get("radius", 8)) <= 2 or style.get("flavor") == "hud"


def uses_fish() -> bool:
    """Its folder may only appear with this apply, when Fish was never started."""
    return (CONFIG / "fish").exists() or runner.which("fish") is not None


def letters(style: dict[str, Any]) -> Letters:
    """What programs that only have letters draw their panes, buttons and marks with."""
    look = LOOKS.get(style.get("flavor"))
    return look.letters if look else Letters("┌─┐│┘─└│") if sharp(style) else Letters()


# ------------------------------------------------------------------- tmux
def _tmux_shape(ctx: Context) -> str:
    shape = ctx.o["shape"]
    if not ctx.style.get("nerd_font", True):
        return "square"
    if shape == "auto":
        return "square" if sharp(ctx.style) else "rounded"
    return shape


def _tmux_modules(ctx: Context) -> list[str]:
    """Catppuccin-style status line generated from the palette: an icon block in
    the module's colour, its text on a surface block, and rounded, square or
    slanted caps. Windows: number block + name block, the current one lit.

    The look follows Catppuccin's tmux theme (catppuccin/tmux, MIT), arranged the way
    Omer Hamerman (omerxx) sets it up in his dotfiles: session left, folder right,
    window number after its name, bar on top. Generated here, nothing copied; both
    are credited in THIRD_PARTY_LICENSES.md."""
    c, o = ctx.c, ctx.o
    nerd = ctx.style.get("nerd_font", True)
    shape = _tmux_shape(ctx)
    lcap, rcap = {"rounded": ("\ue0b6", "\ue0b4"), "slanted": ("\ue0ba", "\ue0bc"), "square": ("", "")}[shape]
    bar, ink = c["bg_alt"], c["bg_deep"] if ctx.dark else c["bg"]
    surf, surf_hi = c["surface"], c["surface_hi"]

    def block(color: str, icon: str, text: str) -> str:
        ic = f" {icon} " if shape == "square" else f"{icon} "
        return (f"#[fg={color},bg={bar}]{lcap}#[fg={ink},bg={color},bold]{ic}"
                f"#[fg={c['fg']},bg={surf},nobold] {text} #[fg={surf},bg={bar}]{rcap}")

    icons = {"dir": "\uf07c", "app": "\uf489", "session": "\uf2d0", "time": "\U000f00f0", "host": "\uf108"} if nerd else \
        {"dir": "DIR", "app": "RUN", "session": "SES", "time": "TIME", "host": "HOST"}
    mods = {
        "dir": block(c["accent2"], icons["dir"], "#{b:pane_current_path}"),
        "app": block(c["magenta"], icons["app"], "#{pane_current_command}"),
        # commas inside a #{?…} branch must be written as '#,'
        "session": "#{?client_prefix," + block(c["red"], icons["session"], "#S").replace(",", "#,") + ","
                   + block(c["green"], icons["session"], "#S").replace(",", "#,") + "}",
        "time": block(c["yellow"], icons["time"], "%H:%M"),
    }
    right = {"dir_app_time": ["dir", "app", "time"], "app_session_time": ["app", "session", "time"],
             "dir_time": ["dir", "time"], "time": ["time"]}[o["modules"]]
    left = "session" if "session" not in right else None
    current = c["orange"] if C.distance(c["orange"], c["accent"]) > 60 and ctx.style.get("flavor") != "hud" else c["accent"]
    other = c["blue"] if C.distance(c["blue"], current) > 60 else c["cyan"]
    gap = " " if shape != "square" else " "

    def win(num_bg: str, txt_fg: str, txt_bg: str, bold: str) -> str:
        # Catppuccin 'rounded' with the number on the right: name on a surface pill, number in a coloured cap
        return (f"#[fg={txt_bg},bg={bar}]{lcap}#[fg={txt_fg},bg={txt_bg},{bold}]{'' if lcap else ' '}#W"
                f"#{{?window_zoomed_flag, \U000f0349,}} #[fg={ink},bg={num_bg},bold] #I #[fg={num_bg},bg={bar},nobold]{rcap}")

    return [
        "set -g status on", "set -g status-justify left", "set -g status-left-length 100", "set -g status-right-length 100",
        f"set -g status-style 'bg={bar},fg={c['fg']}'",
        f"set -g status-left '{mods[left] + gap if left else ''}'",
        "set -g status-right '" + gap.join(mods[m] for m in right) + "'",
        "setw -g window-status-separator ' '",
        "setw -g window-status-format '" + win(other, c["fg"], surf, "nobold") + "'",
        "setw -g window-status-current-format '" + win(current, c["fg"], surf_hi, "bold") + "'",
        f"setw -g window-status-activity-style 'fg={c['yellow']},bg={bar}'",
        f"setw -g window-status-bell-style 'fg={c['red']},bg={bar},bold'",
        f"set -g message-style 'bg={surf},fg={c['accent']},bold'",
        f"set -g message-command-style 'bg={surf},fg={c['yellow']},bold'",
        f"setw -g mode-style 'bg={c['accent']},fg={ink},bold'",
        f"set -g pane-border-style 'fg={surf}'", f"set -g pane-active-border-style 'fg={c['accent']}'",
        f"set -g popup-border-style 'fg={c['accent']}'",
        "set -g pane-border-lines " + ("heavy" if shape == "square" else "single"),
    ]


def _hud_tag(ctx: Context) -> str:
    """HUD bars carry a callsign: the rice's name, in caps (tmux-safe)."""
    name = re.sub(r"[^A-Za-z0-9 .:-]+", "", ctx.rice.name or ctx.p.name).strip().upper()
    if not name or name in ("MY RICE", "MY CURRENT SETUP"):
        name = re.sub(r"[^A-Za-z0-9 .:-]+", "", ctx.p.name).strip().upper() or "HUD"
    return name[:24]


def _firm_rows(official: str, where: str, c: dict[str, str]) -> str:
    """An official theme whose chosen row can hardly be told from the others gets the ground of the rice there."""
    return re.sub(where, lambda m: m[1] + C.firmer(m[2], c["sel_tint"], c["bg"]), official)


TPM_TAG = "v3.1.0"
TMUX_MARK = "@linuxricer_theme"

# A theme is loaded into a tmux that already has options set: by a theme plugin that ran earlier in tmux.conf
# (the old catppuccin plugin sets status-bg, and tmux lets status-bg and status-fg win over status-style), or by
# the previous rice in a running server. Every colour goes back to tmux's default first, so only this theme shows.
# Not reset: options that are a preference and not a look (status-interval, the length limits). -q: older tmux
# versions don't know all of them.
_TMUX_RESET = ["set -guq " + o for o in (
    "status", "status-bg", "status-fg", "status-justify", "status-left-style", "status-right-style",
    "window-status-format", "window-status-current-format", "window-status-style", "window-status-current-style",
    "window-status-last-style", "window-status-activity-style", "window-status-bell-style", "window-status-separator",
    "pane-border-status", "pane-border-format", "mode-style", "clock-mode-colour",
    "display-panes-colour", "display-panes-active-colour", "copy-mode-match-style",
    "copy-mode-current-match-style", "copy-mode-mark-style", "menu-style", "menu-selected-style",
    "menu-border-style", "menu-border-lines", "popup-style", "popup-border-style", "popup-border-lines")]


def _catppuccin_reset(src: Path, var: str) -> list[str]:
    """The Catppuccin port only sets colours that aren't set yet, so in a running tmux another flavour would keep
    the old ones. Forget them, but only when the flavour changes: they may be your own overrides otherwise."""
    names = sorted({n for f in (src / "themes").glob("*.conf")
                    for n in re.findall(r"@thm_\w+", f.read_text(encoding="utf-8"))})
    for mod in ("session", "directory", "date_time"):
        names += [f"@catppuccin_{mod}_color", *(f"@catppuccin_status_{mod}_{k}" for k in ("icon_fg", "icon_bg", "text_fg"))]
    return ['%if "#{&&:#{@linuxricer_flavor},#{!=:#{@linuxricer_flavor},' + var + '}}"', *(f"set -gu {n}" for n in names),
            "%endif", f"set -g @linuxricer_flavor '{var}'"]


def _tmux_sockets() -> list:
    """Sockets of your running tmux servers (default and any -L name), so every session reloads."""
    from pathlib import Path
    base = Path(os.environ.get("TMUX_TMPDIR", "/tmp")) / f"tmux-{os.getuid()}"
    try:
        return sorted(p for p in base.iterdir() if p.is_socket())
    except OSError:
        return []


def tmux_main():
    for p in (HOME / ".tmux.conf", CONFIG / "tmux/tmux.conf"):
        if p.exists():
            return p
    return HOME / ".tmux.conf"


class Tmux(Module):
    id = "tmux"
    name = "tmux"
    category = "cli"
    icon = "lr-split-symbolic"
    description = "Status bar, pane borders and messages. Visual only: no keybinding changes."
    binaries = ["tmux"]
    packages = {"debian": ["tmux"], "arch": ["tmux"], "fedora": ["tmux"]}
    options = [Option("layout", "Status bar layout", "choice", by_look("modules", graffiti="graffiti"),
                      choices=[("modules", "Modules with icons (Catppuccin-style)"), ("pills", "Rounded pills"),
                               ("hud", "Two-rail HUD"), ("graffiti", "Graffiti stickers (Wildstyle)"),
                               ("minimal", "Minimal"), ("classic", "Classic blocks"), *CHOICES]),
               Option("shape", "Block shape", "choice", "auto",
                      choices=[("auto", "Automatic (square for square or HUD rices)"), ("rounded", "Rounded"),
                               ("square", "Square"), ("slanted", "Slanted")]),
               Option("modules", "Right side shows", "choice", "dir_time",
                      choices=[("dir_app_time", "Folder, program, clock"), ("app_session_time", "Program, session, clock"),
                               ("dir_time", "Folder, clock"), ("time", "Clock only")]),
               Option("position", "Status position", "choice", "top", choices=[("top", "Top"), ("bottom", "Bottom")]),
               Option("pane_titles", "Show pane titles", "bool", False),
               Option("plugins", "Install TPM and tmux-autoreload", "bool", False,
                      subtitle="Downloads the tmux plugin manager (" + TPM_TAG + ") and the plugin from GitHub. "
                               "TPM then also installs any other plugins your tmux.conf lists. Off by default: "
                               "LinuxRicer already reloads every running tmux session itself"),
               official_option()]
    apply_note = "Running tmux sessions are reloaded automatically."

    def _official(self, ctx: Context) -> tuple[list[str], list[FileWrite]] | None:
        if not ctx.o["official"] or ports.path(ctx.p, "tmux") is None:
            return None
        fam, var = ports.family(ctx.p)
        base = CONFIG / "tmux/linuxricer" / fam
        rel = "~/.config/tmux/linuxricer/" + fam
        files: list[FileWrite] = []
        L = [f"# LinuxRicer: the official {ports.LABELS[fam]} tmux theme ({var}). Upstream: see {rel}/SOURCES.md"]
        src = ports.PORTS / fam / "tmux"
        for f in sorted(src.rglob("*.conf")):
            files.append(FileWrite(base / f.relative_to(src), f.read_text(encoding="utf-8")))
        files.append(FileWrite(base / "SOURCES.md", (ports.PORTS / fam / "SOURCES.md").read_text(encoding="utf-8")))
        if fam == "catppuccin":
            L += _catppuccin_reset(src, var)
            L += [f"set -g @catppuccin_flavor '{var}'", "set -g @catppuccin_window_status_style 'rounded'",
                  "set -g @catppuccin_window_number_position 'right'",
                  "set -g @catppuccin_window_text ' #W'", "set -g @catppuccin_window_current_text ' #W'",
                  "set -g @catppuccin_window_number_color '#{@thm_blue}'",
                  "set -g @catppuccin_window_current_number_color '#{@thm_peach}'",
                  "set -g @catppuccin_window_current_text_color '#{@thm_surface_1}'",
                  f"source-file {rel}/catppuccin_options_tmux.conf", f"source-file {rel}/catppuccin_tmux.conf",
                  "set -g status-right-length 100", "set -g status-left-length 100",
                  "set -g status-left '#{E:@catppuccin_status_session} '",
                  "set -g status-right '#{E:@catppuccin_status_directory}'",
                  "set -ag status-right '#{E:@catppuccin_status_date_time}'"]
        elif fam == "nord":
            L += [f"source-file {rel}/nord.conf", f"source-file {rel}/nord-status-content.conf"]
        else:  # one self-contained file (CyberNetrunner, Starfield, Tokyo Night, Rosé Pine)
            L += [f"source-file {rel}/{ports.path(ctx.p, 'tmux').name}"]
        return L, files

    def plan(self, ctx: Context) -> Plan:
        c, o = ctx.c, ctx.o
        official = self._official(ctx)
        if official:
            L, files = official
            L.insert(1, f"set -g status-position {o['position']}")
            if o["pane_titles"]:
                L += ["set -g pane-border-status top"]
            said = re.findall(r"^set\S* -\S+ mode-style .*?bg=(#\w{6})", "\n".join(f.content for f in files if f.path.suffix == ".conf"), re.M)
            if not said or not C.seen(C.norm(said[-1]), c["bg"]):  # the line you pick to copy
                L += [f"setw -g mode-style 'bg={c['selection']},fg={c['sel_fg']}'"]
            return self._finish(ctx, L, files)
        L = [f"# LinuxRicer tmux theme ({ctx.p.name}) - visual only",
             f"set -g status-position {o['position']}", "set -g status-interval 5", "set -g status-justify left",
             f"set -g status-style 'bg={c['bg_alt']},fg={c['muted']}'",
             f"set -g pane-border-style 'fg={c['border']}'", f"set -g pane-active-border-style 'fg={c['accent']}'",
             f"set -g message-style 'bg={c['surface']},fg={c['accent']},bold'",
             f"set -g message-command-style 'bg={c['surface']},fg={c['yellow']},bold'",
             f"setw -g mode-style 'bg={c['accent']},fg={c['accent_fg']},bold'",
             f"set -g clock-mode-colour '{c['accent']}'",
             f"set -g display-panes-active-colour '{c['accent']}'", f"set -g display-panes-colour '{c['muted']}'",
             "set -g status-left-length 60", "set -g status-right-length 80"]
        lay = o["layout"]
        if lay == "modules":
            L += _tmux_modules(ctx)
        elif lay in DRAWN:
            L += drawn_lines.tmux(lay, c, ctx.dark, ctx.style.get("nerd_font", True))
        elif lay == "graffiti":
            ink = c["ink"]
            nerd = ctx.style.get("nerd_font", True)
            sl = "\ue0bc" if nerd else ""
            sr = "\ue0ba" if nerd else ""
            L += ["set -g status on", "set -g status-justify left", f"set -g status-style 'bg={c['bg']},fg={c['muted']}'",
                  f"set -g status-left '#[fg={ink},bg={c['accent']},bold] #S #[fg={c['accent']},bg={c['bg']}]{sl} '",
                  f"set -g status-right '#{{?client_prefix,#[fg={c['yellow']}]{sr}#[fg={ink}#,bg={c['yellow']}#,bold] PREFIX ,}}"
                  f"#[fg={c['cyan']},bg={c['bg']}]{sr}#[fg={ink},bg={c['cyan']},bold] %H:%M '",
                  "setw -g window-status-separator ''",
                  f"setw -g window-status-format '#[fg={c['muted']}] #I #W '",
                  f"setw -g window-status-current-format '#[fg={c['accent2']},bg={c['bg']}]{sr}#[fg={ink},bg={c['accent2']},bold] #I #W #[fg={c['accent2']},bg={c['bg']}]{sl}'",
                  f"set -g message-style 'bg={c['accent']},fg={ink},bold'",
                  f"setw -g mode-style 'bg={c['accent2']},fg={ink},bold'",
                  f"set -g pane-active-border-style 'fg={c['accent']}'"]
        elif lay == "hud":
            L += ["set -g status 2", "set -g status-justify centre", f"set -g status-style 'bg={c['bg_deep']},fg={c['muted']}'",
                  f"set -g status-left '#[fg={c['accent']},bold]// {_hud_tag(ctx)} #[fg={c['border']}]│ #[fg={c['accent2']},bold]#S #[fg={c['border']}]│ '",
                  f"set -g status-right '#[fg={c['yellow']},bold]#{{?client_prefix,COMMAND ,}}#[fg={c['border']}]│ #[fg={c['accent2']},bold]%H:%M #[fg={c['muted']}]%a %d %b '",
                  "setw -g window-status-separator '   '",
                  f"setw -g window-status-format '#[fg={c['subtle']}]#I #[fg={c['muted']}]#W #[fg={c['accent']}]#F'",
                  f"setw -g window-status-current-format '#[fg={c['accent']},bold]› #[fg={c['accent2']},bold]#I:#W #[fg={c['accent']},bold]‹'",
                  f"set -g status-format[1] '#[align=left,fg={c['border']}]── #[fg={c['muted']}]HOST #[fg={c['fg']}]#{{host_short}} #[fg={c['border']}]// #[fg={c['muted']}]PATH #[fg={c['accent2']}]#{{pane_current_path}}#[align=right,fg={c['muted']}]PANE #[fg={c['fg']}]#{{pane_index}} #[fg={c['border']}]// #[fg={c['muted']}]PROC #[fg={c['accent']}]#{{pane_current_command}} #[fg={c['border']}]── '"]
        elif lay == "pills":
            bg = c["bg_alt"]
            L += ["set -g status on",
                  f"set -g status-left '#[fg={c['accent']},bg={bg}]#[fg={c['accent_fg']},bg={c['accent']},bold] #S #[fg={c['accent']},bg={bg}] '",
                  f"set -g status-right '#{{?client_prefix,#[fg={c['yellow']}]#[fg={c['bg']}#,bg={c['yellow']}#,bold] PREFIX #[fg={c['yellow']}#,bg={bg}] ,}}#[fg={c['surface']},bg={bg}]#[fg={c['fg']},bg={c['surface']}] %H:%M #[fg={c['surface']},bg={bg}]'",
                  "setw -g window-status-separator ' '",
                  f"setw -g window-status-format '#[fg={c['surface']},bg={bg}]#[fg={c['muted']},bg={c['surface']}] #I #W #[fg={c['surface']},bg={bg}]'",
                  f"setw -g window-status-current-format '#[fg={c['accent2']},bg={bg}]#[fg={c['accent2_fg']},bg={c['accent2']},bold] #I #W #[fg={c['accent2']},bg={bg}]'"]
        elif lay == "classic":
            L += ["set -g status on",
                  f"set -g status-left '#[fg={c['accent_fg']},bg={c['accent']},bold] #S #[default] '",
                  f"set -g status-right '#[fg={c['fg']},bg={c['surface']}] %Y-%m-%d #[fg={c['accent_fg']},bg={c['accent']},bold] %H:%M '",
                  f"setw -g window-status-format '#[fg={c['muted']}] #I:#W '",
                  f"setw -g window-status-current-format '#[fg={c['accent_fg']},bg={c['accent2']},bold] #I:#W '"]
        else:
            L += ["set -g status on", f"set -g status-style 'bg=default,fg={c['muted']}'",
                  f"set -g status-left '#[fg={c['accent']},bold]#S  '",
                  f"set -g status-right '#[fg={c['muted']}]%H:%M'",
                  "setw -g window-status-separator '  '",
                  f"setw -g window-status-format '#[fg={c['subtle']}]#I #W'",
                  f"setw -g window-status-current-format '#[fg={c['fg']},bold]#I #W#[fg={c['accent']}]*'"]
        if o["pane_titles"]:
            L += ["set -g pane-border-status top",
                  f"set -g pane-border-format '#[fg={c['border']}]─ #[fg={c['accent']}]#{{pane_index}} #[fg={c['muted']}]#{{pane_current_command}} #[fg={c['border']}]─'"]
        else:
            L.append("set -g pane-border-status off")
        return self._finish(ctx, L, [])

    def check(self, env) -> list[str]:
        """Ask every running tmux whether it shows the theme that is on disk."""
        m = re.search(rf"{TMUX_MARK} '(\w+)'", fsutil.read_text(CONFIG / "tmux/linuxricer.conf") or "")
        out = []
        for sock in _tmux_sockets() if m else []:
            def show(option: str) -> str:
                return runner.run(["tmux", "-S", str(sock), "show", "-gqv", option], timeout=5, quiet=True).out.strip()
            if not runner.run(["tmux", "-S", str(sock), "list-sessions"], timeout=5, quiet=True).ok:
                continue  # a socket without a server
            if show(TMUX_MARK) != m.group(1):
                out.append(f"tmux ({sock.name}) didn't load the whole theme. Run “tmux source-file {tmux_main()}” in it to see why.")
            elif show("status-bg") not in ("", "default"):
                out.append(f"In tmux ({sock.name}) something sets status-bg after LinuxRicer's block, and that colour wins.")
        return out

    def _finish(self, ctx: Context, L: list[str], files: list) -> Plan:
        """Truecolour, the managed block at the very end of tmux.conf (created if missing), optional TPM +
        tmux-autoreload, and a live reload of every tmux server you have running."""
        o = ctx.o
        # without RGB tmux maps hex colours to the nearest of 256 and many themes look washed out
        L = L[:1] + _TMUX_RESET + L[1:] + ["set -as terminal-features ',xterm-kitty:RGB,alacritty:RGB,foot:RGB,xterm-256color:RGB,*256col*:RGB'",
                 "set -as terminal-overrides ',*:Tc'"]
        # last line: a server that has it has read the whole file (tmux stops at the first command that fails)
        L.append(f"set -g {TMUX_MARK} '{hashlib.sha256(chr(10).join(L).encode()).hexdigest()[:12]}'")
        main = tmux_main()
        block = ["source-file ~/.config/tmux/linuxricer.conf"]
        plan = Plan("tmux").add(*files, FileWrite(CONFIG / "tmux/linuxricer.conf", "\n".join(L) + "\n"))
        tpm = HOME / ".tmux/plugins/tpm"
        if o["plugins"]:
            block = ["set -g @plugin 'tmux-plugins/tpm'", "set -g @plugin 'b0o/tmux-autoreload'"] + block + \
                    ["# TPM must be initialised last", "run '~/.tmux/plugins/tpm/tpm'"]
            # mkdir -p ~/.tmux/plugins, clone TPM and tmux-autoreload (pinned commits; a checksummed download
            # when git is missing), then TPM's own install_plugins - see core/fetch.py
            plan.add(Command([sys.executable, str(Path(fetch.__file__)), "tmux-plugins", str(tpm.parent)],
                             f"Install TPM {TPM_TAG} and tmux-autoreload from GitHub", timeout=600,
                             rerun_on_restore=False, keeps="the downloaded plugins"))
            if not runner.which("entr"):
                plan.notes.append("tmux-autoreload needs 'entr': install it from your distribution "
                                  "(sudo pacman -S entr / sudo apt install entr). LinuxRicer reloads tmux itself anyway.")
        plan.add(FileWrite(main, lambda old: fsutil.upsert_block(old, "theme", "\n".join(block), last=True)))
        if ctx.reload:
            for sock in _tmux_sockets() or [None]:
                argv = ["tmux"] + (["-S", str(sock)] if sock else []) + ["source-file", str(main)]
                plan.add(Command(argv, f"Reload tmux{' (' + sock.name + ')' if sock else ''}", optional=True))
        return plan


# ----------------------------------------------------------------- zellij
class Zellij(Module):
    id = "zellij"
    name = "Zellij"
    category = "cli"
    icon = "lr-split-symbolic"
    description = "Terminal workspace. Adds a 'linuxricer' theme and selects it."
    binaries = ["zellij"]
    packages = {"arch": ["zellij"]}

    def plan(self, ctx: Context) -> Plan:
        c = ctx.c
        kdl = "themes {\n    linuxricer {\n" + "".join(
            f'        {k} "{c[v]}"\n' for k, v in (("fg", "fg"), ("bg", "surface"), ("black", "bg"), ("red", "red"),
                                                 ("green", "accent"), ("yellow", "yellow"), ("blue", "blue"),
                                                 ("magenta", "magenta"), ("cyan", "cyan"), ("white", "white"),
                                                 ("orange", "orange"))) + "    }\n}\n"
        return Plan("Zellij").add(
            FileWrite(CONFIG / "zellij/themes/linuxricer.kdl", f"// LinuxRicer ({ctx.p.name})\n" + kdl),
            FileWrite(CONFIG / "zellij/config.kdl",
                      lambda old: fsutil.replace_assignment(old, r'^\s*theme\s+"[^"]*"\s*$', 'theme "linuxricer"')))


# ---------------------------------------------------------------- fetches
def _sgr(hex_: str) -> str:
    r, g, b = C.to_rgb(hex_)
    return f"38;2;{r};{g};{b}"


class Fastfetch(Module):
    id = "fastfetch"
    rice_default = False
    name = "Fastfetch"
    category = "cli"
    icon = "lr-info-symbolic"
    description = "System info fetch tool (modern neofetch replacement)."
    binaries = ["fastfetch"]
    packages = {"debian": ["fastfetch"], "arch": ["fastfetch"], "fedora": ["fastfetch"]}
    options = [Option("layout", "Layout", "choice", "boxed",
                      choices=[("boxed", "Boxed"), ("classic", "Classic"), ("minimal", "Minimal")]),
               Option("icons", "Nerd Font icons for keys", "bool", "@style.nerd_font")]

    def plan(self, ctx: Context) -> Plan:
        c, o = ctx.c, ctx.o
        ic = o["icons"]
        items = [("os", "\uf17c", "OS"), ("kernel", "\uf013", "Kernel"), ("packages", "\U000f03d6", "Packages"), ("shell", "\uf489", "Shell"),
                 ("de", "\uf108", "DE"), ("wm", "\uf2d0", "WM"), ("theme", "\U000f027c", "Theme"), ("icons", "\U000f003b", "Icons"),
                 ("font", "\uf031", "Font"), ("terminal", "\uf120", "Terminal"), ("cpu", "\uf2db", "CPU"), ("gpu", "\U000f08ae", "GPU"),
                 ("memory", "\U000f035b", "Memory"), ("uptime", "\U000f0150", "Uptime")]
        if o["layout"] == "minimal":
            items = [i for i in items if i[0] in ("os", "kernel", "shell", "wm", "uptime", "memory")]
        cols = [c["accent"], c["accent2"], c["blue"], c["magenta"], c["cyan"], c["green"]]
        mods: list = ["title"]
        if o["layout"] == "boxed":
            mods.append({"type": "custom", "format": f"┌{'─' * 44}┐", "outputColor": _sgr(c["border"])})
        else:
            mods.append("separator")
        for i, (t, glyph, label) in enumerate(items):
            key = f"{glyph} {label}" if ic else label
            if o["layout"] == "boxed":
                key = f"│ {key}"
            mods.append({"type": t, "key": key, "keyColor": _sgr(cols[i % len(cols)])})
            if t in ("theme", "icons", "font"):  # Plasma has one for Qt and one for GTK: together they are too long for the box
                mods[-1]["format"] = "{?1}{1}{?}{/1}{%d}{/}" % (5 if t == "font" else 2)  # a font has a field for each toolkit, the fifth is all of them
        if o["layout"] == "boxed":
            mods.append({"type": "custom", "format": f"└{'─' * 44}┘", "outputColor": _sgr(c["border"])})
        mods += ["break", "colors"]
        conf = {"logo": {"color": {"1": _sgr(c["accent"]), "2": _sgr(c["accent2"])}, "padding": {"top": 1, "right": 3}},
                "display": {"separator": "  ", "color": {"keys": _sgr(c["accent"]), "title": _sgr(c["accent2"]),
                                                         "output": _sgr(c["fg"]), "separator": _sgr(c["border"])},
                            "disableLinewrap": True,  # in a narrow window a line ends at the edge, and the box stays one
                            "key": {"width": 16}},
                "modules": mods}
        text = "// LinuxRicer fastfetch config (" + ctx.p.name + ")\n" + json.dumps(conf, indent=2, ensure_ascii=False) + "\n"
        return Plan("Fastfetch").add(FileWrite(CONFIG / "fastfetch/config.jsonc", text))


class Neofetch(Module):
    id = "neofetch"
    rice_default = False
    name = "Neofetch"
    category = "cli"
    icon = "lr-info-symbolic"
    description = "Classic fetch script (unmaintained upstream; Fastfetch recommended)."
    binaries = ["neofetch"]
    packages = {"debian": ["neofetch"]}

    def plan(self, ctx: Context) -> Plan:
        a = ctx.p.ansi
        pick = lambda col: C.nearest_index(ctx.c[col], a[1:7]) + 1  # noqa: E731
        t, s = pick("accent"), pick("accent2")
        conf = f"""# LinuxRicer neofetch config ({ctx.p.name})
print_info() {{
    info title
    info underline
    info "OS" distro
    info "Kernel" kernel
    info "Uptime" uptime
    info "Packages" packages
    info "Shell" shell
    info "DE" de
    info "WM" wm
    info "Theme" theme
    info "Icons" icons
    info "Terminal" term
    info "CPU" cpu
    info "GPU" gpu
    info "Memory" memory
    info cols
}}
title_fqdn="off"
package_managers="on"
shell_version="on"
memory_percent="on"
colors=({t} {s} 8 {t} 8 7)
bold="on"
underline_enabled="on"
underline_char="─"
separator=" "
block_range=(0 15)
color_blocks="on"
block_width=3
block_height=1
ascii_distro="auto"
ascii_colors=({t} {s})
ascii_bold="on"
image_backend="ascii"
"""
        return Plan("Neofetch").add(FileWrite(CONFIG / "neofetch/config.conf", conf))


# ------------------------------------------------------------- monitors
def _btop_theme(ctx: Context) -> str:
    c = ctx.c
    m = {
        "main_bg": c["bg"], "main_fg": c["fg"], "title": c["fg"], "hi_fg": c["accent"],
        "selected_bg": c["sel_tint"], "selected_fg": C.ensure_contrast(c["accent"], c["sel_tint"], 4.5), "inactive_fg": c["muted"],
        "graph_text": c["muted"], "meter_bg": c["surface"], "proc_misc": c["accent2"],
        "cpu_box": c["accent"], "mem_box": c["accent2"], "net_box": c["magenta"], "proc_box": c["blue"],
        "div_line": c["border"], "temp_start": c["green"], "temp_mid": c["yellow"], "temp_end": c["red"],
        "cpu_start": c["accent2"], "cpu_mid": c["accent"], "cpu_end": c["red"],
        "free_start": c["green"], "free_mid": c["green"], "free_end": c["cyan"],
        "cached_start": c["blue"], "cached_mid": c["blue"], "cached_end": c["accent2"],
        "available_start": c["yellow"], "available_mid": c["yellow"], "available_end": c["orange"],
        "used_start": c["accent"], "used_mid": c["magenta"], "used_end": c["red"],
        "download_start": c["blue"], "download_mid": c["accent2"], "download_end": c["cyan"],
        "upload_start": c["magenta"], "upload_mid": c["accent"], "upload_end": c["red"],
        "process_start": c["accent2"], "process_mid": c["accent"], "process_end": c["red"],
    }
    return f"# LinuxRicer ({ctx.p.name})\n" + "".join(f'theme[{k}]="{v}"\n' for k, v in m.items())


class Btop(Module):
    id = "btop"
    name = "btop / bashtop / bpytop"
    category = "cli"
    icon = "lr-chart-symbolic"
    description = "Resource monitors. Writes a theme for each one installed and selects it."
    binaries = ["btop", "bashtop", "bpytop"]
    snaps = ["btop"]
    packages = {"debian": ["btop"], "arch": ["btop"], "fedora": ["btop"]}
    options = [Option("transparent", "Transparent background", "bool", False),
               Option("rounded", "Rounded corners", "bool", True),
               official_option()]

    def plan(self, ctx: Context) -> Plan:
        official = ctx.o["official"] and ports.text(ctx.p, "btop")
        theme = _firm_rows(official, r'(theme\[selected_bg\]=")(#\w{6})', ctx.c) if official else _btop_theme(ctx)
        plan = Plan("btop")
        o = ctx.o
        if runner.which("btop") or (CONFIG / "btop").exists():
            def ed(old):
                t = old or ""
                t = fsutil.replace_assignment(t, r"^\s*color_theme\s*=.*$", 'color_theme = "linuxricer"')
                t = fsutil.replace_assignment(t, r"^\s*theme_background\s*=.*$",
                                              f"theme_background = {'False' if o['transparent'] else 'True'}")
                return fsutil.replace_assignment(t, r"^\s*rounded_corners\s*=.*$",
                                                 f"rounded_corners = {'True' if o['rounded'] else 'False'}")
            plan.add(FileWrite(CONFIG / "btop/themes/linuxricer.theme", theme), FileWrite(CONFIG / "btop/btop.conf", ed))
        if runner.which("bpytop") or (CONFIG / "bpytop").exists():
            plan.add(FileWrite(CONFIG / "bpytop/themes/linuxricer.theme", theme),
                     FileWrite(CONFIG / "bpytop/bpytop.conf", lambda old: fsutil.replace_assignment(
                         old, r"^\s*color_theme\s*=.*$", 'color_theme="+linuxricer"')))
        if runner.which("bashtop") or (CONFIG / "bashtop").exists():
            plan.add(FileWrite(CONFIG / "bashtop/user_themes/linuxricer.theme", theme),
                     FileWrite(CONFIG / "bashtop/themes/linuxricer.theme", theme),
                     FileWrite(CONFIG / "bashtop/bashtop.cfg", lambda old: fsutil.replace_assignment(
                         old, r"^\s*color_theme\s*=.*$", 'color_theme="linuxricer"')))
        return plan


# ------------------------------------------------------------------ yazi
def _yazi_flavor(ctx: Context) -> str:
    """Written for 26.9, and with the older names next to the new ones, for 25.5. Each of them passes over what it doesn't know."""
    c, own = ctx.c, letters(ctx.style)
    look, nerd = ctx.style.get("flavor"), ctx.style.get("nerd_font", True)
    ends = (drawn_lines.ends(look, c, ctx.dark) if look in DRAWN else ("", "") if sharp(ctx.style) else drawn_lines.EDGES["round"]) if nerd else ("", "")
    corner = {"╔": "double", "┏": "thick", "┌": "plain", "+": "plain", "┼": "plain"}.get(own.frame[0], "rounded")

    def st(fg: str = "", bg: str = "", *more: str) -> str:
        """A style; fg and bg are roles of the palette."""
        return "{ " + ", ".join([*(f'{k} = "{c[v]}"' for k, v in (("fg", fg), ("bg", bg)) if v), *(f"{m} = true" for m in more)]) + " }"

    def small(role: str) -> str:
        """The second piece of the mode: its colour on a quiet ground."""
        return f'{{ fg = "{C.ensure_contrast(c[role], c["surface"], 4.5)}", bg = "{c["surface"]}" }}'

    def caps(left: str = ends[0], right: str = ends[1]) -> str:
        return f'{{ open = "{left}", close = "{right}" }}'
    here = st("fg", "sel_tint", "bold")
    box = f'border = {st("accent")}\nborder_set = {{ as = "{corner}" }}'
    mgr = f"""cwd = {st("accent2", "", "bold")}
hovered = {here}
preview_hovered = {st("", "surface")}
find_keyword = {st("yellow", "", "bold", "italic")}
find_position = {{ fg = "{c['magenta']}", bg = "reset", bold = true }}
symlink_target = {st("muted", "", "italic")}
marker_copied = {st("green", "green")}
marker_cut = {st("red", "red")}
marker_marked = {st("accent2", "accent2")}
marker_selected = {st("accent", "accent")}
tab_active = {st("accent_fg", "accent", "bold")}
tab_inactive = {st("muted", "surface")}
count_copied = {st("bg", "green")}
count_cut = {st("bg", "red")}
count_selected = {st("accent_fg", "accent")}
border_symbol = "{own.frame[3]}"
border_style = {st("border")}
"""
    icons = "" if not own.folder or not nerd else f"""
[icon]
prepend_conds = [
  {{ if = "dir & hovered", text = "{own.folder}", fg = "{c['fg']}" }},
  {{ if = "dir", text = "{own.folder}", fg = "{c['accent']}" }},
]
"""
    return f"""# LinuxRicer yazi flavor ({ctx.p.name})
[mgr]
{mgr}
[manager]
{mgr}
[tabs]
active = {st("accent_fg", "accent", "bold")}
inactive = {st("muted", "surface")}
sep_inner = {caps()}
sep_outer = {caps("", "")}

[indicator]
parent = {here}
current = {here}
preview = {st("", "surface")}
padding = {caps()}

[mode]
normal_main = {st("accent_fg", "accent", "bold")}
normal_alt = {small("accent")}
select_main = {st("accent2_fg", "accent2", "bold")}
select_alt = {small("accent2")}
unset_main = {st("bg", "magenta", "bold")}
unset_alt = {small("magenta")}

[status]
sep_left = {caps()}
sep_right = {caps()}
perm_type = {st("blue")}
perm_read = {st("yellow")}
perm_write = {st("red")}
perm_exec = {st("green")}
perm_sep = {st("border")}
progress_label = {st("fg", "", "bold")}
progress_normal = {st("accent", "surface")}
progress_error = {st("red", "surface")}

[input]
{box}
title = {st("accent", "", "bold")}
value = {st("fg")}
hint = {st("muted", "", "italic")}
selected = {here}

[pick]
{box}
active = {st("accent2", "", "bold")}
inactive = {{}}

[confirm]
{box}
title = {st("accent", "", "bold")}
btn_yes = {st("accent_fg", "accent", "bold")}
btn_no = {st("fg", "surface")}

[spot]
{box}
title = {st("accent", "", "bold")}
tbl_col = {st("accent2")}
tbl_cell = {here}

[notify]
border_set = {{ as = "{corner}" }}
title_info = {st("green")}
title_warn = {st("yellow")}
title_error = {st("red")}

[cmp]
{box}
active = {here}
inactive = {{}}

[completion]
border = {st("accent")}

[tasks]
{box}
title = {st("accent", "", "bold")}
hovered = {st("accent2", "", "bold")}

[which]
{box}
mask = {st("", "bg_alt")}
cand = {st("accent2", "", "bold")}
rest = {st("muted")}
desc = {st("fg")}
separator = " {own.here} "
separator_style = {st("accent")}

[help]
{box}
chord = {st("accent2")}
action = {st("fg")}
on = {st("accent2")}
run = {st("accent")}
hovered = {here}
footer = {st("bg", "fg")}

[filetype]
rules = [
  {{ mime = "**/image/*", fg = "{c['yellow']}" }},
  {{ mime = "**/{{audio,video}}/*", fg = "{c['magenta']}" }},
  {{ mime = "**/application/{{zip,rar,7z*,tar,gzip,xz,zstd,bzip*,x-tar,x-bzip*,x-7z-compressed,x-xz,x-rar}}", fg = "{c['red']}" }},
  {{ mime = "**/application/{{pdf,doc,rtf}}", fg = "{c['cyan']}" }},
  {{ url = "*", name = "*", is = "orphan", fg = "{c['red']}" }},
  {{ url = "*", name = "*", is = "exec", fg = "{c['green']}" }},
  {{ url = "*/", name = "*/", fg = "{c['accent']}" }},
  {{ url = "*", name = "*", fg = "{c['fg']}" }},
]
{icons}"""


class Yazi(Module):
    id = "yazi"
    name = "Yazi"
    category = "cli"
    icon = "lr-folder-symbolic"
    description = "Terminal file manager. Installs a 'linuxricer' flavor."
    binaries = ["yazi"]
    packages = {"arch": ["yazi"]}
    options = [official_option()]

    def plan(self, ctx: Context) -> Plan:
        def theme_edit(old):
            t = old or ""
            t = fsutil.ini_set(t, "flavor", "dark", '"linuxricer"')
            return fsutil.ini_set(t, "flavor", "light", '"linuxricer"')

        official = ctx.o["official"] and ports.text(ctx.p, "yazi")
        flavor = _firm_rows(official, r'(?m)(^\s*(?:hovered|selected) *=.*?bg *= *")(#\w{6})', ctx.c) if official else _yazi_flavor(ctx)
        # what a rule for files looks at was called "name" and is called "url" now. Yazi 26.9 refuses a file without the new one and doesn't open
        flavor = re.sub(r'(?m)^(\s*\{\s*)(?:name|url)( *= *"[^"]*")(?!.*\b(?:name|url|text) *=)', r"\1url\2, name\2", flavor)
        return Plan("Yazi").add(FileWrite(CONFIG / "yazi/flavors/linuxricer.yazi/flavor.toml", flavor),
                                FileWrite(CONFIG / "yazi/theme.toml", theme_edit))


# ------------------------------------------------------------------- tuios
class Tuios(Module):
    id = "tuios"
    name = "TUIOS"
    category = "cli"
    icon = "lr-split-symbolic"
    description = "Terminal window manager. Adds a custom theme JSON and selects it."
    binaries = ["tuios"]
    install_note = "TUIOS is not packaged by Debian. Install it from the official project if you want it."
    url = "https://github.com/Gaurav-Gosain/tuios"
    options = [Option("border", "Border style", "choice", "auto",
                      choices=[("auto", "Automatic (follows the rice)"), ("rounded", "Rounded"), ("normal", "Normal"), ("thick", "Thick"), ("double", "Double")]),
               Option("gradient", "Two colours around the pane you are in", "bool", by_flavor(False, hud=True, graffiti=True, **dict.fromkeys(DRAWN, True)))]

    def plan(self, ctx: Context) -> Plan:
        c, a, o = ctx.c, ctx.p.ansi, ctx.o
        look, own = ctx.style.get("flavor"), letters(ctx.style)
        drawn, nerd = look in DRAWN, ctx.style.get("nerd_font", True)
        ground = drawn_lines.bar(look, c, ctx.dark).bg if drawn else c["bg_alt"]
        theme = {"id": "linuxricer", "display_name": f"LinuxRicer ({ctx.p.name})", "fg": c["fg"], "bg": c["bg"], "cursor": c["cursor"]}
        for i, n in enumerate(("black", "red", "green", "yellow", "blue", "purple", "cyan", "white")):
            theme[n], theme[f"bright_{n}"] = a[i], a[i + 8]
        theme["chrome"] = {  # everything that is not inside a pane
            "accent": c["accent"], "accent_bright": c["accent2"], "success": c["green"], "warning": c["yellow"], "error": c["red"], "info": c["blue"],
            "canvas": c["bg"], "panel": c["bg_alt"], "card": c["surface"], "surface": c["surface"], "rule": c["border"],
            "border": {"unfocused": c["border"], "copy": c["yellow"], "multifocus": c["accent2"]}, "status": {"attention": c["yellow"], "busy": c["accent2"]},
            "dots": {"close": c["red"], "minimize": c["yellow"], "zoom": c["green"]}, "dock": {"ground": ground}}
        glyphs = {"id": "linuxricer", "display_name": f"LinuxRicer ({ctx.p.name})", "inherits": "default" if nerd else "unicode",
                  "border": dict(zip(("top_left", "top", "top_right", "right", "bottom_right", "bottom", "bottom_left", "left"), own.frame))}
        glyphs.update(zip(("close", "maximize", "minimize"), own.keys))
        glyphs.update(zip(("state_needs_input", "state_working", "state_done", "state_idle", "state_errored"), own.states))
        glyphs.update(zip(("scrollbar_thumb", "scrollbar_track"), own.scroll), marker=own.here, bullet=own.dot)
        if drawn and nerd:
            glyphs.update(zip(("pill_left", "pill_right"), drawn_lines.ends(look, c, ctx.dark)), folder=own.folder)
        shape = o["border"] if o["border"] != "auto" else "glyphs" if drawn else "normal" if sharp(ctx.style) else "rounded"
        soft = nerd and (drawn or not sharp(ctx.style))
        found = C.mix(c["bg"], c["yellow"], 0.35)
        want = {"appearance": {
            "theme": "linuxricer", "glyphs": "linuxricer", "border_style": shape, "border_focused_color": c["accent"], "border_unfocused_color": c["border"],
            "border_focused_gradient": f"{c['accent']} {c['accent2']}" if o["gradient"] else "", "dock_pill_caps": soft, "window_title_style": "pill" if soft else "tab"},
            "appearance.selection": {
                "bg": c["selection"], "fg": c["sel_fg"], "cursor_bg": c["cursor"], "cursor_fg": C.best_fg(c["cursor"]), "search_bg": found, "search_fg": C.best_fg(found),
                "match_bg": c["yellow"], "match_fg": C.best_fg(c["yellow"]), "flash_color": c["accent"]},
            "appearance.sidebar": {"file_icon_colors": False, "row_style": "marker" if drawn else "bar"}}

        def edit(old):
            t = old or ""
            for section, values in want.items():
                for k, v in values.items():
                    t = fsutil.ini_set(t, section, k, json.dumps(v))
            return t

        def text(d):
            return json.dumps(d, indent=2, ensure_ascii=False) + "\n"
        return Plan("TUIOS").add(FileWrite(CONFIG / "tuios/themes/linuxricer.json", text(theme)), FileWrite(CONFIG / "tuios/glyphs/linuxricer.json", text(glyphs)),
                                 FileWrite(CONFIG / "tuios/config.toml", edit))


# --------------------------------------------------------------------- bat
def _tm_theme(ctx: Context) -> str:
    c = ctx.c

    def item(name, scope, fg=None, style=None):
        d = "".join(f"<key>{k}</key><string>{v}</string>" for k, v in (("foreground", fg), ("fontStyle", style)) if v)
        return f"<dict><key>name</key><string>{escape(name)}</string><key>scope</key><string>{escape(scope)}</string><key>settings</key><dict>{d}</dict></dict>"

    items = [
        item("Comment", "comment, punctuation.definition.comment", c["muted"], "italic"),
        item("String", "string", c["green"]), item("Number", "constant.numeric", c["orange"]),
        item("Constant", "constant.language, constant.character, support.constant", c["orange"]),
        item("Keyword", "keyword, storage.modifier", c["magenta"]), item("Storage", "storage, storage.type", c["magenta"]),
        item("Function", "entity.name.function, support.function, meta.function-call", c["blue"]),
        item("Type", "entity.name.type, entity.name.class, support.type, support.class", c["yellow"]),
        item("Variable", "variable, variable.other", c["fg"]),
        item("Parameter", "variable.parameter", c["red"], "italic"),
        item("Tag", "entity.name.tag", c["accent"]), item("Attribute", "entity.other.attribute-name", c["yellow"]),
        item("Operator", "keyword.operator, punctuation", c["cyan"]),
        item("Heading", "markup.heading, entity.name.section", c["accent"], "bold"),
        item("Inserted", "markup.inserted", c["green"]), item("Deleted", "markup.deleted", c["red"]),
        item("Changed", "markup.changed", c["yellow"]), item("Link", "markup.underline.link", c["accent2"], "underline"),
        item("Invalid", "invalid", c["red"]),
    ]
    base = (f"<dict><key>settings</key><dict><key>background</key><string>{c['bg']}</string>"
            f"<key>foreground</key><string>{c['fg']}</string><key>caret</key><string>{c['cursor']}</string>"
            f"<key>selection</key><string>{c['sel_tint']}</string><key>lineHighlight</key><string>{c['surface']}</string>"
            f"<key>gutterForeground</key><string>{c['muted']}</string></dict></dict>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
            '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n<plist version="1.0"><dict>'
            f"<key>name</key><string>LinuxRicer</string><key>settings</key><array>{base}{''.join(items)}</array>"
            "<key>uuid</key><string>6b8a1d7e-5d0c-4b8f-9f4e-1c2d3e4f5a6b</string></dict></plist>\n")


def _bat_cache_current(theme: Path) -> bool:
    """bat's cache exists and is newer than our theme (unknown with BAT_CACHE_PATH: rebuild)."""
    if os.environ.get("BAT_CACHE_PATH"):
        return False
    try:
        return (CACHE / "bat/themes.bin").stat().st_mtime >= theme.stat().st_mtime
    except OSError:
        return False


class Bat(Module):
    id = "bat"
    name = "bat"
    category = "cli"
    icon = "lr-code-symbolic"
    description = "cat with syntax highlighting. Installs a tmTheme and rebuilds bat's cache."
    binaries = ["bat", "batcat"]
    packages = {"debian": ["bat"], "arch": ["bat"], "fedora": ["bat"]}
    options = [official_option()]

    def plan(self, ctx: Context) -> Plan:
        exe = "bat" if runner.which("bat") else "batcat"
        theme = CONFIG / "bat/themes/LinuxRicer.tmTheme"
        # The rebuild takes most of a second: skip it unless the theme changes in this apply,
        # or the cache is missing or older than the theme file.
        return Plan("bat").add(
            FileWrite(theme, (ctx.o["official"] and ports.text(ctx.p, "bat")) or _tm_theme(ctx)),
            FileWrite(CONFIG / "bat/config", lambda old: fsutil.upsert_block(old, "theme", '--theme="LinuxRicer"')),
            Command([exe, "cache", "--build"], "Rebuild bat theme cache",
                    only_if_changed=(theme,) if _bat_cache_current(theme) else ()))


# ----------------------------------------------------------------- lazygit
class Lazygit(Module):
    id = "lazygit"
    name = "lazygit"
    category = "cli"
    icon = "lr-git-symbolic"
    description = "Git TUI. Layered on top of your config with LG_CONFIG_FILE (your file is not modified)."
    binaries = ["lazygit"]
    packages = {"arch": ["lazygit"], "debian": ["lazygit"]}
    options = [Option("shells", "Enable in", "choice", "auto",
                      choices=[("auto", "Auto"), ("zsh", "Zsh"), ("bash", "Bash"), ("both", "Both")])]

    def plan(self, ctx: Context) -> Plan:
        c = ctx.c
        yml = f"""# LinuxRicer lazygit theme ({ctx.p.name})
gui:
  border: rounded
  theme:
    activeBorderColor: ["{c['accent']}", "bold"]
    inactiveBorderColor: ["{c['border']}"]
    searchingActiveBorderColor: ["{c['yellow']}", "bold"]
    optionsTextColor: ["{c['blue']}"]
    selectedLineBgColor: ["{c['sel_tint']}"]
    inactiveViewSelectedLineBgColor: ["{c['bg_alt']}"]
    cherryPickedCommitFgColor: ["{c['accent']}"]
    cherryPickedCommitBgColor: ["{c['surface']}"]
    markedBaseCommitFgColor: ["{c['accent2']}"]
    markedBaseCommitBgColor: ["{c['surface']}"]
    unstagedChangesColor: ["{c['red']}"]
    defaultFgColor: ["{c['fg']}"]
"""
        mine = APP_CONFIG / "lazygit.yml"
        main = CONFIG / "lazygit/config.yml"
        val = f'{main},{mine}' if main.exists() else str(mine)
        plan = Plan("lazygit").add(FileWrite(mine, yml))
        for _sh, rc in _targets(ctx.o["shells"]):
            plan.add(FileWrite(rc, lambda old: fsutil.upsert_block(old, "lazygit", f'export LG_CONFIG_FILE="{val}"')))
        return plan


# --------------------------------------------------------------------- fzf
class Fzf(Module):
    id = "fzf"
    name = "fzf"
    category = "cli"
    icon = "lr-search-symbolic"
    description = "Fuzzy finder colours via FZF_DEFAULT_OPTS (Bash, Zsh and Fish)."
    binaries = ["fzf"]
    packages = {"debian": ["fzf"], "arch": ["fzf"], "fedora": ["fzf"]}
    options = [Option("border", "Border", "choice", "rounded",
                      choices=[("rounded", "Rounded"), ("sharp", "Sharp"), ("none", "None")]),
               Option("reverse", "List from the top", "bool", True)]

    def plan(self, ctx: Context) -> Plan:
        c, o = ctx.c, ctx.o
        colors = (f"fg:{c['fg']},bg:-1,hl:{c['accent']},fg+:{c['fg']},bg+:{c['sel_tint']},hl+:{C.ensure_contrast(c['accent'], c['sel_tint'], 3)},"
                  f"info:{c['accent2']},prompt:{c['accent']},pointer:{c['accent2']},marker:{c['green']},"
                  f"spinner:{c['accent2']},header:{c['muted']},border:{c['border']},gutter:-1")
        opts = f"--color={colors} --border={o['border']}" + (" --layout=reverse" if o["reverse"] else "") + " --prompt='❯ '"
        plan = Plan("fzf")
        for rc in (zshrc(), BASHRC):
            if rc.exists():
                plan.add(FileWrite(rc, lambda old: fsutil.upsert_block(old, "fzf", f'export FZF_DEFAULT_OPTS="{opts}"')))
        if uses_fish():
            plan.add(FileWrite(CONFIG / "fish/conf.d/linuxricer-fzf.fish", f'set -gx FZF_DEFAULT_OPTS "{opts}"\n'))
        return plan


# --------------------------------------------------------------------- eza
KINDS = {  # what the names of files say, and the colour that goes with it in every list of files
    "yellow": "avif bmp gif heic ico jpeg jpg jxl png svg tif tiff webp xcf",
    "magenta": "aac avi flac m4a m4v mkv mov mp3 mp4 oga ogg opus wav webm wma wmv",
    "red": "7z bz2 deb gz jar lz4 rar rpm tar tgz txz xz zip zst",
    "cyan": "djvu doc docx epub md odp ods odt pdf ppt pptx rtf xls xlsx",
}


def ls_colors(c: dict[str, str]) -> str:
    """LS_COLORS: ls, tree, fd and the lists of the shell read it, and in eza it wins over the theme."""
    def ink(role: str, more: str = "") -> str:
        return f"{more}38;2;" + ";".join(str(int(c[role][i:i + 2], 16)) for i in (1, 3, 5))
    kinds = {"di": ink("accent", "1;"), "ln": ink("accent2"), "ex": ink("green", "1;"), "pi": ink("yellow"), "so": ink("yellow"), "bd": ink("orange"), "cd": ink("orange"),
             "or": ink("red", "9;"), "mi": ink("red"), "tw": ink("accent", "1;4;"), "ow": ink("accent", "1;4;"), "st": ink("accent", "1;"), "su": ink("red", "1;"),
             "sg": ink("orange", "1;")}
    return ":".join([f"{k}={v}" for k, v in kinds.items()] + [f"*.{x}={ink(role)}" for role, names in KINDS.items() for x in names.split()])


class Eza(Module):
    id = "eza"
    name = "eza and ls"
    category = "cli"
    icon = "lr-folder-symbolic"
    description = "Lists of files. A theme for eza, and the same colours for ls, tree and fd in Bash, Zsh and Fish."
    keywords = "exa ls dircolors LS_COLORS"
    binaries = ["eza"]
    packages = {"debian": ["eza"], "arch": ["eza"], "fedora": ["eza"]}
    options = [Option("ls", "The same colours in ls, tree and fd", "bool", True,
                      subtitle="Sets LS_COLORS. Most systems set their own, and eza prefers it to its theme")]
    apply_note = "New terminals show it."

    def plan(self, ctx: Context) -> Plan:
        c = ctx.c

        def st(role: str, *more: str) -> dict[str, Any]:
            return {"foreground": c[role], **{f"is_{m}": True for m in more}}
        size = {"byte": "muted", "kilo": "green", "mega": "yellow", "giga": "orange", "huge": "red"}
        theme = {
            "filekinds": {"normal": st("fg"), "directory": st("accent", "bold"), "symlink": st("accent2"), "pipe": st("yellow"), "block_device": st("orange"),
                          "char_device": st("orange"), "socket": st("yellow"), "special": st("yellow"), "executable": st("green", "bold"), "mount_point": st("accent", "bold", "underline")},
            "perms": {**{f"{who}_{what}": st(role) for who in ("user", "group", "other") for what, role in (("read", "yellow"), ("write", "red"))},
                      "user_execute_file": st("green", "bold"), "user_execute_other": st("green"), "group_execute": st("green"), "other_execute": st("green"),
                      "special_user_file": st("magenta"), "special_other": st("magenta"), "attribute": st("muted")},
            "size": {"major": st("fg"), "minor": st("muted"), **{f"{n}_{k}": st(role) for n in ("number", "unit") for k, role in size.items()}},
            "users": {"user_you": st("fg", "bold"), "user_root": st("red"), "user_other": st("magenta"), "group_yours": st("fg"), "group_other": st("muted"), "group_root": st("red")},
            "links": {"normal": st("accent2"), "multi_link_file": st("bg") | {"background": c["accent2"]}},
            "git": {"new": st("green"), "modified": st("yellow"), "deleted": st("red"), "renamed": st("accent2"), "typechange": st("magenta"), "ignored": st("muted"), "conflicted": st("red", "bold")},
            "git_repo": {"branch_main": st("green"), "branch_other": st("yellow"), "git_clean": st("green"), "git_dirty": st("red")},
            "file_type": {"image": st("yellow"), "video": st("magenta"), "music": st("magenta"), "crypto": st("red", "bold"), "document": st("cyan"), "compressed": st("red"),
                          "temp": st("muted"), "compiled": st("muted"), "build": st("orange", "bold"), "source": st("blue")},
            **{k: st("muted") for k in ("punctuation", "inode", "blocks", "octal", "flags")}, "date": st("blue"), "header": st("accent", "underline"),
            "symlink_path": st("accent2"), "control_char": st("red"), "broken_symlink": st("red"), "broken_path_overlay": st("red", "underline")}
        plan = Plan("eza").add(FileWrite(CONFIG / "eza/theme.yml", header(ctx) + "".join(f"{k}: {json.dumps(v)}\n" for k, v in theme.items())))
        if ctx.o["ls"]:
            line = ls_colors(c)
            for rc in (zshrc(), BASHRC):
                if rc.exists():
                    plan.add(FileWrite(rc, lambda old: fsutil.upsert_block(old, "ls-colors", f'export LS_COLORS="{line}"')))
            if uses_fish():
                plan.add(FileWrite(CONFIG / "fish/conf.d/linuxricer-ls.fish", f'set -gx LS_COLORS "{line}"\n'))
        return plan


# ------------------------------------------------------------------- herdr
class Herdr(Module):
    id = "herdr"
    name = "herdr"
    category = "cli"
    icon = "lr-split-symbolic"
    description = "Terminal workspaces for coding agents. Sets its colours; your keys and layout stay as they are."
    keywords = "agents multiplexer"
    binaries = ["herdr"]
    config_markers = [".config/herdr"]
    install_note = "herdr is not packaged by Debian. Install it from the official project if you want it."
    url = "https://github.com/herdrdev/herdr"
    options = [Option("solid", "Paint the background", "bool", False, subtitle="Off: the background of the terminal shows through")]

    def plan(self, ctx: Context) -> Plan:
        c, look = ctx.c, ctx.style.get("flavor")
        side = drawn_lines.bar(look, c, ctx.dark).bg if look in DRAWN else c["bg_alt"]
        # One set of words for the side bar, the panes and the menus: what is quiet has to be readable on each of them
        quiet = C.ensure_contrast(C.ensure_contrast(c["muted"], side, 4.5), c["bg"], 3)
        tokens = {"accent": c["accent"], "panel_bg": c["bg"] if ctx.o["solid"] else "reset", "sidebar_bg": side, "active_row_bg": C.tinted(c["pick"], side, c["fg"]), "selection_bg": c["sel_tint"],
                  "surface0": c["surface"], "surface1": C.mix(c["surface"], c["fg"], 0.12), "surface_dim": C.mix(c["bg"], "#000000", 0.5) if ctx.dark else c["bg"],  # also what is written on the accent
                  "overlay0": quiet, "overlay1": C.mix(quiet, c["fg"], 0.35),
                  "text": c["fg"], "subtext0": C.mix(c["fg"], quiet, 0.4), "mauve": c["magenta"], "green": c["green"], "yellow": c["yellow"], "red": c["red"], "blue": c["blue"],
                  "teal": c["cyan"], "peach": c["orange"]}

        def edit(old):
            t = old or ""
            for k, v in tokens.items():
                t = fsutil.ini_set(t, "theme.custom", k, f'"{v}"')
            return fsutil.ini_set(t, "ui", "accent", f'"{c["accent"]}"')
        plan = Plan("herdr").add(FileWrite(CONFIG / "herdr/config.toml", edit))
        if runner.which("herdr"):
            plan.add(Command(["herdr", "server", "reload-config"], "Reload herdr, if it runs", optional=True))
        return plan


# -------------------------------------------------------------------- cava
class Cava(Module):
    id = "cava"
    name = "cava"
    category = "cli"
    icon = "lr-music-symbolic"
    description = "Audio visualiser with a palette gradient."
    binaries = ["cava"]
    packages = {"debian": ["cava"], "arch": ["cava"], "fedora": ["cava"]}

    def plan(self, ctx: Context) -> Plan:
        c = ctx.c
        grads = [c["accent2"], C.mix(c["accent2"], c["accent"], 0.33), C.mix(c["accent2"], c["accent"], 0.66), c["accent"]]

        def edit(old):
            t = old or ""
            t = fsutil.ini_set(t, "color", "background", "'default'")
            t = fsutil.ini_set(t, "color", "foreground", f"'{c['accent']}'")
            t = fsutil.ini_set(t, "color", "gradient", "1")
            t = fsutil.ini_set(t, "color", "gradient_count", str(len(grads)))
            for i, g in enumerate(grads, 1):
                t = fsutil.ini_set(t, "color", f"gradient_color_{i}", f"'{g}'")
            return t

        return Plan("cava").add(FileWrite(CONFIG / "cava/config", edit))


# ------------------------------------------------------------------- fcmgr
def fcmgr_buttons(shape: str, style: dict[str, Any]) -> str:
    """The shape of fcmgr's buttons: what was chosen, or what goes with the corners of the rice."""
    if shape != "auto":
        return shape
    return "square" if sharp(style) else "round" if style.get("nerd_font", True) else "block"


class Fcmgr(Module):
    id = "fcmgr"
    name = "fcmgr"
    category = "cli"
    icon = "lr-generic-symbolic"
    description = "Firecracker microVM manager. Writes its theme file; a running fcmgr picks it up within two seconds."
    keywords = "firecracker microvm virtual machine"
    binaries = ["fcmgr"]
    config_markers = [".config/fcmgr", ".local/share/fcmgr"]
    install_note = "Needs fcmgr 0.8.0 or newer; older versions ignore the file."
    options = [Option("buttons", "Button shape", "choice", "auto",
                      choices=[("auto", "Automatic (follows the rice)"), ("round", "Round (needs a Nerd Font)"),
                               ("block", "Block"), ("square", "Square")])]

    def plan(self, ctx: Context) -> Plan:
        c = ctx.c
        # The background is the one the terminals get: then fcmgr paints none, and a see-through terminal stays that way
        keys = {"background": "bg", "text": "fg", "selection": "sel_tint", **{k: k for k in (
            "surface", "border", "muted", "accent", "red", "green", "yellow", "cyan", "magenta", "orange")}}
        text = (f"# LinuxRicer ({ctx.p.name})\n"
                f"name = {json.dumps(ctx.p.name, ensure_ascii=False)}\n"
                + "".join(f'{k} = "{c[role]}"\n' for k, role in keys.items())
                + f'buttons = "{fcmgr_buttons(ctx.o["buttons"], ctx.style)}"\n')
        return Plan("fcmgr").add(FileWrite(CONFIG / "fcmgr/theme.toml", text))


MODULES = [Tmux, Zellij, Fastfetch, Neofetch, Btop, Yazi, Tuios, Bat, Lazygit, Fzf, Eza, Cava, Fcmgr, Herdr]

