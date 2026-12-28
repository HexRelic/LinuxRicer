"""Wayland compositors and tools: Hyprland, Hyprlock, Waybar, Wofi, Fuzzel, Mako."""

from __future__ import annotations

import json
import re
from pathlib import Path

from ..core import color as C
from ..core import fsutil, runner
from ..core.actions import Command, FileWrite, Plan
from ..core.desktop import font_name, font_str, hypr_default, hypr_main, program_version
from ..core.paths import CONFIG
from ..core.state import DRAWN
from .base import Context, Module, Option, signal
from .drawn import CHOICES, by_look, by_trait, css as drawn_css, look_option, screens as drawn_screens


def _hx(h: str, a: float = 1.0) -> str:
    return C.bare(h) + f"{int(round(a * 255)):02x}"


def hypr_lua(conf: str) -> str:
    """Our own hyprland settings, written in the old way, in Lua. It knows what Hyprland.plan() uses, and no more."""
    def value(v: str) -> str:
        colours = re.findall(r"rgba?\(\w+\)", v)
        if len(colours) > 1:
            return f"{{ colors = {{ {', '.join(map(json.dumps, colours))} }}, angle = {v.rsplit(' ', 1)[1].removesuffix('deg')} }}"
        return v if v in ("true", "false") or re.fullmatch(r"-?[\d.]+", v) else json.dumps(v)
    tree: dict = {}
    more, at = [], [tree]
    for line in (ln.strip() for ln in conf.splitlines()):
        key, _eq, val = (x.strip() for x in line.partition("="))
        if line.startswith("#"):
            more.append("--" + line[1:])
        elif line.endswith("{"):
            at.append(at[-1].setdefault(line[:-1].strip(), {}))
        elif line == "}":
            at.pop()
        elif key == "bezier":
            name, *p = (x.strip() for x in val.split(","))
            more.append(f'hl.curve("{name}", {{ type = "bezier", points = {{ {{{p[0]}, {p[1]}}}, {{{p[2]}, {p[3]}}} }} }})')
        elif key == "animation":
            leaf, on, *p = (x.strip() for x in val.split(","))
            more.append(f'hl.animation({{ leaf = "{leaf}", enabled = {"true" if on == "1" else "false"}'
                        + "".join(f", {k} = {value(v)}" for k, v in zip(("speed", "bezier", "style"), p)) + " })")
        elif key == "env":
            more.append(f"hl.env({', '.join(json.dumps(x.strip()) for x in val.split(','))})")
        elif key and not key.startswith("$"):
            *outer, last = key.split(".")
            spot = at[-1]
            for o in outer:
                spot = spot.setdefault(o, {})
            spot[last] = value(val)

    def table(d: dict, pad: str) -> str:
        return "{\n" + "".join(f"{pad}    {k} = {table(v, pad + '    ') if isinstance(v, dict) else v},\n" for k, v in d.items()) + pad + "}"
    return "\n".join([more[0], f"hl.config({table(tree, '')})", *more[1:]]) + "\n"


