"""Engine tests: what happens when things go wrong. Same isolation as test_core.py."""

import ast
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _isolated import TMP_HOME  # noqa: E402 - first: a throw-away HOME, no desktop session

from linuxricer import modules as M  # noqa: E402
from linuxricer.core import actions, desktop, dsettings, executor, fsutil, history, lock, paths, privileged, runner, store, wallgen  # noqa: E402
from linuxricer.core import env as E  # noqa: E402
from linuxricer.core.actions import Command, FileWrite, GSet, Plan, SystemFile  # noqa: E402
from linuxricer.core.schemes import by_name  # noqa: E402
from linuxricer.core.settings import Settings  # noqa: E402
from linuxricer.core.state import BUILTIN_RICES, Rice  # noqa: E402
from linuxricer.engine import daynight, drift, look, planner, snapshot  # noqa: E402
from linuxricer.engine.session import Engine  # noqa: E402
from linuxricer.engine.targets import FILE as TARGETS_FILE  # noqa: E402
from linuxricer.engine.targets import Targets  # noqa: E402
from linuxricer.modules.base import Detection  # noqa: E402

H = Path(TMP_HOME)
ROOT = Path(__file__).resolve().parent.parent
ENV = E.Environment()
OK = runner.Result(True, 0, "", "")


def rice(palette="Nord") -> Rice:
    r = Rice()
    r.set_palette(by_name(palette))
    return r


def fresh() -> Path:
    """An empty folder in the test HOME, and no backups or records from other tests."""
    paths.ensure_app_dirs()
    for t in history.list_transactions():
        history.delete(t)
    for f in (drift.FILE, look.FILE, TARGETS_FILE, paths.RICE_FILE, daynight.STATE):
        for p in (f, f.with_name(f.name + ".bak")):
            p.unlink(missing_ok=True)
    for f in daynight.units():
        f.unlink(missing_ok=True)
    return Path(tempfile.mkdtemp(prefix="eng-", dir=H))


def session_allowed():
    """Let settings and commands through (each test replaces what they would reach)."""
    return mock.patch.object(actions, "settings_isolated", lambda: None)


class TestLayers(unittest.TestCase):
    """ui -> engine -> modules -> core, and no GTK below the window."""
    ORDER = {"core": 0, "modules": 1, "engine": 2, "preview": 2, "ui": 3}

    def test_imports_only_go_down(self):
        for p in (ROOT / "linuxricer").rglob("*.py"):
            rel = p.relative_to(ROOT / "linuxricer")
            if len(rel.parts) < 2:
                continue
            layer = rel.parts[0]
            for n in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
                if not isinstance(n, ast.ImportFrom):
                    continue
                if n.level:
                    base = list(rel.parts[:-1])[:len(rel.parts) - n.level]
                    for target in ([[*base, *n.module.split(".")]] if n.module else [[*base, a.name] for a in n.names]):
                        if target and target[0] in self.ORDER:
                            self.assertLessEqual(self.ORDER[target[0]], self.ORDER[layer], f"{rel}:{n.lineno}")
                elif n.module == "gi.repository" and layer in ("modules", "engine"):
                    self.assertFalse({"Gtk", "Adw"} & {a.name for a in n.names}, f"{rel}:{n.lineno}")

    def test_every_command_can_be_dealt_with_by_undo(self):
        """A command is a reload, has an undo, or says what it leaves behind."""
        for layer in ("core", "modules", "engine"):
            for p in (ROOT / "linuxricer" / layer).glob("*.py"):
                for n in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
                    if not (isinstance(n, ast.Call) and getattr(n.func, "attr", getattr(n.func, "id", "")) == "Command"):
                        continue
                    kw = {k.arg: k.value for k in n.keywords}
                    once = isinstance(kw.get("rerun_on_restore"), ast.Constant) and kw["rerun_on_restore"].value is False
                    self.assertTrue(not once or "undo" in kw or "keeps" in kw, f"{p.name}:{n.lineno}")


class TestStore(unittest.TestCase):
    def setUp(self):
        self.d = fresh()
        self.f = self.d / "state.json"
        store.take_notices()

    def test_damaged_file_comes_back_from_the_last_good_copy(self):
        store.save(self.f, {"v": 1})
        store.save(self.f, {"v": 2})
        for broken in (b"", b'{"v": 3', b"\x00" * 40, b"[1]"):
            with self.subTest(broken=broken):
                self.f.write_bytes(broken)
                self.assertEqual(store.load(self.f, what="The test file"), {"v": 1})
                self.assertEqual(json.loads(self.f.read_text()), {"v": 1})
                self.assertIn("The test file was damaged", store.take_notices()[0])
        self.assertTrue(any(b'{"v": 3' == p.read_bytes() for p in self.d.glob("state.json.damaged-*")) or
                        len(list(self.d.glob("*.damaged-*"))) >= 1, "the broken file is kept")

    def test_a_damaged_file_never_becomes_the_good_copy(self):
        store.save(self.f, {"v": 1})
        store.save(self.f, {"v": 2})
        self.f.write_text("{broken")
        store.save(self.f, {"v": 3})
        self.assertEqual(json.loads((self.d / "state.json.bak").read_text()), {"v": 1})

    def test_no_file_and_no_copy(self):
        self.assertIsNone(store.load(self.f))
        self.f.write_text("nope")
        self.assertIsNone(store.load(self.f))
        self.assertIn("starts fresh", store.take_notices()[0])
        self.assertEqual(store.take_notices(), [])

    def test_symlinked_state_stays_a_symlink(self):
        real = self.d / "dotfiles.json"
        real.write_text('{"v": 1}')
        self.f.symlink_to(real)
        store.save(self.f, {"v": 2})
        self.assertTrue(self.f.is_symlink())
        self.assertEqual(json.loads(real.read_text()), {"v": 2})

    def test_a_damaged_rice_is_not_a_first_run(self):
        """Taken for one, your rice would be replaced by the defaults."""
        r = rice("Dracula")
        r.save()
        r.name = "Mine"
        r.save()
        paths.RICE_FILE.write_text('{"format": "linuxricer-rice", "pal')
        again = Rice()
        self.assertTrue(again.load())
        self.assertEqual(again.palette.name, "Dracula")


