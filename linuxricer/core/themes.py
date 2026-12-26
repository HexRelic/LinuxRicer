"""Discover installed GTK / icon / cursor / shell / xfwm themes."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .paths import DATA, HOME


@dataclass
class ThemeInfo:
    name: str
    path: Path
    user: bool
    kinds: set[str]  # gtk3 gtk4 gtk2 xfwm4 gnome-shell cinnamon icons cursors
    dark: bool = False


def _theme_dirs() -> list[tuple[Path, bool]]:
    return [(DATA / "themes", True), (HOME / ".themes", True), (Path("/usr/local/share/themes"), False),
            (Path("/usr/share/themes"), False)]


def _icon_dirs() -> list[tuple[Path, bool]]:
    return [(DATA / "icons", True), (HOME / ".icons", True), (Path("/usr/local/share/icons"), False),
            (Path("/usr/share/icons"), False)]


def ours(name: str) -> bool:
    """A theme LinuxRicer made. Those follow the rice; they are not something you had before."""
    return name == "LinuxRicer" or name.startswith("LinuxRicer-")


def scan_themes() -> list[ThemeInfo]:
    found: dict[str, ThemeInfo] = {}
    for base, user in _theme_dirs():
        if not base.is_dir():
            continue
        try:
            entries = sorted(base.iterdir())
        except OSError:
            continue
        for d in entries:
            if not d.is_dir() or d.name in found:
                continue
            kinds = set()
            for sub, k in (("gtk-3.0", "gtk3"), ("gtk-4.0", "gtk4"), ("gtk-2.0", "gtk2"), ("xfwm4", "xfwm4"),
                           ("gnome-shell", "gnome-shell"), ("cinnamon", "cinnamon"), ("metacity-1", "metacity")):
                if (d / sub).is_dir():
                    kinds.add(k)
            if kinds:
                found[d.name] = ThemeInfo(d.name, d, user, kinds, "dark" in d.name.lower())
    return sorted(found.values(), key=lambda t: t.name.lower())


def scan_icons() -> tuple[list[ThemeInfo], list[ThemeInfo]]:
    icons: dict[str, ThemeInfo] = {}
    cursors: dict[str, ThemeInfo] = {}
    for base, user in _icon_dirs():
        if not base.is_dir():
            continue
        try:
            entries = sorted(base.iterdir())
        except OSError:
            continue
        for d in entries:
            if not d.is_dir():
                continue
            if (d / "cursors").is_dir() and d.name not in cursors:
                cursors[d.name] = ThemeInfo(d.name, d, user, {"cursors"})
            idx = d / "index.theme"
            if d.name in icons or d.name in ("default", "hicolor", "locolor") or not idx.is_file():
                continue
            try:
                txt = idx.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if "Directories=" in txt and "[Icon Theme]" in txt:
                icons[d.name] = ThemeInfo(d.name, d, user, {"icons"}, "dark" in d.name.lower())
    return (sorted(icons.values(), key=lambda t: t.name.lower()),
            sorted(cursors.values(), key=lambda t: t.name.lower()))