class Hyprland(Module):
    id = "hyprland"
    name = "Hyprland"
    category = "desktop"
    icon = "lr-tiles-symbolic"
    description = "Gradient borders, rounding, gaps, blur, shadows and animations via a sourced file."
    binaries = ["Hyprland", "hyprctl"]
    packages = {"arch": ["hyprland"], "debian": ["hyprland"]}
    options = [Option("rounding", "Rounding", "int", "@style.radius", min=0, max=30, group="Windows"),
               Option("gaps_in", "Inner gaps", "int", "@style.gap", min=0, max=40, group="Windows"),
               Option("gaps_out", "Outer gaps", "int", 12, min=0, max=60, group="Windows"),
               Option("border", "Border size", "int", "@style.border", min=0, max=8, group="Windows"),
               Option("gradient", "Gradient border", "bool", True, group="Windows"),
               Option("inactive_opacity", "Inactive opacity", "float", 0.94, min=0.5, max=1.0, step=0.01, digits=2,
                      group="Windows"),
               Option("blur", "Blur", "bool", "@style.blur", group="Effects"),
               Option("blur_size", "Blur size", "int", 6, min=1, max=20, group="Effects"),
               Option("shadows", "Shadows", "bool", "@style.shadows", group="Effects"),
               Option("animations", "Animations", "choice",
                      by_trait("motion", "smooth", hud="glitch", soft="bouncy", retro="retro", graffiti="elastic"),
                      choices=[("smooth", "Smooth"), ("snappy", "Snappy"), ("bouncy", "Bouncy"), ("elastic", "Elastic"),
                               ("fluid", "Fluid (slow and soft)"), ("glitch", "HUD (sharp slides)"),
                               ("retro", "Retro (instant cuts)"), ("fade", "Fade only"), ("off", "Off")],
                      group="Effects"),
               Option("cursor_env", "Export cursor theme", "bool", True, group="Session")]
    apply_note = "Hyprland reloads automatically."

    def plan(self, ctx: Context) -> Plan:
        c, o = ctx.c, ctx.o
        active = f"rgba({_hx(c['accent'])}) rgba({_hx(c['accent2'])}) 45deg" if o["gradient"] else f"rgba({_hx(c['accent'])})"
        anim = {
            "smooth": "    bezier = lrEase, 0.05, 0.9, 0.1, 1.0\n    animation = windows, 1, 6, lrEase, popin 85%\n"
                      "    animation = border, 1, 10, default\n    animation = borderangle, 1, 60, default, loop\n"
                      "    animation = fade, 1, 6, default\n    animation = workspaces, 1, 5, lrEase, slidefade 15%",
            "snappy": "    bezier = lrQuick, 0.2, 1.0, 0.3, 1.0\n    animation = windows, 1, 3, lrQuick, popin 90%\n"
                      "    animation = fade, 1, 3, default\n    animation = workspaces, 1, 3, lrQuick, slide",
            "bouncy": "    bezier = lrBounce, 0.34, 1.56, 0.64, 1.0\n    animation = windows, 1, 6, lrBounce, popin 70%\n"
                      "    animation = fade, 1, 5, default\n    animation = workspaces, 1, 6, lrBounce, slide",
            "elastic": "    bezier = lrOver, 0.05, 0.9, 0.1, 1.08\n    bezier = lrBack, 0.68, -0.55, 0.27, 1.55\n"
                       "    animation = windows, 1, 7, lrOver, popin 60%\n    animation = windowsOut, 1, 5, lrBack, popin 80%\n"
                       "    animation = layers, 1, 6, lrOver, slide\n    animation = border, 1, 8, default\n"
                       "    animation = fade, 1, 5, default\n    animation = workspaces, 1, 7, lrOver, slidevert",
            "fluid": "    bezier = lrFluid, 0.25, 0.1, 0.25, 1.0\n    animation = windows, 1, 9, lrFluid, slide\n"
                     "    animation = layers, 1, 9, lrFluid, fade\n    animation = fade, 1, 9, lrFluid\n"
                     "    animation = border, 1, 14, lrFluid\n    animation = borderangle, 1, 90, lrFluid, loop\n"
                     "    animation = workspaces, 1, 9, lrFluid, slidefade 30%",
            "glitch": "    bezier = lrSharp, 0.9, 0, 0.1, 1\n    animation = windows, 1, 2, lrSharp, slide\n"
                      "    animation = windowsOut, 1, 2, lrSharp, popin 95%\n    animation = layers, 1, 2, lrSharp, slide\n"
                      "    animation = border, 1, 2, default\n    animation = borderangle, 1, 30, lrSharp, loop\n"
                      "    animation = fade, 1, 2, default\n    animation = workspaces, 1, 2, lrSharp, slidevert",
            "retro": "    animation = windows, 1, 1, default, popin 100%\n    animation = fade, 0\n"
                     "    animation = border, 0\n    animation = workspaces, 1, 1, default, slide",
            "fade": "    animation = windows, 1, 4, default, popin 100%\n    animation = layers, 1, 4, default, fade\n"
                    "    animation = fade, 1, 4, default\n    animation = workspaces, 1, 4, default, fade",
        }
        conf = [f"# LinuxRicer Hyprland look ({ctx.p.name}). Read by your Hyprland configuration.",
                f"$lr_accent = rgb({C.bare(c['accent'])})", f"$lr_bg = rgb({C.bare(c['bg'])})", "",
                "general {", f"    gaps_in = {o['gaps_in']}", f"    gaps_out = {o['gaps_out']}",
                f"    border_size = {o['border']}", f"    col.active_border = {active}",
                f"    col.inactive_border = rgba({_hx(c['border'], 0.8)})", "}", "",
                "decoration {", f"    rounding = {o['rounding']}", "    active_opacity = 1.0",
                f"    inactive_opacity = {o['inactive_opacity']:.2f}",
                "    blur {", f"        enabled = {'true' if o['blur'] else 'false'}", f"        size = {o['blur_size']}",
                "        passes = 3", "        new_optimizations = true", "    }",
                "    shadow {", f"        enabled = {'true' if o['shadows'] else 'false'}", "        range = 18",
                "        render_power = 3", f"        color = rgba({_hx('#000000', 0.45)})", "    }", "}", "",
                "animations {", f"    enabled = {'false' if o['animations'] == 'off' else 'true'}"]
        if o["animations"] != "off":
            conf.append(anim[o["animations"]])
        conf += ["}", "", "group {", f"    col.border_active = {active}",
                 f"    col.border_inactive = rgba({_hx(c['border'], 0.8)})", "    groupbar {",
                 f"        col.active = rgba({_hx(c['accent'], 0.9)})", f"        col.inactive = rgba({_hx(c['surface'], 0.9)})",
                 f"        text_color = rgb({C.bare(c['fg'])})", "    }", "}", "",
                 "misc {", f"    background_color = rgb({C.bare(c['bg'])})", "    disable_hyprland_logo = true", "}"]
        d = ctx.rice.desktop
        if o["cursor_env"] and d.get("cursor_theme"):
            conf += ["", f"env = XCURSOR_THEME,{d['cursor_theme']}", f"env = XCURSOR_SIZE,{d.get('cursor_size', 24)}",
                     f"env = HYPRCURSOR_THEME,{d['cursor_theme']}", f"env = HYPRCURSOR_SIZE,{d.get('cursor_size', 24)}"]
        plan, text = Plan("Hyprland"), "\n".join(conf) + "\n"
        main, lua = hypr_main()
        start = hypr_default(main)
        if lua:
            plan.add(FileWrite(main.with_name("linuxricer.lua"), hypr_lua(text)))
        else:
            plan.add(FileWrite(main.with_name("linuxricer.conf"), text))
            if program_version("Hyprland") >= (0, 57):
                plan.notes.append("This Hyprland no longer reads hyprland.conf, only hyprland.lua. Start Hyprland once, so that it makes that file, then apply again.")
        if main.exists() or start:
            plan.add(FileWrite(main, lambda old: fsutil.upsert_block(
                old if old and old.strip() else start, "theme", 'require("linuxricer")' if lua else "source = ~/.config/hypr/linuxricer.conf",
                fsutil.DASH if lua else fsutil.HASH, last=lua)))
        else:
            plan.notes.append("Hyprland has no configuration yet. Start it once, then apply again.")
        if ctx.reload:
            plan.add(Command(["hyprctl", "reload"], "Reload Hyprland", optional=True))
        return plan


