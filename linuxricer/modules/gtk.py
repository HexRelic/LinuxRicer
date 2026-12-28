"""GTK colour layer (libadwaita apps) and the generated 'LinuxRicer' GTK2/3/4 + xfwm4 theme."""

from __future__ import annotations

import io
import math
import re

import cairo

from ..core import color as C
from ..core import desktop as D
from ..core import env as E
from ..core import fsutil, ports, refresh
from ..core.actions import FileWrite, GSet, Plan
from ..core.paths import CONFIG, DATA, TEMPLATES
from ..core.state import DRAWN, Rice
from ..core.steady import steady
from .base import Context, Module, Option, by_flavor
from . import panels
from .drawn import CHOICES, borders, by_look, css as drawn_css, look_option


def adw_colors(c: dict[str, str], dark: bool) -> dict[str, str]:
    shade = "rgba(0, 0, 0, 0.36)" if dark else "rgba(0, 0, 0, 0.07)"
    return {
        "accent_color": C.ensure_contrast(c["accent"], c["bg"], 3.0), "accent_bg_color": c["accent"],
        "accent_fg_color": c["accent_fg"],
        "destructive_color": c["red"], "destructive_bg_color": c["red"], "destructive_fg_color": C.best_fg(c["red"]),
        "success_color": c["green"], "success_bg_color": c["green"], "success_fg_color": C.best_fg(c["green"]),
        "warning_color": c["yellow"], "warning_bg_color": c["yellow"], "warning_fg_color": C.best_fg(c["yellow"]),
        "error_color": c["red"], "error_bg_color": c["red"], "error_fg_color": C.best_fg(c["red"]),
        "window_bg_color": c["bg"], "window_fg_color": c["fg"],
        "view_bg_color": c["bg_deep"], "view_fg_color": c["fg"],
        "headerbar_bg_color": c["bg_alt"], "headerbar_fg_color": c["fg"], "headerbar_border_color": c["border"],
        "headerbar_backdrop_color": c["bg"], "headerbar_shade_color": shade, "headerbar_darker_shade_color": shade,
        "sidebar_bg_color": c["bg_alt"], "sidebar_fg_color": c["fg"], "sidebar_backdrop_color": c["bg"],
        "sidebar_border_color": c["border"], "sidebar_shade_color": shade,
        "secondary_sidebar_bg_color": c["bg"], "secondary_sidebar_fg_color": c["fg"],
        "secondary_sidebar_backdrop_color": c["bg"], "secondary_sidebar_border_color": c["border"],
        "secondary_sidebar_shade_color": shade,
        "card_bg_color": c["surface"], "card_fg_color": c["fg"], "card_shade_color": shade,
        "dialog_bg_color": c["bg_alt"], "dialog_fg_color": c["fg"],
        "popover_bg_color": c["surface"], "popover_fg_color": c["fg"], "popover_shade_color": shade,
        "thumbnail_bg_color": c["surface"], "thumbnail_fg_color": c["fg"],
        "shade_color": shade, "scrollbar_outline_color": "rgba(0, 0, 0, 0.5)" if dark else "rgba(255, 255, 255, 0.6)",
    }


def color_layer(ctx_c: dict[str, str], dark: bool, accent_only: bool = False, gtk3: bool = False) -> str:
    cols = adw_colors(ctx_c, dark)
    if accent_only:
        cols = {k: v for k, v in cols.items() if k.startswith("accent")}
    defs = "\n".join(f"@define-color {k} {v};" for k, v in cols.items())
    if gtk3:
        return defs  # it has no variables, and says so at every start of a program
    var = "\n".join(f"  --{k.replace('_', '-')}: {v};" for k, v in cols.items())
    return f"{defs}\n:root {{\n{var}\n}}"


def picked_css(c: dict[str, str]) -> str:
    """The rectangle you draw over files, and selected words, for GTK 3 and 4. A theme of its own starts from nothing, so
    these have to be said. Thunar and the Xfce desktop paint the rectangle over the files, as one more class of the whole
    view: if nothing is said about it, it gets the ground of that view and hides them. Four times the class, because what a
    theme says about views comes with states of its own."""
    line = next((x for x in (c["accent"], c["accent2"]) if C.contrast(x, c["bg_deep"]) >= 3), c["fg"])
    four = ".rubberband" * 4
    return f"""
/* ---- what you pick ---- */
rubberband, treeview.view rubberband, flowbox rubberband, gridview > rubberband, columnview.view > rubberband, {four}, #xfdesktop-icon-view{four}, #xfdesktop-icon-view rubberband {{
  background-color: {C.rgba(line, 0.22)}; background-image: none; border: 1px solid {line}; border-radius: 2px; box-shadow: none; }}
selection, label selection, entry selection, entry selection:focus, textview text selection, textview text selection:focus, .view text selection {{
  background-color: {c["selection"]}; color: {c["sel_fg"]}; }}
"""


def picked_row(c: dict[str, str]) -> str:
    """Behind a chosen row of a list: a breath of the accent, as strong as it has to be."""
    return C.tinted(C.mix(c["bg_deep"], c["accent"], 0.22), c["bg_deep"], c["fg"])


