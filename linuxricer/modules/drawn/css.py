"""The parts of a drawn look, put on the widgets of each toolkit."""

from __future__ import annotations

import re
from string import Template

from ...core import color as C
from . import Look, Parts, art, keys, parts, plates, tones
from .looks import LOOKS
from .widgets import ICON, WC

Table = tuple[tuple[str, str], ...]
DECLARATION = re.compile(r'([\w-]+):((?:"[^"]*"|[^;{}"])*);')  # a picture in quotes has a semicolon of its own
PLAIN = "button:not(.flat):not(.circular):not(.image-button):not(.titlebutton):not(.link)"
MAIN, DANGER = ("button" + f".{x}-action" * 7 for x in ("suggested", "destructive"))  # said seven times: it has to win from PLAIN

# ------------------------------------------------------------- GTK 4, libadwaita
_HB = f"{ICON}, headerbar menubutton > button, headerbar splitbutton"
GTK4: Table = (
    ("header", "headerbar"),
    ("side", ".sidebar-pane"),
    ("side_header", ".sidebar-pane headerbar, .content-pane .sidebar-pane headerbar"),
    ("row_hover", ".navigation-sidebar row:hover:not(:selected), .navigation-sidebar > row.activatable:hover:not(:selected)"),
    ("row_on", ".navigation-sidebar row:selected, .navigation-sidebar > row.activatable:selected, .navigation-sidebar > row.activatable:selected:hover, "
               "list:not(.boxed-list):not(.navigation-sidebar) > row:selected, .nautilus-list-view columnview > listview > row:selected"),
    ("button", f"{PLAIN}, button.image-button.raised, {_HB}, dropdown > button, combobox button, spinbutton"),
    ("button_hover", f"{PLAIN}:hover, {', '.join(x + ':hover' for x in _HB.split(', '))}, dropdown > button:hover"),
    ("button_down", f"{PLAIN}:active, {PLAIN}:checked, {', '.join(f'{x}:active, {x}:checked' for x in _HB.split(', '))}"),
    ("main", f"{MAIN}, {MAIN}:hover"),
    ("danger", f"{DANGER}, {DANGER}:hover"),
    ("entry", "entry, .nautilus-pathbar, .nautilus-query-editor, headerbar entry"),
    ("entry_focus", "entry:focus-within, .nautilus-query-editor:focus-within"),
    ("menu", "popover > contents, popover.menu > contents"),
    ("item", "popover.menu modelbutton, popover.menu > contents modelbutton"),
    ("item_hover", "popover.menu modelbutton:hover, popover.menu modelbutton:selected, popover.menu modelbutton:focus, popover listview > row:selected, "
                   "popover listview > row:hover"),
    ("rule", "popover.menu separator, popover separator"),
    ("card", ".card, list.boxed-list, .boxed-list, list.content"),
    ("tab_on", "tabbar tab:selected, tabbar tab:selected:hover, notebook > header tab:checked"),
    ("thing_hover", "gridview > child:hover, gridview > child.activatable:hover, flowboxchild:hover"),
    ("thing_on", "gridview > child:selected, gridview > child.activatable:selected, gridview > child.activatable:selected:hover, flowboxchild:selected"),
    ("mark", "check, radio, checkbutton > check, checkbutton > radio"),
    ("mark_on", "check:checked, radio:checked, check:indeterminate, checkbutton > check:checked, checkbutton > radio:checked"),
    ("switch", "switch"), ("switch_on", "switch:checked"), ("knob", "switch > slider, switch:checked > slider, scale > trough > slider"),
    ("trough", "scale > trough, progressbar > trough"), ("fill", "scale > trough > highlight, progressbar > trough > progress"),
    ("tip", "tooltip, tooltip.background"), ("toast", "toast"),
    ("control", f"{WC} > image"), ("max", f"{WC}.maximize > image"), ("min", f"{WC}.minimize > image"), ("close", f"{WC}.close > image"),
    ("control_hover", f"{WC}:hover > image"),
)
# Buttons inside something that already has a frame. The rules above are specific, so these have to be more so.
SURE = ":not(.x)" * 8
INSIDE = ", ".join(x + SURE for x in (
    ".nautilus-pathbar button", ".nautilus-query-editor button", "entry button", "splitbutton > button", "splitbutton > menubutton > button"))
FREE = "window.csd:not(.ssd-frame):not(.maximized):not(.fullscreen):not(.tiled):not(.tiled-top):not(.tiled-left):not(.tiled-right):not(.tiled-bottom)"


