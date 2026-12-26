"""COSMIC and KDE Plasma colour themes."""

from __future__ import annotations

from ..core import color as C
from ..core import fsutil, runner
from ..core.actions import Command, FileWrite, Plan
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


class KdeColors(Module):
    id = "kde"
    name = "KDE Plasma colours"
    category = "desktop"
    icon = "lr-palette-symbolic"
    description = "A Plasma colour scheme generated from your palette, applied with plasma-apply-colorscheme."
    binaries = ["plasmashell"]
    desktops = {"kde"}

    def plan(self, ctx: Context) -> Plan:
        text = "[General]\nColorScheme=LinuxRicer\nName=LinuxRicer\n" + "".join(
            f"\n[{group}]\n" + "".join(f"{k}={v}\n" for k, v in keys.items()) for group, keys in kde_scheme(ctx.c).items())
        plan = Plan("KDE colours").add(FileWrite(DATA / "color-schemes/LinuxRicer.colors", text))
        if runner.which("plasma-apply-colorscheme"):
            old = fsutil.ini_get(fsutil.read_text(CONFIG / "kdeglobals"), "General", "ColorScheme") or "BreezeLight"
            plan.add(Command(["plasma-apply-colorscheme", "LinuxRicer"], "Apply Plasma colour scheme",
                             rerun_on_restore=old == "LinuxRicer",
                             undo=None if old == "LinuxRicer" else ["plasma-apply-colorscheme", old]))
        return plan


MODULES = [Cosmic, KdeColors]
