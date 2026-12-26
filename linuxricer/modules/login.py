"""The login screen: GDM, LightDM, SDDM, Plasma Login Manager and ReGreet.

A mistake here can lock you out, so nothing that came with a package is replaced, and each program is
themed the way it can fall back from by itself:

* GDM gets settings and a Shell extension that is nothing but a stylesheet. GNOME skips an extension it
  can't load, or that wasn't made for its version, and shows its own login screen. The settings are compiled
  once as a test before anything is installed: GDM does not start with settings it can't read.
* SDDM shows its built-in screen when a theme has an error.
* The others get a picture, colours and a style sheet; GTK ignores rules it doesn't understand.

The greeter runs as another user, so it can only use what everybody can read: the wallpaper is copied to
/usr/share, and a font, icon or pointer theme is used only if it is installed for the whole system.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path

from ..core import color as C
from ..core import desktop as D
from ..core import env as E
from ..core import fsutil, runner
from ..core.actions import Command, Plan, SystemFile
from ..core.desktop import gv
from ..core.paths import TEMPLATES
from ..core.state import DRAWN
from .base import Context, Detection, Module, Option
from .drawn import css as drawn_css
from .sky import shell_major
from .system import boot_background

PICTURE = "/usr/share/backgrounds/linuxricer/greeter.png"
MANAGERS = {"gdm": "GDM", "gdm3": "GDM", "lightdm": "LightDM", "sddm": "SDDM", "plasmalogin": "Plasma Login Manager", "greetd": "greetd"}
WALLPAPER = Option("wallpaper", "Use my wallpaper", "bool", True, subtitle="A copy that every account on this computer can see. Off: a plain colour")
DARKEN = Option("darken", "Darken it", "float", 0.2, min=0.0, max=0.7, step=0.05, digits=2, subtitle="So that names and the clock can be read")


def manager() -> str:
    """The program that shows the login screen of this computer, as its service is called."""
    name = Path(os.path.realpath("/etc/systemd/system/display-manager.service")).stem
    if name not in MANAGERS:
        name = Path((fsutil.read_text(Path("/etc/X11/default-display-manager")) or "").strip()).name
    return name if name in MANAGERS else ""


def _program(*names: str) -> str:
    return next((p for d in ("/usr/bin", "/usr/sbin", "/usr/local/bin") for n in names if os.access(p := f"{d}/{n}", os.X_OK)), "")


def _theme(kind: str, name: str) -> bool:
    return bool(name) and (Path("/usr/share") / kind / name).is_dir()


def system_font(name: str) -> str:
    """The font, if every user of this computer has it."""
    res = runner.run(["fc-list", f":family={name}", "file"], timeout=10, quiet=True)
    return name if any(line.startswith("/usr/") for line in res.out.splitlines()) else ""


def on_accent(c: dict[str, str]) -> str:
    """Words on a button in the accent colour. You read these without your glasses on, so the full contrast."""
    return c["accent_fg"] if C.contrast(c["accent_fg"], c["accent"]) >= 4.5 else C.best_fg(c["accent"])


def ini(text: str | None, group: str, key: str, value: str) -> str:
    """One key of a KDE config file, whose groups can be nested: [Greeter][Wallpaper]."""
    lines = (text or "").splitlines()
    at = next((i for i, ln in enumerate(lines) if ln.strip() == group), None)
    if at is None:
        return "\n".join([*lines, *([""] if lines and lines[-1].strip() else []), group, f"{key}={value}"]) + "\n"
    end = next((i for i in range(at + 1, len(lines)) if lines[i].lstrip().startswith("[")), len(lines))
    for i in range(at + 1, end):
        if re.match(rf"\s*{re.escape(key)}(\[\$\w+\])?\s*=", lines[i]):
            lines[i] = f"{key}={value}"
            break
    else:
        lines.insert(at + 1, f"{key}={value}")
    return "\n".join(lines) + "\n"


class Login(Module):
    """What the login screens have in common."""
    category = "desktop"
    icon = "lr-lock-symbolic"
    rice_default = False
    needs_admin = True
    service = ""
    programs: tuple[str, ...] = ()
    keywords = "login greeter display manager sign in user"
    apply_note = "Log out to see it."

    def detect(self, env) -> Detection:
        if not _program(*self.programs):
            return Detection(False)
        now = manager()
        used = MANAGERS.get(now) == self.service or not now
        return Detection(True, ["native"], "" if used else f"but {MANAGERS[now]} shows your login screen")

    def picture(self, plan: Plan, ctx: Context) -> str:
        """Adds the picture to the plan, if it is wanted. Returns its path."""
        if not ctx.o["wallpaper"]:
            return ""
        plan.add(SystemFile(PICTURE, boot_background(ctx, 1920, 1080, ctx.o["darken"]), "Login picture"))
        return PICTURE


# ----------------------------------------------------------------------- GDM
UUID = "linuxricer-login@localhost"
EXTENSION = Path("/usr/share/gnome-shell/extensions") / UUID
EXTENSION_JS = """// Made by LinuxRicer. This extension does nothing: it is here so that GNOME loads
// stylesheet.css, next to this file, on the login screen.
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';