def _rules(table: Table, p: Parts, important: bool = False) -> str:
    out = []
    for part, where in table:
        if part in p:
            body = DECLARATION.sub(r"\1:\2 !important;", p[part]) if important else p[part]
            out.append(f"{where} {{ {body} }}")
    return "\n".join(out)


def _px(four: tuple[float, float, float, float]) -> str:
    return " ".join(f"{x}px" for x in four)


def _drawn(k: Look, p: Parts, t: dict[str, str]) -> str:
    """The frame, the strip and the window buttons a look has as pictures: into the parts, and as rules of their own."""
    frame, strip = k.window(t), k.strip(t)
    if frame:
        p["window"] = (f"border-style: solid; border-color: transparent; border-width: {_px(k.inset)}; border-image: {art.address(frame.png)} {' '.join(map(str, frame.slices))} / {_px(frame.wide)} "
                       f"{frame.sides}; background-clip: padding-box; border-radius: 0; box-shadow: none;")
    if strip:
        for part, under in (("header", t["bg"]), ("side_header", t["bg_alt"])):  # what the strip hangs over
            hung = k.strip({**t, "bg": under})
            assert hung is not None
            p[part] = (f"{p[part]} background: {art.address(hung.png)} 0 100% / {hung.w}px {hung.h}px repeat-x, {t[k.head or k.shape['bar']]}; padding-bottom: {hung.h}px; border: none; box-shadow: none;")
    out = []
    for name, where in (("close", "close"), ("max", "maximize"), ("min", "minimize")):
        for over, when in ((False, ""), (True, ":hover")):
            png = k.control(t, name, over)
            if png:
                out.append(f"{WC}.{where}{when} > image {{ background: {art.address(png)} 50% 50% / {k.knob}px {k.knob}px no-repeat; color: transparent; border: none; box-shadow: none; }}")
    return "\n".join(out)


def gtk4(look: str, c: dict[str, str], dark: bool, title_font: str) -> str:
    k, p, t = LOOKS[look], parts(look, c, dark), tones(look, c, dark)
    t.update(k.pictures(t))
    buttons = _drawn(k, p, t)
    strip = t[k.strip_tone]
    return "\n".join([
        f"/* ---- drawn look: {look} ---- */", f".top-bar.raised, .bottom-bar.raised {{ background: {strip}; border: none; box-shadow: none; }}", _rules(GTK4, p), f"{FREE} {{ {p['window']} }}",
        f"{INSIDE} {{ background: none; border: none; box-shadow: none; margin: 0; color: inherit; border-radius: 6px; }}",
        Template(k.more4).substitute(t), keys.gtk4(k.key, p, t), *([buttons] if buttons else []),
        f"headerbar .title, .title-1, .title-2 {{ font-family: \"{title_font}\"; }}",
        f"headerbar .title {{ font-size: {k.title_size}em; }}",
        # Some fonts write old-style numerals out of the box, in which 14:42 looks like I4:42 (Vollkorn, Alegreya Sans)
        'window, popover { font-feature-settings: "lnum"; } .numeric { font-feature-settings: "lnum", "tnum"; }',
        # GNOME puts this title bar on X11 programs. It knows the height of the bar, but not of a frame around it.
        "window.ssd-frame { border: none; box-shadow: none; } window.ssd-frame headerbar { min-height: 38px; }"]) + "\n"


