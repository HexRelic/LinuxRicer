"""A rice, ready to draw: its colours, sizes and fonts, and what each app would do with it."""

from __future__ import annotations

import json
import struct
from pathlib import Path
from typing import Any

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

from .. import modules as M  # noqa: E402
from ..core import color as C  # noqa: E402
from ..core.state import DRAWN, Rice  # noqa: E402
from ..core.themes import ours  # noqa: E402
from ..engine import look, planner  # noqa: E402
from ..modules import system  # noqa: E402
from ..modules.base import Context  # noqa: E402
from . import appicons  # noqa: E402

# Several apps can play one part on the desktop. The monitor shows the first one that is here and gets the rice.
PARTS = {
    "terminal": ("kitty", "ghostty", "alacritty", "wezterm", "foot", "ptyxis", "konsole", "tilix", "gnome_terminal", "xfce_terminal"),
    "editor": ("vscode", "zed", "neovim", "vim", "sourceview"),
    "bar": ("openbar", "waybar", "polybar", "xfce_panel", "gnome_shell"),
    "dock": ("dash_to_dock", "plank", "xfce_panel"),
}
BUTTONS_LEFT = ("close,minimize,maximize:",)


def five(p) -> list[str]:
    """The colours of the bowl: the accents, then the terminal colours furthest from what is in it already."""
    out, pool = [p.accent, p.accent2], list(p.ansi[1:7])

    def far(a: str, b: str) -> int:
        return sum((x - y) ** 2 for x, y in zip(C.to_rgb(a), C.to_rgb(b)))
    while len(out) < 5:
        best = max(pool, key=lambda c: min(far(c, o) for o in out))
        pool.remove(best)
        out.append(best)
    return out


class Skin:
    def __init__(self, rice: Rice, app=None) -> None:
        self.rice, self.app = rice, app
        p = self.p = rice.palette
        self.dark = p.dark
        a = p.ansi
        self.c: dict[str, str] = {
            "bg": p.bg, "bg2": p.bg_alt, "sf": p.surface, "bd": p.border, "fg": p.fg, "mu": p.muted, "ac": p.accent,
            "ac2": p.accent2, "cur": p.cursor, "sel": C.tinted(p.selection, p.bg, p.fg), "bk": a[0], "rd": a[1], "gn": a[2], "yw": a[3], "bl": a[4],
            "mg": a[5], "cy": a[6], "wh": a[7]}
        s, f, d = rice.style, rice.fonts, rice.desktop
        self.rad, self.gap, self.bw, self.op = s["radius"], s["gap"], s["border"], s["opacity"]
        self.blur, self.shadows, self.flavor, self.symbols = s["blur"], s["shadows"], s["flavor"], s["nerd_font"]
        self.dock = s["dock_icons"] / 48
        self.font = {k: f"{f[k]}, {'monospace' if k == 'mono' else 'sans-serif'}" for k in ("ui", "mono", "title", "doc")}  # may be missing here
        scale = d.get("text_scale", 1.0)
        self.size = {"ui": f["ui_size"] / 11 * scale, "mono": f["mono_size"] / 11, "title": f["title_size"] / 11 * scale,
                     "doc": f["doc_size"] / 11 * scale}
        self.buttons_left = d.get("button_layout", "").endswith(":")
        self.buttons = 1 if d.get("button_layout", "") in (":close", "appmenu:close") else 3
        want = s.get("sky", "none")  # shown only where it is switched on and can be shown
        self.sky = want if want != "none" and app is not None and self.here("sky") and self.ticked("sky") else ""
        self.wall: Gdk.Paintable | None = None  # set by whoever draws, as soon as it is there
        self._opts: dict[str, dict[str, Any]] = {}

    @property
    def key(self) -> str:
        """Two skins with the same key look the same."""
        off = sorted(m for m in ("icon_recolor", "cursor_theme_gen", "drawn_icons") if not self.ticked(m))
        drawn = self.flavor in DRAWN and appicons.ready(self.flavor, self.p)
        return json.dumps([look.essence(self.rice.to_dict()), self.rice.name, self.sky, off, [self.part(k) for k in PARTS], drawn], sort_keys=True)

    # ------------------------------------------------------------------ apps
    def opt(self, mid: str, key: str) -> Any:
        """The value of an app's option: what was chosen, or what the rice or the app itself asks for."""
        if mid not in self._opts:
            m = M.get(mid)
            self._opts[mid] = {} if m is None else Context(self.rice, getattr(self.app, "env", None), m, None).o
        return self._opts[mid].get(key)

    def here(self, mid: str) -> bool:
        got = self.app.detections.get(mid) if self.app is not None else None
        return bool(got and got.installed and self.app.relevant(M.get(mid)))

    def ticked(self, mid: str) -> bool:
        return self.app is None or self.app.module_on(M.get(mid))

    def part(self, name: str) -> str:
        """Which app plays the terminal, the editor, the bar or the dock."""
        known = [m for m in PARTS[name] if self.here(m)]
        if known or self.app is None:
            return next((m for m in known if self.ticked(m)), known[0] if known else PARTS[name][0])
        # none was found, or nobody has looked yet: the one that belongs to this desktop
        fits = [m for m in map(M.get, PARTS[name]) if m is not None and planner.relevant(m, self.app.env)]
        return next((m.id for m in fits if m.desktops), fits[0].id if fits else PARTS[name][0])

    # ---------------------------------------------------------------- themes
    def icon(self, name: str) -> Gdk.Paintable | None:
        """An icon of the icon theme in this rice. None: folders are drawn in the accent colour instead."""
        theme = self.rice.desktop.get("icon_theme")
        if not theme or (self.app is not None and self.here("icon_recolor") and self.ticked("icon_recolor")):
            return None
        if ours(theme) and self.app is not None and self.ticked("drawn_icons"):  # from a drawn rice before this one: yours come back
            theme = _base(theme)
        return themed_icon(theme, name) if theme else None

    def gtk(self) -> dict[str, str]:
        """Colours of the ready-made GTK theme in this rice, or nothing when apps take the rice's own."""
        name = self.rice.desktop.get("gtk_theme")
        if not name or ours(name) or (self.app is not None and self.here("gtk_theme") and self.ticked("gtk_theme")):
            return {}  # LinuxRicer's own theme still has the colours of the last apply: it is made again from this rice
        return gtk_colours(name, self.dark)

    def cursor(self) -> str:
        """Name of the pointer theme, when one was chosen and none is drawn from the palette."""
        if self.app is not None and self.here("cursor_theme_gen") and self.ticked("cursor_theme_gen"):
            return ""
        return self.rice.desktop.get("cursor_theme") or ""


