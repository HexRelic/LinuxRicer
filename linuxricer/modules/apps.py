"""Browsers and desktop apps: Firefox family, Chromium family, Vesktop, Spicetify, Qt, and whatever else runs in Flatpak."""

from __future__ import annotations

import configparser
import json
import re
from pathlib import Path

from ..core import color as C
from ..core import desktop as D
from ..core import env as E
from ..core import flatpak, fsutil, ports, runner
from ..core.actions import Command, FileWrite, Plan
from ..core.paths import CONFIG, EXPORT_DIR, HOME
from ..core.state import DRAWN
from .base import Context, Detection, Module, Option, by_flavor, official_option
from .desktops import kate_actions, kde_colours, kde_scheme_file
from .drawn import LOOKS, css as drawn_css, look_option, tones
from .gtk import THEME_NAME

# --------------------------------------------------------------- Firefox
FIREFOX_BASES = [
    ("Firefox", HOME / ".mozilla/firefox"),
    ("Firefox", HOME / ".config/mozilla/firefox"),
    ("Firefox (Snap)", HOME / "snap/firefox/common/.mozilla/firefox"),
    ("Firefox (Flatpak)", HOME / ".var/app/org.mozilla.firefox/.mozilla/firefox"),
    ("Firefox (Flatpak)", HOME / ".var/app/org.mozilla.firefox/config/mozilla/firefox"),
    ("LibreWolf", HOME / ".librewolf"),
    ("LibreWolf", HOME / ".config/librewolf/librewolf"),
    ("LibreWolf (Flatpak)", HOME / ".var/app/io.gitlab.librewolf-community/.librewolf"),
    ("Zen", HOME / ".zen"),
    ("Zen (Flatpak)", HOME / ".var/app/app.zen_browser.zen/.zen"),
    ("Floorp", HOME / ".floorp"),
    ("Waterfox", HOME / ".waterfox"),
]


def firefox_profiles() -> list[tuple[str, str, Path]]:
    return _profiles(FIREFOX_BASES)


def _profiles(bases: list[tuple[str, Path]]) -> list[tuple[str, str, Path]]:
    out: list[tuple[str, str, Path]] = []
    for label, base in bases:
        ini = base / "profiles.ini"
        if not ini.is_file():
            continue
        cp = configparser.ConfigParser(interpolation=None)
        try:
            cp.read(ini, encoding="utf-8")
        except (configparser.Error, OSError):
            continue
        for sec in cp.sections():
            if not sec.startswith("Profile"):
                continue
            path = cp.get(sec, "Path", fallback="")
            if not path:
                continue
            rel = cp.get(sec, "IsRelative", fallback="1") == "1"
            p = (base / path) if rel else Path(path)
            if p.is_dir() and all(p != x[2] for x in out):
                out.append((label, cp.get(sec, "Name", fallback=p.name), p))
    return out


def _user_chrome(ctx: Context) -> str:
    c, r = ctx.c, ctx.o["radius"]
    return f"""/* LinuxRicer Firefox theme ({ctx.p.name}). Generated locally. */
:root {{
  --lr-bg: {c['bg']}; --lr-bg-alt: {c['bg_alt']}; --lr-surface: {c['surface']}; --lr-border: {c['border']};
  --lr-fg: {c['fg']}; --lr-muted: {c['muted']}; --lr-accent: {c['accent']}; --lr-accent-fg: {c['accent_fg']};
  --lwt-accent-color: var(--lr-bg-alt) !important;
  --lwt-text-color: var(--lr-fg) !important;
  --toolbox-bgcolor: var(--lr-bg-alt) !important;
  --toolbox-textcolor: var(--lr-fg) !important;
  --toolbar-bgcolor: var(--lr-bg-alt) !important;
  --toolbar-color: var(--lr-fg) !important;
  --tab-selected-bgcolor: var(--lr-surface) !important;
  --tab-selected-textcolor: var(--lr-fg) !important;
  --tab-border-radius: {r}px !important;
  --toolbar-field-background-color: var(--lr-surface) !important;
  --toolbar-field-color: var(--lr-fg) !important;
  --toolbar-field-focus-background-color: var(--lr-bg) !important;
  --toolbar-field-focus-color: var(--lr-fg) !important;
  --toolbar-field-focus-border-color: var(--lr-accent) !important;
  --toolbar-field-border-radius: {r}px !important;
  --arrowpanel-background: var(--lr-bg-alt) !important;
  --arrowpanel-color: var(--lr-fg) !important;
  --arrowpanel-border-color: var(--lr-border) !important;
  --arrowpanel-border-radius: {r + 2}px !important;
  --panel-separator-color: var(--lr-border) !important;
  --urlbarView-highlight-background: var(--lr-accent) !important;
  --urlbarView-highlight-color: var(--lr-accent-fg) !important;
  --focus-outline-color: var(--lr-accent) !important;
  --button-primary-bgcolor: var(--lr-accent) !important;
  --button-primary-color: var(--lr-accent-fg) !important;
  --sidebar-background-color: var(--lr-bg-alt) !important;
  --sidebar-text-color: var(--lr-fg) !important;
  --sidebar-border-color: var(--lr-border) !important;
  --chrome-content-separator-color: var(--lr-border) !important;
  --newtab-background-color: var(--lr-bg) !important;
}}
#navigator-toolbox, #TabsToolbar, #nav-bar, #PersonalToolbar, #titlebar {{
  background: var(--lr-bg-alt) !important; color: var(--lr-fg) !important; border-color: var(--lr-border) !important;
}}
#navigator-toolbox {{ border-bottom: 1px solid var(--lr-border) !important; }}
.tab-background {{ border-radius: {r}px !important; }}
.tab-background:is([selected], [multiselected]) {{ background: var(--lr-surface) !important; box-shadow: inset 0 -2px 0 var(--lr-accent) !important; }}
#urlbar-background, #searchbar {{ border-radius: {r}px !important; }}
#urlbar[focused] > #urlbar-background {{ outline: 1px solid var(--lr-accent) !important; }}
menupopup, panel {{ --panel-background: var(--lr-bg-alt) !important; --panel-color: var(--lr-fg) !important; }}
#sidebar-box, #sidebar-header {{ background: var(--lr-bg-alt) !important; color: var(--lr-fg) !important; }}
""" + (_pasteup_ff(ctx) if ctx.o.get("pasteup") else "") + (
        drawn_css.firefox(ctx.o["look"], c, ctx.dark) if ctx.o.get("look") in DRAWN else "")