# ------------------------------------------------------------------------ GTK 3
_WB = "headerbar button.titlebutton.titlebutton"  # said twice, to win from what a theme says about it
_TB = "headerbar button.image-button:not(.titlebutton), headerbar button.toggle:not(.titlebutton)"
_PANE = ".sidebar:not(.x):not(.x)"  # themes have rules for Thunar's panel by name
_ROWS = f"{_PANE} treeview.view"  # it is one drawn list, not widgets
GTK3: Table = (
    ("header", "headerbar, .titlebar:not(.x)"),
    ("side", f"placessidebar, {_PANE}"),
    ("row_hover", f".sidebar row:hover:not(:selected), placessidebar row:hover:not(:selected), {_ROWS}:hover:not(:selected)"),
    ("row_on", f".sidebar row:selected, placessidebar row:selected, list row:selected, {_ROWS}:selected{SURE}"),
    ("button", f"{PLAIN}, {_TB}, combobox button, spinbutton"),
    ("button_hover", f"{PLAIN}:hover, {', '.join(x + ':hover' for x in _TB.split(', '))}"),
    ("button_down", f"{PLAIN}:active, {PLAIN}:checked, {', '.join(f'{x}:active, {x}:checked' for x in _TB.split(', '))}"),
    ("main", f"{MAIN}, {MAIN}:hover"),
    ("danger", f"{DANGER}, {DANGER}:hover"),
    ("entry", "entry"), ("entry_focus", "entry:focus"),
    ("menu", "menu, .menu, .context-menu, popover.background"),
    ("item_hover", "menu > menuitem:hover, .menu menuitem:hover, menubar > menuitem:hover, modelbutton.flat:hover"),
    ("tab_on", f"notebook > header tab:checked{SURE}"),
    ("thing_on", "iconview:selected, .view.cell:selected, flowboxchild:not(#entry):selected"),  # #entry: Wofi, where this file would win from Wofi's own
    ("mark", "check, radio"), ("mark_on", "check:checked, radio:checked, check:indeterminate"),
    ("switch", "switch"), ("switch_on", "switch:checked"), ("knob", "switch slider"),
    ("trough", "scale trough, progressbar trough"), ("fill", "scale highlight, progressbar progress"),
    ("tip", "tooltip.background, tooltip"),
)
# GTK 3 gives the knob of a switch half of it, corners and all, unless it is told a size. This comes before the parts of
# the look, so one that has shapes of its own keeps them. The I and O under the knob are only in the way.
SHAPES3 = """switch { border-radius: 999px; }
switch slider { border-radius: 999px; min-width: 18px; min-height: 18px; margin: 4px; }
switch image { color: transparent; }
checkbutton check, radiobutton radio { margin-right: 6px; }
"""


SHADOWS = re.compile(r"(?<![\w-])((?:box|text|icon)-shadow:\s*)([^;{}]*,[^;{}]*?)(?=\s*(?:!important|[;}]))")


def _for_gtk3(css: str) -> str:
    """GTK 3 reads no data addresses and has fewer words: those declarations are left out. And it paints the last shadow of a list
    on top, where CSS and GTK 4 put the first: three lines around a window were one broad one."""
    css = DECLARATION.sub(lambda m: "" if '"data:' in m.group(2) else m.group(0), css)
    return SHADOWS.sub(lambda m: m.group(1) + ", ".join(reversed(re.split(r",\s*(?![^()]*\))", m.group(2)))), css)


def _discs(look: str, t: dict[str, str]) -> str:
    """The window's buttons in GTK 3. They become as high as the bar and Electron stretches them too, so what you see is a
    round picture in the middle of each: that one keeps its shape."""
    def disc(fill: str, line: str = "", over: str = "") -> str:
        ring = f"{fill} 70%, {line} 78%, {line} 94%, alpha({line}, 0) 100%" if line else f"{fill} 90%, alpha({fill}, 0) 100%"
        return f"background-image: {over}radial-gradient(circle closest-side, {ring});"
    size = LOOKS[look].disc
    faces, ink = LOOKS[look].faces(t, disc)
    out = [f"{_WB} {{ min-width: {size}px; min-height: {size}px; padding: 0; margin: 0 2px; border: none; box-shadow: none; background-color: transparent; "
           f"background-size: {size}px {size}px; background-position: center; background-repeat: no-repeat; color: {ink}; }}"]
    return "\n".join(out + [f"{_WB}{part} {{ {face} }}" for part, face in faces.items()])


def _frame3(look: str, t: dict[str, str]) -> str:
    """GTK 3 draws the edge of a window with shadows. One without blur is a line."""
    lines, r = LOOKS[look].frame3(t)
    free = "window.csd:not(.maximized):not(.fullscreen):not(.tiled)"
    return (f"decoration {{ border-radius: {r}px; box-shadow: {lines}; }}\n{free} headerbar, {free} .titlebar {{ border-radius: {r}px {r}px 0 0; }}\n"
            f".maximized decoration, .fullscreen decoration, .tiled decoration {{ border-radius: 0; box-shadow: none; }}\ntooltip decoration, .csd.popup decoration {{ border: none; border-radius: 0; box-shadow: none; background: none; }}\n{free}, {free}.background {{ border-radius: {r}px {r}px 0 0; }}")