def pasteup_css(v: dict[str, str], gtk3: bool = False) -> str:
    """The Wildstyle 'paste-up' treatment: every surface is a sticker cut with
    an ink keyline and dropped with a hard, blur-free offset shadow; active
    things get a lime rail, focus gets a magenta bracket. ``v`` maps role
    names to CSS colour expressions (literals or @named colours)."""
    ink, acc, acc_fg, hot, glint = v["ink"], v["accent"], v["accent_fg"], v["hot"], v["line_hot"]
    cut = "14px 5px 14px 5px"
    cut_alt = "6px 15px 6px 15px"
    sm = "12px 4px 12px 4px"
    css = f"""
/* ---- paste-up (Wildstyle) ---- */
button:not(.flat):not(.image-button):not(.circular), spinbutton, combobox button, dropdown > button {{
  border: 2px solid {ink}; border-radius: {sm}; box-shadow: 3px 3px 0 {ink}; }}
button:not(.flat):active, button:not(.flat):checked {{ box-shadow: 1px 1px 0 {ink}; }}
button.suggested-action, button.default {{ background: {acc}; color: {acc_fg}; border: 2px solid {ink};
  box-shadow: 3px 3px 0 {ink}; font-weight: 800; }}
button.destructive-action {{ border: 2px solid {ink}; box-shadow: 3px 3px 0 {ink}; }}
entry, searchbar entry {{ border: 2px solid {ink}; border-radius: {cut_alt}; box-shadow: inset 0 0 0 1px {glint}; }}
entry:focus-within, entry:focus {{ box-shadow: inset 3px 3px 0 -1px {hot}, inset 0 0 0 1px {glint}; }}
popover > contents, popover.menu > contents, tooltip.background, .osd, menu {{
  border: 2px solid {ink}; border-radius: {cut}; box-shadow: 0 0 0 1px {glint}, 5px 5px 0 {ink}; }}
notebook > header tab:checked {{ box-shadow: inset 0 -3px {acc}; }}
headerbar, .titlebar {{ box-shadow: inset 0 -2px alpha({acc}, 0.55); }}
row:selected, .navigation-sidebar row:selected {{ box-shadow: inset 3px 0 {acc}; }}
switch:checked {{ background: {acc}; }}
switch {{ border: 2px solid {ink}; }}
switch > slider, switch slider {{ border: 2px solid {ink}; }}
checkbutton check:checked, check:checked, checkbutton radio:checked, radio:checked {{ background: {acc}; color: {acc_fg}; border-color: {ink}; }}
progressbar progress, progressbar > trough > progress, scale highlight, scale > trough > highlight {{ background: {acc}; }}
scrollbar slider:hover {{ background: {acc}; }}
"""
    if not gtk3:  # GTK 4 draws the box itself as a shadow, without a border
        css += f"""
check:checked, radio:checked {{ box-shadow: inset 0 0 0 2px {ink}; }}
.card, .boxed-list, list.boxed-list, .view.card {{ border: 2px solid {ink}; border-radius: {cut};
  box-shadow: 0 0 0 1px {glint}, 5px 5px 0 {ink}; }}
.boxed-list > row:first-child {{ border-top-left-radius: 14px; border-top-right-radius: 5px; }}
.boxed-list > row:last-child {{ border-bottom-left-radius: 14px; border-bottom-right-radius: 5px; }}
window.dialog .dialog-contents, dialog.alert .message-area, sheet {{ border-radius: {cut}; }}
"""
    return css


def pasteup_literals(c: dict[str, str]) -> dict[str, str]:
    return {"ink": c["ink"], "accent": c["accent"], "accent_fg": c["accent_fg"], "hot": c["accent2"],
            "line_hot": c["line_hot"]}


OPENBAR_MARK = "Open Bar GTK CSS"
OPENBAR, OPENBAR_SCHEMA = "openbar@neuromorph", "org.gnome.shell.extensions.openbar"
# programs that read their colours when they start: process name -> what people call it
GTK_APPS = {"gnome-text-editor": "Text Editor", "gnome-control-center": "Settings", "gnome-calculator": "Calculator", "gnome-calendar": "Calendar",
            "gnome-tweaks": "Tweaks", "gnome-system-monitor": "System Monitor", "resources": "Resources", "papers": "Papers", "loupe": "Image Viewer",
            "gnome-disks": "Disks", "baobab": "Disk Usage", "gnome-weather": "Weather", "gnome-clocks": "Clocks", "ptyxis": "Ptyxis"}


def openbar_leaves_gtk() -> list[GSet]:
    """Open Bar can write ~/.config/gtk-4.0/gtk.css as well, and does it again whenever it starts: at every login and
    unlock, and when any extension before it is switched. Whoever writes last wins, so only one may write."""
    from .gnome import ext_set
    return ext_set([OPENBAR], OPENBAR_SCHEMA, "apply-gtk", "false")


