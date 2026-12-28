"""Xfce: Xfwm4 behaviour, panel, Plank dock."""

from __future__ import annotations

from ..core import color as C
from ..core import fsutil, refresh
from ..core.actions import DconfWrite, FileWrite, Plan, Xfconf
from ..core.desktop import gv, xfce_bar_icons, xfce_bar_size, xfce_panels, xfce_plugins
from ..core.paths import APP_DATA, CONFIG, DATA
from .base import Context, Module, Option
from .drawn.icons import emblem
from .x11 import Picom


class Xfwm(Module):
    id = "xfwm"
    name = "Xfwm4 window manager"
    category = "desktop"
    icon = "lr-window-symbolic"
    description = "Compositor, shadows, transparency and title bar behaviour for Xfce."
    binaries = ["xfwm4"]
    desktops = {"xfce"}
    options = [Option("compositing", "Enable compositor", "bool", True),
               Option("shadows", "Window shadows", "bool", "@style.shadows"),
               Option("inactive_opacity", "Inactive window opacity", "int", 100, min=50, max=100),
               Option("move_opacity", "Opacity while moving", "int", 92, min=50, max=100),
               Option("frame_opacity", "Frame opacity", "int", 100, min=50, max=100),
               Option("buttons", "Title bar buttons", "choice", "keep",
                      choices=[("keep", "Keep current"), ("right", "Right (Windows/GNOME)"), ("left", "Left (macOS)")]),
               Option("align", "Title alignment", "choice", "keep",
                      choices=[("keep", "Keep current"), ("left", "Left"), ("center", "Centre"), ("right", "Right")]),
               Option("preview", "Window previews in Alt+Tab", "bool", True)]

    def plan(self, ctx: Context) -> Plan:
        o = ctx.o
        ch = "xfwm4"
        b = lambda v: [("bool", "true" if v else "false")]  # noqa: E731
        plan = Plan("Xfwm4")
        if not ("picom" in ctx.also and Context(ctx.rice, ctx.env, Picom(), ctx.settings, ctx.also).o["xfwm_off"]):
            plan.add(Xfconf(ch, "/general/use_compositing", b(o["compositing"])))
        plan.add(
            Xfconf(ch, "/general/show_frame_shadow", b(o["shadows"])),
            Xfconf(ch, "/general/show_popup_shadow", b(o["shadows"])),
            Xfconf(ch, "/general/inactive_opacity", [("int", str(o["inactive_opacity"]))]),
            Xfconf(ch, "/general/move_opacity", [("int", str(o["move_opacity"]))]),
            Xfconf(ch, "/general/frame_opacity", [("int", str(o["frame_opacity"]))]),
            Xfconf(ch, "/general/cycle_preview", b(o["preview"])))
        if o["buttons"] != "keep":
            plan.add(Xfconf(ch, "/general/button_layout", [("string", "O|HMC" if o["buttons"] == "right" else "CHM|O")]))
        if o["align"] != "keep":
            plan.add(Xfconf(ch, "/general/title_alignment", [("string", o["align"])]))
        return plan


def _panel_size(ctx: Context) -> int:
    return min(96, int(ctx.style["panel_icons"]) + 12)


def _bar_size(ctx: Context) -> int:
    return xfce_bar_size(int(ctx.style["panel_icons"]))


def _marks(old: str | None, active: str, others: str) -> str:
    """Docklike draws the line under the window in front in one colour and those under the others in a second one. Unless told otherwise, that is a blue and a green of its own."""
    for key, colour in (("indicatorColor", active), ("inactiveColor", others)):
        old = fsutil.ini_set(old, "user", key, f"rgb({','.join(map(str, C.to_rgb(colour)))})", spaced=False)
    return old or ""


