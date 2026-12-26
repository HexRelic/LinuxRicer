"""The icon and GTK themes that come with LinuxRicer.

They ship as seven compressed archives instead of ~34,000 unpacked files:
dpkg syncs every file it installs, one after the other, so the unpacked
themes made every install and upgrade of the package take minutes. The app
unpacks them into ~/.local/share/icons and ~/.local/share/themes in the
background, once, and again only when a bundled theme changes.

  * A theme you already have (from your distribution, or your own copy under
    the same name) is never replaced.
  * A bundled theme you removed is not unpacked again.
  * Archives go through the same safe extractor as themes you install by hand
    (core/archive.py), into a hidden folder next to the destination; the theme
    appears with one rename, after its files are on disk.
  * Icon themes get an icon cache, so apps don't scan thousands of files.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import tempfile
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

from . import archive, fsutil, paths, runner, store
from .log import log

BUNDLED = paths.DATA_ROOT / "bundled"
STATE = paths.APP_STATE / "bundled-themes.json"
KINDS = ("icons", "themes")
_LOCK = threading.Lock()


@dataclass
class Report:
    installed: list[str] = field(default_factory=list)
    updated: list[str] = field(default_factory=list)
    kept: list[str] = field(default_factory=list)  # you already have one with that name
    failed: list[str] = field(default_factory=list)

    @property
    def changed(self) -> bool:
        return bool(self.installed or self.updated)


def archives() -> list[tuple[str, str, Path]]:
    """(kind, theme name, archive) for every bundled theme."""
    out = []
    for kind in KINDS:
        for a in sorted((BUNDLED / kind).glob("*.tar.xz")):
            out.append((kind, a.name[: -len(".tar.xz")], a))
    return out


def _elsewhere(kind: str, name: str) -> Path | None:
    """The same theme name in another folder apps read themes from."""
    dirs = [paths.HOME / f".{kind}"]
    xdg = os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share"
    dirs += [Path(d) / kind for d in xdg.split(":") if d and os.path.isabs(d)]
    return next((d / name for d in dirs if (d / name).exists()), None)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_state() -> dict[str, str]:
    data = store.load(STATE, what="The list of bundled themes") or {}
    return {k: v for k, v in data.items() if isinstance(v, str)}


def _icon_cache(theme: Path) -> None:
    for tool in ("gtk-update-icon-cache", "gtk4-update-icon-cache"):
        if runner.which(tool):
            runner.run([tool, "-q", "-t", "-f", str(theme)], timeout=120, quiet=True)
            return


def _unpack(kind: str, name: str, src: Path, dest: Path) -> None:
    """Unpack ``src`` and put the theme at ``dest`` (replacing an older copy we
    installed, which is kept in LinuxRicer's data folder)."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=f".lr-{name}-", dir=str(dest.parent)))  # same filesystem: rename works
    try:
        archive._extract(src, tmp)
        new = tmp / name
        if new.is_symlink() or not new.is_dir():
            raise archive.ArchiveError(f"{src.name} does not contain the {name} folder")
        if kind == "icons":
            _icon_cache(new)
        # on disk before the theme appears: one syncfs (this runs in the background), else file by file
        if not fsutil.syncfs(new):
            items: list[Path] = [new]
            for root, dirs, files in os.walk(new):
                items += [Path(root, d) for d in dirs if not os.path.islink(os.path.join(root, d))]
                items += [Path(root, f) for f in files if not os.path.islink(os.path.join(root, f))]
            errors = fsutil.fsync_all(items)
            if errors:
                raise OSError(f"could not save {name}: {next(iter(errors.values()))}")
        if dest.exists() or dest.is_symlink():
            old = paths.APP_DATA / "replaced-themes" / f"{name}-{time.strftime('%Y%m%d-%H%M%S')}"
            old.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(dest), str(old))
        os.rename(new, dest)
        fsutil.fsync_all([dest.parent])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def install() -> Report:
    """Unpack every bundled theme that is missing or out of date. Cheap when
    there is nothing to do (it hashes seven small archives), so it runs at
    every start."""
    rep = Report()
    with _LOCK:
        state = _load_state()
        for kind, name, src in archives():
            key = f"{kind}/{name}"
            dest = paths.DATA / kind / name
            try:
                sha = _sha256(src)
                if key in state:
                    if not (dest.exists() or dest.is_symlink()):
                        continue  # you removed it
                    if state[key] == sha:
                        continue  # up to date
                elif dest.exists() or dest.is_symlink() or _elsewhere(kind, name):
                    rep.kept.append(name)  # not ours: never replaced
                    continue
                updating = key in state
                _unpack(kind, name, src, dest)
                state[key] = sha
                paths.ensure_app_dirs()
                store.save(STATE, dict(sorted(state.items())))
                (rep.updated if updating else rep.installed).append(name)
            except Exception as e:  # noqa: BLE001 - one broken theme must not stop the others
                log.warning("bundled theme %s: %s", name, e)
                rep.failed.append(name)
    if rep.changed or rep.failed:
        log.info("bundled themes: installed %s, updated %s, failed %s", rep.installed, rep.updated, rep.failed)
    return rep