def gtk3(look: str, c: dict[str, str], dark: bool, title_font: str) -> str:
    keep, t = parts(look, c, dark, pictures=False), tones(look, c, dark)
    LOOKS[look].gtk3(keep, t)
    ink = re.search(r"(?:^|;)\s*color: ([^;]+);", keep["side"])
    flat = re.search(r"(?:^|;)\s*background: (#[0-9a-fA-F]{6});", keep["side"])  # each row lies on its own ground, so nothing of the pointer stays behind
    more = f"""
{_ROWS} {{ background: {flat.group(1) if flat else "none"}; border: none; box-shadow: none; transition: none; }}
headerbar .title {{ font-family: "{title_font}"; }}
window {{ font-feature-settings: "lnum"; }}
{_TB} {{ border-radius: {keys.radius(LOOKS[look].key)}; min-width: 22px; min-height: 22px; }}
.sidebar row:not(:selected), .sidebar row:not(:selected) label, placessidebar row:not(:selected) label, {_ROWS}:not(:selected) {{ color: {ink.group(1) if ink else c['fg']}; }}
.sidebar row:selected label, placessidebar row:selected label, notebook > header tab:checked{SURE} label {{ color: inherit; }}
treeview.view header button{SURE} {{ border-width: 0 0 2px 0; border-radius: 0; box-shadow: none; margin: 0; }}
treeview.view:selected{SURE} {{ border-radius: 0; box-shadow: none; }}
{_discs(look, t)}
{_frame3(look, t)}
"""
    return _for_gtk3(f"/* ---- drawn look: {look} ---- */\n" + SHAPES3 + _rules(GTK3, keep) + more)


# ---------------------------------------------------------------------- Firefox
FIREFOX: Table = (
    ("header", "#navigator-toolbox"),
    ("tab_on", ".tab-background:is([selected], [multiselected])"),
    ("entry", "#urlbar-background, #searchbar"),
    ("button_hover", "#nav-bar toolbarbutton:not([disabled]):hover > .toolbarbutton-icon, #nav-bar toolbarbutton:not([disabled]):hover > .toolbarbutton-badge-stack"),
    ("side", "#sidebar-box, #sidebar-header"),
    ("item_hover", "menupopup > menuitem:not([disabled])[_moz-menuactive], menupopup > menu:not([disabled])[_moz-menuactive], .subviewbutton:not([disabled]):hover"),
    ("tip", "tooltip"),
)


def _for_web(css: str) -> str:
    """alpha() is a word only GTK knows."""
    return re.sub(r"alpha\((#[0-9a-f]{6}), ([\d.]+)\)", lambda m: C.rgba(m.group(1), float(m.group(2))), css)


def firefox(look: str, c: dict[str, str], dark: bool) -> str:
    t, s = tones(look, c, dark), LOOKS[look].shape
    css = _for_web(_rules(FIREFOX, parts(look, c, dark), important=True))
    return f"""
/* ---- drawn look: {look} ---- */
{css}
#TabsToolbar, #nav-bar, #PersonalToolbar, #titlebar {{ background: transparent !important; border-color: transparent !important; }}
menupopup, panel {{ --panel-border-color: transparent !important; --panel-border-radius: {s["big"]} !important; --panel-padding: 8px !important; }}
menupopup::part(content), panel::part(content) {{ border: {s["wide"]}px solid {t[s["line"]]} !important; border-radius: {s["big"]} !important; }}
"""


THUNDERBIRD: Table = (
    ("header", "#navigation-toolbox, #titlebar"),
    ("tab_on", ".tabmail-tab[selected] > .tab-stack > .tab-background"),
    ("side", "#spacesToolbar"),
    ("row_on", "#folderTree li.selected > .container"), ("row_hover", "#folderTree li:not(.selected) > .container:hover"),
    ("main", "#folderPaneWriteMessage"),
    ("item_hover", "menupopup > menuitem:not([disabled])[_moz-menuactive], menupopup > menu:not([disabled])[_moz-menuactive], .subviewbutton:not([disabled]):hover"),
    ("tip", "tooltip"),
)


def thunderbird(look: str, c: dict[str, str], dark: bool) -> str:
    t, s = tones(look, c, dark), LOOKS[look].shape
    return f"""
/* ---- drawn look: {look} ---- */
{_for_web(_rules(THUNDERBIRD, parts(look, c, dark), important=True))}
#folderTree li.selected > .container * {{ color: inherit !important; }}
menupopup, panel {{ --panel-border-color: transparent !important; --panel-border-radius: {s["big"]} !important; --panel-padding: 8px !important; }}
menupopup::part(content), panel::part(content) {{ border: {s["wide"]}px solid {t[s["line"]]} !important; border-radius: {s["big"]} !important; }}
"""


