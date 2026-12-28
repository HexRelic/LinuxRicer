"""Generated icon and cursor themes, and boot-time theming (GRUB, Plymouth).

* Icon themes: your icon theme with its folder icons recoloured to the accent
  (installed as 'LinuxRicer-Icons'), or the folders and files of a drawn rice
  ('LinuxRicer-Fumetti' and so on). Both inherit everything else from yours.
* Cursor theme: a complete Xcursor theme drawn with Cairo in your palette.
* GRUB and Plymouth write system files: they need the 'system changes' setting
  and your password, are off by default, and are backed up like everything else.
"""

from __future__ import annotations

import configparser
import io
import json
import math
import re
import struct
from functools import lru_cache
from pathlib import Path

import cairo

from ..core import color as C
from ..core import desktop as D
from ..core import refresh, runner
from ..core.actions import Command, FileWrite, Plan, SystemFile
from ..core.palette import Palette
from ..core.paths import CONFIG, DATA, HOME
from ..core.state import DRAWN, Rice
from .base import Context, Detection, Module, Option
from .drawn import CHOICES, by_look
from .drawn import apps as drawn_apps, icons as drawn_icons

ICON_THEME = "LinuxRicer-Icons"
DRAWN_THEMES = {k: f"LinuxRicer-{k.capitalize()}" for k in DRAWN}
CURSOR_THEME = "LinuxRicer-Cursors"
HICOLOR = DATA / "icons/hicolor"  # where every icon theme looks last


# ------------------------------------------------------------------ icons
def _icon_theme_dir(name: str) -> Path | None:
    for base in (DATA / "icons", HOME / ".icons", Path("/usr/local/share/icons"), Path("/usr/share/icons")):
        if (base / name / "index.theme").is_file():
            return base / name
    return None


def yours(name: str) -> str:
    """The icon theme under the ones LinuxRicer made: those inherit from it."""
    for _ in range(4):
        if name != ICON_THEME and name not in DRAWN_THEMES.values():
            return name
        base = _icon_theme_dir(name)
        text = (base / "index.theme").read_text(encoding="utf-8", errors="replace") if base else ""
        m = re.search(r"^Inherits=([^,\n]+)", text, re.M)
        name = m.group(1).strip() if m else ""
    return ""


def _made_here() -> Detection:
    """For what LinuxRicer draws itself: there is no program to look for."""
    return Detection(True, ["native"])


FOLDER_NAMES = {"folder", "folder-open", "folder-documents", "folder-download", "folder-downloads", "folder-music",
                "folder-pictures", "folder-images", "folder-videos", "folder-video", "folder-templates",
                "folder-publicshare", "folder-public", "folder-desktop", "folder-remote", "folder-home",
                "user-home", "user-desktop", "folder-drag-accept", "folder-git", "folder-projects", "folder-recent",
                "network-workgroup", "user-bookmarks", "folder-documents-open", "folder-download-open"}
HEX = re.compile(r"#([0-9a-fA-F]{6})\b")


def recolor_svg(svg: str, accent: str) -> str:
    """Move every saturated colour onto the accent's hue (and roughly its saturation),
    keeping each colour's own lightness, so shading and highlights survive.
    Greys, whites and blacks (glyphs, outlines) are left alone."""
    ah, _al, as_ = C.to_hls(accent)

    def rep(m: re.Match) -> str:
        h, l, s = C.to_hls("#" + m.group(1))
        if s < 0.18 or l < 0.08 or l > 0.95:
            return m.group(0)
        return C.from_hls(ah, l, min(1.0, 0.25 * s + 0.75 * as_))
    return HEX.sub(rep, svg)


def recolored_icon_files(base: Path, accent: str, out: Path) -> tuple[dict[Path, bytes], list[str]]:
    files: dict[Path, bytes] = {}
    dirs: list[str] = []
    for f in sorted(base.rglob("*.svg")):
        if f.stem not in FOLDER_NAMES or "symbolic" in f.parts[-2]:
            continue
        try:
            text = f.resolve().read_text(encoding="utf-8")  # follows Papirus' folder.svg -> folder-blue.svg links
        except (OSError, UnicodeDecodeError):
            continue
        if len(text) > 400_000:
            continue
        rel = f.relative_to(base)
        files[out / rel] = recolor_svg(text, accent).encode("utf-8")
        d = str(rel.parent)
        if d not in dirs:
            dirs.append(d)
    return files, dirs


