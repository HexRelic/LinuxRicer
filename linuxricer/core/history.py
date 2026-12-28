"""What was applied, and how to take it back.

Every apply leaves a folder in ~/.local/state/linuxricer/backups with the old
bytes and a manifest.json: the files, settings, system files and commands of
that change. The manifest is saved before each step it describes, together
with a ``state``, so an apply that was cut short (a crash, a power cut) can
be finished or taken back at the next start: see recover().
"""

from __future__ import annotations

import json
import shutil
import time
from dataclasses import dataclass, field
from pathlib import Path

from . import actions, appsettings, dsettings, fsutil, paths, privileged, runner
from .actions import sha, xfconf_set_argv
from .log import log

# manifest["state"]: which step the apply was in. None: it was finished.
STAGING, FILES, SETTINGS, SYSTEM, COMMANDS, DONE = "staging", "files", "settings", "system", "commands", "done"


@dataclass
class Transaction:
    id: str
    title: str
    created: float
    files: list[dict]
    settings: list[dict]
    system: list[dict]
    commands: list[dict]  # {"argv", "label", "optional", "when": "reload" (after restoring) | "undo" (before)}
    restored: bool
    modules: list[str]
    warnings: list[str]
    kind: str = "change"  # change | auto | snapshot
    pinned: bool = False
    fingerprint: str = ""
    original: bool = False
    state: str = DONE
    record: dict = field(default_factory=dict)  # what engine/drift.py knew before this change
    staging: list[str] = field(default_factory=list)  # files about to be written (state STAGING only)

    @property
    def dir(self) -> Path:
        return paths.BACKUP_DIR / self.id

    @property
    def count(self) -> int:
        return len(self.files) + len(self.settings) + len(self.system)


def _commands(m: dict) -> list[dict]:
    out = [c for c in m.get("commands", []) if isinstance(c, dict) and isinstance(c.get("argv"), list)]
    # "reload" is the short form: plain reload commands
    return out + [{"argv": a, "optional": True, "when": "reload"} for a in m.get("reload", []) if isinstance(a, list)]


def _read(d: Path) -> Transaction | None:
    mf = d / "manifest.json"
    if not mf.is_file():
        return None
    try:
        m = json.loads(mf.read_text(encoding="utf-8"))
        return Transaction(
            d.name, m.get("title", d.name), float(m.get("created", 0)), m.get("files", []), m.get("settings", []),
            m.get("system", []), _commands(m), bool(m.get("restored")), m.get("modules", []), m.get("warnings", []),
            m.get("kind", "change"), bool(m.get("pinned")), m.get("fingerprint", ""), bool(m.get("original")),
            m.get("state", DONE), m.get("record", {}), m.get("staging", []))
    except (OSError, ValueError, TypeError, AttributeError):
        log.warning("unreadable backup manifest: %s", mf)
        return None


def list_transactions() -> list[Transaction]:
    if not paths.BACKUP_DIR.is_dir():
        return []
    return sorted(filter(None, map(_read, paths.BACKUP_DIR.iterdir())), key=lambda t: t.created, reverse=True)


def get(txn_id: str) -> Transaction | None:
    return _read(paths.BACKUP_DIR / txn_id) if txn_id and Path(txn_id).name == txn_id else None


# ------------------------------------------------------------------ restore
def _blob(tdir: Path, entry: dict) -> bytes:
    """The saved bytes of an entry. A copy that is missing or no longer what
    was saved raises, so a damaged backup never replaces a working file."""
    name = entry["backup"]
    if Path(name).name != name:
        raise OSError("invalid backup file name")
    data = (tdir / "files" / name).read_bytes()
    if entry.get("sha") and sha(data) != entry["sha"]:
        raise OSError("the backup copy is damaged, so the file was left as it is")
    return data


