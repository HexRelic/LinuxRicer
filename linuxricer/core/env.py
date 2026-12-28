"""Read-only detection of the running system. No network, no root."""

from __future__ import annotations

import os
import threading
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from . import runner


@dataclass
class Environment:
    distro_id: str = "linux"
    distro_name: str = "Linux"
    family: str = "other"  # debian | arch | fedora | suse | other
    session: str = "unknown"  # x11 | wayland | tty
    desktops: list[str] = field(default_factory=list)  # lower-case XDG_CURRENT_DESKTOP parts
    desktop: str = "unknown"  # gnome | xfce | hyprland | cosmic | cinnamon | mate | kde | sway | i3 | ...
    desktop_label: str = "Unknown"
    pkg_manager: str | None = None
    has_flatpak: bool = False
    has_snap: bool = False
    flatpaks: set[str] = field(default_factory=set)

    @property
    def is_wayland(self) -> bool:
        return self.session == "wayland"

    def is_de(self, *names: str) -> bool:
        return self.desktop in names or any(n in self.desktops for n in names)


DESKTOP_LABELS = {
    "gnome": "GNOME", "ubuntu": "GNOME (Ubuntu)", "xfce": "Xfce", "hyprland": "Hyprland",
    "cosmic": "COSMIC", "cinnamon": "Cinnamon", "mate": "MATE", "kde": "KDE Plasma",
    "sway": "Sway", "i3": "i3", "budgie": "Budgie", "lxqt": "LXQt", "pantheon": "Pantheon",
    "niri": "niri", "openbox": "Openbox", "bspwm": "bspwm", "qtile": "Qtile", "awesome": "awesome",
}


def _os_release() -> dict[str, str]:
    data: dict[str, str] = {}
    for p in ("/etc/os-release", "/usr/lib/os-release"):
        try:
            for line in Path(p).read_text(encoding="utf-8").splitlines():
                if "=" in line and not line.startswith("#"):
                    k, v = line.split("=", 1)
                    data[k.strip()] = v.strip().strip('"')
            break
        except OSError:
            continue
    return data


def _family(osr: dict[str, str]) -> str:
    ids = (osr.get("ID", "") + " " + osr.get("ID_LIKE", "")).lower().split()
    if any(i in ("debian", "ubuntu", "linuxmint", "pop", "kali", "elementary", "zorin") for i in ids):
        return "debian"
    if any(i in ("arch", "manjaro", "endeavouros", "cachyos", "garuda", "artix") for i in ids):
        return "arch"
    if any(i in ("fedora", "rhel", "centos", "nobara") for i in ids):
        return "fedora"
    if any(i.startswith("opensuse") or i == "suse" for i in ids):
        return "suse"
    return "other"


def _desktop(parts: list[str]) -> str:
    if os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
        return "hyprland"
    if os.environ.get("SWAYSOCK"):
        return "sway"
    if os.environ.get("I3SOCK"):
        return "i3"
    order = ["hyprland", "cosmic", "xfce", "cinnamon", "x-cinnamon", "mate", "kde", "budgie",
             "sway", "i3", "niri", "lxqt", "pantheon", "gnome", "ubuntu"]
    for name in order:
        if name in parts:
            if name == "x-cinnamon":
                return "cinnamon"
            if name == "ubuntu":
                return "gnome"
            if name.startswith("budgie"):
                return "budgie"
            return name
    sess = os.environ.get("DESKTOP_SESSION", "").lower()
    for name in DESKTOP_LABELS:
        if name in sess:
            return name
    return parts[0] if parts else "unknown"


def session() -> Environment:
    """What the session itself says: the desktop, X11 or Wayland. Takes no time, so it is known before anything is looked for."""
    env = Environment()
    st = os.environ.get("XDG_SESSION_TYPE", "").lower()
    if not st:
        st = "wayland" if os.environ.get("WAYLAND_DISPLAY") else ("x11" if os.environ.get("DISPLAY") else "tty")
    env.session = st
    raw = os.environ.get("XDG_CURRENT_DESKTOP", "") or os.environ.get("XDG_SESSION_DESKTOP", "")
    env.desktops = [p.strip().lower() for p in raw.replace(";", ":").split(":") if p.strip()]
    env.desktop = _desktop(env.desktops)
    label = DESKTOP_LABELS.get(env.desktop, env.desktop.title() if env.desktop != "unknown" else "Unknown")
    if env.desktop == "gnome" and "ubuntu" in env.desktops:
        label = DESKTOP_LABELS["ubuntu"]
    env.desktop_label = label
    return env