def _pasteup_ff(ctx: Context) -> str:
    c = ctx.c
    ink = c["ink"]
    return f"""
/* ---- paste-up (Wildstyle) ---- */
.tab-background:is([selected], [multiselected]) {{ border: 2px solid {ink} !important; border-radius: 12px 4px 12px 4px !important;
  box-shadow: 3px 3px 0 {ink}, inset 0 -3px 0 {c['accent']} !important; }}
#urlbar-background {{ border: 2px solid {ink} !important; border-radius: 6px 15px 6px 15px !important; }}
#urlbar[focused] > #urlbar-background {{ outline: none !important; box-shadow: inset 3px 3px 0 -1px {c['accent2']} !important; }}
menupopup, panel {{ --panel-border-color: {ink} !important; }}
#navigator-toolbox {{ border-bottom: 2px solid {c['accent']} !important; }}
"""


def _user_content(ctx: Context) -> str:
    c = ctx.c
    return f"""/* LinuxRicer Firefox content tweaks ({ctx.p.name}) */
@-moz-document url("about:newtab"), url("about:home"), url("about:blank"), url("about:privatebrowsing") {{
  body, html {{ background-color: {c['bg']} !important; color: {c['fg']} !important; }}
}}
"""


class Firefox(Module):
    id = "firefox"
    name = "Firefox & forks"
    category = "apps"
    icon = "lr-browser-symbolic"
    description = "userChrome.css theme for Firefox, LibreWolf, Zen, Floorp and Waterfox: native, Snap and Flatpak."
    binaries = ["firefox", "firefox-esr", "librewolf", "zen-browser", "floorp", "waterfox"]
    flatpaks = ["org.mozilla.firefox", "io.gitlab.librewolf-community", "app.zen_browser.zen"]
    snaps = ["firefox"]
    packages = {"debian": ["firefox-esr"], "arch": ["firefox"]}
    flatpak_install = "org.mozilla.firefox"
    options = [Option("radius", "Corner radius", "int", "@style.radius", min=0, max=24),
               Option("content", "Recolour new-tab and blank pages", "bool", True),
               Option("scheme", "Make websites follow the palette's dark/light mode", "bool", True),
               Option("pasteup", "Graffiti paste-up styling", "bool", by_flavor(False, graffiti=True),
                      subtitle="Ink keylines and hard shadows on tabs, the address bar and menus"),
               look_option("Tabs, the address bar and menus as in one of the drawn rices")]
    apply_note = "Restart the browser to load the new userChrome.css."
    restart = {"firefox": "Firefox", "firefox-bin": "Firefox", "firefox-esr": "Firefox", "GeckoMain": "Firefox",
               "librewolf": "LibreWolf", "zen": "Zen", "zen-bin": "Zen", "floorp": "Floorp", "waterfox": "Waterfox"}

    def detect(self, env: E.Environment) -> Detection:
        d = super().detect(env)
        n = len(firefox_profiles())
        d.detail = f"{n} profile(s)"
        if n and not d.installed:
            d.installed, d.sources = True, ["config"]
        return d

    def plan(self, ctx: Context) -> Plan:
        plan = Plan("Firefox")
        profiles = firefox_profiles()
        if not profiles:
            plan.notes.append("No browser profiles found. Start the browser once, then apply again.")
        chrome, content = _user_chrome(ctx), _user_content(ctx)
        prefs = ['user_pref("toolkit.legacyUserProfileCustomizations.stylesheets", true);']
        if ctx.o["scheme"]:
            prefs.append(f'user_pref("layout.css.prefers-color-scheme.content-override", {0 if ctx.dark else 1});')
        for _label, _name, p in profiles:
            plan.add(FileWrite(p / "chrome/linuxricer.css", chrome),
                     FileWrite(p / "chrome/userChrome.css", lambda old: fsutil.upsert_block(
                         old, "theme", '@import url("linuxricer.css");', fsutil.CSS, position="start")),
                     FileWrite(p / "user.js", lambda old: fsutil.upsert_block(old, "prefs", "\n".join(prefs), fsutil.SLASH)))
            if ctx.o["content"]:
                plan.add(FileWrite(p / "chrome/linuxricer-content.css", content),
                         FileWrite(p / "chrome/userContent.css", lambda old: fsutil.upsert_block(
                             old, "theme", '@import url("linuxricer-content.css");', fsutil.CSS, position="start")))
        return plan