def _restore_files(files: list[dict], tdir: Path) -> list[str]:
    """Put back the files of a transaction, newest entry first. As in an
    apply, everything is staged, saved to disk in one go, then replaced.
    Older backups can list one file several times (one entry per edit); each
    entry then works on the result of the one after it."""
    warnings: list[str] = []
    conflict_dir = tdir / "conflicts"
    disk: dict[Path, bytes | None] = {}
    pending: dict[Path, tuple[bytes | None, int | None]] = {}  # target -> (bytes, or None to delete; mode)
    conflicts: dict[Path, list[Path]] = {}
    for i, f in enumerate(reversed(files)):
        target = Path(f["path"])
        try:
            if target not in pending:
                disk[target] = fsutil.read_bytes(target)
                pending[target] = (disk[target], None)
            current = pending[target][0]
            old = _blob(tdir, f) if f.get("existed") and f.get("backup") else None
            if current == old and (old is not None or not f.get("existed")):
                pending[target] = (old, f.get("mode") if old is not None else None)
                continue  # never changed, or already back
            if current is not None and f.get("new_sha") and sha(current) != f["new_sha"]:
                # edited since we wrote it: keep the user's version safe
                conflict_dir.mkdir(exist_ok=True)
                kept = conflict_dir / f"{i:03d}-{target.name}"
                kept.write_bytes(current)
                conflicts.setdefault(target, []).append(kept)
                warnings.append(f"{paths.home_rel(target)} changed after applying; your version was kept in the backup folder")
            if f.get("existed"):
                if old is not None:
                    pending[target] = (old, f.get("mode"))
                else:
                    warnings.append(f"No backup content for {paths.home_rel(target)} (backups were disabled)")
            else:
                pending[target] = (None, None)
        except Exception as e:  # noqa: BLE001
            warnings.append(f"{paths.home_rel(target)}: {e}")

    staged: list[tuple[Path, str]] = []
    deletes: list[Path] = []
    open_tmps: set[str] = set()
    try:
        for target, (data, mode) in pending.items():
            try:
                if data is None:
                    if disk[target] is not None:
                        fsutil.real_target(target)
                        deletes.append(target)
                    continue
                if data == disk[target] and (mode is None or target.stat().st_mode & 0o777 == mode):
                    continue  # already as it was (common when rolling back to a snapshot)
                _t, tmp = fsutil.stage_write(target, data, mode=mode)
                open_tmps.add(tmp)
                staged.append((target, tmp))
            except Exception as e:  # noqa: BLE001
                warnings.append(f"{paths.home_rel(target)}: {e}")
        kept = [p for ps in conflicts.values() for p in ps]
        errors = fsutil.fsync_all([tmp for _t, tmp in staged] + kept + ([conflict_dir] if kept else []))

        def unsafe(target: Path, tmp: str | None = None) -> bool:
            """True if the new bytes, or the copy of the user's own edits, didn't reach the disk."""
            bad = errors.get(tmp) if tmp else None
            for p in conflicts.get(target, []):
                bad = bad or errors.get(str(p)) or errors.get(str(conflict_dir))
            if bad:
                warnings.append(f"{paths.home_rel(target)} was not restored: it could not be saved safely ({bad})")
            return bool(bad)
        for target, tmp in staged:
            if unsafe(target, tmp):
                continue
            try:
                fsutil.commit_staged(tmp, target)
                open_tmps.discard(tmp)
            except OSError as e:
                warnings.append(f"{paths.home_rel(target)}: {e}")
        for target in deletes:
            if unsafe(target):
                continue
            try:
                target.unlink()
            except FileNotFoundError:
                pass
            except OSError as e:
                warnings.append(f"{paths.home_rel(target)}: {e}")
    finally:
        for tmp in open_tmps:
            fsutil.discard_staged(tmp)
    return warnings


