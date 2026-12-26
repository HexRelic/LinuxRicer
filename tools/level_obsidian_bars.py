#!/usr/bin/env python3
"""Developer tool: make Obsidian's tab bar and window buttons fit together, in the themes made for LinuxRicer.

Usage: python3 tools/level_obsidian_bars.py          write the section into every theme named in BARS
       python3 tools/level_obsidian_bars.py check    only say which files would change

Obsidian draws the window buttons on their own, in the middle of its default tab bar. They never follow a theme.
A theme that starts its panes below the edge of the window, or gives the tab bar space or a height of its own,
moves the icons and leaves the buttons where they were. The buttons also bring a box of their own, and it covers the
corner of the pane under it. The section written here puts the icons back on the line, takes the box away and keeps
the rest of the theme. BARS says how far below the edge the panes of each theme begin.

Where a theme needs it was measured in the real Obsidian, and has to be again for a new theme: load it, and compare
the middle of the icons with the middle of the window buttons, with the sidebars open and closed. More than 1px is
too much. Then look at it, in both halves: numbers do not say that a title bar covers the tabs. tools/import_obsidian_themes.py calls level(), so importing again keeps the section.

The community themes are their authors' own files and stay as they are.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parent.parent
THEMES = ROOT / "linuxricer/data/obsidian-themes"
PORT = ROOT / "linuxricer/data/ports/cybernetrunner/obsidian/theme.css"  # a theme too, but it came with its rice


class Bars(NamedTuple):
    """Pixels between the edge of the window and the top of the bars, at most 6: more leaves no room for the icons."""
    side: int = 0
    root: int = 0
    more: str = ""  # rules only this theme needs
    level: bool = True  # False: the icons are on the line already, only the box behind the buttons goes


FRAME = "body.is-hidden-frameless:not(.is-mobile)"


def _top(**splits: str) -> str:
    """Panes that began too far down for the icons, at most 6px below the edge now."""
    where = {"root": ".workspace-split.mod-root", "left": ".workspace-split.mod-left-split", "right": ".workspace-split.mod-right-split"}
    return "".join(f"{FRAME} {where[k]} {{ {v}; }}\n" for k, v in splits.items())


BAR, INNER = ".workspace-tabs.mod-top > .workspace-tab-header-container", ".workspace-tab-header-container-inner"
NOTES, SIDE = ".workspace-split.mod-root", ".workspace-split.mod-sidedock"
ROOT_6 = _top(root="padding-top: 6px")
ALL_6 = _top(root="padding-top: 6px", left="padding-top: 6px", right="padding-top: 6px")


def _on_dark(quiet: str, loud: str) -> str:
    """The light half has a dark bar and ribbon, and its icons were made for a light page."""
    where = [".theme-light .workspace-ribbon", f".theme-light {BAR}"]
    active = f".theme-light {SIDE} {BAR} .workspace-tab-header.is-active .workspace-tab-header-inner-icon"
    return ("/* The bar and the ribbon are dark in the light half too: icons and words that can be seen on them */\n"
            + ",\n".join(where) + f" {{\n  --icon-color: {quiet};\n  --icon-color-hover: {loud};\n  --icon-color-focused: {loud};\n"
            f"  --icon-color-active: {loud};\n  --tab-text-color: {quiet};\n  --tab-text-color-focused: {quiet};\n}}\n"
            f"body{active} {{ color: {loud}; }}\n")


BARS: dict[str, Bars] = {
    # the notes begin lower
    "Abyssal-Sea-Glass": Bars(0, 6, ROOT_6), "Arrakis-Spice": Bars(0, 6), "Emberfall": Bars(0, 4), "Event-Horizon": Bars(0, 5, (
        "/* The blur of the title bar lay over the icons too, and nobody could read them */\n"
        f"{FRAME}:not(.starter, .is-popout-modal) .titlebar {{ background: transparent; backdrop-filter: none; }}\n"
        "/* The blur of the ribbon ties this one to the ribbon, which begins below the tab bar */\n"
        f"{FRAME} .workspace-ribbon .sidebar-toggle-button {{ top: calc(-1 * var(--header-height)); }}\n")),
    "Fontaine": Bars(0, 6, ROOT_6), "Graffiti2": Bars(0, 6, (
        "/* The title bar was a board in front of the tabs */\n"
        f"{FRAME}:not(.starter, .is-popout-modal) :is(.titlebar, .titlebar-inner) {{ background: transparent; border-bottom: none; box-shadow: none; }}\n")),
    "Hallowtide": Bars(0, 4), "Harvest-Field": Bars(0, 6, ROOT_6),
    "High-Noon": Bars(0, 6, ROOT_6), "Kemet": Bars(0, 6, ROOT_6 + (
        "/* The arch of the pane ran through the button that closes the window */\n"
        f"{FRAME} {NOTES} .workspace-tabs.mod-top-right-space {{ border-top-right-radius: var(--radius-l); }}\n")),
    "Lycoris": Bars(0, 5, _on_dark("var(--xx-side-faint)", "var(--xx-side-text)")),
    "Mistral-Overlook": Bars(0, 6, _top(root="padding-top: 4px")),
    "Neo-Skyline": Bars(0, 5), "Neon-Koi-Pond": Bars(0, 6, ROOT_6 + (
        "/* Between two notes, not above the first one */\n"
        f"{FRAME} {NOTES} .workspace-split.mod-horizontal > .workspace-tabs.mod-top {{ margin-top: 0; }}\n")),
    "Neon-Transit": Bars(0, 4), "Porcelain-Lacquer": Bars(0, 6, ROOT_6),
    "Rain-Noir": Bars(0, 6, ROOT_6), "Redacted": Bars(0, 6, ROOT_6), "Rift-Apart": Bars(0, 6, ROOT_6), "Toscana": Bars(0, 4),
    "Vermilion-Reliquary": Bars(0, 4),
    # the sidebars too
    "Barbiecore": Bars(6, 6, ALL_6), "Cyberpunk": Bars(4, 4), "Ex-Libris": Bars(6, 4, _top(left="padding-top: 5px", right="padding-top: 5px")),
    "Glacial-Fjord": Bars(6, 6, ALL_6), "Grimoire": Bars(4, 4), "Orange-Cats": Bars(6, 6, ALL_6), "Selene": Bars(4, 4), "Starfield": Bars(6, 6),
    "Steampunk": Bars(5, 5), "Synthwave-Miami": Bars(4, 4), "Terracotta": Bars(6, 6, ALL_6),
    # nothing begins lower, but the bar has space, a height or a lifted tab of its own
    "Alchemy-Laboratory": Bars(), "Art-Deco-Hotel": Bars(), "Cappadocia-Dawn": Bars(), "Mars-Colony": Bars(),
    "Questbound-Realms": Bars(), "Roman-Villa": Bars(),
    "Gothic-Cathedral": Bars(0, 0, (
        "/* The tabs are 34px high and would hang over the end of the bar */\n"
        f"{FRAME} {NOTES} .workspace-tabs.mod-top:not(.mod-stacked) > .workspace-tab-header-container > {INNER} {{ height: calc(var(--header-height) - 3px); margin-top: 3px; }}\n")),
    "Neon-Riot": Bars(0, 0, (
        "/* The icons of the sidebars have frames of 32px */\n"
        f"{FRAME} {SIDE} {BAR} > {INNER} {{ margin-top: 3px; padding-top: 0; padding-bottom: 0; }}\n")),
    # its lights hang over the first 10px, and its window buttons are a pill of their own: all of it on one line, 3px lower
    "Yuletide": Bars(0, 6, ROOT_6 + (
        "/* Room for the lights along the edge: the line is 3px lower here */\n"
        f"{FRAME} .workspace-ribbon,\n{FRAME} .workspace-split {BAR} {{ --header-height: 46px; }}\n"
        f"{FRAME} .titlebar-button-container.mod-right {{ top: 7px !important; padding: 2px 5px !important; }}\n"
        "/* Obsidian has a second, empty holder for buttons. It was a pill too, hidden behind the first */\n"
        f"{FRAME} .titlebar-button-container.mod-left {{ display: none !important; }}\n")),
    # everything is on the line, but the buttons had a box of another colour
    **{d: Bars(level=False) for d in ("Christmas-Night", "Deep-Field", "Sanguis", "Sugar", "Volcanic")},
    "Carbon-Brutalist": Bars(level=False, more=_on_dark("var(--cb-invert-fg)", "#ffffff")),
}
PORT_BARS = Bars()

START, END = "/* ---- The tab bar and the window buttons ----", "/* ---- end: the tab bar and the window buttons ---- */\n"


def section(b: Bars) -> str:
    level = f"""
   Obsidian puts the window buttons on a line of its own, in the middle of its default tab bar. Panes that begin
   lower, or a bar with space of its own, take the icons off that line. These rules bring them back to it.
   --bar-top: how far below the edge of the window the sidebars and the notes begin. */
{FRAME} {SIDE} {{ --bar-top: {b.side}px; }}
{FRAME} {NOTES} {{ --bar-top: {b.root}px; }}
{FRAME} .workspace-split {BAR} {{
  align-items: flex-start;
  height: calc(var(--header-height) - var(--bar-top));
  min-height: 0;
  padding-top: 0;
  padding-bottom: 0;
}}
{FRAME} .workspace-split {BAR} > * {{
  box-sizing: border-box;
  height: calc(var(--header-height) - 1px);
  margin-top: calc(-1 * var(--bar-top));
  margin-bottom: 0;
}}
{FRAME} {SIDE} {BAR} > {INNER} {{
  height: calc(var(--header-height) - 7px);
  margin-top: calc(6px - var(--bar-top));
  padding-top: 1px;
  padding-bottom: 7px;
  transform: none;
}}
{FRAME} {SIDE} {BAR} .workspace-tab-header {{
  margin-top: 0;
  margin-bottom: 0;
  transform: none;
}}
{FRAME} {NOTES} .workspace-tabs.mod-top:not(.mod-stacked) > .workspace-tab-header-container > {INNER} {{
  height: calc(var(--header-height) - max(5px, var(--bar-top)));
  margin-top: calc(max(5px, var(--bar-top)) - var(--bar-top));
}}
/* On macOS Obsidian fixes this one to the window, outside the pane */
{FRAME}.mod-macos:not(.is-popout-window) {BAR} > .sidebar-toggle-button.mod-secondary {{
  margin-top: 0;
  background-color: transparent;
}}
""" if b.level else " */\n"
    return f"""{START}{level}/* The buttons sit on the bar itself: a box of their own would cover what is under it */
{FRAME}:not(.is-fullscreen) .titlebar-button-container.mod-right {{
  background-color: transparent;
}}
{b.more}{END}"""


def level(css: str, b: Bars) -> str:
    """The theme with the section at its end, in place of one that is there already."""
    a = css.find(START)
    if a >= 0:
        css = css[:a] + css[css.index(END, a) + len(END):]
    return css.rstrip("\n") + "\n\n" + section(b)


def files() -> dict[Path, Bars]:
    return {**{THEMES / d / "theme.css": b for d, b in BARS.items()}, PORT: PORT_BARS}


def main() -> int:
    check, stale = sys.argv[1:] == ["check"], 0
    for path, b in files().items():
        old = path.read_text(encoding="utf-8")
        new = level(old, b)
        if new != old:
            stale += 1
            print(("would change " if check else "") + str(path.relative_to(ROOT)))
            if not check:
                path.write_text(new, encoding="utf-8")
    return 1 if check and stale else 0


if __name__ == "__main__":
    raise SystemExit(main())