# --------------------------------------------------------------------- Obsidian
OBSIDIAN: Table = (
    ("side", ".workspace-ribbon, .workspace-split.mod-left-split, .workspace-split.mod-left-split .workspace-tab-header-container"),
    ("row_hover", ".mod-left-split .tree-item-self.is-clickable:hover"),
    ("row_on", ".mod-left-split .tree-item-self.is-active, .mod-left-split .tree-item-self.is-active:hover"),
    ("tab_on", ".mod-root .workspace-tab-header.is-active"),
    ("menu", ".menu, .prompt, .modal"), ("item_hover", ".menu-item.selected, .suggestion-item.is-selected"),
    ("button", "button:not(.clickable-icon)"), ("main", "button.mod-cta"), ("tip", ".tooltip"), ("card", ".callout"),
)


def side_ink(look: str, c: dict[str, str], dark: bool) -> str:
    """The colour of the words in a sidebar."""
    found = re.search(r"(?:^|;)\s*color: (#[0-9a-fA-F]{6})", parts(look, c, dark)["side"])
    return found.group(1) if found else c["fg"]


def obsidian(look: str, c: dict[str, str], dark: bool, title_font: str) -> str:
    """After the recoloured Wildstyle theme: this look's lines, corners and selections instead of stickers."""
    t, s = tones(look, c, dark), LOOKS[look].shape
    p = parts(look, c, dark)
    p["side"] = p["side"].split("border-right")[0]
    ink = re.search(r"(?:^|;)\s*color: ([^;]+);", p["side"])
    return _for_web(f"""
/* ---- drawn look: {look} ---- */
body.theme-dark, body.theme-light {{ --gf-edge: {t[s["line"]]}; --gf-glint: transparent; --gf-keyline: {max(1, s["wide"] - 1)}px; --gf-slap-strength: {LOOKS[look].slap or 0};
  --gf-pane-radius: {s["big"]}; --gf-radius-cut: {s["big"]}; --gf-radius-cut-alt: {s["small"]}; --gf-font-display: "{title_font}"; --modal-radius: {s["big"]}; }}
{_rules(OBSIDIAN, p, important=True)}
.workspace-split.mod-left-split .tree-item-self:not(.is-active), .workspace-ribbon .clickable-icon:not(.is-active) {{ color: {ink.group(1) if ink else c["fg"]} !important; }}
.mod-left-split .tree-item-self.is-active * {{ color: inherit !important; }}
""")


# ---------------------------------------------------------------- Waybar and Wofi
WAYBAR: Table = (
    ("bar", ".modules-left, .modules-center, .modules-right"),
    ("button_hover", "#workspaces button:hover"),
    ("row_on", "#workspaces button.active, #workspaces button.focused"),
    ("danger", "#workspaces button.urgent"),
    ("tip", "tooltip"),
)
WOFI: Table = (("bar", "#outer-box"), ("entry", "#input"), ("entry_focus", "#input:focus"), ("row_on", "#entry:selected"))


ULAUNCHER: Table = (("menu", ".app"), ("entry", ".input"), ("entry_focus", ".input:focus"), ("item", ".item-box"), ("item_hover", ".selected.item-box"))


def ulauncher(look: str, c: dict[str, str], dark: bool) -> tuple[str, dict[str, bytes]]:
    """The launcher as a menu of the look, inside the frame of its windows. GTK 3 reads pictures from files only: they are returned too."""
    t, frame, files = tones(look, c, dark), LOOKS[look].window(tones(look, c, dark)), {}
    out = _for_gtk3(_rules(ULAUNCHER, parts(look, c, dark, pictures=False)))
    if frame:
        files["frame.png"] = frame.png
        out += (f"\n.app {{ border-style: solid; border-color: transparent; border-width: {_px(LOOKS[look].inset)}; border-radius: 0; box-shadow: none; padding: 6px; "
                f"border-image: url(\"frame.png\") {' '.join(map(str, frame.slices))} / {_px(frame.wide)} {frame.sides}; background-clip: padding-box; }}")
    return out + f"\n.input {{ padding: 8px 12px; margin: 4px; }}\n.item-box {{ margin: 1px 8px; }}\n.input selection {{ background-color: {t['marker']}; color: {t['on_marker']}; }}\n", files


def waybar_ground(look: str, c: dict[str, str], dark: bool) -> tuple[str, str]:
    """The colour of the bar, and of the words on it."""
    bar = parts(look, c, dark)["bar"]
    found = [re.search(rf"(?:^|;)\s*{k}: [^;]*?(#[0-9a-fA-F]{{6}})", bar) for k in ("background(?:-color)?", "color")]
    return found[0][1] if found[0] else c["bg_alt"], found[1][1] if found[1] else c["fg"]