export default class LinuxRicerLogin extends Extension {
    enable() {}

    disable() {}
}
"""
DEBIAN = Path("/usr/share/gdm/dconf")  # compiled by this script each time GDM starts:
GENERATE = Path("/usr/share/gdm/generate-config")
PROFILES = (Path("/etc/dconf/profile/gdm"), Path("/usr/share/dconf/profile/gdm"))
DATABASE = Path("/etc/dconf/db/gdm.d")


def login_css(c: dict[str, str], dark: bool, radius: int, look: str, title: str, picture: str) -> str:
    """For GNOME's login screen: what menus and buttons look like in the session, and the names and fields."""
    from .gnome import menus_css
    page = f'url("file://{picture}")' if picture else "none"
    panel, field = C.rgba(c["bg"], 0.78), c["surface"]
    on_panel, hint = C.ensure_contrast(c["fg"], c["bg"], 7), C.ensure_contrast(c["muted"], c["bg"], 4.5)
    font = f' font-family: "{title}";' if title else ""
    css = f"""/* Made by LinuxRicer: the login screen */
#lockDialogGroup {{ background-color: {c['bg']}; background-image: {page}; background-size: cover; background-repeat: no-repeat; }}
#panel.login-screen {{ background-color: {C.rgba(c['bg_alt'], 0.72)} !important; }}
#panel.login-screen .panel-button {{ color: {C.ensure_contrast(c['fg'], c['bg_alt'], 7)}; }}
#panel.login-screen .panel-button:hover, #panel.login-screen .panel-button:checked {{ background-color: {C.rgba(c['accent'], 0.28)}; }}
{menus_css(c, radius, 0.95)}
{drawn_css.shell(look, c, dark) if look in DRAWN else ''}
.login-dialog {{ color: {on_panel}; }}
.login-dialog .user-widget .user-widget-label {{ color: {on_panel};{font} }}
.login-dialog .user-widget .user-icon {{ background-color: {c['surface']}; color: {c['accent']}; border: 2px solid {c['accent']}; }}
.login-dialog .user-widget.vertical .user-icon StIcon {{ color: {c['accent']}; }}
.login-dialog-user-list-view .login-dialog-user-list .login-dialog-user-list-item {{
  background-color: {panel}; color: {on_panel}; border-radius: {radius + 8}px; border: 1px solid {C.rgba(c['border'], 0.8)}; }}
.login-dialog-user-list-view .login-dialog-user-list .login-dialog-user-list-item:hover,
.login-dialog-user-list-view .login-dialog-user-list .login-dialog-user-list-item:focus,
.login-dialog-user-list-view .login-dialog-user-list .login-dialog-user-list-item:selected {{
  background-color: {C.rgba(C.mix(c['bg'], c['accent'], 0.3), 0.94)}; border-color: {c['accent']}; }}
.login-dialog-prompt-layout {{ background-color: {panel}; border-radius: {radius + 14}px; padding: 28px 32px; border: 1px solid {C.rgba(c['border'], 0.8)}; }}
.login-dialog-prompt-layout .login-dialog-prompt-layout {{ background-color: transparent; border: none; padding: 0; }}
.login-dialog .login-dialog-prompt-entry StLabel.hint-text {{ color: {C.ensure_contrast(c['muted'], field, 4.5)}; }}
.login-dialog .login-dialog-prompt-entry {{ background-color: {field}; color: {C.ensure_contrast(c['fg'], field, 7)}; border: 2px solid {c['border']}; border-radius: {radius + 4}px;
  selection-background-color: {c['accent']}; selected-color: {c['accent_fg']}; }}
.login-dialog .login-dialog-prompt-entry:focus {{ border-color: {c['accent']}; }}
.login-dialog-message, .login-dialog-message-hint {{ color: {on_panel}; }}
.login-dialog-message-warning {{ color: {C.ensure_contrast(c['yellow'], c['bg'], 4.5)}; }}
.login-dialog-not-listed-button {{ background-color: {panel}; border-radius: {radius + 4}px; }}
.login-dialog-not-listed-button:hover, .login-dialog-not-listed-button:focus {{ background-color: {C.rgba(C.mix(c['bg'], c['accent'], 0.3), 0.94)}; }}
.login-dialog-not-listed-label {{ color: {on_panel}; }}
.login-dialog-banner {{ color: {hint}; }}
.login-dialog-button.login-dialog-session-list-button, .login-dialog-button.cancel-button, .login-dialog-button.switch-user-button,
.login-dialog-button.a11y-button, .login-dialog-button.login-dialog-auth-menu-button {{ background-color: {panel}; color: {on_panel}; }}
.login-dialog-button.login-dialog-session-list-button:hover, .login-dialog-button.cancel-button:hover, .login-dialog-button.switch-user-button:hover,
.login-dialog-button.a11y-button:hover, .login-dialog-button.login-dialog-session-list-button:focus, .login-dialog-button.cancel-button:focus {{
  background-color: {c['accent']}; color: {on_accent(c)}; }}
"""
    return css