class XfcePanel(Module):
    id = "xfce_panel"
    name = "Xfce panel"
    category = "bars"
    icon = "lr-bar-symbolic"
    description = "Panel background from your palette, sizes, rounded buttons, and the Whisker Menu and Docklike plugins."
    binaries = ["xfce4-panel"]
    desktops = {"xfce"}
    options = [Option("background", "Background", "choice", "palette",
                      choices=[("palette", "Palette colour"), ("theme", "Follow GTK theme")]),
               Option("opacity", "Opacity", "float", "@style.opacity", min=0.0, max=1.0, step=0.01, digits=2),
               Option("bar_size", "Top bar size", "int", _bar_size, min=16, max=96, subtitle="The panel as wide as the screen, with the menu and the clock"),
               Option("size", "Dock size", "int", _panel_size, min=16, max=96, subtitle="Your other panels. Unless you say otherwise: the icons and a little room"),
               Option("icon_size", "Dock icon size (0 = auto)", "int", "@style.panel_icons", min=0, max=64),
               Option("dark", "Prefer dark panel", "bool", True),
               Option("css", "Rounded, palette-coloured buttons", "bool", True,
                      subtitle="Adds panel and Whisker Menu rules to ~/.config/gtk-3.0/gtk.css"),
               Option("radius", "Button radius", "int", "@style.radius", min=0, max=20),
               Option("buttons", "Menu and desktop buttons of the rice", "bool", True, subtitle="Its own pictures on the menu and on Show Desktop. Off leaves yours")]
    apply_note = "The panel restarts to pick up the new look."

    def plan(self, ctx: Context) -> Plan:
        c, o = ctx.c, ctx.o
        plan = Plan("Xfce panel")
        r, g, b = C.to_rgbf(c["bg_alt"])
        for pid, bar in xfce_panels().items():
            base = f"/panels/panel-{pid}"
            if o["background"] == "palette":
                plan.add(Xfconf("xfce4-panel", f"{base}/background-style", [("uint", "1")]),
                         Xfconf("xfce4-panel", f"{base}/background-rgba",
                                [("double", f"{r:.4f}"), ("double", f"{g:.4f}"), ("double", f"{b:.4f}"),
                                 ("double", f"{o['opacity']:.2f}")]))
            else:
                plan.add(Xfconf("xfce4-panel", f"{base}/background-style", [("uint", "0")]))
            size, icons = (o["bar_size"], xfce_bar_icons(o["bar_size"])) if bar else (o["size"], o["icon_size"])
            plan.add(Xfconf("xfce4-panel", f"{base}/size", [("uint", str(size))]), Xfconf("xfce4-panel", f"{base}/icon-size", [("uint", str(icons))]))
        plan.add(Xfconf("xfce4-panel", "/panels/dark-mode", [("bool", "true" if o["dark"] else "false")]))
        plugins, buttons = xfce_plugins(), APP_DATA / "panel"
        for i in (i for i, kind in plugins.items() if kind == "docklike"):
            plan.add(FileWrite(CONFIG / f"xfce4/panel/docklike-{i}.rc", lambda old: _marks(old, c["accent"], c["accent2"]), "The lines under open programs"))
        if o["buttons"]:
            plan.add(*(FileWrite(buttons / f"{what}.svg", emblem(ctx.style.get("flavor", ""), what, ctx.p)) for what in ("menu", "show")))
            for i in (i for i, kind in plugins.items() if kind in ("whiskermenu", "applicationsmenu")):
                plan.add(Xfconf("xfce4-panel", f"/plugins/plugin-{i}/button-icon", [("string", str(buttons / "menu.svg"))]))
                old = CONFIG / f"xfce4/panel/whiskermenu-{i}.rc"
                if old.exists():  # Whisker Menu before 2.8 has its settings there
                    plan.add(FileWrite(old, lambda text: fsutil.ini_set(text, None, "button-icon", str(buttons / "menu.svg"), spaced=False)))
        if o["css"]:
            rad = o["radius"]
            css = f""".xfce4-panel button {{ border-radius: {rad}px; border: none; box-shadow: none; min-height: 0; padding: 2px 5px; margin: 1px 2px; }}
.xfce4-panel .tasklist button {{ padding: 2px 10px; }}
.xfce4-panel button:hover {{ background-color: {C.rgba(c['accent'], 0.14)}; }}
.xfce4-panel button:checked, .xfce4-panel button:active {{ background-color: {C.rgba(c['accent'], 0.24)}; box-shadow: inset 0 -2px {c['accent']}; }}
.xfce4-panel .tasklist button:checked {{ color: {c['fg']}; }}
#whiskermenu-window {{ background-color: {c['bg_alt']}; border: 1px solid {c['border']}; border-radius: {rad + 2}px; }}
#whiskermenu-window entry {{ background-color: {c['surface']}; color: {c['fg']}; border-radius: {rad}px; border: 1px solid {c['border']}; }}
#whiskermenu-window treeview:selected, #whiskermenu-window button:checked {{ background-color: {c['accent']}; color: {c['accent_fg']}; border-radius: {rad}px; }}
#whiskermenu-window button:hover {{ background-color: {C.rgba(c['accent'], 0.14)}; border-radius: {rad}px; }}"""
            if o["background"] == "palette" and o["opacity"] < 0.6:  # the wallpaper is behind the words, and it can be as light as they are
                css += f"\n.xfce4-panel label {{ text-shadow: {', '.join([f'0 0 {n}px {c['bg_alt']}' for n in (2, 3, 4, 6)] * 2)}; }}"
            plan.add(FileWrite(CONFIG / "gtk-3.0/gtk.css", lambda old: fsutil.upsert_block(old, "xfce-panel", css, fsutil.CSS)))
        if o["buttons"]:  # this one takes its picture from the icon theme and from nowhere else
            show = f"""#showdesktop-button image {{ opacity: 0; }}
#showdesktop-button {{ background-image: url("{(buttons / 'show.svg').as_uri()}"); background-size: contain; background-origin: content-box; background-repeat: no-repeat; background-position: center; }}"""
            plan.add(FileWrite(CONFIG / "gtk-3.0/gtk.css", lambda old: fsutil.upsert_block(old, "xfce-show-desktop", show, fsutil.CSS)))
        elif fsutil.has_block(fsutil.read_text(CONFIG / "gtk-3.0/gtk.css") or "", "xfce-show-desktop", fsutil.CSS):
            plan.add(FileWrite(CONFIG / "gtk-3.0/gtk.css", lambda old: fsutil.remove_block(old or "", "xfce-show-desktop", fsutil.CSS)))
        if ctx.reload:
            plan.add(refresh.command("panel"))
        return plan