class GtkColors(Module):
    id = "gtk_colors"
    name = "GTK & libadwaita colours"
    category = "desktop"
    icon = "lr-palette-symbolic"
    description = ("Recolours GNOME/libadwaita apps (Files, Settings, Text Editor…) and Adwaita GTK3 apps "
                   "through ~/.config/gtk-4.0 and gtk-3.0. Works on every desktop.")
    binaries = ["gtk4-launch", "gsettings"]
    options = [Option("scope", "What to recolour", "choice", "full",
                      choices=[("full", "Everything (backgrounds, sidebars, accent)"), ("accent", "Accent colour only")]),
               Option("gtk3", "Also GTK3 apps", "bool", True),
               Option("pasteup", "Graffiti paste-up styling", "bool", by_flavor(False, graffiti=True),
                      subtitle="Ink keylines, hard offset shadows and cut corners on cards, buttons and menus"),
               look_option("Frames, buttons, menus and lists as in one of the drawn rices, in your colours")]
    apply_note = "Files opens again by itself. Other open GTK apps show the colours after a restart. Flatpak apps need theme access (see the Flatpak page)."
    restart = GTK_APPS

    def plan(self, ctx: Context) -> Plan:
        body, body3 = (color_layer(ctx.c, ctx.dark, ctx.o["scope"] == "accent", gtk3) for gtk3 in (False, True))
        both = (picked_css(ctx.c) if ctx.o["scope"] == "full" else "") + ("\n" + pasteup_css(pasteup_literals(ctx.c)) if ctx.o["pasteup"] else "")
        body, body3 = body + both, body3 + both
        if ctx.o["look"] in DRAWN and ctx.o["scope"] == "full":
            body += "\n" + drawn_css.gtk4(ctx.o["look"], ctx.c, ctx.dark, ctx.fonts["title"])
            body3 += "\n" + drawn_css.gtk3(ctx.o["look"], ctx.c, ctx.dark, ctx.fonts["title"])
        body, body3 = steady(body), steady(body3)
        plan = Plan("GTK colours").add(FileWrite(CONFIG / "gtk-4.0/gtk.css", lambda old: fsutil.upsert_block(
            old, "colors", f"/* palette: {ctx.p.name} */\n{body}", fsutil.CSS), part="colors"))
        if ctx.o["gtk3"]:
            c = ctx.c
            g3 = "\n".join([
                f"@define-color theme_bg_color {c['bg']};", f"@define-color theme_fg_color {c['fg']};",
                f"@define-color theme_base_color {c['bg_deep']};", f"@define-color theme_text_color {c['fg']};",
                f"@define-color theme_selected_bg_color {c['accent']};", f"@define-color theme_selected_fg_color {c['accent_fg']};",
                f"@define-color insensitive_bg_color {c['bg_alt']};", f"@define-color insensitive_fg_color {c['muted']};",
                f"@define-color borders {c['border']};", f"@define-color unfocused_borders {c['border']};",
                body3 if ctx.o["scope"] == "full" else ""])
            if "gtk_theme" in ctx.also and ctx.env.desktop not in D.WM_SESSIONS:
                # An open GTK 3 program never reads this file again, but it does load a new theme: the old colours would lie on top of it.
                g3 = "/* these colours are in the LinuxRicer theme */"
            plan.add(FileWrite(CONFIG / "gtk-3.0/gtk.css", lambda old: fsutil.upsert_block(old, "colors", g3, fsutil.CSS)))
        plan.add(*openbar_leaves_gtk())
        if ctx.reload:
            plan.add(*(refresh.command(kind, CONFIG / "gtk-4.0/gtk.css") for kind in ("files", "frames")))
        return plan


# ===================================================================== theme
def gtk3_palette(c: dict[str, str], dark: bool) -> str:
    m = {
        "t_bg": c["bg"], "t_bg_alt": c["bg_alt"], "t_base": c["bg_deep"], "t_elevated": c["surface"],
        "t_overlay": c["surface_hi"], "t_border": c["border"], "t_border_hi": c["accent2"],
        "t_separator": C.mix(c["border"], c["bg"], 0.3), "t_fg": c["fg"], "t_fg_dim": C.mix(c["fg"], c["muted"], 0.5),
        "t_fg_off": c["muted"], "t_ink": c["bg"], "t_accent": c["accent"], "t_accent_hover": c["accent_hover"],
        "t_accent_active": c["accent_active"], "t_accent_fg": c["accent_fg"], "t_cyan": c["accent2"],
        "t_yellow": c["yellow"], "t_success": c["green"], "t_warning": c["yellow"], "t_error": c["red"],
    }
    return "\n".join(f"@define-color {k} {v};" for k, v in m.items())


def gtk4_palette(c: dict[str, str], dark: bool) -> str:
    cols = adw_colors(c, dark)
    cols.update({"insensitive_bg_color": c["bg_alt"], "insensitive_fg_color": c["muted"], "borders": c["border"],
                 "border_hi_color": c["accent2"], "picked_row_color": picked_row(c)})
    return "\n".join(f"@define-color {k} {v};" for k, v in cols.items())


def wildstyle_palette(c: dict[str, str], dark: bool) -> str:
    m = {
        "gf_void": c["bg"], "gf_night": c["bg_alt"], "gf_panel": c["surface"], "gf_panel_alt": c["surface_hi"],
        "gf_elevated": C.shift(c["surface"], 0.08, dark), "gf_line": c["border"], "gf_line_hot": c["line_hot"],
        "gf_ink": c["ink"], "gf_text": c["fg"], "gf_text_dim": C.mix(c["fg"], c["muted"], 0.5),
        "gf_text_faint": c["muted"], "gf_lime": c["accent"], "gf_cyan": c["cyan"], "gf_mint": c["br_green"],
        "gf_sun": c["yellow"], "gf_coral": c["orange"], "gf_blue": c["blue"], "gf_magenta": c["accent2"],
        "gf_purple": c["magenta"],
    }
    return "\n".join(f"@define-color {k} {v};" for k, v in m.items())


