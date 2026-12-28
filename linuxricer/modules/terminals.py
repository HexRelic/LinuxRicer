"""Terminal emulators."""

from __future__ import annotations

import json
import re
import tomllib

from ..core import color as C
from ..core import fsutil, ports, runner
from ..core.actions import DconfWrite, FileWrite, Plan, Xfconf, dconf_read
from ..core.desktop import font_str, gv, program_version
from ..core.paths import CONFIG, DATA, HOME
from ..core.state import DRAWN
from .base import Context, Module, Option, official_option, signal
from .drawn import LOOKS, by_trait, tones

FONT = Option("font", "Font family", "font", "@font.mono", group="Text")
SIZE = Option("font_size", "Font size", "int", "@font.mono_size", min=6, max=40, group="Text")
OPACITY = Option("opacity", "Background opacity", "float", "@style.opacity", min=0.3, max=1.0, step=0.01, digits=2,
                 group="Window")
PADDING = Option("padding", "Padding", "int", "@style.padding", min=0, max=48, group="Window")
CURSOR = Option("cursor", "Cursor shape", "choice", "beam",
                choices=[("block", "Block"), ("beam", "Beam"), ("underline", "Underline")], group="Text")

ANSI = ["black", "red", "green", "yellow", "blue", "magenta", "cyan", "white"]


def header(ctx: Context, comment: str = "#") -> str:
    return (f"{comment} LinuxRicer - {ctx.p.name} ({ctx.p.variant})\n"
            f"{comment} Generated locally. Re-apply from LinuxRicer instead of editing by hand.\n")


def _can_be_seen(c: dict[str, str], ground: str | None, words: str | None) -> bool:
    """Would you see what you selected in an official theme? Words may also be named by what they are, as in Alacritty."""
    if not C.is_hex(ground) or not C.seen(ground, c["bg"]):
        return False
    return C.contrast(words if C.is_hex(words) else c["fg"], ground) >= 3


def _selection(c: dict[str, str], ground: str | None, words: str | None) -> dict[str, str]:
    """Selected text of an official theme, or of the rice where that could hardly be seen."""
    return {"selection": ground, "sel_fg": words} if words and _can_be_seen(c, ground, words) else {k: c[k] for k in ("selection", "sel_fg")}


# Signs of a Nerd Font a terminal doesn't draw itself come from whichever font the system finds first. Inter and Adwaita Sans have
# small numbers in the places of the slanted and round ends, so Nerd Fonts are asked before all fonts nobody named.
NERD_FONTS = ("Symbols Nerd Font Mono", "Symbols Nerd Font", "JetBrainsMono Nerd Font Mono", "JetBrainsMono Nerd Font", "ComicShannsMono Nerd Font Mono",
              "FantasqueSansM Nerd Font Mono", "FiraCode Nerd Font Mono", "FiraCode Nerd Font", "CaskaydiaCove Nerd Font Mono", "CaskaydiaCove Nerd Font",
              "Iosevka Nerd Font Mono", "Iosevka Nerd Font", "Hack Nerd Font Mono", "Hack Nerd Font", "MesloLGS Nerd Font Mono", "MesloLGS NF")


def signs() -> FileWrite:
    """The same file for every terminal that leaves the choice to the system."""
    names = "\n".join(f"      <string>{n}</string>" for n in NERD_FONTS)
    return FileWrite(CONFIG / "fontconfig/conf.d/60-linuxricer-signs.conf", f"""<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">
<fontconfig>
  <description>LinuxRicer: the signs of bars and prompts come from a Nerd Font</description>
  <match target="pattern">
    <edit name="family" mode="append_last" binding="same">
{names}
    </edit>
  </match>
</fontconfig>
""")


# ---------------------------------------------------------------- kitty
KITTY_LAYOUT_KEYS = {"font_family", "font_size", "background_opacity", "window_padding_width", "cursor_shape",
                     "tab_bar_style", "tab_powerline_style", "tab_bar_edge", "active_tab_font_style", "background_blur"}


def _title_bar(ctx: Context) -> str:
    """The colour of the title bars around it, for terminals that paint their own."""
    look = ctx.style.get("flavor")
    return tones(look, ctx.c, ctx.dark)[LOOKS[look].strip_tone] if look in DRAWN else ctx.c["bg_alt"]


