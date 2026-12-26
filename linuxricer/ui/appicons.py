"""The icons of your own apps, drawn by a rice, for the small desktop in the window.

modules/drawn/apps.py needs a moment for each, so they are made in a thread and
the picture is painted again when they are there.
"""

from __future__ import annotations

import threading
from collections import OrderedDict
from typing import Any

from gi.repository import Gdk, GLib

from ..core.log import log
from ..core.palette import Palette
from ..modules.drawn import apps

# a place in the dock of the preview: icon names that can stand there, the likelier ones first
SLOTS: dict[str, tuple[str, ...]] = {
    "browser": ("firefox", "org.mozilla.firefox", "com.brave.Browser", "brave-browser", "google-chrome", "com.google.Chrome", "chromium", "org.chromium.Chromium", "vivaldi",
                "org.gnome.Epiphany"),
    "terminal": ("kitty", "org.gnome.Ptyxis", "Alacritty", "org.gnome.Terminal", "utilities-terminal", "org.gnome.Console", "org.xfce.terminal", "konsole", "foot"),
    "code": ("vscode", "com.visualstudio.code", "vscodium", "code-oss", "org.gnome.Builder", "org.gnome.TextEditor", "org.xfce.mousepad", "kate", "vim"),
    "note": ("obsidian", "md.obsidian.Obsidian", "org.gnome.TextEditor", "libreoffice-writer", "org.gnome.Papers", "org.gnome.Evince", "accessories-text-editor"),
    "music": ("org.gnome.Rhythmbox3", "rhythmbox", "spotify", "com.spotify.Client", "vlc", "org.gnome.Music", "org.gnome.Decibels", "elisa"),
    "settings": ("org.gnome.Settings", "preferences-system", "org.xfce.settings.manager", "systemsettings", "preferences-desktop"),
}
KEEP = 24  # rices
_have: OrderedDict[tuple, dict[str, Gdk.Texture]] = OrderedDict()
_busy: set[tuple] = set()


def _key(look: str, p: Palette) -> tuple:
    return look, apps._key(p)


def _make(look: str, p: Palette) -> dict[str, Gdk.Texture]:
    here, out = set(apps.installed()), {}
    used: set[str] = set()
    for slot, names in SLOTS.items():
        for name in (n for n in names if n in here and n not in used):
            data = next(iter(apps.files(look, p, names=[name]).values()), None)
            if data:
                out[slot] = Gdk.Texture.new_from_bytes(GLib.Bytes.new(data))
                used.add(name)
                break
    return out


def get(look: str, p: Palette, app: Any = None) -> dict[str, Gdk.Texture]:
    """{place in the dock: icon}. Empty until they are drawn; then the window of ``app`` paints itself again."""
    key = _key(look, p)
    if key in _have:
        _have.move_to_end(key)
        return _have[key]
    if app is not None and key not in _busy:
        _busy.add(key)
        q = p.copy()

        def work() -> None:
            try:
                got = _make(look, q)
            except Exception:  # noqa: BLE001 - the preview has its own drawings for them
                log.exception("no app icons for the preview")
                got = {}
            GLib.idle_add(done, got)

        def done(got: dict[str, Gdk.Texture]) -> bool:
            _busy.discard(key)
            _have[key] = got
            while len(_have) > KEEP:
                _have.popitem(last=False)
            if app.window is not None:
                app.window.repaint()
            return False
        threading.Thread(target=work, daemon=True, name="app icons").start()
    return {}


def ready(look: str, p: Palette) -> bool:
    return _key(look, p) in _have