def debox_gtk3(c: dict[str, str], dark: bool) -> str:
    """The shared flat-structure layer appended to every GTK3 template."""
    m = {
        "lr_bg": c["bg"], "lr_base": c["bg_deep"], "lr_popup": c["surface"],
        "lr_fg": c["fg"], "lr_fg_dim": C.mix(c["fg"], c["muted"], 0.5),
        "lr_sep": C.mix(c["border"], c["bg"], 0.35), "lr_accent": c["accent"], "lr_accent_fg": c["accent_fg"],
        "lr_accent_text": c["accent"] if C.contrast(c["accent"], c["bg"]) >= 3 else c["fg"],
        "lr_tint_hover": C.rgba(c["fg"], 0.07), "lr_tint_active": C.rgba(c["accent"], 0.20),
        "lr_button": C.rgba(c["fg"], 0.10), "lr_button_hover": C.rgba(c["fg"], 0.16), "lr_selected": picked_row(c),
        "lr_warn": c["yellow"], "lr_bad": c["red"], "lr_bad_fg": C.best_fg(c["red"]), "lr_scroll": C.rgba(c["fg"], 0.28), "lr_scroll_hover": C.rgba(c["fg"], 0.45),
    }
    defs = "\n".join(f"@define-color {k} {v};" for k, v in m.items())
    return defs + "\n" + (TEMPLATES / "gtk3-debox.css").read_text(encoding="utf-8") + picked_css(c)


WILDSTYLE_VARS = {"ink": "@gf_ink", "accent": "@gf_lime", "accent_fg": "@gf_ink", "hot": "@gf_magenta",
                  "line_hot": "@gf_line_hot"}


def gtk2_rc(c: dict[str, str]) -> str:
    scheme = (f"fg_color:{c['fg']}\\nbg_color:{c['bg']}\\nbase_color:{c['bg_deep']}\\ntext_color:{c['fg']}\\n"
              f"selected_bg_color:{c['accent']}\\nselected_fg_color:{c['accent_fg']}\\n"
              f"tooltip_bg_color:{c['surface']}\\ntooltip_fg_color:{c['fg']}")
    tpl = (TEMPLATES / "gtk-theme/gtk-2.0/gtkrc").read_text(encoding="utf-8")
    return tpl.replace("@@SCHEME@@", scheme).replace("@@INSENSITIVE@@", c["muted"])


# -------------------------------------------------------------- xfwm4 art
def _surface_bytes(surf: cairo.ImageSurface) -> bytes:
    buf = io.BytesIO()
    surf.write_to_png(buf)
    return buf.getvalue()


