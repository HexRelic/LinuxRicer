"""Start from the user's current look: turn the active GTK theme into a palette.

Read-only: this only looks at theme files that are already installed. Well
known theme families map to their curated palette; anything else is built
from the theme's own @define-color values.
"""

from __future__ import annotations

import re

from . import color as C
from .palette import Palette
from .schemes import by_name

# (substring of the GTK theme name, palette). First match wins, so the more
# specific names come first.
KNOWN = [
    ("catppuccin-mocha", "Catppuccin Mocha"), ("catppuccin-macchiato", "Catppuccin Macchiato"),
    ("catppuccin-frappe", "Catppuccin Frappe"), ("catppuccin-latte", "Catppuccin Latte"),
    ("cybernetrunner", "CyberNetrunner"), ("wildstyle", "Wildstyle Night Yard"),
    ("starfield", "Starfield Void"), ("nordic", "Nord"), ("nord", "Nord"), ("dracula", "Dracula"),
    ("gruvbox-light", "Gruvbox Light"), ("gruvbox", "Gruvbox Dark"), ("tokyonight", "Tokyo Night"),
    ("tokyo-night", "Tokyo Night"), ("rose-pine-dawn", "Rosé Pine Dawn"), ("rosepine-dawn", "Rosé Pine Dawn"),
    ("rose-pine", "Rosé Pine"), ("rosepine", "Rosé Pine"), ("everforest", "Everforest"), ("kanagawa", "Kanagawa"),
    ("solarized-light", "Solarized Light"), ("solarized", "Solarized Dark"),
]
DEFAULT_HUES = {  # used when a theme doesn't name a colour
    True: {"red": "#f38ba8", "green": "#a6e3a1", "yellow": "#f9e2af", "blue": "#89b4fa", "magenta": "#cba6f7",
           "cyan": "#94e2d5"},
    False: {"red": "#d20f39", "green": "#40a02b", "yellow": "#b07400", "blue": "#1e66f5", "magenta": "#8839ef",
            "cyan": "#137a80"},
}


def known_palette(theme: str, dark_hint: bool | None = None) -> Palette | None:
    low = re.sub(r"[\s_]+", "-", theme.lower())
    for key, scheme in KNOWN:
        if key in low:
            p = by_name(scheme)
            if p is None:
                continue
            # "-light"/"-dark" in the theme name picks the matching sibling
            if scheme == "Wildstyle Night Yard" and ("light" in low or dark_hint is False):
                p = by_name("Wildstyle Chrome Wall") or p
            if scheme == "Starfield Void" and ("light" in low or "bone" in low):
                p = by_name("Starfield Bone") or p
            return p.copy()
    return None


def _hex(v: str | None) -> str | None:
    if not v:
        return None
    if C.is_hex(v):
        return C.norm(v)
    m = re.fullmatch(r"rgba?\((\d+),\s*(\d+),\s*(\d+)(?:,\s*([\d.]+))?\)", v.strip())
    if m:
        return C.from_rgb(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    return None


def palette_from_colors(theme: str, cols: dict[str, str]) -> Palette | None:
    """Build a palette from libadwaita-named colours resolved from a GTK theme."""
    bg = _hex(cols.get("window_bg_color"))
    fg = _hex(cols.get("window_fg_color"))
    if not bg or not fg:
        return None
    dark = C.is_dark(bg)
    get = lambda k, d: _hex(cols.get(k)) or d  # noqa: E731
    bg_alt = get("sidebar_bg_color", get("headerbar_bg_color", C.shift(bg, -0.03, dark)))
    if C.distance(bg_alt, bg) < 3:
        bg_alt = C.shift(bg, -0.03, dark)
    surface = get("card_bg_color", get("view_bg_color", C.shift(bg, 0.06, dark)))
    if C.distance(surface, bg) < 6:
        surface = C.shift(bg, 0.07, dark)
    border = get("headerbar_border_color", C.mix(bg, fg, 0.18))
    if C.contrast(border, bg) < 1.2:
        border = C.mix(bg, fg, 0.2)
    fg = C.ensure_contrast(fg, bg, 7.0)
    muted = C.ensure_contrast(C.mix(fg, bg, 0.4), bg, 3.6)
    accent = C.ensure_contrast(get("accent_bg_color", get("accent_color", DEFAULT_HUES[dark]["blue"])), bg, 3.0)
    hues = dict(DEFAULT_HUES[dark])
    hues["red"] = get("error_color", get("destructive_color", hues["red"]))
    hues["green"] = get("success_color", hues["green"])
    hues["yellow"] = get("warning_color", hues["yellow"])
    hues = {k: C.ensure_contrast(v, bg, 3.0) for k, v in hues.items()}
    # the second accent: the crew colour furthest from the accent's hue
    h0 = C.to_hls(accent)[0]
    accent2 = max((hues[k] for k in ("magenta", "cyan", "yellow", "red")),
                  key=lambda x: min(abs(C.to_hls(x)[0] - h0), 1 - abs(C.to_hls(x)[0] - h0)))
    br = lambda h: C.shift(h, 0.08, dark)  # noqa: E731
    ansi = [C.mix(bg, fg, 0.16) if dark else C.mix(fg, bg, 0.1), hues["red"], hues["green"], hues["yellow"],
            hues["blue"], hues["magenta"], hues["cyan"], C.mix(fg, bg, 0.12) if dark else C.mix(bg, fg, 0.3),
            C.mix(bg, fg, 0.38) if dark else C.mix(fg, bg, 0.3), br(hues["red"]), br(hues["green"]),
            br(hues["yellow"]), br(hues["blue"]), br(hues["magenta"]), br(hues["cyan"]),
            fg if dark else C.mix(fg, "#000000", 0.4)]
    sel = C.mix(bg, accent, 0.28)
    if C.contrast(fg, sel) < 4.5:
        sel = C.mix(bg, accent, 0.18)
    return Palette(name=theme or "Current theme", variant="dark" if dark else "light", bg=bg, bg_alt=bg_alt,
                   surface=surface, border=border, fg=fg, muted=muted, accent=accent, accent2=accent2,
                   cursor=accent, selection=sel, ansi=ansi)


def theme_is_dark(theme: str, cols: dict[str, str]) -> bool | None:
    """Is this GTK theme dark? None when there's nothing to go on."""
    low = theme.lower()
    if re.search(r"(^|[-_ ])dark($|[-_ ])", low) or low.endswith("dark"):
        return True
    if re.search(r"(^|[-_ ])light($|[-_ ])", low):
        return False
    bg = _hex(cols.get("window_bg_color"))
    return C.is_dark(bg) if bg else None
