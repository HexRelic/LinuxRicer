"""The *rice*: palette + fonts + style + per-target options.

Rices are pure data (JSON). Importing a rice can never execute anything: the
loader only accepts known keys with validated types; free-form paths from
imported files are discarded.
"""

from __future__ import annotations

import copy
import json
import re
import time
from pathlib import Path
from typing import Any

from . import fsutil, lock, paths, store
from .palette import Palette
from .schemes import by_name

MAX_IMPORT_BYTES = 256 * 1024

DEFAULT_FONTS = {
    "ui": "Inter", "ui_size": 11,
    "doc": "Inter", "doc_size": 11,
    "mono": "JetBrains Mono", "mono_size": 11,
    "title": "Inter", "title_size": 11,
}

DEFAULT_STYLE = {
    "radius": 10,        # corner radius in px used by bars, launchers, windows
    "gap": 8,            # gaps between tiled windows / bar margins
    "border": 2,         # border width
    "opacity": 0.95,     # terminal / bar opacity
    "blur": True,
    "padding": 12,       # terminal / launcher inner padding
    "nerd_font": True,   # use Nerd Font glyphs in prompts/bars
    "shadows": True,
    "flavor": "clean",   # one of FLAVORS: picks the layouts of bars, launchers and prompts
    "dock_icons": 48,    # icon sizes shared by docks, panels/bars and launchers
    "panel_icons": 32,
    "launcher_icons": 32,
    "desktop_icons": 64,   # icons on the desktop (Xfce, GNOME Desktop Icons NG)
    "files_icons": "medium",  # file-manager icon view: small | medium | large | huge
    "sky": "none",       # over the desktop: one of SKIES (shown only if that target is ticked, see modules/sky.py)
}

VERSION = 2  # of rice files. In 1, icon sizes are written down without anyone choosing them
_SMALL_ONCE = {"panel_icons": 24, "launcher_icons": 28}

DEFAULT_DESKTOP = {
    "gtk_theme": "",
    "icon_theme": "",
    "cursor_theme": "",
    "cursor_size": 24,
    "shell_theme": "",
    "color_scheme": "auto",  # auto (follow palette) | prefer-dark | prefer-light | default
    "button_layout": "",     # empty = leave alone
    "antialias": "",
    "hinting": "",
    "text_scale": 1.0,
}

DRAWN = ("fumetti", "cartoon", "anime", "shadow", "fireworks", "wildstyle", "christmas", "netrunner", "flight", "arcane", "solarpunk", "opera", "blood", "lava", "koi", "halloween", "styx", "cats", "noir", "redacted", "library", "phosphor", "clinic", "riot", "aquarium", "balloons")  # characters with their own frames, icons and prompts (modules/drawn)
SKIES = ("none", "snow", "fireworks")
FLAVORS = ["clean", "hud", "soft", "retro", "graffiti", *DRAWN]


def _clamp(v: Any, lo: float, hi: float, default: float) -> float:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return default
    return max(lo, min(hi, f))


def _font_name(v: Any, default: str) -> str:
    if not isinstance(v, str):
        return default
    v = v.strip()[:80]
    return v if re.fullmatch(r"[\w .,'&+\-()]+", v) else default


UI_FALLBACKS = ["Inter", "Cantarell", "Ubuntu Sans", "Ubuntu", "Noto Sans", "Fira Sans", "DejaVu Sans"]
MONO_FALLBACKS = ["JetBrains Mono", "JetBrainsMono Nerd Font", "Fira Code", "Cascadia Code", "Ubuntu Sans Mono",
                  "Ubuntu Mono", "Hack", "Noto Sans Mono", "DejaVu Sans Mono"]


def pick_installed_fonts(fonts: dict[str, Any]) -> dict[str, Any]:
    """Replace defaults with fonts that are actually installed (first run)."""
    try:
        import gi
        gi.require_version("PangoCairo", "1.0")
        from gi.repository import PangoCairo
        have = {f.get_name().lower() for f in PangoCairo.FontMap.get_default().list_families()}
    except (ImportError, ValueError):
        return fonts
    out = dict(fonts)
    ui = next((f for f in UI_FALLBACKS if f.lower() in have), None)
    mono = next((f for f in MONO_FALLBACKS if f.lower() in have), None)
    if ui:
        out.update(ui=ui, doc=ui, title=ui)
    if mono:
        out["mono"] = mono
    return out