SMALL_FIGURES = ("Mountains of Christmas", "Elsie Swash Caps", "IM FELL English SC")  # a zero half as high as a letter: fine in a title, no time to read in a bar


def waybar(look: str, c: dict[str, str], dark: bool, title_font: str, size: int, ui_font: str = "") -> str:
    clock = f'"{ui_font}"; font-weight: bold; font-size: {size}px' if ui_font and title_font in SMALL_FIGURES else f'"{title_font}"; font-size: {size + 3}px'
    return _for_gtk3(f"""
window#waybar {{ background: transparent; color: {c['fg']}; font-feature-settings: "lnum"; }}
{_rules(WAYBAR, parts(look, c, dark))}
.modules-left, .modules-center, .modules-right {{ padding: 2px 10px; margin: 6px 10px {LOOKS[look].under}px 10px; }}
#workspaces button.active label, #workspaces button.focused label {{ color: inherit; }}
tooltip label {{ color: inherit; }}
#clock {{ font-family: {clock}; }}
""")


def wofi(look: str, c: dict[str, str], dark: bool) -> str:
    p = parts(look, c, dark)
    on = re.search(r"(?:^|;)\s*color: ([^;]+);", p["row_on"])
    return _for_gtk3(f"\n{_rules(WOFI, p)}\n#text:selected {{ color: {on.group(1) if on else c['fg']}; }}\n")


# ------------------------------------------------------------------ GNOME Shell
def shell_files(look: str, c: dict[str, str], dark: bool) -> dict[str, bytes]:
    """The pictures behind the bar, the dock and the menus: they lie next to the style sheet."""
    t, s, key = tones(look, c, dark), LOOKS[look].shape, LOOKS[look].key
    line = t[key.line] if key.line else t[s["line"]]
    return plates.files(look, c, dark, t[s["paper"]], t[s["bar"]]) | keys.shell(key, t, t[s["paper"]], line, t[s["hot"]])


def bar_words(look: str, c: dict[str, str], dark: bool) -> str:
    """The colour of what is written on the top bar."""
    return C.ensure_contrast(c["fg"], tones(look, c, dark)[LOOKS[look].shape["bar"]], 7)


DOCK = ", ".join(f"#dashtodockContainer.{side}{more} #dash .dash-background" for side in ("bottom", "left", "right", "top") for more in ("", ".shrink", ".fixed", ".shrink.fixed"))


def calendar(ink: str, quiet: str, paper: str, over: str, on: str, on_fg: str) -> str:
    """The days of the shell's calendar. Out of the box each has a grey circle of its own, and today's number is white, both with
    more weight than a class alone has."""
    days = [".calendar .calendar-day", ".calendar .calendar-day-heading", ".calendar .calendar-month-header .calendar-month-label", ".calendar .calendar-month-header .pager-button"]
    return f"""{", ".join(days)} {{ background-color: transparent; color: {ink} !important; }}
{", ".join(d + s for d in days for s in (":hover", ":focus", ":active", ":selected"))} {{ background-color: {over}; color: {ink} !important; }}
.calendar .calendar-day-heading, .calendar .calendar-day.calendar-weekend {{ color: {quiet} !important; }}
.calendar .calendar-day.calendar-other-month, .calendar .calendar-day.calendar-other-month.calendar-weekend {{ color: {C.mix(quiet, paper, 0.35)} !important; }}
{", ".join(".calendar .calendar-day.calendar-today" + s for s in ("", ":hover", ":focus", ":active", ":selected"))} {{ background-color: {on}; color: {on_fg} !important; }}
.message-list-placeholder {{ color: {quiet}; }}
.message-list-controls .message-list-clear-button {{ background-color: {over}; color: {ink}; }}
"""


