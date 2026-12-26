"""Application preferences (how LinuxRicer itself looks and behaves)."""

from __future__ import annotations

from typing import Any

from . import paths, store

DEFAULTS: dict[str, Any] = {
    "design": 2,                     # the layout of this file
    # appearance
    "color_mode": "system",          # system | light | dark
    "app_theme": "rice",             # rice | default | system | wildstyle | custom:<file>.css
    "app_accent": "system",          # system | rice | #rrggbb
    "density": "comfortable",        # comfortable | compact
    "corner_style": "rounded",       # subtle | rounded | extra
    "animations": "system",          # system | on | off
    "sidebar_palette": True,
    "font_scale": 1.0,
    # behaviour
    "start_page": "overview",
    "remember_window": True,
    "window_width": 1240,
    "window_height": 820,
    "window_maximized": False,
    "only_installed": False,
    "review_before_apply": True,
    "show_diff": True,
    "reload_apps": True,
    "auto_detect": True,
    "live_preview": True,
    # safety
    "backups": True,
    "backup_keep": 40,
    "snapshot_on_start": True,
    "snapshot_keep": 10,
    "repair": "ask",                 # when something no longer is as applied: ask | auto | off
    "package_mode": "show",          # show | pkexec
    "allow_system": False,           # write outside $HOME via pkexec (LightDM etc.)
    "flatpak_scope": "user",
    "get_fonts": "auto",             # a font a rice asks for and you don't have: auto (download it) | ask | off
    "fonts_told": False,             # said once that fonts are downloaded
    # privacy / diagnostics
    "log_to_file": True,
    "debug": False,
}

CHOICES = {
    "color_mode": ["system", "light", "dark"],
    "density": ["comfortable", "compact"],
    "corner_style": ["subtle", "rounded", "extra"],
    "animations": ["system", "on", "off"],
    "package_mode": ["show", "pkexec"],
    "repair": ["ask", "auto", "off"],
    "flatpak_scope": ["user", "system"],
    "get_fonts": ["auto", "ask", "off"],
}


class Settings:
    def __init__(self) -> None:
        self._data: dict[str, Any] = dict(DEFAULTS)
        self._listeners: list = []
        self.load()

    def load(self) -> None:
        data = store.load(paths.SETTINGS_FILE, what="LinuxRicer's settings") or {}
        if data.get("design") != DEFAULTS["design"]:
            # In layout 1 "system" was written down without anyone choosing it.
            if data.get("app_theme") == "system":
                data.pop("app_theme")
            data.pop("design", None)
        for k, v in data.items():
            if k not in DEFAULTS:
                continue
            default = DEFAULTS[k]
            if isinstance(default, bool) and not isinstance(v, bool):
                continue
            if isinstance(default, (int, float)) and not isinstance(default, bool):
                if not isinstance(v, (int, float)) or isinstance(v, bool):
                    continue
            if isinstance(default, str) and not isinstance(v, str):
                continue
            if k in CHOICES and v not in CHOICES[k]:
                continue
            self._data[k] = v

    def save(self) -> None:
        paths.ensure_app_dirs()
        store.save(paths.SETTINGS_FILE, self._data)

    def get(self, key: str) -> Any:
        return self._data.get(key, DEFAULTS.get(key))

    def set(self, key: str, value: Any, save: bool = True) -> None:
        if self._data.get(key) == value:
            return
        self._data[key] = value
        if save:
            self.save()
        for fn in list(self._listeners):
            fn(key, value)

    def connect(self, fn) -> None:
        self._listeners.append(fn)

    def reset(self) -> None:
        self._data = dict(DEFAULTS)
        self.save()
        for fn in list(self._listeners):
            fn("*", None)