class Rice:
    def __init__(self) -> None:
        self.name = "My Rice"
        self.palette: Palette = by_name("Catppuccin Mocha") or Palette()
        self.fonts: dict[str, Any] = dict(DEFAULT_FONTS)
        self.style: dict[str, Any] = dict(DEFAULT_STYLE)
        self.desktop: dict[str, Any] = dict(DEFAULT_DESKTOP)
        self.modules: dict[str, dict[str, Any]] = {}
        self.wallpaper: str = ""  # absolute path on this machine
        self.wallpaper_style: str = ""  # generator id used for the current generated wallpaper
        self._listeners: list = []
        self._synced: dict[str, Any] | None = None  # what the rice file held when we last read or wrote it

    # ------------------------------------------------------------ events
    def connect(self, fn) -> None:
        self._listeners.append(fn)

    def emit(self, what: str) -> None:
        for fn in list(self._listeners):
            try:
                fn(what)
            except Exception:  # noqa: BLE001 - UI listeners must never break the model
                import traceback
                traceback.print_exc()

    # ----------------------------------------------------------- helpers
    def module_opts(self, mid: str) -> dict[str, Any]:
        return self.modules.setdefault(mid, {})

    def copy(self) -> "Rice":
        """For worker threads: the window may go on editing this one."""
        r = Rice()
        r.load_dict(self.to_dict(), trusted=True)
        return r

    def set_palette(self, p: Palette) -> None:
        self.palette = p
        self.emit("palette")

    # ------------------------------------------------------------ (de)ser
    def to_dict(self, portable: bool = False) -> dict[str, Any]:
        return {
            "format": "linuxricer-rice",
            "version": VERSION,
            "name": self.name,
            "palette": self.palette.to_dict(),
            "fonts": dict(self.fonts),
            "style": dict(self.style),
            "desktop": dict(self.desktop),
            "modules": copy.deepcopy(self.modules),
            "wallpaper": "" if portable else self.wallpaper,
            "wallpaper_style": self.wallpaper_style,
            "saved": time.time(),
        }

    def load_dict(self, data: dict[str, Any], trusted: bool = False) -> None:
        if not isinstance(data, dict) or data.get("format") != "linuxricer-rice":
            raise ValueError("This file is not a LinuxRicer rice.")
        self.name = str(data.get("name") or "Imported Rice")[:64]
        self.palette = Palette.from_dict(data.get("palette", {}))
        fonts = dict(DEFAULT_FONTS)
        for k, d in DEFAULT_FONTS.items():
            v = (data.get("fonts") or {}).get(k, d)
            fonts[k] = int(_clamp(v, 6, 48, d)) if k.endswith("_size") else _font_name(v, d)
        self.fonts = fonts
        style = dict(DEFAULT_STYLE)
        src = dict(data.get("style") or {})
        if data.get("version") == 1:
            src = {k: v for k, v in src.items() if v != _SMALL_ONCE.get(k, "")}
        style["radius"] = int(_clamp(src.get("radius"), 0, 32, DEFAULT_STYLE["radius"]))
        style["gap"] = int(_clamp(src.get("gap"), 0, 48, DEFAULT_STYLE["gap"]))
        style["border"] = int(_clamp(src.get("border"), 0, 8, DEFAULT_STYLE["border"]))
        style["padding"] = int(_clamp(src.get("padding"), 0, 48, DEFAULT_STYLE["padding"]))
        style["opacity"] = round(_clamp(src.get("opacity"), 0.3, 1.0, DEFAULT_STYLE["opacity"]), 2)
        for k, lo, hi in (("dock_icons", 16, 128), ("panel_icons", 12, 64), ("launcher_icons", 12, 96),
                          ("desktop_icons", 16, 256)):
            style[k] = int(_clamp(src.get(k), lo, hi, DEFAULT_STYLE[k]))
        if src.get("files_icons") in ("small", "medium", "large", "huge"):
            style["files_icons"] = src["files_icons"]
        for b in ("blur", "nerd_font", "shadows"):
            if isinstance(src.get(b), bool):
                style[b] = src[b]
        if src.get("flavor") in FLAVORS:
            style["flavor"] = src["flavor"]
        if src.get("sky") in SKIES:
            style["sky"] = src["sky"]
        self.style = style
        desk = dict(DEFAULT_DESKTOP)
        dsrc = data.get("desktop") or {}
        for k in ("gtk_theme", "icon_theme", "cursor_theme", "shell_theme"):
            v = dsrc.get(k, "")
            desk[k] = v[:120] if isinstance(v, str) and re.fullmatch(r"[\w .+\-@]*", v) else ""
        desk["cursor_size"] = int(_clamp(dsrc.get("cursor_size"), 12, 128, 24))
        if dsrc.get("color_scheme") in ("auto", "prefer-dark", "prefer-light", "default"):
            desk["color_scheme"] = dsrc["color_scheme"]
        bl = dsrc.get("button_layout", "")
        desk["button_layout"] = bl if isinstance(bl, str) and re.fullmatch(r"[a-z,:|]*", bl) else ""
        if dsrc.get("antialias") in ("", "none", "grayscale", "rgba"):
            desk["antialias"] = dsrc["antialias"]
        if dsrc.get("hinting") in ("", "none", "slight", "medium", "full"):
            desk["hinting"] = dsrc["hinting"]
        desk["text_scale"] = round(_clamp(dsrc.get("text_scale"), 0.5, 3.0, 1.0), 2)
        self.desktop = desk
        mods: dict[str, dict[str, Any]] = {}
        for mid, opts in (data.get("modules") or {}).items():
            if not isinstance(mid, str) or not re.fullmatch(r"[a-z0-9_]{1,40}", mid) or not isinstance(opts, dict):
                continue
            clean: dict[str, Any] = {}
            for k, v in list(opts.items())[:64]:  # option keys start with a letter: "_on" was the tick of older rices
                if not isinstance(k, str) or not re.fullmatch(r"[a-z][a-z0-9_]{0,39}", k):
                    continue
                if isinstance(v, (bool, int, float)) or (isinstance(v, str) and len(v) <= 200):
                    if isinstance(v, str) and ("/" in v or "\n" in v) and not trusted:
                        continue  # no paths or multi-line text from untrusted files
                    clean[k] = v
            mods[mid] = clean
        self.modules = mods
        wp = data.get("wallpaper", "")
        self.wallpaper = wp if trusted and isinstance(wp, str) and wp.startswith("/") and Path(wp).is_file() else ""
        ws = data.get("wallpaper_style", "")
        self.wallpaper_style = ws if isinstance(ws, str) and re.fullmatch(r"[a-z0-9_]{0,40}", ws) else ""

    # ------------------------------------------------------------ persist
    def save(self) -> None:
        paths.ensure_app_dirs()
        with lock.exclusive("saving the rice", wait=5, name="rice.lock"):
            self._merge()
            data = self.to_dict()
            store.save(paths.RICE_FILE, data)
            self._synced = data

    def load(self) -> bool:
        data = _rice_file()
        if data is None:
            return False
        self.load_dict(data, trusted=True)
        self._synced = self.to_dict()
        self._synced["saved"] = data.get("saved")
        return True

    def sync(self) -> bool:
        """Take over what another LinuxRicer process (the light/dark timer)
        wrote to the rice file. True when something changed here."""
        with lock.exclusive("reading the rice", wait=5, name="rice.lock"):
            return self._merge()

    def _merge(self) -> bool:
        """Three-way merge, part by part: a part the other side changed and
        we didn't is theirs; anything we changed stays ours."""
        base = self._synced
        data = _rice_file() if base is not None else None
        if data is None or data.get("saved") == base.get("saved"):  # type: ignore[union-attr]
            return False
        other = Rice()
        other.load_dict(data, trusted=True)
        mine, theirs = self.to_dict(), other.to_dict()
        take = [k for k in ("name", "palette", "fonts", "style", "desktop", "modules", "wallpaper", "wallpaper_style")
                if theirs[k] != base[k] and mine[k] == base[k]]  # type: ignore[index]
        for k in take:
            setattr(self, k, getattr(other, k))
        self._synced = {**theirs, "saved": data.get("saved")}
        return bool(take)


