"""GNOME Shell: shell theme, Dash to Dock / Ubuntu Dock, Open Bar."""

from __future__ import annotations

from ..core import color as C
from ..core import env as E
from ..core import gnome_ext, refresh, runner
from ..core.actions import Command, FileWrite, GSet, Plan
from ..core.desktop import font_str, gv
from ..core.paths import DATA
from ..core.state import DRAWN
from .base import Context, Detection, Module, Option, by_flavor
from .drawn import LOOKS, css as drawn_css, look_option, tones
from .gtk import OPENBAR, OPENBAR_SCHEMA


USER_THEMES = "user-theme@gnome-shell-extensions.gcampax.github.com"


def ext_set(uuids: list[str], schema: str, key: str, value: str) -> list[GSet]:
    """GSettings write for an extension, whether its schema is system-compiled
    (e.g. Ubuntu Dock) or shipped inside a user-installed extension."""
    if E.has_key(schema, key):
        return [GSet(schema, key, value)]
    for uuid in uuids:
        sid, sdir, keys = gnome_ext.schema_info(uuid)
        if sid == schema and sdir and key in keys:
            return [GSet(schema, key, value, schemadir=sdir)]
    return []


def _ext_present(uuids: list[str], schema: str) -> bool:
    if schema in E.schemas():
        return True
    return any(gnome_ext.schema_info(u)[0] == schema for u in uuids)


# ---------------------------------------------------------- shell theme
def _shell_base(dark: bool) -> str:
    res = runner.run(["gresource", "list", "/usr/share/gnome-shell/gnome-shell-theme.gresource"], quiet=True)
    names = res.out.split() if res.ok else []
    prefs = (["gnome-shell-dark.css", "gnome-shell.css"] if dark else ["gnome-shell-light.css", "gnome-shell.css"])
    for p in prefs:
        full = f"/org/gnome/shell/theme/{p}"
        if full in names:
            return f"resource://{full}"
    return "resource:///org/gnome/shell/theme/gnome-shell.css"