class Hyprlock(Module):
    id = "hyprlock"
    name = "Hyprlock"
    category = "desktop"
    icon = "lr-lock-symbolic"
    description = "Lock screen with your wallpaper, clock and a palette-styled password field."
    binaries = ["hyprlock"]
    packages = {"arch": ["hyprlock"]}

    options = [Option("layout", "Layout", "choice",
                      by_look("centered", hud="hud", graffiti="sticker", retro="sidebar", soft="centered"),
                      choices=[("centered", "Centred clock"), ("sidebar", "Sidebar clock"), ("hud", "HUD"),
                               ("sticker", "Graffiti sticker"), ("minimal", "Minimal"), *CHOICES]),
               Option("blur", "Blur the wallpaper", "bool", "@style.blur")]

    def plan(self, ctx: Context) -> Plan:
        conf = _hyprlock(ctx)
        main = CONFIG / "hypr/hyprlock.conf"
        plan = Plan("Hyprlock").add(FileWrite(CONFIG / "hypr/linuxricer-hyprlock.conf", conf))
        plan.add(FileWrite(main, lambda old: fsutil.upsert_block(old, "theme", "source = ~/.config/hypr/linuxricer-hyprlock.conf")))
        plan.notes.append("If your hyprlock.conf already defines its own widgets, both sets will be shown. Remove yours to use the LinuxRicer layout.")
        return plan