def icon_index(base_name: str, base_dir: Path, dirs: list[str]) -> str:
    cp = configparser.ConfigParser(strict=False, interpolation=None)
    cp.optionxform = str  # keep key case
    try:
        cp.read(base_dir / "index.theme", encoding="utf-8")
    except (configparser.Error, UnicodeDecodeError):
        pass
    inherits = [base_name] + [x for x in cp.get("Icon Theme", "Inherits", fallback="hicolor").split(",") if x]
    lines = ["[Icon Theme]", f"Name={ICON_THEME}", f"Comment={base_name} with folders in your accent (LinuxRicer)",
             "Inherits=" + ",".join(dict.fromkeys(inherits + ["hicolor"])), "FollowsColorScheme=true", "Directories=" + ",".join(dirs), ""]
    for d in dirs:
        lines.append(f"[{d}]")
        if cp.has_section(d):
            for k, v in cp.items(d):
                lines.append(f"{k}={v}")
        else:
            m = re.search(r"(\d+)", d)
            lines += [f"Size={m.group(1) if m else 48}", "Context=Places", "Type=Scalable" if "scalable" in d else "Type=Fixed"]
            if "scalable" in d:
                lines += ["MinSize=8", "MaxSize=512"]
        lines.append("")
    return "\n".join(lines)


class DrawnIcons(Module):
    id = "drawn_icons"
    name = "Icons of the rice"
    category = "desktop"
    icon = "lr-folder-symbolic"
    description = ("Folders, files and apps as a drawn rice draws them: Fumetti, Cartoon, Anime, Shadow puppets or Fireworks, in its colours. Every app "
                   "you have is drawn from its own logo. With any other rice your own icons come back.")
    options = [Option("look", "Drawn as", "choice", by_look("none"), choices=[("none", "My icon theme"), *CHOICES],
                      subtitle="Follows the character of the rice"),
               Option("apps", "App icons too", "bool", True, subtitle="Off keeps the app icons of your icon theme")]
    apply_note = "An app you install later gets its icon the next time you apply. Kitty shows its new one after you close all its windows."

    def detect(self, env) -> Detection:
        return _made_here()

    def plan(self, ctx: Context) -> Plan:
        plan, look, names = Plan("Icons of the rice"), ctx.o["look"], []
        now = D.current(ctx.env).get("icon_theme") or ""
        base = yours(ctx.rice.desktop.get("icon_theme") or "") or yours(now)
        r2 = Rice()
        r2.palette, r2.fonts = ctx.rice.palette, ctx.rice.fonts
        if look in DRAWN:
            name = DRAWN_THEMES[look]
            out = DATA / "icons" / name
            own = drawn_apps.with_pictures() if ctx.o["apps"] else []
            files = drawn_icons.files(look, ctx.p) | (drawn_apps.files(look, ctx.p, base, pictures=own) if ctx.o["apps"] else {})
            for a in own:
                was = drawn_apps.original(a) if f"apps/{a.name}.png" in files else None
                if was is not None:
                    names.append(HICOLOR / was[0])
                    plan.add(FileWrite(names[-1], was[1]), FileWrite(a.file, drawn_apps.renamed(a.name), "icon by name"))
            if ctx.env.is_de("kde", "lxqt") or D.qt_tools() or D.kde_programs():
                files = drawn_icons.for_qt(files)
            files["index.theme"] = drawn_icons.index(name, ",".join(dict.fromkeys(x for x in (base, "Adwaita", "hicolor") if x)), ctx.o["apps"])
            for rel, data in files.items():
                plan.add(FileWrite(out / rel, data))
            if names and ctx.reload and (HICOLOR / "icon-theme.cache").is_file():  # else its old list of icons counts
                tool = next((t for t in ("gtk-update-icon-cache", "gtk4-update-icon-cache") if runner.which(t)), None)
                if tool:
                    plan.add(Command([tool, "-q", "-f", "-t", str(HICOLOR)], "Add the icons to your list of icons", optional=True, only_if_changed=tuple(names)))
            r2.desktop = dict(ctx.rice.desktop, icon_theme=name)
            plan.add(*D.appearance_actions(ctx.env, r2, {"icons"}))
            if ctx.reload:
                plan.add(refresh.command("icons", *(out / rel for rel in files)))
        elif now in DRAWN_THEMES.values() and base:  # the rice before this one was a drawn one
            r2.desktop = dict(ctx.rice.desktop, icon_theme=base)
            plan.add(*D.appearance_actions(ctx.env, r2, {"icons"}))
        home = CONFIG / "kitty"
        if home.is_dir() or runner.which("kitty"):
            drawn = files.get("apps/kitty.png") if look in DRAWN else None
            plan.add(*(FileWrite(home / n, data) for n, data in drawn_apps.kitty_window(home, drawn, base).items()))
        return plan