def shell(look: str, c: dict[str, str], dark: bool, title_font: str = "", floating: bool = False, openbar: bool = False) -> str:
    """St knows one shadow, plain radii and flat colours here, so the shell gets a shorter version, and pictures for the
    frames. ``floating``: the top bar stands free of the edges of the screen, so it has a frame of its own.
    ``openbar``: Open Bar paints the buttons of the bar, and a pressed one keeps the words of the bar."""
    t, s = tones(look, c, dark), LOOKS[look].shape
    line, wide, small = t[s["line"]], s["wide"], s["small"]
    hot, on_hot, paper, bar = t[s["hot"]], t[s["on_hot"]], t[s["paper"]], t[s["bar"]]
    on, on_fg = t[s.get("on", s["hot"])], t[s.get("on_on", s["on_hot"])]
    ink = C.ensure_contrast(c["fg"], paper, 7)
    quiet = C.ensure_contrast(c["muted"], paper, 4.5)
    on_bar = bar_words(look, c, dark)
    hit, on_hit = (C.ensure_contrast(hot, on_bar, 4.5), on_bar) if openbar else (hot, on_hot)  # a pressed button of the bar
    wall = t[LOOKS[look].wall]  # behind the overview
    on_wall = C.ensure_contrast(c["fg"], wall, 7)
    thin, box = max(1, wide - 1), s.get("box", small)
    words = f' font-family: "{title_font}";' if title_font else ""
    heading = words + (f" font-size: {LOOKS[look].title_size}em;" if words and LOOKS[look].title_size > 1.2 else "")  # narrow title fonts need the room
    top = plates.use(look, "bar.svg").replace(";", " !important;") if floating else f"background-color: {bar} !important; border-bottom: {thin}px solid {line};"  # Ubuntu's own sheet says !important too
    return f"""
/* ---- drawn look: {look} ---- */
stage {{ font-feature-settings: "lnum"; }}
#panel, .calendar .calendar-day, .calendar .calendar-day-heading, .calendar .calendar-week-number, .unlock-dialog-clock .unlock-dialog-clock-time {{ font-feature-settings: "lnum", "tnum"; }}
#panel, #panel:overview {{ {top} }}
#panel .panel-button, #panel:overview .panel-button, #panel:overview .panel-button.clock-display, #panel .panel-button StLabel, #panel .panel-button StIcon, #panel .clock {{ color: {on_bar}; }}
#panel .system-status-icon {{ color: {on_bar} !important; }}
#panel .panel-button:hover, #panel .panel-button:active, #panel .panel-button:checked,
#panel:overview .panel-button:hover, #panel:overview .panel-button:active, #panel:overview .panel-button:checked, #panel:overview .panel-button:active:hover, #panel:overview .panel-button:checked:hover {{ background-color: {hit}; color: {on_hit}; border-radius: {small}; box-shadow: none; }}
#panel .panel-button:hover StLabel, #panel .panel-button:active StLabel, #panel .panel-button:checked StLabel, #panel .panel-button:hover .clock, #panel .panel-button:checked .clock,
#panel .panel-button:hover StIcon, #panel .panel-button:active StIcon, #panel .panel-button:checked StIcon {{ color: {on_hit}; }}
#panel .panel-button#panelActivities .workspace-dot, #panel:overview .panel-button#panelActivities .workspace-dot {{ background-color: {on_bar} !important; }}
#panel .panel-button#panelActivities:hover .workspace-dot, #panel .panel-button#panelActivities:checked .workspace-dot,
#panel:overview .panel-button#panelActivities:hover .workspace-dot, #panel:overview .panel-button#panelActivities:checked .workspace-dot {{ background-color: {on_hit} !important; }}
.popup-menu-content, .candidate-popup-content, .quick-settings, .modal-dialog, .osd-window, .switcher-list, .notification-banner {{
  {plates.use(look, "plate.svg")} color: {ink}; padding: {plates.padding(look)}; }}
.popup-menu-item {{ border-radius: {small}; }}
.popup-menu-item:hover, .popup-menu-item:focus, .popup-menu-item:selected, .popup-menu-item.selected {{ background-color: {hot} !important; color: {on_hot}; }}
.popup-separator-menu-item .popup-separator-menu-item-separator {{ background-color: {line}; }}
.quick-toggle {{ border: {thin}px solid {line}; border-radius: {small}; background-color: {paper}; color: {ink}; }}
.quick-toggle:hover, .quick-toggle:focus {{ background-color: {C.mix(paper, on, 0.25)}; }}
.quick-toggle:checked, .quick-toggle:checked:hover, .quick-menu-toggle .quick-toggle:checked, .quick-toggle-has-menu .quick-toggle-menu-button:checked {{ background-color: {on}; color: {on_fg}; }}
.quick-toggle .quick-toggle-title, .quick-toggle .quick-toggle-subtitle, .quick-toggle .quick-toggle-icon {{ color: {ink}; }}
.quick-toggle:checked .quick-toggle-title, .quick-toggle:checked .quick-toggle-subtitle, .quick-toggle:checked .quick-toggle-icon {{ color: {on_fg}; }}
.quick-toggle-has-menu .quick-toggle-menu-button {{ border: {thin}px solid {line}; border-radius: {small}; color: {ink}; }}
.quick-settings .quick-toggle-has-menu .quick-toggle-menu-button:checked, .quick-settings .quick-toggle-has-menu .quick-toggle-menu-button:checked:hover {{ background-color: {on}; color: {on_fg}; }}
.quick-toggle-has-menu .quick-toggle-separator {{ background-color: transparent; width: 0; }}
.quick-settings .icon-button, .quick-settings .icon-button:hover {{ background-color: transparent; background-image: url("key.png"); background-size: contain; color: {ink}; border: none; border-radius: 0; box-shadow: none; }}
.quick-settings .icon-button:hover, .quick-settings .icon-button:active, .quick-settings .icon-button:checked {{ background-image: url("key-on.png"); color: {on_hot}; }}
.quick-settings .quick-toggle-has-menu .quick-toggle-menu-button, .quick-settings .quick-toggle-has-menu .quick-toggle-menu-button:hover, .quick-settings .quick-toggle-has-menu .quick-toggle-menu-button:active, .quick-settings .quick-toggle-has-menu .quick-toggle-menu-button:checked {{ background-image: none; border: {thin}px solid {line}; border-radius: {small}; }}
.quick-toggle-menu {{ background-color: {paper}; border: {thin}px solid {line}; border-radius: {box}; color: {ink}; }}
.slider {{ -barlevel-active-background-color: {on}; -barlevel-background-color: {C.mix(paper, line, 0.25)}; -barlevel-border-color: {line}; -barlevel-border-width: {1 if wide < 3 else 2}px;
  -barlevel-active-border-color: {line}; color: {hot}; }}
#dash .dash-background, {DOCK} {{ {plates.use(look, "bar.svg").replace(";", " !important;")} }}
#dash .dash-item-container .show-apps .overview-icon, #dash .dash-item-container .show-apps StIcon {{ color: {on_bar}; background-color: transparent; }}
#dash .dash-item-container .overview-tile .overview-icon {{ color: {on_bar}; background-color: transparent; }}
#dash .dash-item-container .show-apps:hover .overview-icon, #dash .dash-item-container .overview-tile:hover .overview-icon {{ background-color: {C.rgba(on, 0.45)}; border-radius: {s.get("app", small)}; }}
#dash .dash-item-container .show-apps:checked .overview-icon, #dash .dash-item-container .show-apps:checked StIcon {{ background-color: {hot}; color: {on_hot}; }}
#overviewGroup {{ background-color: {wall}; }}
.overview-tile, .grid-search-result, .overview-tile .overview-icon, .search-section-content, .search-provider-icon {{ color: {on_wall}; }}
.overview-tile:hover, .overview-tile:focus, .overview-tile:selected, .overview-tile:active, .overview-tile:highlighted, .grid-search-result:hover, .grid-search-result:focus, .grid-search-result:selected {{
  background-color: {hot}; color: {on_hot}; border-radius: {s.get("tile", box)}; }}
#dash .overview-tile, #dash .overview-tile:hover, #dash .overview-tile:focus, #dash .overview-tile:active, #dash .overview-tile:selected {{ background-color: transparent; }}
.app-folder {{ background-color: {C.rgba(on_wall, 0.1)}; border: {thin}px solid {line if C.contrast(line, wall) > 1.8 else on_wall}; border-radius: {box}; }}
.page-indicator .page-indicator-icon {{ background-color: {on_wall}; }}
.page-navigation-arrow, .page-navigation-arrow > StIcon {{ color: {on_wall}; background-color: transparent; }}
.workspace-thumbnail-indicator, .workspace-thumbnail {{ border-color: {hot}; }}
.dash-label {{ background-color: {on}; color: {on_fg}; border: {thin}px solid {line}; border-radius: {small};{words} }}
.search-entry {{ border: {thin}px solid {line}; border-radius: {small}; background-color: {paper}; color: {ink}; }}
.search-entry StLabel.hint-text, .search-entry StIcon, StEntry StLabel.hint-text {{ color: {quiet}; }}
.message-list .message, .calendar, .events-button, .world-clocks-button, .weather-button {{ background-color: {paper}; border: {thin}px solid {line}; border-radius: {box}; color: {ink}; }}
{calendar(ink, quiet, paper, C.mix(paper, hot, 0.22), on, on_fg)}.calendar-month-label, .datemenu-today-button .date-label {{ color: {ink};{heading} }}
.message-title, .modal-dialog .message-dialog-title {{ color: {ink};{words} }}
.modal-dialog-button-box .modal-dialog-button {{ border: {thin}px solid {line}; border-radius: {small}; }}
"""