# ---------------------------------------------------------- Thunderbird
THUNDERBIRD_BASES = [
    ("Thunderbird", HOME / ".thunderbird"),
    ("Thunderbird (Snap)", HOME / "snap/thunderbird/common/.thunderbird"),
    ("Thunderbird (Flatpak)", HOME / ".var/app/org.mozilla.Thunderbird/.thunderbird"),
    ("Thunderbird (Flatpak)", HOME / ".var/app/net.thunderbird.Thunderbird/.thunderbird"),
    ("Betterbird (Flatpak)", HOME / ".var/app/eu.betterbird.Betterbird/.thunderbird"),
]


def _mail_chrome(ctx: Context) -> str:
    """Thunderbird paints itself with variables that say what they are for, so the theme is mostly those."""
    c, r = ctx.c, ctx.o["radius"]
    look = ctx.o["look"] if ctx.o["look"] in DRAWN else ""
    side = tones(look, c, ctx.dark)[LOOKS[look].strip_tone] if look else c["bg_alt"]

    def on(role: str, ground: str, least: float = 4.5) -> str:
        return C.ensure_contrast(c[role], ground, least)
    v = {
        "color-surface-base": c["bg"], "color-surface-raised": c["surface"], "color-surface-subtle": C.mix(c["bg"], c["fg"], 0.04), "color-surface-lower": c["bg_alt"],
        "color-surface-deep": c["bg_deep"], "color-surface-border": c["border"], "color-surface-border-intense": C.mix(c["border"], c["fg"], 0.3),
        "color-primary-soft": c["sel_tint"], "color-primary-default": c["accent"], "color-primary-hover": C.mix(c["accent"], c["fg"], 0.15), "color-primary-pressed": C.mix(c["accent"], c["bg"], 0.2),
        "color-secondary-soft": c["surface"], "color-secondary-default": c["accent2"], "color-secondary-hover": C.mix(c["accent2"], c["fg"], 0.15),
        "color-success-default": c["green"], "color-warning-default": c["yellow"], "color-critical-default": c["red"],
        "color-success-soft": C.mix(c["bg"], c["green"], 0.22), "color-warning-soft": C.mix(c["bg"], c["yellow"], 0.22), "color-critical-soft": C.mix(c["bg"], c["red"], 0.22),
        "color-text-base": c["fg"], "color-text-base-inverted": c["bg"], "color-text-secondary": C.mix(c["fg"], on("muted", c["bg"]), 0.5), "color-text-muted": on("muted", c["bg"]),
        "color-text-brand": on("accent", c["bg"], 3), "color-text-highlight": on("accent", c["bg"], 3), "color-text-success": on("green", c["bg"], 3), "color-text-warning": on("yellow", c["bg"], 3),
        "color-text-critical": on("red", c["bg"], 3),
        "selected-item-color": c["accent"], "selected-item-text-color": c["accent_fg"], "color-accent-primary": c["accent"], "color-accent-primary-hover": C.mix(c["accent"], c["fg"], 0.15),
        "layout-background-0": c["bg"], "layout-background-1": C.mix(c["bg"], c["fg"], 0.04), "layout-background-2": C.mix(c["bg"], c["fg"], 0.08), "layout-background-3": c["surface"],
        "layout-background-4": C.mix(c["surface"], c["fg"], 0.12), "layout-color-0": c["fg"], "layout-color-1": c["fg"], "layout-color-2": on("muted", c["bg"]), "layout-color-3": on("muted", c["bg"], 3),
        "layout-border-0": c["border"], "layout-border-1": c["border"], "layout-border-2": C.mix(c["border"], c["fg"], 0.2),
        "toolbox-background-color": side, "toolbox-background-color-inactive": side, "toolbox-text-color": on("fg", side), "toolbox-text-color-inactive": on("muted", side),
        "tabs-toolbar-background-color": side, "lwt-accent-color": side, "lwt-text-color": on("fg", side), "toolbar-bgcolor": c["bg"], "toolbar-color": c["fg"],
        "spaces-bg-color": side, "spaces-button-text-color": on("fg", side), "spaces-button-active-bg-color": c["accent"], "spaces-button-active-text-color": c["accent_fg"],
        "spaces-button-badge-bg-color": c["red"], "spaces-button-badge-text-color": C.best_fg(c["red"]),
        "sidebar-background-color": c["bg_alt"], "sidebar-text-color": on("fg", c["bg_alt"]), "toolbar-field-background-color": c["surface"], "toolbar-field-color": c["fg"],
        "toolbar-field-focus-border-color": c["accent"], "focus-outline-color": c["accent"], "panel-background-color": c["bg_alt"], "panel-text-color": c["fg"], "panel-border-color": c["border"],
        "arrowpanel-background": c["bg_alt"], "arrowpanel-color": c["fg"], "arrowpanel-border-color": c["border"],
        "button-background-color-primary": c["accent"], "button-text-color-primary": c["accent_fg"], "button-primary-background-color": c["accent"], "button-primary-text-color": c["accent_fg"],
        "button-border-radius": f"{r}px", "listbox-border-radius": f"{max(3, r // 2)}px"}
    return f"""/* LinuxRicer Thunderbird theme ({ctx.p.name}). Generated locally. */
:root {{
  color-scheme: {'dark' if ctx.dark else 'light'} !important;
""" + "".join(f"  --{k}: {x} !important;\n" for k, x in v.items()) + f"""}}
#navigation-toolbox, #titlebar, unified-toolbar {{ background: {side} !important; color: {on('fg', side)} !important; }}
#folderPane, #folderPaneHeaderBar {{ background: {c['bg_alt']} !important; color: {on('fg', c['bg_alt'])} !important; }}
menupopup, panel {{ --panel-background: {c['bg_alt']} !important; --panel-color: {c['fg']} !important; --panel-border-radius: {r + 2}px !important; }}
""" + (drawn_css.thunderbird(look, c, ctx.dark) if look else "")


