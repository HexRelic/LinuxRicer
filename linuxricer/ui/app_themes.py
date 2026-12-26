"""Built-in looks for LinuxRicer itself.

* ``system``   - follow the PC's active GTK theme. libadwaita ignores GTK
                 themes, so we read the theme's colour definitions (read-only)
                 and map them onto libadwaita's named colours.
* ``wildstyle``- the Wildstyle graffiti paste-up look (Night Yard / Chrome Wall).
"""

from __future__ import annotations

import colorsys
import re
from pathlib import Path

from ..core import color as C
from ..core import themes as T

MAX_CSS = 3 * 1024 * 1024

# ------------------------------------------------------------ colour parser
NAMED = {"white": (1, 1, 1, 1), "black": (0, 0, 0, 1), "transparent": (0, 0, 0, 0), "red": (1, 0, 0, 1),
         "green": (0, 0.5, 0, 1), "blue": (0, 0, 1, 1), "gray": (0.5, 0.5, 0.5, 1), "grey": (0.5, 0.5, 0.5, 1)}


def _split_args(s: str) -> list[str]:
    out, depth, cur = [], 0, ""
    for ch in s:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


def _num(s: str) -> float:
    s = s.strip()
    return float(s[:-1]) / 100 if s.endswith("%") else float(s)


def resolve(expr: str, defs: dict[str, str], depth: int = 0):
    """Evaluate a GTK CSS colour expression to (r, g, b, a) floats, or None."""
    if depth > 24:
        return None
    e = expr.strip()
    try:
        if e.startswith("@"):
            ref = defs.get(e[1:])
            return resolve(ref, defs, depth + 1) if ref is not None else None
        if e.startswith("#"):
            h = e[1:]
            if len(h) in (3, 4):
                h = "".join(ch * 2 for ch in h)
            r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
            a = int(h[6:8], 16) / 255 if len(h) == 8 else 1.0
            return (r, g, b, a)
        if e.lower() in NAMED:
            return NAMED[e.lower()]
        m = re.match(r"^([a-z-]+)\((.*)\)$", e, re.S)
        if not m:
            return None
        fn, args = m.group(1), _split_args(m.group(2))
        if fn in ("rgb", "rgba"):
            vals = [_num(a) for a in args]
            r, g, b = (v if args[i].strip().endswith("%") else v / 255 for i, v in enumerate(vals[:3]))
            return (r, g, b, vals[3] if len(vals) > 3 else 1.0)
        if fn == "alpha":
            c = resolve(args[0], defs, depth + 1)
            return None if c is None else (c[0], c[1], c[2], c[3] * _num(args[1]))
        if fn == "mix":
            a, b = resolve(args[0], defs, depth + 1), resolve(args[1], defs, depth + 1)
            t = _num(args[2])
            return None if a is None or b is None else tuple(a[i] + (b[i] - a[i]) * t for i in range(4))
        if fn in ("shade", "lighter", "darker"):
            c = resolve(args[0], defs, depth + 1)
            if c is None:
                return None
            f = _num(args[1]) if fn == "shade" else (1.3 if fn == "lighter" else 0.7)
            h, l, s = colorsys.rgb_to_hls(*c[:3])
            l = max(0.0, min(1.0, l * f))
            s = max(0.0, min(1.0, s * f))
            return (*colorsys.hls_to_rgb(h, l, s), c[3])
    except (ValueError, IndexError):
        return None
    return None


def _css(c) -> str:
    r, g, b, a = c
    if a >= 0.999:
        return C.from_rgbf(r, g, b)
    return f"rgba({int(round(r * 255))}, {int(round(g * 255))}, {int(round(b * 255))}, {a:.3f})"


# ----------------------------------------------------------- system theme
ADW = ["window_bg_color", "window_fg_color", "view_bg_color", "view_fg_color", "headerbar_bg_color",
       "headerbar_fg_color", "headerbar_border_color", "headerbar_backdrop_color", "sidebar_bg_color",
       "sidebar_fg_color", "sidebar_backdrop_color", "secondary_sidebar_bg_color", "secondary_sidebar_fg_color",
       "card_bg_color", "card_fg_color", "dialog_bg_color", "dialog_fg_color", "popover_bg_color", "popover_fg_color",
       "accent_bg_color", "accent_fg_color", "accent_color", "destructive_bg_color", "destructive_color",
       "success_color", "warning_color", "error_color", "thumbnail_bg_color"]