def menus_css(c: dict[str, str], r: int, opacity: float) -> str:
    """Menus, quick settings, dash, dialogs and fields: also for the login screen (modules/login.py). Ubuntu's own sheet says
    !important in many places (the bar, a menu's row under the pointer, a dialog's first button), so those are said the same way."""
    return f""".popup-menu-content, .candidate-popup-content {{
  background-color: {c['bg_alt']}; color: {c['fg']}; border: 1px solid {c['border']}; border-radius: {r + 6}px; }}
.popup-menu-item {{ border-radius: {r}px; }}
.popup-menu-item:hover, .popup-menu-item:focus, .popup-menu-item:selected, .popup-menu-item.selected {{ background-color: {C.rgba(c['accent'], 0.16)} !important; color: {c['fg']}; }}
.popup-menu-item:active, .popup-menu-item:checked {{ background-color: {C.rgba(c['accent'], 0.26)} !important; }}
.popup-separator-menu-item .popup-separator-menu-item-separator {{ background-color: {c['border']}; }}
.quick-settings {{ background-color: {c['bg_alt']}; border: 1px solid {c['border']}; border-radius: {r + 12}px; }}
.quick-toggle {{ background-color: {c['surface']}; color: {c['fg']}; border-radius: {r + 8}px; }}
.quick-toggle:hover {{ background-color: {c['surface_hi']}; }}
.quick-toggle:checked, .quick-menu-toggle .quick-toggle:checked {{ background-color: {c['accent']}; color: {c['accent_fg']}; }}
.quick-toggle-has-menu .quick-toggle-menu-button {{ background-color: {c['surface']}; color: {c['fg']}; }}
.quick-toggle-has-menu .quick-toggle-menu-button:checked {{ background-color: {C.mix(c['accent'], c['accent_fg'], 0.12)}; color: {c['accent_fg']}; }}
.quick-toggle-menu {{ background-color: {c['surface']}; border-radius: {r + 6}px; }}
.slider {{ -barlevel-active-background-color: {c['accent']}; -barlevel-background-color: {c['surface_hi']}; color: {c['fg']}; }}
#dash .dash-background, {drawn_css.DOCK} {{ background: {C.rgba(c['bg_alt'], opacity)} !important; border-radius: {r + 8}px; }}
.dash-item-container .overview-tile:hover .overview-icon, .app-well-app:hover .overview-icon {{ background-color: {C.rgba(c['accent'], 0.16)}; border-radius: {r + 4}px; }}
.search-entry {{ background-color: {c['surface']}; color: {c['fg']}; border-radius: {r + 8}px; }}
.search-entry:focus {{ border-color: {c['accent']}; }}
.modal-dialog {{ background-color: {c['bg_alt']}; color: {c['fg']}; border: 1px solid {c['border']}; border-radius: {r + 10}px; }}
.modal-dialog-button-box .modal-dialog-button {{ border-radius: {r}px; }}
.modal-dialog-button-box .modal-dialog-button.default {{ background-color: {c['accent']}; color: {c['accent_fg']}; }}
.button.default, .button.default:hover, .button:checked {{ background-color: {c['accent']} !important; color: {c['accent_fg']}; }}
.message-list .message, .calendar, .events-button, .world-clocks-button, .weather-button {{ background-color: {c['surface']}; border-radius: {r + 6}px; }}
{drawn_css.calendar(c['fg'], c['muted'], c['surface'], C.mix(c['surface'], c['accent'], 0.22), c['accent'], c['accent_fg'])}.osd-window {{ background-color: {c['bg_alt']}; color: {c['fg']}; border-radius: {r + 10}px; }}
.switcher-list, .workspace-switcher {{ background-color: {c['bg_alt']}; border-radius: {r + 10}px; }}
.switcher-list .item-box:selected {{ background-color: {C.rgba(c['accent'], 0.24)}; border-radius: {r + 4}px; }}
.notification-banner {{ background-color: {c['bg_alt']}; border-radius: {r + 8}px; }}
StEntry {{ selection-background-color: {c['accent']}; selected-color: {c['accent_fg']}; }}
"""