class Thunderbird(Module):
    id = "thunderbird"
    name = "Thunderbird"
    category = "apps"
    icon = "lr-mail-symbolic"
    description = "Mail, calendar and contacts. The window takes your colours; mails stay as they were written."
    keywords = "mail email betterbird"
    binaries = ["thunderbird", "betterbird"]
    flatpaks = ["org.mozilla.Thunderbird", "net.thunderbird.Thunderbird", "eu.betterbird.Betterbird"]
    snaps = ["thunderbird"]
    packages = {"debian": ["thunderbird"], "arch": ["thunderbird"], "fedora": ["thunderbird"]}
    flatpak_install = "org.mozilla.Thunderbird"
    options = [Option("radius", "Corner radius", "int", "@style.radius", min=0, max=24),
               look_option("The tabs, the folders and the menus as in one of the drawn rices")]
    apply_note = "Restart Thunderbird to see it."
    restart = {"thunderbird": "Thunderbird", "thunderbird-bin": "Thunderbird", "betterbird": "Betterbird", "betterbird-bin": "Betterbird"}

    def detect(self, env: E.Environment) -> Detection:
        d = super().detect(env)
        n = len(_profiles(THUNDERBIRD_BASES))
        d.detail = f"{n} profile(s)"
        if n and not d.installed:
            d.installed, d.sources = True, ["config"]
        return d

    def plan(self, ctx: Context) -> Plan:
        plan, css = Plan("Thunderbird"), _mail_chrome(ctx)
        profiles = _profiles(THUNDERBIRD_BASES)
        if not profiles:
            plan.notes.append("No profile found. Start Thunderbird once, then apply again.")
        for _label, _name, p in profiles:
            plan.add(FileWrite(p / "chrome/linuxricer.css", css),
                     FileWrite(p / "chrome/userChrome.css", lambda old: fsutil.upsert_block(old, "theme", '@import url("linuxricer.css");', fsutil.CSS, position="start")),
                     FileWrite(p / "user.js", lambda old: fsutil.upsert_block(
                         old, "prefs", 'user_pref("toolkit.legacyUserProfileCustomizations.stylesheets", true);', fsutil.SLASH)))
        return plan


# ---------------------------------------------------------- LibreOffice
_OFFICE = "/org.openoffice.Office"
_OFFICE_OURS = re.compile(  # what an earlier apply wrote, also after LibreOffice has put it in its own words
    r"""<item oor:path="/org\.openoffice\.Office\.(?:UI/ColorScheme/ColorSchemes"><node oor:name="LinuxRicer"|UI/ColorScheme/ColorSchemes/[^"]*\['LinuxRicer'\]|"""
    r"""UI/ColorScheme"><prop oor:name="CurrentColorScheme"|Common/Appearance"><prop oor:name="(?:LibreOfficeTheme|ApplicationAppearance|UseOnlyWhiteDocBackground)").*?</item>\n?""", re.S)


def office_profiles() -> list[Path]:
    """The settings of each LibreOffice that has been started at least once."""
    tail = "libreoffice/4/user/registrymodifications.xcu"
    return [p for p in (CONFIG / tail, HOME / ".var/app/org.libreoffice.LibreOffice/config" / tail, HOME / "snap/libreoffice/current/.config" / tail) if p.is_file()]