class IconRecolor(Module):
    id = "icon_recolor"
    rice_default = False
    name = "Folder icons in your accent"
    category = "desktop"
    icon = "lr-folder-symbolic"
    description = ("Recolours the folder icons of your icon theme (Papirus, Tela, Adwaita, …) to your accent and "
                   "installs them as 'LinuxRicer-Icons', which inherits everything else from your theme.")
    options = [Option("base", "Icon theme to recolour", "text", "", subtitle="Empty = the icon theme in your rice, or the "
                      "current one"),
               Option("apply", "Use it now", "bool", True)]
    apply_note = "File managers pick up new icons after a restart."

    def detect(self, env) -> Detection:
        return _made_here()

    def plan(self, ctx: Context) -> Plan:
        plan = Plan("Folder icons")
        base_name = yours(ctx.o["base"] or ctx.rice.desktop.get("icon_theme") or D.current(ctx.env).get("icon_theme") or "")
        base = _icon_theme_dir(base_name) if base_name else None
        if base is None:
            plan.notes.append("Choose an installed icon theme first (Look, Themes, Icons).")
            return plan
        if ctx.style.get("flavor") in DRAWN and "drawn_icons" in ctx.also:
            plan.notes.append("This rice draws its own folders, so yours are not recoloured.")
            return plan
        out = DATA / "icons" / ICON_THEME
        files, dirs = recolored_icon_files(base, ctx.c["accent"], out)
        if not files:
            plan.notes.append(f"'{base_name}' has no recolourable folder icons (only symbolic or PNG ones).")
            return plan
        for p, data in files.items():
            plan.add(FileWrite(p, data))
        plan.add(FileWrite(out / "index.theme", icon_index(base_name, base, dirs)))
        plan.notes.append(f"{len(files)} folder icons from {base_name}, recoloured to {ctx.c['accent']}.")
        if ctx.o["apply"]:
            r2 = Rice()
            r2.palette, r2.fonts = ctx.rice.palette, ctx.rice.fonts
            r2.desktop = dict(ctx.rice.desktop, icon_theme=ICON_THEME)
            plan.add(*D.appearance_actions(ctx.env, r2, {"icons"}))
            if ctx.reload:
                plan.add(refresh.command("icons", *files))
        return plan


# ---------------------------------------------------------------- cursors
XC_IMAGE = 0xFFFD0002


def xcursor(frames: list[tuple[int, cairo.ImageSurface, int, int, int]]) -> bytes:
    """Encode Xcursor: frames = (nominal size, ARGB32 surface, hotspot x, y, delay ms)."""
    header = struct.pack("<4sIII", b"Xcur", 16, 0x10000, len(frames))
    toc, chunks = b"", b""
    pos = 16 + 12 * len(frames)
    for nominal, surf, hx, hy, delay in frames:
        surf.flush()
        w, h, stride = surf.get_width(), surf.get_height(), surf.get_stride()
        data = bytes(surf.get_data())
        pixels = b"".join(data[y * stride:y * stride + w * 4] for y in range(h))
        chunk = struct.pack("<IIIIIIIII", 36, XC_IMAGE, nominal, 1, w, h, hx, hy, delay) + pixels
        toc += struct.pack("<III", XC_IMAGE, nominal, pos)
        pos += len(chunk)
        chunks += chunk
    return header + toc + chunks


def _rgb(cr, hex_, a=1.0):
    cr.set_source_rgba(*C.to_rgbf(hex_), a)


def _arrow(cr, s, fill, line, accent):
    cr.move_to(0.12 * s, 0.06 * s)
    for x, y in ((0.12, 0.80), (0.31, 0.62), (0.45, 0.93), (0.58, 0.87), (0.44, 0.57), (0.70, 0.57)):
        cr.line_to(x * s, y * s)
    cr.close_path()
    _rgb(cr, fill)
    cr.fill_preserve()
    cr.set_line_width(max(1.0, s / 22))
    cr.set_line_join(cairo.LINE_JOIN_ROUND)
    _rgb(cr, line)
    cr.stroke()
    _rgb(cr, accent)
    cr.arc(0.18 * s, 0.17 * s, s / 16, 0, math.tau)
    cr.fill()


def _hand(cr, s, fill, line, accent, grab=False, open_=False):
    """Pointing / open / closed hand built from round-capped strokes: outline pass, then fill pass."""
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.set_line_join(cairo.LINE_JOIN_ROUND)
    fw = 0.12 * s  # finger width
    if grab:
        fingers = [(0.40, 0.42), (0.52, 0.40), (0.64, 0.42), (0.76, 0.46)]
        thumb = ((0.30, 0.62), (0.22, 0.52))
    elif open_:
        fingers = [(0.38, 0.16), (0.51, 0.10), (0.64, 0.14), (0.77, 0.24)]
        thumb = ((0.30, 0.66), (0.14, 0.46))
    else:
        fingers = [(0.38, 0.10), (0.52, 0.38), (0.64, 0.40), (0.76, 0.44)]
        thumb = ((0.30, 0.66), (0.18, 0.54))
    for width, col in ((fw + s / 11, line), (fw, fill)):
        cr.set_line_width(width)
        _rgb(cr, col)
        for x, top in fingers:
            cr.move_to(x * s, top * s)
            cr.line_to(x * s, 0.62 * s)
        cr.move_to(*(v * s for v in thumb[0]))
        cr.line_to(*(v * s for v in thumb[1]))
        cr.stroke()
        # palm
        cr.set_line_width(width)
        cr.move_to(0.40 * s, 0.70 * s)
        cr.line_to(0.70 * s, 0.70 * s)
        cr.line_to(0.66 * s, 0.84 * s)
        cr.line_to(0.44 * s, 0.84 * s)
        cr.close_path()
        cr.fill_preserve()
        cr.stroke()
    _rgb(cr, accent)
    cr.set_line_width(max(1.5, s / 16))
    cr.move_to(0.46 * s, 0.86 * s)
    cr.line_to(0.64 * s, 0.86 * s)
    cr.stroke()


