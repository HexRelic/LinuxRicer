"""Engine: everything the app, the command line and the timer can do to your desktop.

Each operation takes the lock, so two LinuxRicer processes never change
things at the same time, and keeps the record of what is applied in step.

An apply has a second half, settle(): a moment later it looks again, puts
back what another program undid right away, asks the targets for problems
that show only in the running program, and says which apps need a restart.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Callable

from .. import modules as M
from ..core import actions, history, lock, runner
from ..core.env import Environment
from ..core.executor import ApplyResult, Executor
from ..core.log import log
from ..core.settings import Settings
from ..core.state import Rice
from . import drift, planner, snapshot
from .look import Looks
from .targets import Targets

AUTO_KEEP = 6  # automatic light/dark switches kept in the history


@dataclass
class Outcome:
    result: ApplyResult
    plans: list[actions.Plan] = field(default_factory=list)
    earlier: frozenset[str] = frozenset()  # what already differed and is not part of this apply: not ours to touch

    @property
    def restart(self) -> list[str]:
        """Running apps that will show the new look only after a restart."""
        names: list[str] = []
        running: set[str] | None = None
        for p in self.plans:
            m = M.get(p.module_id)
            if m is None or not m.restart or not any(drift.real(a.path) in self.result.changed_files for a in p.files):
                continue
            running = runner.my_processes() if running is None else running
            names += [n for proc, n in m.restart.items() if proc[:15] in running and n not in names]
        return names


@dataclass
class Settled:
    repaired: list[drift.Drift] = field(default_factory=list)
    left: list[drift.Drift] = field(default_factory=list)  # changed again after being put back
    problems: list[str] = field(default_factory=list)


class Engine:
    # When to look again after an apply (seconds from one look to the next). Two calm looks in a row end it.
    LOOKS = (0.7, 1.3, 2.0, 2.5)

    def __init__(self, settings: Settings | None = None, sleep: Callable[[float], None] = time.sleep):
        self.settings = settings or Settings()
        self.targets = Targets()
        self.record = drift.Record()
        self.looks = Looks(self.record)
        self._sleep = sleep

    # --------------------------------------------------------------- apply
    def apply(self, plans: list[actions.Plan], title: str, rice: Rice, env: Environment,
              progress: Callable[[float, str], None] | None = None, kind: str = "change", whole: bool = False) -> Outcome:
        """Carry out plans made by the planner. Raises lock.Busy or
        executor.Refused when nothing was changed. ``whole``: the desktop now
        wears this rice, not just some parts of it."""
        plans = planner.one_owner(plans)
        with lock.exclusive(title, wait=60):
            self.record.reload()
            before = self.record.before(plans)
            earlier = frozenset(d.key for d in self.record.check(env, self.settings) if d.key not in before[d.kind])
            # say nothing about these until they are done: a crash in between must not make the new look seem wrong
            self.record.forget(before)
            try:
                res = Executor(self.settings.get("backups"), self.settings.get("allow_system")).apply(
                    plans, title, progress, kind, before)
            except Exception:
                self.record.put_back(before)
                raise
            self.record.remember(plans, rice, res, before)
            self.looks.applied(res.txn_id, rice, plans, whole)
            history.prune(int(self.settings.get("backup_keep")))
            history.prune(AUTO_KEEP, "auto")
        return Outcome(res, plans, earlier)

    def settle(self, out: Outcome, env: Environment) -> Settled:
        """Call it after apply(), away from anything that should stay responsive: it takes a few seconds."""
        done = Settled()
        if actions.settings_isolated() and not out.result.files:
            return done
        calm = 0
        for i, pause in enumerate(self.LOOKS):
            self._sleep(pause)
            with lock.exclusive("checking the last apply", wait=60):
                self.record.reload()
                txn = history.get(out.result.txn_id) if out.result.txn_id else None
                if out.result.txn_id and (txn is None or txn.restored):
                    return done  # undone in the meantime
                bad = [d for d in self.record.check(env, self.settings) if d.key not in out.earlier]
                if not bad:
                    calm += 1
                    if calm == 2:
                        break
                    continue
                calm = 0
                if i == len(self.LOOKS) - 1:
                    done.left = bad
                    break
                log.info("putting back %s", ", ".join(d.text for d in bad))
                self._put_back(bad, txn, env)
                done.repaired += [d for d in bad if d not in done.repaired]
        done.repaired = [d for d in done.repaired if d.key not in {x.key for x in done.left}]
        for p in out.plans:
            m = M.get(p.module_id)
            if m is not None:
                try:
                    done.problems += m.check(env)
                except Exception:  # noqa: BLE001 - a failed check is not a failed apply
                    log.exception("checking %s failed", m.id)
        return done

    def _put_back(self, bad: list[drift.Drift], txn: history.Transaction | None, env: Environment) -> None:
        """Write things again as part of the change they belong to, so that one undo still undoes all of it."""
        wanted = {d.key: self.record.d["settings"][d.key]["value"] for d in bad if d.kind == "settings"}
        res = Executor(False, False).apply(self.record.repair_plans(bad, env, self.settings), "Put back", kind="repair")
        fix = history.get(res.txn_id) if res.txn_id else None
        if fix is None:
            return
        self.record.d["files"].update({p: {**self.record.d["files"][p], "sha": s} for p, s in res.files.items()
                                       if p in self.record.d["files"]})
        self.record.save()
        if txn is not None:
            have = {drift.manifest_ident(s) for s in txn.settings}
            # not touched by the apply itself, so what we wanted is also what was there before
            more = [{**s, "old": wanted[k], "unset": False} for s in fix.settings
                    if (k := drift.manifest_ident(s)) in wanted and k not in have]
            history.edit(txn, settings=txn.settings + more,
                         files=[{**f, "new_sha": res.files.get(f["path"], f.get("new_sha"))} for f in txn.files])
        history.delete(fix)

    # ------------------------------------------------------ check and repair
    def check(self, env: Environment) -> list[drift.Drift] | None:
        """What other programs, or you, changed since it was applied. None:
        something is being changed right now, so there is no answer yet."""
        try:
            with lock.exclusive("checking", wait=2):
                self.record.reload()
                return self.record.check(env, self.settings)
        except lock.Busy:
            return None

    def repair(self, drifts: list[drift.Drift], env: Environment, automatic: bool = False) -> Outcome | None:
        """Put things back, as a change of its own. Automatic repairs give up
        on something that keeps coming back (see drift.MAX_AUTO)."""
        with lock.exclusive("repairing", wait=60):
            self.record.reload()
            if automatic:
                drifts = [d for d in drifts if not self.record.comes_back(d)]
            plans = self.record.repair_plans(drifts, env, self.settings, never_made=True)
            if not plans:
                return None
            n = len(drifts)
            # undoing a repair means you want it as it was: then the record forgets these
            forget = {k: {d.key: None for d in drifts if d.kind == k} for k in drift.SECTIONS}
            fresh = self.record.adopt(drifts, plans)
            forget["files"].update(dict.fromkeys(fresh))
            res = Executor(self.settings.get("backups"), False).apply(
                plans, f"Put back {n} change{'s' if n != 1 else ''}", record=forget)
            for path, now in res.files.items():
                if path in self.record.d["files"]:
                    self.record.d["files"][path]["sha"] = now
            for path in fresh:
                if path not in res.files:
                    del self.record.d["files"][path]
            self.record.count_repair(drifts)
            self.looks.note(res.txn_id, self.looks.now, self.looks.now)
        return Outcome(res, plans)

    def keep(self, drifts: list[drift.Drift]) -> None:
        with lock.exclusive("updating the record", wait=10):
            self.record.reload()
            self.record.accept(drifts)

    # ---------------------------------------------------------- undo, snapshots
    def undo(self, txn: history.Transaction) -> list[str]:
        with lock.exclusive(f"undoing {txn.title}", wait=60):
            self.record.reload()
            warnings = history.restore(txn)
            self.record.put_back(txn.record)
            self.looks.undone(txn)
        return warnings

    def settle_undo(self, txn: history.Transaction) -> list[str]:
        """Restoring one setting can make another program change a second one
        (accent colour, then GTK theme): look again, and set it once more."""
        if all(s.get("kind") == "app" for s in txn.settings) or actions.settings_isolated():
            return []
        first = {}
        for s in reversed([s for s in txn.settings if s.get("kind") != "app"]):  # a key set twice goes back to its first old value
            first[drift.manifest_ident(s)] = s

        def off() -> list[dict]:
            es = list(first.values())
            return [e for e, live in zip(es, drift.live_settings(es)) if not drift.is_same(live, e.get("old"))]
        self._sleep(self.LOOKS[1])
        with lock.exclusive("checking the undo", wait=60):
            if off():
                history.write_settings(off())
        self._sleep(self.LOOKS[1])
        return [f"{e.get('key') or e.get('prop')} is set by another program" for e in off() if e.get("old") is not None]

    def snapshot(self, rice: Rice, env: Environment, title: str = "Session snapshot", force: bool = False):
        with lock.exclusive("saving a snapshot", wait=60):
            txn = snapshot.take(env, rice, self.settings, title=title, force=force)
            if txn is not None:
                self.looks.note(txn.id, self.looks.now, self.looks.now)
            snapshot.prune(int(self.settings.get("snapshot_keep")))
            return txn

    def rollback(self, target: history.Transaction, rice: Rice, env: Environment) -> list[str]:
        with lock.exclusive(f"rolling back to {target.title}", wait=60):
            was, (_before, back) = self.looks.now, self.looks.of(target)
            warnings = snapshot.rollback(env, rice, target, self.settings)
            self.record.clear()
            saved = next(iter(snapshot.list_snapshots()), None)  # the copy the rollback made of today's setup
            if saved is not None and saved.id != target.id:
                self.looks.note(saved.id, was, was)
            if back is not None:
                self.looks.set(back)
        return warnings

    # ------------------------------------------------------------ recovery
    def recover(self, interactive: bool = True) -> list[history.Recovered]:
        """Deal with an apply that was cut short. If the lock is taken, the
        apply is still running and there is nothing to recover."""
        try:
            with lock.exclusive("recovering", wait=1):
                got = history.recover(interactive)
                self.record.reload()
                for r in got:
                    if not r.finished:
                        self.record.put_back(r.txn.record)
                return got
        except lock.Busy:
            return []
