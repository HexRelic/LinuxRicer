"""Module registry and categories."""

from __future__ import annotations

from dataclasses import dataclass

from . import ai, apps, cli, desktops, editors, gnome, gtk, login, notes, shells, sky, system, terminals, wayland, x11, xfce
from .base import Module


@dataclass(frozen=True)
class Category:
    id: str
    title: str
    icon: str
    subtitle: str


CATEGORIES = [
    Category("desktop", "Desktop", "lr-desktop-symbolic", "Window managers, GTK, shells and login screens"),
    Category("bars", "Bars & Launchers", "lr-bar-symbolic", "Panels, docks, launchers, widgets and notifications"),
    Category("terminals", "Terminals", "lr-terminal-symbolic", "Colours, fonts and opacity for every terminal"),
    Category("shell", "Shell & Prompt", "lr-prompt-symbolic", "Zsh, Bash, Fish and prompt engines"),
    Category("cli", "Terminal Apps", "lr-split-symbolic", "tmux, fetch tools, monitors and file managers"),
    Category("editors", "Editors & Notes", "lr-code-symbolic", "Vim, Neovim, VS Code, Obsidian and more"),
    Category("ai", "AI Assistants", "lr-sparkle-symbolic", "Claude, ChatGPT, OpenCode and Hermes, in the terminal and on the desktop"),
    Category("apps", "Browsers & Apps", "lr-browser-symbolic", "Firefox, Chromium, Discord, Spotify, Qt"),
]

_ALL: list[Module] = [cls() for mod in (gtk, system, sky, login, gnome, xfce, wayland, x11, desktops, terminals, shells, cli, editors, notes, ai, apps)
                      for cls in mod.MODULES]
BY_ID: dict[str, Module] = {m.id: m for m in _ALL}
assert len(BY_ID) == len(_ALL), "duplicate module ids"


def all_modules() -> list[Module]:
    return list(_ALL)


def get(mid: str) -> Module | None:
    return BY_ID.get(mid)