def _ibeam(cr, s, fill, line, accent):
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    for width, col in ((s / 7, line), (s / 14, fill)):
        cr.set_line_width(width)
        _rgb(cr, col)
        cr.move_to(0.5 * s, 0.15 * s)
        cr.line_to(0.5 * s, 0.85 * s)
        for y in (0.15, 0.85):
            cr.move_to(0.36 * s, y * s)
            cr.line_to(0.64 * s, y * s)
        cr.stroke()


def _cross(cr, s, fill, line, accent):
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    for width, col in ((s / 8, line), (s / 18, fill)):
        cr.set_line_width(width)
        _rgb(cr, col)
        for a, b in (((0.5, 0.08), (0.5, 0.40)), ((0.5, 0.60), (0.5, 0.92)), ((0.08, 0.5), (0.40, 0.5)),
                     ((0.60, 0.5), (0.92, 0.5))):
            cr.move_to(a[0] * s, a[1] * s)
            cr.line_to(b[0] * s, b[1] * s)
        cr.stroke()
    _rgb(cr, accent)
    cr.arc(0.5 * s, 0.5 * s, s / 16, 0, math.tau)
    cr.fill()


def _resize(cr, s, fill, line, accent, angle):
    cr.save()
    cr.translate(s / 2, s / 2)
    cr.rotate(angle)
    pts = [(-0.42, 0), (-0.22, -0.18), (-0.22, -0.07), (0.22, -0.07), (0.22, -0.18), (0.42, 0), (0.22, 0.18),
           (0.22, 0.07), (-0.22, 0.07), (-0.22, 0.18)]
    cr.move_to(pts[0][0] * s, pts[0][1] * s)
    for x, y in pts[1:]:
        cr.line_to(x * s, y * s)
    cr.close_path()
    _rgb(cr, fill)
    cr.fill_preserve()
    cr.set_line_width(max(1.0, s / 24))
    _rgb(cr, line)
    cr.stroke()
    cr.restore()


def _move(cr, s, fill, line, accent):
    _resize(cr, s, fill, line, accent, 0)
    _resize(cr, s, fill, line, accent, math.pi / 2)
    _rgb(cr, accent)
    cr.arc(0.5 * s, 0.5 * s, s / 14, 0, math.tau)
    cr.fill()


def _forbidden(cr, s, fill, line, accent, red):
    _arrow(cr, s * 0.8, fill, line, accent)
    cr.set_line_width(s / 12)
    _rgb(cr, red)
    cr.arc(0.70 * s, 0.70 * s, 0.2 * s, 0, math.tau)
    cr.stroke()
    cr.move_to(0.56 * s, 0.84 * s)
    cr.line_to(0.84 * s, 0.56 * s)
    cr.stroke()


def _help(cr, s, fill, line, accent):
    _arrow(cr, s * 0.8, fill, line, accent)
    _rgb(cr, accent)
    cr.arc(0.74 * s, 0.72 * s, 0.2 * s, 0, math.tau)
    cr.fill()
    cr.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    cr.set_font_size(0.3 * s)
    _rgb(cr, line)
    cr.move_to(0.66 * s, 0.82 * s)
    cr.show_text("?")


def _spinner(cr, s, fill, line, accent, phase, with_arrow):
    if with_arrow:
        _arrow(cr, s * 0.8, fill, line, accent)
    cx, cy, r = (0.72 * s, 0.72 * s, 0.17 * s) if with_arrow else (0.5 * s, 0.5 * s, 0.32 * s)
    cr.set_line_width(max(2.0, r / 2.6))
    _rgb(cr, line, 0.85)
    cr.arc(cx, cy, r, 0, math.tau)
    cr.stroke()
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.set_line_width(max(1.5, r / 3.5))
    _rgb(cr, accent)
    cr.arc(cx, cy, r, phase, phase + math.pi * 1.2)
    cr.stroke()


