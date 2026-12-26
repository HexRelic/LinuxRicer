#!/usr/bin/env python3
"""Developer tool: import the Obsidian themes that are published on their own, from their authors' own files:
four community themes, and Wildstyle, which is HexRelic's too.

Usage: python3 tools/official_themes.py [SOURCE_DIR]   (default: ./Obsidian-themes-official)

The source folder holds one folder per theme with the theme.css and manifest.json of the
commit named in OFFICIAL. The checksum must match, so a copy somebody edited in their own
vault can never again be shipped under the author's name.

The files are shipped unchanged, except that fonts embedded in them are left out (they have
licences of their own, and the rice sets the fonts anyway). A comment on top says so.

Each palette is read from the theme itself, in the look its author made the default. Where a
theme lets you pick an accent (with the Style Settings plugin), that default is a class, not a
value, so it is named here.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from linuxricer.core import color as C  # noqa: E402
from linuxricer.core import obsidian_themes as O  # noqa: E402

SRC = ROOT / "Obsidian-themes-official"
DEST = O.THEMES_DIR
LICENSES = ROOT / "tools/upstream-licenses"
GPL3 = Path("/usr/share/common-licenses/GPL-3")

# Catppuccin's own order for terminal colours, as names of its colours.
_CTP = ["red", "green", "yellow", "blue", "pink", "teal"]
_CTP_ANSI = {"dark": ["surface1", *_CTP, "subtext1", "surface2", *_CTP, "subtext0"],
             "light": ["subtext1", *_CTP, "surface2", "subtext0", *_CTP, "surface1"]}
_CTP_ROLES = {"bg": "base", "bg_alt": "mantle", "surface": "surface0", "border": "surface1", "fg": "text"}


def _ctp(accent: str, **more: Any) -> dict[str, Any]:
    return {**more, "css": f"body{{--ctp-accent:var(--ctp-{accent});}}", "prefix": "--ctp-", "ansi": _CTP_ANSI,
            "roles": {**_CTP_ROLES, "accent": accent, "cursor": "rosewater"}}


OFFICIAL: dict[str, dict[str, Any]] = {
    "AnuPpuccin": {
        "author": "Anubis", "home": "https://github.com/AnubisNekhet/AnuPpuccin", "license": "GPL-3.0",
        "text": GPL3, "version": "1.5.0", "commit": "667a3ec44c2f1129567d89caa03f4ac57e0c71a9",
        "sha256": "0f028621b7c6d4775a501dc31addb8309dedb8e5bcba7b8b4f3e0ab962f2f225",
        "flavor": "clean", "wallpaper": "gradient", "look": _ctp("rosewater", selection=0.25)},
    "Catppuccin": {
        "author": "Catppuccin", "home": "https://github.com/catppuccin/obsidian", "license": "MIT",
        "text": LICENSES / "MIT-catppuccin-obsidian.txt", "version": "0.4.44",
        "commit": "f3a013247d980e134e14c7e6989c24d7216fd6a1",
        "sha256": "7fe8bb234a0addb9bc970d254f4ec8784e39a422f30a7fa0daed70db6d1f6749",
        "flavor": "clean", "wallpaper": "gradient", "look": _ctp("lavender")},
    "Obsidian Nord": {
        "author": "Eric Davis (insanum)", "home": "https://github.com/insanum/obsidian_nord", "license": "MIT",
        "text": LICENSES / "MIT-obsidian-nord.txt", "version": "0.2.0",
        "commit": "f40209f976fab19ae7590018591fd5311e6af7f4",
        "sha256": "9ab10682964aa241bdb369861195d552093de2f68564ea8b140cb9bcbf99f17a",
        "flavor": "clean", "wallpaper": "gradient",
        # Nord's own order for terminal colours
        "look": {"prefix": "--", "roles_dark": {"border": "dark3", "muted": "light0"},
                 "ansi": {"dark": ["dark1", "red", "green", "yellow", "frost2", "purple", "frost1", "light1",
                                   "dark3", "red", "green", "yellow", "frost2", "purple", "frost0", "light2"]}}},
    "Primary": {
        "author": "Cecilia May", "home": "https://github.com/primary-theme/obsidian", "license": "GPL-3.0",
        "text": GPL3, "version": "2.10.0", "commit": "789c99e357d8c0049058ef358a906ea9b350fb09",
        "sha256": "1a9d1320a206aea17d7ce5607f4698e66f80415561761657767ed77018d8b37d",
        "flavor": "retro", "wallpaper": "hexagons", "look": {}},
    # Also the source of the theme every other palette gets, see wildstyle_obsidian_css()
    "Wildstyle": {
        "author": "HexRelic", "home": "https://github.com/HexRelic/obsidian-wildstyle", "license": "MIT",
        "text": LICENSES / "MIT-obsidian-wildstyle.txt", "version": "1.0.1",
        "commit": "5ded93e9928777c77c3fb52fb872a08d9cc9a0c5",
        "sha256": "94d5c707a2276c49d05b79c619b2a932c732bd5978e9085d940369f4cc3a3162",
        "flavor": "clean", "wallpaper": "gradient", "look": {}, "preset": False},  # Wildstyle Graffiti is its rice
}
_FONT = re.compile(r"@font-face\s*\{[^}]*\}\s*")


def dirname(name: str) -> str:
    return re.sub(r"[^\w.-]+", "-", name).strip("-")


def header(name: str, fonts_removed: bool) -> str:
    o = OFFICIAL[name]
    change = "unchanged except that the fonts embedded in it are left out" if fonts_removed else "unchanged"
    return (f"/* {name} {o['version']} by {o['author']}, {o['home']}, commit {o['commit'][:10]}.\n"
            f"   Licence: {o['license']}, see LICENSE. Shipped with LinuxRicer {change}. */\n")


def palettes(name: str, css: str) -> tuple[dict[str, dict], dict[str, Any]]:
    """The theme's palettes per mode, and what else a rice takes from it."""
    look = OFFICIAL[name]["look"]
    css = css + "\n" + look.get("css", "")
    vars_ = O.parse_vars(css)
    out: dict[str, dict] = {}
    for mode in O.modes(vars_):
        d = O.derive(css, name, mode)
        pal, env = d["palette"], O.scope(vars_, d["mode"])

        def colour(token: str) -> str:
            raw = f"var({look['prefix']}{token})"
            got = O.to_hex(f"rgb({raw})", env, pal["bg"]) or O.to_hex(raw, env, pal["bg"])
            if not got:
                raise SystemExit(f"{name}: no colour called {token}")
            return got
        for role, token in {**look.get("roles", {}), **look.get("roles_" + d["mode"], {})}.items():
            pal[role] = colour(token)
        if "selection" in look:  # the accent, that much of it
            pal["selection"] = C.mix(pal["bg"], pal["accent"], look["selection"])
        if d["mode"] in look.get("ansi", {}):
            pal["ansi"] = [colour(t) for t in look["ansi"][d["mode"]]]
        out[d["mode"]] = pal
    return out, O.derive(css, name)


