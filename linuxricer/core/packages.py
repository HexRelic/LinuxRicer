"""Package-manager helpers.

LinuxRicer only ever installs from the distribution's official repositories
or Flathub through the native tools, never from curl|sh installers, AUR
helpers or random downloads. By default it only *shows* the command;
running it (via pkexec) requires an opt-in in Settings plus a confirmation.
"""

from __future__ import annotations

import re
from functools import lru_cache

from . import runner
from .env import Environment

PKG_RE = re.compile(r"^[a-z0-9][a-z0-9+._-]{0,100}$")
FLATPAK_RE = re.compile(r"^[A-Za-z0-9_-]+(\.[A-Za-z0-9_-]+){2,}$")


@lru_cache(maxsize=None)
def store(manager: str | None) -> frozenset[str]:
    """Every package your system's store has, by the list that is on this computer. Empty: there is no such list yet, or it can't
    be asked quickly. Each release of a distribution has its own: Hyprland is in Ubuntu and not in Debian 13."""
    ask = {"apt-get": ["apt-cache", "pkgnames"], "pacman": ["pacman", "-Slq"]}.get(manager or "")
    names = runner.run(ask, timeout=8, quiet=True).out.split() if ask and runner.which(ask[0]) else []
    return frozenset(names) if len(names) > 5000 else frozenset()  # fewer: only what is installed


def install_argv(env: Environment, pkgs: list[str]) -> list[str] | None:
    pkgs = [p for p in pkgs if PKG_RE.match(p)]
    if not pkgs or (there := store(env.pkg_manager)) and not there.issuperset(pkgs):
        return None
    pm = env.pkg_manager
    if pm == "apt-get":
        return ["apt-get", "install", "-y", "--no-install-recommends", *pkgs]
    if pm == "pacman":
        return ["pacman", "-S", "--needed", "--noconfirm", *pkgs]
    if pm == "dnf":
        return ["dnf", "install", "-y", *pkgs]
    if pm == "zypper":
        return ["zypper", "--non-interactive", "install", *pkgs]
    return None


def display_command(env: Environment, pkgs: list[str]) -> str | None:
    argv = install_argv(env, pkgs)
    if argv is None:
        return None
    if env.pkg_manager == "apt-get":
        return "sudo apt install " + " ".join(pkgs)
    if env.pkg_manager == "pacman":
        return "sudo pacman -S --needed " + " ".join(pkgs)
    return "sudo " + " ".join(argv)


def flatpak_argv(app_id: str, scope: str = "user") -> list[str] | None:
    if not FLATPAK_RE.match(app_id):
        return None
    return ["flatpak", "install", f"--{scope}", "-y", "flathub", app_id]


def flatpak_display(app_id: str, scope: str = "user") -> str:
    return f"flatpak install --{scope} flathub {app_id}"


def run_install(env: Environment, pkgs: list[str]) -> runner.Result:
    argv = install_argv(env, pkgs)
    if argv is None:
        return runner.Result(False, 1, "", "Your system's store doesn't have it.")
    return runner.run(["pkexec", *argv], timeout=1800)


def run_flatpak(app_id: str, scope: str = "user") -> runner.Result:
    argv = flatpak_argv(app_id, scope)
    if argv is None:
        return runner.Result(False, 1, "", "Invalid Flatpak application id.")
    return runner.run(argv, timeout=1800)