def _office_scheme(ctx: Context) -> str:
    c = ctx.c
    page = c["bg"] if ctx.o["page"] else "#ffffff"
    link, quiet = C.ensure_contrast(c["accent"], page, 4.5), C.mix(page, C.best_fg(page), 0.22)
    colours = {
        "DocColor": page, "DocBoundaries": c["border"], "AppBackground": c["bg_deep"], "TableBoundaries": quiet, "Links": link, "LinksVisited": C.ensure_contrast(c["accent2"], page, 4.5),
        "Spell": C.ensure_contrast(c["red"], page, 3), "Grammar": C.ensure_contrast(c["blue"], page, 3), "SmartTags": C.ensure_contrast(c["magenta"], page, 3),
        "WriterFieldShadings": C.mix(page, c["accent"], 0.18), "WriterIdxShadings": C.mix(page, c["accent"], 0.1), "WriterHeaderFooterMark": link, "WriterPageBreaks": link,
        "WriterSectionBoundaries": quiet, "CalcGrid": quiet, "CalcCellFocus": link, "CalcPageBreakManual": link, "CalcProtectedBackground": C.mix(page, C.best_fg(page), 0.08),
        "DrawGrid": quiet, "BASICEditor": c["bg"], "BASICIdentifier": c["fg"], "BASICComment": c["muted"], "BASICNumber": c["orange"], "BASICString": c["green"], "BASICOperator": c["cyan"],
        "BASICKeyword": c["magenta"], "BASICError": c["red"],
        "WindowColor": c["bg"], "WindowTextColor": c["fg"], "BaseColor": c["bg"], "ButtonColor": c["surface"], "ButtonTextColor": c["fg"], "AccentColor": c["accent"],
        "DisabledColor": c["bg_alt"], "DisabledTextColor": c["muted"], "ShadowColor": c["bg_deep"], "SeparatorColor": c["border"], "FaceColor": c["bg_alt"], "ActiveColor": c["accent"],
        "ActiveTextColor": c["accent_fg"], "ActiveBorderColor": c["accent"], "FieldColor": c["surface"], "MenuBarColor": c["bg_alt"], "MenuBarTextColor": c["fg"],
        "MenuBarHighlightColor": c["accent"], "MenuBarHighlightTextColor": c["accent_fg"], "MenuColor": c["bg_alt"], "MenuTextColor": c["fg"], "MenuHighlightColor": c["accent"],
        "MenuHighlightTextColor": c["accent_fg"], "MenuBorderColor": c["border"], "InactiveColor": c["bg_alt"], "InactiveTextColor": c["muted"], "InactiveBorderColor": c["border"]}

    def prop(name: str, value: object) -> str:
        return f'<prop oor:name="{name}" oor:op="fuse"><value>{value}</value></prop>'

    def item(path: str, inside: str) -> str:
        return f'<item oor:path="{_OFFICE}{path}">{inside}</item>\n'
    nodes = "".join(f'<node oor:name="{k}">{prop("Color", int(v[1:], 16))}</node>' for k, v in colours.items())
    return (item(".UI/ColorScheme/ColorSchemes", f'<node oor:name="LinuxRicer" oor:op="replace">{nodes}</node>') + item(".UI/ColorScheme", prop("CurrentColorScheme", "LinuxRicer"))
            + item(".Common/Appearance", prop("LibreOfficeTheme", 1)) + item(".Common/Appearance", prop("ApplicationAppearance", 2 if ctx.dark else 1))
            + item(".Common/Appearance", prop("UseOnlyWhiteDocBackground", "false" if ctx.o["page"] else "true")))


class LibreOffice(Module):
    id = "libreoffice"
    name = "LibreOffice"
    category = "apps"
    icon = "lr-document-symbolic"
    description = "Adds a colour scheme named LinuxRicer and selects it. Your documents don't change."
    keywords = "writer calc impress office"
    binaries = ["libreoffice", "soffice"]
    flatpaks = ["org.libreoffice.LibreOffice"]
    snaps = ["libreoffice"]
    packages = {"debian": ["libreoffice"], "arch": ["libreoffice-fresh"], "fedora": ["libreoffice"]}
    flatpak_install = "org.libreoffice.LibreOffice"
    options = [Option("page", "Colour the page too", "bool", False, subtitle="Off: the page stays white, as it will be printed")]
    apply_note = "You will see it the next time you open LibreOffice."

    def plan(self, ctx: Context) -> Plan:
        plan, scheme = Plan("LibreOffice"), _office_scheme(ctx)
        profiles = office_profiles()
        if not profiles:
            plan.notes.append("No settings found. Start LibreOffice once, then apply again.")
        elif runner.process_running("soffice.bin"):  # it writes its settings when it closes, over whatever is there
            plan.notes.append("LibreOffice is open. Close it, then apply again.")
            return plan

        def edit(old):
            end = (old or "").rfind("</oor:items>")
            if old is None or end < 0:
                return old
            return _OFFICE_OURS.sub("", old[:end]) + scheme + old[end:]
        for p in profiles:
            plan.add(FileWrite(p, edit))
        return plan


# ------------------------------------------------------------- Chromium
CHROMIUM = [("Google Chrome", "google-chrome", "com.google.Chrome"), ("Chromium", "chromium", "org.chromium.Chromium"),
            ("Brave", "brave-browser", "com.brave.Browser"), ("Brave", "brave", None),
            ("Vivaldi", "vivaldi", "com.vivaldi.Vivaldi"), ("Ungoogled Chromium", None, "io.github.ungoogled_software.ungoogled_chromium"),
            ("Chromium", "chromium-browser", None), ("Microsoft Edge", "microsoft-edge", "com.microsoft.Edge")]