SHAPES = {  # name: (painter, hotspot fraction)
    "default": ("arrow", (0.12, 0.06)), "pointer": ("hand", (0.38, 0.06)), "text": ("ibeam", (0.5, 0.5)),
    "crosshair": ("cross", (0.5, 0.5)), "move": ("move", (0.5, 0.5)), "grab": ("grab", (0.5, 0.5)),
    "grabbing": ("grab", (0.5, 0.5)), "not-allowed": ("forbidden", (0.12, 0.06)), "help": ("help", (0.12, 0.06)),
    "ew-resize": ("ew", (0.5, 0.5)), "ns-resize": ("ns", (0.5, 0.5)), "nwse-resize": ("nwse", (0.5, 0.5)),
    "nesw-resize": ("nesw", (0.5, 0.5)), "wait": ("wait", (0.5, 0.5)), "progress": ("progress", (0.12, 0.06)),
}
ALIASES = {  # X11 / CSS / legacy names that point at the same picture
    "default": ["left_ptr", "arrow", "top_left_arrow", "context-menu", "alias", "copy", "cell"],
    "pointer": ["hand1", "hand2", "pointing_hand", "e29285e634086352946a0e7090d73106"],
    "text": ["xterm", "ibeam", "vertical-text"], "crosshair": ["cross", "tcross", "cross_reverse"],
    "move": ["fleur", "all-scroll", "size_all"], "grab": ["openhand", "hand"], "grabbing": ["closedhand", "dnd-move"],
    "not-allowed": ["crossed_circle", "forbidden", "no-drop", "dnd-none", "circle"],
    "help": ["question_arrow", "whats_this", "left_ptr_help"],
    "ew-resize": ["col-resize", "sb_h_double_arrow", "h_double_arrow", "e-resize", "w-resize", "right_side",
                  "left_side", "size_hor", "split_h"],
    "ns-resize": ["row-resize", "sb_v_double_arrow", "v_double_arrow", "n-resize", "s-resize", "top_side",
                  "bottom_side", "size_ver", "split_v"],
    "nwse-resize": ["nw-resize", "se-resize", "top_left_corner", "bottom_right_corner", "size_fdiag", "bd_double_arrow"],
    "nesw-resize": ["ne-resize", "sw-resize", "top_right_corner", "bottom_left_corner", "size_bdiag", "fd_double_arrow"],
    "wait": ["watch"], "progress": ["left_ptr_watch", "half-busy"],
}


def cursor_files(c: dict[str, str], sizes=(24, 32, 48), dark_cursor: bool = True) -> dict[str, bytes]:
    fill = C.mix(c["bg_deep"], "#000000", 0.3) if dark_cursor else "#fbfbfb"
    line = "#f4f4f4" if dark_cursor else C.mix(c["fg"], "#000000", 0.5)
    accent, red = c["accent"], c["red"]
    out: dict[str, bytes] = {}
    for name, (kind, (hx, hy)) in SHAPES.items():
        frames = []
        nframes = 12 if kind in ("wait", "progress") else 1
        for size in sizes:
            for f in range(nframes):
                surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
                cr = cairo.Context(surf)
                cr.set_antialias(cairo.ANTIALIAS_BEST)
                if kind == "arrow":
                    _arrow(cr, size, fill, line, accent)
                elif kind == "hand":
                    _hand(cr, size, fill, line, accent)
                elif kind == "grab":
                    _hand(cr, size, fill, line, accent, grab=name == "grabbing", open_=name == "grab")
                elif kind == "ibeam":
                    _ibeam(cr, size, fill, line, accent)
                elif kind == "cross":
                    _cross(cr, size, fill, line, accent)
                elif kind == "move":
                    _move(cr, size, fill, line, accent)
                elif kind == "forbidden":
                    _forbidden(cr, size, fill, line, accent, red)
                elif kind == "help":
                    _help(cr, size, fill, line, accent)
                elif kind in ("ew", "ns", "nwse", "nesw"):
                    _resize(cr, size, fill, line, accent, {"ew": 0, "ns": math.pi / 2, "nwse": math.pi / 4,
                                                           "nesw": -math.pi / 4}[kind])
                else:
                    _spinner(cr, size, fill, line, accent, f * math.tau / nframes, kind == "progress")
                frames.append((size, surf, int(hx * size), int(hy * size), 60 if nframes > 1 else 0))
        data = xcursor(frames)
        out[name] = data
        for alias in ALIASES.get(name, []):
            out[alias] = data
    return out


