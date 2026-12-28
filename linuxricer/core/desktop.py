"""Desktop-environment backends for theme, icon, cursor, font and wallpaper
settings. Every function returns declarative actions (see actions.py) so the
changes are previewable and restorable."""

from __future__ import annotations

import ctypes
import json
import os
import re
from functools import partial
from pathlib import Path

from . import color as C
from . import env as E
from . import fsutil, refresh, runner
from .actions import Action, Command, DconfWrite, FileWrite, GSet, Xfconf, gsettings_get, xfconf_get
from .paths import CONFIG, HOME
from .state import Rice

GNOME_IFACE = "org.gnome.desktop.interface"
WM_SESSIONS = {"hyprland", "sway", "i3", "niri", "bspwm", "openbox", "qtile", "awesome", "unknown", "river"}
GTK3_DESKTOPS = (WM_SESSIONS - {"unknown"}) | {"xfce", "mate", "cinnamon", "budgie", "lxde"}  # their file manager and settings are GTK 3 programs

QT_TOOLS = ("qt5ct", "qt6ct")
KDE_PROGRAMS = ("dolphin", "kate", "kwrite", "okular", "gwenview", "ark", "kdenlive", "konsole", "elisa", "kcalc", "filelight", "partitionmanager", "kget", "ktorrent", "kdeconnect-app")

GNOME_ACCENTS = {
    "blue": "#3584e4", "teal": "#2190a4", "green": "#3a944a", "yellow": "#c88800", "orange": "#ed5b00",
    "red": "#e62d42", "pink": "#d56199", "purple": "#9141ac", "slate": "#6f8396",
}


def gv(s: str) -> str:
    """GVariant string literal."""
    return "'" + s.replace("\\", "\\\\").replace("'", "\\'") + "'"


def _gs(schema: str, key: str, value: str) -> list[Action]:
    return [GSet(schema, key, value)] if E.has_key(schema, key) else []


# Words that Pango takes for a weight, a width or a slant when they come last in the name of a font (hyphens don't count there)
_STYLE_WORDS = {*"normal regular roman oblique italic thin light book medium bold heavy black condensed expanded unicase".split(),
                *(a + b for a in ("ultra", "extra", "semi", "demi") for b in ("light", "bold", "heavy", "black", "condensed", "expanded")),
                "smallcaps", "allsmallcaps", "petitecaps", "allpetitecaps", "titlecaps", "notrotated", "south", "upsidedown", "north", "rotatedleft", "east", "rotatedright", "west"}


def font_name(family: str) -> str:
    """A name for GNOME, GTK, hyprlock and everything else built on Pango. A comma ends one whose last word would be
    read as a style: without it, "Barlow Semi Condensed 12" is a font called Barlow Semi, which nobody has."""
    last = family.split()[-1:]
    return f"{family}," if last and last[0].lower().replace("-", "") in _STYLE_WORDS else family


def font_str(family: str, size: int | float, style: str = "") -> str:
    """The name, and how it is to be written."""
    return " ".join(w for w in (font_name(family), style, str(int(size))) if w)


def split_font(s: str) -> tuple[str, int] | None:
    """The other way round: the name and the size."""
    name, _, size = s.strip().rpartition(" ")
    if name and size.replace(".", "", 1).isdigit():
        return name.rstrip(" ,"), int(float(size))
    return (s.strip(" ,"), 11) if s.strip(" ,") else None


def nearest_gnome_accent(hex_: str) -> str:
    h, _l, s = C.to_hls(hex_)
    if s < 0.18:
        return "slate"
    best, best_d = "blue", 9.0
    for name, ref in GNOME_ACCENTS.items():
        if name == "slate":
            continue
        rh = C.to_hls(ref)[0]
        d = min(abs(h - rh), 1 - abs(h - rh))
        if d < best_d:
            best, best_d = name, d
    return best


def scheme_value(rice: Rice) -> str:
    cs = rice.desktop.get("color_scheme", "auto")
    if cs == "auto":
        return "prefer-dark" if rice.palette.dark else "default"
    if cs == "prefer-light" and E.has_key(GNOME_IFACE, "color-scheme"):
        res = runner.run(["gsettings", "range", GNOME_IFACE, "color-scheme"], quiet=True)
        if "prefer-light" not in res.out:
            return "default"
    return cs


def _xfwm_buttons(layout: str) -> str:
    """GNOME style 'close,minimize,maximize:' -> xfwm4 'CHM|'."""
    m = {"close": "C", "minimize": "H", "maximize": "M", "menu": "O", "appmenu": "O", "icon": "O"}
    left, _, right = layout.partition(":")
    conv = lambda part: "".join(m.get(x.strip(), "") for x in part.split(",") if x.strip())  # noqa: E731
    return f"{conv(left)}|{conv(right)}"