def _hyprlock(ctx: Context) -> str:
    c, f, o = ctx.c, ctx.fonts, ctx.o
    wp = ctx.rice.wallpaper if ctx.rice.wallpaper and Path(ctx.rice.wallpaper).is_file() else "screenshot"
    r = int(ctx.style.get("radius", 10))
    lay = o["layout"]
    rgb = lambda k: f"rgb({C.bare(c[k])})"  # noqa: E731
    mono, ui = f["mono"], f["ui"]
    title = f.get("title", ui)
    blur = "    blur_passes = 3\n    blur_size = 7\n" if o["blur"] else "    blur_passes = 0\n"
    bg = f"background {{\n    monitor =\n    path = {wp}\n{blur}    brightness = 0.8\n    color = rgba({_hx(c['bg'])})\n}}\n"

    def field(x, y, w, h, halign="center", valign="center", rounding=None, outer=None, inner=None, thick=2, font=ui):
        return (f"input-field {{\n    monitor =\n    size = {w}, {h}\n    outline_thickness = {thick}\n    dots_size = 0.22\n"
                f"    outer_color = {outer or f'rgba({_hx(c["accent"])}) rgba({_hx(c["accent2"])}) 45deg'}\n"
                f"    inner_color = {inner or f'rgba({_hx(c["surface"], 0.9)})'}\n    font_color = {rgb('fg')}\n"
                f"    font_family = {font_name(font)}\n    check_color = {rgb('green')}\n    fail_color = {rgb('red')}\n"
                f"    rounding = {r + 4 if rounding is None else rounding}\n    fade_on_empty = false\n"
                f"    placeholder_text = <span foreground=\"##{C.bare(c['muted'])}\">Password…</span>\n"
                f"    position = {x}, {y}\n    halign = {halign}\n    valign = {valign}\n}}\n")

    def label(text, size, color, x, y, halign="center", valign="center", font=ui, extra=""):
        return (f"label {{\n    monitor =\n    text = {text}\n    color = {color}\n    font_size = {size}\n"
                f"    font_family = {font_name(font)}\n    position = {x}, {y}\n    halign = {halign}\n    valign = {valign}\n{extra}}}\n")

    def shape(w, h, x, y, color, border, rounding, halign="center", valign="center", thick=2):
        return (f"shape {{\n    monitor =\n    size = {w}, {h}\n    color = {color}\n    rounding = {rounding}\n"
                f"    border_size = {thick}\n    border_color = {border}\n    position = {x}, {y}\n"
                f"    halign = {halign}\n    valign = {valign}\n}}\n")
    date = 'cmd[update:60000] date +"%A, %d %B"'
    parts = [f"# LinuxRicer hyprlock ({ctx.p.name}) - layout {lay}\n", bg]
    if lay in DRAWN:
        parts += drawn_screens.hyprlock(lay, c, ctx.dark, f, label, shape, field)
    elif lay == "sidebar":
        parts += [shape(520, 4000, 0, 0, f"rgba({_hx(c['bg'], 0.82)})", f"rgba({_hx(c['accent'], 0.0)})", 0, "left", "center", 0),
                  label("$TIME", 96, rgb("fg"), 70, 120, "left", "center", title),
                  label(date, 20, rgb("accent"), 74, 20, "left", "center"),
                  label("$USER", 14, rgb("muted"), 76, -30, "left", "center"),
                  field(70, -120, 380, 54, "left", "center")]
    elif lay == "hud":
        sq = min(r, 2)
        parts += [label('cmd[update:1000] echo "// LOCKED   $(date +%H:%M:%S)"', 30, rgb("accent"), 0, 140, font=mono),
                  label(f'cmd[update:60000] echo "USER $USER  //  HOST $(uname -n)"', 12, rgb("muted"), 0, 90, font=mono),
                  shape(460, 2, 0, 60, rgb("accent2"), rgb("accent2"), 0, thick=0),
                  field(0, -40, 420, 52, rounding=sq, outer=rgb("accent2"), inner=f"rgba({_hx(c['bg_deep'], 0.92)})", font=mono),
                  label(f'AUTH REQUIRED', 11, rgb("red"), 0, -100, font=mono)]
    elif lay == "sticker":
        ink = rgb("ink")
        parts += [label("$TIME", 120, ink, 12, 154, font=title),  # the ink slap shadow, drawn first
                  label("$TIME", 120, rgb("accent"), 4, 162, font=title),
                  label(date, 20, rgb("fg"), 0, 50),
                  field(0, -80, 340, 60, rounding=r, outer=ink, inner=rgb("surface"), thick=3)]
    elif lay == "minimal":
        parts += [label("$TIME", 64, rgb("fg"), 0, 60), field(0, -40, 260, 44, rounding=r, outer=f"rgba({_hx(c['border'])})")]
    else:
        parts += [label("$TIME", 84, rgb("fg"), 0, 120, font=title), label(date, 18, rgb("muted"), 0, 40),
                  field(0, -90, 300, 54)]
    return "\n".join(parts)


