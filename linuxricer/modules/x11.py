"""Launchers, compositors, widgets and notifications: Rofi, Picom, Conky, Polybar, Dunst, i3/Sway."""

from __future__ import annotations

import json
import os
import re
import shlex

from ..core import ports
from ..core import color as C
from ..core import fsutil, runner
from functools import lru_cache
from pathlib import Path

from ..core.actions import Command, FileWrite, Plan, Xfconf
from ..core.desktop import composited, font_name, font_str, program_version
from ..core.paths import CONFIG
from ..core.state import DRAWN
from .base import official_option, signal, Context, Module, Option
from .drawn import CHOICES, by_look, css as drawn_css, look_option, screens as drawn_screens


def _desktop_entry(name: str, exec_argv: list[str], comment: str) -> str:
    def q(a: str) -> str:
        return '"' + a.replace("\\", "\\\\").replace('"', '\\"') + '"' if any(ch in a for ch in ' "\'') else a
    return ("[Desktop Entry]\nType=Application\n" f"Name={name}\nComment={comment}\nExec={' '.join(q(a) for a in exec_argv)}\n"
            "X-GNOME-Autostart-enabled=true\nHidden=false\nNoDisplay=true\n")


# -------------------------------------------------------------------- Rofi
def _one_string_a_line(rasi: str) -> str:
    """Rofi reads a string up to the last quote of its line: with two of them there, the title showed the name of its font."""
    return re.sub(r'(?<=";) +(?=[^\n]*")', "\n    ", rasi)


def _corners(ctx: Context) -> str:
    """Without a compositor what is outside the round corners would be black: there Rofi paints what was on the screen."""
    if ctx.env.session != "x11" or "picom" in ctx.also or composited():
        return ""
    return 'window { transparency: "screenshot"; }\n'