class CursorTheme(Module):
    id = "cursor_theme_gen"
    rice_default = False
    name = "Cursor theme from your palette"
    category = "desktop"
    icon = "lr-sparkle-symbolic"
    description = "Draws a complete cursor theme (pointer, hand, text, resize, busy…) in your colours and applies it."
    options = [Option("style", "Body", "choice", "dark", choices=[("dark", "Dark body, light outline"),
                                                                    ("light", "Light body, dark outline")]),
               Option("apply", "Use it now", "bool", True)]
    apply_note = "Some apps only pick up a new cursor after restarting; on X11 a log out may be needed."

    def detect(self, env) -> Detection:
        return _made_here()

    def plan(self, ctx: Context) -> Plan:
        root = (HOME / ".icons" if ctx.env.is_de("kde") else DATA / "icons") / CURSOR_THEME  # Plasma doesn't look in the other one
        plan = Plan("Cursor theme")
        for name, data in cursor_files(ctx.c, dark_cursor=ctx.o["style"] == "dark").items():
            plan.add(FileWrite(root / "cursors" / name, data))
        plan.add(FileWrite(root / "index.theme", f"[Icon Theme]\nName={CURSOR_THEME}\nComment=Generated by LinuxRicer "
                                                 f"from {ctx.p.name}\nInherits=Adwaita\n"),
                 FileWrite(root / "cursor.theme", f"[Icon Theme]\nName={CURSOR_THEME}\nInherits={CURSOR_THEME}\n"))
        if ctx.o["apply"]:
            r2 = Rice()
            r2.palette, r2.fonts = ctx.rice.palette, ctx.rice.fonts
            r2.desktop = dict(ctx.rice.desktop, cursor_theme=CURSOR_THEME)
            plan.add(*D.appearance_actions(ctx.env, r2, {"cursor"}))
        return plan


# ------------------------------------------------------------------- GRUB
def _as_png(path: str) -> io.BytesIO:
    """A JPEG or WebP wallpaper, for Cairo."""
    import gi
    gi.require_version("GdkPixbuf", "2.0")
    from gi.repository import GdkPixbuf, GLib
    try:
        ok, data = GdkPixbuf.Pixbuf.new_from_file(path).save_to_bufferv("png", [], [])
    except GLib.Error as e:
        raise ValueError(str(e)) from e
    return io.BytesIO(data)


def boot_background(ctx: Context, w: int, h: int, darken: float) -> bytes:
    """The wallpaper of the rice at one size, for the screens before the desktop. A painted one is painted again."""
    wp = ctx.rice.wallpaper
    try:
        when = Path(wp).stat().st_mtime_ns if wp else 0
    except OSError:
        wp, when = "", 0
    return _background(json.dumps(ctx.p.to_dict(), sort_keys=True), ctx.rice.wallpaper_style or "gradient", wp, when, w, h, darken)


@lru_cache(maxsize=4)  # several screens want the same one, and a plan is made again whenever a tick changes
def _background(palette: str, style: str, wp: str, _when: int, w: int, h: int, darken: float) -> bytes:
    from ..core import wallgen
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h)
    cr = cairo.Context(surf)
    drawn = False
    if wp and Path(wp).is_file():
        try:
            img = cairo.ImageSurface.create_from_png(wp if Path(wp).suffix.lower() == ".png" else _as_png(wp))
            sc = max(w / img.get_width(), h / img.get_height())
            cr.scale(sc, sc)
            cr.set_source_surface(img, (w / sc - img.get_width()) / 2, (h / sc - img.get_height()) / 2)
            cr.paint()
            cr.identity_matrix()
            drawn = True
        except (cairo.Error, MemoryError, ValueError, OSError):
            drawn = False
    if not drawn:
        wallgen.draw(cr, style, Palette.from_dict(json.loads(palette)), w, h)
    cr.set_source_rgba(0, 0, 0, darken)
    cr.paint()
    buf = io.BytesIO()
    surf.write_to_png(buf)
    return buf.getvalue()


def _grub_dir() -> Path | None:
    for p in (Path("/boot/grub"), Path("/boot/grub2")):
        if p.is_dir():
            return p
    return None