def _xpm(surf: cairo.ImageSurface, name: str) -> str:
    """Encode an ARGB32 surface as XPM (alpha < 50% becomes 'None')."""
    surf.flush()
    w, h, stride = surf.get_width(), surf.get_height(), surf.get_stride()
    data = bytes(surf.get_data())
    alphabet = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789#$"
    colors: dict[str, str] = {}
    rows = []
    for y in range(h):
        row = []
        for x in range(w):
            i = y * stride + x * 4
            b, g, r, a = data[i], data[i + 1], data[i + 2], data[i + 3]
            if a < 128:
                key = "None"
            else:
                # un-premultiply
                key = "#%02x%02x%02x" % (min(255, r * 255 // a), min(255, g * 255 // a), min(255, b * 255 // a))
            if key not in colors:
                n = len(colors)
                colors[key] = alphabet[n // 64 % 64] + alphabet[n % 64]
            row.append(colors[key])
        rows.append("".join(row))
    out = ["/* XPM */", f"static char * {name.replace('-', '_')}[] = {{", f'"{w} {h} {len(colors)} 2",']
    out += [f'"{k} c {v}",' for v, k in colors.items()]
    out += [f'"{r}",' for r in rows]
    out[-1] = out[-1].rstrip(",")
    out.append("};")
    return "\n".join(out) + "\n"


def _rgb(ctx, hex_, a=1.0):
    r, g, b = C.to_rgbf(hex_)
    ctx.set_source_rgba(r, g, b, a)


def xfwm_theme(c: dict[str, str], height: int, radius: int, style: str, align: str, dark: bool) -> dict[str, bytes | str]:
    files: dict[str, bytes | str] = {}
    H = max(22, min(48, height))
    R = max(0, min(14, radius))
    B, line, bar = borders.frame(style, c, dark) if style in DRAWN else (1, c["border"], c["bg_alt"])
    tb = {"active": bar, "inactive": C.mix(bar, c["bg"], 0.5)}
    edge = {"active": line, "inactive": C.mix(line, c["bg"], 0.4)}
    paint = style == "paint"
    # bottom rule of the title bar: a lime rail on the active window in paint style
    rail = {"active": (c["accent"], 2, 1.0) if paint else (edge["active"], 1, 0.6),
            "inactive": (edge["inactive"], 1, 0.6)}

    def top_line(cr: cairo.Context, w: float, state: str) -> None:
        """A drawn frame goes on over the title."""
        if style in DRAWN:
            _rgb(cr, edge[state])
            cr.rectangle(0, 0, w, B)
            cr.fill()

    def emit(name: str, surf: cairo.ImageSurface):
        files[f"{name}.png"] = _surface_bytes(surf)
        files[f"{name}.xpm"] = _xpm(surf, name)

    for state in ("active", "inactive"):
        # title pieces: solid with a hairline at the bottom
        for i in range(1, 6):
            s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 4, H)
            cx = cairo.Context(s)
            _rgb(cx, tb[state])
            cx.paint()
            rc, rw, ra = rail[state]
            _rgb(cx, rc, ra)
            cx.rectangle(0, H - rw, 4, rw)
            cx.fill()
            top_line(cx, 4, state)
            emit(f"title-{i}-{state}", s)
        # top corners with smooth anti-aliased rounding
        for side in ("left", "right"):
            W = max(R, 1) + B
            s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
            cx = cairo.Context(s)
            if side == "right":
                cx.translate(W, 0)
                cx.scale(-1, 1)
            cx.new_path()
            cx.move_to(0, H)
            if R:
                cx.arc(R + 0.5, R + 0.5, R + 0.5, math.pi, 1.5 * math.pi)
            else:
                cx.line_to(0, 0)
            cx.line_to(W, 0)
            cx.line_to(W, H)
            cx.close_path()
            _rgb(cx, edge[state])
            cx.fill()
            cx.new_path()
            cx.move_to(B, H)
            if R:
                cx.arc(R + 0.5, R + 0.5, R + 0.5 - B, math.pi, 1.5 * math.pi)
            else:
                cx.line_to(B, B)
            cx.line_to(W, B)
            cx.line_to(W, H)
            cx.close_path()
            _rgb(cx, tb[state])
            cx.fill()
            rc, rw, ra = rail[state]
            _rgb(cx, rc, ra)
            cx.rectangle(B, H - rw, W, rw)
            cx.fill()
            emit(f"top-{side}-{state}", s)
        for name, w, h in (("left", B, 8), ("right", B, 8), ("bottom", 8, B), ("bottom-left", B, B), ("bottom-right", B, B)):
            s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
            cx = cairo.Context(s)
            _rgb(cx, edge[state])
            cx.paint()
            emit(f"{name}-{state}", s)

    # buttons
    BW = H if style in ("glyph", "paint") else int(H * 0.86) if style in DRAWN else max(18, int(H * 0.72))
    paint_col = {"close": c["accent2"], "hide": c["yellow"], "maximize": c["cyan"], "maximize-toggled": c["cyan"],
                 "menu": c["accent"], "shade": c["blue"], "shade-toggled": c["blue"], "stick": c["magenta"],
                 "stick-toggled": c["magenta"]}
    dot = {"close": c["red"], "hide": c["yellow"], "maximize": c["green"], "maximize-toggled": c["green"],
           "menu": c["accent2"], "shade": c["blue"], "shade-toggled": c["blue"], "stick": c["magenta"],
           "stick-toggled": c["magenta"]}
    for btn in dot:
        for st in ("active", "inactive", "prelight", "pressed"):
            s = cairo.ImageSurface(cairo.FORMAT_ARGB32, BW, H)
            cx = cairo.Context(s)
            _rgb(cx, tb["inactive" if st == "inactive" else "active"])
            cx.paint()
            rc, rw, ra = rail["inactive" if st == "inactive" else "active"]
            _rgb(cx, rc, ra)
            cx.rectangle(0, H - rw, BW, rw)
            cx.fill()
            top_line(cx, BW, "inactive" if st == "inactive" else "active")
            mx, my = BW / 2, H / 2
            if style in DRAWN:
                borders.button(cx, style, c, dark, btn, st, BW, H, _glyph)
            elif paint:
                col = paint_col[btn]
                if not dark and st in ("prelight", "pressed"):
                    col = C.saturate(C.lighten(col, 0.16), 0.25)  # paint, not ink, on light walls
                if st in ("prelight", "pressed"):
                    # a cut sticker chip filled with the button's paint, ink keyline
                    w_, h_ = H * 0.62, H * 0.52
                    x_, y_ = mx - w_ / 2, my - h_ / 2
                    if st == "pressed":
                        x_, y_ = x_ + 1, y_ + 1
                    else:
                        _rgb(cx, c["ink"])
                        _round_rect(cx, x_ + 2, y_ + 2, w_, h_, 3)
                        cx.fill()
                    _rgb(cx, col)
                    _round_rect(cx, x_, y_, w_, h_, 3)
                    cx.fill_preserve()
                    _rgb(cx, c["ink"])
                    cx.set_line_width(1.5)
                    cx.stroke()
                    glyph_col = c["ink"]
                    gx, gy = x_ + w_ / 2, y_ + h_ / 2
                else:
                    glyph_col = col if st == "active" else c["muted"]
                    gx, gy = mx, my
                _rgb(cx, glyph_col)
                cx.set_line_width(max(1.6, H / 18))
                _glyph(cx, btn, gx, gy, H * 0.15)
            elif style == "dots":
                r = max(5.0, H * 0.21)
                col = dot[btn] if st != "inactive" else C.mix(c["muted"], tb["inactive"], 0.4)
                if st == "pressed":
                    col = C.shift(col, -0.12, dark)
                _rgb(cx, col)
                cx.arc(mx, my, r, 0, math.tau)
                cx.fill()
                if st in ("prelight", "pressed"):
                    _rgb(cx, C.best_fg(col), 0.75)
                    cx.set_line_width(1.4)
                    _glyph(cx, btn, mx, my, r * 0.48)
            else:
                pill = None
                if st == "prelight":
                    pill = c["red"] if btn == "close" else C.mix(c["surface"], c["fg"], 0.12)
                elif st == "pressed":
                    pill = C.shift(c["red"], -0.1, dark) if btn == "close" else c["surface_hi"]
                if pill:
                    _rgb(cx, pill)
                    pr = H * 0.34
                    cx.arc(mx, my, pr, 0, math.tau)
                    cx.fill()
                glyph_col = c["fg"] if st != "inactive" else c["muted"]
                if btn == "close" and st in ("prelight", "pressed"):
                    glyph_col = C.best_fg(c["red"])
                _rgb(cx, glyph_col)
                cx.set_line_width(max(1.2, H / 22))
                _glyph(cx, btn, mx, my, H * 0.17)
            emit(f"{btn}-{st}", s)

    themerc = "\n".join([
        "# LinuxRicer xfwm4 theme (generated)", f"button_offset={max(4, R // 2)}", "button_spacing=2",
        "full_width_title=true", f"title_alignment={align}", "title_horizontal_offset=8",
        "title_vertical_offset_active=0", "title_vertical_offset_inactive=0", "title_shadow_active=false",
        "title_shadow_inactive=false", "show_app_icon=true", "maximized_offset=0",
        f"active_text_color={c['fg']}", f"inactive_text_color={c['muted']}",
        f"active_border_color={c['accent']}", f"inactive_border_color={c['border']}",
        f"active_color_1={bar}", f"active_color_2={bar}",
        f"inactive_color_1={tb['inactive']}", f"inactive_color_2={tb['inactive']}",
        "shadow_delta_x=0", "shadow_delta_y=-4", "shadow_delta_width=0", "shadow_delta_height=0",
        "shadow_opacity=55"]) + "\n"
    files["themerc"] = themerc
    return files


def _round_rect(cx, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    cx.new_path()
    cx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    cx.close_path()


def _glyph(cx, btn, mx, my, s):
    cx.set_line_cap(cairo.LINE_CAP_ROUND)
    cx.set_line_join(cairo.LINE_JOIN_ROUND)
    if btn == "close":
        cx.move_to(mx - s, my - s)
        cx.line_to(mx + s, my + s)
        cx.move_to(mx + s, my - s)
        cx.line_to(mx - s, my + s)
    elif btn == "hide":
        cx.move_to(mx - s, my + s * 0.4)
        cx.line_to(mx + s, my + s * 0.4)
    elif btn == "maximize":
        _round_rect(cx, mx - s, my - s, 2 * s, 2 * s, s * 0.3)
    elif btn == "maximize-toggled":
        _round_rect(cx, mx - s * 0.75, my - s * 0.25, 1.5 * s, 1.25 * s, s * 0.2)
        cx.move_to(mx - s * 0.25, my - s * 0.75)
        cx.line_to(mx + s, my - s * 0.75)
        cx.line_to(mx + s, my + s * 0.5)
    elif btn in ("shade", "shade-toggled"):
        d = -1 if btn == "shade" else 1
        cx.move_to(mx - s, my - d * s * 0.4)
        cx.line_to(mx, my + d * s * 0.5)
        cx.line_to(mx + s, my - d * s * 0.4)
    elif btn in ("stick", "stick-toggled"):
        cx.arc(mx, my, s * 0.55, 0, math.tau)
        if btn == "stick-toggled":
            cx.fill_preserve()
    elif btn == "menu":
        for dy in (-0.6, 0, 0.6):
            cx.move_to(mx - s, my + dy * s)
            cx.line_to(mx + s, my + dy * s)
    cx.stroke()


THEME_NAME = "LinuxRicer"


def _default_template(ctx: Context) -> str:
    fam = ports.family(ctx.p)
    if fam and fam[0] == "starfield" and ctx.style.get("flavor") not in DRAWN:
        return "starfield"
    return by_flavor("cybernetrunner", graffiti="wildstyle")(ctx)


def starfield_gtk3(c: dict[str, str], dark: bool) -> str:
    """The Starfield rice's GTK3 theme with its colour tokens taken from the palette."""
    css = (ports.PORTS / "starfield/gtk/gtk-3.0/gtk.css").read_text(encoding="utf-8")
    tokens = {
        "void_bg": c["bg"], "panel_bg": c["surface"], "panel_bg_hover": C.shift(c["surface"], 0.05, dark),
        "text_primary": c["fg"], "text_dim": c["muted"], "text_faint": C.mix(c["muted"], c["bg"], 0.3),
        "accent_orange": c["accent"], "accent_deep": C.ensure_contrast(c["accent"], c["bg"], 4.5),
        "ribbon_gold": c["accent2"], "ribbon_navy": c["blue"],
        "ribbon_crimson": c["red"], "border_hairline": c["border"],
    }
    for k, v in tokens.items():
        css = re.sub(rf"(@define-color {k}) [^;]+;", rf"\1 {v};", css)
    # fonts are the desktop's business, and GTK 3 can't read how the ticks are written there: it has the same ones itself.
    # Colours that were spelled out literally follow the tokens.
    css = re.sub(r"\n\s*(?:font-family|-gtk-icon-source):[^;]*;", "", css)
    css = css.replace("#3A5F94", C.shift(tokens["ribbon_navy"], 0.08, dark)).replace("#C04040", C.shift(c["red"], 0.08, dark))
    on_navy = C.best_fg(c["blue"], "#ffffff", c["bg"])
    css += (f"\nbutton.suggested-action, button.suggested-action:hover {{ color: {on_navy}; }}\n"
            f"button.destructive-action, button.destructive-action:hover {{ color: {C.best_fg(c['red'])}; }}\n"
            # it says nothing about switches
            "switch { background-color: @panel_bg; border: 1px solid @text_faint; border-radius: 99px; color: @text_primary; }\n"
            f"switch:checked {{ background-color: @ribbon_navy; border-color: @ribbon_navy; color: {on_navy}; }}\nswitch:disabled {{ opacity: 0.5; }}\n"
            "switch slider { min-width: 18px; min-height: 18px; margin: 3px; border-radius: 99px; background-color: currentColor; }\n")
    return css


# Cinnamon draws the frame around programs without a title bar of their own, with no room for a shadow: what falls outside is painted black.
# And its desktop is a window of Nemo with its icons in a notebook: the wallpaper shows through it
_ND = "window.background.nemo-desktop-window"
FOR_CINNAMON = f"\n.ssd decoration, .ssd decoration:backdrop {{ box-shadow: none; margin: 0; }}\n{', '.join(_ND + x for x in ('', ':backdrop', ' notebook', ' notebook:hover', ' notebook:backdrop', ' notebook > stack'))} {{ background: none; background-color: transparent; border: none; box-shadow: none; }}\n"


GTK4_OWN = '@import url("resource:///org/gtk/libgtk/theme/Default/Default-{}.css");\n'  # a theme takes its place, and has to bring it back


class GtkTheme(Module):
    id = "gtk_theme"
    rice_default = False
    name = "LinuxRicer GTK theme"
    category = "desktop"
    icon = "lr-window-symbolic"
    description = ("Builds a complete GTK2/GTK3/GTK4 theme from your palette, with window frames for Xfce and MATE and a panel for Cinnamon, "
                   "and applies it. Perfect for Xfce, Cinnamon, MATE and GNOME's GTK3 apps.")
    binaries = ["gsettings", "xfconf-query"]
    options = [Option("template", "Style", "choice", _default_template,
                      choices=[("cybernetrunner", "HUD (CyberNetrunner)"), ("wildstyle", "Paste-up graffiti (Wildstyle)"),
                               ("starfield", "Flight manual (Starfield)")]),
               Option("apply", "Apply after building", "bool", True),
               Option("libadwaita", "Also restyle libadwaita (GTK4) apps", "bool", True,
                      subtitle="libadwaita ignores GTK themes; this uses ~/.config/gtk-4.0/gtk.css"),
               Option("xfwm", "Build window decorations for Xfce and MATE", "bool", True, group="Window decorations"),
               look_option("Frames, buttons, menus and lists as in one of the drawn rices, on top of the style"),
               Option("buttons", "Button style", "choice", by_look("glyph", graffiti="paint"),
                      choices=[("glyph", "Glyphs with hover pill"), ("dots", "Coloured dots"),
                               ("paint", "Paint chips (graffiti)"), *CHOICES], group="Window decorations"),
               Option("titlebar", "Title bar height", "int", 32, min=22, max=48, group="Window decorations"),
               Option("radius", "Corner radius", "int", "@style.radius", min=0, max=14, group="Window decorations"),
               Option("align", "Title alignment", "choice", "center",
                      choices=[("left", "Left"), ("center", "Centre"), ("right", "Right")], group="Window decorations")]
    apply_note = "Some applications only pick up the new theme after restarting."

    def by_itself(self) -> bool:
        """Where most programs are GTK 3, new colours are not enough: Adwaita has its own written in, so Thunar would get the words of a dark rice on
        its own white. GNOME's programs are GTK 4 and take the colours."""
        return E.session().desktop in D.GTK3_DESKTOPS

    def plan(self, ctx: Context) -> Plan:
        c, o = ctx.c, ctx.o
        root = DATA / "themes" / THEME_NAME
        wild = o["template"] == "wildstyle"
        if o["template"] == "starfield":
            g3 = starfield_gtk3(c, ctx.dark) + debox_gtk3(c, ctx.dark)
            g4 = (TEMPLATES / "gtk-theme/gtk-4.0/gtk.css").read_text(encoding="utf-8")
            g4 = g4.replace("/*@@PALETTE@@*/", gtk4_palette(c, ctx.dark))
        elif wild:
            pal = wildstyle_palette(c, ctx.dark)
            g3 = (TEMPLATES / "wildstyle-theme/gtk-3.0/gtk.css").read_text(encoding="utf-8")
            g3 = g3.replace("/*@@PALETTE@@*/", pal).replace("/*@@PASTEUP@@*/", pasteup_css(WILDSTYLE_VARS, gtk3=True))
            g3 += debox_gtk3(c, ctx.dark)
            g4 = (TEMPLATES / "wildstyle-theme/gtk-4.0/gtk.css").read_text(encoding="utf-8")
            g4 = g4.replace("/*@@PALETTE@@*/", pal + "\n" + gtk4_palette(c, ctx.dark)).replace(
                "/*@@PASTEUP@@*/", pasteup_css(WILDSTYLE_VARS))
        else:
            g3 = (TEMPLATES / "gtk-theme/gtk-3.0/gtk.css").read_text(encoding="utf-8")
            g3 = g3.replace("/*@@PALETTE@@*/", gtk3_palette(c, ctx.dark)) + debox_gtk3(c, ctx.dark)
            g4 = (TEMPLATES / "gtk-theme/gtk-4.0/gtk.css").read_text(encoding="utf-8")
            g4 = g4.replace("/*@@PALETTE@@*/", gtk4_palette(c, ctx.dark))
        g4 += (TEMPLATES / "gtk4-base.css").read_text(encoding="utf-8") + picked_css(c)
        drawn4 = ""
        if o["look"] in DRAWN:
            g3 += "\n" + drawn_css.gtk3(o["look"], c, ctx.dark, ctx.fonts["title"])
            drawn4 = "\n" + drawn_css.gtk4(o["look"], c, ctx.dark, ctx.fonts["title"])
        g3, g4 = steady(g3 + FOR_CINNAMON), GTK4_OWN.format("dark" if ctx.dark else "light") + steady(g4 + drawn4)
        index = (f"[Desktop Entry]\nType=X-GNOME-Metatheme\nName={THEME_NAME}\nComment={ctx.p.name} - generated by LinuxRicer\n"
                 f"Encoding=UTF-8\n\n[X-GNOME-Metatheme]\nGtkTheme={THEME_NAME}\nMetacityTheme={THEME_NAME}\n"
                 f"IconTheme={ctx.rice.desktop.get('icon_theme') or 'Adwaita'}\nCursorTheme={ctx.rice.desktop.get('cursor_theme') or 'Adwaita'}\n"
                 "ButtonLayout=:minimize,maximize,close\n")
        plan = Plan("LinuxRicer GTK theme").add(
            FileWrite(root / "index.theme", index),
            FileWrite(root / "gtk-3.0/gtk.css", g3), FileWrite(root / "gtk-3.0/gtk-dark.css", '@import url("gtk.css");\n'),
            FileWrite(root / "gtk-4.0/gtk.css", g4), FileWrite(root / "gtk-4.0/gtk-dark.css", '@import url("gtk.css");\n'),
            FileWrite(root / "gtk-2.0/gtkrc", gtk2_rc(c)),
            FileWrite(root / "LICENSE.CyberNetrunner",
                      (TEMPLATES / "gtk-theme/LICENSE.CyberNetrunner").read_text(encoding="utf-8")))
        if wild:
            speckle = (TEMPLATES / "wildstyle-theme/gtk-3.0/assets/speckle.png").read_bytes()
            plan.add(FileWrite(root / "gtk-3.0/assets/speckle.png", speckle),
                     FileWrite(root / "gtk-4.0/assets/speckle.png", speckle),
                     FileWrite(root / "LICENSE.Wildstyle-Graffiti",
                               (TEMPLATES / "wildstyle-theme/LICENSE.Wildstyle-Graffiti").read_text(encoding="utf-8")))
        if o["xfwm"]:
            frames = xfwm_theme(c, o["titlebar"], o["radius"], o["buttons"], o["align"], ctx.dark)
            for name, data in frames.items():
                plan.add(FileWrite(root / "xfwm4" / name, data))
            if ctx.env.desktop == "mate":
                plan.add(FileWrite(root / "metacity-1/metacity-theme-2.xml",
                                   panels.metacity(THEME_NAME, ctx.p.name, frames, max(0, min(14, o["radius"])), o["align"], {"active": c["fg"], "inactive": c["muted"]})))
        if ctx.env.desktop == "cinnamon":
            for name, data in panels.cinnamon(c, ctx.dark, o["look"], ctx.fonts["title"], o["radius"]).items():
                plan.add(FileWrite(root / "cinnamon" / name, data))
        if o["libadwaita"]:
            layer = steady(color_layer(c, ctx.dark) + picked_css(c) + ("\n" + pasteup_css(pasteup_literals(c)) if wild else "") + drawn4)
            plan.add(FileWrite(CONFIG / "gtk-4.0/gtk.css", lambda old: fsutil.upsert_block(
                old, "colors", f"/* palette: {ctx.p.name} */\n{layer}", fsutil.CSS), part="colors"))
            plan.add(*openbar_leaves_gtk())
            if ctx.reload:
                plan.add(*(refresh.command(kind, CONFIG / "gtk-4.0/gtk.css") for kind in ("files", "frames")))
        if o["apply"]:
            r2 = Rice()
            r2.palette = ctx.rice.palette
            r2.fonts = ctx.rice.fonts
            r2.desktop = dict(ctx.rice.desktop, gtk_theme=THEME_NAME)
            plan.add(*D.appearance_actions(ctx.env, r2, {"gtk", "scheme"}))
            if ctx.env.desktop == "xfce" and o["xfwm"]:
                from ..core.actions import Xfconf
                plan.add(Xfconf("xfwm4", "/general/theme", [("string", THEME_NAME)]))
            panel = root / "cinnamon/cinnamon.css"
            if any(isinstance(a, FileWrite) and a.path == panel for a in plan.actions) and not ctx.rice.desktop.get("shell_theme") and E.has_key("org.cinnamon.theme", "name"):
                plan.add(GSet("org.cinnamon.theme", "name", D.gv(THEME_NAME)))
                if ctx.reload:
                    plan.add(refresh.command("shell", panel))
            if ctx.reload:
                plan.add(refresh.command("gtk", root / "gtk-3.0/gtk.css", root / "gtk-2.0/gtkrc", root / "xfwm4/themerc", root / "metacity-1/metacity-theme-2.xml"))
        return plan


MODULES = [GtkColors, GtkTheme]
