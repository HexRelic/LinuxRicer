"""The window's stylesheet.

The window wears colours of its own (``c_wall``, ``c_panel``, ...), worked out
from four: background, text and two accents. They come from the rice, from
LinuxRicer's own look, from the system's GTK theme, or from a custom theme in
~/.config/linuxricer/app-themes/ (plain CSS, never executed, size-limited).

``colours()`` changes with every move of a colour slider, ``rules()`` only
with the settings, so they are loaded apart.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from ..core import color as C
from ..core import paths
from ..core.palette import Palette
from .pen import on, readable

MAX_THEME_BYTES = 512 * 1024
HEADINGS = '"URW Gothic", "Century Gothic"'


@dataclass(frozen=True)
class Base:
    """What everything else is made from."""
    bg: str
    fg: str
    accent: str
    accent2: str
    dark: bool = True


WILD = Base("#0f1533", "#f2f5ff", "#c6ff3d", "#ff3d9e", True)
WILD_LIGHT = Base("#e9edfb", "#14183a", "#446900", "#e00077", False)
OWN = Base("#1d1e2b", "#f7f3ec", "#ff6f91", "#ffb02e")
OWN_LIGHT = Base("#fbf6ee", "#2a2438", "#d93a63", "#b06f00", False)
PLAIN = Base("#2c2c2c", "#f7f7f7", "#3584e4", "#f6a04d")
PLAIN_LIGHT = Base("#f2f2f2", "#2b2b2b", "#1c71d8", "#a3550a", False)


def custom_themes() -> list[Path]:
    d = paths.APP_THEMES_DIR
    if not d.is_dir():
        return []
    return sorted(p for p in d.glob("*.css") if p.is_file() and p.stat().st_size <= MAX_THEME_BYTES)


def custom_css(theme: str) -> str:
    """The text of the chosen custom theme, or nothing."""
    name = theme.split(":", 1)[1] if theme.startswith("custom:") else ""
    for p in custom_themes():
        if p.name == name:
            try:
                return p.read_text(encoding="utf-8", errors="replace")
            except OSError:
                break
    return ""


def base(theme: str, palette: Palette, dark: bool) -> Base:
    """The four colours of the chosen window theme."""
    from . import app_themes as T
    if theme == "rice":
        return Base(palette.bg, palette.fg, palette.accent, palette.accent2, palette.dark)
    if theme == "wildstyle":
        return WILD if dark else WILD_LIGHT
    if theme == "system":
        plain = PLAIN if dark else PLAIN_LIGHT
        return _from_names(T.system_colors(T.system_theme_name(), dark), plain) if T.themed() else plain
    own = OWN if dark else OWN_LIGHT
    css = custom_css(theme)
    if css:
        defs = dict(re.findall(r"@define-color\s+([\w-]+)\s+([^;]+);", css))
        got = {k: T._css(v) for k in defs if (v := T.resolve(defs[k], defs)) is not None}
        return _from_names(got, own)
    return own


def _from_names(cols: dict[str, str], other: Base) -> Base:
    """From libadwaita's colour names; what is missing or see-through comes from ``other``."""
    def get(name: str, fallback: str) -> str:
        return C.norm(cols[name]) if C.is_hex(cols.get(name)) else fallback
    if not C.is_hex(cols.get("window_bg_color")):
        return other
    bg = get("window_bg_color", other.bg)
    dark = C.is_dark(bg)
    return Base(bg, get("window_fg_color", "#f7f7f7" if dark else "#2b2b2b"), get("accent_bg_color", other.accent),
                get("warning_color", other.accent2), dark)