def _rice_file() -> dict[str, Any] | None:
    def valid(d: dict) -> bool:
        Rice().load_dict(d, trusted=True)  # raises when it is not a rice
        return True
    return store.load(paths.RICE_FILE, valid, "Your rice")


# ---------------------------------------------------------------- profiles
def profile_path(name: str) -> Path:
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", name).strip("-")[:48] or "rice"
    return paths.PROFILES_DIR / f"{slug}.json"


def save_profile(rice: Rice, name: str) -> Path:
    paths.ensure_app_dirs()
    d = rice.to_dict()
    d["name"] = name
    p = profile_path(name)
    fsutil.atomic_write(p, json.dumps(d, indent=2), mode=0o600)
    return p


def list_profiles() -> list[tuple[Path, dict[str, Any]]]:
    out = []
    if not paths.PROFILES_DIR.is_dir():
        return out
    for p in sorted(paths.PROFILES_DIR.glob("*.json")):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(d, dict) and d.get("format") == "linuxricer-rice":
                out.append((p, d))
        except (OSError, ValueError):
            continue
    return out


def read_import(path: Path) -> dict[str, Any]:
    if path.stat().st_size > MAX_IMPORT_BYTES:
        raise ValueError("File is too large to be a rice.")
    data = json.loads(path.read_text(encoding="utf-8"))
    probe = Rice()
    probe.load_dict(data, trusted=False)  # validation pass; raises on bad data
    return probe.to_dict(portable=True)