def _enabled_already() -> list[str]:
    """Extensions that somebody else switched on for the login screen: they stay on."""
    out: list[str] = []
    for folder in (DEBIAN, DATABASE):
        for f in sorted(folder.glob("*")) if folder.is_dir() else ():
            text = fsutil.read_text(f) if f.is_file() and f.name != "95-linuxricer" else None
            m = re.search(r"^\[org/gnome/shell\]\s*$(.*?)(?=^\[|\Z)", text or "", re.M | re.S)
            found = re.search(r"^enabled-extensions\s*=\s*(\[.*?\])\s*$", m.group(1), re.M) if m else None
            out = re.findall(r"'([^']+)'", found.group(1)) if found else out
    return [u for u in out if u != UUID and re.fullmatch(r"[\w.@+-]+", u)]


def can_be_read(keys: str) -> bool:
    """Whether dconf understands the settings. GDM on Debian does not start with a file that it can't compile."""
    with tempfile.TemporaryDirectory(prefix="lr-gdm-") as tmp:
        (Path(tmp) / "d").mkdir()
        (Path(tmp) / "d/95-linuxricer").write_text(keys, encoding="utf-8")
        return runner.run(["dconf", "compile", f"{tmp}/out", f"{tmp}/d"], timeout=20).ok and (Path(tmp) / "out").is_file()