class GrubTheme(Module):
    id = "grub"
    rice_default = False
    needs_admin = boot = True
    name = "GRUB boot menu"
    category = "desktop"
    icon = "lr-window-symbolic"
    description = ("A boot-menu theme with your wallpaper and palette. Writes /boot/grub/themes/LinuxRicer and "
                   "GRUB_THEME in /etc/default/grub, then regenerates grub.cfg. Needs the 'system changes' setting "
                   "and your password.")
    options = [Option("darken", "Darken the background", "float", 0.45, min=0.0, max=0.9, step=0.05, digits=2),
               Option("width", "Menu width (% of screen)", "int", 46, min=30, max=80)]
    apply_note = "Reboot to see it. Undo restores /etc/default/grub and regenerates grub.cfg again."

    def detect(self, env):
        g = _grub_dir()
        return Detection(g is not None and Path("/etc/default/grub").is_file(), ["native"] if g else [], str(g or ""))

    def plan(self, ctx: Context) -> Plan:
        plan = Plan("GRUB theme")
        gdir = _grub_dir()
        default = Path("/etc/default/grub")
        if gdir is None or not default.is_file():
            plan.notes.append("GRUB was not found (systemd-boot and other boot loaders are not supported).")
            return plan
        c, o = ctx.c, ctx.o
        tdir = f"{gdir}/themes/LinuxRicer"
        left = (100 - o["width"]) // 2
        theme = f"""# LinuxRicer GRUB theme ({ctx.p.name})
title-text: ""
desktop-image: "background.png"
desktop-color: "{c['bg']}"
terminal-box: "terminal_box_*.png"

+ boot_menu {{
  left = {left}%
  top = 32%
  width = {o['width']}%
  height = 44%
  item_color = "{c['muted']}"
  selected_item_color = "{c['accent_fg']}"
  item_height = 38
  item_spacing = 8
  item_padding = 14
  selected_item_pixmap_style = "select_*.png"
  scrollbar = false
}}

+ label {{
  left = {left}%
  top = 22%
  width = {o['width']}%
  align = "center"
  text = "{re.sub(r'[^A-Za-z0-9 .:-]', '', ctx.rice.name or 'LinuxRicer')}"
  color = "{c['accent']}"
}}

+ progress_bar {{
  id = "__timeout__"
  left = {left}%
  top = 80%
  width = {o['width']}%
  height = 4
  fg_color = "{c['accent']}"
  bg_color = "{c['surface']}"
  border_color = "{c['surface']}"
  show_text = false
}}
"""
        plan.add(SystemFile(f"{tdir}/theme.txt", theme, "GRUB theme"),
                 SystemFile(f"{tdir}/background.png", boot_background(ctx, 1920, 1080, o["darken"]), "GRUB background"))
        for part, png in _select_pixmaps(c["accent"]).items():
            plan.add(SystemFile(f"{tdir}/select_{part}.png", png, "GRUB selection"))
        for part, png in _select_pixmaps(c["surface"]).items():
            plan.add(SystemFile(f"{tdir}/terminal_box_{part}.png", png, "GRUB terminal box"))
        cur = default.read_text(encoding="utf-8", errors="replace")
        line = f'GRUB_THEME="{tdir}/theme.txt"'
        new = re.sub(r"(?m)^#?\s*GRUB_THEME=.*$", line, cur) if re.search(r"(?m)^#?\s*GRUB_THEME=", cur) else \
            cur.rstrip("\n") + f"\n# Set by LinuxRicer\n{line}\n"
        new = re.sub(r'(?m)^GRUB_TERMINAL_OUTPUT="?console"?\s*$', "#GRUB_TERMINAL_OUTPUT=console  # LinuxRicer: needs gfxterm", new)
        plan.add(SystemFile(str(default), new, "GRUB settings"))
        mk = ["pkexec", "update-grub"] if runner.which("update-grub") else \
            ["pkexec", "grub-mkconfig", "-o", f"{gdir}/grub.cfg"] if runner.which("grub-mkconfig") else \
            ["pkexec", "grub2-mkconfig", "-o", f"{gdir}/grub.cfg"]
        plan.add(Command(mk, "Regenerate the GRUB menu", timeout=300, critical=True))
        plan.notes.append("This changes the boot menu. If regenerating it fails, your previous files are put back.")
        return plan


def _select_pixmaps(color: str) -> dict[str, bytes]:
    """GRUB 9-slice pixmaps: a solid, slightly rounded highlight."""
    out = {}
    for part in ("c", "n", "s", "e", "w", "nw", "ne", "sw", "se"):
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 8, 8)
        cr = cairo.Context(surf)
        cr.set_source_rgba(*C.to_rgbf(color), 0.92)
        if len(part) == 2:
            cx = 8 if "w" in part else 0
            cy = 8 if "n" in part else 0
            cr.arc(cx, cy, 8, 0, math.tau)
            cr.fill()
        else:
            cr.paint()
        buf = io.BytesIO()
        surf.write_to_png(buf)
        out[part] = buf.getvalue()
    return out


# --------------------------------------------------------------- Plymouth
PLYMOUTH_SCRIPT = """// LinuxRicer Plymouth theme. Plain Plymouth script: background, a pulsing ring, the password prompt.
Window.SetBackgroundTopColor(%(r1)s, %(g1)s, %(b1)s);
Window.SetBackgroundBottomColor(%(r2)s, %(g2)s, %(b2)s);
bg = Image("background.png");
scale = Math.Max(Window.GetWidth() / bg.GetWidth(), Window.GetHeight() / bg.GetHeight());
bg_sprite = Sprite(bg.Scale(bg.GetWidth() * scale, bg.GetHeight() * scale));
bg_sprite.SetX(Window.GetX() + Window.GetWidth() / 2 - bg.GetWidth() * scale / 2);
bg_sprite.SetY(Window.GetY() + Window.GetHeight() / 2 - bg.GetHeight() * scale / 2);
bg_sprite.SetZ(-100);
dot = Image("dot.png");
for (i = 0; i < 12; i++) { dots[i] = Sprite(dot); }
t = 0;
fun refresh_callback() {
  t++;
  cx = Window.GetX() + Window.GetWidth() / 2;
  cy = Window.GetY() + Window.GetHeight() * 0.72;
  for (i = 0; i < 12; i++) {
    a = i / 12 * 2 * Math.Pi;
    dots[i].SetX(cx + Math.Cos(a) * 28 - dot.GetWidth() / 2);
    dots[i].SetY(cy + Math.Sin(a) * 28 - dot.GetHeight() / 2);
    phase = (t / 4 - i) %% 12;
    if (phase < 0) phase += 12;
    dots[i].SetOpacity(1 - phase / 12);
  }
}
Plymouth.SetRefreshFunction(refresh_callback);
prompt = Sprite(); box = Sprite();
fun display_password_callback(text, bullets) {
  s = text;
  for (i = 0; i < bullets; i++) s += " *";
  img = Image.Text(s, %(fr)s, %(fg)s, %(fb)s);
  prompt.SetImage(img);
  prompt.SetX(Window.GetX() + Window.GetWidth() / 2 - img.GetWidth() / 2);
  prompt.SetY(Window.GetY() + Window.GetHeight() * 0.82);
  prompt.SetOpacity(1);
}
fun display_normal_callback() { prompt.SetOpacity(0); }
Plymouth.SetDisplayPasswordFunction(display_password_callback);
Plymouth.SetDisplayNormalFunction(display_normal_callback);
"""