# ------------------------------------------------------------------ Waybar
def _waybar_colors(c: dict[str, str]) -> str:
    keys = ("bg", "bg_alt", "surface", "border", "fg", "muted", "accent", "accent2", "accent_fg", "red", "green",
            "yellow", "blue", "magenta", "cyan", "orange", "ink", "line_hot")
    return "".join(f"@define-color lr_{k} {c[k]};\n" for k in keys)


def _waybar_style(ctx: Context) -> str:
    o, f = ctx.o, ctx.fonts
    r = o["radius"]
    op = o["opacity"]
    ground, ink = drawn_css.waybar_ground(o["style"], ctx.c, ctx.dark) if o["style"] in DRAWN else (ctx.c["bg_alt" if o["style"] == "solid" else "bg"], ctx.c["fg"])

    def on(role: str) -> str:
        """This colour as words on the bar. The bars of the drawn looks can have any colour: red words on a red one, for example."""
        good = C.ensure_contrast(ctx.c[role], ground)
        return f"@lr_{role}" if good == ctx.c[role] else good
    clock = "@lr_accent" if C.contrast(ctx.c["accent"], ground) >= 4.5 else ink if ink != ctx.c["fg"] else "@lr_fg"
    base = f"""/* LinuxRicer waybar style ({ctx.p.name}) - {o['style']} */
@import "linuxricer-colors.css";

* {{
    font-family: "{f['ui']}", "Symbols Nerd Font", "JetBrainsMono Nerd Font", "Font Awesome 6 Free",
                 "Font Awesome 6 Brands", "FontAwesome", sans-serif;
    font-size: {o['font_size']}px;
    min-height: 0;
    border: none;
    border-radius: 0;
}}
tooltip {{ background: @lr_bg_alt; border: 1px solid @lr_border; border-radius: {r}px; }}
tooltip label {{ color: @lr_fg; }}
#workspaces button {{ color: {on('muted')}; padding: 0 9px; margin: 3px 2px; border-radius: {max(0, r - 2)}px; background: transparent; }}
#workspaces button:hover {{ background: alpha(@lr_accent, 0.15); color: @lr_fg; box-shadow: none; }}
#workspaces button.active, #workspaces button.focused {{ color: @lr_accent_fg; background: @lr_accent; }}
#workspaces button.urgent {{ color: @lr_bg; background: @lr_red; }}
#clock, #battery, #cpu, #memory, #temperature, #backlight, #network, #pulseaudio, #wireplumber, #bluetooth,
#tray, #idle_inhibitor, #custom-power, #mpris, #language, #window, #disk {{ padding: 0 11px; color: {ink if ink != ctx.c['fg'] else '@lr_fg'}; }}
#clock {{ color: {clock}; font-weight: bold; }}
#battery.charging {{ color: {on('green')}; }}
#battery.warning:not(.charging) {{ color: {on('yellow')}; }}
#battery.critical:not(.charging) {{ color: {on('red')}; }}
#network.disconnected, #pulseaudio.muted, #wireplumber.muted {{ color: {on('muted')}; }}
#custom-power {{ color: {on('red')}; }}
"""
    if o["style"] in DRAWN:
        return base + drawn_css.waybar(o["style"], ctx.c, ctx.dark, f["title"], o["font_size"], f["ui"])
    if o["style"] == "graffiti":
        return base + f"""
window#waybar {{ background: transparent; color: @lr_fg; }}
.modules-left, .modules-center, .modules-right {{
    background: @lr_bg; border: 2px solid @lr_ink; border-radius: {r + 4}px {max(2, r // 3)}px {r + 4}px {max(2, r // 3)}px;
    box-shadow: 0 0 0 1px @lr_line_hot, 4px 4px 0 @lr_ink; padding: 2px 8px; margin: 6px 10px 8px 10px;
}}
#workspaces button {{ border-radius: 5px 10px 5px 10px; }}
#workspaces button.active, #workspaces button.focused {{ color: @lr_ink; background: @lr_accent;
    box-shadow: inset 0 -3px @lr_accent2; }}
#clock {{ font-family: "Anton", "Bebas Neue", "Oswald", "Impact", sans-serif; font-size: {o['font_size'] + 3}px;
    letter-spacing: 0.06em; }}
"""
    if o["style"] == "pills":
        return base + f"""
window#waybar {{ background: transparent; color: @lr_fg; }}
.modules-left, .modules-center, .modules-right {{
    background: alpha(@lr_bg, {op:.2f}); border: 1px solid alpha(@lr_border, 0.8);
    border-radius: {r + 4}px; padding: 2px 6px; margin: 6px 8px 0 8px;
}}
"""
    if o["style"] == "minimal":
        return base + f"""
window#waybar {{ background: alpha(@lr_bg, {op:.2f}); color: @lr_fg; }}
#workspaces button.active, #workspaces button.focused {{ color: @lr_accent; background: transparent; box-shadow: inset 0 -2px @lr_accent; }}
"""
    return base + f"""
window#waybar {{ background: alpha(@lr_bg_alt, {op:.2f}); color: @lr_fg; border-bottom: 1px solid @lr_border; }}
"""