def _rasi(ctx: Context) -> str:
    c, o = ctx.c, ctx.o
    a = lambda k, al: C.hex_alpha(c[k], al)  # noqa: E731
    font = f'"{font_str(o["font"], o["font_size"])}"'
    r = o["radius"]
    head = f"""/* LinuxRicer rofi theme ({ctx.p.name}) - layout: {o['layout']} */
configuration {{
    show-icons: true;
    drun-display-format: "{{name}}";
    display-drun: "  Apps";
    display-run: "  Run";
    display-window: "  Windows";
}}
* {{
    bg: {a('bg', o['opacity'])};
    bg-alt: {a('bg_alt', min(1.0, o['opacity'] + 0.04))};
    surface: {c['surface']};
    row: {c['sel_tint']};
    row-text: {C.ensure_contrast(c['accent'], c['sel_tint'], 4.5)};
    fg: {c['fg']};
    muted: {c['muted']};
    accent: {c['accent']};
    accent2: {c['accent2']};
    accent-fg: {c['accent_fg']};
    ink: {c['ink']};
    border-col: {c['border']};
    urgent: {c['red']};
    font: {font};
    background-color: transparent;
    text-color: @fg;
}}
element-text, element-icon {{ background-color: transparent; text-color: inherit; vertical-align: 0.5; }}
"""
    lay = o["layout"]
    icon = o["icon_size"]
    if lay in DRAWN:
        return head + drawn_screens.rofi(lay, c, ctx.dark, ctx.fonts["title"], icon)
    if lay == "graffiti":
        return head + f"""
window {{ width: 660px; location: center; anchor: center; border: 3px; border-color: @ink;
         border-radius: {r + 4}px {max(2, r // 3)}px {r + 4}px {max(2, r // 3)}px; background-color: @bg; }}
mainbox {{ padding: 18px 20px; spacing: 14px; children: [ textbox-tag, inputbar, listview ]; }}
textbox-tag {{ expand: false; str: "LAUNCH //"; font: "Anton 22"; text-color: @accent; }}
inputbar {{ padding: 10px 14px; spacing: 12px; background-color: @bg-alt; border: 2px; border-color: @ink;
           border-radius: 6px 15px 6px 15px; children: [ prompt, entry ]; }}
prompt {{ text-color: @accent2; }}
entry {{ placeholder: "tag something…"; placeholder-color: @muted; }}
listview {{ lines: 8; spacing: 6px; scrollbar: false; fixed-height: false; dynamic: true; }}
element {{ padding: 9px 12px; spacing: 12px; border-radius: 12px 4px 12px 4px; }}
element selected.normal {{ background-color: @accent; text-color: @ink; border: 0 0 0 4px; border-color: @accent2; }}
element-icon {{ size: {icon}px; }}
"""
    if lay == "hud":
        return head + f"""
window {{ location: west; anchor: west; x-offset: 64px; width: 560px; height: 72%; border: 0; border-radius: 0; }}
mainbox {{ padding: 18px 18px 16px 22px; border: 0 0 0 2px; border-color: @accent; background-color: @bg;
          children: [ textbox-kicker, inputbar, listview, textbox-footer ]; spacing: 0; }}
textbox-kicker {{ expand: false; str: "// LOCAL APPLICATION UPLINK"; text-color: @accent; padding: 0 0 12px 2px; }}
inputbar {{ spacing: 9px; padding: 8px 8px 9px 2px; margin: 0 0 12px 0; border: 0 0 1px 0; border-color: @accent2;
           children: [ prompt, entry ]; }}
prompt {{ text-color: @accent; }}
entry {{ placeholder: "scan executable signatures..."; placeholder-color: @muted; }}
listview {{ lines: 9; columns: 1; cycle: true; dynamic: true; scrollbar: false; fixed-height: true; spacing: 5px; }}
element {{ orientation: horizontal; spacing: 13px; padding: 9px 13px 9px 10px; margin: 0 24px 0 0; border: 0 0 1px 1px;
          border-color: {a('border', 0.55)}; border-radius: 0; }}
element selected.normal {{ margin: 0 0 0 14px; border: 0 0 1px 3px; border-color: @accent2; background-color: @row; }}
element-icon {{ size: {icon}px; }}
textbox-footer {{ expand: false; str: "[ ↑ ↓ ] TARGET   [ ENTER ] EXECUTE   [ ESC ] DISCONNECT"; padding: 12px 0 0 2px;
                 margin: 12px 0 0 0; border: 1px 0 0 0; border-color: {a('accent', 0.33)}; text-color: @muted; }}
"""
    if lay == "grid":
        return head + f"""
window {{ width: 820px; border: {ctx.style.get('border', 2)}px; border-color: @border-col; border-radius: {r + 6}px; background-color: @bg; }}
mainbox {{ padding: 24px; spacing: 18px; children: [ inputbar, listview ]; }}
inputbar {{ padding: 12px 16px; border-radius: {r + 2}px; background-color: @bg-alt; children: [ prompt, entry ]; spacing: 12px; }}
prompt {{ text-color: @accent; }}
entry {{ placeholder: "Search apps"; placeholder-color: @muted; }}
listview {{ columns: 5; lines: 3; spacing: 12px; fixed-height: true; scrollbar: false; }}
element {{ orientation: vertical; padding: 16px 8px; spacing: 10px; border-radius: {r + 2}px; }}
element selected.normal {{ background-color: @row; text-color: @row-text; }}
element-icon {{ size: {icon * 2}px; horizontal-align: 0.5; }}
element-text {{ horizontal-align: 0.5; }}
"""
    if lay == "list":
        return head + f"""
window {{ location: west; anchor: west; width: 420px; height: 100%; border: 0 {ctx.style.get('border', 2)}px 0 0; border-color: @border-col;
         border-radius: 0; background-color: @bg; }}
mainbox {{ padding: 28px 20px; spacing: 16px; children: [ inputbar, listview, mode-switcher ]; }}
inputbar {{ padding: 10px 14px; border-radius: {r}px; background-color: @bg-alt; children: [ prompt, entry ]; spacing: 10px; }}
prompt {{ text-color: @accent; }}
entry {{ placeholder: "Search"; placeholder-color: @muted; }}
listview {{ lines: 14; scrollbar: false; spacing: 4px; }}
element {{ padding: 9px 12px; spacing: 12px; border-radius: {r}px; }}
element selected.normal {{ background-color: @accent; text-color: @accent-fg; }}
element-icon {{ size: {icon}px; }}
mode-switcher {{ spacing: 8px; }}
button {{ padding: 8px; border-radius: {r}px; background-color: @bg-alt; text-color: @muted; }}
button selected {{ background-color: @row; text-color: @row-text; }}
"""
    # spotlight (default)
    return head + f"""
window {{ width: 640px; location: center; anchor: center; y-offset: -120px; border: {ctx.style.get('border', 2)}px;
         border-color: @border-col; border-radius: {r + 6}px; background-color: @bg; }}
mainbox {{ padding: 14px; spacing: 12px; children: [ inputbar, listview ]; }}
inputbar {{ padding: 14px 18px; border-radius: {r + 2}px; background-color: @bg-alt; children: [ prompt, entry ]; spacing: 14px; }}
prompt {{ text-color: @accent; }}
entry {{ placeholder: "Type to search…"; placeholder-color: @muted; }}
listview {{ lines: 8; scrollbar: false; spacing: 4px; fixed-height: false; dynamic: true; }}
element {{ padding: 10px 14px; spacing: 14px; border-radius: {r}px; }}
element selected.normal {{ background-color: @row; text-color: @fg; border: 0 0 0 3px; border-color: @accent; }}
element-icon {{ size: {icon}px; }}
element-text selected {{ text-color: @fg; }}
"""