class Kitty(Module):
    id = "kitty"
    name = "Kitty"
    category = "terminals"
    icon = "lr-terminal-symbolic"
    description = "GPU terminal. Colours, font, opacity, padding and tab bar."
    binaries = ["kitty"]
    packages = {"debian": ["kitty"], "arch": ["kitty"], "fedora": ["kitty"]}
    options = [FONT, SIZE, OPACITY, PADDING, CURSOR,
               Option("tabs", "Tab bar style", "choice",
                      by_trait("tabs", "powerline", graffiti="slant", soft="round", hud="separator"),
                      choices=[("powerline", "Powerline"), ("slant", "Slanted"), ("round", "Rounded"),
                               ("separator", "Separator"), ("fade", "Fade"), ("hidden", "Hidden")], group="Window"),
               Option("blur", "Background blur (Wayland/KDE)", "int", 0, min=0, max=64, group="Window"), official_option()]
    apply_note = "Running Kitty windows reload automatically."

    def plan(self, ctx: Context) -> Plan:
        c, o = ctx.c, ctx.o
        tab = o["tabs"]
        tab_style = {"slant": "powerline", "round": "powerline"}.get(tab, tab)
        pw = {"slant": "slanted", "round": "round"}.get(tab, "angled")
        lines = [header(ctx),
                 f"font_family      {o['font']}", f"font_size        {o['font_size']}.0",
                 f"background_opacity {o['opacity']:.2f}", f"window_padding_width {o['padding']}",
                 f"cursor_shape     {o['cursor']}", "",
                 f"foreground       {c['fg']}", f"background       {c['bg']}",
                 f"selection_foreground {c['sel_fg']}", f"selection_background {c['selection']}",
                 f"cursor           {c['cursor']}", f"cursor_text_color {c['bg']}", f"url_color        {c['accent']}",
                 f"active_border_color {c['accent']}", f"inactive_border_color {c['border']}",
                 f"bell_border_color {c['yellow']}", f"visual_bell_color {c['yellow']}",
                 f"mark1_foreground {c['bg']}", f"mark1_background {c['accent']}",
                 f"wayland_titlebar_color {_title_bar(ctx)}", ""]
        if tab == "hidden":
            lines.append("tab_bar_style hidden")
        else:
            lines += [f"tab_bar_style    {tab_style}", f"tab_powerline_style {pw}", "tab_bar_edge     top",
                      f"tab_bar_background {c['bg_alt']}", f"active_tab_foreground {c['accent_fg']}",
                      f"active_tab_background {c['accent']}", "active_tab_font_style bold",
                      f"inactive_tab_foreground {c['muted']}", f"inactive_tab_background {c['surface']}"]
        if o["blur"]:
            lines.append(f"background_blur {o['blur']}")
        lines.append("")
        lines += [f"color{i:<2}          {col}" for i, col in enumerate(ctx.p.ansi)]
        theme = "\n".join(lines) + "\n"
        official = o["official"] and ports.text(ctx.p, "kitty")
        if official:
            keep = [ln for ln in lines if ln.split(" ", 1)[0] in KITTY_LAYOUT_KEYS or ln.startswith("#") or not ln]
            said = dict(re.findall(r"^selection_(\w+)\s+(#\w{6})", official, re.M))
            if not _can_be_seen(c, said.get("background"), said.get("foreground")):
                keep += [f"selection_foreground {c['sel_fg']}", f"selection_background {c['selection']}"]
            # upstream file first, then your LinuxRicer settings, so font, size, opacity and tabs stay yours
            theme = (f"# ---- {ports.label(ctx.p)} kitty theme (unchanged upstream file) ----\n" + official.rstrip()
                     + "\n\n# ---- your LinuxRicer settings (override the theme above) ----\n" + "\n".join(keep) + "\n")
        plan = Plan("Kitty")
        plan.add(FileWrite(CONFIG / "kitty/linuxricer.conf", theme),
                 FileWrite(CONFIG / "kitty/kitty.conf",
                           lambda old: fsutil.upsert_block(old, "theme", "include linuxricer.conf", last=True)))
        if ctx.reload:
            plan.add(signal("kitty", "USR1", "Reload Kitty"))
        return plan


# ------------------------------------------------------------- alacritty
def _alacritty_import_last(text: str, inc: str) -> str | None:
    """Put our file *last* in an existing import list: later imports win, so a theme
    imported after ours (e.g. a Catppuccin file) would otherwise override it."""
    m = re.search(r"^(\s*(?:general\.)?import\s*=\s*\[)", text, re.M)
    if not m:
        return None
    start, depth, i = m.end(), 1, m.end()
    while i < len(text) and depth:
        ch = text[i]
        if ch == "#":
            i = text.find("\n", i)
            if i < 0:
                return None
            continue
        if ch == '"':
            i = text.find('"', i + 1)
        elif ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
        i += 1
    end = i - 1  # index of the closing ]
    body = re.sub(r'[ \t]*"~/\.config/alacritty/linuxricer\.toml"\s*,?[ \t]*(?:#[^\n]*)?\n?', "", text[start:end])
    lines = body.rstrip().split("\n")
    for k in range(len(lines) - 1, -1, -1):  # comma after the last real entry, not after a trailing comment
        code = re.sub(r"\s*#.*$", "", lines[k]).rstrip()
        if code.strip():
            if not code.endswith(","):
                lines[k] = code + "," + lines[k][len(code):]
            break
    body = "\n".join(lines) + f"\n  {inc},  # LinuxRicer: keep last so it wins\n"
    return text[:start] + body + text[end:]


