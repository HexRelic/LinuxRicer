"""COSMIC and KDE Plasma colour themes."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path

from ..core import color as C
from ..core import fsutil, runner
from ..core.actions import Action, Command, FileWrite, Plan
from ..core.paths import CONFIG, DATA, EXPORT_DIR
from .base import Context, Module, Option


def _ron_rgba(h: str, a: float = 1.0) -> str:
    r, g, b = C.to_rgbf(h)
    return f"(red: {r:.6f}, green: {g:.6f}, blue: {b:.6f}, alpha: {a:.1f})"


def _ron_rgb(h: str) -> str:
    r, g, b = C.to_rgbf(h)
    return f"(red: {r:.6f}, green: {g:.6f}, blue: {b:.6f})"


def cosmic_theme(ctx: Context) -> str:
    c, dark = ctx.c, ctx.dark
    neutrals = "\n".join(f"    neutral_{i}: {_ron_rgba(C.mix('#000000' if dark else '#ffffff', '#ffffff' if dark else '#000000', i / 10))},"
                         for i in range(11))
    r = ctx.o["radius"]
    rad = lambda v: f"({v:.1f}, {v:.1f}, {v:.1f}, {v:.1f})"  # noqa: E731
    pal = f"""(
  palette: {'Dark' if dark else 'Light'}((
    name: "LinuxRicer",
    blue: {_ron_rgba(c['blue'])},
    red: {_ron_rgba(c['red'])},
    green: {_ron_rgba(c['green'])},
    yellow: {_ron_rgba(c['yellow'])},
    gray_1: {_ron_rgba(c['bg_alt'])},
    gray_2: {_ron_rgba(c['bg'])},
    gray_3: {_ron_rgba(c['surface'])},
{neutrals}
    bright_green: {_ron_rgba(c['br_green'])},
    bright_red: {_ron_rgba(c['br_red'])},
    bright_orange: {_ron_rgba(c['orange'])},
    ext_warm_grey: {_ron_rgba(c['muted'])},
    ext_orange: {_ron_rgba(c['orange'])},
    ext_yellow: {_ron_rgba(c['yellow'])},
    ext_blue: {_ron_rgba(c['blue'])},
    ext_purple: {_ron_rgba(c['magenta'])},
    ext_pink: {_ron_rgba(c['accent2'])},
    ext_indigo: {_ron_rgba(C.mix(c['blue'], c['magenta'], 0.5))},
    accent_blue: {_ron_rgba(c['blue'])},
    accent_red: {_ron_rgba(c['red'])},
    accent_green: {_ron_rgba(c['green'])},
    accent_warm_grey: {_ron_rgba(c['muted'])},
    accent_orange: {_ron_rgba(c['orange'])},
    accent_yellow: {_ron_rgba(c['yellow'])},
    accent_purple: {_ron_rgba(c['magenta'])},
    accent_pink: {_ron_rgba(c['accent2'])},
    accent_indigo: {_ron_rgba(C.mix(c['blue'], c['magenta'], 0.5))},
  )),
  spacing: (space_none: 0, space_xxxs: 4, space_xxs: 8, space_xs: 12, space_s: 16, space_m: 24, space_l: 32,
            space_xl: 48, space_xxl: 64, space_xxxl: 128),
  corner_radii: (
    radius_0: (0.0, 0.0, 0.0, 0.0),
    radius_xs: {rad(min(4, r / 2))},
    radius_s: {rad(r / 2)},
    radius_m: {rad(r)},
    radius_l: {rad(r + 4)},
    radius_xl: {rad(r + 8)},
  ),
  neutral_tint: Some({_ron_rgb(c['bg'])}),
  bg_color: Some({_ron_rgba(c['bg'])}),
  primary_container_bg: Some({_ron_rgba(c['bg_alt'])}),
  secondary_container_bg: Some({_ron_rgba(c['surface'])}),
  text_tint: Some({_ron_rgb(c['fg'])}),
  accent: Some({_ron_rgb(c['accent'])}),
  success: Some({_ron_rgb(c['green'])}),
  warning: Some({_ron_rgb(c['yellow'])}),
  destructive: Some({_ron_rgb(c['red'])}),
  is_frosted: {'true' if ctx.o['frosted'] else 'false'},
  gaps: (0, {ctx.o['gaps']}),
  active_hint: {ctx.style.get('border', 2)},
  window_hint: Some({_ron_rgb(c['accent'])}),
)
"""
    return pal


class Cosmic(Module):
    id = "cosmic"
    name = "COSMIC theme"
    category = "desktop"
    icon = "lr-palette-symbolic"
    description = "Builds a COSMIC theme file from your palette and imports it with cosmic-settings."
    binaries = ["cosmic-comp", "cosmic-settings"]
    desktops = {"cosmic"}
    options = [Option("radius", "Corner radius", "int", "@style.radius", min=0, max=24),
               Option("gaps", "Tiling gaps", "int", "@style.gap", min=0, max=40),
               Option("frosted", "Frosted glass", "bool", "@style.blur")]
    apply_note = "If the theme isn't applied automatically, import it in Settings → Desktop → Appearance → Import."

    def plan(self, ctx: Context) -> Plan:
        path = EXPORT_DIR / f"cosmic/LinuxRicer-{'dark' if ctx.dark else 'light'}.ron"
        plan = Plan("COSMIC").add(FileWrite(path, cosmic_theme(ctx)))
        if runner.which("cosmic-settings"):
            plan.add(Command(["cosmic-settings", "appearance", "import", str(path)], "Import theme into COSMIC",
                             rerun_on_restore=False, optional=True, keeps="the imported theme selected in COSMIC"))
        plan.notes.append(f"Theme file: {path}")
        return plan


def kde_scheme(c: dict[str, str]) -> dict[str, dict[str, str]]:
    """The groups of a KDE colour scheme, as they are in its own file and in kdeglobals."""
    names = ("BackgroundNormal", "BackgroundAlternate", "ForegroundNormal", "ForegroundInactive", "ForegroundActive", "ForegroundLink", "ForegroundVisited",
             "ForegroundNegative", "ForegroundNeutral", "ForegroundPositive", "DecorationFocus", "DecorationHover")
    end = ("red", "yellow", "green", "accent", "accent")

    def group(*roles: str) -> dict[str, str]:
        return {n: ",".join(map(str, C.to_rgb(c[r]))) for n, r in zip(names, (*roles, *end))}

    def plain(bg: str, alt: str) -> dict[str, str]:
        return group(bg, alt, "fg", "muted", "accent", "accent2", "magenta")
    wm = {"activeBackground": "bg_alt", "activeForeground": "fg", "inactiveBackground": "bg", "inactiveForeground": "muted"}
    return {"Colors:Window": plain("bg", "bg_alt"), "Colors:View": plain("bg_deep", "bg"), "Colors:Button": plain("surface", "surface_hi"),
            "Colors:Header": plain("bg_alt", "bg"), "Colors:Tooltip": plain("surface", "bg_alt"), "Colors:Complementary": plain("bg_alt", "bg"),
            "Colors:Selection": group("accent", "accent_active", *["accent_fg"] * 5), "WM": {k: ",".join(map(str, C.to_rgb(c[r]))) for k, r in wm.items()}}


def _plasma_too() -> bool:
    """Whether one of the desktops to log in to is Plasma."""
    return any(any(Path(d).glob("plasma*.desktop")) for d in ("/usr/share/wayland-sessions", "/usr/share/xsessions"))


def kde_colours(c: dict[str, str]) -> Callable[[str | None], str]:
    """The same groups put into kdeglobals: the programs of KDE read them there on every desktop.
    Outside Plasma they also want the scheme by name, or they are light or dark as KDE made them. In Plasma that name would
    win over what you choose in its settings, so it is left out where Plasma is one of your desktops."""
    named = {} if _plasma_too() else {"UiSettings": {"ColorScheme": "LinuxRicer"}}

    def edit(text: str | None) -> str:
        for group, keys in {"General": {"ColorScheme": "LinuxRicer"}, **named, **kde_scheme(c)}.items():
            for k, v in keys.items():
                text = fsutil.ini_set(text, group, k, v, spaced=False)
        return text or ""
    return edit


def kde_scheme_file(c: dict[str, str]) -> FileWrite:
    text = "[General]\nColorScheme=LinuxRicer\nName=LinuxRicer\n" + "".join(
        f"\n[{group}]\n" + "".join(f"{k}={v}\n" for k, v in keys.items()) for group, keys in kde_scheme(c).items())
    return FileWrite(DATA / "color-schemes/LinuxRicer.colors", text)


def kate_theme(c: dict[str, str], name: str) -> str:
    """The editor of Kate, KWrite and KDevelop has colours of its own, and leaves those of Plasma alone."""
    def style(role: str, *looks: str) -> dict[str, object]:
        return {"text-color": c[role], "selected-text-color": c["sel_fg"]} | dict.fromkeys(looks, True)
    roles = {"Normal": "fg", "Keyword": "magenta", "Function": "blue", "Variable": "fg", "ControlFlow": "magenta", "Operator": "cyan", "BuiltIn": "cyan", "Extension": "accent2",
             "Preprocessor": "accent2", "Attribute": "yellow", "Char": "accent", "SpecialChar": "accent", "String": "green", "VerbatimString": "green", "SpecialString": "green", "Import": "accent2",
             "DataType": "yellow", "DecVal": "orange", "BaseN": "orange", "Float": "orange", "Constant": "orange", "Information": "cyan", "Warning": "yellow", "Alert": "red", "Error": "red",
             "Annotation": "accent2", "CommentVar": "accent2", "RegionMarker": "blue", "Others": "green"}
    text = {k: style(v) for k, v in roles.items()} | {"Comment": style("muted", "italic"), "Documentation": style("muted", "italic")}
    editor = {"background-color": "bg", "selection": "selection", "current-line": "surface", "search-highlight": "sel_tint", "replace-highlight": "sel_tint", "bracket-matching": "surface_hi", "tab-marker": "border",
              "spell-checking": "red", "indentation-line": "border", "icon-border": "bg_alt", "code-folding": "surface", "line-numbers": "subtle", "current-line-number": "fg", "word-wrap-marker": "border",
              "modified-lines": "yellow", "saved-lines": "green", "separator": "border", "mark-bookmark": "accent", "mark-breakpoint-active": "red", "mark-breakpoint-reached": "yellow", "mark-breakpoint-disabled": "muted",
              "mark-execution": "surface_hi", "mark-warning": "yellow", "mark-error": "red", "template-background": "surface", "template-placeholder": "surface_hi", "template-focused-placeholder": "selection",
              "template-read-only-placeholder": "bg_alt"}
    return json.dumps({"metadata": {"name": "LinuxRicer", "revision": 1, "copyright": [name], "license": "SPDX-License-Identifier: GPL-3.0-or-later"},
                       "text-styles": text, "editor-colors": {k: c[v] for k, v in editor.items()}}, indent=4, ensure_ascii=False) + "\n"


def kate_actions(ctx: Context) -> list[Action]:
    editors = [name for name in ("kate", "kwrite") if runner.which(name)]

    def edit(old: str | None) -> str:
        old = fsutil.ini_set(old, "KTextEditor Renderer", "Auto Color Theme Selection", "false", spaced=False)
        return fsutil.ini_set(old, "KTextEditor Renderer", "Color Theme", "LinuxRicer", spaced=False)
    theme = [FileWrite(DATA / "org.kde.syntax-highlighting/themes/LinuxRicer.theme", kate_theme(ctx.c, ctx.p.name))] if editors else []
    return [*theme, *(FileWrite(CONFIG / f"{name}rc", edit, "The colours of the editor") for name in editors)]


class KdeColors(Module):
    id = "kde"
    name = "KDE Plasma colours"
    category = "desktop"
    icon = "lr-palette-symbolic"
    description = "A Plasma colour scheme generated from your palette, applied with plasma-apply-colorscheme, and the same colours for the editor of Kate and KWrite."
    binaries = ["plasmashell"]
    desktops = {"kde"}

    def plan(self, ctx: Context) -> Plan:
        plan = Plan("KDE colours").add(kde_scheme_file(ctx.c))
        plan.add(*kate_actions(ctx))
        if runner.which("plasma-apply-colorscheme"):
            old = fsutil.ini_get(fsutil.read_text(CONFIG / "kdeglobals"), "General", "ColorScheme") or "BreezeLight"
            plan.add(Command(["plasma-apply-colorscheme", "LinuxRicer"], "Apply Plasma colour scheme",
                             rerun_on_restore=old == "LinuxRicer",
                             undo=None if old == "LinuxRicer" else ["plasma-apply-colorscheme", old]))
        return plan


MODULES = [Cosmic, KdeColors]