def write_settings(entries: list[dict]) -> list[str]:
    """Set every entry of a manifest's ``settings`` back to its ``old`` value."""
    warnings: list[str] = []
    gs = [s for s in entries if s.get("kind") == "gsettings"]
    dc = [s for s in entries if s.get("kind") == "dconf"]
    for batch, write in ((gs, lambda: dsettings.gsettings_write([(s["schema"], s["key"], s.get("path"), s.get("schemadir"),
                                                                  None if s.get("unset") else s.get("old")) for s in gs])),
                         (dc, lambda: dsettings.dconf_write([(s["key"], s.get("old")) for s in dc]))):
        if not batch:
            continue
        try:
            results = write()
        except Exception as e:  # noqa: BLE001
            results = [dsettings.Change(None, False, str(e))] * len(batch)
        warnings += [f"could not restore {s['key']}: {r.error[:160]}" for s, r in zip(batch, results) if r.error]
    for s in entries:
        if s.get("kind") == "app":
            try:
                if appsettings.read(s["app"], s["old"]) != s["old"]:
                    appsettings.write(s["app"], s["old"])
            except Exception as e:  # noqa: BLE001
                warnings.append(f"could not restore the colours of {appsettings.NAMES.get(s.get('app', ''), 'a program')}: {str(e)[:160]}")
        if s.get("kind") != "xfconf":
            continue
        old = s.get("old")
        if old is None:
            res = runner.run(["xfconf-query", "-c", s["channel"], "-p", s["prop"], "-r"])
        else:
            types = s.get("types") or ["string"]
            vals = [(types[min(j, len(types) - 1)], v) for j, v in enumerate(old)]
            res = runner.run(xfconf_set_argv(s["channel"], s["prop"], vals, bool(s.get("array"))))
        if not res.ok:
            warnings.append(f"could not restore {s['prop']}: {res.err.strip()[:160]}")
    return warnings


def restore_system(entries: list[dict], tdir: Path, first=(), then=()) -> list[str]:
    """Put root-owned files back, with one password: the ones that existed get their old bytes, the ones
    LinuxRicer created are removed. ``first`` and ``then``: pkexec commands to run before and after."""
    warnings: list[str] = []
    files: list[privileged.Step] = []
    gone: list[privileged.Step] = []
    for sf in reversed(entries):  # the file that switches a theme on was installed last: take it back first
        try:
            live = fsutil.read_bytes(Path(sf["path"]))
            if not sf.get("existed"):
                if live is not None:
                    gone.append(privileged.remove(sf["path"]))
            elif sf.get("backup"):
                old = _blob(tdir, sf)
                if live != old:
                    files.append(privileged.put(sf["path"], old))
            else:
                warnings.append(f"No backup content for {sf['path']}")
        except OSError as e:
            warnings.append(f"{sf['path']}: {e}")
    # what LinuxRicer created goes last: nothing is removed while a file that uses it could not go back
    steps = [*(privileged.command(c, False) for c in first), *files, *gone, *(privileged.command(c, False) for c in then)]
    for st, why in zip(steps, privileged.carry_out(steps, tdir)):
        if why:
            what = f"restore {st.path}" if st.kind == "put" else f"remove {st.path}" if st.kind == "rm" else f"run {' '.join(st.argv[1:])}"
            warnings.append(f"could not {what} ({why})")
    return warnings


def run_commands(entries: list[dict]) -> list[str]:
    warnings = []
    for c in entries:
        argv = c["argv"]
        if argv == ["xfce4-panel", "-r"]:  # from 1.11 and before: every now and then it left you without a panel
            from .refresh import command
            argv = command("panel").argv
        if privileged.is_privileged(argv):  # those are for restore_system()
            warnings.append(f"refused: {' '.join(argv)}")
            continue
        res = runner.run(argv, timeout=60, quiet=bool(c.get("optional")))
        if not res.ok and res.code != 127 and not c.get("optional"):
            warnings.append(f"{c.get('label') or argv[0]}: {(res.err or res.out).strip()[:200] or 'failed'}")
    return warnings