def _alacritty_main_font(text: str, family: str, size: int) -> str:
    """Settings in alacritty.toml beat every import, so if it sets a font itself,
    update that instead of being silently overridden."""
    m = re.search(r"^\[font\]\s*$", text, re.M)
    if not m:
        return text
    nxt = re.search(r"^\[", text[m.end():], re.M)
    a, b = m.end(), m.end() + (nxt.start() if nxt else len(text) - m.end())
    sec = text[a:b]
    sec = re.sub(r"(?m)^(\s*size\s*=\s*)[\d.]+", lambda mm: f"{mm.group(1)}{float(size)}", sec)
    sec = re.sub(r'(?m)^(\s*normal\s*=\s*\{[^}\n]*?family\s*=\s*)"[^"]*"', lambda mm: f'{mm.group(1)}"{family}"', sec)
    sec = re.sub(r'(?m)^(\s*normal\.family\s*=\s*)"[^"]*"', lambda mm: f'{mm.group(1)}"{family}"', sec)
    return text[:a] + sec + text[b:]


def _alacritty_version() -> tuple[int, int]:
    res = runner.run(["alacritty", "--version"], quiet=True)
    m = re.search(r"(\d+)\.(\d+)", res.out)
    return (int(m.group(1)), int(m.group(2))) if m else (0, 14)


class Alacritty(Module):
    id = "alacritty"
    name = "Alacritty"
    category = "terminals"
    icon = "lr-terminal-symbolic"
    description = "Fast OpenGL terminal. Uses a TOML import, so your own settings stay untouched."
    binaries = ["alacritty"]
    packages = {"debian": ["alacritty"], "arch": ["alacritty"], "fedora": ["alacritty"]}
    options = [FONT, SIZE, OPACITY, PADDING, CURSOR,
               Option("blur", "Blur background (0.14+)", "bool", "@style.blur", group="Window"),
               Option("decorations", "Window decorations", "choice", "Full",
                      choices=[("Full", "Full"), ("None", "None"), ("Buttonless", "Buttonless")], group="Window"),
               Option("set_font", "Also set the font in alacritty.toml", "bool", True,
                      subtitle="alacritty.toml beats imported files, so a font set there would hide yours"),
               official_option()]
    apply_note = "Alacritty reloads live. Settings in your own alacritty.toml still take priority."

    def plan(self, ctx: Context) -> Plan:
        c, o = ctx.c, ctx.o
        ver = _alacritty_version()
        new_style = ver >= (0, 14)
        a = ctx.p.ansi
        cur = {"block": "Block", "beam": "Beam", "underline": "Underline"}[o["cursor"]]
        t = [header(ctx), "[window]", f"opacity = {o['opacity']:.2f}",
             f"padding = {{ x = {o['padding']}, y = {o['padding']} }}", f'decorations = "{o["decorations"]}"']
        if new_style:
            t.append(f"blur = {'true' if o['blur'] else 'false'}")
        t += ["", "[font]", f"size = {float(o['font_size'])}", f"normal = {{ family = {json.dumps(o['font'])} }}", "",
              "[cursor.style]", f'shape = "{cur}"', "",
              "[colors.primary]", f'background = "{c["bg"]}"', f'foreground = "{c["fg"]}"', "",
              "[colors.cursor]", f'text = "{c["bg"]}"', f'cursor = "{c["cursor"]}"', "",
              "[colors.selection]", f'text = "{c["sel_fg"]}"', f'background = "{c["selection"]}"', "",
              "[colors.normal]"] + [f'{n} = "{a[i]}"' for i, n in enumerate(ANSI)] + [
              "", "[colors.bright]"] + [f'{n} = "{a[i + 8]}"' for i, n in enumerate(ANSI)] + [
              "", "[colors.dim]"] + [f'{n} = "{C.mix(a[i], c["bg"], 0.35)}"' for i, n in enumerate(ANSI)]
        found = C.mix(c["bg"], c["yellow"], 0.35)

        def pair(ground: str, ink: str = "") -> str:
            return f'{{ foreground = "{ink or C.best_fg(ground)}", background = "{ground}" }}'
        t += ["", "[colors.vi_mode_cursor]", f'text = "{c["accent_fg"]}"', f'cursor = "{c["accent"]}"', "", "[colors.search]", f"matches = {pair(found)}",
              f"focused_match = {pair(c['yellow'])}", "", "[colors.hints]", f"start = {pair(c['accent'], c['accent_fg'])}", f"end = {pair(c['surface'], c['fg'])}", "",
              "[colors.footer_bar]", f'foreground = "{c["fg"]}"', f'background = "{c["surface"]}"', "", "[colors.line_indicator]", f'foreground = "{c["accent_fg"]}"',
              f'background = "{c["accent"]}"', "", "[bell]", f'color = "{c["accent"]}"']
        theme = "\n".join(t) + "\n"
        official = o["official"] and ports.text(ctx.p, "alacritty")
        if official:
            official = official.replace("[colors.search.bar]", "[colors.footer_bar]")  # Nord still has the old name: a warning in every new window
            theme = "\n".join(t[:t.index("[colors.primary]")]) + \
                f"\n# ---- {ports.label(ctx.p)} Alacritty colours (upstream file) ----\n" + official
            own = tomllib.loads(official).get("colors", {}).get("selection")
            if own and not _can_be_seen(c, own.get("background"), own.get("text")):  # a table may only be there once
                theme = re.sub(r"^\[colors\.selection\]\n(?:(?!\[).*\n?)*", "# selected text: made stronger by LinuxRicer, or it could hardly be seen\n[colors.selection]\n"
                               f'text = "{c["sel_fg"]}"\nbackground = "{c["selection"]}"\n\n', theme, count=1, flags=re.M)
        inc = '"~/.config/alacritty/linuxricer.toml"'

        def edit(old: str | None) -> str:
            base = fsutil.remove_block(old or "", "theme")
            out = _alacritty_import_last(base, inc)
            if out is None:
                if new_style:
                    if re.search(r"^\[general\]\s*$", base, re.M):
                        out = fsutil.upsert_block(base, "theme", f"import = [{inc}]", after=r"^\[general\]\s*$")
                    else:
                        out = fsutil.upsert_block(base, "theme", f"general.import = [{inc}]", position="start")
                else:
                    out = fsutil.upsert_block(base, "theme", f"import = [{inc}]", position="start")
            if o["set_font"]:
                out = _alacritty_main_font(out, o["font"], o["font_size"])
            try:
                tomllib.loads(out)
            except tomllib.TOMLDecodeError:
                return old or ""  # never leave a config Alacritty can't read
            return out

        return Plan("Alacritty").add(signs(), FileWrite(CONFIG / "alacritty/linuxricer.toml", theme),
                                      FileWrite(CONFIG / "alacritty/alacritty.toml", edit))