def _settings_ini(rice: Rice, parts: set[str], version: str) -> FileWrite:
    path = CONFIG / version / "settings.ini"
    d = rice.desktop
    f = rice.fonts

    def edit(old: str | None) -> str:
        t = old or "[Settings]\n"
        if "gtk" in parts and d.get("gtk_theme"):
            t = fsutil.ini_set(t, "Settings", "gtk-theme-name", d["gtk_theme"], spaced=False)
        if "icons" in parts and d.get("icon_theme"):
            t = fsutil.ini_set(t, "Settings", "gtk-icon-theme-name", d["icon_theme"], spaced=False)
        if "cursor" in parts and d.get("cursor_theme"):
            t = fsutil.ini_set(t, "Settings", "gtk-cursor-theme-name", d["cursor_theme"], spaced=False)
            t = fsutil.ini_set(t, "Settings", "gtk-cursor-theme-size", str(d.get("cursor_size", 24)), spaced=False)
        if "fonts" in parts:
            t = fsutil.ini_set(t, "Settings", "gtk-font-name", font_str(f["ui"], f["ui_size"]), spaced=False)
        if "scheme" in parts:
            t = fsutil.ini_set(t, "Settings", "gtk-application-prefer-dark-theme",
                               "1" if scheme_value(rice) == "prefer-dark" else "0", spaced=False)
        return t

    return FileWrite(path, edit, f"GTK {version} settings.ini")


def _cosmic_file(rel: str, value: str) -> FileWrite:
    return FileWrite(CONFIG / "cosmic" / rel, value)


def _ron_font(family: str) -> str:
    return f'(\n    family: {json.dumps(family)},\n    weight: Normal,\n    stretch: Normal,\n    style: Normal,\n)'


def _gs_range(schema: str, key: str) -> list[str]:
    """Allowed values of an enum key (they differ between Nautilus/Nemo versions)."""
    res = runner.run(["gsettings", "range", schema, key], quiet=True, timeout=5)
    return [v.strip("'") for v in res.out.split()[1:]] if res.ok and res.out.startswith("enum") else []


def _pick_enum(allowed: list[str], wanted: list[str]) -> str | None:
    return next((w for w in wanted if w in allowed), None)


FILES_ZOOM = {  # LinuxRicer size -> preferred enum values, best first
    "small": ["small", "small-plus"], "medium": ["medium", "standard"], "large": ["large", "larger"],
    "huge": ["extra-large", "largest", "huge", "larger"],
}
THUNAR_ZOOM = {"small": "THUNAR_ZOOM_LEVEL_75_PERCENT", "medium": "THUNAR_ZOOM_LEVEL_100_PERCENT",
               "large": "THUNAR_ZOOM_LEVEL_150_PERCENT", "huge": "THUNAR_ZOOM_LEVEL_200_PERCENT"}


def xfce_panels() -> dict[str, bool]:
    """Xfce's panels, and which of them are a bar for the menu and the clock instead of a dock: as wide as the screen, and at its top or with another panel as the dock."""
    res = runner.run(["xfconf-query", "-c", "xfce4-panel", "-l", "-v"], quiet=True)
    has = dict(re.findall(r"(?m)^/panels/panel-(\d+/[\w-]+)\s+(\S+)", res.out if res.ok else ""))
    ids = sorted({k.partition("/")[0] for k in has}, key=int) or ["1"]

    def wide(i: str) -> bool:
        return int(re.match(r"\d*", has.get(f"{i}/length", ""))[0] or 0) >= 90 and has.get(f"{i}/mode", "0") == "0"  # 100.000000, or 100,000000 in some languages

    def at_the_top(i: str) -> bool:
        at = {k: int(v) for k, v in re.findall(r"\b([py])=(\d+)", has.get(f"{i}/position", ""))}
        return at.get("p") in (2, 6, 9, 11) or (at.get("p") == 0 and at.get("y", 99) < 40)  # the edges it can stick to; 0: put there by hand
    return {i: wide(i) and (at_the_top(i) or not all(map(wide, ids))) for i in ids}


def xfce_plugins() -> dict[str, str]:
    """What is in Xfce's panels: {number: kind}."""
    res = runner.run(["xfconf-query", "-c", "xfce4-panel", "-p", "/plugins", "-l", "-v"], quiet=True)
    return dict(re.findall(r"(?m)^/plugins/plugin-(\d+)\s+(\S+)\s*$", res.out if res.ok else ""))