# Flathub's launcher for these browsers (refi64/cobalt) adds the flags in this file at every start, one per line,
# '#' for comments. Not Google Chrome: its own builds ignore --load-extension since version 137.
FLAG_FILES = {"com.brave.Browser": "brave-flags.conf", "org.chromium.Chromium": "chromium-flags.conf",
              "io.github.ungoogled_software.ungoogled_chromium": "chromium-flags.conf"}


def _load_theme_flag(old: str | None, theme: Path) -> str:
    """Load the theme folder at browser start. Only the last --load-extension counts, so ours goes last and
    repeats the folders you load yourself."""
    own = re.findall(r"^\s*--load-extension=(.+?)\s*$", fsutil.remove_block(old or "", "theme"), re.M)
    dirs = [d for d in (own[-1].split(",") if own else []) if d != str(theme)]
    return fsutil.upsert_block(old, "theme", "--load-extension=" + ",".join([*dirs, str(theme)]), last=True)


class Chromium(Module):
    id = "chromium"
    name = "Chrome / Brave / Chromium"
    category = "apps"
    icon = "lr-browser-symbolic"
    description = ("Builds a local browser theme. Brave and Chromium from Flathub load it by themselves at every "
                   "start; in other browsers you load it once from chrome://extensions.")
    binaries = [b for _n, b, _f in CHROMIUM if b]
    flatpaks = [f for _n, _b, f in CHROMIUM if f]
    snaps = ["chromium"]
    packages = {"debian": ["chromium"], "arch": ["chromium"]}
    flatpak_install = "com.brave.Browser"
    options = [Option("flatpak_access", "Let Flatpak browsers read the theme folder", "bool", True),
               Option("autoload", "Load the theme when the browser starts", "bool", True,
                      subtitle="Brave and Chromium from Flathub: adds one line to the browser's own flags file. It "
                               "replaces the theme or colour picked inside the browser"),
               official_option()]
    apply_note = "Restart the browser to see the new colours."
    restart = {"brave": "Brave", "chromium": "Chromium", "chrome": "Chrome or Chromium", "vivaldi-bin": "Vivaldi",
               "msedge": "Edge"}

    def plan(self, ctx: Context) -> Plan:
        c = ctx.c
        rgb = lambda k: list(C.to_rgb(c[k]))  # noqa: E731
        manifest = {
            "manifest_version": 3, "name": f"LinuxRicer - {ctx.p.name}", "version": "1.0.0",
            "description": "Generated locally by LinuxRicer",
            "theme": {"colors": {
                "frame": rgb("bg_alt"), "frame_inactive": rgb("bg_alt"), "frame_incognito": rgb("bg_deep"),
                "toolbar": rgb("surface"), "toolbar_text": rgb("fg"), "toolbar_button_icon": rgb("fg"),
                "tab_text": rgb("fg"), "tab_background_text": rgb("muted"), "tab_background_text_inactive": rgb("muted"),
                "bookmark_text": rgb("fg"), "background_tab": rgb("bg_alt"), "background_tab_inactive": rgb("bg_alt"),
                "ntp_background": rgb("bg"), "ntp_text": rgb("fg"), "ntp_link": rgb("accent"),
                "omnibox_background": rgb("bg"), "omnibox_text": rgb("fg"), "button_background": rgb("surface"),
            }, "properties": {"ntp_background_alignment": "bottom"}},
        }
        official = ctx.o["official"] and ports.text(ctx.p, "chromium")
        if official:
            manifest = json.loads(official)
            manifest["name"] = f"LinuxRicer - {manifest.get('name', ctx.p.name)}"
        d = EXPORT_DIR / "chromium-theme"
        plan = Plan("Chromium browsers").add(FileWrite(d / "manifest.json", json.dumps(manifest, indent=2)))
        if ctx.o["flatpak_access"]:
            plan.add(*(flatpak.grant_read(fp, d) for _n, _b, fp in CHROMIUM if fp and fp in ctx.env.flatpaks))
        auto, manual = [], []
        for name, binary, fp in CHROMIUM:
            if binary and runner.which(binary) and name not in manual:
                manual.append(name)
            if not fp or fp not in ctx.env.flatpaks:
                continue
            if ctx.o["autoload"] and ctx.o["flatpak_access"] and fp in FLAG_FILES:
                plan.add(FileWrite(HOME / ".var/app" / fp / "config" / FLAG_FILES[fp],
                                   lambda old: _load_theme_flag(old, d)))
                auto.append(f"{name} (Flatpak)")
            else:
                manual.append(f"{name} (Flatpak)")
        if auto:
            plan.notes.append(f"{', '.join(auto)}: restart it to see the theme. Later rices need only a restart too.")
        if manual:
            plan.notes.append(f"{', '.join(manual)}: open chrome://extensions, turn on Developer mode, choose 'Load "
                              f"unpacked' and pick {d}. Do the same after another rice.")
        return plan


