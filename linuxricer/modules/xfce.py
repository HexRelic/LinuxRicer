"""Xfce: Xfwm4 behaviour, panel, Plank dock."""

from __future__ import annotations

from ..core import color as C
from ..core import fsutil, runner
from ..core.actions import Command, DconfWrite, FileWrite, Plan, Xfconf
from ..core.desktop import gv
from ..core.paths import CONFIG, DATA
from .base import Context, Module, Option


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
        plan = Plan("Xfwm4").add(
            Xfconf(ch, "/general/use_compositing", b(o["compositing"])),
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


def _panel_ids() -> list[str]:
    res = runner.run(["xfconf-query", "-c", "xfce4-panel", "-p", "/panels"], quiet=True)
    if not res.ok:
        return ["1"]
    ids = [ln.strip() for ln in res.out.splitlines() if ln.strip().isdigit()]
    return ids or ["1"]


def _panel_size(ctx: Context) -> int:
    return min(96, int(ctx.style["panel_icons"]) + 12)


class XfcePanel(Module):
    id = "xfce_panel"
    name = "Xfce panel"
    category = "bars"
    icon = "lr-bar-symbolic"
    description = "Panel background from your palette, sizes, rounded buttons and Whisker Menu styling."
    binaries = ["xfce4-panel"]
    desktops = {"xfce"}
    options = [Option("background", "Background", "choice", "palette",
                      choices=[("palette", "Palette colour"), ("theme", "Follow GTK theme")]),
               Option("opacity", "Opacity", "float", "@style.opacity", min=0.0, max=1.0, step=0.01, digits=2),
               Option("size", "Panel size", "int", _panel_size, min=16, max=96, subtitle="Unless you say otherwise: the icons and a little room"),
               Option("icon_size", "Icon size (0 = auto)", "int", "@style.panel_icons", min=0, max=64),
               Option("dark", "Prefer dark panel", "bool", True),
               Option("css", "Rounded, palette-coloured buttons", "bool", True,
                      subtitle="Adds panel and Whisker Menu rules to ~/.config/gtk-3.0/gtk.css"),
               Option("radius", "Button radius", "int", "@style.radius", min=0, max=20)]
    apply_note = "The panel restarts to pick up the new look."

    def plan(self, ctx: Context) -> Plan:
        c, o = ctx.c, ctx.o
        plan = Plan("Xfce panel")
        r, g, b = C.to_rgbf(c["bg_alt"])
        for pid in _panel_ids():
            base = f"/panels/panel-{pid}"
            if o["background"] == "palette":
                plan.add(Xfconf("xfce4-panel", f"{base}/background-style", [("uint", "1")]),
                         Xfconf("xfce4-panel", f"{base}/background-rgba",
                                [("double", f"{r:.4f}"), ("double", f"{g:.4f}"), ("double", f"{b:.4f}"),
                                 ("double", f"{o['opacity']:.2f}")]))
            else:
                plan.add(Xfconf("xfce4-panel", f"{base}/background-style", [("uint", "0")]))
            plan.add(Xfconf("xfce4-panel", f"{base}/size", [("uint", str(o["size"]))]),
                     Xfconf("xfce4-panel", f"{base}/icon-size", [("uint", str(o["icon_size"]))]))
        plan.add(Xfconf("xfce4-panel", "/panels/dark-mode", [("bool", "true" if o["dark"] else "false")]))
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
            plan.add(FileWrite(CONFIG / "gtk-3.0/gtk.css", lambda old: fsutil.upsert_block(old, "xfce-panel", css, fsutil.CSS)))
        if ctx.reload:
            plan.add(Command(["xfce4-panel", "-r"], "Restart Xfce panel", optional=True))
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
