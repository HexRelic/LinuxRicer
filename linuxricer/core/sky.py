"""Starts and stops the snow and the fireworks: does what ~/.config/linuxricer/sky.json says.

A program of its own (only the standard library and Gio), because it runs as the last step of an
apply, and again after an undo has put the older sky.json back. So undo needs nothing special:

* the file names an effect: this one runs, the other one doesn't
* it says "none": neither runs
* it is gone (the first apply was undone): everything is as it was before LinuxRicer touched it

On GNOME the effects are Shell extensions, and only our two are ever added to or taken from the
list of enabled extensions. Everywhere else an overlay shows them (data/effects/overlay).
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

UUIDS = {"snow": "christmas-snow@localhost", "fireworks": "new-year-fireworks@localhost"}
OVERLAY_ID = "io.github.hexrelic.LinuxRicer.Sky"


def _home(var: str, default: str) -> Path:
    v = os.environ.get(var, "")
    return Path(v) if v.startswith("/") else Path.home() / default


CONFIG = _home("XDG_CONFIG_HOME", ".config") / "linuxricer/sky.json"
BEFORE = _home("XDG_STATE_HOME", ".local/state") / "linuxricer/sky-before.json"
OVERLAY = _home("XDG_DATA_HOME", ".local/share") / "linuxricer/effects/overlay/main.js"


def read(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def lists(enabled: list[str], disabled: list[str], on: set[str]) -> tuple[list[str], list[str]]:
    """The two lists of GNOME with exactly ``on`` of our extensions in use. All others stay as they are."""
    ours = set(UUIDS.values())
    return ([u for u in enabled if u not in ours or u in on] + sorted(on - set(enabled)), [u for u in disabled if u not in on])


def _extensions(want: dict | None) -> str:
    """Returns something to tell the user, or nothing."""
    from gi.repository import Gio
    source = Gio.SettingsSchemaSource.get_default()
    if source is None or source.lookup("org.gnome.shell", True) is None:
        return ""
    s = Gio.Settings.new("org.gnome.shell")
    enabled, disabled = s.get_strv("enabled-extensions"), s.get_strv("disabled-extensions")
    if want is None:
        before = read(BEFORE)
        if before is None:
            return ""
        on = {u for u in before.get("on", []) if u in UUIDS.values()}
    else:
        if not BEFORE.exists():
            BEFORE.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            BEFORE.write_text(json.dumps({"on": [u for u in enabled if u in UUIDS.values() and u not in disabled]}), encoding="utf-8")
        on = {UUIDS[want["effect"]]} if want.get("how") == "extension" and want.get("effect") in UUIDS else set()
    new = lists(enabled, disabled, on)
    for key, old, value in (("enabled-extensions", enabled, new[0]), ("disabled-extensions", disabled, new[1])):
        if value != old:
            s.set_strv(key, value)
    Gio.Settings.sync()
    if want is None:
        BEFORE.unlink(missing_ok=True)
    return "Extensions are switched off in GNOME, so nothing falls yet." if on and s.get_boolean("disable-user-extensions") else ""


def _gnome():
    """The settings of GNOME Shell, or None."""
    try:
        from gi.repository import Gio
    except ImportError:
        return None
    source = Gio.SettingsSchemaSource.get_default()
    return Gio.Settings.new("org.gnome.shell") if source is not None and source.lookup("org.gnome.shell", True) is not None else None


def falls_now() -> bool:
    """One of the two extensions is switched on in GNOME, by whomever."""
    s = _gnome()
    return s is not None and bool(set(UUIDS.values()) & set(s.get_strv("enabled-extensions")) - set(s.get_strv("disabled-extensions")))


def known(uuid: str) -> bool:
    """Whether the running GNOME Shell has found this extension."""
    try:
        from gi.repository import Gio, GLib
        got = Gio.bus_get_sync(Gio.BusType.SESSION).call_sync(
            "org.gnome.Shell.Extensions", "/org/gnome/Shell/Extensions", "org.gnome.Shell.Extensions", "GetExtensionInfo", GLib.Variant("(s)", (uuid,)),
            None, Gio.DBusCallFlags.NONE, 3000).unpack()[0]
        return bool(got.get("uuid"))
    except Exception:  # noqa: BLE001 - no GNOME, no bus: it will not be there
        return False


def _running() -> bool:
    """Whether the overlay runs. If it does, it reads sky.json again."""
    from gi.repository import Gio, GLib
    try:
        bus = Gio.bus_get_sync(Gio.BusType.SESSION)
        bus.call_sync(OVERLAY_ID, "/" + OVERLAY_ID.replace(".", "/"), "org.freedesktop.Application", "Activate", GLib.Variant("(a{sv})", ({},)),
                      None, Gio.DBusCallFlags.NO_AUTO_START, 3000)
        return True
    except GLib.Error:
        return False


def _overlay(want: dict | None) -> str:
    here = want is not None and want.get("how") == "overlay" and want.get("effect") in UUIDS
    if _running() or not here:
        return ""
    gjs = shutil.which("gjs")
    if not gjs or not OVERLAY.is_file():
        return "gjs is not installed, so nothing falls yet."
    subprocess.Popen([gjs, "-m", str(OVERLAY)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    return ""


def main() -> int:
    want = read(CONFIG)
    said = [t for t in (_extensions(want), _overlay(want)) if t]
    if said:
        print(" ".join(said), file=sys.stderr)
    return 1 if said else 0


if __name__ == "__main__":
    sys.exit(main())