# --------------------------------------------------------------- Vesktop
VENCORD_DIRS = [CONFIG / "vesktop/themes", CONFIG / "Vencord/themes",
                HOME / ".var/app/dev.vencord.Vesktop/config/vesktop/themes"]


class Vesktop(Module):
    id = "vesktop"
    name = "Discord (Vesktop / Vencord)"
    category = "apps"
    icon = "lr-chat-symbolic"
    description = "Writes a QuickCSS theme file. Enable it under Settings → Themes."
    binaries = ["vesktop"]
    flatpaks = ["dev.vencord.Vesktop"]
    config_markers = [".config/Vencord", ".config/vesktop"]
    packages = {"arch": ["vesktop"]}
    flatpak_install = "dev.vencord.Vesktop"
    apply_note = "Enable 'linuxricer.theme.css' in Vencord → Themes."

    def plan(self, ctx: Context) -> Plan:
        c = ctx.c
        css = f"""/**
 * @name LinuxRicer
 * @author LinuxRicer
 * @description {ctx.p.name} palette, generated locally
 * @version 1.0.0
 */
:root, .theme-dark, .theme-light, .visual-refresh {{
  --background-primary: {c['bg']}; --background-secondary: {c['bg_alt']}; --background-secondary-alt: {c['bg_alt']};
  --background-tertiary: {c['bg_deep']}; --background-floating: {c['bg_alt']};
  --background-base-lowest: {c['bg_deep']}; --background-base-lower: {c['bg_alt']}; --background-base-low: {c['bg_alt']};
  --background-surface-high: {c['surface']}; --background-surface-higher: {c['surface']};
  --background-surface-highest: {c['surface_hi']};
  --background-modifier-hover: {C.rgba(c['accent'], 0.08)}; --background-modifier-selected: {C.rgba(c['accent'], 0.16)};
  --background-modifier-accent: {c['border']}; --channeltextarea-background: {c['surface']};
  --text-normal: {c['fg']}; --text-default: {c['fg']}; --text-muted: {c['muted']}; --header-primary: {c['fg']};
  --header-secondary: {c['muted']}; --text-link: {c['accent2']}; --interactive-normal: {c['muted']};
  --interactive-hover: {c['fg']}; --interactive-active: {c['accent']}; --channels-default: {c['muted']};
  --brand-experiment: {c['accent']}; --brand-500: {c['accent']}; --brand-560: {c['accent_active']};
  --button-filled-brand-background: {c['accent']}; --scrollbar-thin-thumb: {c['border']};
  --scrollbar-auto-thumb: {c['border']}; --border-subtle: {c['border']};
}}
"""
        plan = Plan("Vesktop")
        targets = [d for d in VENCORD_DIRS if d.parent.exists()] or [VENCORD_DIRS[0]]
        for d in targets:
            plan.add(FileWrite(d / "linuxricer.theme.css", css))
        return plan


# ------------------------------------------------------------- Spicetify
class Spicetify(Module):
    id = "spicetify"
    rice_default = False
    name = "Spotify (Spicetify)"
    category = "apps"
    icon = "lr-music-symbolic"
    description = "Colour scheme for Spicetify. Only acts if you already use Spicetify."
    binaries = ["spicetify"]
    install_note = "Spicetify modifies Spotify itself; install it yourself from the official project if you want it."
    url = "https://spicetify.app"
    options = [Option("apply", "Run 'spicetify apply' afterwards", "bool", True)]

    def plan(self, ctx: Context) -> Plan:
        c = ctx.c
        b = C.bare
        ini = "[LinuxRicer]\n" + "".join(f"{k:<18} = {b(c[v])}\n" for k, v in (
            ("text", "fg"), ("subtext", "muted"), ("main", "bg"), ("main-elevated", "surface"), ("sidebar", "bg_alt"),
            ("player", "bg_alt"), ("card", "surface"), ("shadow", "bg_deep"), ("selected-row", "fg"),
            ("button", "accent"), ("button-active", "accent_hover"), ("button-disabled", "border"),
            ("tab-active", "surface"), ("notification", "accent2"), ("notification-error", "red"),
            ("misc", "muted"), ("highlight", "surface"), ("highlight-elevated", "surface_hi")))
        d = CONFIG / "spicetify/Themes/LinuxRicer"
        plan = Plan("Spicetify").add(FileWrite(d / "color.ini", ini),
                                     FileWrite(d / "user.css", lambda old: old if old is not None else "/* LinuxRicer */\n"))
        select = ["spicetify", "config", "current_theme"]
        conf = fsutil.read_text(CONFIG / "spicetify/config-xpui.ini")
        old = [fsutil.ini_get(conf, "Setting", k) or "" for k in ("current_theme", "color_scheme")]
        plan.add(Command([*select, "LinuxRicer", "color_scheme", "LinuxRicer"], "Select theme in Spicetify",
                         rerun_on_restore=False, undo=[*select, old[0], "color_scheme", old[1]]))
        if ctx.o["apply"]:
            plan.add(Command(["spicetify", "apply"], "Apply Spicetify", timeout=180))
        return plan