class Gdm(Login):
    id = "gdm"
    name = "GDM login screen"
    service = "GDM"
    programs = ("gdm3", "gdm")
    description = ("The login screen of GNOME: your wallpaper, and names, password field, top bar and menus in the colours of the rice. "
                   "No file of the system is replaced.")
    options = [WALLPAPER, DARKEN, Option("dress", "Colour names, fields and menus", "bool", True, subtitle="Off: only the picture and the accent colour"),
               Option("radius", "Corner radius", "int", "@style.radius", min=0, max=24)]
    apply_note = "Log out to see it. If a new version of GNOME doesn't show the colours any more, apply it again."

    def plan(self, ctx: Context) -> Plan:
        c, o, d = ctx.c, ctx.o, ctx.rice.desktop
        plan = Plan(self.name)
        picture = self.picture(plan, ctx)
        major = shell_major()
        dress = o["dress"] and major.isdigit() and int(major) >= 45
        if dress:
            title = system_font(ctx.fonts["title"]) if ctx.style["flavor"] in DRAWN else ""
            about = {"uuid": UUID, "name": "LinuxRicer login screen", "description": "The colours of your rice for the login screen. Only a stylesheet.",
                     "shell-version": [major], "session-modes": ["gdm"], "version": 1}
            plan.add(SystemFile(str(EXTENSION / "metadata.json"), json.dumps(about, indent=2) + "\n"), SystemFile(str(EXTENSION / "extension.js"), EXTENSION_JS),
                     SystemFile(str(EXTENSION / "stylesheet.css"), login_css(c, ctx.dark, o["radius"], ctx.style["flavor"], title, picture)))
        elif o["dress"]:
            plan.notes.append("The colours of names and menus need GNOME 45 or later. You get the picture and the accent colour.")
        keys = {"org/gnome/desktop/interface": {"accent-color": gv(D.nearest_gnome_accent(c["accent"])), "color-scheme": gv("prefer-dark" if ctx.dark else "default")}}
        look = keys["org/gnome/desktop/interface"]
        if _theme("icons", d.get("icon_theme", "")):
            look["icon-theme"] = gv(d["icon_theme"])
        if _theme("icons", d.get("cursor_theme", "")):
            look["cursor-theme"] = gv(d["cursor_theme"])
        if system_font(ctx.fonts["ui"]):
            look["font-name"] = gv(D.font_str(ctx.fonts["ui"], ctx.fonts["ui_size"]))
        if dress:
            keys["org/gnome/shell"] = {"enabled-extensions": "[" + ", ".join(gv(u) for u in (*_enabled_already(), UUID)) + "]"}
        if "com.ubuntu.login-screen" in E.schemas():  # Ubuntu's GNOME has settings for the background
            keys["com/ubuntu/login-screen"] = {"background-color": gv(c["bg"]), "background-picture-uri": gv(f"file://{picture}" if picture else ""),
                                               "background-size": gv("cover"), "background-repeat": gv("no-repeat")}
        text = "# Made by LinuxRicer\n" + "\n".join(f"[{group}]\n" + "".join(f"{k}={v}\n" for k, v in kv.items()) for group, kv in keys.items())
        if not can_be_read(text):
            raise ValueError("dconf can't read the settings for the login screen, so nothing is changed")
        if DEBIAN.is_dir() and GENERATE.is_file():
            return plan.add(SystemFile(str(DEBIAN / "95-linuxricer"), text, "Settings of the login screen"),
                            Command(["pkexec", str(GENERATE)], "Hand GDM its settings", critical=True))
        profile = next((t for p in PROFILES if (t := fsutil.read_text(p))), None)
        if profile is None:
            raise ValueError("GDM has no dconf profile here, so it can't be given settings")
        if "system-db:gdm" not in profile:
            lines = profile.splitlines()
            at = next((i + 1 for i, ln in enumerate(lines) if ln.startswith("user-db:")), 0)
            plan.add(SystemFile(str(PROFILES[0]), "\n".join([*lines[:at], "system-db:gdm", *lines[at:]]) + "\n", "Where GDM looks for settings"))
        return plan.add(SystemFile(str(DATABASE / "95-linuxricer"), text, "Settings of the login screen"),
                        Command(["pkexec", "dconf", "update"], "Hand GDM its settings", critical=True))


# ------------------------------------------------------------------- LightDM
GTK_GREETER, SLICK = ("lightdm-gtk-greeter",), ("slick-greeter",)
GTK_THEME = "LinuxRicer-Login"
MAIN_CONF = Path("/etc/lightdm/lightdm-gtk-greeter.conf")
SLICK_CONF = Path("/etc/lightdm/slick-greeter.conf")


