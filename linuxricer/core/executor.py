"""Carries out plans, in one recorded change that can be taken back.

The order is fixed: files, settings, system files, commands. Before each step
the manifest says what is about to happen, with the old values, and is on
disk; if the apply is cut short, core/history.py knows what to put back.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from . import actions, appsettings, dsettings, fsutil, history, paths, privileged, runner
from .actions import (Action, AppSetting, Command, DconfWrite, FileWrite, GSet, Plan, SystemFile, Xfconf, conflicts, describe,
                      owned, sha, xfconf_get, xfconf_same, xfconf_set_argv)
from .log import log

SPARE_BYTES = 16 * 1024 * 1024  # never fill the disk to the last byte


class Refused(RuntimeError):
    """The apply stopped before it changed anything."""


@dataclass
class ApplyResult:
    ok: bool
    txn_id: str | None
    warnings: list[str] = field(default_factory=list)
    changed: int = 0
    ran: int = 0  # commands run
    files: dict[str, str | None] = field(default_factory=dict)  # every file a plan covers -> sha256 of what it holds now
    changed_files: set[str] = field(default_factory=set)
    failed: set[tuple] = field(default_factory=set)  # actions.owned() of settings that could not be set


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40] or "change"


class Executor:
    def __init__(self, backups_enabled: bool = True, allow_system: bool = False):
        self.backups_enabled = backups_enabled
        self.allow_system = allow_system

    def apply(self, plans: list[Plan], title: str, progress: Callable[[float, str], None] | None = None,
              kind: str = "change", record: dict | None = None) -> ApplyResult:
        return _Run(self, plans, title, progress, kind, record or {}).go()


class _Run:
    """One apply: the transaction folder, its manifest and what happened so far."""

    def __init__(self, ex: Executor, plans: list[Plan], title: str, progress, kind: str, record: dict):
        self.ex, self.title, self.progress = ex, title, progress
        self.warnings: list[str] = []
        self.changed = self.ran = self.done = 0
        self.changed_paths: set[str] = set()
        self.files_now: dict[str, str | None] = {}
        self.failed: set[tuple] = set()
        guard = actions.settings_isolated()
        if guard:
            session = (GSet, DconfWrite, Xfconf, SystemFile, Command)
            skipped = sum(isinstance(a, session) for p in plans for a in p.actions)
            plans = [Plan(p.title, [a for a in p.actions if not isinstance(a, session)], p.notes, p.module_id, p.parts) for p in plans]
            if skipped:
                self.warnings.append(f"Skipped {skipped} settings/commands: {guard}")
        self.plans = plans
        self.acts: list[Action] = [a for p in plans for a in p.actions]
        for _first, second in conflicts(self.acts):  # engine/planner.py settles these; this is the safety net
            self.warnings.append(f"{describe(second)} was decided twice in this apply; the last one counts")
        ts = time.strftime("%Y%m%d-%H%M%S")
        base = f"{ts}-{_slug(title)}"
        self.tdir, n = paths.BACKUP_DIR / base, 1
        while self.tdir.exists():
            n += 1
            self.tdir = paths.BACKUP_DIR / f"{base}-{n}"
        self.manifest: dict = {
            "id": self.tdir.name, "title": title, "kind": kind, "created": time.time(), "state": history.FILES,
            "files": [], "settings": [], "system": [], "commands": [], "modules": [p.module_id for p in plans if p.module_id],
            "restored": False, "backups": ex.backups_enabled, "record": record}

    def of(self, kind) -> list:
        return [a for a in self.acts if isinstance(a, kind)]

    def step(self, text: str) -> None:
        if self.progress:
            total = len(self.acts) - len(self.of(GSet)) - len(self.of(DconfWrite)) + 3
            self.progress(min(self.done / total, 0.99), text)
        self.done += 1

    def save(self, state: str) -> None:
        self.manifest["state"] = state
        fsutil.write_durable(self.tdir / "manifest.json", json.dumps(self.manifest, indent=2))

    def go(self) -> ApplyResult:
        paths.ensure_app_dirs()
        (self.tdir / "files").mkdir(parents=True, mode=0o700)
        try:
            self.files(self.of(FileWrite))
        except Refused:
            shutil.rmtree(self.tdir, ignore_errors=True)
            raise
        self.settings("gsettings", self.of(GSet))
        self.settings("dconf", self.of(DconfWrite))
        self.xfconf(self.of(Xfconf))
        self.apps(self.of(AppSetting))
        self.step("Settings saved")
        for plan in self.plans:
            self.system(plan)
        self.commands([a for a in self.of(Command) if not privileged.is_privileged(a.argv)])
        self.manifest["warnings"] = self.warnings
        if self.progress:
            self.progress(1.0, "Done")
        log.info("applied %s (%d changes, %d commands, %d warnings)", self.tdir.name, self.changed, self.ran, len(self.warnings))
        if not self.changed and not any(c["when"] == "undo" for c in self.manifest["commands"]):  # nothing to undo
            shutil.rmtree(self.tdir, ignore_errors=True)
            return ApplyResult(not self.warnings, None, self.warnings, 0, self.ran, self.files_now, set(), self.failed)
        self.save(history.DONE)
        return ApplyResult(True, self.tdir.name, self.warnings, self.changed, self.ran, self.files_now, self.changed_paths, self.failed)

    # -------------------------------------------------------------- files
    def files(self, files: list[FileWrite]) -> None:
        """Write every file in three steps: stage all new contents (and the old
        bytes into the backup), wait for the disk once for all of them, then
        replace the files. A crash before the replace leaves every file as it
        was; the manifest goes to disk before the first replace, so a crash after
        it still leaves a change that can be undone."""
        original: dict[Path, bytes | None] = {}
        pending: dict[Path, bytes | None] = {}  # a file edited by several actions: each edit sees the previous one
        for a in files:
            self.step(describe(a))
            try:
                target = fsutil.real_target(Path(os.path.expanduser(str(a.path))))
                if target not in pending:
                    original[target] = pending[target] = fsutil.read_bytes(target)
                new = a.resolve(pending[target])
                if new is not None:
                    pending[target] = new
            except fsutil.UnsafePath as e:
                self.warnings.append(str(e))
            except Exception as e:  # noqa: BLE001
                log.exception("action failed")
                self.warnings.append(f"{describe(a)}: {e}")
        self.files_now = {str(t): None if b is None else sha(b) for t, b in original.items()}
        todo = {t: new for t, new in pending.items() if new is not None and new != original[t]}
        if not todo:
            return
        need = sum(len(b) + len(original[t] or b"") for t, b in todo.items()) + SPARE_BYTES
        free = shutil.disk_usage(self.tdir).free
        if free < need:
            raise Refused(f"Nothing was changed: only {free // 2**20} MB are free on the disk with your home folder.")

        # Not worth a wait for the disk: it only tells recover() where a killed process left temp files.
        (self.tdir / "manifest.json").write_text(json.dumps(
            {**self.manifest, "state": history.STAGING, "staging": [str(t) for t in todo]}), encoding="utf-8")
        staged: list[tuple[Path, str, dict]] = []
        open_tmps: set[str] = set()
        try:
            for target, new in todo.items():
                old = original[target]
                entry = {"path": str(target), "existed": old is not None, "backup": None, "new_sha": sha(new)}
                try:
                    _t, tmp = fsutil.stage_write(target, new)
                    open_tmps.add(tmp)
                    if old is not None:
                        try:
                            entry["mode"] = target.stat().st_mode & 0o777
                        except OSError:
                            pass
                        if self.ex.backups_enabled:
                            bname = f"{len(staged):03d}-{target.name}"
                            (self.tdir / "files" / bname).write_bytes(old)
                            entry.update(backup=bname, sha=sha(old))
                except (OSError, fsutil.UnsafePath) as e:
                    self.warnings.append(f"{paths.home_rel(target)}: {e}")
                    continue
                staged.append((target, tmp, entry))
            if not staged:
                return
            self.step(f"Saving {len(staged)} files")
            folder = self.tdir / "files"
            blobs = [folder / e["backup"] for _t, _tmp, e in staged if e["backup"]]
            errors = fsutil.fsync_all([tmp for _t, tmp, _e in staged] + blobs + [folder, self.tdir])
            bad = errors.get(str(self.tdir)) or errors.get(str(folder))
            if bad:
                raise Refused(f"Nothing was changed: the backup could not be saved ({bad}).")
            ready = []
            for target, tmp, entry in staged:
                bad = errors.get(tmp) or (entry["backup"] and errors.get(str(folder / entry["backup"])))
                if bad:
                    self.warnings.append(f"{paths.home_rel(target)} was not changed: it could not be saved safely ({bad})")
                else:
                    ready.append((target, tmp, entry))
            self.manifest["files"] = [e for _t, _tmp, e in ready]
            self.save(history.FILES)
            committed = []
            for target, tmp, entry in ready:
                try:
                    fsutil.commit_staged(tmp, target)
                except OSError as e:
                    self.warnings.append(f"{paths.home_rel(target)}: {e}")
                    continue
                open_tmps.discard(tmp)
                committed.append(entry)
                self.changed_paths.add(str(target))
                self.files_now[str(target)] = entry["new_sha"]
            self.manifest["files"] = committed
            self.changed += len(committed)
        finally:
            for tmp in open_tmps:
                fsutil.discard_staged(tmp)

    # ----------------------------------------------------------- settings
    def settings(self, kind: str, acts: list) -> None:
        if not acts:
            return
        self.step(f"{len(acts)} desktop settings")
        if kind == "gsettings":
            ops = [(a.schema, a.key, a.path, a.schemadir, a.value) for a in acts]
            entries = [{"kind": kind, "schema": a.schema, "key": a.key, "path": a.path, "schemadir": a.schemadir} for a in acts]
            write = dsettings.gsettings_write
        else:
            ops = [(a.key, a.value) for a in acts]
            entries = [{"kind": kind, "key": a.key} for a in acts]
            write = dsettings.dconf_write
        had = self.manifest["settings"]

        def note(changes: list) -> None:
            self.manifest["settings"] = had + [{**e, "old": c.old, **({"unset": True} if c.unset else {})}
                                               for e, c in zip(entries, changes) if c.changed]

        def before(changes: list) -> None:
            note(changes)
            self.save(history.SETTINGS)
        try:
            results = write(ops, before)
        except Exception as e:  # noqa: BLE001 - the manifest keeps what was about to be set
            log.exception("%s failed", kind)
            self.warnings.append(f"{kind}: {e}")
            self.changed += len(self.manifest["settings"]) - len(had)
            self.failed.update(owned(a) for a in acts)
            return
        note(results)
        self.changed += sum(r.changed for r in results)
        for a, r in zip(acts, results):
            if r.error:
                self.failed.add(owned(a))
                self.warnings.append(f"{describe(a)}: {r.error[:200]}")

    def xfconf(self, acts: list[Xfconf]) -> None:
        if not acts:
            return
        had = self.manifest["settings"]
        todo = []
        for a in acts:
            old = xfconf_get(a.channel, a.prop)
            if not xfconf_same(old, [v for _t, v in a.values]):
                todo.append((a, {"kind": "xfconf", "channel": a.channel, "prop": a.prop, "types": [t for t, _v in a.values],
                                 "old": old, "array": a.force_array or len(a.values) > 1}))
        if not todo:
            return
        self.manifest["settings"] = had + [e for _a, e in todo]
        self.save(history.SETTINGS)
        kept = []
        for a, entry in todo:
            self.step(describe(a))
            res = runner.run(xfconf_set_argv(a.channel, a.prop, a.values, a.force_array), timeout=10)
            if res.ok:
                kept.append(entry)
            else:
                self.failed.add(owned(a))
                self.warnings.append(f"xfconf {a.prop}: {res.err.strip()[:200]}")
        self.manifest["settings"] = had + kept
        self.changed += len(kept)

    def apps(self, acts: list[AppSetting]) -> None:
        for a in acts:
            self.step(describe(a))
            had = self.manifest["settings"]
            try:
                old = appsettings.read(a.app, a.values)
                if old == a.values:
                    continue
                self.manifest["settings"] = [*had, {"kind": "app", "app": a.app, "old": old}]
                self.save(history.SETTINGS)
                appsettings.write(a.app, a.values)
                self.changed += 1
            except Exception as e:  # noqa: BLE001
                log.warning("%s: %s", describe(a), e)
                self.manifest["settings"] = had
                self.failed.add(owned(a))
                self.warnings.append(f"{appsettings.NAMES[a.app]}: {e}")

    # ------------------------------------------------------- system files
    def system(self, plan: Plan) -> None:
        """The root-owned part of one plan: back up, install, then its pkexec
        commands. The first refusal or failure stops it. When a ``critical``
        command fails, everything of this plan goes back to how it was."""
        files = [a for a in plan.actions if isinstance(a, SystemFile)]
        cmds = [a for a in plan.actions if isinstance(a, Command) and privileged.is_privileged(a.argv)]
        if not files and not cmds:
            return
        if not self.ex.allow_system:
            self.warnings.append(f"{plan.title}: skipped, because changes outside your home folder are off (Settings, Safety)")
            return
        refused = [a.path for a in files if not privileged.file_allowed(a.path)]
        if refused:
            self.warnings.append(f"{plan.title}: refused, {refused[0]} is not on LinuxRicer's list of system files")
            return
        todo, entries = [], []
        for a in files:
            data = a.content.encode("utf-8") if isinstance(a.content, str) else a.content
            old = fsutil.read_bytes(Path(a.path))
            if old is None and os.path.lexists(a.path):
                self.warnings.append(f"{plan.title}: nothing was changed, because {a.path} can't be read and so not backed up")
                return
            if old == data:
                continue
            entry = {"path": a.path, "existed": old is not None, "backup": None}
            if old is not None:
                bname = f"sys-{len(self.manifest['system']) + len(entries):03d}-{Path(a.path).name}"
                (self.tdir / "files" / bname).write_bytes(old)
                entry.update(backup=bname, sha=sha(old))
            todo.append((a.path, data))
            entries.append(entry)
        if files and not todo:
            return  # already in place
        self.step(plan.title)
        errors = fsutil.fsync_all([self.tdir / "files" / e["backup"] for e in entries if e["backup"]] + [self.tdir / "files"])
        if errors:
            self.warnings.append(f"{plan.title}: nothing was changed, the backup could not be saved")
            return
        had = self.manifest["system"]
        self.manifest["system"] = had + entries
        self.save(history.SYSTEM)
        steps = [privileged.put(path, data) for path, data in todo] + [privileged.command(c.argv, c.critical) for c in cmds]
        got = privileged.carry_out(steps, self.tdir, max([600.0, *(c.timeout for c in cmds)]))
        done = {st.path for st, why in zip(steps, got) if st.kind == "put" and not why}
        self.manifest["system"] = had + [e for e in entries if e["path"] in done]
        self.changed += len(done)
        failed = next((why for why in got[:len(todo)] if why), "")
        if failed:
            self.warnings.append(f"{plan.title}: stopped before it was switched on ({failed})")
            return
        for c, why in zip(cmds, got[len(todo):]):
            if not why:
                self.ran += 1
                self.note_command(c)
                continue
            if not c.critical:
                self.warnings.append(f"{describe(c)}: {why}")
                continue
            problems = history.restore_system(self.manifest["system"][len(had):], self.tdir, first=[c.undo] if c.undo else [],
                                              then=[c.argv] if c.rerun_on_restore else [])
            if problems:
                self.warnings.append(f"{plan.title}: {describe(c)} failed ({why}) and not everything could be taken back: "
                                     + "; ".join(problems))
            else:
                self.manifest["system"] = had
                self.changed -= len(done)
                self.warnings.append(f"{plan.title}: {describe(c)} failed ({why}). Your previous files are back in place.")
            return

    # ----------------------------------------------------------- commands
    def note_command(self, a: Command) -> None:
        base = {"label": describe(a), "optional": a.optional}
        if a.undo:
            self.manifest["commands"].append({**base, "argv": a.undo, "when": "undo"})
        if a.rerun_on_restore:
            self.manifest["commands"].append({**base, "argv": a.argv, "when": "reload"})

    def commands(self, acts: list[Command]) -> None:
        todo = []
        for a in acts:
            if a.only_if_changed and not any(os.path.realpath(os.path.expanduser(str(p))) in self.changed_paths
                                             for p in a.only_if_changed):
                log.debug("skipped %s: none of its files changed", describe(a))
                continue
            todo.append(a)
            self.note_command(a)
        if todo and self.changed:
            self.save(history.COMMANDS)
        self.manifest["commands"] = [c for c in self.manifest["commands"] if privileged.is_privileged(c["argv"])]
        for a in todo:
            self.step(describe(a))
            res = runner.run(a.argv, timeout=a.timeout, quiet=a.optional)
            self.ran += 1
            if res.ok or a.rerun_on_restore:
                self.note_command(a)
            if not res.ok and res.code != 127 and not a.optional:
                self.warnings.append(f"{describe(a)}: {(res.err or res.out).strip()[:200]}")