class TestLock(unittest.TestCase):
    HOLD = ("import sys, time; sys.path.insert(0, {root!r}); from linuxricer.core import lock\n"
            "with lock.exclusive('the other one'):\n    print('in', flush=True); time.sleep(30)")

    def _other(self):
        p = subprocess.Popen([sys.executable, "-c", self.HOLD.format(root=str(ROOT))], stdout=subprocess.PIPE, text=True)
        self.addCleanup(lambda: (p.kill(), p.wait(), p.stdout.close()))
        self.assertEqual(p.stdout.readline(), "in\n")
        return p

    def test_a_second_process_waits_then_says_who_is_busy(self):
        self._other()
        with self.assertRaisesRegex(lock.Busy, "the other one"):
            with lock.exclusive("me", wait=0.2):
                self.fail("two processes in at once")

    def test_a_crash_frees_the_lock(self):
        p = self._other()
        p.kill()
        p.wait()
        with lock.exclusive("me", wait=2):
            with lock.exclusive("me again", wait=0):  # the same thread goes straight through
                pass

    def test_timer_leaves_the_switch_for_later_when_the_app_is_busy(self):
        fresh()
        rice().save()
        daynight.save({**daynight.DEFAULT_STATE, "enabled": True, "light_at": "00:00", "dark_at": "00:00",
                       "light": by_name("Catppuccin Latte").to_dict(), "dark": by_name("Nord").to_dict()})
        for there in (True, False):
            with mock.patch.object(daynight, "apply_mode", side_effect=lock.Busy("busy")) as switch, mock.patch.object(daynight.E, "join_session", return_value=there):
                self.assertEqual(daynight.run_scheduled(), 0)
            self.assertEqual(switch.called, there, "without a desktop there is nothing to switch, and nothing to remember")
            self.assertEqual(daynight.load()["last"], "", "the next run tries again")

    def test_the_timer_finds_the_desktop_it_runs_on(self):
        proc = Path(tempfile.mkdtemp(prefix="lr-proc-"))
        now = "XDG_CURRENT_DESKTOP=XFCE\0DISPLAY=:0\0SECRET=x\0"
        for pid, text in (("10", "XDG_CURRENT_DESKTOP=GNOME\0WAYLAND_DISPLAY=wayland-0\0XDG_SESSION_TYPE=wayland\0"),  # a tmux of yesterday
                          ("11", now), ("12", now + "XDG_SESSION_TYPE=x11\0XAUTHORITY=/x\0"), ("13", "HOME=/x\0"), ("self", now)):
            (proc / pid).mkdir()
            (proc / pid / "environ").write_text(text)
        with mock.patch.dict(os.environ, {"DISPLAY": ":0"}, clear=True):
            self.assertTrue(E.join_session(proc))
            self.assertEqual(dict(os.environ), {"XDG_CURRENT_DESKTOP": "XFCE", "DISPLAY": ":0", "XDG_SESSION_TYPE": "x11", "XAUTHORITY": "/x"})
            self.assertEqual(E.session().desktop, "xfce")
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertFalse(E.join_session(proc / "13"))
        self.assertIn("KillMode=process\n", daynight.units()[daynight.UNIT_DIR / daynight.SERVICE], "or Conky and the snow end with the service")


class TestTicks(unittest.TestCase):
    """Which targets are themed belongs to the machine, not to the rice."""

    def setUp(self):
        fresh()

    def test_a_rice_file_cannot_tick_targets(self):
        r = Rice()
        r.load_dict({**BUILTIN_RICES[0], "modules": {"grub": {"_on": True}, "kitty": {"_on": False, "x": 1}}}, trusted=False)
        self.assertEqual(r.modules, {"grub": {}, "kitty": {"x": 1}})
        self.assertNotIn("_on", json.dumps(r.to_dict(portable=True)))

    def test_ticks_survive_loading_a_preset(self):
        t = Targets()
        t.set({M.get("firefox"): False, M.get("conky"): True})
        rice("Dracula").save()
        t = Targets()
        self.assertFalse(t.on(M.get("firefox")))
        self.assertTrue(t.on(M.get("conky")))
        self.assertTrue(t.on(M.get("kitty")), "never asked: the target's default")

    def test_ticks_of_an_older_rice_file_are_taken_over(self):
        old = rice().to_dict()
        old["modules"] = {"firefox": {"_on": False}, "grub": {"_on": True}}
        paths.RICE_FILE.write_text(json.dumps(old))
        t = Targets()
        self.assertFalse(t.on(M.get("firefox")))
        self.assertFalse(t.on(M.get("grub")))
        r = Rice()
        r.load()
        r.save()  # as the app does; the rice file no longer has them
        self.assertNotIn("_on", paths.RICE_FILE.read_text())
        self.assertFalse(Targets().on(M.get("firefox")), "still off at the second start")

    def test_boot_targets_are_never_remembered(self):
        for mid in ("grub", "plymouth"):
            m = M.get(mid)
            t = Targets()
            t.set({m: True})
            TARGETS_FILE.write_text(json.dumps({"on": {mid: True}}))
            self.assertFalse(Targets().on(m), mid)
            self.assertTrue(m.boot and m.needs_admin)
            self.assertFalse(m.rice_default)


class TestOneOwner(unittest.TestCase):
    def test_the_more_specific_target_decides_and_says_so(self):
        r = rice()
        r.desktop["gtk_theme"] = "Some-Theme"
        with mock.patch.object(E, "has_key", lambda *_a: True):
            got = planner.build(["gtk_colors", "gtk_theme", "@appearance"], r, ENV)
        acts = [a for p in got.plans for a in p.actions]
        self.assertEqual([a.value for a in acts if isinstance(a, GSet) and a.key == "gtk-theme"], ["'LinuxRicer'"])
        self.assertEqual(sum(isinstance(a, GSet) and a.key == "color-scheme" for a in acts), 1)
        self.assertEqual(sum(isinstance(a, FileWrite) and a.path.parts[-2:] == ("gtk-4.0", "gtk.css") and a.part == "colors"
                             for a in acts), 1)
        self.assertEqual(actions.conflicts(acts), [])
        self.assertTrue(any("“LinuxRicer”, not the “Some-Theme”" in n for n in got.notes), got.notes)

    def test_different_parts_of_one_file_are_not_a_conflict(self):
        f = H / "shared"
        plans = planner.one_owner([Plan("a", [FileWrite(f, lambda o: "a")]), Plan("b", [FileWrite(f, lambda o: "b")])])
        self.assertEqual([len(p.actions) for p in plans], [1, 1])

    def test_the_executor_reports_what_slipped_through(self):
        f = fresh() / "x"
        res = executor.Executor().apply([Plan("a", [FileWrite(f, "1")]), Plan("b", [FileWrite(f, "2")])], "clash")
        self.assertIn("decided twice", res.warnings[0])
        self.assertEqual(f.read_text(), "2")