def entry(name: str, css: str, removed: bool = False) -> dict[str, Any]:
    o = OFFICIAL[name]
    pals, first = palettes(name, css)
    for mode, pal in pals.items():
        pal["name"] = name if mode == first["mode"] else f"{name} ({mode.capitalize()})"
    return {"name": name, "dir": dirname(name), "author": o["author"], "home": o["home"], "license": o["license"],
            "version": o["version"], "commit": o["commit"], "mode": first["mode"], "palettes": pals,
            "radius": first["radius"], "fonts": first["fonts"], "flavor": o["flavor"], "wallpaper": o["wallpaper"],
            "preset": o.get("preset", True), "remote_removed": removed}


def install(name: str, src: Path, dest: Path = DEST) -> dict[str, Any]:
    folder = src / dirname(name)
    raw = (folder / "theme.css").read_bytes()
    if hashlib.sha256(raw).hexdigest() != OFFICIAL[name]["sha256"]:
        raise SystemExit(f"{folder}/theme.css is not the file of commit {OFFICIAL[name]['commit'][:10]}")
    css = raw.decode("utf-8")
    plain = _FONT.sub("", css)
    if re.search(r"@import\s+url|url\(\s*['\"]?https?:", plain, re.I):
        raise SystemExit(f"{name}: refers to something on the network")
    out = dest / dirname(name)
    out.mkdir(parents=True, exist_ok=True)
    (out / "theme.css").write_text(header(name, plain != css) + plain, encoding="utf-8")
    shutil.copy(folder / "manifest.json", out / "manifest.json")
    shutil.copy(OFFICIAL[name]["text"], out / "LICENSE")
    return entry(name, plain, False)


def main() -> int:
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else SRC
    path = DEST / "index.json"
    index = json.loads(path.read_text(encoding="utf-8"))
    fresh = {name: install(name, src) for name in OFFICIAL}
    index["themes"] = [fresh.pop(t["name"], t) for t in index["themes"]] + list(fresh.values())
    path.write_text(json.dumps(index, indent=1) + "\n", encoding="utf-8")
    for t in index["themes"]:
        if t["name"] in OFFICIAL:
            p = t["palettes"][t["mode"]]
            print(f"{t['name']:14} {t['mode']} r={t['radius']} {t['fonts']}\n   "
                  + " ".join(f"{k}={p[k]}" for k in ("bg", "bg_alt", "surface", "border", "fg", "muted", "accent",
                                                    "accent2", "cursor", "selection")) + "\n   " + " ".join(p["ansi"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