def _rgba255(hex_: str, a: float = 1.0) -> str:
    r, g, b = C.to_rgb(hex_)
    return f"{r};;{g};;{b};;{int(round(a * 255))}"


class Plank(Module):
    id = "plank"
    name = "Plank dock"
    category = "bars"
    icon = "lr-dock-symbolic"
    description = "A palette-matched dock theme for Plank."
    binaries = ["plank"]
    packages = {"debian": ["plank"], "arch": ["plank"]}
    options = [Option("opacity", "Opacity", "float", "@style.opacity", min=0.2, max=1.0, step=0.01, digits=2),
               Option("radius", "Roundness", "int", "@style.radius", min=0, max=24),
               Option("indicator", "Indicator size", "int", 5, min=1, max=10),
               Option("icon_size", "Icon size", "int", "@style.dock_icons", min=16, max=128)]
    apply_note = "Plank reloads its theme automatically."

    def plan(self, ctx: Context) -> Plan:
        c, o = ctx.c, ctx.o
        theme = f"""# LinuxRicer Plank theme ({ctx.p.name})
[PlankTheme]
TopRoundness={o['radius']}
BottomRoundness={o['radius']}
LineWidth=1
OuterStrokeColor={_rgba255(c['border'], o['opacity'])}
FillStartColor={_rgba255(c['bg_alt'], o['opacity'])}
FillEndColor={_rgba255(c['bg_alt'], o['opacity'])}
InnerStrokeColor={_rgba255(c['bg_alt'], 0)}

[PlankDockTheme]
HorizPadding=6
TopPadding=6
BottomPadding=6
ItemPadding=6
IndicatorSize={o['indicator']}
IconShadowSize=1
UrgentBounceHeight=1.6666666666666667
LaunchBounceHeight=0.625
FadeOpacity=1
ClickTime=300
UrgentBounceTime=600
LaunchBounceTime=600
ActiveTime=300
SlideTime=300
FadeTime=250
HideTime=150
GlowSize=30
GlowTime=10000
GlowPulseTime=2000
UrgentHueShift=150
ItemMoveTime=450
CascadeHide=true
"""
        return Plan("Plank").add(FileWrite(DATA / "plank/themes/LinuxRicer/dock.theme", theme),
                                 DconfWrite("/net/launchpad/plank/docks/dock1/theme", gv("LinuxRicer")),
                                 DconfWrite("/net/launchpad/plank/docks/dock1/icon-size", str(o["icon_size"])))


MODULES = [Xfwm, XfcePanel, Plank]
