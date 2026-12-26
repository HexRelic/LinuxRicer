"""What Flatpak apps see of your themes: read-only access to folders, and no theme forced on them.

An app in its box is told the names of your themes by the desktop. It only has to be able to read them. Flatpak shows a
folder that was let in where the app looks for it (xdg-data/themes becomes the app's own themes folder), and icons are
always there. ~/.config/gtk-3.0 is not among them: your bookmarks are in it, and GTK 3 has its colours from the theme."""

from __future__ import annotations

import os
from pathlib import Path

from . import fsutil, runner
from .actions import FileWrite
from .paths import DATA, HOME

THEME_FS = [
    "xdg-config/gtk-4.0:ro",
    "xdg-data/themes:ro",
    "xdg-data/icons:ro",
    "~/.themes:ro",
    "~/.icons:ro",
]


def show(app: str | None = None, scope: str = "user") -> str:
    argv = ["flatpak", "override", f"--{scope}", "--show"]
    if app:
        argv.append(app)
    res = runner.run(argv, quiet=True)
    return res.out if res.ok else ""


def themes_exposed(scope: str = "user") -> bool:
    out = show(None, scope)
    return all(fs.split(":")[0] in out for fs in THEME_FS[:2])  # GTK 4 and libadwaita, GTK 3


def expose_themes(on: bool, scope: str = "user", app: str | None = None) -> runner.Result:
    argv = ["flatpak", "override", f"--{scope}"]
    for fs in THEME_FS:
        argv.append(f"--filesystem={fs}" if on else f"--nofilesystem={fs.split(':')[0]}")
    if not on:
        argv.append("--nofilesystem=xdg-config/gtk-3.0")  # file managers keep your bookmarks there
    if app:
        argv.append(app)
    return runner.run(argv, timeout=30)


def set_env(key: str, value: str | None, scope: str = "user", app: str | None = None) -> runner.Result:
    argv = ["flatpak", "override", f"--{scope}"]
    argv.append(f"--env={key}={value}" if value else f"--unset-env={key}")
    if app:
        argv.append(app)
    return runner.run(argv, timeout=30)


def current_env(key: str, scope: str = "user") -> str | None:
    for line in show(None, scope).splitlines():
        line = line.strip()
        if line.startswith(f"{key}="):
            return line.split("=", 1)[1]
    return None


def reset_app(app: str, scope: str = "user") -> runner.Result:
    return runner.run(["flatpak", "override", f"--{scope}", "--reset", app], timeout=30)


def overrides(name: str) -> Path:
    """The file `flatpak override --user` writes for one app, or for "global"."""
    return Path(os.environ.get("FLATPAK_USER_DIR") or DATA / "flatpak") / "overrides" / name


def _everywhere() -> Path:
    return Path(os.environ.get("FLATPAK_SYSTEM_DIR") or "/var/lib/flatpak")


def _split(text: str | None, key: str) -> list[str]:
    """A list in [Context], each thing once: some programs add the same folders again at every start."""
    return list(dict.fromkeys(x.strip() for x in (fsutil.ini_get(text, "Context", key) or "").split(";") if x.strip()))


def forced(key: str = "GTK_THEME") -> str:
    """What a variable is set to for all apps, by you or for the whole computer."""
    own = fsutil.read_text(overrides("global"))
    if key in _split(own, "unset-environment"):
        return ""
    return fsutil.ini_get(own, "Environment", key) or fsutil.ini_get(fsutil.read_text(_everywhere() / "overrides/global"), "Environment", key) or ""


def has_runtime(name: str) -> bool:
    return any((base / "runtime" / name).is_dir() for base in (_everywhere(), overrides("").parent))


def for_all(folders: list[str], env: dict[str, str | None]) -> FileWrite:
    """Folders every app may read, and variables: None takes one away, also where the administrator has set it.
    What you have refused stays refused, and a file that says all of it already is left alone."""
    def edit(old: str | None) -> str | None:
        fs, unset, text = _split(old, "filesystems"), _split(old, "unset-environment"), old
        said = {x.lstrip("!").split(":")[0] for x in fs}
        missing = [f for f in folders if f.split(":")[0] not in said]
        if missing:
            text = fsutil.ini_set(text, "Context", "filesystems", ";".join([*fs, *missing]) + ";", spaced=False)
        for key, value in env.items():
            if (fsutil.ini_get(old, "Environment", key) or "") != (value or "") or (key in unset) != (value is None):
                text = fsutil.ini_set(text, "Environment", key, value or "", spaced=False)
                unset = [x for x in unset if x != key] + ([key] if value is None else [])
                text = fsutil.ini_set(text, "Context", "unset-environment", ";".join([*unset, ""]), spaced=False)
        return None if text == old else text
    return FileWrite(overrides("global"), edit)


def grant_read(app: str, folder: Path) -> FileWrite:
    """Let one app read one folder. This edits the per-user override file
    that `flatpak override` writes, so the review shows it and undo restores it."""
    entry = f"{folder}:ro"

    def edit(old: str | None) -> str | None:
        if _granted(old, entry):
            return None
        have = [x for x in (fsutil.ini_get(old, "Context", "filesystems") or "").split(";") if x.strip()]
        return fsutil.ini_set(old, "Context", "filesystems", ";".join([*have, entry]) + ";", spaced=False)
    return FileWrite(overrides(app), edit)


def _granted(text: str | None, entry: str) -> bool:
    have = {x.strip() for x in (fsutil.ini_get(text, "Context", "filesystems") or "").split(";")}
    home = str(HOME).rstrip("/")
    return entry in have or (entry.startswith(home + "/") and "~" + entry[len(home):] in have)


def app_names(ids: set[str]) -> dict[str, str]:
    res = runner.run(["flatpak", "list", "--app", "--columns=application,name"], quiet=True)
    out = {}
    for line in res.out.splitlines():
        parts = line.split("\t")
        if len(parts) >= 2 and parts[0] in ids:
            out[parts[0]] = parts[1]
    return out