class ShellTheme(Module):
    id = "gnome_shell"
    name = "GNOME Shell theme"
    category = "desktop"
    icon = "lr-gnome-symbolic"
    description = ("Builds a palette-matched shell theme on top of GNOME's own stylesheet: top bar, menus, "
                   "quick settings, dash and dialogs. Needs the User Themes extension.")
    binaries = ["gnome-shell"]
    desktops = {"gnome", "ubuntu"}
    options = [Option("radius", "Corner radius", "int", "@style.radius", min=0, max=24),
               Option("panel", "Top bar", "choice", "solid",
                      choices=[("solid", "Solid palette"), ("translucent", "Translucent"), ("keep", "Keep GNOME's")]),
               Option("opacity", "Top bar / dash opacity", "float", "@style.opacity", min=0.2, max=1.0, step=0.01, digits=2),
               Option("pasteup", "Graffiti paste-up styling", "bool", by_flavor(False, graffiti=True),
                      subtitle="Ink keylines, hard offset shadows and a lime rail under the top bar"),
               look_option("The top bar, menus, quick settings and dash as in one of the drawn rices"),
               Option("apply", "Activate with User Themes", "bool", True)]
    apply_note = "The shell theme switches immediately. If not, toggle User Themes off and on."

    def detect(self, env) -> Detection:
        d = super().detect(env)
        if d.installed and not _ext_present([USER_THEMES], "org.gnome.shell.extensions.user-theme"):
            d.detail = "User Themes extension not found"
        return d

    def plan(self, ctx: Context) -> Plan:
        c, o = ctx.c, ctx.o
        r = o["radius"]
        op = o["opacity"] if o["panel"] == "translucent" else 1.0
        panel = "" if o["panel"] == "keep" else f"""
#panel, #panel:overview {{ background-color: {C.rgba(c['bg_alt'], op)} !important; }}
#panel .system-status-icon {{ color: {c['fg']} !important; }}
#panel .panel-button {{ color: {c['fg']}; border-radius: {r}px; }}
#panel .panel-button:hover, #panel .panel-button:focus {{ background-color: {C.rgba(c['accent'], 0.16)}; }}
#panel .panel-button:active, #panel .panel-button:checked {{ background-color: {C.rgba(c['accent'], 0.28)}; }}
#panel .workspace-dot {{ background-color: {c['muted']}; }}
#panel .workspace-dot:active {{ background-color: {c['accent']}; }}"""
        css = f"""/* LinuxRicer GNOME Shell theme ({ctx.p.name}) - built on GNOME's default stylesheet */
@import url("{_shell_base(ctx.dark)}");
{panel}
{menus_css(c, r, o['opacity'])}"""
        if o["pasteup"]:
            ink, cut = c["ink"], f"{r + 4}px {max(2, r // 3)}px {r + 4}px {max(2, r // 3)}px"
            css += f"""
/* ---- paste-up (Wildstyle) ---- */
#panel {{ box-shadow: inset 0 -2px 0 {C.rgba(c['accent'], 0.6)}; }}
#panel .panel-button:hover {{ box-shadow: inset 0 -3px 0 {c['accent']}; }}
.popup-menu-content, .candidate-popup-content, .quick-settings, .modal-dialog, .osd-window, .switcher-list,
.notification-banner {{ border: 2px solid {ink}; border-radius: {cut}; box-shadow: 5px 5px 0 {ink}; }}
.quick-toggle:checked {{ border: 2px solid {ink}; }}
.popup-menu-item:hover, .popup-menu-item:focus {{ box-shadow: inset 3px 0 0 {c['accent']}; }}
#dash .dash-background {{ border: 2px solid {ink}; border-radius: {cut}; }}
.button.default, .modal-dialog-button-box .modal-dialog-button.default {{ color: {ink}; font-weight: 800; }}
"""
        if o["look"] in DRAWN:
            css += drawn_css.shell(o["look"], c, ctx.dark, ctx.fonts["title"], self._bar_floats(ctx), "openbar" in ctx.also)
        sheet = DATA / "themes/LinuxRicer/gnome-shell/gnome-shell.css"
        plan = Plan("GNOME Shell theme").add(FileWrite(sheet, css))
        if o["look"] in DRAWN:
            plan.add(*(FileWrite(sheet.with_name(name), data) for name, data in drawn_css.shell_files(o["look"], c, ctx.dark).items()))
        if o["apply"]:
            acts = ext_set([USER_THEMES], "org.gnome.shell.extensions.user-theme", "name", gv("LinuxRicer"))
            theme = gnome_ext.find(USER_THEMES)
            if acts:
                plan.add(*acts)
                if theme and not theme.enabled:  # it is there, and GNOME's own bar would stay black
                    plan.add(Command(["gnome-extensions", "enable", USER_THEMES], "Switch on the User Themes extension", rerun_on_restore=False,
                                     undo=["gnome-extensions", "disable", USER_THEMES]))
            else:
                plan.notes.append("Install and enable the 'User Themes' extension, then apply again.")
            if ctx.reload:
                plan.add(refresh.command("shell", *(a.path for a in plan.actions if isinstance(a, FileWrite))))
        return plan

    @staticmethod
    def _bar_floats(ctx: Context) -> bool:
        return "openbar" in ctx.also and Context(ctx.rice, ctx.env, OpenBar(), ctx.settings, ctx.also).o["bartype"] == "Floating"


# ------------------------------------------------------------ Dash to Dock
DOCK_UUIDS = ["dash-to-dock@micxgx.gmail.com", "ubuntu-dock@ubuntu.com"]
DOCK_SCHEMA = "org.gnome.shell.extensions.dash-to-dock"