# ----------------------------------------------------- curated recommendations
# family -> package names. Only packages that exist in official repositories.
RECOMMENDED_FONTS = [
    {"name": "JetBrains Mono", "family": "JetBrains Mono", "kind": "Monospace",
     "pkgs": {"debian": ["fonts-jetbrains-mono"], "arch": ["ttf-jetbrains-mono"], "fedora": ["jetbrains-mono-fonts"]}},
    {"name": "JetBrains Mono Nerd Font", "family": "JetBrainsMono Nerd Font", "kind": "Monospace + icons",
     "pkgs": {"arch": ["ttf-jetbrains-mono-nerd"]}},
    {"name": "Fira Code", "family": "Fira Code", "kind": "Monospace",
     "pkgs": {"debian": ["fonts-firacode"], "arch": ["ttf-fira-code"], "fedora": ["fira-code-fonts"]}},
    {"name": "Cascadia Code", "family": "Cascadia Code", "kind": "Monospace",
     "pkgs": {"debian": ["fonts-cascadia-code"], "arch": ["ttf-cascadia-code"], "fedora": ["cascadia-code-fonts"]}},
    {"name": "Iosevka (Charon Mono)", "family": "Iosevka Charon Mono", "kind": "Monospace", "pkgs": {}},
    {"name": "Hack", "family": "Hack", "kind": "Monospace",
     "pkgs": {"debian": ["fonts-hack"], "arch": ["ttf-hack"], "fedora": ["source-foundry-hack-fonts"]}},
    {"name": "Symbols Nerd Font", "family": "Symbols Nerd Font", "kind": "Icon glyphs",
     "pkgs": {"arch": ["ttf-nerd-fonts-symbols"], "debian": ["fonts-symbols-nerd-font"]}},
    {"name": "Inter", "family": "Inter", "kind": "Interface",
     "pkgs": {"debian": ["fonts-inter"], "arch": ["inter-font"], "fedora": ["rsms-inter-fonts"]}},
    {"name": "Noto Sans", "family": "Noto Sans", "kind": "Interface",
     "pkgs": {"debian": ["fonts-noto-core"], "arch": ["noto-fonts"], "fedora": ["google-noto-sans-fonts"]}},
    {"name": "Cantarell", "family": "Cantarell", "kind": "Interface",
     "pkgs": {"debian": ["fonts-cantarell"], "arch": ["cantarell-fonts"], "fedora": ["abattis-cantarell-fonts"]}},
    {"name": "Ubuntu", "family": "Ubuntu", "kind": "Interface",
     "pkgs": {"debian": ["fonts-ubuntu"], "arch": ["ttf-ubuntu-font-family"]}},
    {"name": "Noto Color Emoji", "family": "Noto Color Emoji", "kind": "Emoji",
     "pkgs": {"debian": ["fonts-noto-color-emoji"], "arch": ["noto-fonts-emoji"], "fedora": ["google-noto-emoji-color-fonts"]}},
]

RECOMMENDED_THEMES = [
    {"name": "Papirus", "kind": "icons", "id": "Papirus-Dark",
     "pkgs": {"debian": ["papirus-icon-theme"], "arch": ["papirus-icon-theme"], "fedora": ["papirus-icon-theme"]}},
    {"name": "Arc", "kind": "gtk", "id": "Arc-Dark",
     "pkgs": {"debian": ["arc-theme"], "arch": ["arc-gtk-theme"], "fedora": ["arc-theme"]}},
    {"name": "Materia", "kind": "gtk", "id": "Materia-dark",
     "pkgs": {"debian": ["materia-gtk-theme"], "arch": ["materia-gtk-theme"], "fedora": ["materia-gtk-theme"]}},
    {"name": "Breeze cursors", "kind": "cursor", "id": "breeze_cursors",
     "pkgs": {"debian": ["breeze-cursor-theme"], "arch": ["breeze"], "fedora": ["breeze-cursor-theme"]}},
    {"name": "Adwaita", "kind": "icons", "id": "Adwaita",
     "pkgs": {"debian": ["adwaita-icon-theme"], "arch": ["adwaita-icon-theme"], "fedora": ["adwaita-icon-theme"]}},
    {"name": "Numix Circle", "kind": "icons", "id": "Numix-Circle",
     "pkgs": {"debian": ["numix-icon-theme-circle"]}},
    {"name": "elementary icons", "kind": "icons", "id": "elementary",
     "pkgs": {"debian": ["elementary-icon-theme"], "arch": ["elementary-icon-theme"]}},
    {"name": "Greybird", "kind": "gtk", "id": "Greybird-dark",
     "pkgs": {"debian": ["greybird-gtk-theme"], "fedora": ["greybird-dark-theme"]}},
]