class Waybar(Module):
    id = "waybar"
    rice_default = False
    name = "Waybar"
    category = "bars"
    icon = "lr-bar-symbolic"
    description = "The bar for Hyprland/Sway: floating pills, solid or minimal styles."
    binaries = ["waybar"]
    packages = {"debian": ["waybar"], "arch": ["waybar"], "fedora": ["waybar"]}
    options = [Option("mode", "Mode", "choice", "replace",
                      choices=[("replace", "Full style (backs up style.css)"), ("colors", "Colours only (@lr_* names)")]),
               Option("style", "Style", "choice", by_look("pills", retro="solid", graffiti="graffiti"),
                      choices=[("pills", "Floating pills"), ("graffiti", "Paste-up stickers (Wildstyle)"),
                               ("solid", "Solid bar"), ("minimal", "Minimal"), *CHOICES]),
               Option("font_size", "Font size (px)", "int", 13, min=9, max=22),
               Option("radius", "Corner radius", "int", "@style.radius", min=0, max=24),
               Option("opacity", "Opacity", "float", "@style.opacity", min=0.3, max=1.0, step=0.01, digits=2)]
    apply_note = "Waybar reloads its style automatically."

    def plan(self, ctx: Context) -> Plan:
        d = CONFIG / "waybar"
        plan = Plan("Waybar").add(FileWrite(d / "linuxricer-colors.css", f"/* LinuxRicer ({ctx.p.name}) */\n" + _waybar_colors(ctx.c)))
        if ctx.o["mode"] == "replace":
            plan.add(FileWrite(d / "style.css", _waybar_style(ctx)))
        else:
            plan.add(FileWrite(d / "style.css", lambda old: fsutil.upsert_block(
                old, "colors", '@import "linuxricer-colors.css";', fsutil.CSS, position="start")))
        if ctx.reload:
            plan.add(signal("waybar", "SIGUSR2", "Reload Waybar"))
        if not icon_font_installed():
            plan.notes.append("No font with icon glyphs is installed, so Waybar's icons show as '?'. LinuxRicer "
                              "installs JetBrains Mono Nerd Font with the app; otherwise install Symbols Nerd Font "
                              "(sudo pacman -S ttf-nerd-fonts-symbols / sudo apt install fonts-symbols-nerd-font).")
        return plan


