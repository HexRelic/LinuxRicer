"""All the rices you can pick: LinuxRicer's own, the Obsidian ones and yours, kept by colour."""

from __future__ import annotations

import colorsys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..core import color as C
from ..core import state as S
from ..core import wallgen

# (id, name, from hue, to hue). Light rices are a group of their own: that is the first thing you see in them.
FAMILIES = (("red", "Red", 0, 12), ("orange", "Orange", 12, 30), ("gold", "Gold", 30, 65), ("green", "Green", 65, 170), ("cyan", "Cyan", 170, 200),
            ("blue", "Blue", 200, 250), ("purple", "Purple", 250, 310), ("pink", "Pink", 310, 342), ("red", "Red", 342, 361))
NAMES = {**{f[0]: f[1] for f in FAMILIES}, "grey": "Grey", "light": "Light"}
CHARACTER = {"clean": "Clean", "soft": "Soft", "hud": "HUD", "retro": "Retro", "graffiti": "Graffiti", "fumetti": "Fumetti", "cartoon": "Cartoon", "anime": "Anime",
             "shadow": "Shadow puppets", "fireworks": "Fireworks", "wildstyle": "Wildstyle", "christmas": "Christmas", "netrunner": "Netrunner", "flight": "Flight manual",
             "arcane": "Arcane", "solarpunk": "Solarpunk", "opera": "Opera", "blood": "Blood and wax", "lava": "Lava", "koi": "Koi", "halloween": "Halloween", "styx": "Greek vases",
             "cats": "Cats", "noir": "Film noir", "redacted": "Case file", "library": "Old library", "phosphor": "Machine room", "clinic": "Emergency room",
             "riot": "Sound system", "aquarium": "Aquarium", "balloons": "Cappadocia"}
STYLES = dict(wallgen.STYLES) | {"cyber_city": "Neon city"}


def _hsl(hex_: str) -> tuple[float, float, float]:
    h, l, s = colorsys.rgb_to_hls(*C.to_rgbf(hex_))
    return h * 360, s * 100, l * 100


def family(palette: dict[str, Any]) -> str:
    if palette.get("variant") == "light":
        return "light"
    h, s, _l = _hsl(palette["accent"])
    return "grey" if s < 14 else next(f[0] for f in FAMILIES if f[2] <= h < f[3])


@dataclass
class Entry:
    name: str
    data: dict[str, Any]
    path: Path | None = None  # a rice you saved
    family: str = field(init=False)

    def __post_init__(self) -> None:
        self.family = "yours" if self.path else family(self.data["palette"])

    @property
    def shade(self) -> str:
        """Its colour in the strip under the boxes."""
        p = self.data["palette"]
        return p["bg"] if family(p) == "light" else p["accent"]

    def words(self) -> str:
        """What a search looks through."""
        d = self.data
        return " ".join((self.name, wall_name(d), d["palette"].get("variant", ""), CHARACTER.get(d["style"]["flavor"], ""), d["fonts"]["ui"], d["fonts"]["mono"],
                         d.get("author", ""))).lower()


def wall_name(rice: dict[str, Any]) -> str:
    path, style = rice.get("wallpaper") or "", rice.get("wallpaper_style") or ""
    if style:
        return STYLES.get(style, style.replace("_", " ").capitalize())
    return Path(path).name if path else "No wallpaper"


class Library:
    def __init__(self) -> None:
        self.shipped = [Entry(d["name"], d) for d in S.shipped_rices()]
        self.yours: list[Entry] = []
        self.reload()

    def reload(self) -> None:
        self.yours = []
        for path, raw in S.list_profiles():
            rice = S.Rice()
            try:
                rice.load_dict(raw, trusted=True)
            except (ValueError, TypeError, AttributeError):
                continue
            self.yours.append(Entry(rice.name, {**rice.to_dict(), "saved": raw.get("saved", 0)}, path))

    def all(self) -> list[Entry]:
        return self.yours + [e for _id, _n, es in self.groups() if _id != "yours" for e in es]

    def groups(self, keep=lambda e: True) -> list[tuple[str, str, list[Entry]]]:
        """(id, name, rices) in the order of the counter: yours, then around the colour wheel."""
        out = [("yours", "Yours", [e for e in self.yours if keep(e)])]

        def order(e: Entry) -> float:
            h, _s, l = _hsl(e.data["palette"]["accent"])
            return (h + 60) % 360 + l / 1000
        for fid, name in NAMES.items():
            out.append((fid, name, sorted((e for e in self.shipped if e.family == fid and keep(e)), key=order)))
        return [g for g in out if g[2]]

    def find(self, name: str) -> Entry | None:
        return next((e for e in self.yours + self.shipped if e.name == name), None)


def about(rice: dict[str, Any]) -> str:
    """One line about a rice."""
    f, s = rice["fonts"], rice["style"]
    return f"{f['ui']} and {f['mono']}, corners {s['radius']} px, {wall_name(rice).lower()}, {CHARACTER.get(s['flavor'], '').lower()}."
