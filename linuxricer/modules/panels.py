"""Two more folders of the LinuxRicer theme: Cinnamon's panel and menus, and the window frames of MATE.

Cinnamon has one long style sheet, and each version adds to it. So its own is read
on this computer and gets the colours of the rice: a grey becomes the same step
between the ground and the words, the blue becomes the accent. Marco, MATE's
window manager, reads a small XML file; its pictures are those drawn for Xfwm4.
"""

from __future__ import annotations

import colorsys
import re
from pathlib import Path
from xml.sax.saxutils import escape

from ..core import color as C
from ..core.state import DRAWN
from .drawn import css as drawn_css, plates, tones
from .drawn.looks import LOOKS

CINNAMON = Path("/usr/share/cinnamon/theme/cinnamon.css")
_BLOCK = re.compile(r"([^{}]*)\{([^{}]*)\}")
_COLOUR = re.compile(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b|rgba?\([\d\s.,]+\)|\b(?:white|red)\b")
_ON_BAR = re.compile(r"\.(?:panel|applet-|system-status-icon|systray|spacer-box|window-list-(?!preview)|workspace-(?:button|graph|switcher)|grouped-window-list-(?:item|button|number|badge))|#panel")
_GROUND, _WHITE = 0x24, 0xff


class _Paint:
    """One ground with its words, for a part of the style sheet."""

    def __init__(self, c: dict[str, str], ground: str, ink: str, line: str) -> None:
        self.c, self.ground, self.ink, self.line = c, ground, ink, line

    def _solid(self, r: int, g: int, b: int, edge: bool) -> str:
        h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        if s < 0.15:
            grey = round(v * 255)
            if edge and grey <= 0x45:
                return self.line
            return C.mix(self.ground, self.ink, max(0.0, min(1.0, (grey - _GROUND) / (_WHITE - _GROUND))))
        if v < 0.4:  # a ground with a breath of colour
            return C.mix(self.ground, self.c["red"], 0.25)
        name = "accent" if 0.5 < h < 0.75 else "green" if 0.25 < h <= 0.5 else "yellow" if 0.12 < h <= 0.25 else "red"
        return self.c[name]

    def colour(self, word: str, edge: bool = False) -> str:
        if word == "white":
            return self.ink
        if word == "red":
            return self.c["red"]
        if word.startswith("#"):
            h = word[1:] if len(word) == 7 else "".join(x * 2 for x in word[1:])
            return self._solid(*(int(h[i:i + 2], 16) for i in (0, 2, 4)), edge)
        n = [float(x) for x in re.findall(r"[\d.]+", word)]
        alpha = n[3] if len(n) > 3 else 1.0
        if not any(n[:3]):  # a shadow stays one
            return word
        return C.rgba(self._solid(*(int(x) for x in n[:3]), edge), alpha)

    def block(self, text: str) -> str:
        on = re.search(r"background-color:\s*(#[0-9a-fA-F]{6})\s*[;}]?", text)
        fill = self.colour(on[1]) if on else self.ground

        def one(m: re.Match[str]) -> str:
            key, value = m[1], m[2]
            edge = "border" in key or "shadow" in key
            new = _COLOUR.sub(lambda x: self.colour(x[0], edge), value).strip()
            if key == "selected-color":
                new = self.c["accent_fg"]
            elif key == "color" and C.is_hex(new):
                if fill == self.c["accent"]:
                    new = self.c["accent_fg"]
                elif fill == self.c["red"]:
                    new = C.best_fg(fill)
                elif new != self.ink:
                    new = C.ensure_contrast(new, fill, 3)
            return f"{key}: {new}"
        return re.sub(r"([\w-]+)\s*:([^;{}]+)", one, text)


def _parts(look: str, c: dict[str, str], dark: bool) -> tuple[_Paint, _Paint]:
    """The menus, and the panel."""
    if look in DRAWN:
        t, s = tones(look, c, dark), LOOKS[look].shape
        paper, bar, line = t[s["paper"]], t[s["bar"]], t[s["line"]]
        return _Paint(c, paper, C.ensure_contrast(c["fg"], paper, 7), line), _Paint(c, bar, drawn_css.bar_words(look, c, dark), line)
    menu = _Paint(c, c["bg_alt"], c["fg"], c["border"])
    return menu, menu


def cinnamon_css(base: str, c: dict[str, str], dark: bool, look: str = "", title_font: str = "", radius: int = 8, folder: str = "/usr/share/cinnamon/theme") -> str:
    """``base``: Cinnamon's own style sheet."""
    menu, bar = _parts(look, c, dark)
    small, box = f"{radius}px", f"{radius + 6}px"
    if look in DRAWN:
        s = LOOKS[look].shape
        small, box = s["small"], s.get("box", s["small"])

    def one(m: re.Match[str]) -> str:
        name = m[1]
        text = (bar if _ON_BAR.search(name) else menu).block(m[2])
        text = re.sub(r"(border-radius:\s*)(8|16)px(?=\s*(?:;|$))", lambda r: r[1] + (small if r[2] == "8" else box), text)
        return f"{name}{{{text}}}"
    css = _BLOCK.sub(one, re.sub(r"/\*.*?\*/", "", base, flags=re.S))
    css = re.sub(r'url\((["\']?)(?!/|file:|data:)([\w./-]+)\1\)', lambda m: f'url("{m[2]}")' if m[2].endswith(".svg") else f'url("file://{folder}/{m[2]}")', css)
    return f"/* Cinnamon's own style with the colours of a rice, made on this computer by LinuxRicer */\n{css.strip()}\n{_accents(c, menu, bar, dark, look, title_font)}"


def _accents(c: dict[str, str], menu: _Paint, bar: _Paint, dark: bool, look: str, title_font: str) -> str:
    rows = ".popup-menu-item:active, .menu-application-button-selected, .menu-category-button-selected, .menu-category-button:hover, .menu-favorites-button:hover, .switcher-list .item-box:selected, .grouped-window-list-thumbnail-menu .item-box:selected"
    if look not in DRAWN:
        return f"""{rows} {{ background-color: {C.rgba(c['accent'], 0.18)}; color: {c['fg']}; }}
.applet-box:hover, .grouped-window-list-item-box:hover, .window-list-item-box:hover {{ background-color: {C.rgba(c['accent'], 0.18)}; }}
.grouped-window-list-item-box:focus, .window-list-item-box:focus {{ background-color: {C.rgba(c['accent'], 0.30)}; }}
"""
    t, s = tones(look, c, dark), LOOKS[look].shape
    hot, on_hot, line = t[s["hot"]], t[s["on_hot"]], t[s["line"]]
    thin = max(1, s["wide"] - 1)
    words = f' font-family: "{title_font}";' if title_font else ""
    frames = ".popup-menu-content, .switcher-list, .grouped-window-list-thumbnail-menu, .window-list-preview, .dialog, #notification, .workspace-switch-osd, .info-osd, .media-keys-osd"
    sides = "\n".join(f".panel-{side} {{ box-shadow: none; border-{edge}: {thin}px solid {line}; }}" for side, edge in (("top", "bottom"), ("bottom", "top"), ("left", "right"), ("right", "left")))
    over = ", ".join(f".{x}-item-box{state}{child}" for x in ("grouped-window-list", "window-list") for state in (":hover", ":focus") for child in ("", " StLabel"))
    return f"""
/* ---- drawn look: {look} ---- */
stage {{ font-feature-settings: "lnum"; }}
{frames} {{ {plates.use(look, "plate.svg")} color: {menu.ink}; padding: {plates.padding(look)}; }}
{", ".join(x + " StLabel, " + x + " StIcon" for x in rows.split(", "))}, {rows} {{ color: {on_hot}; }}
{rows} {{ background-color: {hot}; }}
.menu-favorites-box {{ border: {thin}px solid {line}; background-color: {bar.ground}; color: {bar.ink}; }}
.menu-selected-app-title, .calendar-month-label, .message-dialog-content .message-dialog-title, .dialog .confirm-dialog-title {{ color: {menu.ink};{words} }}
{sides}
.applet-box:hover, .applet-box:hover StLabel, .applet-box:hover StIcon, {over} {{ color: {on_hot}; }}
.applet-box:hover, .grouped-window-list-item-box:hover, .grouped-window-list-item-box:focus, .window-list-item-box:hover, .window-list-item-box:focus {{ background-color: {hot}; }}
#Tooltip {{ background-color: {hot}; color: {on_hot}; border: {thin}px solid {line}; }}
"""


def cinnamon(c: dict[str, str], dark: bool, look: str, title_font: str, radius: int, sheet: Path = CINNAMON) -> dict[str, str | bytes]:
    """The files of the theme's ``cinnamon`` folder, and nothing without Cinnamon."""
    try:
        base = sheet.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return {}
    css = cinnamon_css(base, c, dark, look, title_font, radius, str(sheet.parent))
    files: dict[str, str | bytes] = {"cinnamon.css": css}
    menu, _bar = _parts(look, c, dark)
    for name in sorted(set(re.findall(r'url\("([\w.-]+\.svg)"\)', css)) - {"plate.svg", "bar.svg"}):
        try:  # its arrows, ticks and switches
            files[name] = _COLOUR.sub(lambda m: menu.colour(m[0]), (sheet.parent / name).read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError):
            pass
    if look in DRAWN:
        files["plate.svg"] = drawn_css.shell_files(look, c, dark)["plate.svg"]
    return files


# ------------------------------------------------------------------- Marco
_BUTTONS = {"close": "close", "maximize": "maximize", "minimize": "hide", "menu": "menu", "shade": "shade", "unshade": "shade-toggled",
            "above": "stick", "unabove": "stick-toggled", "stick": "stick", "unstick": "stick-toggled"}


def _size(png: bytes) -> tuple[int, int]:
    return int.from_bytes(png[16:20], "big"), int.from_bytes(png[20:24], "big")


def metacity(name: str, comment: str, files: dict[str, bytes | str], radius: int, align: str, title: dict[str, str]) -> str:
    """The theme for Marco. ``files``: what is drawn for Xfwm4. ``title``: the colour of the words, active and inactive."""
    pictures = {f[:-4]: data for f, data in files.items() if f.endswith(".png") and isinstance(data, bytes)}
    button, height = _size(pictures["close-active"])
    border = _size(pictures["left-active"])[0]
    x = {"left": "4", "right": "4 `max` (width - title_width - 4)"}.get(align, "4 `max` ((width - title_width) / 2)")

    def picture(file: str, at: str = 'x="0" y="0" width="width" height="height"') -> str:
        return f'<image filename="../xfwm4/{file}.png" {at}/>'

    def distances(edge: int, tall: int = height) -> str:
        return "".join(f'<distance name="{k}" value="{v}"/>' for k, v in (
            ("left_width", edge), ("right_width", edge), ("bottom_height", edge), ("left_titlebar_edge", max(4, radius // 2 + edge)), ("right_titlebar_edge", max(4, radius // 2 + edge)),
            ("button_width", button), ("button_height", tall), ("title_vertical_pad", 0))) + "".join(f'<border name="{k}" left="{v}" right="{v}" top="0" bottom="0"/>' for k, v in (("title_border", 2), ("button_border", 1)))
    out = [f'<?xml version="1.0"?>\n<metacity_theme>\n<info><name>{escape(name)}</name><author>LinuxRicer</author><copyright>GPL-3.0-or-later</copyright><date>2026</date><description>{escape(comment)}</description></info>',
           f'<frame_geometry name="normal" title_scale="medium" rounded_top_left="{radius}" rounded_top_right="{radius}">{distances(border)}</frame_geometry>',
           f'<frame_geometry name="wide" title_scale="medium" rounded_top_left="false" rounded_top_right="false" parent="normal">{distances(0)}</frame_geometry>',
           f'<frame_geometry name="edge" has_title="false" rounded_top_left="false" rounded_top_right="false" parent="normal"><distance name="left_width" value="{border}"/><distance name="right_width" value="{border}"/>'
           f'<distance name="bottom_height" value="{border}"/><distance name="title_vertical_pad" value="{border}"/><distance name="button_width" value="0"/><distance name="button_height" value="0"/></frame_geometry>']
    corner = 'x="{0}" y="0" width="object_width" height="height"'
    for state in ("active", "inactive"):
        out.append(f'<draw_ops name="bar-{state}">{picture("title-3-" + state)}</draw_ops>')
        out.append(f'<draw_ops name="round-{state}">{picture("title-3-" + state)}{picture("top-left-" + state, corner.format("0"))}{picture("top-right-" + state, corner.format("width - object_width"))}</draw_ops>')
        out.append(f'<draw_ops name="words-{state}"><title color="{title[state]}" x="{x}" y="(height - title_height) / 2"/></draw_ops>')
        out += [f'<draw_ops name="{side}-{state}">{picture(side + "-" + state)}</draw_ops>' for side in ("left", "right", "bottom")]
        out.append(f'<draw_ops name="line-{state}">{picture("bottom-" + state)}</draw_ops>')
    middle = 'x="(width - object_width) / 2" y="(height - object_height) / 2" width="object_width" height="object_height"'
    drawn = sorted(p for p in pictures if re.fullmatch(r"(?:close|hide|maximize|menu|shade|stick)(?:-toggled)?-(?:active|inactive|prelight|pressed)", p))
    out += [f'<draw_ops name="{p}">{picture(p, middle)}</draw_ops>' for p in drawn]
    for style, geometry in (("normal", "normal"), ("wide", "wide")):
        for state in ("active", "inactive"):
            pieces = {"titlebar": "round" if style == "normal" else "bar", "title": "words"} | ({"left_edge": "left", "right_edge": "right", "bottom_edge": "bottom"} if style == "normal" else {})
            buttons = "".join(f'<button function="{f}" state="{how}" draw_ops="{(p.replace("maximize", "maximize-toggled") if style == "wide" and p == "maximize" else p)}-{pic}"/>'
                              for f, p in _BUTTONS.items() for how, pic in (("normal", state), ("prelight", "prelight"), ("pressed", "pressed")))
            out.append(f'<frame_style name="{style}-{state}" geometry="{geometry}">' + "".join(f'<piece position="{k}" draw_ops="{v}-{state}"/>' for k, v in pieces.items()) + buttons + "</frame_style>")
    for state in ("active", "inactive"):
        none = "".join(f'<button function="{f}" state="{how}"><draw_ops></draw_ops></button>' for f in _BUTTONS for how in ("normal", "pressed"))
        out.append(f'<frame_style name="edge-{state}" geometry="edge"><piece position="entire_background" draw_ops="line-{state}"/>{none}</frame_style>')

    def styles(name: str, normal: str) -> str:
        rows = [f'<frame focus="{f}" state="normal" resize="{r}" style="{normal}-{s}"/>' for f, s in (("yes", "active"), ("no", "inactive")) for r in ("both", "none", "vertical", "horizontal")]
        full = "wide" if normal == "normal" else normal
        rows += [f'<frame focus="{f}" state="{how}" style="{(normal if how == "shaded" else full)}-{s}"/>' for f, s in (("yes", "active"), ("no", "inactive")) for how in ("maximized", "shaded", "maximized_and_shaded")]
        return f'<frame_style_set name="{name}">' + "".join(rows) + "</frame_style_set>"
    out += [styles("frames", "normal"), styles("edges", "edge")]
    out += [f'<window type="{t}" style_set="{"edges" if t == "border" else "frames"}"/>' for t in ("normal", "dialog", "modal_dialog", "menu", "utility", "border")]
    return "\n".join(out) + "\n</metacity_theme>\n"
