"""XDG-aware paths. Everything LinuxRicer writes lives under the user's home."""

from __future__ import annotations

import os
from pathlib import Path

HOME = Path.home()


def _xdg(var: str, default: str) -> Path:
    value = os.environ.get(var, "")
    p = Path(value) if value and os.path.isabs(value) else HOME / default
    return p


CONFIG = _xdg("XDG_CONFIG_HOME", ".config")
DATA = _xdg("XDG_DATA_HOME", ".local/share")
STATE = _xdg("XDG_STATE_HOME", ".local/state")
CACHE = _xdg("XDG_CACHE_HOME", ".cache")

APP_CONFIG = CONFIG / "linuxricer"
APP_DATA = DATA / "linuxricer"
APP_STATE = STATE / "linuxricer"
APP_CACHE = CACHE / "linuxricer"

SETTINGS_FILE = APP_CONFIG / "settings.json"
RICE_FILE = APP_CONFIG / "rice.json"
PROFILES_DIR = APP_DATA / "rices"
WALLPAPER_DIR = APP_DATA / "wallpapers"
EXPORT_DIR = APP_DATA / "exports"
APP_THEMES_DIR = APP_CONFIG / "app-themes"
BACKUP_DIR = APP_STATE / "backups"
LOG_FILE = APP_STATE / "linuxricer.log"

PKG_ROOT = Path(__file__).resolve().parent.parent
DATA_ROOT = PKG_ROOT / "data"
TEMPLATES = DATA_ROOT / "templates"
ICONS = DATA_ROOT / "icons"


def ensure_app_dirs() -> None:
    for d in (APP_CONFIG, APP_DATA, APP_STATE, APP_CACHE, PROFILES_DIR, WALLPAPER_DIR, EXPORT_DIR,
              APP_THEMES_DIR, BACKUP_DIR):
        d.mkdir(parents=True, exist_ok=True, mode=0o700)


def home_rel(p: Path | str) -> str:
    """Pretty path for display (``~/...``)."""
    s = str(p)
    h = str(HOME)
    return "~" + s[len(h):] if s == h or s.startswith(h + "/") else s


def expand(p: str) -> Path:
    return Path(os.path.expanduser(p))