class Rofi(Module):
    id = "rofi"
    name = "Rofi"
    category = "bars"
    icon = "lr-launcher-symbolic"
    description = "App launcher themes: spotlight, grid, sidebar list or CyberNetrunner HUD."
    binaries = ["rofi"]
    packages = {"debian": ["rofi"], "arch": ["rofi"], "fedora": ["rofi"]}
    options = [Option("layout", "Layout", "choice",
                      by_look("spotlight", hud="hud", retro="list", graffiti="graffiti"),
                      choices=[("spotlight", "Spotlight (centred)"), ("grid", "App grid"), ("list", "Sidebar list"),
                               ("hud", "HUD (CyberNetrunner)"), ("graffiti", "Paste-up (Wildstyle)"), *CHOICES]),
               Option("font", "Font", "font", "@font.ui"),
               Option("font_size", "Font size", "int", 12, min=7, max=24),
               Option("icon_size", "Icon size", "int", "@style.launcher_icons", min=12, max=96),
               Option("radius", "Corner radius", "int", "@style.radius", min=0, max=24),
               Option("opacity", "Opacity", "float", "@style.opacity", min=0.4, max=1.0, step=0.01, digits=2),
               official_option()]
    apply_note = "Open rofi (e.g. rofi -show drun) to see the theme."

    def plan(self, ctx: Context) -> Plan:
        rasi = (ctx.o["official"] and ports.text(ctx.p, "rofi")) or _one_string_a_line(_rasi(ctx) + _corners(ctx))
        return Plan("Rofi").add(
            FileWrite(CONFIG / "rofi/linuxricer.rasi", rasi),
            FileWrite(CONFIG / "rofi/config.rasi", lambda old: fsutil.upsert_block(
                old, "theme", '@theme "~/.config/rofi/linuxricer.rasi"', fsutil.SLASH)))