class DashToDock(Module):
    id = "dash_to_dock"
    name = "Dash to Dock / Ubuntu Dock"
    category = "bars"
    icon = "lr-dock-symbolic"
    description = "Dock colour, transparency, icon size, position and indicators."
    desktops = {"gnome", "ubuntu"}
    packages = {"debian": ["gnome-shell-extension-dashtodock"], "arch": ["gnome-shell-extension-dash-to-dock"]}
    options = [Option("position", "Position", "choice", "BOTTOM",
                      choices=[("BOTTOM", "Bottom"), ("LEFT", "Left"), ("RIGHT", "Right"), ("TOP", "Top")]),
               Option("icon_size", "Icon size", "int", "@style.dock_icons", min=16, max=128),
               Option("opacity", "Background opacity", "float", "@style.opacity", min=0.0, max=1.0, step=0.01, digits=2),
               Option("extend", "Panel mode (extend to edges)", "bool", False),
               Option("indicator", "Running indicator", "choice", "DOTS",
                      choices=[("DOTS", "Dots"), ("DASHES", "Dashes"), ("SEGMENTED", "Segmented"), ("METRO", "Metro"),
                               ("SQUARES", "Squares"), ("DEFAULT", "Default")]),
               Option("shrink", "Compact dock", "bool", True)]

    def detect(self, env) -> Detection:
        ok = _ext_present(DOCK_UUIDS, DOCK_SCHEMA)
        return Detection(ok, ["native"] if ok else [])

    def plan(self, ctx: Context) -> Plan:
        c, o = ctx.c, ctx.o
        plan = Plan("Dash to Dock")
        for key, val in (("apply-custom-theme", "false"), ("custom-background-color", "true"),
                         ("background-color", gv(c["bg_alt"])), ("transparency-mode", gv("FIXED")),
                         ("background-opacity", f"{o['opacity']:.2f}"), ("dock-position", gv(o["position"])),
                         ("dash-max-icon-size", str(o["icon_size"])), ("extend-height", "true" if o["extend"] else "false"),
                         ("running-indicator-style", gv(o["indicator"])), ("custom-theme-shrink", "true" if o["shrink"] else "false"),
                         ("custom-theme-customize-running-dots", "true"),
                         ("custom-theme-running-dots-color", gv(c["accent"])),
                         ("custom-theme-running-dots-border-color", gv(c["accent"]))):
            plan.add(*ext_set(DOCK_UUIDS, DOCK_SCHEMA, key, val))
        if not plan.actions:
            plan.notes.append("Dash to Dock settings were not found.")
        return plan


# ----------------------------------------------------------------- Open Bar


def _rgbf_list(hex_: str) -> str:
    r, g, b = C.to_rgbf(hex_)
    return "[" + ", ".join(f"'{x:.3f}'" for x in (r, g, b)) + "]"