def greeter_gtk(ctx: Context) -> str:
    """A GTK 3 theme for the greeter: LinuxRicer's own, and the box with the names."""
    from .gtk import debox_gtk3, gtk3_palette
    c, r = ctx.c, ctx.style["radius"]
    css = (TEMPLATES / "gtk-theme/gtk-3.0/gtk.css").read_text(encoding="utf-8").replace("/*@@PALETTE@@*/", gtk3_palette(c, ctx.dark)) + debox_gtk3(c, ctx.dark)
    if ctx.style["flavor"] in DRAWN:
        css += "\n" + drawn_css.gtk3(ctx.style["flavor"], c, ctx.dark, system_font(ctx.fonts["title"]) or "sans-serif")
    page, fg = c["bg"], C.ensure_contrast(c["fg"], c["bg"], 7)
    return css + f"""
/* ---- the greeter ---- */
#login_window, #power_window {{ background-color: {C.rgba(page, 0.9)}; background-image: none; border: 1px solid {c['border']}; border-radius: {r + 8}px; color: {fg}; }}
#login_window #content_frame, #login_window #buttonbox_frame, #power_window #content_frame, #power_window #buttonbox_frame {{ background: none; border: none; }}
#login_window #content_frame > border, #login_window #buttonbox_frame > border, #user_image_border > border {{ border: none; }}
#login_window #login_button, #login_window #cancel_button {{ margin-top: 10px; }}
#login_window combobox button {{ background-color: {c['surface']}; background-image: none; border: 1px solid {c['border']}; }}
#login_window label, #power_window label {{ color: {fg}; }}
#user_image_border {{ border: 2px solid {c['accent']}; border-radius: 99px; background-color: {c['surface']}; }}
#user_image {{ color: {c['accent']}; }}
#panel_window, #panel_window menubar {{ background-color: {C.rgba(c['bg_alt'], 0.82)}; background-image: none; border: none; box-shadow: none; }}
#panel_window menubar, #panel_window menubar > menuitem, #panel_window menubar > menuitem label {{ color: {C.ensure_contrast(c['fg'], c['bg_alt'], 7)}; text-shadow: none; }}
#panel_window menubar > menuitem:hover {{ background-color: {C.rgba(c['accent'], 0.3)}; box-shadow: none; }}
#login_button {{ background-color: {c['accent']}; background-image: none; border-color: {c['accent']}; }}
#login_button, #login_button label {{ color: {on_accent(c)}; }}
"""


class LightDM(Login):
    id = "lightdm"
    name = "LightDM login screen"
    service = "LightDM"
    programs = ("lightdm",)
    description = "Login screen of Xfce, Cinnamon, MATE and others: wallpaper, colours and font, for its GTK and its Slick greeter (Linux Mint)."
    options = [WALLPAPER, DARKEN, Option("clock", "Clock format", "text", "%a %d %b  %H:%M"),
               Option("user_bg", "Show the wallpaper of each user", "bool", False)]

    def detect(self, env) -> Detection:
        d = super().detect(env)
        kinds = [n for n, p in (("GTK greeter", GTK_GREETER), ("Slick greeter", SLICK)) if _program(*p)]
        if not kinds:
            return Detection(False)
        return Detection(d.installed or bool(kinds), ["native"], " ".join(x for x in (" and ".join(kinds), d.detail) if x))

    def plan(self, ctx: Context) -> Plan:
        o, d, f = ctx.o, ctx.rice.desktop, ctx.fonts
        plan = Plan("LightDM greeter")
        index = f"[Desktop Entry]\nType=X-GNOME-Metatheme\nName={GTK_THEME}\nComment=Made by LinuxRicer for the login screen\n"
        plan.add(SystemFile(f"/usr/share/themes/{GTK_THEME}/index.theme", index), SystemFile(f"/usr/share/themes/{GTK_THEME}/gtk-3.0/gtk.css", greeter_gtk(ctx), "GTK theme"))
        keys = {"background": self.picture(plan, ctx) or ctx.c["bg"], "theme-name": GTK_THEME}
        if _theme("icons", d.get("icon_theme", "")):
            keys["icon-theme-name"] = d["icon_theme"]
        if _theme("icons", d.get("cursor_theme", "")):
            keys["cursor-theme-name"] = d["cursor_theme"]
        if system_font(f["ui"]):
            keys["font-name"] = D.font_str(f["ui"], f["ui_size"])
        user = "true" if o["user_bg"] else "false"
        if _program(*GTK_GREETER):
            gtk = {**keys, "user-background": user, "clock-format": o["clock"], "indicators": "~host;~spacer;~clock;~spacer;~session;~a11y;~power"}
            plan.add(SystemFile("/etc/lightdm/lightdm-gtk-greeter.conf.d/99-linuxricer.conf",
                                "# Generated by LinuxRicer\n[greeter]\n" + "".join(f"{k}={v}\n" for k, v in gtk.items())))
            # the greeter reads this one last: what is set in here, by hand or with its settings program, wins
            main = fsutil.read_text(MAIN_CONF)
            new = main
            for k, v in gtk.items():
                if fsutil.ini_get(main, "greeter", k) is not None:
                    new = fsutil.ini_set(new, "greeter", k, v, spaced=False)
            if new is not None and new != main:
                plan.add(SystemFile(str(MAIN_CONF), new))
        if _program(*SLICK):
            cur = fsutil.read_text(SLICK_CONF) or "[Greeter]\n"
            for k, v in {**keys, "background-color": ctx.c["bg"], "draw-user-backgrounds": user, "draw-grid": "false", "clock-format": o["clock"]}.items():
                cur = fsutil.ini_set(cur, "Greeter", k, v, spaced=False)
            plan.add(SystemFile(str(SLICK_CONF), cur))
        return plan