# ------------------------------------------------------------------ foot
class Foot(Module):
    id = "foot"
    name = "Foot"
    category = "terminals"
    icon = "lr-terminal-symbolic"
    description = "Lightweight Wayland terminal (popular on Hyprland/Sway)."
    binaries = ["foot"]
    packages = {"debian": ["foot"], "arch": ["foot"], "fedora": ["foot"]}
    sessions = {"wayland"}
    options = [FONT, SIZE, OPACITY, PADDING, CURSOR]
    apply_note = "Open a new Foot window to see the change."

    def plan(self, ctx: Context) -> Plan:
        c, o, a = ctx.c, ctx.o, ctx.p.ansi
        cur = {"beam": "beam", "block": "block", "underline": "underline"}[o["cursor"]]
        t = [header(ctx), "[main]", f"font={o['font']}:size={o['font_size']}", f"pad={o['padding']}x{o['padding']}", "",
             "[cursor]", f"style={cur}"]
        cursor = f"{C.bare(c['bg'])} {C.bare(c['cursor'])}"
        colours = [f"alpha={o['opacity']:.2f}", f"foreground={C.bare(c['fg'])}", f"background={C.bare(c['bg'])}",
                   f"selection-foreground={C.bare(c['sel_fg'])}", f"selection-background={C.bare(c['selection'])}", f"urls={C.bare(c['accent'])}"]
        colours += [f"regular{i}={C.bare(a[i])}" for i in range(8)] + [f"bright{i}={C.bare(a[i + 8])}" for i in range(8)]
        ver = program_version("foot")  # a wrong name for a section, and Foot reads none of it
        if ver >= (1, 26):
            t += ["", "[colors-dark]", f"cursor={cursor}", *colours, "", "[colors-light]", f"cursor={cursor}", *colours]
        elif ver >= (1, 23):
            t += ["", "[colors]", f"cursor={cursor}", *colours]
        else:
            t += [f"color={cursor}", "", "[colors]", *colours]
        return Plan("Foot").add(
            FileWrite(CONFIG / "foot/linuxricer.ini", "\n".join(t) + "\n"),
            FileWrite(CONFIG / "foot/foot.ini", lambda old: fsutil.upsert_block(
                old, "theme", "include=~/.config/foot/linuxricer.ini", position="start")))