class TestInterrupted(unittest.TestCase):
    """An apply that a crash or power cut stopped, at every step."""

    def setUp(self):
        self.d = fresh()
        self.a, self.b, self.new = self.d / "a", self.d / "b", self.d / "new"
        self.a.write_text("old a")
        self.b.write_text("old b")

    def _plan(self, *more):
        return Plan("t", [FileWrite(self.a, "A"), FileWrite(self.b, "B"), FileWrite(self.new, "N"), *more], module_id="kitty")

    def _state(self):
        return [p.read_text() if p.exists() else None for p in (self.a, self.b, self.new)]

    def test_between_two_files(self):
        real, n = fsutil.commit_staged, []

        def crash(tmp, target):
            if n:
                raise KeyboardInterrupt  # nothing in the executor handles it, as in a real crash
            n.append(real(tmp, target))
        with mock.patch.object(fsutil, "commit_staged", crash), mock.patch.object(fsutil, "discard_staged", lambda _t: None):
            with self.assertRaises(KeyboardInterrupt):
                executor.Executor().apply([self._plan()], "cut")
        self.assertEqual(self._state(), ["A", "old b", None])
        self.assertTrue(list(self.d.glob(".*.lrtmp")), "the crash left temp files")
        got = Engine(Settings()).recover()
        self.assertEqual([(r.finished, r.warnings) for r in got], [(False, [])])
        self.assertEqual(self._state(), ["old a", "old b", None])
        self.assertEqual(list(self.d.glob(".*.lrtmp")), [])
        self.assertEqual(Engine(Settings()).recover(), [], "once is enough")

    def test_before_anything_was_replaced(self):
        def crash(*_a):
            raise KeyboardInterrupt
        with mock.patch.object(fsutil, "fsync_all", crash), mock.patch.object(fsutil, "discard_staged", lambda _t: None):
            with self.assertRaises(KeyboardInterrupt):
                executor.Executor().apply([self._plan()], "cut")
        self.assertEqual(len(list(self.d.glob(".*.lrtmp"))), 3)
        self.assertEqual([r.unchanged for r in Engine(Settings()).recover()], [True], "nothing had changed: nothing to report")
        self.assertEqual(list(self.d.glob(".*.lrtmp")), [])
        self.assertEqual((self._state(), history.list_transactions()), (["old a", "old b", None], []))

    def test_in_the_middle_of_the_settings(self):
        db = {"/x/a": "1", "/x/b": "2"}

        def write(ops, before):
            before([dsettings.Change(db[k], True) for k, _v in ops])
            db[ops[0][0]] = ops[0][1]
            raise KeyboardInterrupt
        plan = self._plan(actions.DconfWrite("/x/a", "10"), actions.DconfWrite("/x/b", "20"))
        with session_allowed(), mock.patch.object(dsettings, "dconf_write", write), self.assertRaises(KeyboardInterrupt):
            executor.Executor().apply([plan], "cut")
        self.assertEqual(db, {"/x/a": "10", "/x/b": "2"})

        def restore(ops):
            db.update(ops)
            return [dsettings.Change(None, True) for _ in ops]
        with session_allowed(), mock.patch.object(dsettings, "dconf_write", restore):
            Engine(Settings()).recover()
        self.assertEqual(db, {"/x/a": "1", "/x/b": "2"})
        self.assertEqual(self._state(), ["old a", "old b", None])

    def test_only_the_reloads_were_missing(self):
        def crash(*_a, **_k):
            raise KeyboardInterrupt
        plan = self._plan(Command(["reload-me"]), Command(["once"], rerun_on_restore=False, keeps="x"))
        with session_allowed(), mock.patch.object(runner, "run", crash), self.assertRaises(KeyboardInterrupt):
            executor.Executor().apply([plan], "cut")
        ran = []
        with session_allowed(), mock.patch.object(runner, "run", lambda argv, **_k: ran.append(argv) or OK):
            got = Engine(Settings()).recover()
        self.assertTrue(got[0].finished)
        self.assertEqual(ran, [["reload-me"]])
        self.assertEqual(self._state(), ["A", "B", "N"])
        self.assertEqual(history.restore(history.list_transactions()[0])[:1], ["Settings were not restored: " +
                                                                               str(actions.settings_isolated())])
        self.assertEqual(self._state(), ["old a", "old b", None], "and it can still be undone")

    def test_not_while_the_apply_is_still_running(self):
        executor.Executor().apply([self._plan()], "x")
        history.edit(history.list_transactions()[0], state=history.FILES)
        other = TestLock("test_a_crash_frees_the_lock")
        p = other._other()
        try:
            self.assertEqual(Engine(Settings()).recover(), [])
        finally:
            p.kill()
            other.doCleanups()
        self.assertEqual(self._state(), ["A", "B", "N"])

    def test_the_timer_never_asks_for_a_password(self):
        executor.Executor().apply([self._plan()], "x")
        history.edit(history.list_transactions()[0], state=history.SYSTEM, system=[{"path": "/etc/default/grub", "existed": True}])
        self.assertEqual(Engine(Settings()).recover(interactive=False), [])


class TestKilled(unittest.TestCase):
    """The same with a real SIGKILL, in a process of its own."""
    CHILD = """
import os, signal, sys
sys.path.insert(0, {root!r})
from linuxricer.core import fsutil
from linuxricer.core.actions import FileWrite, Plan
from linuxricer.core.env import Environment
from linuxricer.core.settings import Settings
from linuxricer.core.state import Rice
from linuxricer.engine.session import Engine
what, at, version = sys.argv[1], int(sys.argv[2]), sys.argv[3]
eng, real, n = Engine(Settings()), getattr(fsutil, what), [0]
def deadly(*a, **k):
    if n[0] == at:
        os.kill(os.getpid(), signal.SIGKILL)
    n[0] += 1
    return real(*a, **k)
setattr(fsutil, what, deadly)
d = os.environ["HOME"] + "/killed"
eng.apply([Plan("t", [FileWrite(f"{{d}}/{{i}}", version * (i + 1)) for i in range(40)], module_id="kitty")], "t", Rice(), Environment())
"""

    def _run(self, what, at, version):
        return subprocess.run([sys.executable, "-c", self.CHILD.format(root=str(ROOT)), what, str(at), version],
                              capture_output=True, timeout=60).returncode

    def test_every_file_is_old_or_every_file_is_new(self):
        fresh()
        d = H / "killed"
        state = lambda: {p.name: p.read_text() for p in d.iterdir()}  # noqa: E731 - hidden temp files too
        want = lambda v: {str(i): v * (i + 1) for i in range(40)}  # noqa: E731
        self.assertEqual(self._run("commit_staged", 999, "a"), 0)
        self.assertEqual(state(), want("a"))
        for what, at in (("commit_staged", 0), ("commit_staged", 1), ("commit_staged", 23), ("commit_staged", 39),
                         ("fsync_all", 0), ("write_durable", 0), ("write_durable", 1), ("write_durable", 2)):
            with self.subTest(what=what, at=at):
                self.assertEqual(self._run(what, at, "b"), -9)
                eng = Engine(Settings())
                eng.recover()
                now = state()
                self.assertIn(now, (want("a"), want("b")))
                self.assertEqual(eng.check(ENV), [], "and the app doesn't take it for a problem")
                if now == want("b"):
                    self.assertEqual(self._run("commit_staged", 999, "a"), 0)


class TestBackupsProtectYou(unittest.TestCase):
    def setUp(self):
        self.d = fresh()
        self.f = self.d / "f"
        self.f.write_text("mine")

    def _apply(self, *acts):
        res = executor.Executor().apply([Plan("t", [FileWrite(self.f, "theirs"), *acts])], "t")
        return history.get(res.txn_id)

    def test_a_damaged_copy_never_replaces_a_working_file(self):
        t = self._apply()
        (t.dir / "files" / t.files[0]["backup"]).write_text("garbage")
        self.assertIn("damaged", history.restore(t)[0])
        self.assertEqual(self.f.read_text(), "theirs")

    def test_full_disk_changes_nothing(self):
        usage = mock.Mock(free=1024)
        with mock.patch.object(executor.shutil, "disk_usage", lambda _p: usage), \
                self.assertRaisesRegex(executor.Refused, "Nothing was changed"):
            self._apply()
        self.assertEqual(self.f.read_text(), "mine")
        self.assertEqual(history.list_transactions(), [])

    def test_undo_runs_backwards_and_reports_failures(self):
        ran = []

        def run(argv, **_k):
            ran.append((argv[0], self.f.read_text()))
            return runner.Result(argv[0] != "reload", 1, "", "it broke")
        with session_allowed(), mock.patch.object(runner, "run", run):
            t = self._apply(Command(["one"], rerun_on_restore=False, undo=["un-one"]),
                            Command(["two"], rerun_on_restore=False, undo=["un-two"]), Command(["reload"], "Reload it"))
            ran.clear()
            warnings = history.restore(t)
        self.assertEqual(ran, [("un-two", "theirs"), ("un-one", "theirs"), ("reload", "mine")])
        self.assertEqual(warnings, ["Reload it: it broke"])

    def test_manifests_of_older_versions_still_work(self):
        t = self._apply()
        m = json.loads((t.dir / "manifest.json").read_text())
        for k in ("commands", "state", "record", "kind"):
            del m[k]
        m["reload"] = [["old-style"]]
        (t.dir / "manifest.json").write_text(json.dumps(m))
        ran = []
        with session_allowed(), mock.patch.object(runner, "run", lambda argv, **_k: ran.append(argv) or OK):
            self.assertEqual(Engine(Settings()).recover(), [], "no state means it was finished")
            self.assertEqual(history.restore(history.get(t.id)), [])
        self.assertEqual((self.f.read_text(), ran), ("mine", [["old-style"]]))