def export_rice(rice: Rice, dest: Path) -> None:
    fsutil.atomic_write(dest, json.dumps(rice.to_dict(portable=True), indent=2))


# ------------------------------------------------------------- built-ins
def _preset(name, scheme, fonts=None, style=None, modules=None, wall="", desk=None):
    p = by_name(scheme)
    assert p is not None, scheme
    return {
        "format": "linuxricer-rice", "version": VERSION, "name": name, "palette": p.to_dict(),
        "fonts": {**DEFAULT_FONTS, **(fonts or {})}, "style": {**DEFAULT_STYLE, **(style or {})},
        "desktop": {**DEFAULT_DESKTOP, **(desk or {})}, "modules": modules or {}, "wallpaper": "",
        "wallpaper_style": wall,
    }


# What a drawn look wears, by day and by night: its fonts (documents are set in the one of the menus), its measures, its wallpaper.
_WEAR: dict[str, tuple[dict[str, Any], dict[str, Any], str]] = {
    "fumetti": ({"ui": "Balsamiq Sans", "mono": "ComicShannsMono Nerd Font Mono", "title": "Londrina Solid"},
                {"radius": 14, "gap": 12, "border": 3, "opacity": 1.0, "blur": False, "shadows": False, "padding": 14}, "fumetti"),
    "cartoon": ({"ui": "Fredoka", "mono": "FantasqueSansM Nerd Font Mono", "title": "Chango", "ui_size": 12, "mono_size": 12},
                {"radius": 22, "gap": 14, "border": 4, "opacity": 1.0, "blur": False, "padding": 16}, "cartoon"),
    "anime": ({"ui": "Zen Maru Gothic", "mono": "M PLUS 1 Code", "title": "Reggae One"},
              {"radius": 14, "gap": 10, "border": 2, "opacity": 0.96, "padding": 14}, "tasogare"),
    "shadow": ({"ui": "Alegreya Sans", "mono": "Victor Mono", "title": "Macondo", "ui_size": 12},
               {"radius": 12, "gap": 14, "border": 2, "opacity": 1.0, "blur": False, "padding": 16}, "shadow_theatre"),
    "fireworks": ({"ui": "Jost", "mono": "Sometype Mono", "title": "Limelight", "ui_size": 12},
                  {"radius": 2, "gap": 10, "border": 1, "opacity": 0.97, "padding": 14, "sky": "fireworks"}, "fireworks"),
    "wildstyle": ({"ui": "Poppins", "mono": "JetBrains Mono", "title": "Sedgwick Ave Display"},
                  {"radius": 12, "gap": 9, "border": 2, "opacity": 1.0, "blur": False, "padding": 12}, "yard"),
    "christmas": ({"ui": "Nunito", "mono": "Fira Code", "title": "Mountains of Christmas"},
                  {"radius": 14, "gap": 12, "border": 2, "opacity": 1.0, "blur": False, "padding": 14, "sky": "snow"}, "village"),
    "netrunner": ({"ui": "Chakra Petch", "mono": "Share Tech Mono", "title": "Tektur", "mono_size": 12},
                  {"radius": 2, "gap": 6, "border": 1, "opacity": 0.94, "padding": 10}, "net"),
    "flight": ({"ui": "B612", "mono": "IBM Plex Mono", "title": "Michroma", "ui_size": 10, "mono_size": 10},
               {"radius": 10, "gap": 8, "border": 1, "opacity": 1.0, "blur": False, "padding": 12}, "landing"),
    "arcane": ({"ui": "Cabin", "mono": "Cascadia Mono", "title": "Federo"},
               {"radius": 3, "gap": 10, "border": 2, "opacity": 0.96, "padding": 14}, "cities"),
    "solarpunk": ({"ui": "Quicksand", "mono": "Iosevka Charon Mono", "title": "Elsie Swash Caps", "mono_size": 12},
                  {"radius": 14, "gap": 12, "border": 2, "opacity": 1.0, "blur": False, "padding": 14}, "canopy"),
    "opera": ({"ui": "Quattrocento Sans", "mono": "Xanh Mono", "title": "Gloock", "ui_size": 12, "mono_size": 12},
              {"radius": 16, "gap": 12, "border": 1, "opacity": 0.97, "padding": 14}, "lagoon"),
    "blood": ({"ui": "Vollkorn", "mono": "Cascadia Code", "title": "Grenze Gotisch"},
              {"radius": 8, "gap": 10, "border": 2, "opacity": 0.97, "padding": 14}, "castle"),
    "lava": ({"ui": "Barlow Semi Condensed", "mono": "Cascadia Code", "title": "Rowdies", "ui_size": 12},
             {"radius": 4, "gap": 8, "border": 2, "opacity": 0.97, "padding": 12}, "caldera"),
    "koi": ({"ui": "Nunito Sans", "mono": "Cascadia Code", "title": "Kaisei Decol"},
            {"radius": 16, "gap": 12, "border": 2, "opacity": 0.96, "padding": 14}, "pond"),
    "halloween": ({"ui": "Nunito", "mono": "Fira Code", "title": "Creepster"},
                  {"radius": 12, "gap": 11, "border": 2, "opacity": 1.0, "blur": False, "padding": 14}, "manor"),
    "styx": ({"ui": "Source Sans 3", "mono": "Cascadia Mono", "title": "Caesar Dressing"},
             {"radius": 4, "gap": 10, "border": 2, "opacity": 0.98, "padding": 12}, "ferry"),
    "cats": ({"ui": "Nunito", "mono": "FantasqueSansM Nerd Font Mono", "title": "Cherry Bomb One", "mono_size": 12},
             {"radius": 18, "gap": 12, "border": 2, "opacity": 1.0, "blur": False, "padding": 14}, "sill"),
    "noir": ({"ui": "Barlow Semi Condensed", "mono": "Courier Prime", "title": "League Gothic", "ui_size": 12, "mono_size": 12},
             {"radius": 3, "gap": 10, "border": 1, "opacity": 0.96, "padding": 14}, "alley"),
    "redacted": ({"ui": "Courier Prime", "mono": "Courier Prime", "title": "Special Elite", "mono_size": 12},
                 {"radius": 3, "gap": 8, "border": 2, "opacity": 1.0, "blur": False, "padding": 12}, "vault"),
    "library": ({"ui": "EB Garamond", "mono": "Courier Prime", "title": "IM FELL English SC", "ui_size": 13, "mono_size": 12},
                {"radius": 6, "gap": 10, "border": 2, "opacity": 1.0, "blur": False, "padding": 14}, "reading"),
    "phosphor": ({"ui": "IBM Plex Mono", "mono": "IBM Plex Mono", "title": "VT323", "ui_size": 10, "title_size": 14},
                 {"radius": 8, "gap": 6, "border": 1, "opacity": 0.95, "padding": 12}, "terminals"),
    "clinic": ({"ui": "Overpass", "mono": "Sometype Mono", "title": "Fugaz One"},
               {"radius": 12, "gap": 9, "border": 1, "opacity": 0.98, "padding": 12}, "ward"),
    "riot": ({"ui": "Poppins", "mono": "JetBrains Mono", "title": "Protest Riot"},
             {"radius": 10, "gap": 9, "border": 2, "opacity": 1.0, "blur": False, "padding": 12}, "party"),
    "aquarium": ({"ui": "Nunito Sans", "mono": "Cascadia Code", "title": "Lilita One"},
                 {"radius": 18, "gap": 11, "border": 2, "opacity": 0.98, "padding": 14}, "tunnel"),
    "balloons": ({"ui": "Cabin", "mono": "JetBrains Mono", "title": "Rakkas"},
                 {"radius": 12, "gap": 11, "border": 2, "opacity": 0.98, "padding": 14}, "valley"),
}


