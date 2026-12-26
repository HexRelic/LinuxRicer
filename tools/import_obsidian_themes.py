#!/usr/bin/env python3
"""Developer tool: vendor a folder of Obsidian themes into
linuxricer/data/obsidian-themes/ and (re)build its index.json.

Usage: python3 tools/import_obsidian_themes.py [SOURCE_DIR]   (default: ./Obsidian-themes)

Per theme only theme.css, manifest.json and LICENSE are copied.

Every theme in that folder was made for LinuxRicer: its manifest author becomes
"LinuxRicer", any authorUrl is dropped, and it is covered by LinuxRicer's own
licence (GPL-3.0-or-later), so it gets no separate LICENSE file. Themes that are
published on their own come from tools/official_themes.py instead: four by other
people, and Wildstyle. tools/level_obsidian_bars.py brings the icons of the tab
bar level with the window buttons; a new theme has to be measured for it. Remote
references (@import url(http…), url(http…)) are removed so a bundled theme
can never make Obsidian fetch anything from the network.
"""

from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from linuxricer.core import obsidian_themes as O  # noqa: E402
from tools.level_obsidian_bars import BARS, level  # noqa: E402
from tools.official_themes import OFFICIAL, SRC as OFFICIAL_SRC, install  # noqa: E402

SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "Obsidian-themes"
DEST = O.THEMES_DIR

OWN_LICENSE = "GPL-3.0-or-later"

# Shipped under a different name than the source theme, so no product name is used as a theme name.
# (source name -> shipped name, and comment text to neutralise in its CSS)
RENAME = {"Cyberpunk 2077": "Cyberpunk"}
TEXT_FIXES = {
    "Cyberpunk": [("NIGHT CITY  ::  a Cyberpunk 2077 inspired theme for Obsidian",
                   "NEON GRID  ::  a cyberpunk theme for Obsidian"),
                  ("Sources for the reference hues: the community-standard Cyberpunk 2077 UI\n   set",
                   "Reference hues: the classic cyberpunk neon\n   set"),
                  ("Arasaka daylight: bleached concrete", "Corporate daylight: bleached concrete")],
}

# Themes that already ship as dedicated LinuxRicer rices (their Obsidian theme is used there).
SKIP_PRESET = {"Starfield"}

# Look & feel per theme: (flavor, wallpaper generator)
LOOK = {
    "graffiti": ["Graffiti2", "Neon Riot"],
    "hud": ["Cyberpunk", "Phosphor-Grid", "Arcane Circuit", "Neon Rain", "Neon Transit", "ER Shift",
            "Rift Apart", "Event Horizon"],
    "retro": ["Redacted", "Synthwave Miami", "Steampunk", "Ex Libris", "Grimoire", "High Noon", "Art Deco Hotel",
              "Roman Villa", "Gothic Cathedral", "Kemet", "Primary", "Aether Dirigible", "Alchemy Laboratory"],
    "soft": ["Barbiecore", "Sugar", "Spring Bloom", "Orange Cats", "Mushroom Forest", "Summer Shore", "Snowy",
             "Christmas Night", "Yuletide", "Halloween", "Hallowtide", "Lycoris", "Porcelain Lacquer"],
}
WALL = {  # first match wins
    "circuit": ["Arcane Circuit", "Phosphor-Grid", "ER Shift"],
    "blocks": ["Carbon Brutalist", "Redacted"],
    "deco": ["Art Deco Hotel", "Roman Villa", "Kemet", "Aether Dirigible", "Steampunk"],
    "stained_glass": ["Gothic Cathedral", "Vermilion Reliquary", "Nocturne Conservatory", "Grimoire", "Sanguis"],
    "topo": ["Glacial Fjord", "Mistral Overlook", "Timberline", "Arrakis-Spice", "Cappadocia Dawn"],
    "isometric": ["Neo-Skyline", "Rift Apart", "Neon Transit"],
    "hexagons": ["Alchemy Laboratory", "Questbound Realms", "Primary", "Ex Libris"],
    "starfield": ["Deep Field", "Event Horizon", "Nebula Veil", "Selene", "Mars Colony", "Arcane Rift", "Fontaine"],
    "cyber_grid": ["Cyberpunk", "Neon Rain", "Synthwave Miami"],
    "graffiti_wall": ["Graffiti2", "Neon Riot"],
    "mountains": ["Harvest Field", "Selva", "Solarpunk Canopy", "Mushroom Forest", "Jade Pavilion", "Toscana",
                  "Autumn Ember", "Snowy", "Christmas Night", "Yuletide"],
    "waves": ["Abyssal & Sea Glass", "Sea Aquarium", "Summer Shore", "Neon Koi Pond", "Moonlit Onsen", "Rain Noir"],
    "soft_blobs": ["Barbiecore", "Sugar", "Spring Bloom", "Orange Cats", "Lycoris", "Porcelain Lacquer"],
    "bokeh": ["Halloween", "Hallowtide", "Erebus", "Emberfall", "Volcanic", "Terracotta"],
}
REMOTE = re.compile(r"@import\s+url\(\s*['\"]?https?://[^)]*\)\s*;?|url\(\s*['\"]?https?://[^)]*\)", re.I)