def icon_font_installed() -> bool:
    """Is any font with Nerd Font / Font Awesome glyphs installed? (U+F303 is a Nerd Font glyph, U+F011 Font
    Awesome's power icon, which Nerd Fonts also carry.)"""
    if not runner.which("fc-list"):
        return True  # cannot tell; say nothing
    return bool(runner.run(["fc-list", ":charset=f011", "family"], timeout=10, quiet=True).out.strip())


class Wofi(Module):
    id = "wofi"
    rice_default = False
    name = "Wofi"
    category = "bars"
    icon = "lr-launcher-symbolic"
    description = "Wayland launcher styling (style.css is backed up)."
    binaries = ["wofi"]
    packages = {"debian": ["wofi"], "arch": ["wofi"]}
    options = [Option("radius", "Corner radius", "int", "@style.radius", min=0, max=24), look_option("The window, the search field and the chosen app as in one of the drawn rices")]

    def plan(self, ctx: Context) -> Plan:
        c, r, f = ctx.c, ctx.o["radius"], ctx.fonts
        css = f"""/* LinuxRicer wofi ({ctx.p.name}) */
window {{ margin: 0; background-color: transparent; font-family: "{f['ui']}"; font-size: 14px; }}
#outer-box {{ margin: 0; padding: 4px 8px; border: {ctx.style.get('border', 2)}px solid {c['border']}; border-radius: {r + 4}px;
         background-color: {C.rgba(c['bg'], ctx.style.get('opacity', 0.95))}; }}
#input {{ margin: 10px; padding: 10px 14px; border: none; border-radius: {r}px; background-color: {c['surface']}; color: {c['fg']}; }}
#inner-box {{ margin: 4px 8px; background: transparent; }}
#scroll {{ margin-bottom: 8px; }}
#entry {{ padding: 8px 10px; border-radius: {r}px; }}
#entry:selected {{ background-color: {c['sel_tint']}; box-shadow: inset 3px 0 {c['accent']}; }}
#text {{ color: {c['fg']}; margin-left: 8px; }}
/* a program with more than one action lies in a box that can open, and stood further to the right */
#entry expander, #entry expander title, #entry expander arrow {{ min-width: 0; min-height: 0; margin: 0; padding: 0; border: none; -gtk-icon-source: none; }}
#text:selected {{ color: {C.ensure_contrast(c['accent'], c['sel_tint'], 4.5)}; }}
"""
        if ctx.o["look"] in DRAWN:
            css += drawn_css.wofi(ctx.o["look"], c, ctx.dark)
        size = ctx.style.get("launcher_icons", 32)

        def config(old: str | None) -> str:
            t = fsutil.replace_assignment(old or "", r"^\s*image_size\s*=.*$", f"image_size={size}")
            return t if re.search(r"^\s*allow_images\s*=", t, re.M) else fsutil.replace_assignment(t, r"^\s*allow_images\s*=.*$", "allow_images=true")  # it shows no icons by itself
        return Plan("Wofi").add(FileWrite(CONFIG / "wofi/style.css", css), FileWrite(CONFIG / "wofi/config", config))