# --------------------------------------------------------------- Ulauncher
class Ulauncher(Module):
    id = "ulauncher"
    name = "Ulauncher"
    category = "bars"
    icon = "lr-launcher-symbolic"
    description = "App launcher for GNOME, Xfce and others. Installs a theme and selects it."
    binaries = ["ulauncher"]
    url = "https://ulauncher.io"
    options = [Option("radius", "Corner radius", "int", "@style.radius", min=0, max=24), Option("opacity", "Opacity", "float", "@style.opacity", min=0.4, max=1.0, step=0.01, digits=2),
               look_option("The window, the search field and the chosen app as in one of the drawn rices")]
    apply_note = "The first time, start Ulauncher again. After that it changes at once."

    def plan(self, ctx: Context) -> Plan:
        c, f, o, look = ctx.c, ctx.fonts, ctx.o, ctx.o["look"]
        drawn = look in DRAWN
        box = drawn_screens.popup(look, c, ctx.dark, o["radius"]) if drawn else {
            "bg": c["bg"], "fg": c["fg"], "line": c["accent"], "wide": ctx.style.get("border", 2), "hot": c["sel_tint"], "on_hot": c["fg"]}
        css = f"""/* LinuxRicer ({ctx.p.name}) */
.app {{ font-family: {font_name(f['ui'])}, sans-serif; color: {box['fg']}; background-color: {C.rgba(box['bg'], o['opacity'])}; border: {box['wide']}px solid {box['line']};
        border-radius: {o['radius'] + 4 if o['radius'] else 0}px; box-shadow: 0 3px 14px rgba(0, 0, 0, 0.45); }}
.input {{ font-size: 170%; padding: 5px 0 5px 9px; color: {box['fg']}; caret-color: {c['cursor']}; background: none; border: none; box-shadow: none; }}
.input selection {{ background-color: {c['selection']}; color: {c['sel_fg']}; }}
.item-box {{ border-radius: {o['radius']}px; }}
.item-name, .item-text, .item-shortcut {{ color: inherit; }}
.item-name {{ font-size: 120%; }}
.item-descr {{ font-size: 80%; opacity: 0.8; }}
.item-shortcut {{ opacity: 0.7; }}
.small-result-item .item-name {{ font-size: 100%; }}
.selected.item-box {{ background-color: {box['hot']}; color: {box['on_hot']}; }}
.prefs-btn {{ border-radius: 12px; opacity: 0.8; background: none; border: none; box-shadow: none; }}
.prefs-btn:hover {{ background-color: alpha({box['fg']}, 0.2); }}
.no-window-shadow {{ margin: -20px; }}
"""
        files: dict[str, bytes] = {}
        if drawn:
            more, files = drawn_css.ulauncher(look, c, ctx.dark)
            css += more
        manifest = {"manifest_version": "1", "name": "linuxricer", "display_name": f"LinuxRicer ({ctx.p.name})", "extend_theme": None, "css_file": "theme.css", "css_file_gtk_3.20+": "theme.css",
                    "matched_text_hl_colors": {"when_selected": c["accent"] if C.contrast(c["accent"], box["hot"]) >= 3 else box["on_hot"], "when_not_selected": C.ensure_contrast(c["accent"], box["bg"], 3.5)}}
        folder = CONFIG / "ulauncher/user-themes/linuxricer"

        def settings(old):
            new = "theme_name" if '"theme_name"' in (old or "") else "theme-name"  # Ulauncher 6 writes it in the first way
            return fsutil.jsonc_set_top(old, new, "linuxricer")
        return Plan("Ulauncher").add(FileWrite(folder / "manifest.json", json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"), FileWrite(folder / "theme.css", css),
                                     *(FileWrite(folder / name, data) for name, data in files.items()), FileWrite(CONFIG / "ulauncher/settings.json", settings),
                                     signal("ulauncher", "HUP", "Reload Ulauncher"))


# ------------------------------------------------------------------- Picom
XFWM_COMPOSITING = "xfconf-query -c xfwm4 -p /general/use_compositing -n -t bool -s"
PICOM_FOR_XFWM = """#!/bin/sh
# Picom instead of Xfwm4's compositor (written by LinuxRicer). If Picom can't start, or when it ends,
# Xfwm4's comes back: without any compositor, transparent windows are black.
{set} false
pkill -USR1 -u "$(id -u)" -x picom && exit 0    # it runs already: read the settings again
sleep 1    # Xfwm4 lets go of the screen
picom --config {cfg}
{set} false
{set} true
"""


class Picom(Module):
    id = "picom"
    rice_default = False
    name = "Picom compositor"
    category = "desktop"
    icon = "lr-sparkle-symbolic"
    description = "X11 compositor: rounded corners, blur, shadows and fades for i3, Openbox, Xfce…"
    binaries = ["picom"]
    sessions = {"x11"}
    packages = {"debian": ["picom"], "arch": ["picom"], "fedora": ["picom"]}
    options = [Option("radius", "Corner radius", "int", "@style.radius", min=0, max=30),
               Option("shadows", "Shadows", "bool", "@style.shadows"),
               Option("blur", "Background blur (GLX)", "bool", "@style.blur"),
               Option("fading", "Fade windows", "bool", True),
               Option("inactive", "Inactive window opacity", "float", 1.0, min=0.5, max=1.0, step=0.01, digits=2),
               Option("backend", "Backend", "choice", "glx", choices=[("glx", "GLX (blur capable)"), ("xrender", "XRender (safe)")]),
               Option("autostart", "Start at login", "bool", True),
               Option("xfwm_off", "Use Picom instead of Xfwm4's compositor (Xfce)", "bool", False,
                      subtitle="Only one of them can run. Off: Xfwm4 goes on drawing transparency and shadows, and Picom doesn't start"),
               official_option()]
    apply_note = "Starts when you next log in. On Xfce only if it may replace Xfwm4's compositor, and then right away."

    def plan(self, ctx: Context) -> Plan:
        o = ctx.o
        blur = o["blur"] and o["backend"] == "glx"
        conf = f"""# LinuxRicer picom config ({ctx.p.name}). No shaders, commands or network.
backend = "{o['backend']}";
vsync = true;
corner-radius = {o['radius']};
rounded-corners-exclude = [ "window_type = 'dock'", "window_type = 'desktop'", "class_g = 'Conky'" ];
shadow = {'true' if o['shadows'] else 'false'};
shadow-radius = 18;
shadow-opacity = 0.40;
shadow-offset-x = -12;
shadow-offset-y = -12;
shadow-exclude = [ "window_type = 'dock'", "window_type = 'desktop'", "class_g = 'Conky'", "_GTK_FRAME_EXTENTS@" ];
fading = {'true' if o['fading'] else 'false'};
fade-in-step = 0.06;
fade-out-step = 0.06;
inactive-opacity = {o['inactive']:.2f};
frame-opacity = 1.0;
detect-rounded-corners = true;
detect-client-opacity = true;
"""
        if blur:
            conf += 'blur-method = "dual_kawase";\nblur-strength = 5;\nblur-background-exclude = [ "window_type = \'desktop\'", "_GTK_FRAME_EXTENTS@" ];\n'
        official = o["official"] and ports.text(ctx.p, "picom")
        if official:
            conf = official
        cfg = CONFIG / "picom/picom.conf"
        plan = Plan("Picom").add(FileWrite(cfg, conf))
        auto = CONFIG / "autostart/linuxricer-picom.desktop"
        start = ["picom", "--config", str(cfg)]
        if ctx.env.desktop == "xfce":
            return self._xfce(plan, ctx, cfg, auto)
        if o["autostart"]:
            plan.add(FileWrite(auto, _desktop_entry("Picom (LinuxRicer)", start, "Compositor")))
        return plan

    @staticmethod
    def _xfce(plan: Plan, ctx: Context, cfg: Path, auto: Path) -> Plan:
        """Xfwm4 has a compositor of its own and only one can run. It is never turned off here:
        the script does that, right before it starts Picom, and turns it on again when Picom ends."""
        o, script = ctx.o, CONFIG / "picom/linuxricer-start.sh"
        # [p]: so that it doesn't find the shell it is written in
        ours = shlex.quote("[p]icom --config " + re.escape(str(cfg)))
        stop = ["sh", "-c", f"pkill -u {os.getuid()} -f {ours} && sleep 1 && {XFWM_COMPOSITING} false && {XFWM_COMPOSITING} true"]
        if o["xfwm_off"]:
            plan.add(FileWrite(script, PICOM_FOR_XFWM.format(set=XFWM_COMPOSITING, cfg=shlex.quote(str(cfg)))))
            if o["autostart"]:
                had = auto.exists()
                plan.add(FileWrite(auto, _desktop_entry("Picom (LinuxRicer)", ["sh", str(script)], "Compositor")),
                         Command(runner.staying(["sh", str(script)]), "Start Picom", optional=True, rerun_on_restore=had, undo=None if had else stop))
            return plan
        if auto.exists():  # from an earlier apply: Picom gives the screen back
            entry = _desktop_entry("Picom (LinuxRicer)", ["picom", "--config", str(cfg)], "Compositor")
            plan.add(FileWrite(auto, entry.replace("Hidden=false", "Hidden=true").replace("enabled=true", "enabled=false")),
                     Command(stop, "Give transparency back to Xfwm4", optional=True, rerun_on_restore=False, keeps="Xfwm4's compositor"))
        if "xfwm" not in ctx.also:  # that target has a switch for it
            plan.add(Xfconf("xfwm4", "/general/use_compositing", [("bool", "true")]))
        return plan


# ------------------------------------------------------------------- Conky
def _see_through(conf: str) -> str:
    """A widget without a background of its own, for the Conky that is installed. The names changed with 1.27, and that one
    finds out by itself whether see-through windows are drawn. An older one is black behind the text if they aren't: without
    `argb_visual` it copies your wallpaper instead."""
    if program_version("conky") >= (1, 27):
        conf = re.sub(r"own_window_(?:transparent|argb_visual|colour|argb_value) = [^,]*, *", "", conf)
        conf = conf.replace("own_window = true,", "own_window = true, own_window_color = '#00000000',", 1)
        return re.sub(r"out_to_(x|wayland) = true,", lambda m: f"output_backend = '{'x11' if m[1] == 'x' else 'wayland'}',", conf)
    if not composited():
        conf = re.sub(r"own_window_(?:transparent|colour|argb_value) = [^,]*, *", "", conf)
        conf = conf.replace("own_window_argb_visual = true,", "own_window_argb_visual = false, own_window_transparent = true,")
    return conf


class Conky(Module):
    id = "conky"
    rice_default = False
    name = "Conky widgets"
    category = "bars"
    icon = "lr-chart-symbolic"
    description = "Desktop system monitor widgets that sit below your windows."
    binaries = ["conky"]
    packages = {"debian": ["conky-all"], "arch": ["conky"], "fedora": ["conky"]}
    options = [Option("layout", "Layout", "choice", "card",
                      choices=[("card", "System card"), ("clock", "Big clock"), ("hud", "HUD telemetry")]),
               Option("position", "Position", "choice", "top_right",
                      choices=[("top_right", "Top right"), ("middle_right", "Middle right"), ("bottom_right", "Bottom right"),
                               ("top_left", "Top left"), ("bottom_left", "Bottom left"), ("middle_middle", "Centre")]),
               Option("autostart", "Start at login", "bool", True),
               Option("restart", "Restart now", "bool", True),
               official_option()]

    def plan(self, ctx: Context) -> Plan:
        c, o, f = ctx.c, ctx.o, ctx.fonts
        h = C.bare
        wayland = ctx.env.is_wayland
        out = "out_to_wayland = true," if wayland and ctx.env.desktop not in ("gnome",) else "out_to_x = true,"
        kind = "override" if ctx.env.desktop == "i3" and not wayland else "normal"  # i3 would put it on top of your windows
        cfg = f"""-- LinuxRicer conky ({ctx.p.name}) - layout {o['layout']}
conky.config = {{
  alignment = '{o['position']}', gap_x = 36, gap_y = 48,
  minimum_width = 280, maximum_width = 320,
  own_window = true, own_window_type = '{kind}', own_window_class = 'LinuxRicerConky',
  own_window_transparent = true, own_window_argb_visual = true, own_window_argb_value = 0,
  own_window_hints = 'undecorated,below,sticky,skip_taskbar,skip_pager',
  {out}
  double_buffer = true, update_interval = 1.0, draw_shades = false, draw_outline = false, draw_borders = false,
  use_xft = true, font = '{f['mono']}:size=10', default_color = '{h(c['fg'])}',
  color1 = '{h(c['accent'])}', color2 = '{h(c['accent2'])}', color3 = '{h(c['yellow'])}', color4 = '{h(c['muted'])}',
  cpu_avg_samples = 2, net_avg_samples = 2,
}};
"""
        if o["layout"] == "clock":
            text = f"""${{alignr}}${{color1}}${{font {f['ui']}:light:size=64}}${{time %H:%M}}${{font}}${{color}}
${{alignr}}${{color4}}${{font {f['ui']}:size=16}}${{time %A, %d %B}}${{font}}${{color}}"""
        elif o["layout"] == "hud":
            text = f"""${{color4}}────────────────────────────${{color}}
${{color1}}${{font {f['mono']}:bold:size=10}}// AUX TELEMETRY${{font}}${{color}}
${{color2}}CPU${{color}}   ${{cpu}}%   ${{color4}}${{cpubar 4,170}}${{color}}
${{color2}}RAM${{color}}   ${{memperc}}%   ${{color4}}${{membar 4,170}}${{color}}
${{color2}}ROOT${{color}}  ${{fs_used_perc /}}%   ${{color4}}${{fs_bar 4,170 /}}${{color}}
${{color3}}LOAD${{color}}  ${{loadavg 1}} / ${{loadavg 2}} / ${{loadavg 3}}
${{color2}}UP${{color}}    ${{uptime_short}}
${{color4}}${{kernel}}${{color}}
${{color4}}────────────────────────────${{color}}"""
        else:
            text = f"""${{color1}}${{font {f['ui']}:bold:size=13}}${{nodename}}${{font}}${{color}}
${{color4}}${{sysname}} ${{kernel}}${{color}}

${{color2}}CPU${{color}} ${{alignr}}${{cpu}}%
${{color1}}${{cpubar 6}}${{color}}
${{color2}}Memory${{color}} ${{alignr}}${{mem}} / ${{memmax}}
${{color1}}${{membar 6}}${{color}}
${{color2}}Disk /${{color}} ${{alignr}}${{fs_used /}} / ${{fs_size /}}
${{color1}}${{fs_bar 6 /}}${{color}}

${{color4}}Uptime${{color}} ${{alignr}}${{uptime_short}}"""
        conf = cfg + "conky.text = [[\n" + text + "\n]];\n"
        official = o["official"] and ports.text(ctx.p, "conky")
        if official:
            conf = official.replace("conky.config = {", "conky.config = {\n  " + out, 1).replace("own_window_type = 'normal'", f"own_window_type = '{kind}'")
        path = CONFIG / "conky/linuxricer.conf"
        plan = Plan("Conky").add(FileWrite(path, _see_through(conf)))
        if wayland and ctx.env.desktop == "gnome":
            plan.notes.append("GNOME on Wayland cannot show Conky widgets properly; use an X11 session or a GNOME extension.")
        if o["autostart"]:
            plan.add(FileWrite(CONFIG / "autostart/linuxricer-conky.desktop",
                               _desktop_entry("Conky (LinuxRicer)", ["conky", "-c", str(path), "--daemonize", "--pause=3"],
                                              "Desktop widgets")))
        if o["restart"]:
            stop = ["pkill", "-u", str(os.getuid()), "-f", f"conky -c {path}"]
            had = path.exists()  # undo: back to your previous widget, or none
            plan.add(Command(stop, "Stop old widget", optional=True),
                     Command(runner.staying(["conky", "-c", str(path)]), "Start widget", optional=True, rerun_on_restore=had,
                             undo=None if had else stop))
        return plan


# ------------------------------------------------------------------ Polybar
class Polybar(Module):
    id = "polybar"
    name = "Polybar"
    category = "bars"
    icon = "lr-bar-symbolic"
    description = "Adds a [linuxricer] colour section you can reference as ${linuxricer.accent} and friends."
    binaries = ["polybar"]
    sessions = {"x11"}
    packages = {"debian": ["polybar"], "arch": ["polybar"]}

    def plan(self, ctx: Context) -> Plan:
        c = ctx.c
        keys = ("bg", "bg_alt", "surface", "border", "fg", "muted", "accent", "accent2", "accent_fg", "red", "green",
                "yellow", "blue", "magenta", "cyan", "orange")
        ini = f"; LinuxRicer colours ({ctx.p.name})\n[linuxricer]\n" + "".join(f"{k.replace('_', '-')} = {c[k]}\n" for k in keys)
        ini += f"bg-translucent = {C.hex_alpha(c['bg'], ctx.style.get('opacity', 0.95))}\n"
        main = CONFIG / "polybar/config.ini"
        if not main.exists() and (CONFIG / "polybar/config").exists():
            main = CONFIG / "polybar/config"
        plan = Plan("Polybar").add(FileWrite(CONFIG / "polybar/linuxricer-colors.ini", ini))
        # Yours hides the one of the system, so a new one starts as a copy of that: with our line alone there would be no bar
        start = next((t for p in ("/etc/polybar/config.ini", "/etc/xdg/polybar/config.ini") if (t := fsutil.read_text(Path(p)))), "")
        if start or fsutil.remove_block(fsutil.read_text(main) or "", "colors", fsutil.SEMI).strip():
            plan.add(FileWrite(main, lambda old: fsutil.upsert_block(
                old if fsutil.remove_block(old or "", "colors", fsutil.SEMI).strip() else start, "colors",
                "include-file = ~/.config/polybar/linuxricer-colors.ini", fsutil.SEMI, position="start")))
        else:
            plan.notes.append("Polybar has no configuration yet. Make one, then apply again.")
        return plan.add(Command(["polybar-msg", "cmd", "restart"], "Restart Polybar", optional=True))


# -------------------------------------------------------------------- Dunst
# Before 1.12 it can't read its settings again; it ends, and the next notification starts it
DUNST_AGAIN = 'dunstctl reload 2>/dev/null || pkill -u "$(id -u)" -x dunst'


def _own_dunstrc(old: str | None) -> str | None:
    """Dunst reads the drop-ins next to the first dunstrc it finds. If you have none, that is the system's, and ours are never read:
    you get a copy of that one."""
    if old is not None:
        return None
    system = next((t for p in ("/etc/xdg/dunst/dunstrc", "/etc/dunst/dunstrc") if (t := fsutil.read_text(Path(p)))), None)
    return system or "# LinuxRicer: your own Dunst settings go here. The colours of your rice are in dunstrc.d, next to this file.\n"


class Dunst(Module):
    id = "dunst"
    name = "Dunst notifications"
    category = "bars"
    icon = "lr-bell-symbolic"
    description = "Notification popups via a drop-in file (your dunstrc stays as it is)."
    binaries = ["dunst"]
    packages = {"debian": ["dunst"], "arch": ["dunst"], "fedora": ["dunst"]}
    options = [Option("radius", "Corner radius", "int", "@style.radius", min=0, max=24),
               Option("width", "Width", "int", 360, min=200, max=700),
               Option("origin", "Position", "choice", "top-right",
                      choices=[("top-right", "Top right"), ("top-center", "Top centre"), ("bottom-right", "Bottom right"),
                               ("top-left", "Top left")])]

    def plan(self, ctx: Context) -> Plan:
        c, o, f = ctx.c, ctx.o, ctx.fonts
        look = ctx.style.get("flavor")
        box = drawn_screens.popup(look, c, ctx.dark, o["radius"]) if look in DRAWN else {
            "bg": c["bg_alt"], "fg": c["fg"], "line": c["accent"], "wide": ctx.style.get("border", 2)}
        conf = f"""# LinuxRicer dunst drop-in ({ctx.p.name})
[global]
    font = "{font_str(f['ui'], f['ui_size'])}"
    width = {o['width']}
    origin = {o['origin']}
    offset = (16, 48)
    corner_radius = {o['radius']}
    frame_width = {box['wide']}
    frame_color = "{c['border']}"
    separator_color = frame
    padding = 12
    horizontal_padding = 14
    gap_size = 8
    highlight = "{c['accent']}"
    progress_bar_corner_radius = {max(0, o['radius'] // 2)}

[urgency_low]
    background = "{box['bg']}"
    foreground = "{c['muted']}"

[urgency_normal]
    background = "{box['bg']}"
    foreground = "{c['fg']}"
    frame_color = "{box['line']}"

[urgency_critical]
    background = "{box['bg']}"
    foreground = "{c['fg']}"
    frame_color = "{c['red']}"
"""
        return Plan("Dunst").add(FileWrite(CONFIG / "dunst/dunstrc", _own_dunstrc), FileWrite(CONFIG / "dunst/dunstrc.d/90-linuxricer.conf", conf),
                                 Command(["sh", "-c", DUNST_AGAIN], "Reload dunst", optional=True))


# --------------------------------------------------------------- i3 / Sway
class I3Sway(Module):
    id = "i3sway"
    name = "i3 / Sway"
    category = "desktop"
    icon = "lr-tiles-symbolic"
    description = ("Window border colours, gaps and font through an include file. With SwayFX also rounded "
                   "corners, shadows and blur.")
    binaries = ["i3", "sway"]
    packages = {"debian": ["i3"], "arch": ["i3-wm"]}
    options = [Option("gap_inner", "Inner gaps", "int", "@style.gap", min=0, max=40),
               Option("gap_outer", "Outer gaps", "int", "@style.gap", min=0, max=40),
               Option("border", "Border width", "int", "@style.border", min=0, max=8),
               Option("bar", "Colours and font of their own bar", "bool", True, subtitle="The one that comes with i3 and Sway. Waybar and Polybar have their own targets"),
               Option("rounding", "Corner radius (SwayFX)", "int", "@style.radius", min=0, max=30, group="SwayFX",
                      subtitle="Plain Sway and i3 cannot round windows; SwayFX (a drop-in Sway build) can"),
               Option("shadows", "Shadows (SwayFX)", "bool", "@style.shadows", group="SwayFX"),
               Option("blur", "Blur (SwayFX)", "bool", "@style.blur", group="SwayFX")]

    def plan(self, ctx: Context) -> Plan:
        c, o, f = ctx.c, ctx.o, ctx.fonts
        conf = f"""# LinuxRicer ({ctx.p.name})
font pango:{font_str(f['ui'], f['ui_size'])}
default_border pixel {o['border']}
default_floating_border pixel {o['border']}
gaps inner {o['gap_inner']}
gaps outer {o['gap_outer']}
# class                 border         background     text           indicator       child_border
client.focused          {c['accent']} {c['bg_alt']} {c['fg']} {c['accent2']} {c['accent']}
client.focused_inactive {c['border']} {c['bg_alt']} {c['muted']} {c['border']} {c['border']}
client.unfocused        {c['border']} {c['bg']} {c['muted']} {c['border']} {c['border']}
client.urgent           {c['red']} {c['bg_alt']} {c['fg']} {c['red']} {c['red']}
client.background       {c['bg']}
"""
        def pair(ground: str) -> str:
            return f"{ground} {ground} {C.best_fg(ground)}"
        bar = f"""    font pango:{font_str(f['ui'], f['ui_size'])}
    colors {{
        background {c['bg']}
        statusline {c['fg']}
        separator {c['border']}
        focused_workspace {pair(c['accent'])}
        active_workspace {c['border']} {c['surface']} {c['fg']}
        inactive_workspace {c['bg']} {c['bg']} {c['muted']}
        urgent_workspace {pair(c['red'])}
        binding_mode {pair(c['yellow'])}
    }}""" if o["bar"] else ""
        plan = Plan("i3 / Sway")
        for wm, cfgdir, msg in (("i3", CONFIG / "i3", "i3-msg"), ("sway", CONFIG / "sway", "swaymsg")):
            if not (runner.which(wm) or cfgdir.exists()):
                continue
            text = conf
            if wm == "sway" and swayfx():
                text += _swayfx(ctx)
            elif wm == "sway" and o["rounding"]:
                plan.notes.append("Sway cannot round window corners; SwayFX can (a drop-in Sway build, on Arch from the "
                                  "AUR: swayfx). LinuxRicer adds rounded corners, shadows and blur as soon as it is "
                                  "installed.")
            main = cfgdir / "config"
            # A missing config would make the WM start with ours alone (no keybindings): start from the
            # distribution default instead. The include goes last so it wins over earlier gaps/borders.
            plan.add(FileWrite(cfgdir / "linuxricer.conf", text),
                     FileWrite(main, lambda old, d=cfgdir, w=wm: _in_bars(fsutil.upsert_block(
                         old if old and old.strip() else _default_config(w), "theme", f"include {d}/linuxricer.conf",
                         last=True), bar)))
            if ctx.reload:
                # a reload keeps the gaps of existing workspaces, so set them live as well
                plan.add(Command([msg, "reload"], f"Reload {wm}", optional=True),
                         Command([msg, f"gaps inner all set {o['gap_inner']}"], f"{wm}: inner gaps", optional=True),
                         Command([msg, f"gaps outer all set {o['gap_outer']}"], f"{wm}: outer gaps", optional=True))
        return plan


def _in_bars(text: str, body: str) -> str:
    """Their bar can only be coloured inside of its own block. Ours goes to the end of that, where it wins."""
    out: list[str] = []
    depth, inside, other = 0, False, False
    for line in fsutil.remove_block(text, "bar").splitlines(keepends=True):
        code = "" if line.lstrip().startswith("#") else line
        if not depth and re.match(r"\s*bar(\s+[\w-]+)?\s*\{\s*$", code):
            inside, other = True, False
        other = other or inside and re.match(r"\s*swaybar_command\s", code) is not None  # Waybar, for example
        depth += code.count("{") - code.count("}")
        if inside and depth <= 0:
            if body and not other:
                start, end = fsutil.markers("bar", fsutil.HASH)
                out.append(f"    {start}\n{body}\n    {end}\n")
            inside = False
        out.append(line)
    return "".join(out)


@lru_cache(maxsize=1)
def swayfx() -> bool:
    """SwayFX installs itself as 'sway' and says so in --version."""
    return bool(runner.which("sway")) and "swayfx" in runner.run(["sway", "--version"], timeout=5, quiet=True).out


def _swayfx(ctx: Context) -> str:
    o, c = ctx.o, ctx.c
    shadow = "enable" if o["shadows"] else "disable"
    blur = "enable" if o["blur"] else "disable"
    return f"""
# SwayFX
corner_radius {o['rounding']}
shadows {shadow}
shadow_blur_radius 18
shadow_color {C.norm(c['bg_deep'])}99
shadow_inactive_color {C.norm(c['bg_deep'])}55
blur {blur}
blur_passes 2
blur_radius 5
layer_effects "waybar" {{
    blur {blur};
    shadows {shadow};
    corner_radius {o['rounding']};
}}
"""


def _default_config(wm: str) -> str:
    for p in ((Path("/etc/sway/config"),) if wm == "sway" else (Path("/etc/i3/config"), Path("/etc/xdg/i3/config"))):
        try:
            return p.read_text(encoding="utf-8")
        except OSError:
            continue
    return ""


MODULES = [Rofi, Ulauncher, Picom, Conky, Polybar, Dunst, I3Sway]