def restore(txn: Transaction) -> list[str]:
    """Undo a transaction: the steps of an apply, backwards. Returns warnings."""
    warnings: list[str] = []
    tdir = txn.dir
    guard = actions.settings_isolated()
    apps = [s for s in txn.settings if s.get("kind") == "app"]  # they are in the home folder, like files
    if guard and (len(txn.settings) > len(apps) or txn.system or txn.commands):
        warnings.append(f"Settings were not restored: {guard}")
    root = [c for c in txn.commands if privileged.is_privileged(c["argv"])]
    mine = [c for c in txn.commands if c not in root]
    if not guard:
        warnings += run_commands([c for c in reversed(mine) if c.get("when") == "undo"])
    warnings += _restore_files(txn.files, tdir)
    warnings += write_settings(list(reversed(apps if guard else txn.settings)))
    if not guard:
        if txn.system or root:
            warnings += restore_system(txn.system, tdir, [c["argv"] for c in reversed(root) if c.get("when") == "undo"],
                                       [c["argv"] for c in root if c.get("when") != "undo"])
        warnings += run_commands([c for c in mine if c.get("when") != "undo"])
    try:
        edit(txn, restored=True, restored_at=time.time(), state=DONE)
    except (OSError, ValueError) as e:
        log.warning("could not update %s: %s", txn.id, e)
    log.info("restored %s (%d warnings)", txn.id, len(warnings))
    return warnings


# ----------------------------------------------------------------- recovery
@dataclass
class Recovered:
    txn: Transaction
    finished: bool  # True: only the reloads were missing. False: taken back.
    warnings: list[str]
    unchanged: bool = False  # it had not changed anything yet: nothing to tell


def recover(interactive: bool = True) -> list[Recovered]:
    """Clean up after an apply that never finished. Call it while holding the
    lock: then no other process can be in the middle of one.

    Up to the system files, the change is taken back, so configs and settings
    match again. If only the reload commands were left, they are run. Without
    a person to type a password (``interactive`` off), a change with system
    files waits for the app."""
    out = []
    for t in list_transactions():
        if t.state == DONE or t.kind == "snapshot" or (t.system and not interactive):
            continue
        for path in t.staging or [f["path"] for f in t.files]:  # temp files the crash left next to their targets
            p = Path(path)
            for tmp in p.parent.glob(f".{glob_escape(p.name)}.*.lrtmp") if p.parent.is_dir() else ():
                fsutil.discard_staged(str(tmp))
        if t.state == STAGING:
            delete(t)
            out.append(Recovered(t, False, [], unchanged=True))
            continue
        if t.state == COMMANDS:
            reloads = [c for c in t.commands if c.get("when") != "undo" and not privileged.is_privileged(c["argv"])]
            warns = [] if actions.settings_isolated() else run_commands(reloads)
            edit(t, state=DONE)
            out.append(Recovered(t, True, warns))
        else:
            out.append(Recovered(t, False, restore(t)))
        log.warning("recovered the interrupted change %s (%s)", t.id, "finished" if out[-1].finished else "taken back")
    return out


def glob_escape(name: str) -> str:
    return "".join(f"[{c}]" if c in "*?[" else c for c in name)


# -------------------------------------------------------------- housekeeping
def delete(txn: Transaction) -> None:
    d = txn.dir
    if d.parent == paths.BACKUP_DIR and d.is_dir():
        shutil.rmtree(d)


def edit(txn: Transaction, **changes) -> None:
    mf = txn.dir / "manifest.json"
    m = json.loads(mf.read_text(encoding="utf-8"))
    m.update(changes)
    fsutil.write_durable(mf, json.dumps(m, indent=2))


def set_pinned(txn: Transaction, pinned: bool) -> None:
    """Pinned backups are never pruned or offered for deletion."""
    edit(txn, pinned=bool(pinned))


def set_original(txn: Transaction) -> None:
    """Make this snapshot the one 'Restore Original Setup' goes back to (it is pinned too)."""
    for t in list_transactions():
        if t.original and t.id != txn.id:
            edit(t, original=False)
    edit(txn, original=True, pinned=True)


def prune(keep: int, kind: str = "change") -> int:
    """Keep the newest ``keep`` of one kind, plus the pinned ones. Snapshots,
    your changes and automatic light/dark switches are counted separately."""
    old = [t for t in list_transactions() if t.kind == kind and not t.pinned][keep:]
    for t in old:
        delete(t)
    return len(old)