# ---------------------------------------------------------------- wezterm
class WezTerm(Module):
    id = "wezterm"
    name = "WezTerm"
    category = "terminals"
    icon = "lr-terminal-symbolic"
    description = "Installs a 'LinuxRicer' colour scheme. Creates a minimal config if you don't have one."
    binaries = ["wezterm"]
    flatpaks = ["org.wezfurlong.wezterm"]
    flatpak_install = "org.wezfurlong.wezterm"
    options = [FONT, SIZE, OPACITY, PADDING]

    def plan(self, ctx: Context) -> Plan:
        c, o, a = ctx.c, ctx.o, ctx.p.ansi
        q = json.dumps
        scheme = "\n".join([
            header(ctx), "[metadata]", 'name = "LinuxRicer"', "", "[colors]",
            f"foreground = {q(c['fg'])}", f"background = {q(c['bg'])}", f"cursor_bg = {q(c['cursor'])}",
            f"cursor_border = {q(c['cursor'])}", f"cursor_fg = {q(c['bg'])}",
            f"selection_bg = {q(c['selection'])}", f"selection_fg = {q(c['sel_fg'])}",
            f"split = {q(c['border'])}",
            "ansi = [" + ", ".join(q(x) for x in a[:8]) + "]",
            "brights = [" + ", ".join(q(x) for x in a[8:]) + "]", "",
            "[colors.tab_bar]", f"background = {q(c['bg_alt'])}", "",
            "[colors.tab_bar.active_tab]", f"bg_color = {q(c['accent'])}", f"fg_color = {q(c['accent_fg'])}", "",
            "[colors.tab_bar.inactive_tab]", f"bg_color = {q(c['surface'])}", f"fg_color = {q(c['muted'])}", ""])
        plan = Plan("WezTerm").add(FileWrite(CONFIG / "wezterm/colors/LinuxRicer.toml", scheme))
        cfg_a, cfg_b = CONFIG / "wezterm/wezterm.lua", HOME / ".wezterm.lua"
        if not cfg_a.exists() and not cfg_b.exists():
            body = (f"config.color_scheme = 'LinuxRicer'\nconfig.font = wezterm.font({q(o['font'])})\n"
                    f"config.font_size = {float(o['font_size'])}\nconfig.window_background_opacity = {o['opacity']:.2f}\n"
                    f"config.window_padding = {{ left = {o['padding']}, right = {o['padding']}, top = {o['padding']}, bottom = {o['padding']} }}")
            start, end = fsutil.markers("theme", fsutil.DASH)
            plan.add(FileWrite(cfg_a, f"local wezterm = require 'wezterm'\nlocal config = wezterm.config_builder()\n\n"
                                      f"{start}\n{body}\n{end}\n\nreturn config\n"))
        else:
            plan.notes.append("Add  config.color_scheme = 'LinuxRicer'  to your wezterm.lua to use the scheme.")
        return plan


# ---------------------------------------------------------------- ghostty
def _ghostty_version() -> tuple[int, int]:
    """Ghostty opens a window about every word it doesn't know, so new ones need to know the version. (1, 0): nobody could say."""
    if not runner.which("ghostty"):
        return 1, 0
    m = re.search(r"(\d+)\.(\d+)", runner.run(["ghostty", "+version"], quiet=True).out)
    return (int(m.group(1)), int(m.group(2))) if m else (1, 0)


class Ghostty(Module):
    id = "ghostty"
    name = "Ghostty"
    category = "terminals"
    icon = "lr-terminal-symbolic"
    description = "Native, fast terminal. Installs a theme and selects it."
    binaries = ["ghostty"]
    flatpaks = ["com.mitchellh.ghostty"]
    snaps = ["ghostty"]
    packages = {"arch": ["ghostty"]}
    options = [FONT, SIZE, OPACITY, PADDING, CURSOR,
               Option("titlebar", "Title bar and tabs in the colours of the rice", "bool", True, group="Window", subtitle="Off: they look like those of your other apps")]
    apply_note = "Press Ctrl+Shift+, in Ghostty to reload the configuration."

    def plan(self, ctx: Context) -> Plan:
        c, o, a = ctx.c, ctx.o, ctx.p.ansi
        theme = header(ctx) + "\n".join([f"palette = {i}={x}" for i, x in enumerate(a)] + [
            f"background = {c['bg']}", f"foreground = {c['fg']}", f"cursor-color = {c['cursor']}",
            f"cursor-text = {c['bg']}", f"selection-background = {c['selection']}",
            f"selection-foreground = {c['sel_fg']}", f"unfocused-split-fill = {C.mix(c['bg'], '#000000', 0.4) if ctx.dark else c['bg_alt']}"]) + "\n"
        ver = _ghostty_version()
        if ver >= (1, 1):
            theme += f"split-divider-color = {c['border']}\n"
        if ver >= (1, 3):
            found = C.mix(c["bg"], c["yellow"], 0.35)
            theme += "".join(f"{k} = {v}\n" for k, v in (("search-background", found), ("search-foreground", C.best_fg(found)),
                                                         ("search-selected-background", c["yellow"]), ("search-selected-foreground", C.best_fg(c["yellow"]))))
        cur = {"beam": "bar", "block": "block", "underline": "underline"}[o["cursor"]]
        body = "\n".join([
            "theme = linuxricer", f"font-family = {o['font']}", f"font-size = {o['font_size']}",
            f"background-opacity = {o['opacity']:.2f}", f"window-padding-x = {o['padding']}",
            f"window-padding-y = {o['padding']}", f"cursor-style = {cur}"])
        if o["titlebar"]:
            head = _title_bar(ctx)
            body += f"\nwindow-theme = ghostty\nwindow-titlebar-background = {head}\nwindow-titlebar-foreground = {C.ensure_contrast(c['fg'], head, 4.5)}"
        cfg = CONFIG / "ghostty/config"
        if not cfg.exists() and (CONFIG / "ghostty/config.ghostty").exists():
            cfg = CONFIG / "ghostty/config.ghostty"
        return Plan("Ghostty").add(FileWrite(CONFIG / "ghostty/themes/linuxricer", theme),
                                   FileWrite(cfg, lambda old: fsutil.upsert_block(old, "theme", body)))