def tones(b: Base, accent: str | None = None) -> dict[str, str]:
    """Every colour of the window. Text is moved until it can be read where it is used."""
    dark = b.dark

    def m(to: str, t: float) -> str:
        return C.mix(b.bg, to, t)
    panel = m(b.fg, 0.055) if dark else m("#ffffff", 0.5)
    ctl = m(b.fg, 0.13) if dark else m(b.fg, 0.08)
    wall = m("#000000", 0.2) if dark else m(b.fg, 0.1)
    acc = readable(accent or b.accent, panel, 3)
    ink = readable(b.fg, ctl, 7)
    return {
        "c_wall": wall, "c_panel": panel, "c_ctl": ctl, "c_ctl2": m(b.fg, 0.2 if dark else 0.15),
        "c_face": m(b.fg, 0.09) if dark else m("#ffffff", 0.3), "c_lip": m(b.fg, 0.24) if dark else m("#ffffff", 0.85),
        "c_line": m(b.fg, 0.15 if dark else 0.16), "c_ink": ink,
        "c_mute": readable(readable(C.mix(b.fg, b.bg, 0.32), ctl, 4.6), panel if dark else wall, 4.6),
        "c_accent": acc, "c_on": on(acc), "c_link": readable(acc, panel, 4.6),
        "c_bezel": m("#000000", 0.55) if dark else m(b.fg, 0.82), "c_warn": readable(b.accent2, panel, 4.6),
    }


def colours(t: dict[str, str]) -> str:
    """The window's colours, and the same ones under libadwaita's names for dialogs, menus and messages."""
    adw = {
        "window_bg_color": t["c_wall"], "window_fg_color": t["c_ink"], "view_bg_color": t["c_wall"], "view_fg_color": t["c_ink"],
        "headerbar_bg_color": t["c_panel"], "headerbar_fg_color": t["c_ink"], "headerbar_backdrop_color": t["c_panel"],
        "headerbar_border_color": t["c_line"], "sidebar_bg_color": t["c_panel"], "sidebar_fg_color": t["c_ink"],
        "sidebar_backdrop_color": t["c_panel"], "card_bg_color": t["c_ctl"], "card_fg_color": t["c_ink"],
        "dialog_bg_color": t["c_panel"], "dialog_fg_color": t["c_ink"], "popover_bg_color": t["c_panel"], "popover_fg_color": t["c_ink"],
        "accent_bg_color": t["c_accent"], "accent_fg_color": t["c_on"], "accent_color": t["c_link"],
        "warning_color": t["c_warn"], "warning_bg_color": t["c_warn"],
    }
    names = "\n".join(f"@define-color {k} {v};" for k, v in (t | adw).items())
    root = "\n".join(f"  --{k.replace('_', '-')}: {v};" for k, v in adw.items())
    return f"{names}\n:root {{\n{root}\n}}\n"


def rules(settings, ui_font: str = "") -> str:
    """Shapes, sizes and fonts. ``ui_font``: the rice's own, when the window wears the rice."""
    corner, theme = settings.get("corner_style"), settings.get("app_theme")
    round_, soft, big = {"subtle": ("7px", "6px", "14px"), "extra": ("99px", "20px", "34px")}.get(corner, ("99px", "13px", "26px"))
    tight = settings.get("density") == "compact"
    font = f'"{ui_font}", ' if re.fullmatch(r"[\w .,'&+\-()]+", ui_font or "") else ""
    css = RULES
    for a, b in (("@ROUND@", round_), ("@SOFT@", soft), ("@BIG@", big), ("@HEAD@", f"{HEADINGS}, {font}sans-serif"),
                 ("@Y@", "4px" if tight else "7px"), ("@BTN@", "32px" if tight else "38px"), ("@ROW@", "5px" if tight else "9px")):
        css = css.replace(a, b)
    if font:
        css = f"window.lr, window.lr dialog, window.lr popover {{ font-family: {font}sans-serif; }}\n" + css
    if theme == "wildstyle":
        from .app_themes import wildstyle_rules
        css += wildstyle_rules()
    return css + custom_css(theme)