# ---------------------------------------------------------------------- SDDM
SDDM = "/usr/share/sddm/themes/linuxricer"


class Sddm(Login):
    id = "sddm"
    name = "SDDM login screen"
    service = "SDDM"
    programs = ("sddm",)
    description = "Login screen of KDE Plasma, and of many Hyprland and Sway setups. LinuxRicer brings its own theme for it, in your colours."
    options = [WALLPAPER, DARKEN, Option("place", "Where the box is", "choice", "center", choices=[("left", "Left"), ("center", "Centre"), ("right", "Right")]),
               Option("clock", "Clock format", "text", "HH:mm", subtitle="As in Qt: HH:mm or h:mm ap")]

    def plan(self, ctx: Context) -> Plan:
        c, o, f, d = ctx.c, ctx.o, ctx.fonts, ctx.rice.desktop
        plan = Plan(self.name)
        picture = ""
        if o["wallpaper"]:
            picture = "background.png"
            plan.add(SystemFile(f"{SDDM}/{picture}", boot_background(ctx, 1920, 1080, o["darken"]), "Login picture"))
        qt6 = bool(_program("sddm-greeter-qt6"))
        values = {"background": picture, "page": c["bg"], "card": c["bg_alt"], "field": c["surface"], "line": c["border"], "text": C.ensure_contrast(c["fg"], c["bg_alt"], 7),
                  "typed": C.ensure_contrast(c["fg"], c["surface"], 7), "hint": C.ensure_contrast(c["muted"], c["bg_alt"], 4.5), "accent": c["accent"], "onAccent": on_accent(c),
                  "warning": C.ensure_contrast(c["red"], c["bg_alt"], 4.5), "radius": str(ctx.style["radius"]), "stroke": str(max(1, min(4, ctx.style["border"]))),
                  "place": o["place"], "clock": re.sub(r"[^A-Za-z0-9 :.,/\-]", "", o["clock"]) or "HH:mm", "font": system_font(f["ui"]), "titleFont": system_font(f["title"])}
        meta = ("[SddmGreeterTheme]\nName=LinuxRicer\nDescription=The colours of your rice\nAuthor=LinuxRicer\nCopyright=GPL-3.0-or-later\nLicense=GPL-3.0-or-later\nType=sddm-theme\n"
                "Version=1.0\nMainScript=Main.qml\nConfigFile=theme.conf\nTheme-Id=linuxricer\nTheme-API=2.0\n" + ("QtVersion=6\n" if qt6 else ""))
        plan.add(SystemFile(f"{SDDM}/Main.qml", (TEMPLATES / "sddm/Main.qml").read_text(encoding="utf-8"), "SDDM theme"), SystemFile(f"{SDDM}/metadata.desktop", meta),
                 SystemFile(f"{SDDM}/theme.conf", "[General]\n" + "".join(f'{k}="{v}"\n' for k, v in values.items())))
        conf = "# Generated by LinuxRicer. Files in here are read by name, and the last one wins.\n[Theme]\nCurrent=linuxricer\n"
        if _theme("icons", d.get("cursor_theme", "")):
            conf += f"CursorTheme={d['cursor_theme']}\n"
        plan.add(SystemFile("/etc/sddm.conf.d/zz-linuxricer.conf", conf, "Switch SDDM to it"))
        other = fsutil.ini_get(fsutil.read_text(Path("/etc/sddm.conf")), "Theme", "Current")
        if other and other != "linuxricer":
            plan.notes.append(f"/etc/sddm.conf sets the theme “{other}”, and that file wins. Take its Current= line out to see this one.")
        return plan