# --------------------------------------------------------- GNOME Terminal
GT_UUID = "5ce1a7e2-1c3e-4b8e-9a4f-11c3e5e7a9b1"
GT_ROOT = "/org/gnome/terminal/legacy/profiles:/"
MT_ROOT = "/org/mate/terminal/"


def _gv_list(items: list[str]) -> str:
    return "[" + ", ".join(gv(i) for i in items) + "]"


def _parse_list(v: str | None) -> list[str]:
    if not v:
        return []
    return re.findall(r"'([^']*)'", v)


class GnomeTerminal(Module):
    id = "gnome_terminal"
    name = "GNOME Terminal / MATE Terminal"
    category = "terminals"
    icon = "lr-terminal-symbolic"
    description = "Adds a 'LinuxRicer' profile (your other profiles are untouched)."
    binaries = ["gnome-terminal", "mate-terminal"]
    packages = {"debian": ["gnome-terminal"], "arch": ["gnome-terminal"]}
    options = [FONT, SIZE, CURSOR,
               Option("make_default", "Make it the default profile", "bool", True, group="Profile")]

    def plan(self, ctx: Context) -> Plan:
        plan = Plan("GNOME Terminal").add(signs())
        mate = runner.which("mate-terminal")
        if mate:
            self._mate(ctx, plan)
        if runner.which("gnome-terminal") or not mate:
            self._gnome(ctx, plan)
        return plan

    @staticmethod
    def _mate(ctx: Context, plan: Plan) -> None:
        """The same ideas under older names."""
        c, o = ctx.c, ctx.o
        known = _parse_list(dconf_read(MT_ROOT + "global/profile-list")) or ["default"]
        if "linuxricer" not in known:
            plan.add(DconfWrite(MT_ROOT + "global/profile-list", _gv_list([*known, "linuxricer"])))
        for k, v in [("visible-name", gv("LinuxRicer")), ("use-theme-colors", "false"), ("foreground-color", gv(c["fg"])), ("background-color", gv(c["bg"])),
                     ("bold-color-same-as-fg", "true"), ("palette", gv(":".join(ctx.p.ansi))), ("use-system-font", "false"), ("font", gv(font_str(o["font"], o["font_size"]))),
                     ("cursor-shape", gv({"beam": "ibeam", "block": "block", "underline": "underline"}[o["cursor"]]))]:
            plan.add(DconfWrite(f"{MT_ROOT}profiles/linuxricer/{k}", v))
        if o["make_default"]:
            plan.add(DconfWrite(MT_ROOT + "global/default-profile", gv("linuxricer")))

    @staticmethod
    def _gnome(ctx: Context, plan: Plan) -> None:
        c, o = ctx.c, ctx.o
        p = f"{GT_ROOT}:{GT_UUID}/"
        current = _parse_list(dconf_read(GT_ROOT + "list"))
        if GT_UUID not in current:
            if not current:
                default = (dconf_read(GT_ROOT + "default") or "").strip("'")
                current = [default] if default else []
            plan.add(DconfWrite(GT_ROOT + "list", _gv_list(current + [GT_UUID])))
        cur = {"beam": "ibeam", "block": "block", "underline": "underline"}[o["cursor"]]
        for k, v in [("visible-name", gv("LinuxRicer")), ("use-theme-colors", "false"),
                     ("foreground-color", gv(c["fg"])), ("background-color", gv(c["bg"])),
                     ("palette", _gv_list(ctx.p.ansi)), ("bold-color-same-as-fg", "true"),
                     ("cursor-colors-set", "true"), ("cursor-background-color", gv(c["cursor"])),
                     ("cursor-foreground-color", gv(c["bg"])), ("highlight-colors-set", "true"),
                     ("highlight-background-color", gv(c["selection"])),
                     ("highlight-foreground-color", gv(c["sel_fg"])), ("use-system-font", "false"),
                     ("font", gv(font_str(o["font"], o["font_size"]))), ("cursor-shape", gv(cur)),
                     ("bold-is-bright", "false")]:
            plan.add(DconfWrite(p + k, v))
        if o["make_default"]:
            plan.add(DconfWrite(GT_ROOT + "default", gv(GT_UUID)))