def xfce_bar_size(icons: int) -> int:
    """How high Xfce's top bar is where the dock's icons are this big."""
    return max(24, min(64, icons * 5 // 8 + 10))


def xfce_bar_icons(high: int) -> int:
    return max(16, high - 10)


def icon_size_actions(env: E.Environment, rice: Rice) -> list[Action]:
    """Icon sizes everywhere the desktop exposes one: dock, panels, desktop icons and
    file-manager icon views. Launchers (Rofi, Wofi) take theirs from their own targets."""
    st = rice.style
    dock, panel = int(st.get("dock_icons", 48)), int(st.get("panel_icons", 32))
    desk, files = int(st.get("desktop_icons", 64)), st.get("files_icons", "medium")
    acts: list[Action] = []
    # docks
    for schema in ("org.gnome.shell.extensions.dash-to-dock", "org.gnome.shell.extensions.ubuntu-dock"):
        acts += _gs(schema, "dash-max-icon-size", str(dock))
    if runner.which("plank"):
        acts.append(DconfWrite("/net/launchpad/plank/docks/dock1/icon-size", str(dock)))
    # desktop icons
    if E.has_key("org.gnome.shell.extensions.ding", "icon-size"):
        allowed = _gs_range("org.gnome.shell.extensions.ding", "icon-size") or ["small", "standard", "large"]
        want = "small" if desk < 56 else "standard" if desk < 88 else "large"
        acts.append(GSet("org.gnome.shell.extensions.ding", "icon-size", gv(_pick_enum(allowed, [want]) or allowed[0])))
    # file managers
    for schema in ("org.gnome.nautilus.icon-view", "org.nemo.icon-view"):
        if E.has_key(schema, "default-zoom-level"):
            v = _pick_enum(_gs_range(schema, "default-zoom-level"), FILES_ZOOM.get(files, ["medium"]))
            if v:
                acts.append(GSet(schema, "default-zoom-level", gv(v)))
    if env.desktop == "xfce" or env.is_de("xfce"):
        acts.append(Xfconf("xfce4-desktop", "/desktop-icons/icon-size", [("uint", str(desk))]))
        acts.append(Xfconf("thunar", "/last-icon-view-zoom-level", [("string", THUNAR_ZOOM.get(files, THUNAR_ZOOM["medium"]))]))
        for pid, bar in xfce_panels().items():
            acts.append(Xfconf("xfce4-panel", f"/panels/panel-{pid}/icon-size", [("uint", str(xfce_bar_icons(xfce_bar_size(panel)) if bar else panel))]))
    return acts


def qfont(family: str, size: float, qt5: bool = False) -> str:
    """A font the way Qt writes it down. Qt 5 refuses the longer line of Qt 6, and counts weights to 99."""
    return f"{family},{int(size)},-1,5," + ("50,0,0,0,0,0" if qt5 else "400,0,0,0,0,0,0,0,0,0,0,1")


def qt_tools() -> list[str]:
    return [tool for tool in QT_TOOLS if runner.which(tool) or (CONFIG / tool).exists()]


def kde_programs() -> list[str]:
    return [name for name in KDE_PROGRAMS if runner.which(name)]


def _qt_actions(rice: Rice, parts: set[str]) -> list[Action]:
    """Outside Plasma, Qt programs take icons and fonts from qt5ct and qt6ct, where those are; the programs of KDE take their icons from kdeglobals."""
    f, icons = rice.fonts, rice.desktop.get("icon_theme") if "icons" in parts else None
    acts: list[Action] = []
    for tool in qt_tools():
        keys = [("Appearance", "icon_theme", icons)] if icons else []
        if "fonts" in parts:
            keys += [("Fonts", k, f'"{qfont(f[role], f[role + "_size"], tool == "qt5ct")}"') for k, role in (("general", "ui"), ("fixed", "mono"))]
        if keys:
            acts.append(FileWrite(CONFIG / tool / f"{tool}.conf", partial(_ini_edit, keys), "Icons and fonts of Qt programs"))
    if icons and (acts or kde_programs()):
        acts.append(FileWrite(CONFIG / "kdeglobals", partial(_ini_edit, [("Icons", "Theme", icons)]), "Icons of KDE programs"))
    return acts


def _ini_edit(keys: list[tuple[str, str, str]], old: str | None) -> str:
    for group, key, value in keys:
        old = fsutil.ini_set(old, group, key, value, spaced=False)
    return old or ""


def appearance_actions(env: E.Environment, rice: Rice, parts: set[str]) -> list[Action]:
    """parts ⊆ {gtk, icons, cursor, fonts, scheme, accent, shell, buttons, rendering, iconsizes}"""
    d = rice.desktop
    f = rice.fonts
    acts: list[Action] = []
    gtk, icons, cursor = d.get("gtk_theme"), d.get("icon_theme"), d.get("cursor_theme")
    csize = int(d.get("cursor_size", 24))
    ui_font = font_str(f["ui"], f["ui_size"])
    mono_font = font_str(f["mono"], f["mono_size"])
    doc_font = font_str(f["doc"], f["doc_size"])
    title_font = font_str(f["title"], f["title_size"], "Bold")
    de = env.desktop
    if "iconsizes" in parts:
        acts += icon_size_actions(env, rice)

    # --- shared GNOME interface schema (also read by GTK4/libadwaita via portal everywhere)
    if "gtk" in parts and gtk:
        acts += _gs(GNOME_IFACE, "gtk-theme", gv(gtk))
    if "icons" in parts and icons:
        acts += _gs(GNOME_IFACE, "icon-theme", gv(icons))
    if "cursor" in parts and cursor:
        acts += _gs(GNOME_IFACE, "cursor-theme", gv(cursor))
        acts += _gs(GNOME_IFACE, "cursor-size", str(csize))
    if "fonts" in parts:
        acts += _gs(GNOME_IFACE, "font-name", gv(ui_font))
        acts += _gs(GNOME_IFACE, "document-font-name", gv(doc_font))
        acts += _gs(GNOME_IFACE, "monospace-font-name", gv(mono_font))
        acts += _gs("org.gnome.desktop.wm.preferences", "titlebar-font", gv(title_font))
    if "scheme" in parts:
        acts += _gs(GNOME_IFACE, "color-scheme", gv(scheme_value(rice)))
    if "accent" in parts:
        acts += _gs(GNOME_IFACE, "accent-color", gv(nearest_gnome_accent(rice.palette.accent)))
    if "buttons" in parts and d.get("button_layout"):
        acts += _gs("org.gnome.desktop.wm.preferences", "button-layout", gv(d["button_layout"]))
    if "rendering" in parts:
        if d.get("antialias"):
            acts += _gs(GNOME_IFACE, "font-antialiasing", gv(d["antialias"]))
        if d.get("hinting"):
            acts += _gs(GNOME_IFACE, "font-hinting", gv(d["hinting"]))
        if d.get("text_scale"):
            acts += _gs(GNOME_IFACE, "text-scaling-factor", str(float(d["text_scale"])))
    if "shell" in parts and d.get("shell_theme") and de == "gnome":
        acts += _gs("org.gnome.shell.extensions.user-theme", "name", gv(d["shell_theme"]))

    # --- Xfce
    if de == "xfce" or env.is_de("xfce"):
        xs = "xsettings"
        if "gtk" in parts and gtk:
            acts.append(Xfconf(xs, "/Net/ThemeName", [("string", gtk)]))
            if (Path("/usr/share/themes") / gtk / "xfwm4").is_dir() or any(
                    (p / gtk / "xfwm4").is_dir() for p in (HOME / ".themes", HOME / ".local/share/themes")):
                acts.append(Xfconf("xfwm4", "/general/theme", [("string", gtk)]))
        if "icons" in parts and icons:
            acts.append(Xfconf(xs, "/Net/IconThemeName", [("string", icons)]))
        if "cursor" in parts and cursor:
            acts.append(Xfconf(xs, "/Gtk/CursorThemeName", [("string", cursor)]))
            acts.append(Xfconf(xs, "/Gtk/CursorThemeSize", [("int", str(csize))]))
        if "fonts" in parts:
            acts.append(Xfconf(xs, "/Gtk/FontName", [("string", ui_font)]))
            acts.append(Xfconf(xs, "/Gtk/MonospaceFontName", [("string", mono_font)]))
            acts.append(Xfconf("xfwm4", "/general/title_font", [("string", title_font)]))
        if "buttons" in parts and d.get("button_layout"):
            acts.append(Xfconf("xfwm4", "/general/button_layout", [("string", _xfwm_buttons(d["button_layout"]))]))
        if "rendering" in parts:
            if d.get("antialias"):
                acts.append(Xfconf(xs, "/Xft/Antialias", [("int", "0" if d["antialias"] == "none" else "1")]))
                acts.append(Xfconf(xs, "/Xft/RGBA", [("string", "rgb" if d["antialias"] == "rgba" else "none")]))
            if d.get("hinting"):
                hs = {"none": "hintnone", "slight": "hintslight", "medium": "hintmedium", "full": "hintfull"}
                acts.append(Xfconf(xs, "/Xft/HintStyle", [("string", hs[d["hinting"]])]))

    # --- Cinnamon
    if de == "cinnamon":
        ci = "org.cinnamon.desktop.interface"
        if "gtk" in parts and gtk:
            acts += _gs(ci, "gtk-theme", gv(gtk))
            acts += _gs("org.cinnamon.desktop.wm.preferences", "theme", gv(gtk))
        if "icons" in parts and icons:
            acts += _gs(ci, "icon-theme", gv(icons))
        if "cursor" in parts and cursor:
            acts += _gs(ci, "cursor-theme", gv(cursor))
            acts += _gs(ci, "cursor-size", str(csize))
        if "fonts" in parts:
            acts += _gs(ci, "font-name", gv(ui_font))
            acts += _gs("org.cinnamon.desktop.wm.preferences", "titlebar-font", gv(title_font))
        if "shell" in parts and d.get("shell_theme"):
            acts += _gs("org.cinnamon.theme", "name", gv(d["shell_theme"]))
        if "buttons" in parts and d.get("button_layout"):
            acts += _gs("org.cinnamon.desktop.wm.preferences", "button-layout", gv(d["button_layout"]))

    # --- MATE
    if de == "mate":
        mi = "org.mate.interface"
        if "gtk" in parts and gtk:
            acts += _gs(mi, "gtk-theme", gv(gtk))
            acts += _gs("org.mate.Marco.general", "theme", gv(gtk))
        if "icons" in parts and icons:
            acts += _gs(mi, "icon-theme", gv(icons))
        if "cursor" in parts and cursor:
            acts += _gs("org.mate.peripherals-mouse", "cursor-theme", gv(cursor))
            acts += _gs("org.mate.peripherals-mouse", "cursor-size", str(csize))
        if "fonts" in parts:
            acts += _gs(mi, "font-name", gv(ui_font))
            acts += _gs(mi, "monospace-font-name", gv(mono_font))
            acts += _gs(mi, "document-font-name", gv(doc_font))
            acts += _gs("org.mate.Marco.general", "titlebar-font", gv(title_font))

    # --- KDE Plasma (basic)
    if de == "kde":
        # the same edits kwriteconfig makes, as a file change: it shows in the review and undo restores it
        keys = [("Icons", "Theme", icons)] if "icons" in parts and icons else []
        if "fonts" in parts:
            keys += [("General", k, qfont(f["ui"], f["ui_size"])) for k in ("font", "menuFont", "toolBarFont")]
            keys += [("General", "smallestReadableFont", qfont(f["ui"], max(8, f["ui_size"] - 2))), ("General", "fixed", qfont(f["mono"], f["mono_size"])),
                     ("WM", "activeFont", qfont(f["title"] if f.get("title") else f["ui"], f.get("title_size") or f["ui_size"]))]
        if keys:
            acts += [FileWrite(CONFIG / "kdeglobals", partial(_ini_edit, keys), "Plasma icon theme and fonts"), refresh.command("plasma", CONFIG / "kdeglobals")]
        if "cursor" in parts and cursor and runner.which("plasma-apply-cursortheme"):
            old = fsutil.ini_get(fsutil.read_text(CONFIG / "kcminputrc"), "Mouse", "cursorTheme") or "breeze_cursors"
            acts.append(Command(["plasma-apply-cursortheme", cursor], "Apply Plasma cursor theme",
                                rerun_on_restore=old == cursor, undo=None if old == cursor else ["plasma-apply-cursortheme", old]))
    else:
        acts += _qt_actions(rice, parts)

    # --- COSMIC
    if de == "cosmic":
        if "icons" in parts and icons:
            acts.append(_cosmic_file("com.system76.CosmicTk/v1/icon_theme", json.dumps(icons)))
        if "fonts" in parts:
            acts.append(_cosmic_file("com.system76.CosmicTk/v1/interface_font", _ron_font(f["ui"])))
            acts.append(_cosmic_file("com.system76.CosmicTk/v1/monospace_font", _ron_font(f["mono"])))
        if "scheme" in parts:
            acts.append(_cosmic_file("com.system76.CosmicTheme.Mode/v1/is_dark",
                                     "true" if scheme_value(rice) == "prefer-dark" else "false"))

    # --- tiling WMs and anything without a settings daemon
    if de in WM_SESSIONS or de == "kde":
        sub = parts & {"gtk", "icons", "cursor", "fonts", "scheme"}
        if sub:
            acts.append(_settings_ini(rice, sub, "gtk-3.0"))
            acts.append(_settings_ini(rice, sub, "gtk-4.0"))
    if "cursor" in parts and cursor and de in WM_SESSIONS:
        acts.append(FileWrite(HOME / ".icons/default/index.theme",
                              f"[Icon Theme]\nName=Default\nComment=Default cursor (set by LinuxRicer)\nInherits={cursor}\n"))
        if de == "hyprland" and runner.which("hyprctl"):
            acts.append(Command(["hyprctl", "setcursor", cursor, str(csize)], "Apply cursor in Hyprland"))
    return acts


# --------------------------------------------------------------- wallpaper
class _Monitor(ctypes.Structure):
    _fields_ = [("name", ctypes.c_ulong), *((k, ctypes.c_int) for k in ("primary", "automatic", "noutput", "x", "y", "width", "height", "mwidth", "mheight")), ("outputs", ctypes.c_void_p)]


def _x11_monitors() -> list[str]:
    """What X11 calls the monitors: HDMI-1, where the kernel says HDMI-A-1. Xfce keeps a wallpaper for each of these names."""
    try:
        x, rr = ctypes.CDLL("libX11.so.6"), ctypes.CDLL("libXrandr.so.2")
        x.XOpenDisplay.restype, x.XDefaultRootWindow.restype, x.XGetAtomName.restype = ctypes.c_void_p, ctypes.c_ulong, ctypes.c_void_p
        rr.XRRGetMonitors.restype = ctypes.POINTER(_Monitor)
        d = ctypes.c_void_p(x.XOpenDisplay(None))
        if not d:
            return []
        try:
            n = ctypes.c_int()
            found = rr.XRRGetMonitors(d, ctypes.c_ulong(x.XDefaultRootWindow(d)), 1, ctypes.byref(n))
            return [ctypes.string_at(s).decode("utf-8", "replace") for i in range(n.value) if (s := x.XGetAtomName(d, ctypes.c_ulong(found[i].name)))]
        finally:
            x.XCloseDisplay(d)
    except (OSError, AttributeError):
        return []


def _monitor_names() -> list[str]:
    """Connected outputs by connector name (eDP-1, HDMI-A-1, Virtual-1...), from GDK when the
    app is running, else from X11 or the kernel's DRM status files. Read-only."""
    names: list[str] = []
    try:
        import gi
        gi.require_version("Gdk", "4.0")
        from gi.repository import Gdk
        disp = Gdk.Display.get_default()
        if disp is not None:
            mons = disp.get_monitors()
            for i in range(mons.get_n_items()):
                c = mons.get_item(i).get_connector()
                if c and c not in names:
                    names.append(c)
    except (ImportError, ValueError):
        pass
    if not names and os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY"):
        names = _x11_monitors()
    if not names:
        drm = Path("/sys/class/drm")
        for st in sorted(drm.glob("card*-*/status")) if drm.is_dir() else []:
            try:
                if st.read_text().strip() == "connected":
                    n = st.parent.name.split("-", 1)[1]
                    if n not in names:
                        names.append(n)
            except OSError:
                continue
    return names


def xfce_backdrop_props() -> list[str]:
    """Every last-image property xfdesktop may read: the ones that exist, plus one per connected
    monitor and workspace. A fresh Xfce has no property for the real monitor name yet, and
    xfdesktop ignores the legacy 'monitor0' one, so writing only existing keys changed nothing."""
    res = runner.run(["xfconf-query", "-c", "xfce4-desktop", "-l"], quiet=True)
    props = [p for p in res.out.split() if p.endswith("/last-image")] if res.ok else []
    count = xfconf_get("xfwm4", "/general/workspace_count")
    try:
        workspaces = max(1, min(int(count[0]) if count else 4, 32))
    except (ValueError, TypeError):
        workspaces = 4
    screens = sorted({p.split("/")[2] for p in props if p.startswith("/backdrop/screen")}) or ["screen0"]
    for mon in _monitor_names():
        for scr in screens:
            for w in range(workspaces):
                p = f"/backdrop/{scr}/monitor{mon}/workspace{w}/last-image"
                if p not in props:
                    props.append(p)
    if not props:
        props = [f"/backdrop/screen0/monitor0/workspace{w}/last-image" for w in range(workspaces)]
    return props


def _shown_wallpaper(tool: str) -> str:
    """The picture a wallpaper tool shows now, or "" when it can't tell."""
    found = None
    if tool in ("awww", "swww"):
        found = re.search(r"image: (/.+)", runner.run([tool, "query"], timeout=5, quiet=True).out)
    elif tool == "hyprpaper":
        found = re.search(r"[=:] ?(/.+)", runner.run(["hyprctl", "hyprpaper", "listactive"], timeout=5, quiet=True).out)
    elif tool == "feh":
        found = re.search(r"'(/[^']+)'", fsutil.read_text(HOME / ".fehbg") or "")
    elif tool == "nitrogen":
        found = re.search(r"^file=(/.+)$", fsutil.read_text(CONFIG / "nitrogen/bg-saved.cfg") or "", re.M)
    elif tool == "plasma":
        found = re.search(r"^Image=(?:file://)?(/.+)$",
                          fsutil.read_text(CONFIG / "plasma-org.kde.plasma.desktop-appletsrc") or "", re.M)
    elif tool == "swaybg":  # a running program: its picture is on its command line
        for d in Path("/proc").iterdir():
            try:
                argv = (d / "cmdline").read_bytes().decode("utf-8", "replace").split("\0") if d.name.isdigit() else []
            except OSError:
                continue
            if argv and Path(argv[0]).name == "swaybg" and any(a in ("-i", "--image") for a in argv[:-1]):
                return argv[next(i for i, a in enumerate(argv) if a in ("-i", "--image")) + 1]
    return found.group(1).strip() if found else ""


def _show(tool: str, make, path: str, label: str, optional: bool = False) -> Command:
    """The command that shows ``path``; ``make(path)`` gives its argv."""
    old = _shown_wallpaper(tool)
    return Command(make(path), label, optional=optional, rerun_on_restore=False, undo=make(old) if old else None,
                   keeps="" if old else "the new wallpaper on screen")


def composited() -> bool:
    """Is something drawing see-through windows on this X11 screen? Without it their empty parts are black."""
    try:
        x = ctypes.CDLL("libX11.so.6")
        x.XOpenDisplay.restype, x.XInternAtom.restype, x.XGetSelectionOwner.restype = ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong
        d = x.XOpenDisplay(None)
        if not d:
            return True  # not X11
        try:
            name = f"_NET_WM_CM_S{x.XDefaultScreen(ctypes.c_void_p(d))}".encode()
            return bool(x.XGetSelectionOwner(ctypes.c_void_p(d), ctypes.c_ulong(x.XInternAtom(ctypes.c_void_p(d), name, 0))))
        finally:
            x.XCloseDisplay(ctypes.c_void_p(d))
    except (OSError, AttributeError):
        return True


HYPR = CONFIG / "hypr"
HYPR_SHIPPED = Path("/usr/share/hypr")


def program_version(name: str) -> tuple[int, int]:
    """(0, 0): it doesn't say."""
    m = re.search(r"\bv?(\d+)\.(\d+)", runner.run([name, "--version"], timeout=5, quiet=True).out) if runner.which(name) else None
    return (int(m.group(1)), int(m.group(2))) if m else (0, 0)


def hypr_main() -> tuple[Path, bool]:
    """The main file Hyprland reads, and whether it is Lua. From 0.55 on a hyprland.lua hides hyprland.conf, and from
    0.57 on only that one is read. A new hyprland.lua is never put in front of a hyprland.conf of yours."""
    lua, conf = HYPR / "hyprland.lua", HYPR / "hyprland.conf"
    yours = (fsutil.read_text(conf) or "").strip()
    for block in ("theme", "sky"):
        yours = fsutil.remove_block(yours, block).strip()
    return (lua, True) if lua.exists() or (not yours and (HYPR_SHIPPED / lua.name).is_file()) else (conf, False)


def hypr_default(main: Path) -> str:
    """What Hyprland itself starts with: a file with nothing but our line would leave you without a single shortcut."""
    return next((t for n in (main.name, f"{main.name}.example") if (t := fsutil.read_text(HYPR_SHIPPED / n))), "")


def _hyprpaper(path: str) -> list[Action]:
    new = program_version("hyprpaper") >= (0, 8) or program_version("hyprpaper") == (0, 0)  # another way to write everything
    hp = HYPR / "hyprpaper.conf"
    text = fsutil.read_text(hp)
    acts: list[Action] = []
    if text is None or "preload" in text or "wallpaper" in text or not text.strip():
        body = f"wallpaper {{\n    monitor =\n    path = {path}\n    fit_mode = cover\n}}\nsplash = false" if new else \
            f"preload = {path}\nwallpaper = , {path}\nsplash = false"
        acts.append(FileWrite(hp, lambda old: fsutil.upsert_block(old, "wallpaper", body)))
    if not runner.which("hyprpaper"):
        return acts
    if not (runner.process_running("hyprpaper") and runner.which("hyprctl")):
        return acts + [Command(runner.staying(["hyprpaper"]), "Start hyprpaper", optional=True, rerun_on_restore=False, keeps="hyprpaper running")]
    if not new:
        acts.append(Command(["hyprctl", "hyprpaper", "preload", path], "Load wallpaper into hyprpaper",
                            optional=True, rerun_on_restore=False, keeps="the picture loaded in hyprpaper"))
    for mon in ("", *(_monitor_names() if new else ())):  # one without a name doesn't reach a screen that was named before
        acts.append(_show("hyprpaper", lambda p, mon=mon: ["hyprctl", "hyprpaper", "wallpaper", f"{mon},{p}"], path,
                          f"Set wallpaper with hyprpaper{' on ' + mon if mon else ''}", optional=True))
    return acts


def _wayland_wallpaper(de: str, path: str) -> list[Action]:
    """Hyprland and other wlroots compositors: awww (formerly swww), then swww, then hyprpaper,
    then swaybg. A daemon that is installed but not running is started (detached)."""
    acts: list[Action] = []
    for cli, daemon in (("awww", "awww-daemon"), ("swww", "swww-daemon")):
        if runner.which(cli) and runner.which(daemon):
            if not runner.process_running(daemon):
                acts.append(Command(runner.staying([daemon]), f"Start {daemon}", optional=True, rerun_on_restore=False,
                                    keeps="the wallpaper daemon running"))
                acts.append(Command(["sleep", "0.6"], "Wait for the wallpaper daemon", optional=True, rerun_on_restore=False,
                                    keeps="nothing behind"))
            acts.append(_show(cli, lambda p: [cli, "img", p, "--transition-type", "grow"], path, f"Set wallpaper with {cli}"))
            return acts
    if runner.which("hyprpaper") or de == "hyprland":
        acts += _hyprpaper(path)
        if runner.which("hyprpaper"):
            return acts
    if runner.which("swaybg"):
        stop = ["pkill", "-u", str(os.getuid()), "-x", "swaybg"]
        start = _show("swaybg", lambda p: runner.staying(["swaybg", "-m", "fill", "-i", p]), path, "Set wallpaper with swaybg")
        if runner.process_running("swaybg"):
            acts.append(Command(stop, "Stop old swaybg", optional=True, rerun_on_restore=False, keeps="nothing behind"))
        acts.append(start)
        if start.undo:  # undo runs backwards: first stop ours, then show the old picture
            acts.append(Command(["true"], "Ready", optional=True, rerun_on_restore=False, undo=stop))
    return acts


def wallpaper_tools_missing(env: E.Environment) -> str:
    """A hint when nothing on this system can set a wallpaper, else ''."""
    if env.desktop in ("hyprland",) or (env.is_wayland and env.desktop in ("unknown", "niri", "river", "wayfire", "labwc")):
        if not any(runner.which(b) for b in ("awww", "swww", "hyprpaper", "swaybg")):
            return "No wallpaper tool found. Install awww (formerly swww), hyprpaper or swaybg from your repositories."
    if env.desktop in ("i3", "openbox", "bspwm", "awesome", "qtile") and not (runner.which("feh") or runner.which("nitrogen")):
        return "No wallpaper tool found. Install feh or nitrogen."
    return ""


def wallpaper_actions(env: E.Environment, path: str, mode: str = "zoom") -> list[Action]:
    acts: list[Action] = []
    uri = Path(path).resolve().as_uri()
    de = env.desktop
    if E.has_key("org.gnome.desktop.background", "picture-uri") and de not in ("cinnamon", "mate", "xfce"):
        acts.append(GSet("org.gnome.desktop.background", "picture-uri", gv(uri)))
        acts += _gs("org.gnome.desktop.background", "picture-uri-dark", gv(uri))
        acts.append(GSet("org.gnome.desktop.background", "picture-options", gv(mode)))
    if de == "xfce" or env.is_de("xfce"):
        style = {"zoom": "5", "scaled": "4", "centered": "1", "stretched": "3", "spanned": "6"}.get(mode, "5")
        for p in xfce_backdrop_props():
            acts.append(Xfconf("xfce4-desktop", p, [("string", path)]))
            acts.append(Xfconf("xfce4-desktop", p.rsplit("/", 1)[0] + "/image-style", [("int", style)]))
        if runner.process_running("xfdesktop"):
            acts.append(Command(["xfdesktop", "--reload"], "Reload the Xfce desktop", optional=True, rerun_on_restore=True))
    if de == "cinnamon":
        acts += _gs("org.cinnamon.desktop.background", "picture-uri", gv(uri))
        acts += _gs("org.cinnamon.desktop.background", "picture-options", gv(mode))
    if de == "mate":
        acts += _gs("org.mate.background", "picture-filename", gv(path))
        acts += _gs("org.mate.background", "picture-options", gv(mode))
    if de == "kde" and runner.which("plasma-apply-wallpaperimage"):
        acts.append(_show("plasma", lambda p: ["plasma-apply-wallpaperimage", p], path, "Apply Plasma wallpaper"))
    if de == "cosmic":
        ron = ("(\n    output: \"all\",\n    source: Path(" + json.dumps(path) + "),\n    filter_by_theme: true,\n"
               "    rotation_frequency: 300,\n    filter_method: Lanczos,\n    scaling_mode: Zoom,\n"
               "    sampling_method: Alphanumeric,\n)")
        acts.append(_cosmic_file("com.system76.CosmicBackground/v1/all", ron))
        acts.append(_cosmic_file("com.system76.CosmicBackground/v1/same-on-all", "true"))
    if de == "hyprland" or (env.is_wayland and de in ("unknown", "niri", "river", "wayfire", "labwc")):
        acts += _wayland_wallpaper(de, path)
    if de == "sway":
        acts.append(_show("swaybg", lambda p: ["swaymsg", "output", "*", "bg", p, "fill"], path, "Set Sway wallpaper"))
        cfg = CONFIG / "sway/config"
        if cfg.exists():
            acts.append(FileWrite(cfg, lambda old: fsutil.upsert_block(old, "wallpaper", f'output * bg "{path}" fill')))
    if de in ("i3", "openbox", "bspwm", "awesome", "qtile") or (de == "unknown" and env.session == "x11"):
        if runner.which("feh"):
            acts.append(_show("feh", lambda p: ["feh", "--bg-fill", p], path, "Set wallpaper with feh"))
        elif runner.which("nitrogen"):
            acts.append(_show("nitrogen", lambda p: ["nitrogen", "--set-zoom-fill", "--save", p], path,
                              "Set wallpaper with nitrogen"))
    return acts


# ------------------------------------------------------------ read current
def current(env: E.Environment) -> dict[str, str]:
    out = {"gtk_theme": "", "icon_theme": "", "cursor_theme": "", "font": "", "mono_font": "", "wallpaper": "",
           "color_scheme": ""}

    def g(schema: str, key: str) -> str:
        if not E.has_key(schema, key):
            return ""
        v = gsettings_get(schema, key) or ""
        return v.strip("'")

    if env.desktop == "xfce":
        def x(ch: str, prop: str) -> str:
            v = xfconf_get(ch, prop)
            return v[0] if v else ""
        out.update(gtk_theme=x("xsettings", "/Net/ThemeName"), icon_theme=x("xsettings", "/Net/IconThemeName"),
                   cursor_theme=x("xsettings", "/Gtk/CursorThemeName"), font=x("xsettings", "/Gtk/FontName"),
                   mono_font=x("xsettings", "/Gtk/MonospaceFontName"))
        res = runner.run(["xfconf-query", "-c", "xfce4-desktop", "-l"], quiet=True)
        for p in res.out.split():
            if p.endswith("/last-image"):
                out["wallpaper"] = x("xfce4-desktop", p)
                break
    elif env.desktop == "cinnamon":
        ci = "org.cinnamon.desktop.interface"
        out.update(gtk_theme=g(ci, "gtk-theme"), icon_theme=g(ci, "icon-theme"), cursor_theme=g(ci, "cursor-theme"),
                   font=g(ci, "font-name"), mono_font=g(GNOME_IFACE, "monospace-font-name"),
                   wallpaper=g("org.cinnamon.desktop.background", "picture-uri"))
    elif env.desktop == "mate":
        mi = "org.mate.interface"
        out.update(gtk_theme=g(mi, "gtk-theme"), icon_theme=g(mi, "icon-theme"),
                   cursor_theme=g("org.mate.peripherals-mouse", "cursor-theme"), font=g(mi, "font-name"),
                   mono_font=g(mi, "monospace-font-name"), wallpaper=g("org.mate.background", "picture-filename"))
    else:
        out.update(gtk_theme=g(GNOME_IFACE, "gtk-theme"), icon_theme=g(GNOME_IFACE, "icon-theme"),
                   cursor_theme=g(GNOME_IFACE, "cursor-theme"), font=g(GNOME_IFACE, "font-name"),
                   mono_font=g(GNOME_IFACE, "monospace-font-name"),
                   wallpaper=g("org.gnome.desktop.background", "picture-uri"), color_scheme=g(GNOME_IFACE, "color-scheme"))
    wp = out["wallpaper"]
    if wp.startswith("file://"):
        from urllib.parse import unquote, urlparse
        out["wallpaper"] = unquote(urlparse(wp).path)
    return out