class FakeRoot:
    """Stands in for pkexec: a folder that plays the root filesystem."""

    def __init__(self, test, fail=()):
        self.root, self.calls, self.fail, self.meddle = Path(tempfile.mkdtemp(prefix="lr-root-")), [], fail, None
        real_read, real_exists = fsutil.read_bytes, os.path.lexists
        inside = lambda p: self.root / str(p).lstrip("/") if privileged.file_allowed(str(p)) else p  # noqa: E731
        for p in (mock.patch.object(privileged, "_as_root", self.run),
                  mock.patch.object(fsutil, "read_bytes", lambda p: real_read(Path(inside(p)))),
                  mock.patch.object(os.path, "lexists", lambda p: real_exists(inside(p))),
                  session_allowed()):
            p.start()
            test.addCleanup(p.stop)

    def run(self, argv, _timeout):
        """Runs the real script, with every path moved into the folder and every command replaced."""
        assert argv[:4] == ["sh", "-c", privileged.SCRIPT, "linuxricer"], argv
        args, i, steps = argv[4:], 0, []
        while i < len(args):
            n = {"put": 4, "rm": 2}.get(args[i]) or 2 + int(args[i + 1])
            steps.append(args[i:i + n])
            i += n
        self.calls.append([" ".join(st[2:]) if st[0] in ("run", "try") else f"{st[0]} {st[1]}" for st in steps])
        if len(self.calls) in self.fail:
            return runner.Result(False, 126, "", "Request dismissed")
        if self.meddle:
            self.meddle(steps)
        out = []
        for st in steps:
            out += [st[0], "1", "false" if " ".join(st[2:]) in self.fail else "true"] if st[0] in ("run", "try") else [st[0], str(self.root / st[1].lstrip("/")), *st[2:]]
        got = subprocess.run([*argv[:4], *out], capture_output=True, text=True, timeout=30)
        return runner.Result(got.returncode == 0, got.returncode, got.stdout, got.stderr)

    def text(self, path):
        p = self.root / path.lstrip("/")
        return p.read_text() if p.is_file() else None


class TestBootFiles(unittest.TestCase):
    """GRUB is where a mistake costs the most."""
    THEME, DEFAULT = "/boot/grub/themes/LinuxRicer", "/etc/default/grub"

    def setUp(self):
        fresh()

    def _root(self, fail=()):
        r = FakeRoot(self, fail)
        (r.root / "etc/default").mkdir(parents=True)
        (r.root / "etc/default/grub").write_text("GRUB_TIMEOUT=5\n")
        return r

    def _plan(self):
        return Plan("GRUB theme", [SystemFile(f"{self.THEME}/theme.txt", "theme"), SystemFile(f"{self.THEME}/background.png", b"\x89PNG"),
                                   SystemFile(self.DEFAULT, "GRUB_TIMEOUT=5\nGRUB_THEME=x\n"),
                                   Command(["pkexec", "update-grub"], "Regenerate the GRUB menu", critical=True)], module_id="grub")

    def test_one_password_and_undo(self):
        r = self._root()
        res = executor.Executor(allow_system=True).apply([self._plan()], "grub")
        put = [f"put {self.THEME}/theme.txt", f"put {self.THEME}/background.png", f"put {self.DEFAULT}"]
        self.assertEqual(r.calls, [[*put, "update-grub"]], "everything with one password")
        self.assertEqual((res.warnings, r.text(self.DEFAULT)), ([], "GRUB_TIMEOUT=5\nGRUB_THEME=x\n"))
        r.calls.clear()
        self.assertTrue(executor.Executor(allow_system=True).apply([self._plan()], "again").txn_id is None)
        self.assertEqual(r.calls, [], "nothing to do: no password")
        self.assertEqual(history.restore(history.get(res.txn_id)), [])
        self.assertEqual(r.calls, [[f"put {self.DEFAULT}", f"rm {self.THEME}/background.png", f"rm {self.THEME}/theme.txt", "update-grub"]],
                         "switched off first, then removed")
        self.assertEqual((r.text(self.DEFAULT), r.text(f"{self.THEME}/theme.txt")), ("GRUB_TIMEOUT=5\n", None))
        self.assertFalse((r.root / self.THEME.lstrip("/")).exists(), "and its empty folder with it")
        self.assertEqual([p for p in Path("/var/tmp").glob("linuxricer.*") if p.stat().st_uid == os.getuid()], [], "the script cleans up")

    def test_a_file_changed_after_the_password_is_not_installed(self):
        r = self._root()
        r.meddle = lambda steps: Path(steps[1][2]).write_bytes(b"something else")
        res = executor.Executor(allow_system=True).apply([self._plan()], "grub")
        self.assertIn("not what LinuxRicer wrote", res.warnings[0])
        self.assertEqual((r.text(self.DEFAULT), r.text(f"{self.THEME}/theme.txt")), ("GRUB_TIMEOUT=5\n", None), "not even the files before it")

    def test_names_are_arguments_and_never_part_of_the_script(self):
        r = self._root()
        with mock.patch.object(privileged, "file_allowed", lambda _p: True):
            for name in ("/etc/$(touch x)", "/etc/a b", "/etc/a'b", "/etc/`id`", "/etc/-n"):
                self.assertEqual(privileged.carry_out([privileged.put(name, b"x")], paths.APP_CACHE), [""], name)
                self.assertEqual(r.text(name), "x")

    def test_off_means_nothing_at_all(self):
        r = self._root()
        res = executor.Executor(allow_system=False).apply([self._plan()], "grub")
        self.assertEqual(r.calls, [], "no update-grub with system changes off")
        self.assertIn("skipped", res.warnings[0])

    def test_cancelling_the_password_leaves_everything_alone(self):
        r = self._root(fail=(1,))
        res = executor.Executor(allow_system=True).apply([self._plan()], "grub")
        self.assertEqual((len(r.calls), r.text(self.DEFAULT), r.text(f"{self.THEME}/theme.txt")), (1, "GRUB_TIMEOUT=5\n", None))
        self.assertIn("stopped before it was switched on (administrator authorisation failed or was cancelled)", res.warnings[0])
        self.assertIsNone(res.txn_id)

    def test_a_failing_update_grub_takes_everything_back(self):
        r = self._root(fail=("update-grub",))
        res = executor.Executor(allow_system=True).apply([self._plan()], "grub")
        self.assertEqual(r.calls[1], [f"put {self.DEFAULT}", f"rm {self.THEME}/background.png", f"rm {self.THEME}/theme.txt", "update-grub"])
        self.assertEqual((r.text(self.DEFAULT), r.text(f"{self.THEME}/theme.txt")), ("GRUB_TIMEOUT=5\n", None))
        self.assertIn("failed", res.warnings[0])

    def test_when_it_works_the_second_time_all_is_well(self):
        r = self._root(fail=("update-grub",))
        r.meddle = lambda _steps: len(r.calls) == 2 and setattr(r, "fail", ())
        res = executor.Executor(allow_system=True).apply([self._plan()], "grub")
        self.assertIn("Your previous files are back in place", res.warnings[0])
        self.assertIsNone(res.txn_id)

    def test_only_known_files_and_commands_reach_root(self):
        r = self._root()
        for path in ("/etc/sudoers", "/etc/default/grub.d/x.cfg", f"{self.THEME}/../../grub.cfg", "/etc/default/grub\n"):
            res = executor.Executor(allow_system=True).apply([Plan("x", [SystemFile(path, "x")])], "x")
            self.assertIn("refused", res.warnings[0], path)
        for argv in (["pkexec", "sh", "-c", "id"], ["pkexec", "update-grub", "--x"], ["sudo", "update-grub"],
                     ["pkexec", "grub-mkconfig", "-o", "/etc/passwd"], ["pkexec", "plymouth-set-default-theme", "-R", "a b"]):
            self.assertIn("refused", privileged.carry_out([privileged.command(argv)], paths.APP_CACHE)[0], argv)
        self.assertEqual(r.calls, [])

    def test_an_edited_manifest_is_no_way_to_root(self):
        r = self._root()
        res = executor.Executor(allow_system=True).apply([self._plan()], "grub")
        t = history.get(res.txn_id)
        evil = dict(t.system[-1], path="/etc/sudoers.d/me")
        history.edit(t, system=[evil], commands=[{"argv": ["pkexec", "bash"], "when": "reload"}])
        r.calls.clear()
        warnings = history.restore(history.get(t.id))
        self.assertEqual(r.calls, [])
        self.assertTrue(warnings and all("refused" in w for w in warnings), warnings)

    def test_programs_come_from_system_folders_only(self):
        evil = fresh() / "update-grub"
        evil.write_text("#!/bin/sh\n")
        evil.chmod(0o755)
        seen = []
        with mock.patch.dict(os.environ, {"PATH": f"{evil.parent}:{os.environ['PATH']}"}), \
                mock.patch.object(runner, "run", lambda argv, **_k: seen.append(argv) or OK):
            privileged._as_root(["rm", "-f", "--"], 1)
            privileged._as_root(["update-grub"], 1)
        self.assertFalse([a for argv in seen for a in argv if a.startswith(str(evil.parent))], seen)

    def test_the_real_plan_uses_only_allowed_files(self):
        with mock.patch("linuxricer.modules.system._grub_dir", lambda: Path("/boot/grub")), \
                mock.patch.object(Path, "is_file", lambda _s: True), \
                mock.patch.object(Path, "read_text", lambda _s, **_k: "GRUB_TIMEOUT=5\n"):
            plan = M.get("grub").build(rice(), ENV)
        files = [a.path for a in plan.actions if isinstance(a, SystemFile)]
        self.assertEqual([p for p in files if not privileged.file_allowed(p)], [])
        self.assertEqual(files[-1], self.DEFAULT, "the file that switches it on comes last")
        cmd, = [a for a in plan.actions if isinstance(a, Command)]
        self.assertTrue(privileged.command_allowed(cmd.argv) and cmd.critical)