# ------------------------------------------------------------------ ptyxis
class Ptyxis(Module):
    id = "ptyxis"
    name = "Ptyxis"
    category = "terminals"
    icon = "lr-terminal-symbolic"
    description = "GNOME's container-aware terminal (default on Ubuntu 25.10+ and Fedora)."
    binaries = ["ptyxis"]
    flatpaks = ["app.devsuite.Ptyxis"]
    packages = {"debian": ["ptyxis"], "arch": ["ptyxis"], "fedora": ["ptyxis"]}
    flatpak_install = "app.devsuite.Ptyxis"
    options = [FONT, SIZE, OPACITY]

    def plan(self, ctx: Context) -> Plan:
        c, o = ctx.c, ctx.o
        sec = [f"Foreground={c['fg']}", f"Background={c['bg']}", f"Cursor={c['cursor']}"] + \
              [f"Color{i}={x}" for i, x in enumerate(ctx.p.ansi)]
        body = "\n".join(sec)
        palette = (f"[Palette]\nName=LinuxRicer ({ctx.p.name})\nPrimary=true\n\n[Light]\n{body}\n\n[Dark]\n{body}\n")
        plan = Plan("Ptyxis").add(signs())
        native = runner.which("ptyxis") is not None
        if native:
            plan.add(FileWrite(DATA / "org.gnome.Ptyxis/palettes/linuxricer.palette", palette))
        if "app.devsuite.Ptyxis" in ctx.env.flatpaks:
            plan.add(FileWrite(HOME / ".var/app/app.devsuite.Ptyxis/data/org.gnome.Ptyxis/palettes/linuxricer.palette",
                               palette))
        uuid = (dconf_read("/org/gnome/Ptyxis/default-profile-uuid") or "").strip("'")
        if not uuid:
            ids = _parse_list(dconf_read("/org/gnome/Ptyxis/profile-uuids"))
            uuid = ids[0] if ids else ""
        if not uuid:  # it makes its first profile when it is opened, and stays purple on Ubuntu until then: this is that profile
            uuid = "4c696e75785269636572507479786973"
            plan.add(DconfWrite("/org/gnome/Ptyxis/profile-uuids", f"[{gv(uuid)}]"), DconfWrite("/org/gnome/Ptyxis/default-profile-uuid", gv(uuid)))
        base = f"/org/gnome/Ptyxis/Profiles/{uuid}/"
        plan.add(DconfWrite(base + "palette", gv("linuxricer")), DconfWrite(base + "opacity", f"{o['opacity']:.2f}"))
        plan.add(DconfWrite("/org/gnome/Ptyxis/use-system-font", "false"),
                 DconfWrite("/org/gnome/Ptyxis/font-name", gv(font_str(o["font"], o["font_size"]))))
        return plan


# ---------------------------------------------------------- xfce4-terminal
class XfceTerminal(Module):
    id = "xfce_terminal"
    name = "Xfce Terminal"
    category = "terminals"
    icon = "lr-terminal-symbolic"
    description = "Installs a colour preset and applies it through xfconf."
    binaries = ["xfce4-terminal"]
    packages = {"debian": ["xfce4-terminal"], "arch": ["xfce4-terminal"]}
    options = [FONT, SIZE, OPACITY,
               Option("scrollbar", "Hide scrollbar", "bool", True, group="Window"), official_option()]

    def plan(self, ctx: Context) -> Plan:
        c, o = dict(ctx.c), ctx.o
        pal = ";".join(ctx.p.ansi)
        official = o["official"] and ports.text(ctx.p, "xfce_terminal")
        if official:
            kv = dict(re.findall(r"^(\w+)=(.*)$", official, re.M))
            pal = kv.get("ColorPalette", pal)
            c.update(fg=kv.get("ColorForeground", c["fg"]), bg=kv.get("ColorBackground", c["bg"]),
                     cursor=kv.get("ColorCursor", c["cursor"]))
            c.update(_selection(c, kv.get("ColorSelectionBackground"), kv.get("ColorSelection")))
        scheme = (f"[Scheme]\nName=LinuxRicer\nColorForeground={c['fg']}\nColorBackground={c['bg']}\n"
                  f"ColorCursor={c['cursor']}\nColorCursorUseDefault=FALSE\nColorBold={c['fg']}\n"
                  f"ColorBoldUseDefault=FALSE\nColorSelection={c['sel_fg']}\nColorSelectionBackground={c['selection']}\n"
                  f"ColorSelectionUseDefault=FALSE\nTabActivityColor={c['accent']}\nColorPalette={pal}\n")
        ch = "xfce4-terminal"
        plan = Plan("Xfce Terminal").add(signs(), 
            FileWrite(DATA / "xfce4/terminal/colorschemes/linuxricer.theme", scheme),
            Xfconf(ch, "/color-foreground", [("string", c["fg"])]),
            Xfconf(ch, "/color-background", [("string", c["bg"])]),
            Xfconf(ch, "/color-cursor", [("string", c["cursor"])]),
            Xfconf(ch, "/color-cursor-use-default", [("bool", "false")]),
            Xfconf(ch, "/color-selection", [("string", c["sel_fg"])]),
            Xfconf(ch, "/color-selection-background", [("string", c["selection"])]),
            Xfconf(ch, "/color-selection-use-default", [("bool", "false")]),
            Xfconf(ch, "/color-bold-use-default", [("bool", "true")]),
            Xfconf(ch, "/color-palette", [("string", pal)]),
            Xfconf(ch, "/font-use-system", [("bool", "false")]),
            Xfconf(ch, "/font-name", [("string", font_str(o["font"], o["font_size"]))]),
        )
        if o["opacity"] < 0.999:
            plan.add(Xfconf(ch, "/background-mode", [("string", "TERMINAL_BACKGROUND_TRANSPARENT")]),
                     Xfconf(ch, "/background-darkness", [("double", f"{o['opacity']:.2f}")]))
        else:
            plan.add(Xfconf(ch, "/background-mode", [("string", "TERMINAL_BACKGROUND_SOLID")]))
        if o["scrollbar"]:
            plan.add(Xfconf(ch, "/scrolling-bar", [("string", "TERMINAL_SCROLLBAR_NONE")]))
        return plan