def _worn(look: str) -> tuple[dict[str, Any], dict[str, Any], str]:
    fonts, style, wall = _WEAR[look]
    return {**fonts, "doc": fonts["ui"]}, {**style, "flavor": look}, wall


def _drawn(name: str, scheme: str, look: str, modules: dict[str, Any] | None = None) -> dict[str, Any]:
    fonts, style, wall = _worn(look)
    return _preset(name, scheme, fonts=fonts, style=style, modules=modules, wall=wall)


_LOGBOOK = {"obsidian": {"theme": "collection:Starfield"}}
BUILTIN_RICES: list[dict[str, Any]] = [
    _drawn("CyberNetrunner", "CyberNetrunner", "netrunner"),
    _drawn("CyberNetrunner Day", "CyberNetrunner Day", "netrunner"),
    _drawn("Wildstyle Graffiti", "Wildstyle Night Yard", "wildstyle"),
    _drawn("Wildstyle Chrome Wall", "Wildstyle Chrome Wall", "wildstyle"),
    _drawn("Starfield Void", "Starfield Void", "flight", _LOGBOOK),
    _drawn("Starfield Bone", "Starfield Bone", "flight", _LOGBOOK),
    _drawn("Fumetti", "Fumetti", "fumetti"),
    _drawn("Fumetti Night", "Fumetti Night", "fumetti"),
    _drawn("Saturday Morning", "Saturday Morning", "cartoon"),
    _drawn("Saturday Night", "Saturday Night", "cartoon"),
    _drawn("Tasogare", "Tasogare", "anime"),
    _drawn("Tasogare Dawn", "Tasogare Dawn", "anime"),
    _drawn("Shadow Theatre", "Shadow Theatre", "shadow"),
    _drawn("Shadow Matinee", "Shadow Matinee", "shadow"),
    _drawn("New Year", "New Year", "fireworks"),
    _drawn("New Year's Day", "New Year's Day", "fireworks"),
    _preset("Mocha Pastel", "Catppuccin Mocha", style={"radius": 14, "gap": 10, "flavor": "soft"},
            modules={"rofi": {"layout": "spotlight"}, "starship": {"preset": "pills"}},
            wall="soft_blobs"),
    _preset("Tokyo Neon", "Tokyo Night", style={"radius": 10, "gap": 8, "flavor": "clean"},
            modules={"rofi": {"layout": "spotlight"}, "starship": {"preset": "powerline"}}, wall="waves"),
    _preset("Nordic Calm", "Nord", fonts={"ui": "Inter", "mono": "Fira Code"},
            style={"radius": 8, "gap": 10, "opacity": 0.97, "flavor": "clean"},
            modules={"starship": {"preset": "minimal"}}, wall="mountains"),
    _preset("Gruvbox Retro", "Gruvbox Dark", fonts={"mono": "Iosevka", "ui": "Cantarell"},
            style={"radius": 2, "gap": 4, "border": 2, "opacity": 1.0, "blur": False, "flavor": "retro"},
            modules={"tmux": {"shape": "square"}, "rofi": {"layout": "list"}, "starship": {"preset": "minimal"}},
            wall="stripes"),
    _preset("Rosé Dawn", "Rosé Pine Dawn", style={"radius": 16, "gap": 12, "flavor": "soft"},
            modules={"rofi": {"layout": "spotlight"}, "starship": {"preset": "pills"}}, wall="gradient"),
    _preset("Dracula Night", "Dracula", style={"radius": 12, "flavor": "clean"},
            modules={"starship": {"preset": "powerline"}}, wall="bokeh"),
    _preset("Everforest Grove", "Everforest", style={"radius": 10, "flavor": "soft"}, wall="mountains"),
    _preset("Graphite Mono", "Graphite", fonts={"mono": "JetBrains Mono"},
            style={"radius": 6, "gap": 6, "opacity": 1.0, "blur": False, "flavor": "clean"},
            modules={"starship": {"preset": "minimal"}}, wall="blocks"),
]