_THEMES: dict[str, Gtk.IconTheme] = {}
_BASES: dict[str, str] = {}


def _base(name: str) -> str:
    if name not in _BASES:
        _BASES[name] = system.yours(name)
    return _BASES[name]


def icon_theme(name: str) -> Gtk.IconTheme:
    if name not in _THEMES:
        t = Gtk.IconTheme()
        from ..core import themes
        own = [str(d) for d, _user in themes._icon_dirs()]
        rest = [p for p in Gtk.IconTheme.get_for_display(Gdk.Display.get_default()).get_search_path() if p not in own]
        t.set_search_path(own + rest)
        here = any((Path(p) / name / "index.theme").is_file() for p in own + rest)
        t.set_theme_name(name if here else "Adwaita")  # GTK 4.18 doesn't look anywhere else for one that is not installed
        _THEMES[name] = t
    return _THEMES[name]


def themed_icon(theme: str, name: str, size: int = 64) -> Gdk.Paintable:
    return icon_theme(theme).lookup_icon(name, ["folder"] if name == "folder" else None, size, 1, Gtk.TextDirection.NONE, 0)


def forget_themes() -> None:
    _THEMES.clear()
    _BASES.clear()
    _GTK.clear()
    _POINTERS.clear()


_GTK: dict[tuple[str, bool], dict[str, str]] = {}


def gtk_colours(name: str, dark: bool) -> dict[str, str]:
    """{"bg", "bg2", "fg", "ac"} of an installed GTK theme, or {} when it can't be read."""
    if (name, dark) not in _GTK:
        from .app_themes import system_colors
        got = system_colors(name, dark) if not name.lower().startswith(("adwaita", "default", "highcontrast")) else {}
        out = {}
        if got:
            for k, keys in (("bg", ("view_bg_color", "window_bg_color")), ("bg2", ("sidebar_bg_color", "window_bg_color")),
                            ("fg", ("window_fg_color",)), ("ac", ("accent_bg_color", "accent_color"))):
                out[k] = next((got[x] for x in keys if C.is_hex(got.get(x))), "")
        elif name.lower().startswith(("adwaita", "default")):
            out = {"bg": "#1d1d20", "bg2": "#2e2e32", "fg": "#ffffff", "ac": "#3584e4"} if dark or "dark" in name.lower() else \
                  {"bg": "#ffffff", "bg2": "#ebebed", "fg": "#2e3436", "ac": "#3584e4"}
        _GTK[(name, dark)] = out if all(out.get(k) for k in ("bg", "bg2", "fg", "ac")) else {}
    return _GTK[(name, dark)]


# ----------------------------------------------------------------- pointers
_POINTERS: dict[str, Gdk.Texture | None] = {}


def pointer_picture(name: str) -> Gdk.Texture | None:
    """The arrow of an installed pointer theme."""
    if name not in _POINTERS:
        from ..core import themes
        folder = next((d / name for d, _user in themes._icon_dirs() if (d / name / "cursors").is_dir()), None)
        _POINTERS[name] = xcursor_texture(folder) if folder else None
    return _POINTERS[name]


def pointer(name: str) -> Gdk.Cursor | None:
    tex = pointer_picture(name)
    return Gdk.Cursor.new_from_texture(tex, 4, 4, None) if tex is not None else None


def xcursor_texture(theme_dir: Path, size: int = 32) -> Gdk.Texture | None:
    """Minimal Xcursor reader (local file, bounded) for previews."""
    for name in ("left_ptr", "default", "arrow"):
        p = theme_dir / "cursors" / name
        try:
            if p.is_symlink():
                p = p.resolve()
            if not p.is_file() or p.stat().st_size > 4 * 1024 * 1024:
                continue
            data = p.read_bytes()
        except OSError:
            continue
        if data[:4] != b"Xcur":
            continue
        try:
            _hdr, _ver, ntoc = struct.unpack_from("<III", data, 4)
            best = None
            for i in range(min(ntoc, 256)):
                typ, sub, pos = struct.unpack_from("<III", data, 16 + i * 12)
                if typ == 0xFFFD0002:
                    if best is None or abs(sub - size) < abs(best[0] - size):
                        best = (sub, pos)
            if best is None:
                continue
            pos = best[1]
            _h, _t, _s, _v, w, h, _xh, _yh, _d = struct.unpack_from("<IIIIIIIII", data, pos)
            if w > 512 or h > 512:
                continue
            px = data[pos + 36: pos + 36 + w * h * 4]
            if len(px) < w * h * 4:
                continue
            return Gdk.MemoryTexture.new(w, h, Gdk.MemoryFormat.B8G8R8A8_PREMULTIPLIED, GLib.Bytes.new(px), w * 4)
        except struct.error:
            continue
    return None