# ----------------------------------------------------------------- konsole
class Konsole(Module):
    id = "konsole"
    name = "Konsole"
    category = "terminals"
    icon = "lr-terminal-symbolic"
    description = "KDE terminal: colour scheme plus a 'LinuxRicer' profile set as default."
    binaries = ["konsole"]
    packages = {"debian": ["konsole"], "arch": ["konsole"]}
    options = [FONT, SIZE, OPACITY, official_option()]

    def plan(self, ctx: Context) -> Plan:
        c, o, a = ctx.c, ctx.o, ctx.p.ansi

        def rgb(h: str) -> str:
            return ",".join(str(x) for x in C.to_rgb(h))

        lines = [f"[Background]\nColor={rgb(c['bg'])}\n", f"[BackgroundIntense]\nColor={rgb(c['bg'])}\n",
                 f"[Foreground]\nColor={rgb(c['fg'])}\n", f"[ForegroundIntense]\nColor={rgb(c['fg'])}\n"]
        for i in range(8):
            lines.append(f"[Color{i}]\nColor={rgb(a[i])}\n")
            lines.append(f"[Color{i}Intense]\nColor={rgb(a[i + 8])}\n")
        lines.append(f"[General]\nDescription=LinuxRicer\nOpacity={o['opacity']:.2f}\nBlur=true\n")
        official = o["official"] and ports.text(ctx.p, "konsole")
        if official:
            t = fsutil.ini_set(official, "General", "Description", "LinuxRicer", spaced=False)
            t = fsutil.ini_set(t, "General", "Opacity", f"{o['opacity']:.2f}", spaced=False)
            lines = [t]
        profile = (f"[Appearance]\nColorScheme=LinuxRicer\nFont={o['font']},{o['font_size']},-1,5,400,0,0,0,0,0,0,0,0,0,0,1\n\n"
                   f"[General]\nName=LinuxRicer\nParent=FALLBACK/\n")
        return Plan("Konsole").add(signs(), 
            FileWrite(DATA / "konsole/LinuxRicer.colorscheme", "\n".join(lines)),
            FileWrite(DATA / "konsole/LinuxRicer.profile", profile),
            FileWrite(CONFIG / "konsolerc", lambda old: fsutil.ini_set(old, "Desktop Entry", "DefaultProfile",
                                                                      "LinuxRicer.profile", spaced=False)))


# ------------------------------------------------------------------- tilix
class Tilix(Module):
    id = "tilix"
    name = "Tilix"
    category = "terminals"
    icon = "lr-terminal-symbolic"
    description = "Tiling GTK terminal. Recolours the default profile."
    binaries = ["tilix"]
    packages = {"debian": ["tilix"], "arch": ["tilix"]}
    options = [FONT, SIZE, OPACITY, official_option()]

    def plan(self, ctx: Context) -> Plan:
        c, o = ctx.c, ctx.o
        uuid = (dconf_read("/com/gexperts/Tilix/profiles/default") or "").strip("'")
        if not uuid:
            ids = _parse_list(dconf_read("/com/gexperts/Tilix/profiles/list"))
            uuid = ids[0] if ids else "2b7c4080-0ddd-46c5-8f23-563fd3ba789d"
        p = f"/com/gexperts/Tilix/profiles/{uuid}/"
        plan = Plan("Tilix").add(signs())
        c = dict(c)
        palette = ctx.p.ansi
        official = o["official"] and ports.text(ctx.p, "tilix")
        if official:
            j = json.loads(official)
            palette = j.get("palette", palette)
            c.update(fg=j.get("foreground-color", c["fg"]), bg=j.get("background-color", c["bg"]),
                     cursor=j.get("cursor-background-color", c["cursor"]))
            c.update(_selection(c, j.get("highlight-background-color"), j.get("highlight-foreground-color")))
        for k, v in [("use-theme-colors", "false"), ("foreground-color", gv(c["fg"])),
                     ("background-color", gv(c["bg"])), ("palette", _gv_list(palette)),
                     ("cursor-colors-set", "true"), ("cursor-background-color", gv(c["cursor"])),
                     ("cursor-foreground-color", gv(c["bg"])), ("highlight-colors-set", "true"),
                     ("highlight-background-color", gv(c["selection"])),
                     ("highlight-foreground-color", gv(c["sel_fg"])), ("use-system-font", "false"),
                     ("font", gv(font_str(o["font"], o["font_size"]))),
                     ("background-transparency-percent", str(int(round((1 - o["opacity"]) * 100))))]:
            plan.add(DconfWrite(p + k, v))
        return plan


MODULES = [Kitty, Alacritty, Ptyxis, GnomeTerminal, XfceTerminal, Foot, Ghostty, WezTerm, Konsole, Tilix]