# Flavour → shared style values for rices generated from Obsidian themes.
_FLAVOR_STYLE = {
    "clean": {"gap": 8, "border": 2, "opacity": 0.96, "padding": 12},
    "hud": {"gap": 6, "border": 1, "opacity": 0.94, "padding": 9},
    "soft": {"gap": 10, "border": 2, "opacity": 0.95, "padding": 14},
    "retro": {"gap": 4, "border": 2, "opacity": 1.0, "blur": False, "padding": 10},
    "graffiti": {"gap": 9, "border": 2, "opacity": 1.0, "blur": False, "padding": 12},
}
_FLAVOR_MODULES = {
    "hud": {"rofi": {"layout": "hud"}, "starship": {"preset": "hud"}},
    "soft": {"rofi": {"layout": "spotlight"}, "starship": {"preset": "pills"}},
    "retro": {"rofi": {"layout": "list"}, "starship": {"preset": "minimal"}},
}


# Obsidian themes that became a drawn rice: the look, and what the rice is called by day
_REDRAWN = {"Christmas Night": ("christmas", "Christmas Morning"), "Arcane Rift": ("arcane", "Arcane Rift Day"), "Arcane Circuit": ("arcane", "Arcane Circuit Day"),
            "Solarpunk Canopy": ("solarpunk", "Solarpunk Canopy Day"), "Fontaine": ("opera", "Fontaine Day"), "Sanguis": ("blood", "Sanguis Day"), "Volcanic": ("lava", "Volcanic Day"),
            "Neon Koi Pond": ("koi", "Neon Koi Pond Day"), "Halloween": ("halloween", "Halloween Day"), "Erebus": ("styx", "Erebus Day"), "Orange Cats": ("cats", "Orange Cats Day"),
            "Rain Noir": ("noir", "Rain Noir Day"), "Redacted": ("redacted", "Redacted Day"), "Ex Libris": ("library", "Ex Libris Day"), "Phosphor-Grid": ("phosphor", "Phosphor-Grid Day"),
            "ER Shift": ("clinic", "ER Shift Day"), "Neon Riot": ("riot", "Neon Riot Day"), "Sea Aquarium": ("aquarium", "Sea Aquarium Day"),
            "Cappadocia Dawn": ("balloons", "Cappadocia Morning")}