class PlymouthTheme(Module):
    id = "plymouth"
    rice_default = False
    needs_admin = boot = True
    name = "Boot splash (Plymouth)"
    category = "desktop"
    icon = "lr-sparkle-symbolic"
    description = ("The boot and shutdown splash: your wallpaper, a spinner in your accent and the disk-password "
                   "prompt. Rebuilds the initramfs. Needs the 'system changes' setting and your password.")
    options = [Option("darken", "Darken the background", "float", 0.35, min=0.0, max=0.9, step=0.05, digits=2)]
    apply_note = "Reboot to see it. Undo puts the previous theme back and rebuilds the initramfs again."

    def detect(self, env):
        ok = runner.which("plymouth-set-default-theme") is not None
        return Detection(ok, ["native"] if ok else [], "")

    def plan(self, ctx: Context) -> Plan:
        plan = Plan("Plymouth theme")
        if not runner.which("plymouth-set-default-theme"):
            plan.notes.append("Plymouth is not installed.")
            return plan
        c = ctx.c
        tdir = "/usr/share/plymouth/themes/linuxricer"
        r1, g1, b1 = C.to_rgbf(c["bg_deep"])
        r2, g2, b2 = C.to_rgbf(c["bg"])
        fr, fg_, fb = C.to_rgbf(c["fg"])
        script = PLYMOUTH_SCRIPT % {"r1": f"{r1:.3f}", "g1": f"{g1:.3f}", "b1": f"{b1:.3f}", "r2": f"{r2:.3f}",
                                    "g2": f"{g2:.3f}", "b2": f"{b2:.3f}", "fr": f"{fr:.3f}", "fg": f"{fg_:.3f}",
                                    "fb": f"{fb:.3f}"}
        dot = cairo.ImageSurface(cairo.FORMAT_ARGB32, 10, 10)
        cr = cairo.Context(dot)
        cr.set_source_rgb(*C.to_rgbf(c["accent"]))
        cr.arc(5, 5, 4.5, 0, math.tau)
        cr.fill()
        buf = io.BytesIO()
        dot.write_to_png(buf)
        meta = ("[Plymouth Theme]\nName=LinuxRicer\nDescription=Boot splash generated by LinuxRicer\nModuleName=script\n\n"
                f"[script]\nImageDir={tdir}\nScriptFile={tdir}/linuxricer.script\n")
        cur = runner.run(["plymouth-set-default-theme"], timeout=10, quiet=True)  # without arguments it prints the current one
        prev = cur.out.strip() if cur.ok and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", cur.out.strip()) else ""
        select = ["pkexec", "plymouth-set-default-theme", "-R"]
        plan.add(SystemFile(f"{tdir}/linuxricer.plymouth", meta, "Plymouth theme"),
                 SystemFile(f"{tdir}/linuxricer.script", script, "Plymouth script"),
                 SystemFile(f"{tdir}/background.png", boot_background(ctx, 1920, 1080, ctx.o["darken"]), "Splash background"),
                 SystemFile(f"{tdir}/dot.png", buf.getvalue(), "Spinner dot"),
                 Command([*select, "linuxricer"], "Select the splash and rebuild the initramfs", timeout=600,
                         rerun_on_restore=prev == "linuxricer", critical=True,
                         undo=[*select, prev] if prev not in ("", "linuxricer") else None,
                         keeps="" if prev else "the splash selected"))
        plan.notes.append("This changes the boot splash and rebuilds the initramfs.")
        if not prev:
            plan.notes.append("Your current splash can't be read, so after an undo pick one with plymouth-set-default-theme -R.")
        return plan


MODULES = [DrawnIcons, IconRecolor, CursorTheme, GrubTheme, PlymouthTheme]