# ------------------------------------------------------ Plasma Login Manager
class PlasmaLogin(Login):
    id = "plasmalogin"
    name = "Plasma login screen"
    service = "Plasma Login Manager"
    programs = ("plasmalogin", "plasma-login-manager")
    experimental = True
    description = "The login screen of KDE Plasma since 6.6. It takes a wallpaper; its colours are those of the Plasma theme you choose in System Settings, Login Screen."
    options = [WALLPAPER, DARKEN]

    def plan(self, ctx: Context) -> Plan:
        plan = Plan(self.name)
        picture = self.picture(plan, ctx)
        text = fsutil.read_text(Path("/etc/plasmalogin.conf"))
        if picture:
            text = ini(ini(text, "[Greeter]", "WallpaperPluginId", "org.kde.image"), "[Greeter][Wallpaper][org.kde.image][General]", "Image", picture)
        else:
            r, g, b = C.to_rgb(ctx.c["bg"])
            text = ini(ini(text, "[Greeter]", "WallpaperPluginId", "org.kde.color"), "[Greeter][Wallpaper][org.kde.color][General]", "Color", f"{r},{g},{b}")
        return plan.add(SystemFile("/etc/plasmalogin.conf", text))


# -------------------------------------------------------------- greetd, ReGreet
REGREET = Path("/etc/greetd/regreet.toml")


def regreet_css(c: dict[str, str], r: int) -> str:
    fg = C.ensure_contrast(c["fg"], c["bg"], 7)
    return f"""/* Made by LinuxRicer: https://github.com/rharish101/ReGreet, "Custom CSS" */
window {{ background-color: {c['bg']}; color: {fg}; }}
frame.background {{ background-color: {C.rgba(c['bg'], 0.9)}; color: {fg}; border: 1px solid {c['border']}; border-radius: {r + 8}px; }}
entry, passwordentry, combobox button, button {{ background-image: none; background-color: {c['surface']}; color: {C.ensure_contrast(c['fg'], c['surface'], 7)};
  border: 1px solid {c['border']}; border-radius: {r}px; box-shadow: none; text-shadow: none; }}
entry:focus-within, passwordentry:focus-within {{ border-color: {c['accent']}; outline: 2px solid {C.rgba(c['accent'], 0.6)}; outline-offset: -1px; }}
button:hover {{ background-color: {c['surface_hi']}; }}
button.suggested-action {{ background-color: {c['accent']}; color: {on_accent(c)}; border-color: {c['accent']}; }}
button.destructive-action {{ background-color: {c['red']}; color: {C.best_fg(c['red'])}; border-color: {c['red']}; }}
popover contents, popover arrow {{ background-color: {c['bg_alt']}; color: {C.ensure_contrast(c['fg'], c['bg_alt'], 7)}; border-color: {c['border']}; }}
infobar, infobar > revealer > box {{ background-color: {c['bg_alt']}; color: {C.ensure_contrast(c['fg'], c['bg_alt'], 7)}; }}
"""


class ReGreet(Login):
    id = "regreet"
    name = "ReGreet login screen"
    service = "greetd"
    programs = ("regreet",)
    experimental = True
    url = "https://github.com/rharish101/ReGreet"
    description = "The graphical greeter for greetd, often used with Hyprland and Sway: wallpaper, colours and font."
    options = [WALLPAPER, DARKEN]

    def plan(self, ctx: Context) -> Plan:
        plan, d, f = Plan(self.name), ctx.rice.desktop, ctx.fonts
        picture = self.picture(plan, ctx)

        def q(s: str) -> str:
            return json.dumps(s)
        text = fsutil.read_text(REGREET)
        if picture:
            text = fsutil.ini_set(fsutil.ini_set(text, "background", "path", q(picture)), "background", "fit", q("Cover"))
        text = fsutil.ini_set(text, "GTK", "application_prefer_dark_theme", "true" if ctx.dark else "false")
        if system_font(f["ui"]):
            text = fsutil.ini_set(text, "GTK", "font_name", q(D.font_str(f["ui"], f["ui_size"])))
        for key, name in (("icon_theme_name", d.get("icon_theme", "")), ("cursor_theme_name", d.get("cursor_theme", ""))):
            if _theme("icons", name):
                text = fsutil.ini_set(text, "GTK", key, q(name))
        return plan.add(SystemFile("/etc/greetd/regreet.css", regreet_css(ctx.c, ctx.style["radius"]), "Colours"), SystemFile(str(REGREET), text))


MODULES = [Gdm, LightDM, Sddm, PlasmaLogin, ReGreet]