# What a rice keeps from before it was drawn: the prompt and the tmux bar of Neon Riot are its old ones
_KEPT: dict[str, dict[str, dict[str, Any]]] = {
    "Neon Riot": {"zsh": {"prompt": "twoline", "official": True}, "ohmyzsh": {"style": "graffiti", "official": True}, "starship": {"preset": "graffiti", "official": True},
                  "ohmyposh": {"style": "powerline"}, "bash": {"style": "graffiti"}, "tmux": {"layout": "graffiti", "official": True}, "kitty": {"tabs": "slant"}}}


def obsidian_rices() -> list[dict[str, Any]]:
    """One rice per bundled Obsidian theme: its colours across the whole desktop,
    its own corner radius, and the original theme installed in Obsidian. The drawn ones have a second one for the day."""
    from .obsidian_themes import index
    out = []
    for e in sorted(index().values(), key=lambda e: e["name"].lower()):
        if not e.get("preset") or e.get("mode") not in e.get("palettes", {}):
            continue
        look, by_day = _REDRAWN.get(e["name"], ("", ""))
        fonts, wall = dict(DEFAULT_FONTS), e.get("wallpaper", "gradient")
        if look:
            worn, style, wall = _worn(look)
            fonts.update(worn)
            mods = copy.deepcopy(_KEPT.get(e["name"], {}))
        else:
            flavor = e.get("flavor", "clean") if e.get("flavor") in _FLAVOR_STYLE else "clean"
            style = {**_FLAVOR_STYLE[flavor], "radius": int(e.get("radius", 8)), "flavor": flavor}
            mods = {k: dict(v) for k, v in _FLAVOR_MODULES.get(flavor, {}).items()}
            for k, v in (e.get("fonts") or {}).items():
                if k in ("ui", "doc", "mono", "title"):
                    fonts[k] = _font_name(v, fonts[k])
        mods["obsidian"] = {"theme": f"collection:{e['name']}"}
        for name, mode in ((e["name"], e["mode"]), (by_day, "light"))[:2 if look else 1]:
            out.append({
                "format": "linuxricer-rice", "version": VERSION, "name": name, "palette": dict(e["palettes"][mode]),
                "fonts": dict(fonts), "style": {**DEFAULT_STYLE, **style}, "desktop": dict(DEFAULT_DESKTOP), "modules": copy.deepcopy(mods), "wallpaper": "",
                "wallpaper_style": wall, "collection": "obsidian", "author": e.get("author", ""),
            })
    return out


def shipped_rices() -> list[dict[str, Any]]:
    return BUILTIN_RICES + obsidian_rices()