# -------------------------------------------------------------------- Qt
class QtCt(Module):
    id = "qt"
    name = "Qt and KDE apps"
    category = "apps"
    icon = "lr-window-symbolic"
    description = "KDE's own programs, such as Dolphin and Kate, in your colours on a desktop that is not Plasma, and all other Qt programs through qt5ct and qt6ct."
    binaries = [*D.QT_TOOLS, *D.KDE_PROGRAMS]
    packages = {"debian": ["qt5ct", "qt6ct"], "arch": ["qt5ct", "qt6ct"]}
    options = [Option("env", "Set QT_QPA_PLATFORMTHEME for my session", "bool", False,
                      subtitle="Writes ~/.config/environment.d/90-linuxricer-qt.conf (log out to apply)")]

    def detect(self, env) -> Detection:
        got = super().detect(env)
        return got if not env.is_de("kde") or D.qt_tools() else Detection(False, [])  # there the Plasma target does it

    def plan(self, ctx: Context) -> Plan:
        c = ctx.c
        q = lambda k: "#ff" + C.bare(c[k])  # noqa: E731
        light = C.shift(c["surface"], 0.08, ctx.dark)
        roles = [q("fg"), q("surface"), "#ff" + C.bare(light), q("surface_hi"), q("bg_deep"), q("border"), q("fg"),
                 "#ffffffff", q("fg"), q("bg"), q("bg_alt"), "#ff000000", q("accent"), q("accent_fg"), q("accent2"),
                 q("magenta"), q("surface"), "#ff000000", q("surface"), q("fg"), q("muted")]
        inactive = list(roles)
        disabled = list(roles)
        for i in (0, 6, 8):
            disabled[i] = q("subtle")
        scheme = ("[ColorScheme]\n" f"active_colors={', '.join(roles)}\n" f"disabled_colors={', '.join(disabled)}\n"
                  f"inactive_colors={', '.join(inactive)}\n")
        plan = Plan("Qt")
        for tool in D.qt_tools():
            path = CONFIG / tool / "colors/LinuxRicer.conf"

            def edit(old, path=path):
                t = fsutil.ini_set(old, "Appearance", "color_scheme_path", str(path), spaced=False)
                t = fsutil.ini_set(t, "Appearance", "custom_palette", "true", spaced=False)
                return t
            plan.add(FileWrite(path, scheme), FileWrite(CONFIG / tool / f"{tool}.conf", edit))
        if not ctx.env.is_de("kde") and (plan.actions or D.kde_programs()):
            plan.add(kde_scheme_file(ctx.c), FileWrite(CONFIG / "kdeglobals", kde_colours(ctx.c), "Colours for KDE apps"), *kate_actions(ctx))
        if ctx.o["env"]:
            theme = "qt6ct" if runner.which("qt6ct") and not runner.which("qt5ct") else "qt5ct"
            plan.add(FileWrite(CONFIG / "environment.d/90-linuxricer-qt.conf", f"QT_QPA_PLATFORMTHEME={theme}\n"))
        if not plan.actions:
            plan.notes.append("Install qt5ct/qt6ct first.")
        return plan


# --------------------------------------------------------------- Flatpak
class FlatpakApps(Module):
    id = "flatpak_apps"
    name = "All other Flatpak apps"
    category = "apps"
    icon = "lr-window-symbolic"
    description = "Lets every Flatpak app wear the rice, also those without a target of their own: they may read your themes and colours, and nothing else."
    options = [Option("qt", "KDE and Qt apps too", "bool", True, subtitle="Your colours in ~/.config/kdeglobals, which these apps may read"),
               Option("force", "Force the theme with GTK_THEME", "bool", False,
                      subtitle="Only for an old app that stays grey. Newer GNOME apps lose their spacing and shapes with it")]
    apply_note = "Flatpak apps show the rice the next time they start."

    def detect(self, env) -> Detection:
        n = len(env.flatpaks) if env.has_flatpak else 0
        return Detection(n > 0, ["flatpak"] if n else [], f"{n} apps" if n else "")

    def plan(self, ctx: Context) -> Plan:
        plan = Plan("Flatpak apps")
        folders = ["xdg-config/gtk-4.0:ro", "xdg-data/themes:ro", "~/.themes:ro"]
        env: dict[str, str | None] = {}
        theme = THEME_NAME if "gtk_theme" in ctx.also else ctx.rice.desktop.get("gtk_theme", "")
        old = flatpak.forced()
        if ctx.o["force"] and theme:
            env["GTK_THEME"] = theme
        elif old:
            env["GTK_THEME"] = None
            plan.notes.append(f"All Flatpak apps were told to use the theme {old} (GTK_THEME). That is taken back: they follow your desktop.")
        if ctx.o["qt"] and flatpak.has_runtime("org.kde.Platform"):
            folders.append("xdg-config/kdeglobals:ro")
            env["QT_QPA_PLATFORMTHEME"] = "kde"
            if not ctx.env.is_de("kde"):  # there the Plasma target does it
                plan.add(FileWrite(CONFIG / "kdeglobals", kde_colours(ctx.c), "Colours for KDE apps"))
        return plan.add(flatpak.for_all(folders, env))


MODULES = [Firefox, Thunderbird, LibreOffice, Chromium, Vesktop, Spicetify, QtCt, FlatpakApps]
