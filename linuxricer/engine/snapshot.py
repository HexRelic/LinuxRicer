"""Safety snapshots of everything LinuxRicer could touch.

When the app opens (before the user can change anything) it records the
current content of every config file any target might write, plus the current
value of every gsettings / dconf / xfconf key it might set. The very first
snapshot is pinned forever as "Original setup"; later ones are kept only when
something actually changed. Snapshots use the same on-disk format as normal
transactions, so restoring one is exactly an undo.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

from .. import modules as M
from ..core import appsettings, desktop, dsettings, fsutil, history, paths
from ..core import env as E
from ..core.actions import AppSetting, DconfWrite, FileWrite, GSet, Xfconf, sha, xfconf_get
from ..core.log import log
from ..core.state import Rice

MAX_FILE = 8 * 1024 * 1024


def _targets(env: E.Environment, rice: Rice, settings=None):
    files: dict[str, Path] = {}
    gsets: dict[tuple, GSet] = {}
    dconfs: dict[str, DconfWrite] = {}
    xfs: dict[tuple, Xfconf] = {}
    apps: dict[str, set[str]] = {}

    def take(acts):
        for a in acts:
            if isinstance(a, FileWrite):
                p = Path(os.path.expanduser(str(a.path)))
                try:
                    real = fsutil.real_target(p)
                except fsutil.UnsafePath:
                    continue
                files[str(real)] = real
            elif isinstance(a, GSet):
                gsets[(a.schema, a.key, a.path, a.schemadir)] = a
            elif isinstance(a, DconfWrite):
                dconfs[a.key] = a
            elif isinstance(a, Xfconf):
                xfs[(a.channel, a.prop)] = a
            elif isinstance(a, AppSetting):
                apps.setdefault(a.app, set()).update(a.values)

    for m in M.all_modules():
        try:
            take(m.build(rice, env, settings).actions)
        except Exception as e:  # noqa: BLE001 - a broken target must not block the snapshot
            log.warning("snapshot: %s: %s", m.id, e)
    probe = Rice()
    probe.load_dict(rice.to_dict(), trusted=True)
    probe.desktop.update(gtk_theme="x", icon_theme="x", cursor_theme="x", shell_theme="x", button_layout=":close",
                         antialias="rgba", hinting="slight")
    take(desktop.appearance_actions(env, probe, {"gtk", "icons", "cursor", "fonts", "scheme", "accent", "buttons",
                                                 "rendering", "shell"}))
    take(desktop.wallpaper_actions(env, str(paths.WALLPAPER_DIR / "probe.png")))
    return files, gsets, dconfs, xfs, apps


def take(env: E.Environment, rice: Rice, settings=None, title: str = "Session snapshot",
         pinned: bool = False, force: bool = False) -> history.Transaction | None:
    """Record the current state. Returns None when nothing changed since the
    previous snapshot (unless ``force``)."""
    paths.ensure_app_dirs()
    files, gsets, dconfs, xfs, apps = _targets(env, rice, settings)
    h = hashlib.sha256()
    file_entries = []
    blobs: list[tuple[str, bytes]] = []
    for key in sorted(files):
        p = files[key]
        data = None
        try:
            if p.is_file() and p.stat().st_size <= MAX_FILE:
                data = p.read_bytes()
        except OSError:
            data = None
        h.update(key.encode())
        h.update(hashlib.sha256(data).digest() if data is not None else b"-")
        entry = {"path": key, "existed": data is not None, "backup": None}
        if data is not None:
            bname = f"{len(file_entries):04d}-{p.name}"
            entry.update(backup=bname, sha=sha(data))
            try:
                entry["mode"] = p.stat().st_mode & 0o777
            except OSError:
                pass
            blobs.append((bname, data))
        file_entries.append(entry)
    settings_entries = []
    idents = sorted(gsets, key=str)
    for (schema, key, path, sdir), (old, unset) in zip(idents, dsettings.gsettings_state(idents)):
        if old is None and not E.has_key(schema, key) and not sdir:
            continue
        settings_entries.append({"kind": "gsettings", "schema": schema, "key": key, "path": path, "schemadir": sdir,
                                 "old": old, **({"unset": True} if unset else {})})
        h.update(f"g{schema}{key}{old}".encode())
    for key, old in dsettings.dconf_read_all(sorted(dconfs)).items():
        settings_entries.append({"kind": "dconf", "key": key, "old": old})
        h.update(f"d{key}{old}".encode())
    for (ch, prop), a in sorted(xfs.items()):
        old = xfconf_get(ch, prop)
        settings_entries.append({"kind": "xfconf", "channel": ch, "prop": prop, "types": [t for t, _v in a.values],
                                 "old": old, "array": a.force_array or len(a.values) > 1})
        h.update(f"x{ch}{prop}{old}".encode())
    for app, keys in sorted(apps.items()):
        try:
            now = appsettings.read(app, sorted(keys))
        except Exception as e:  # noqa: BLE001 - a store that can't be read isn't written to either
            log.warning("snapshot: %s: %s", app, e)
            continue
        settings_entries.append({"kind": "app", "app": app, "old": now})
        h.update(f"a{app}{json.dumps(now, sort_keys=True)}".encode())
    fingerprint = h.hexdigest()

    snaps = list_snapshots()
    if not force and snaps and snaps[0].fingerprint == fingerprint:
        return None
    if not snaps:
        pinned, title = True, "Original setup"

    ts = time.strftime("%Y%m%d-%H%M%S")
    tdir = paths.BACKUP_DIR / f"{ts}-snapshot"
    n = 1
    while tdir.exists():
        n += 1
        tdir = paths.BACKUP_DIR / f"{ts}-snapshot-{n}"
    (tdir / "files").mkdir(parents=True, mode=0o700)
    for bname, data in blobs:
        (tdir / "files" / bname).write_bytes(data)
    # the copies must be on disk before the manifest that points to them (all saved in one go)
    errors = fsutil.fsync_all([tdir / "files" / b for b, _d in blobs] + [tdir / "files", tdir])
    if errors:
        raise OSError(f"the snapshot could not be saved: {next(iter(errors.values()))}")
    manifest = {"id": tdir.name, "title": title, "kind": "snapshot", "pinned": pinned, "original": not snaps,
                "created": time.time(),
                "fingerprint": fingerprint, "files": file_entries, "settings": settings_entries,
                "system": [], "modules": [], "restored": False, "warnings": []}
    fsutil.write_durable(tdir / "manifest.json", json.dumps(manifest, indent=2))
    log.info("snapshot %s: %d files (%d existing), %d settings", tdir.name, len(file_entries), len(blobs),
             len(settings_entries))
    return next(t for t in history.list_transactions() if t.id == tdir.name)


def list_snapshots() -> list[history.Transaction]:
    return [t for t in history.list_transactions() if t.kind == "snapshot"]


def original() -> history.Transaction | None:
    """The snapshot marked as original; older installs: the oldest pinned one."""
    snaps = list_snapshots()
    return next((t for t in snaps if t.original), None) or next((t for t in reversed(snaps) if t.pinned), None)


def prune(keep: int) -> None:
    sessions = [t for t in list_snapshots() if not t.pinned]
    for t in sessions[keep:]:
        history.delete(t)


def rollback(env: E.Environment, rice: Rice, target: history.Transaction, settings=None) -> list[str]:
    """Restore a snapshot, after first snapshotting the present state so the
    rollback itself can be undone."""
    take(env, rice, settings, title=f"Before restoring “{target.title}”", force=True)
    # a snapshot can be restored many times: re-arm it
    warns = history.restore(target)
    mf = target.dir / "manifest.json"
    try:
        m = json.loads(mf.read_text(encoding="utf-8"))
        m["restored"] = False
        m["last_restored"] = time.time()
        fsutil.write_durable(mf, json.dumps(m, indent=2))
    except (OSError, ValueError):
        pass
    return warns