# libadwaita name -> GTK3-era fallbacks, tried in order
FALLBACK = {
    "window_bg_color": ["theme_bg_color", "bg_color"], "window_fg_color": ["theme_fg_color", "fg_color"],
    "view_bg_color": ["theme_base_color", "base_color"], "view_fg_color": ["theme_text_color", "text_color"],
    "headerbar_bg_color": ["window_bg_color", "theme_bg_color"], "headerbar_fg_color": ["window_fg_color", "theme_fg_color"],
    "headerbar_backdrop_color": ["window_bg_color", "theme_bg_color"],
    "sidebar_bg_color": ["window_bg_color", "theme_bg_color"], "sidebar_fg_color": ["window_fg_color", "theme_fg_color"],
    "sidebar_backdrop_color": ["window_bg_color", "theme_bg_color"],
    "card_bg_color": ["view_bg_color", "theme_base_color"], "card_fg_color": ["view_fg_color", "theme_text_color"],
    "dialog_bg_color": ["window_bg_color", "theme_bg_color"], "dialog_fg_color": ["window_fg_color", "theme_fg_color"],
    "popover_bg_color": ["view_bg_color", "theme_base_color", "theme_bg_color"],
    "popover_fg_color": ["view_fg_color", "theme_text_color", "theme_fg_color"],
    "accent_bg_color": ["theme_selected_bg_color", "selected_bg_color"],
    "accent_fg_color": ["theme_selected_fg_color", "selected_fg_color"],
    "accent_color": ["accent_bg_color", "theme_selected_bg_color", "selected_bg_color"],
    "destructive_bg_color": ["error_color"], "destructive_color": ["error_color"],
}


def theme_dir(name: str) -> Path | None:
    for base, _user in T._theme_dirs():
        d = base / name
        if d.is_dir():
            return d
    return None


def system_colors(name: str, dark: bool) -> dict[str, str]:
    """Resolve libadwaita colours from an installed GTK theme (read-only)."""
    d = theme_dir(name) if name else None
    if d is None:
        return {}
    cands = ["gtk-4.0/gtk-dark.css", "gtk-4.0/gtk.css", "gtk-3.0/gtk-dark.css", "gtk-3.0/gtk.css"] if dark else \
            ["gtk-4.0/gtk.css", "gtk-3.0/gtk.css"]
    defs: dict[str, str] = {}
    for rel in cands:
        f = d / rel
        try:
            if f.is_file() and f.stat().st_size <= MAX_CSS:
                text = f.read_text(encoding="utf-8", errors="replace")
            else:
                continue
        except OSError:
            continue
        found = dict(re.findall(r"@define-color\s+([\w-]+)\s+([^;]+);", text))
        if found:
            defs = found
            break
    if not defs:
        return {}
    out: dict[str, str] = {}
    for name_ in ADW:
        val = None
        for key in [name_] + FALLBACK.get(name_, []):
            if key in defs:
                val = resolve(defs[key], defs)
                if val is not None:
                    break
        if val is not None:
            out[name_] = _css(val)
    # cards/headerbars that equal the window colour look flat; lift them slightly
    return out if "window_bg_color" in out and "window_fg_color" in out else {}


def system_theme_name() -> str:
    import gi
    gi.require_version("Gtk", "4.0")
    from gi.repository import Gtk
    gs = Gtk.Settings.get_default()
    name = gs.props.gtk_theme_name if gs is not None else ""
    return name or ""


def themed() -> bool:
    """Has the system a GTK theme of its own? libadwaita's look already is the one of Adwaita."""
    name = system_theme_name().lower()
    return bool(name) and not name.startswith(("adwaita", "default", "highcontrast"))


# -------------------------------------------------------------- wildstyle
DISPLAY = '"Anton", "Bebas Neue", "Oswald", "Archivo Black", "Arial Black", "Impact", sans-serif'


def wildstyle_rules() -> str:
    """Graffiti paste-up on top of the usual rules: stickers with an ink edge and a hard shadow, spray in the corners."""
    ink, hot = "#05070f", "@c_warn"
    cut, small = "16px 5px 16px 5px", "12px 4px 12px 4px"
    return f"""
window.lr {{ background-image: radial-gradient(circle, alpha(@c_ink, 0.05) 1px, transparent 1.3px),
    radial-gradient(ellipse 58% 46% at 10% 6%, alpha({hot}, 0.16), transparent 70%),
    radial-gradient(ellipse 54% 40% at 90% 3%, alpha(@c_accent, 0.12), transparent 72%);
  background-size: 19px 19px, 100% 100%, 100% 100%; }}
.lr-title, .lr-h1, .lr-h2, .lr-nav button, .lr-sign {{ font-family: {DISPLAY}; font-weight: 400; letter-spacing: 0; }}
.lr-h1, .lr-h2 {{ color: @c_link; text-shadow: 3px 3px 0 {ink}; }}
.lr-btn, .lr-field, dropdown.lr-pick > button {{ border: 2px solid {ink}; border-radius: {small}; box-shadow: 3px 3px 0 {ink}; }}
.lr-btn:active {{ box-shadow: 1px 1px 0 {ink}; }}
.lr-btn.go {{ font-weight: 800; }}
.lr-seg, .lr-seg button, .lr-nav button, .lr-list button, .lr-tabs button {{ border-radius: {small}; }}
.lr-tag, .lr-key {{ border-radius: 4px 9px 4px 9px; border: 1.5px solid {ink}; }}
.lr-head {{ box-shadow: inset 0 -2px alpha(@c_accent, 0.55); }}
window.lr dialog sheet, window.lr popover > contents, window.lr toast {{ border: 2px solid {ink}; border-radius: {cut}; box-shadow: 5px 5px 0 {ink}; }}
"""