class OpenBar(Module):
    id = "openbar"
    name = "Open Bar"
    category = "bars"
    icon = "lr-bar-symbolic"
    description = "Syncs the Open Bar extension (top bar, menus, dash) to your palette."
    desktops = {"gnome", "ubuntu"}
    url = "https://github.com/neuromorph/openbar"
    install_note = "Install Open Bar from extensions.gnome.org or with Extension Manager."
    options = [Option("bartype", "Bar type", "choice", "Floating",
                      choices=[("Floating", "Floating"), ("Islands", "Islands"), ("Trilands", "Trilands"),
                               ("Mainland", "Mainland"), ("Default", "Default")]),
               Option("radius", "Bar radius", "int", "@style.radius", min=0, max=50),
               Option("height", "Bar height", "int", 34, min=20, max=60),
               Option("margin", "Bar margin", "float", 6.0, min=0, max=30, step=0.5, digits=1),
               Option("opacity", "Bar opacity", "float", "@style.opacity", min=0.0, max=1.0, step=0.01, digits=2),
               Option("accent", "Apply accent to the shell", "bool", True)]

    def detect(self, env) -> Detection:
        ok = gnome_ext.schema_info(OPENBAR)[0] is not None or OPENBAR_SCHEMA in E.schemas()
        return Detection(ok, ["config"] if ok else [])

    def plan(self, ctx: Context) -> Plan:
        c, o = ctx.c, ctx.o
        mode = "dark" if ctx.dark else "light"
        colors = {"fgcolor": c["fg"], "bgcolor": c["bg_alt"], "bgcolor2": c["accent2"], "iscolor": c["surface"],
                  "bcolor": c["border"], "hcolor": c["accent"], "mfgcolor": c["fg"], "mbgcolor": c["bg_alt"],
                  "smbgcolor": c["surface"], "mbcolor": c["border"], "mhcolor": c["accent"], "mscolor": c["accent"],
                  "accent-color": c["accent"], "dbgcolor": c["bg_alt"], "boxcolor": c["surface"],
                  "bgcolor-wmax": c["bg_alt"], "shcolor": "#000000"}
        look = ctx.style.get("flavor")
        if look in DRAWN:  # its colours; the outline comes from the shell theme
            t, s = tones(look, c, ctx.dark), LOOKS[look].shape
            colors |= {"bgcolor": t[s["bar"]], "bgcolor-wmax": t[s["bar"]], "bcolor": t[s["line"]], "hcolor": t[s["hot"]],
                       "fgcolor": drawn_css.bar_words(look, c, ctx.dark)}
        # a pressed button keeps the words of the bar or menu, so its colour has to go with those
        for spot, words in (("hcolor", "fgcolor"), ("mhcolor", "mfgcolor")):
            colors[spot] = C.ensure_contrast(colors[spot], colors[words], 4.5)
        plan = Plan("Open Bar")
        sets: list[tuple[str, str]] = []
        for k, v in colors.items():
            lit = _rgbf_list(v)
            sets += [(k, lit), (f"{mode}-{k}", lit)]
        sets += [("bartype", gv(o["bartype"])), ("bradius", f"{float(o['radius']):.1f}"),
                 ("height", f"{float(o['height']):.1f}"), ("margin", f"{float(o['margin']):.1f}"),
                 ("bgalpha", f"{o['opacity']:.2f}"), ("mbgalpha", "0.97"), ("isalpha", f"{o['opacity']:.2f}"),
                 ("accent-override", "true"), ("apply-accent-shell", "true" if o["accent"] else "false"),
                 ("warning-color", _rgbf_list(c["yellow"])), ("destruct-color", _rgbf_list(c["red"])),
                 ("success-color", _rgbf_list(c["green"])),
                 ("font", gv(font_str(ctx.fonts["ui"], ctx.fonts["ui_size"], "Semi-Bold")))]
        shell = "gnome_shell" in ctx.also
        # GNOME's overview is dark, and there Open Bar writes in white. A drawn look has an overview of its own, light by day
        sets.append(("set-overview", "true" if shell and look in DRAWN else "false"))
        if shell:
            sets.append(("dashdock-style", gv("Default")))  # the dock is the shell theme's too
        if {"gtk_colors", "gtk_theme"} & ctx.also:
            sets.append(("apply-gtk", "false"))  # see gtk.openbar_leaves_gtk
        sets += self._menus(ctx)
        for k, v in sets:
            plan.add(*ext_set([OPENBAR], OPENBAR_SCHEMA, k, v))
        if not plan.actions:
            plan.notes.append("Open Bar's settings schema was not found.")
        elif ctx.reload:
            plan.add(refresh.command("openbar"))
        return plan

    @staticmethod
    def _menus(ctx: Context) -> list[tuple[str, str]]:
        """Open Bar's own menus lie over those of the shell theme. With both targets ticked, the bar is Open Bar's and
        the menus, quick settings and notifications are the theme's."""
        theirs = "false" if "gnome_shell" in ctx.also else "true"
        return [("menustyle", theirs), ("apply-menu-shell", theirs), ("apply-menu-notif", theirs)]


MODULES = [ShellTheme, DashToDock, OpenBar]