RULES = """
/* ---------- a wall around this window ----------
   The gtk.css of a rice, or your own, is read by every GTK program, this one too. Whatever it says about a kind of widget is said
   here again, and this file has the last word. So the window looks the same with every rice, and its words can be read.
   Their selectors say as little as possible: every rule below them wins. */
* { color: inherit; text-shadow: none; }
button { background: none; border: none; border-image: none; border-radius: 9px; box-shadow: none; outline: 0 solid transparent; margin: 0; padding: 5px 10px;
  min-height: 24px; min-width: 16px; font-weight: 700; transition: background 150ms ease-out; }
entry, spinbutton { background: @c_ctl; border: none; border-image: none; border-radius: 9px; box-shadow: none; outline: 0 solid transparent; margin: 0; padding: 0 9px; min-height: 34px; }
dropdown { background: none; border: none; border-image: none; box-shadow: none; margin: 0; padding: 0; min-height: 0; }
switch, switch > slider, check, radio { border: none; border-image: none; box-shadow: none; outline: 0 solid transparent; margin: 0; }
trough, highlight, progress, scale slider { border: none; border-image: none; box-shadow: none; outline: 0 solid transparent; }
progressbar trough { background: @c_ctl2; border-radius: 99px; }
progressbar progress { background: @c_accent; border-radius: 99px; }
scrollbar > range > trough > slider { background: alpha(@c_ink, 0.25); background-clip: padding-box; border: 8px solid transparent; border-image: none; border-radius: 99px;
  box-shadow: none; margin: -8px; min-width: 8px; min-height: 8px; }
scrollbar > range > trough > slider:hover, scrollbar > range > trough > slider:active { background-color: alpha(@c_ink, 0.45); }
scrollbar.overlay-indicator:not(.hovering) > range > trough > slider { min-width: 3px; min-height: 3px; }
scrollbar.vertical > range > trough > slider, scrollbar.overlay-indicator.vertical > range > trough > slider { min-height: 40px; }
scrollbar.horizontal > range > trough > slider, scrollbar.overlay-indicator.horizontal > range > trough > slider { min-width: 40px; }
list, listview, flowbox, flowboxchild, row { background: none; border: none; border-image: none; box-shadow: none; }
row { border-radius: 9px; font-weight: 400; }
row:hover { background: @c_ctl; }
row:selected { background: @c_ctl2; }
popover listview > row { margin: 0 6px; padding: 9px 12px; min-height: 0; }
popover > contents { background: @c_panel; color: @c_ink; border: none; border-image: none; outline: 0 solid transparent; box-shadow: 0 2px 14px 3px alpha(black, 0.12), 0 0 0 1px alpha(black, 0.16); border-radius: 15px; padding: 6px; }
popover > arrow { background: @c_panel; border: none; }
popover separator { background: @c_line; border-radius: 0; min-height: 1px; }
modelbutton { background: none; border: none; border-image: none; border-radius: 9px; box-shadow: none; outline: 0 solid transparent; margin: 0; padding: 0 12px;
  min-height: 32px; min-width: 40px; font-weight: 400; }
modelbutton:hover, modelbutton:selected { background: @c_ctl; }
tooltip { background: #1b1b1f; color: white; border: none; border-image: none; border-radius: 9px; box-shadow: none; outline: 0 solid transparent; padding: 6px 10px;
  font-weight: 400; font-style: normal; }
headerbar { background: none; border: none; border-image: none; box-shadow: none; padding: 0; min-height: 46px; }
headerbar .title { font-family: inherit; font-size: 1em; font-weight: 700; }
windowcontrols > button { padding: 0 3px; margin: 0; min-width: 24px; min-height: 24px; }
windowcontrols > button > image { background: alpha(@c_ink, 0.1); border: none; border-image: none; border-radius: 99px; box-shadow: none; padding: 4px; margin: 0; min-width: 16px; min-height: 16px; animation: none; }
windowcontrols > button:hover > image { background: alpha(@c_ink, 0.2); }
textview, textview > text { background: none; border: none; }
selection { background-color: alpha(@c_accent, 0.4); color: inherit; }
link { color: @c_link; }
toast { border: none; border-image: none; outline: 0 solid transparent; box-shadow: 0 2px 8px alpha(black, 0.3); font-weight: 400; padding: 6px; margin: 12px; }

window.lr { background: @c_wall; color: @c_ink; }
.lr-title, .lr-h1, .lr-h2, .lr-nav button, .lr-sign { font-family: @HEAD@; font-weight: 600; letter-spacing: -0.01em; }
.lr-title { font-size: 1.3em; margin-top: 4px; }
.lr-h1 { font-size: 2.1em; }
.lr-h2 { font-size: 1.6em; }
.lr-panel .lr-h2 { margin-top: 8px; }
.lr-h3 { font-weight: 700; margin-top: 14px; }
.lr-lead, .lr-small { color: @c_mute; }
.lr-small { font-size: 0.88em; }
.lr-num { font-feature-settings: "tnum"; color: @c_mute; }
.lr-note { font-size: 0.92em; color: @c_mute; padding: 6px 12px; border-left: 3px solid @c_warn; }
.lr-mono { font-family: monospace; font-size: 0.88em; }
.lr-key { font-size: 0.8em; padding: 3px 8px; border-radius: 99px; background: @c_ctl2; color: @c_ink; }
.lr-tag { font-size: 0.82em; padding: 2px 9px; border-radius: 99px; background: @c_ctl2; color: @c_ink; }
.lr-bar { background: @c_line; min-height: 1px; margin: 8px 0; }

/* ---------- header, notice ---------- */
.lr-head { background: @c_panel; padding: 0 8px 0 14px; min-height: 58px; }
.lr-brand { padding: 4px 8px 4px 2px; background: none; box-shadow: none; }
.lr-nav button { font-size: 1.16em; padding: 8px 16px 3px 16px; border-radius: @ROUND@; color: @c_mute; background: none; box-shadow: none; min-height: 24px; }
.lr-nav button:hover { color: @c_ink; }
.lr-nav button:checked { background: @c_ctl; color: @c_ink; }
.lr-narrow .lr-nav button { font-size: 1em; padding: 5px 9px; }
.lr-tiny .lr-head { padding: 8px 8px 8px 10px; }
.lr-tiny .lr-nav { margin-top: 6px; }
.lr-tiny .lr-set { margin-left: -12px; margin-right: -12px; }
.lr-find { background: @c_ctl; color: @c_mute; border-radius: @ROUND@; min-height: 36px; padding: 0 10px 0 13px; font-weight: 400; box-shadow: none; }
.lr-find:hover { color: @c_ink; background: @c_ctl; }
.lr-round { min-width: 36px; min-height: 36px; padding: 0; border-radius: @ROUND@; background: none; color: @c_ink; box-shadow: none; }
.lr-round:hover, .lr-round:checked, menubutton.lr-round > button:hover, menubutton.lr-round > button:checked { background: @c_ctl; }
menubutton.lr-round > button { min-width: 36px; min-height: 36px; padding: 0; border-radius: @ROUND@; background: none; color: @c_ink; box-shadow: none; }
.lr-notice { background: @c_face; padding: 8px 10px 8px 20px; }
.lr-notice image { color: @c_warn; }
.lr-notice .lr-btn image { color: inherit; }

/* ---------- buttons and fields ---------- */
.lr-btn { min-height: @BTN@; padding: 0 16px; border-radius: @ROUND@; background: @c_ctl; color: @c_ink; font-weight: 600; box-shadow: none; }
.lr-btn:hover { background: @c_ctl2; }
.lr-btn:active { background: mix(@c_ctl2, @c_ink, 0.08); }
.lr-btn:disabled { color: @c_mute; }
.lr-btn:checked { box-shadow: inset 0 0 0 2px @c_accent; background: @c_ctl2; }
.lr-btn.go { background: @c_accent; color: @c_on; }
.lr-btn.go:hover { background: mix(@c_accent, @c_ink, 0.14); }
.lr-btn.go:disabled { background: none; color: @c_mute; }
.lr-btn.big { min-height: 48px; padding: 0 22px; font-size: 1.12em; }
.lr-face .lr-btn:not(.go), .lr-notice .lr-btn:not(.go) { background: @c_ctl2; }
.lr-face .lr-btn:not(.go):hover, .lr-notice .lr-btn:not(.go):hover { background: mix(@c_ctl2, @c_ink, 0.1); }
.lr-notice .lr-btn { min-height: 32px; padding: 0 14px; }
.lr-btn.small { min-height: 30px; padding: 0 12px; }
.lr-field { min-height: @BTN@; border-radius: @ROUND@; background: @c_ctl; color: @c_ink; padding: 0 13px; box-shadow: none; outline-offset: 0; }
.lr-field:focus-within { outline: 2px solid @c_accent; }
.lr-field image { color: @c_mute; }
.lr-field > text > placeholder { color: @c_mute; }
.lr-hex { min-width: 84px; font-feature-settings: "tnum"; }
dropdown.lr-pick > button { min-height: @BTN@; border-radius: @ROUND@; background: @c_ctl; color: @c_ink; font-weight: 400; padding: 0 12px; box-shadow: none; }
dropdown.lr-pick > button:hover { background: @c_ctl2; }
.lr-seg { background: @c_ctl; border-radius: @ROUND@; padding: 3px; }
.lr-seg button { min-height: 28px; padding: 0 7px; border-radius: @ROUND@; font-weight: 400; font-size: 0.93em; color: @c_mute; background: none; box-shadow: none; }
.lr-seg button:hover { color: @c_ink; }
.lr-seg button:checked { background: @c_ctl2; color: @c_ink; font-weight: 700; }
window.lr switch { min-width: 44px; min-height: 26px; padding: 0; border-radius: 99px; background: @c_ctl2; }
window.lr switch > image { -gtk-icon-size: 1px; margin: 0; padding: 0; opacity: 0; }
window.lr switch > slider { min-width: 18px; min-height: 18px; background: @c_mute; border-radius: 99px; margin: 4px 2px; box-shadow: none; }
window.lr switch:checked { background: @c_accent; }
window.lr switch:checked > slider { background: @c_on; }
window.lr checkbutton.lr-check > check { min-width: 18px; min-height: 18px; border-radius: 6px; background: @c_ctl2; border: none; box-shadow: none; color: transparent; }
window.lr checkbutton.lr-check > check:checked { background: @c_accent; color: @c_on; }
scale.lr-range { padding: 8px 0; min-height: 8px; }
scale.lr-range > trough { min-height: 6px; border-radius: 9px; background: @c_ctl2; }
scale.lr-range > trough > highlight { min-height: 6px; border-radius: 9px; background: @c_accent; }
scale.lr-range > trough > slider { min-width: 20px; min-height: 20px; margin: -7px; border-radius: 99px; background: @c_ink; box-shadow: 0 1px 4px alpha(black, 0.4); }
scale.lr-mix { padding: 0; min-height: 24px; }
scale.lr-mix > trough { min-height: 24px; background: none; border-radius: 99px; }
scale.lr-mix > trough > highlight { background: none; }
scale.lr-mix > trough > slider { min-width: 16px; min-height: 16px; margin: 0; border-radius: 99px; background: none; border: 4px solid white; box-shadow: 0 0 0 1.5px alpha(black, 0.55), inset 0 0 0 1.5px alpha(black, 0.55); }

/* ---------- side panel ---------- */
.lr-panel { background: @c_panel; }
.lr-inside { padding: 18px 20px 26px 20px; }
.lr-tabs button { font-size: 0.86em; font-weight: 400; padding: 9px 4px; border-radius: 14px; color: @c_mute; background: none; box-shadow: none; }
.lr-tabs button:hover { color: @c_ink; }
.lr-tabs button:checked { background: @c_ctl; color: @c_ink; }
.lr-row { padding: @ROW@ 0; }
.lr-list button, .lr-slots button { font-weight: 400; background: none; box-shadow: none; padding: @Y@ 12px; border-radius: @ROUND@; min-height: 22px; }
.lr-slots button { padding: 4px 6px 4px 4px; }
.lr-list button:hover, .lr-slots button:hover { background: @c_ctl; }
.lr-list button:checked, .lr-slots button:checked { background: @c_ctl; font-weight: 700; }
.lr-list button.tall { border-radius: 14px; }
.lr-list button.look:checked { box-shadow: inset 0 0 0 2px @c_accent; }
.lr-list.soft button { border-radius: @SOFT@; }
.lr-list button image { opacity: 0.92; }
.lr-link { background: none; box-shadow: none; padding: 2px 4px; min-height: 20px; color: @c_link; font-weight: 600; }
.lr-link:hover { text-decoration: underline; background: none; }
.lr-link.quiet { color: @c_mute; font-weight: 400; }
.lr-fold { border-top: 1px solid @c_line; }
.lr-fold > button { background: none; box-shadow: none; border-radius: 0; padding: 11px 2px; font-weight: 600; }
.lr-fold > button:hover { background: none; color: @c_link; }
.lr-fold .lr-turn { transition: transform 150ms ease; }
.lr-fold > button:checked .lr-turn { transform: rotate(90deg); }
.lr-only { border-top: 1px solid @c_line; padding-top: 14px; margin-top: 8px; }
.lr-foot { background: @c_panel; border-top: 1px solid @c_line; padding: 12px 20px 16px 20px; }
.lr-facts > * { border-top: 1px solid @c_line; padding: 8px 0; }
.lr-pic { padding: 4px; background: none; box-shadow: none; border-radius: 12px; font-weight: 400; color: @c_mute; }
.lr-pic:hover { color: @c_ink; background: none; }
.lr-pic:checked { color: @c_ink; font-weight: 700; }
.lr-swatches { border-radius: 10px; }
.lr-swatches button { padding: 0; min-height: 28px; min-width: 0; border-radius: 0; background: none; box-shadow: none; }
.lr-ok { color: @c_link; }
.lr-code { font-family: "JetBrains Mono", monospace; font-size: 0.84em; background: @c_wall; color: @c_ink; border-radius: 12px; padding: 10px 12px; }
.lr-code text { background: transparent; }
.lr-cmd { font-family: "JetBrains Mono", monospace; font-size: 0.84em; background: @c_ctl; border-radius: 10px; padding: 7px 12px; }
.lr-done { color: @c_link; font-weight: 700; }

/* ---------- counter ---------- */
.lr-face { background: @c_face; padding: 10px 26px 14px 26px; min-height: 64px; }
.lr-narrow .lr-face { padding: 8px 14px 10px 14px; }
.lr-face .lr-quiet { opacity: 0; transition: opacity 150ms; }
.lr-face:hover .lr-quiet, .lr-face .lr-quiet:focus-visible { opacity: 1; }
.lr-sign { font-size: 0.98em; color: @c_ink; border-left: 3px solid @c_lip; padding: 0 2px 5px 10px; margin: 22px 8px 0 20px; }
.lr-box { background: none; box-shadow: none; padding: 8px 6px 4px 6px; border-radius: 14px; font-weight: 400; color: @c_mute; }
.lr-box.big { padding: 0; }
.lr-box:hover { color: @c_ink; background: none; }
.lr-box:focus-visible { outline: none; }
.lr-box.on { color: @c_ink; font-weight: 700; }
.lr-box label { font-size: 0.9em; }
.lr-nudge { min-width: 34px; min-height: 34px; padding: 0; border-radius: 99px; background: @c_panel; color: @c_ink; opacity: 0; transition: opacity 150ms; }
.lr-flip image { transform: rotate(180deg); }
.lr-tray { transition: transform 180ms cubic-bezier(.3, 1.3, .5, 1); }
.lr-box:hover .lr-tray { transform: translateY(-4px); }
.lr-shelf:hover .lr-nudge, .lr-nudge:focus-visible { opacity: 1; }

/* ---------- pages ---------- */
.lr-app { background: none; box-shadow: none; padding: 0; border-radius: 12px; }
.lr-app:hover { background: none; }
.lr-boot { background: mix(@c_wall, black, 0.2); }
.lr-jump { background: @c_wall; padding: 12px 20px 10px 20px; }
.lr-jump button { font-weight: 600; font-size: 0.95em; padding: 6px 8px 7px 8px; border-radius: 12px; background: none; box-shadow: none; }
.lr-jump button:hover { background: @c_ctl; }
.lr-wall .lr-btn, .lr-wall .lr-field, .lr-wall .lr-seg, .lr-wall .lr-cmd, .lr-wall dropdown.lr-pick > button { background: @c_ctl2; }
.lr-wall .lr-btn:hover, .lr-wall dropdown.lr-pick > button:hover { background: mix(@c_ctl2, @c_ink, 0.1); }
.lr-wall .lr-btn.go { background: @c_accent; }
.lr-wall .lr-seg button:checked { background: mix(@c_ctl2, @c_ink, 0.16); }
.lr-wall switch:not(:checked) { background: mix(@c_ctl2, @c_ink, 0.08); }
.lr-wall .lr-list button:hover { background: @c_ctl2; }
.lr-set > * { padding-bottom: 30px; }
.lr-set > * + * { border-top: 1px solid @c_line; padding-top: 26px; }
.lr-item { border-top: 1px solid @c_line; padding: 11px 0; }
.lr-menu { padding: 4px; }
.lr-menu button { font-weight: 400; background: none; box-shadow: none; border-radius: 12px; padding: 7px 10px; }
.lr-menu button:hover, .lr-menu button:focus { background: @c_ctl; }
popover.lr-pop > contents { border-radius: 20px; background: @c_panel; }
.lr-search entry { font-size: 1.3em; min-height: 48px; background: none; box-shadow: none; outline: none; }
.lr-hits row { border-radius: 14px; padding: 7px 12px; }
.lr-hits, .lr-hits row { background: none; }
.lr-hits row:selected, .lr-hits row:hover { background: @c_ctl; color: @c_ink; }
window.lr toast { background: @c_ink; color: @c_wall; border-radius: @ROUND@; }
window.lr toast button { color: @c_wall; background: alpha(@c_wall, 0.12); border-radius: @ROUND@; padding: 4px 16px; }
window.lr toast button:hover { background: alpha(@c_wall, 0.22); }
window.lr toast button.circular { background: none; padding: 5px; min-width: 24px; }
window.lr dialog.alert button { background: @c_ctl2; border-radius: @ROUND@; padding: 9px 14px; }
window.lr dialog.alert button.suggested-action { background: @c_accent; color: @c_on; }
window.lr dialog.alert button.destructive-action { background: @destructive_bg_color; color: @destructive_fg_color; }
window.lr dialog.alert button:hover { filter: brightness(1.12); }
window.lr dialog sheet, window.lr floating-sheet > sheet { border-radius: @BIG@; background: @c_panel; color: @c_ink; }
window.lr button:focus-visible, window.lr dropdown > button:focus-visible, window.lr scale:focus-visible, window.lr switch:focus-visible { outline: 2px solid @c_accent; outline-offset: 2px; }
window.lr scrollbar { background: none; border: none; }
"""