class Naps:
    """time.sleep for the engine: runs what "another program" does meanwhile."""

    def __init__(self, *events):
        self.events = list(events)

    def __call__(self, _seconds):
        if self.events:
            (self.events.pop(0) or (lambda: None))()


class TestStillAsApplied(unittest.TestCase):
    def setUp(self):
        fresh()
        (paths.CONFIG / "kitty").mkdir(parents=True, exist_ok=True)
        self.main, self.theme = paths.CONFIG / "kitty/kitty.conf", paths.CONFIG / "kitty/linuxricer.conf"
        self.main.write_text("font_size 11\n")
        self.theme.unlink(missing_ok=True)

    def _apply(self, *events, palette="Nord", **opts):
        eng = Engine(Settings(), sleep=Naps(*events))
        r = rice(palette)
        out = eng.apply(planner.build(["kitty"], r, ENV, eng.settings).plans, "Kitty", r, ENV)
        return eng, out

    def test_your_own_edits_are_fine_a_lost_block_is_not(self):
        eng, _out = self._apply()
        self.main.write_text("font_size 14\n" + self.main.read_text().split("\n", 1)[1])
        self.assertEqual(eng.check(ENV), [])
        self.main.write_text("font_size 14\n")
        self.theme.unlink()
        self.assertEqual({d.name for d in eng.check(ENV)}, {"~/.config/kitty/kitty.conf", "~/.config/kitty/linuxricer.conf"})

    def test_put_back_uses_the_rice_that_was_applied(self):
        eng, _out = self._apply(palette="Dracula")
        want = self.theme.read_text()
        rice("Nord").save()  # you went on editing in the app, without applying
        self.theme.write_text("someone else's\n")
        out = eng.repair(eng.check(ENV), ENV)
        self.assertEqual(self.theme.read_text(), want)
        self.assertEqual(eng.check(ENV), [])
        eng.undo(history.get(out.result.txn_id))
        self.assertEqual(self.theme.read_text(), "someone else's\n")
        self.assertEqual(eng.check(ENV), [], "undoing a repair means you want it that way")

    def test_keep_stops_the_question(self):
        eng, _out = self._apply()
        self.theme.write_text("mine now\n")
        eng.keep(eng.check(ENV))
        self.assertEqual(Engine(Settings()).check(ENV), [])

    def test_undo_brings_the_older_record_back(self):
        eng, _first = self._apply(palette="Dracula")
        eng2, second = self._apply(palette="Nord")
        eng2.undo(history.get(second.result.txn_id))
        self.assertEqual(eng2.check(ENV), [])
        self.theme.write_text("x")
        eng2.repair(eng2.check(ENV), ENV)
        self.assertIn(by_name("Dracula").bg.lower(), self.theme.read_text().lower())

    def test_a_program_that_undoes_it_right_away_is_corrected(self):
        """Open Bar rewriting gtk.css a second after the apply, for example."""
        clobber = lambda: self.main.write_text("# another program\n")  # noqa: E731
        eng, out = self._apply(None, clobber)
        settled = eng.settle(out, ENV)
        self.assertEqual([d.name for d in settled.repaired], ["~/.config/kitty/kitty.conf"])
        self.assertEqual(settled.left, [])
        self.assertIn("include linuxricer.conf", self.main.read_text())
        self.assertEqual(len(history.list_transactions()), 1, "part of the same change")
        self.assertEqual(eng.undo(history.get(out.result.txn_id)), [])
        self.assertEqual(self.main.read_text(), "font_size 11\n")
        self.assertFalse(self.theme.exists())

    def test_one_that_never_gives_up_is_reported(self):
        clobber = lambda: self.main.write_text("# another program\n")  # noqa: E731
        eng, out = self._apply(*[clobber] * 9)
        settled = eng.settle(out, ENV)
        self.assertEqual([d.name for d in settled.left], ["~/.config/kitty/kitty.conf"])
        self.assertEqual(settled.repaired, [])

    def test_automatic_repair_gives_up_after_a_few_times(self):
        eng, _out = self._apply()
        for _ in range(drift.MAX_AUTO):
            self.theme.write_text("again\n")
            self.assertIsNotNone(eng.repair(eng.check(ENV), ENV, automatic=True))
        self.theme.write_text("again\n")
        self.assertIsNone(eng.repair(eng.check(ENV), ENV, automatic=True))
        self.assertIsNotNone(eng.repair(eng.check(ENV), ENV), "you still can")

    def test_what_was_different_before_is_not_touched(self):
        eng, _out = self._apply()
        self.theme.write_text("my own version\n")
        r = rice()
        other = Engine(Settings(), sleep=Naps())
        out = other.apply(planner.build(["foot"], r, ENV).plans, "Foot", r, ENV)
        self.assertEqual(other.settle(out, ENV).repaired, [])
        self.assertEqual(self.theme.read_text(), "my own version\n")

    def test_a_crash_never_makes_the_new_look_seem_wrong(self):
        """Killed after the apply, before the record of it was saved."""
        self._apply(palette="Dracula")
        with mock.patch.object(drift.Record, "remember", side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            self._apply(palette="Nord")
        self.assertEqual(Engine(Settings()).check(ENV), [])
        # and killed in the middle: the older look is back, and is watched again
        self._apply(palette="Dracula")
        with mock.patch.object(fsutil, "commit_staged", side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            self._apply(palette="Nord")
        eng = Engine(Settings())
        eng.recover()
        self.assertEqual(eng.check(ENV), [])
        self.theme.write_text("x")
        self.assertEqual([d.name for d in eng.check(ENV)], ["~/.config/kitty/linuxricer.conf"])

    def test_applying_one_target_keeps_watching_the_others_in_the_same_file(self):
        z = H / ".zshrc"
        z.write_text("# mine\n")
        eng, r = Engine(Settings()), rice()
        eng.apply(planner.build(["fzf", "lazygit"], r, ENV).plans, "both", r, ENV)
        eng.apply(planner.build(["fzf"], rice("Dracula"), ENV).plans, "one", rice("Dracula"), ENV)
        z.write_text(fsutil.remove_block(z.read_text(), "lazygit"))
        self.assertEqual([d.name for d in eng.check(ENV)], ["~/.zshrc"], "the block of the target applied earlier is gone")
        eng.repair(eng.check(ENV), ENV)
        self.assertTrue(all(fsutil.has_block(z.read_text(), t, fsutil.HASH) for t in ("fzf", "lazygit")))

    def test_applying_again_watches_what_had_drifted(self):
        self._apply()
        self.main.write_text("# another program\n")
        eng, out = self._apply(None, lambda: self.main.write_text("# another program\n"))
        self.assertEqual([d.name for d in eng.settle(out, ENV).repaired], ["~/.config/kitty/kitty.conf"])

    def test_no_answer_while_something_is_being_changed(self):
        eng, _out = self._apply()
        other = TestLock("test_a_crash_frees_the_lock")
        other._other()
        try:
            with mock.patch.object(lock, "exclusive", lambda what, wait=0, name="lock", real=lock.exclusive: real(what, min(wait, 0.1), name)):
                self.assertIsNone(eng.check(ENV))
        finally:
            other.doCleanups()

    def test_undone_before_the_second_look(self):
        eng, out = self._apply()
        eng.undo(history.get(out.result.txn_id))
        self.assertEqual(eng.settle(out, ENV).repaired, [])
        self.assertEqual(self.main.read_text(), "font_size 11\n")

    def test_rollback_starts_a_clean_record(self):
        eng = Engine(Settings())
        snap = eng.snapshot(rice(), ENV, force=True)
        self._apply()
        eng.rollback(snap, rice(), ENV)
        self.assertEqual((self.main.read_text(), self.theme.exists()), ("font_size 11\n", False))
        self.assertEqual(eng.check(ENV), [])
        self.assertIsNotNone(snapshot.original())


class FakeSettings:
    """gsettings with a side effect, like Ubuntu: a new accent colour also switches the GTK theme."""

    def __init__(self, test, **db):
        self.db, self.linked = dict(db), True
        for p in (mock.patch.object(dsettings, "gsettings_write", self.write),
                  mock.patch.object(dsettings, "gsettings_read", lambda ops: [self.db.get(o[1]) for o in ops]), session_allowed()):
            p.start()
            test.addCleanup(p.stop)
        self.later = None

    def write(self, ops, before=None):
        out = [dsettings.Change(self.db[k], self.db[k] != v) for _s, k, _p, _d, v in ops]
        if before and any(c.changed for c in out):
            before(out)
        for (_s, k, _p, _d, v), c in zip(ops, out):
            if c.changed:
                self.db[k] = v
                if k == "accent-color" and self.linked:
                    self.later = f"'Yaru-{v[1:-1]}'"
        return out

    def react(self):
        if self.later:
            self.db["gtk-theme"], self.later = self.later, None


class TestAccentSwitchesTheTheme(unittest.TestCase):
    def setUp(self):
        fresh()
        self.g = FakeSettings(self, **{"accent-color": "'blue'", "gtk-theme": "'Mine'"})
        self.plan = Plan("Desktop appearance", [GSet("s", "accent-color", "'red'"), GSet("s", "gtk-theme", "'Mine'")],
                         module_id="@appearance")

    def test_corrected_and_one_undo_takes_all_of_it_back(self):
        eng = Engine(Settings(), sleep=lambda _s: self.g.react())
        out = eng.apply([self.plan], "x", rice(), ENV)
        settled = eng.settle(out, ENV)
        self.assertEqual([d.text for d in settled.repaired], ["GTK theme (changed by Ubuntu's accent colour setting, it seems)"])
        self.assertEqual(self.g.db, {"accent-color": "'red'", "gtk-theme": "'Mine'"})
        t = history.get(out.result.txn_id)
        self.assertEqual({s["key"]: s["old"] for s in t.settings}, {"accent-color": "'blue'", "gtk-theme": "'Mine'"})
        eng.undo(t)
        self.g.react()
        self.assertEqual(self.g.db["gtk-theme"], "'Yaru-blue'", "undo triggers the same side effect")
        self.assertEqual(eng.settle_undo(t), [])
        self.assertEqual(self.g.db, {"accent-color": "'blue'", "gtk-theme": "'Mine'"})

    def test_numbers_are_compared_as_numbers(self):
        self.assertTrue(dsettings.same("0.95", "0.94999999999999996"))
        self.assertTrue(dsettings.same("uint32 5", "5"))
        self.assertFalse(dsettings.same("0.95", "0.94"))
        self.assertFalse(dsettings.same("'5'", "5"))
        self.assertFalse(dsettings.same("true", "1"))
        self.assertFalse(dsettings.same(None, "''"))


class TestRiceFileIsShared(unittest.TestCase):
    """The timer switches the palette while the window is open."""

    def setUp(self):
        fresh()
        self.app = rice("Nord")
        self.app.save()

    def _timer(self, palette):
        r = Rice()
        r.load()
        r.set_palette(by_name(palette))
        r.save()

    def test_the_window_follows_and_keeps_its_own_edits(self):
        self.app.style["radius"] = 3  # edited, not saved yet
        self._timer("Dracula")
        self.assertTrue(self.app.sync())
        self.assertEqual((self.app.palette.name, self.app.style["radius"]), ("Dracula", 3))
        self.assertFalse(self.app.sync())

    def test_saving_does_not_write_the_old_palette_back(self):
        self._timer("Dracula")
        self.app.fonts["ui_size"] = 13
        self.app.save()
        again = Rice()
        again.load()
        self.assertEqual((again.palette.name, again.fonts["ui_size"]), ("Dracula", 13))

    def test_what_you_changed_yourself_wins(self):
        self.app.set_palette(by_name("Gruvbox Dark"))
        self._timer("Dracula")
        self.app.save()
        again = Rice()
        again.load()
        self.assertEqual(again.palette.name, "Gruvbox Dark")


class TestLooks(unittest.TestCase):
    """What is on the desktop, and the look before and after each change."""

    def setUp(self):
        self.d = fresh()
        self.eng = Engine(Settings(), sleep=lambda _s: None)

    def put(self, r, *ids, whole=False, parts=planner.ALL_PARTS):
        plans = [Plan(i, [FileWrite(self.d / i.strip("@"), str(time.monotonic_ns()))], module_id=i) for i in ids]
        for p in plans:
            p.parts = frozenset(parts) if p.module_id == planner.APPEARANCE else frozenset()
        return history.get(self.eng.apply(plans, "x", r, ENV, whole=whole).result.txn_id)

    def test_a_whole_rice_is_the_look_now_and_after_a_restart(self):
        self.put(rice("Nord"), "kitty", whole=True)
        self.assertTrue(look.same(self.eng.looks.now, rice("Nord").to_dict()))
        self.assertFalse(look.same(self.eng.looks.now, rice("Dracula").to_dict()))
        self.assertTrue(look.same(Engine(Settings()).looks.now, rice("Nord").to_dict()))

    def test_only_what_was_applied_changes_the_look(self):
        self.put(rice("Nord"), "kitty", whole=True)
        r = rice("Dracula")
        r.fonts["mono"], r.wallpaper, r.wallpaper_style = "Hack", "/x.png", ""
        r.desktop["icon_theme"], r.desktop["button_layout"] = "Papirus", "close:"
        r.modules["kitty"], r.modules["foot"] = {"padding": 3}, {"padding": 4}
        self.put(r, planner.APPEARANCE, parts={"fonts", "buttons"})
        now = self.eng.looks.now
        self.assertEqual((now["fonts"]["mono"], now["desktop"]["button_layout"]), ("Hack", "close:"))
        self.assertNotEqual(now["desktop"].get("icon_theme"), "Papirus")
        self.assertEqual(now["palette"]["name"], "Nord")
        self.put(r, "kitty", planner.WALLPAPER)
        now = self.eng.looks.now
        self.assertEqual((now["modules"].get("kitty"), now["modules"].get("foot"), now["wallpaper"]), ({"padding": 3}, None, "/x.png"))

    def test_undo_brings_the_earlier_look_back_but_only_the_newest_change(self):
        first = self.put(rice("Nord"), "kitty", whole=True)
        second = self.put(rice("Dracula"), "foot", whole=True)
        before, after = self.eng.looks.of(second)
        self.assertEqual((before["palette"]["name"], after["palette"]["name"]), ("Nord", "Dracula"))
        self.eng.undo(first)
        self.assertEqual(self.eng.looks.now["palette"]["name"], "Dracula", "the newer change is still there")
        self.eng.undo(second)
        self.assertEqual(self.eng.looks.now["palette"]["name"], "Nord")

    def test_a_damaged_or_missing_note_only_costs_the_picture(self):
        t = self.put(rice("Nord"), "kitty", whole=True)
        for broken in ("", "[]", '{"before": 3, "after": {"palette": 1}}'):
            (t.dir / look.BESIDE).write_text(broken)
            self.assertEqual(self.eng.looks.of(t), (None, None))
        self.eng.undo(t)
        self.assertTrue(history.get(t.id).restored)
        self.assertEqual((t.dir / look.BESIDE).stat().st_mode & 0o777, 0o600)

    def test_from_before_this_was_kept_the_record_knows_the_rice(self):
        self.put(rice("Nord"), "kitty", whole=True)
        for f in (look.FILE, look.FILE.with_name(look.FILE.name + ".bak")):
            f.unlink(missing_ok=True)
        now = Engine(Settings()).looks.now
        self.assertTrue(now is None or now["palette"]["name"] == "Nord")

    def test_a_name_or_an_empty_option_is_no_difference(self):
        a, b = rice("Nord"), rice("Nord")
        b.name, b.modules["kitty"] = "Other", {}
        self.assertTrue(look.same(a.to_dict(), b.to_dict()))
        self.assertFalse(look.same(None, a.to_dict()))


class TestDayNight(unittest.TestCase):
    def setUp(self):
        fresh()
        rice("Nord").save()

    def test_switch_without_a_window(self):
        st = {**daynight.DEFAULT_STATE, "light": by_name("Catppuccin Latte").to_dict()}
        found = {i: Detection(True) for i in ("kitty", "foot", "grub", "lightdm")}
        eng = Engine(Settings(), sleep=lambda _s: None)
        eng.targets.set({M.get("foot"): False, M.get("lightdm"): True})
        with mock.patch.object(planner, "installed", lambda _e: found):
            out = daynight.apply_mode("light", st, eng)
        t = history.get(out.result.txn_id)
        self.assertEqual((t.kind, t.modules), ("auto", ["@appearance", "kitty"]), "ticked, installed, and no password needed")
        r = Rice()
        r.load()
        self.assertEqual((r.palette.name, daynight.load()["last"]), ("Catppuccin Latte", "light"))

    def test_a_painted_wallpaper_follows_the_colours_and_a_picture_does_not(self):
        st = {**daynight.DEFAULT_STATE, "light": by_name("Catppuccin Latte").to_dict()}
        for painted in (True, False):
            with self.subTest(painted=painted):
                r = rice("Nord")
                r.wallpaper_style = "waves" if painted else ""
                r.modules["wallpaper"] = {"seed": 7}
                if painted:
                    wallgen.follow(r, 160, 90)
                else:
                    (H / "mine.png").write_bytes(b"a picture")
                    r.wallpaper = str(H / "mine.png")
                r.save()
                was = r.wallpaper
                with mock.patch.object(planner, "installed", lambda _e: {"kitty": Detection(True)}), \
                        mock.patch.object(desktop, "current", lambda _e: {"wallpaper": was}):
                    out = daynight.apply_mode("light", st, Engine(Settings(), sleep=lambda _s: None))
                now = Rice()
                now.load()
                self.assertEqual(now.wallpaper != was, painted)
                t = history.get(out.result.txn_id)
                self.assertEqual("@wallpaper" in t.modules, painted)
                history.restore(t)
                if painted:
                    self.assertRegex(now.wallpaper, r"-160x90-[0-9a-f]{10}\.png$")
                    self.assertTrue(Path(now.wallpaper).is_file())

    def test_only_the_last_few_switches_are_kept(self):
        eng = Engine(Settings(), sleep=lambda _s: None)
        f = H / "auto"
        for i in range(9):
            eng.apply([Plan("x", [FileWrite(f, str(i))])], "auto", rice(), ENV, kind="auto")
        self.assertEqual(sum(t.kind == "auto" for t in history.list_transactions()), 6)

    def test_units_are_valid_and_locked_down(self):
        d = fresh()
        for p, text in daynight.units().items():
            (d / p.name).write_text(text)
        service = (d / daynight.SERVICE).read_text()
        for line in ("NoNewPrivileges=yes", "RestrictAddressFamilies=AF_UNIX"):
            self.assertIn(line, service)
        if runner.which("systemd-analyze"):
            res = subprocess.run(["systemd-analyze", "--user", "verify", str(d / daynight.TIMER), str(d / daynight.SERVICE)],
                                 capture_output=True, text=True, timeout=60, env={**os.environ, "SYSTEMD_LOG_LEVEL": "warning"})
            self.assertNotIn(d.name, res.stderr, res.stderr)

    def test_a_timer_that_points_nowhere_is_repaired(self):
        daynight.save({**daynight.DEFAULT_STATE, "enabled": True})
        ran = []
        with session_allowed(), mock.patch.object(runner, "run", lambda argv, **_k: ran.append(argv[2]) or OK):
            daynight.UNIT_DIR.mkdir(parents=True, exist_ok=True)
            (daynight.UNIT_DIR / daynight.SERVICE).write_text("[Service]\nExecStart=/gone/python3 -m linuxricer --daynight\n")
            self.assertTrue(daynight.heal_units())
            self.assertFalse(daynight.heal_units(), "already right")
        self.assertIn(sys.executable, (daynight.UNIT_DIR / daynight.SERVICE).read_text())
        self.assertEqual(ran, ["daemon-reload", "enable"])

    def test_switching_the_timer_on_can_be_undone(self):
        st = {**daynight.DEFAULT_STATE, "enabled": True}
        ran = []
        with session_allowed(), mock.patch.object(runner, "run", lambda argv, **_k: ran.append(argv[2]) or OK):
            res = executor.Executor().apply([Plan("x", daynight.unit_actions(st))], "on")
            self.assertTrue(daynight.load()["enabled"])
            ran.clear()
            history.restore(history.get(res.txn_id))
        self.assertEqual(ran, ["disable", "daemon-reload"], "stopped while its unit file still exists")
        self.assertFalse(daynight.load()["enabled"])
        self.assertFalse((daynight.UNIT_DIR / daynight.TIMER).exists())


class TestCommandLine(unittest.TestCase):
    def _run(self, *args):
        r = subprocess.run([sys.executable, "-m", "linuxricer", *args], cwd=ROOT, capture_output=True, text=True, timeout=60)
        return r.returncode, r.stdout.strip()

    def test_check_and_repair(self):
        fresh()
        self.assertEqual(self._run("--check"), (0, "Nothing to compare with yet: LinuxRicer keeps a record from the next apply on."))
        r = rice()
        Engine(Settings()).apply(planner.build(["foot"], r, ENV).plans, "Foot", r, ENV)
        self.assertEqual(self._run("--check"), (0, "Everything is as you applied it."))
        theme = next(Path(p) for p in drift.Record().d["files"] if "linuxricer" in p)
        want = theme.read_text()
        theme.write_text("x")
        self.assertEqual(self._run("--check"), (1, paths.home_rel(theme)))
        self.assertEqual(self._run("--repair"), (0, f"{paths.home_rel(theme)}\nPut back 1 of 1."))
        self.assertEqual(theme.read_text(), want)


class TestEveryTarget(unittest.TestCase):
    def test_applying_again_settles_and_nothing_reads_as_changed(self):
        """The check after an apply relies on this for every target."""
        fresh()
        env = E.Environment(session="wayland", desktops=["gnome"], desktop="gnome", has_flatpak=True,
                            flatpaks={"com.brave.Browser", "org.mozilla.firefox"})
        eng = Engine(Settings(), sleep=lambda _s: None)
        r = rice("Dracula")
        ids = [m.id for m in M.all_modules() if not m.needs_admin and m.id not in ("cursor_theme_gen", "icon_recolor")]
        got = planner.build(["@appearance", *ids], r, env, eng.settings)
        self.assertEqual(got.errors, [])
        out = eng.apply(got.plans, "all", r, env)
        self.assertGreater(out.result.changed, 200)
        self.assertEqual([d.text for d in eng.check(env)], [])
        for expect in (4, 0):  # some targets adapt to the others (one prompt per shell), then nothing moves
            again = eng.apply(planner.build(["@appearance", *ids], r, env, eng.settings).plans, "again", r, env)
            self.assertLessEqual(again.result.changed, expect)
            self.assertEqual([d.text for d in eng.check(env)], [])
        for t in history.list_transactions():
            self.assertEqual([w for w in eng.undo(t) if "Settings were not restored" not in w], [])


class TestTmuxCheck(unittest.TestCase):
    @unittest.skipUnless(runner.which("tmux"), "tmux not installed")
    def test_says_when_tmux_did_not_take_the_theme(self):
        fresh()
        conf = next(a for a in M.get("tmux").build(rice("Dracula"), ENV).actions if a.path.name == "linuxricer.conf")
        fsutil.atomic_write(conf.path, conf.content)
        d = tempfile.mkdtemp(prefix="lr-tmux-")
        with mock.patch.dict(os.environ, {"TMUX_TMPDIR": d}):
            os.environ.pop("TMUX", None)
            tmux = lambda *a: subprocess.run(["tmux", "-f", "/dev/null", *a], check=True, timeout=20)  # noqa: E731
            tmux("new-session", "-d", "-s", "w")
            try:
                check = M.get("tmux").check
                self.assertIn("didn't load the whole theme", check(ENV)[0])
                tmux("source-file", str(conf.path))
                self.assertEqual(check(ENV), [])
                tmux("set", "-g", "status-bg", "#24273a")
                self.assertIn("status-bg", check(ENV)[0])
            finally:
                tmux("kill-server")
            time.sleep(0.1)
            self.assertEqual(M.get("tmux").check(ENV), [], "no server, no problem")


class TestDesktopUndo(unittest.TestCase):
    def test_kde_settings_are_file_edits(self):
        fresh()
        f = paths.CONFIG / "kdeglobals"
        old = "[General]\nfont=Old,10\n\n[General][Sub]\nfont=Nested\n\n[Icons]\nTheme=breeze\n"
        f.write_text(old)
        r = rice()
        r.desktop["icon_theme"] = "Papirus"
        plan = Plan("a", [a for a in desktop.appearance_actions(E.Environment(desktop="kde", desktops=["kde"]), r, {"icons", "fonts"})
                          if isinstance(a, FileWrite) and a.path == f])
        res = executor.Executor().apply([plan], "kde")
        new = f.read_text()
        self.assertIn("Theme=Papirus", new)
        self.assertIn("[General][Sub]\nfont=Nested\n", new)
        history.restore(history.get(res.txn_id))
        self.assertEqual(f.read_text(), old)

    def test_the_old_wallpaper_comes_back(self):
        (H / ".fehbg").write_text("#!/bin/sh\nfeh --no-fehbg --bg-fill '/pics/old one.png'\n")
        with mock.patch.object(runner, "which", lambda n: f"/usr/bin/{n}" if n == "feh" else None), \
                mock.patch.object(E, "has_key", lambda *_a: False):
            cmd, = desktop.wallpaper_actions(E.Environment(desktop="i3", session="x11"), "/pics/new.png")
        self.assertEqual(cmd.undo, ["feh", "--bg-fill", "/pics/old one.png"])


if __name__ == "__main__":
    unittest.main()