def look(name: str) -> tuple[str, str]:
    flavor = next((f for f, names in LOOK.items() if name in names), "clean")
    wall = next((w for w, names in WALL.items() if name in names), "gradient")
    return flavor, wall


def main() -> int:
    if not SRC.is_dir():
        print(f"no such folder: {SRC}")
        return 1
    if DEST.exists():
        shutil.rmtree(DEST)
    DEST.mkdir(parents=True)
    entries = []
    for src in sorted(p for p in SRC.iterdir() if (p / "theme.css").is_file() and (p / "manifest.json").is_file()):
        manifest = json.loads((src / "manifest.json").read_text(encoding="utf-8"))
        name = str(manifest.get("name") or src.name)
        name = RENAME.get(name, name)
        if name in OFFICIAL:
            continue  # a copy from somebody's vault: tools/official_themes.py takes the author's own file
        manifest["name"] = name
        dirname = re.sub(r"[^\w.-]+", "-", name).strip("-")
        css = (src / "theme.css").read_text(encoding="utf-8")
        for a, b in TEXT_FIXES.get(name, []):
            css = css.replace(a, b)
        if dirname in BARS:
            css = level(css, BARS[dirname])
        stripped = REMOTE.sub("/* remote reference removed by LinuxRicer (privacy) */", css)
        out = DEST / dirname
        out.mkdir()
        (out / "theme.css").write_text(stripped, encoding="utf-8")
        author, home, lic = "LinuxRicer", "", OWN_LICENSE
        manifest["author"] = author
        manifest.pop("authorUrl", None)
        (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        vars_ = O.parse_vars(stripped)
        palettes = {}
        for mode in O.modes(vars_):
            d = O.derive(stripped, name, mode)
            palettes[d["mode"]] = d["palette"]
        primary = O.derive(stripped, name)
        for mode, pal in palettes.items():
            pal["name"] = name if mode == primary["mode"] else f"{name} ({mode.capitalize()})"
        flavor, wall = look(name)
        entries.append({
            "name": name, "dir": dirname, "author": author, "home": home, "license": lic, "mode": primary["mode"], "palettes": palettes,
            "radius": primary["radius"], "fonts": primary["fonts"], "flavor": flavor, "wallpaper": wall,
            "preset": name not in SKIP_PRESET, "remote_removed": stripped != css,
        })
        print(f"{name:24} {primary['mode']:5} r={primary['radius']:2} {flavor:8} {wall:13}"
              f"{' (remote @import removed)' if stripped != css else ''}")
    entries = sorted(entries + [install(name, OFFICIAL_SRC) for name in OFFICIAL], key=lambda e: e["name"].lower())
    (DEST / "index.json").write_text(json.dumps({"format": "linuxricer-obsidian-themes", "version": 1,
                                                 "themes": entries}, indent=1) + "\n", encoding="utf-8")
    print(f"\n{len(entries)} themes -> {DEST.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
