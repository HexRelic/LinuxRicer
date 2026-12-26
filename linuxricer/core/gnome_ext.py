"""GNOME Shell extension discovery and settings (read schemas locally)."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from . import runner
from .actions import gsettings_get
from .paths import DATA

EXT_DIRS = [(DATA / "gnome-shell/extensions", True), (Path("/usr/local/share/gnome-shell/extensions"), False),
            (Path("/usr/share/gnome-shell/extensions"), False)]


@dataclass
class Extension:
    uuid: str
    name: str
    description: str
    path: Path
    user: bool
    enabled: bool
    has_prefs: bool
    url: str = ""


def _enabled() -> tuple[set[str], set[str]]:
    def arr(key: str) -> set[str]:
        v = gsettings_get("org.gnome.shell", key) or "@as []"
        v = v.replace("@as", "").strip().strip("[]")
        return {x.strip().strip("'\"") for x in v.split(",") if x.strip()}
    return arr("enabled-extensions"), arr("disabled-extensions")


def list_extensions() -> list[Extension]:
    en, dis = _enabled()
    user_disabled = (gsettings_get("org.gnome.shell", "disable-user-extensions") or "false") == "true"
    out: dict[str, Extension] = {}
    for base, user in EXT_DIRS:
        if not base.is_dir():
            continue
        for d in base.iterdir():
            meta = d / "metadata.json"
            if d.name in out or not meta.is_file():
                continue
            try:
                m = json.loads(meta.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            uuid = str(m.get("uuid", d.name))
            enabled = uuid in en and uuid not in dis and not (user and user_disabled)
            out[uuid] = Extension(uuid, str(m.get("name", uuid)), str(m.get("description", "")).split("\n")[0][:240],
                                  d, user, enabled, (d / "prefs.js").is_file(), str(m.get("url", "")))
    return sorted(out.values(), key=lambda e: e.name.lower())


def set_enabled(uuid: str, on: bool) -> runner.Result:
    return runner.run(["gnome-extensions", "enable" if on else "disable", uuid], timeout=15)


def open_prefs(uuid: str) -> bool:
    return runner.spawn_detached(["gnome-extensions", "prefs", uuid])


def find(uuid: str) -> Extension | None:
    for e in list_extensions():
        if e.uuid == uuid:
            return e
    return None


@lru_cache(maxsize=32)
def schema_info(uuid: str) -> tuple[str | None, str | None, dict[str, str]]:
    """(schema_id, schemadir or None if system-compiled, {key: type})."""
    ext = None
    for base, _u in EXT_DIRS:
        if (base / uuid).is_dir():
            ext = base / uuid
            break
    if ext is None:
        return None, None, {}
    sdir = ext / "schemas"
    xmls = list(sdir.glob("*.gschema.xml")) if sdir.is_dir() else []
    if not xmls:
        # system packages compile schemas globally; look there
        xmls = [p for p in Path("/usr/share/glib-2.0/schemas").glob("*.gschema.xml")
                if uuid.split("@")[0].replace("-", "") in p.name.replace("-", "")]
        sdir = None  # type: ignore[assignment]
    for x in xmls:
        try:
            root = ET.parse(x).getroot()
        except ET.ParseError:
            continue
        for schema in root.iter("schema"):
            sid = schema.get("id")
            keys = {k.get("name"): k.get("type") for k in schema.iter("key") if k.get("name")}
            if sid and keys:
                compiled = sdir is not None and (sdir / "gschemas.compiled").is_file()
                return sid, (str(sdir) if compiled else None), keys  # type: ignore[return-value]
    return None, None, {}


RECOMMENDED = [
    {"uuid": "user-theme@gnome-shell-extensions.gcampax.github.com", "name": "User Themes",
     "why": "Load custom GNOME Shell themes (needed for shell theming).",
     "pkgs": {"debian": ["gnome-shell-extensions"], "arch": ["gnome-shell-extensions"], "fedora": ["gnome-extensions-app"]}},
    {"uuid": "dash-to-dock@micxgx.gmail.com", "name": "Dash to Dock",
     "why": "A configurable dock. Ubuntu Dock uses the same settings.",
     "pkgs": {"debian": ["gnome-shell-extension-dashtodock"], "arch": ["gnome-shell-extension-dash-to-dock"]}},
    {"uuid": "blur-my-shell@aunetx", "name": "Blur my Shell",
     "why": "Blurred panel, overview and app backgrounds.",
     "pkgs": {"debian": ["gnome-shell-extension-blur-my-shell"], "fedora": ["gnome-shell-extension-blur-my-shell"]}},
    {"uuid": "appindicatorsupport@rgcjonas.gmail.com", "name": "AppIndicator",
     "why": "Tray icons for apps like Discord, Steam and Nextcloud.",
     "pkgs": {"debian": ["gnome-shell-extension-appindicator"], "arch": ["gnome-shell-extension-appindicator"],
              "fedora": ["gnome-shell-extension-appindicator"]}},
    {"uuid": "openbar@neuromorph", "name": "Open Bar",
     "why": "Theme the top bar, menus and dash. LinuxRicer can sync it to your palette.", "pkgs": {}},
    {"uuid": "just-perfection-desktop@just-perfection", "name": "Just Perfection",
     "why": "Hide or resize shell elements for a minimal look.",
     "pkgs": {"debian": ["gnome-shell-extension-just-perfection"]}},
    {"uuid": "Vitals@CoreCoding.com", "name": "Vitals", "why": "System stats in the top bar.",
     "pkgs": {"debian": ["gnome-shell-extension-vitals"]}},
    {"uuid": "tilingshell@ferrarodomenico.com", "name": "Tiling Shell", "why": "Window tiling layouts.", "pkgs": {}},
    {"uuid": "rounded-window-corners@fxgn", "name": "Rounded Window Corners Reborn",
     "why": "Smooth rounded corners for every window.", "pkgs": {}},
    {"uuid": "burn-my-windows@schneegans.github.com", "name": "Burn My Windows",
     "why": "Window open/close effects.", "pkgs": {}},
]