OF_THE_SESSION = ("XDG_CURRENT_DESKTOP", "SWAYSOCK", "I3SOCK", "HYPRLAND_INSTANCE_SIGNATURE",  # these say which desktop it is
                  "XDG_SESSION_DESKTOP", "DESKTOP_SESSION", "XDG_SESSION_TYPE", "DISPLAY", "WAYLAND_DISPLAY", "XAUTHORITY")


def join_session(proc: Path = Path("/proc")) -> bool:
    """For a systemd service. Not every desktop tells systemd about itself (GNOME does), and then a service
    doesn't know which one it runs on. Your other programs do: take it from them. False: no desktop is running."""
    def screen(has) -> bool:
        return any(has.get(v) for v in OF_THE_SESSION[:4]) and bool(has.get("DISPLAY") or has.get("WAYLAND_DISPLAY"))
    if screen(os.environ):
        return True
    seen: dict[str, list[dict[str, str]]] = {}
    for d in proc.iterdir():
        try:
            if not d.name.isdigit() or d.stat().st_uid != os.getuid():
                continue
            both = (x.partition("=") for x in (d / "environ").read_bytes().decode("utf-8", "replace").split("\0"))
            has = {k: v for k, _eq, v in both if k in OF_THE_SESSION and v}
        except OSError:
            continue  # it has just ended
        if screen(has):
            seen.setdefault(has.get("XDG_CURRENT_DESKTOP", ""), []).append(has)
    if not seen:
        return False
    # what most of them say: a tmux from an earlier login can still be there
    os.environ.update(max(max(seen.values(), key=len), key=len))
    return True


def detect() -> Environment:
    env, osr = session(), _os_release()
    env.distro_id = osr.get("ID", "linux")
    env.distro_name = osr.get("PRETTY_NAME", osr.get("NAME", "Linux"))
    env.family = _family(osr)
    for pm in ("apt-get", "pacman", "dnf", "zypper"):
        if runner.which(pm):
            env.pkg_manager = pm
            break
    env.has_flatpak = runner.which("flatpak") is not None
    env.has_snap = Path("/snap/bin").is_dir() and runner.which("snap") is not None
    if env.has_flatpak:
        env.flatpaks = list_flatpaks()
    return env


def list_flatpaks() -> set[str]:
    res = runner.run(["flatpak", "list", "--app", "--columns=application"], timeout=20, quiet=True)
    if not res.ok:
        return set()
    return {line.strip() for line in res.out.splitlines() if line.strip() and "." in line}


_ENV: Environment | None = None
_LOCK = threading.Lock()


def get() -> Environment:
    global _ENV
    with _LOCK:
        if _ENV is None:
            _ENV = detect()
        return _ENV


def refresh() -> Environment:
    global _ENV
    runner.clear_cache()
    schemas.cache_clear()
    schema_keys.cache_clear()
    with _LOCK:
        _ENV = detect()
        return _ENV


# ----------------------------------------------------------------- gsettings
@lru_cache(maxsize=1)
def schemas() -> frozenset[str]:
    res = runner.run(["gsettings", "list-schemas"], timeout=15, quiet=True)
    return frozenset(res.out.split()) if res.ok else frozenset()


@lru_cache(maxsize=128)
def schema_keys(schema: str) -> frozenset[str]:
    res = runner.run(["gsettings", "list-keys", schema], timeout=10, quiet=True)
    return frozenset(res.out.split()) if res.ok else frozenset()


def has_key(schema: str, key: str) -> bool:
    return schema in schemas() and key in schema_keys(schema)


def snap_installed(name: str) -> bool:
    return Path("/snap", name).is_dir()