class Fuzzel(Module):
    id = "fuzzel"
    name = "Fuzzel"
    category = "bars"
    icon = "lr-launcher-symbolic"
    description = "Wayland launcher colours, font and rounded border."
    binaries = ["fuzzel"]
    packages = {"debian": ["fuzzel"], "arch": ["fuzzel"]}
    options = [Option("radius", "Corner radius", "int", "@style.radius", min=0, max=24)]

    def plan(self, ctx: Context) -> Plan:
        c, f = ctx.c, ctx.fonts
        op, look = ctx.style.get("opacity", 0.95), ctx.style.get("flavor")
        box = drawn_screens.popup(look, c, ctx.dark, ctx.o["radius"]) if look in DRAWN else {
            "bg": c["bg"], "line": c["accent"], "wide": ctx.style.get("border", 2), "hot": c["sel_tint"], "on_hot": c["fg"]}
        match = c["accent"] if C.contrast(c["accent"], box["hot"]) >= 3 else box["on_hot"]

        def edit(old):
            t = old or ""
            t = fsutil.ini_set(t, "main", "font", f"{f['ui']}:size={f['ui_size'] + 1}", spaced=False)
            for k, v in (("background", _hx(box["bg"], op)), ("text", _hx(c["fg"])), ("prompt", _hx(c["accent"])),
                         ("placeholder", _hx(c["muted"])), ("input", _hx(c["fg"])), ("match", _hx(c["accent"])),
                         ("selection", _hx(box["hot"])), ("selection-text", _hx(box["on_hot"])),
                         ("selection-match", _hx(match)), ("border", _hx(box["line"]))):
                t = fsutil.ini_set(t, "colors", k, v, spaced=False)
            t = fsutil.ini_set(t, "border", "width", str(box["wide"]), spaced=False)
            t = fsutil.ini_set(t, "main", "icon-theme", ctx.rice.desktop.get("icon_theme") or "hicolor", spaced=False) \
                if ctx.rice.desktop.get("icon_theme") else t
            return fsutil.ini_set(t, "border", "radius", str(ctx.o["radius"]), spaced=False)
        return Plan("Fuzzel").add(FileWrite(CONFIG / "fuzzel/fuzzel.ini", edit))


class Mako(Module):
    id = "mako"
    name = "Mako notifications"
    category = "bars"
    icon = "lr-bell-symbolic"
    description = "Wayland notification popups."
    binaries = ["mako"]
    packages = {"debian": ["mako-notifier"], "arch": ["mako"]}
    options = [Option("radius", "Corner radius", "int", "@style.radius", min=0, max=24)]

    def plan(self, ctx: Context) -> Plan:
        c, f, look = ctx.c, ctx.fonts, ctx.style.get("flavor")
        box = drawn_screens.popup(look, c, ctx.dark, ctx.o["radius"]) if look in DRAWN else {
            "bg": c["bg_alt"], "line": c["accent"], "wide": ctx.style.get("border", 2)}
        glob = (f"font={font_str(f['ui'], f['ui_size'])}\nbackground-color=#{_hx(box['bg'], ctx.style.get('opacity', 0.95))}\n"
                f"text-color={c['fg']}\nborder-color={box['line']}\nborder-size={box['wide']}\n"
                f"border-radius={ctx.o['radius']}\npadding=12\nmargin=12\nwidth=360\nprogress-color=over {c['surface']}")
        crit = f"[urgency=critical]\nborder-color={c['red']}"

        def edit(old):
            t = fsutil.upsert_block(old, "theme", glob, position="start")
            return fsutil.upsert_block(t, "theme-critical", crit)
        return Plan("Mako").add(FileWrite(CONFIG / "mako/config", edit),
                                Command(["makoctl", "reload"], "Reload mako", optional=True))


MODULES = [Hyprland, Hyprlock, Waybar, Wofi, Fuzzel, Mako]
