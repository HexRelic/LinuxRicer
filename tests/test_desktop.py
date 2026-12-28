"""What makes a rice show on a desktop that is already running: one owner for each thing,
programs that are told to look again, and the icons, frames and bars of the drawn looks."""

import os
import re
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import unittest
import xml.dom.minidom
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _isolated  # noqa: E402,F401  first: a throw-away HOME

from linuxricer import modules as M  # noqa: E402
from linuxricer.core import color as C  # noqa: E402
from linuxricer.core import desktop as D  # noqa: E402
from linuxricer.core import env as E  # noqa: E402
from linuxricer.core import executor, gnome_ext, history, refresh  # noqa: E402
from linuxricer.core.actions import Command, FileWrite  # noqa: E402
from linuxricer.core.paths import DATA  # noqa: E402
from linuxricer.core.state import DRAWN, Rice, shipped_rices  # noqa: E402
from linuxricer.engine import planner  # noqa: E402
from linuxricer.modules import gnome, system  # noqa: E402
from linuxricer.modules.drawn import LOOKS as KINDS, apps, css, icons, lines  # noqa: E402

RICES = {d["name"]: d for d in shipped_rices()}
LOOKS = {d["style"]["flavor"]: d["name"] for d in RICES.values() if d["palette"]["name"] == icons.HOME.get(d["style"]["flavor"])}


def rice(name: str) -> Rice:
    r = Rice()
    r.load_dict(RICES[name], trusted=True)
    return r


class TestOneOwner(unittest.TestCase):
    """Two targets that set the same thing: the last one won, and what you saw was a matter of luck."""

    def setUp(self):
        self.sets = []
        for p in (mock.patch.object(D, "appearance_actions", lambda _e, r, parts: self.sets.append((sorted(parts), r.desktop.get("icon_theme"))) or []),
                  mock.patch.object(D, "current", lambda _e: {"icon_theme": "Papirus"}), mock.patch.object(system, "recolored_icon_files", lambda *_a: ({}, []))):
            p.start()
            self.addCleanup(p.stop)
        self.env = E.Environment()

    def test_drawn_folders_are_not_recoloured(self):
        both = frozenset({"drawn_icons", "icon_recolor"})
        with mock.patch.object(system, "_icon_theme_dir", lambda _n: Path("/usr/share/icons")):
            for mid in both:
                M.get(mid).build(rice("Fumetti"), self.env, None, both)
            self.assertEqual(self.sets, [(["icons"], "LinuxRicer-Fumetti")])
            plan = M.get("icon_recolor").build(rice("Fumetti"), self.env, None, frozenset({"icon_recolor"}))
        self.assertNotIn("draws its own", " ".join(plan.notes), "without the drawn ones it does what it always did")

    def test_every_target_knows_the_others(self):
        seen = {}

        def build(self, _rice, _env, _settings=None, also=frozenset()):
            seen[self.id] = also
            from linuxricer.core.actions import Plan
            return Plan(self.name)
        with mock.patch("linuxricer.modules.base.Module.build", build):
            planner.build(["gtk_colors", "openbar"], rice("Fumetti"), self.env, None, also=["gnome_shell"])
        self.assertEqual(set(seen.values()), {frozenset({"gtk_colors", "openbar", "gnome_shell"})})

    def test_open_bar_keeps_to_the_bar(self):
        with mock.patch.object(gnome, "ext_set", lambda _u, _s, k, v: [mock.Mock(key=k, value=v)]):
            def keys(name, *also):
                *sets, last = M.get("openbar").build(rice(name), self.env, None, frozenset(also)).actions
                self.assertEqual(last.argv[-1], "openbar", "it only looks at new colours when it is told to")
                return {a.key: a.value for a in sets}
            alone, shared = keys("Fumetti", "openbar"), keys("Fumetti", "openbar", "gtk_colors", "gnome_shell")
            plain = keys("Nordic Calm", "openbar", "gnome_shell")
        self.assertNotIn("apply-gtk", alone)
        self.assertEqual(alone["menustyle"], "true", "nobody else draws them")
        self.assertEqual([shared[k] for k in ("apply-gtk", "menustyle", "apply-menu-shell", "dashdock-style")], ["false", "false", "false", "'Default'"])
        self.assertEqual(shared["font"], "'Balsamiq Sans Semi-Bold 11'")
        self.assertEqual([k["set-overview"] for k in (alone, shared, plain)], ["false", "true", "false"], "white words belong on GNOME's dark overview only")
        self.assertFalse({"bwidth", "bcolor-alpha"} & {*plain, *shared}, "the outline you set is still there after this rice")

    def test_a_pressed_button_of_the_bar_can_be_read(self):
        """Open Bar writes on it in the colour of the bar's words, whatever is behind them."""
        def hexed(v):
            return "#" + "".join(f"{round(float(x) * 255):02x}" for x in re.findall(r"[\d.]+", v)[:3])
        with mock.patch.object(gnome, "ext_set", lambda _u, _s, k, v: [mock.Mock(key=k, value=v)]):
            for name in RICES:
                r = rice(name)
                got = {a.key: a.value for a in M.get("openbar").build(r, self.env, None, frozenset({"openbar", "gnome_shell"})).actions if hasattr(a, "key")}
                for spot, words in (("hcolor", "fgcolor"), ("mhcolor", "mfgcolor")):
                    self.assertGreaterEqual(C.contrast(hexed(got[words]), hexed(got[spot])), 4.4, f"{name} {spot}")
                if r.style["flavor"] in DRAWN:
                    sheet = css.shell(r.style["flavor"], r.palette.roles(), r.palette.dark, openbar=True)
                    pressed = re.search(r":checked:hover \{ background-color: (#\w+); color: (#\w+);", sheet)
                    self.assertGreaterEqual(C.contrast(*pressed.groups()), 4.4, name)


class TestReload(unittest.TestCase):
    def test_themes_are_shown_only_when_their_files_changed(self):
        for name, wanted in (("Fumetti", {"icons", "files", "frames", "shell"}), ("Nordic Calm", {"files", "frames", "shell"})):
            ids = [i for i in ("gtk_colors", "drawn_icons", "gnome_shell")]
            with mock.patch.object(gnome, "ext_set", lambda *_a: [Command(["true"], "x")]):
                plans = planner.build(ids, rice(name), E.Environment(desktop="gnome", session="wayland"), None).plans
            got = [a for p in plans for a in p.actions if isinstance(a, Command) and str(refresh.__file__) in a.argv]
            self.assertEqual({a.argv[-1] for a in got}, wanted, name)
            self.assertEqual(len(got), len(wanted), "each only once")
            for a in got:
                self.assertTrue(a.only_if_changed, a.argv[-1])

    def test_open_bar_is_told_every_time(self):
        store = {refresh.OPENBAR: None}
        with mock.patch.object(refresh.dsettings, "dconf_read_all", lambda _k: store), mock.patch.object(refresh.dsettings, "dconf_write", lambda items: store.update(items)):
            seen = [refresh.main(["openbar"]) or store[refresh.OPENBAR] for _ in range(3)]
        self.assertEqual(seen, ["true", "false", "true"], "it reacts to the change, not to the value")

    def files(self, stays: bool, left: list, busy: bool = False):
        """Files closes its windows and ends, or its empty program stays for a while (``stays``)."""
        f = refresh.Files.__new__(refresh.Files)
        f.GLib = mock.Mock(Error=RuntimeError)
        state, killed, opened = {"runs": True, "windows": [["file:///home/a", "file:///tmp"], ["file:///music"]], "asked": False}, [], []

        def call(_dest, _path, _iface, method, _args=None):
            if method == "Activate":
                state.update(asked=True, windows=left, runs=stays)
            return [4242]

        def kill(pid, sig):
            killed.append((pid, sig))
            state["runs"] = False
        clock = iter(range(10_000))
        with mock.patch.object(f, "call", call, create=True), mock.patch.object(f, "runs", lambda: state["runs"]), mock.patch.object(f, "windows", lambda: state["windows"]), \
                mock.patch.object(f, "busy", lambda: busy), mock.patch.object(refresh.os, "kill", kill), mock.patch.object(refresh.time, "sleep", lambda _s: None), \
                mock.patch.object(refresh.time, "monotonic", lambda: next(clock)), mock.patch.object(refresh.subprocess, "Popen", lambda argv, **_k: opened.append(argv[1:])):
            return f.restart(), killed, opened, state["asked"]

    def test_files_comes_back_with_its_folders(self):
        again = [["--new-window", "file:///home/a"], ["file:///tmp"], ["--new-window", "file:///music"]]
        self.assertEqual(self.files(False, []), ("", [], again, True))
        self.assertEqual(self.files(True, []), ("", [(4242, signal.SIGTERM)], again, True), "the empty program would show the old theme for ten more seconds")

    def test_files_is_never_ended_while_it_works(self):
        said, killed, opened, asked = self.files(True, [], busy=True)
        self.assertEqual((killed, opened, asked), ([], [], False))
        self.assertIn("busy", said)
        said, killed, opened, _asked = self.files(True, [["file:///home/a"]])
        self.assertEqual((killed, opened), ([], []), "a window that stayed open has a reason")
        self.assertIn("didn't close", said)

    def test_the_name_goes_away_and_comes_back(self):
        said = []
        with mock.patch.object(refresh.dsettings, "gsettings_read", lambda keys: ["'LinuxRicer-Anime'" if s == "org.gnome.desktop.interface" else "'Mint-Y'" for s, *_ in keys]), \
                mock.patch.object(refresh.dsettings, "gsettings_write", lambda items: said.append(items)), mock.patch.object(refresh, "BLINK", 0), \
                mock.patch.object(refresh.runner, "which", lambda _n: None), mock.patch.object(refresh.signal, "signal", lambda *_a: None):
            refresh.blink("icons")
        key = ("org.gnome.desktop.interface", "icon-theme", None, None)
        self.assertEqual(said, [[(*key, "'Adwaita'")], [(*key, "'LinuxRicer-Anime'")]], "and somebody else's theme is left alone")

    def frames(self, comes_back: bool, starts: bool = True):
        now, sent, started = {10: "/usr/libexec/mutter-x11-frames"}, [], []

        def kill(pid, sig):
            sent.append((pid, sig))
            now.clear()
            if comes_back:
                now[11] = "/usr/libexec/mutter-x11-frames"

        def popen(argv, **_k):
            started.append(argv)
            if starts:
                now[12] = argv[0]
        windows = mock.Mock()
        windows.places.side_effect = [{1: (100, 200), 2: (5, 5)}, {1: (88, 160), 2: (5, 5), 3: (0, 0)}]
        with mock.patch.object(refresh, "frame_programs", lambda: dict(now)), mock.patch.object(refresh.os, "kill", kill), mock.patch.object(refresh.subprocess, "Popen", popen), \
                mock.patch.object(refresh, "X11Windows", lambda: windows), mock.patch.object(refresh.time, "sleep", lambda _s: None):
            said = refresh.frames(wait=0.05)
        return sent, started, said, windows.move.call_args_list

    def test_title_bars_of_x11_programs_come_back(self):
        sent, started, said, moved = self.frames(True)
        self.assertEqual(sent, [(10, signal.SIGHUP)], "after TERM the shell would leave the windows without a title bar")
        self.assertEqual((started, said), ([], ""))
        self.assertEqual(moved, [mock.call(1, 100, 200)], "a window that moved goes back, the others stay")

    def test_no_window_is_left_without_a_title_bar(self):
        _sent, started, said, _moved = self.frames(False)
        self.assertEqual((started, said), ([["/usr/libexec/mutter-x11-frames"]], ""))
        self.assertIn("log in again", self.frames(False, starts=False)[2])

    def test_without_that_program_nothing_happens(self):
        with mock.patch.object(refresh, "frame_programs", dict), mock.patch.object(refresh.os, "kill", mock.Mock(side_effect=AssertionError)):
            self.assertEqual(refresh.frames(), "")


class TestAppIcons(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = Path(tempfile.mkdtemp(prefix="lr-apps-"))
        (cls.dir / "applications").mkdir()
        logos = cls.dir / "icons/hicolor/scalable/apps"
        logos.mkdir(parents=True)

        def app(name: str, icon: str, more: str = "") -> None:
            (cls.dir / f"applications/{name}.desktop").write_text(f"[Desktop Entry]\nType=Application\nName={name}\nIcon={icon}\n{more}")
        svg = '<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64">{}</svg>'
        (logos / "tile.svg").write_text(svg.format('<rect width="64" height="64" rx="10" fill="#2266cc"/><circle cx="32" cy="32" r="14" fill="#fff"/>'))
        (logos / "round.svg").write_text(svg.format('<circle cx="32" cy="32" r="20" fill="#cc3311"/>'))
        (logos / "broken.svg").write_text("<svg")
        (logos / "empty.svg").write_text(svg.format(""))
        for name in ("tile", "round", "broken", "empty", "nowhere"):
            app(name, name)
        app("fixed", "/opt/some/picture.png")
        app("sneaky", "../../etc/passwd")
        app("hidden", "round-hidden", "NoDisplay=true\n")
        app("files", "org.gnome.Nautilus")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir)

    def setUp(self):
        p = mock.patch.object(apps, "_data_dirs", lambda: [self.dir])
        p.start()
        self.addCleanup(p.stop)

    def test_which_apps_there_are(self):
        self.assertEqual(apps.installed(), ["broken", "empty", "nowhere", "org.gnome.Nautilus", "round", "tile"], "a picture file has no name a theme could answer to")

    def test_every_look_draws_every_app(self):
        import cairo
        seen = set()
        for look, name in LOOKS.items():
            with self.subTest(look):
                got = apps.files(look, rice(name).palette)
                self.assertLessEqual({"apps/tile.png", "apps/round.png", "apps/org.gnome.Nautilus.svg"}, set(got))
                self.assertFalse({"apps/broken.png", "apps/nowhere.png"} & set(got), "one bad picture costs you only that one")
                p = Path(self.dir / "x.png")
                p.write_bytes(got["apps/tile.png"])
                s = cairo.ImageSurface.create_from_png(str(p))
                self.assertEqual((s.get_width(), s.get_height()), (192, 192))
                self.assertGreater(len(set(bytes(s.get_data())[::97])), 8, "not an empty square")
                seen.add(got["apps/tile.png"])
        self.assertEqual(len(seen), len(LOOKS), "each in its own way")

    def test_another_palette_gives_other_colours(self):
        a, b = (apps.files("fireworks", rice(n).palette, names=["round"])["apps/round.png"] for n in ("New Year", "Nordic Calm"))
        self.assertNotEqual(a, b)

    def test_the_theme_has_them(self):
        with mock.patch.object(D, "appearance_actions", lambda *_a: []), mock.patch.object(D, "current", lambda _e: {"icon_theme": "Papirus"}):
            def files(**opts):
                r = rice("Tasogare")
                r.module_opts("drawn_icons").update(opts)
                return {a.path.name: a for a in M.get("drawn_icons").build(r, E.Environment()).actions if isinstance(a, FileWrite)}
            on, off = files(), files(apps=False)
        self.assertIn("tile.png", on)
        self.assertNotIn("tile.png", off)
        for got, there in ((on, True), (off, False)):
            self.assertEqual("[apps]" in got["index.theme"].content, there)
        self.assertIn("application-zip.svg", on, "icon themes have one for every format, and those would win")


class TestLaunchersWithPictures(unittest.TestCase):
    """AppImages and programs installed without a password: their launcher names a picture file."""
    SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64"><rect width="64" height="64" rx="10" fill="#2266cc"/><circle cx="32" cy="32" r="14" fill="#fff"/></svg>'

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="lr-own-"))
        self.menu = DATA / "applications"
        self.menu.mkdir(parents=True, exist_ok=True)
        self.addCleanup(shutil.rmtree, self.dir)
        self.addCleanup(shutil.rmtree, self.menu)
        self.addCleanup(shutil.rmtree, system.HICOLOR, True)
        (self.dir / "My logo.svg").write_text(self.SVG)

    def launcher(self, name: str, icon: str, more: str = "") -> Path:
        f = self.menu / f"{name}.desktop"
        f.write_text(f"[Desktop Entry]\nType=Application\nName={name}\nExec=/opt/x %U\nIcon={icon}\n{more}\n[Desktop Action new]\nName=New\nIcon=/opt/other.png\nExec=/opt/x -n\n")
        return f

    def build(self, name: str, **opts):
        r = rice(name)
        r.module_opts("drawn_icons").update(opts)
        with mock.patch.object(D, "appearance_actions", lambda *_a: []), mock.patch.object(D, "current", lambda _e: {"icon_theme": "Papirus"}):
            return M.get("drawn_icons").build(r, E.Environment())

    def test_it_gets_a_name_and_the_rice_draws_it(self):
        f = self.launcher("Joplin", f"{self.dir}/My\\slogo.svg")
        before = f.read_text()
        done = executor.Executor().apply([self.build("Christmas Night")], "icons")
        after = f.read_text()
        self.assertEqual(after, before.replace(f"{self.dir}/My\\slogo.svg", "linuxricer-app-Joplin", 1), "nothing else in the launcher changes")
        self.assertEqual((system.HICOLOR / "scalable/apps/linuxricer-app-Joplin.svg").read_text(), self.SVG, "for the rices that draw no icons")
        own = DATA / "icons/LinuxRicer-Christmas/apps/linuxricer-app-Joplin.png"
        first = own.read_bytes()
        self.assertEqual(first[:4], b"\x89PNG")
        # the next rice finds it by its name, and leaves the launcher alone
        acts = {a.path: a for a in self.build("Tasogare").actions if isinstance(a, FileWrite)}
        self.assertIn(DATA / "icons/LinuxRicer-Anime/apps/linuxricer-app-Joplin.png", acts)
        self.assertNotIn(f, acts)
        history.restore(next(t for t in history.list_transactions() if t.id == done.txn_id))
        self.assertEqual(f.read_text(), before)
        self.assertFalse(own.exists() or (system.HICOLOR / "scalable/apps/linuxricer-app-Joplin.svg").exists())

    def test_the_others_stay_as_they_are(self):
        (self.dir / "empty.svg").write_text("<svg")
        kept = [self.launcher("gone", "/opt/nowhere.png"), self.launcher("named", "round"), self.launcher("bad", f"{self.dir}/empty.svg"),
                self.launcher("hidden", f"{self.dir}/My\\slogo.svg", "NoDisplay=true\n")]
        for name, opts in (("Christmas Night", {}), ("Christmas Night", {"apps": False}), ("Nordic Calm", {})):
            if opts or name == "Nordic Calm":
                kept.append(self.launcher("Joplin", f"{self.dir}/My\\slogo.svg"))
            said = {a.path for a in self.build(name, **opts).actions if isinstance(a, FileWrite)}
            self.assertFalse(said & set(kept), (name, opts))

    def test_windows_line_ends_and_spaces(self):
        edit = apps.renamed("new")
        self.assertEqual(edit("[Desktop Entry]\r\nIcon = /a b.png \r\nName=x\r\n"), "[Desktop Entry]\r\nIcon = new \r\nName=x\r\n")
        self.assertIsNone(edit("[Desktop Action a]\nIcon=/a.png\n"))
        self.assertIsNone(edit(None))

    def test_an_old_list_of_icons_is_made_again(self):
        self.launcher("Joplin", f"{self.dir}/My\\slogo.svg")
        system.HICOLOR.mkdir(parents=True)
        with mock.patch.object(system.runner, "which", lambda n: n if n == "gtk-update-icon-cache" else None):
            def lists():
                return [a for a in self.build("Christmas Night").actions if isinstance(a, Command) and a.argv[0] == "gtk-update-icon-cache"]
            self.assertEqual(lists(), [])
            (system.HICOLOR / "icon-theme.cache").write_bytes(b"")
            self.assertEqual(len(lists()), 1)

    def test_the_window_of_kitty(self):
        import cairo
        home = self.dir / "kitty"
        home.mkdir()
        p = rice("Christmas Night").palette
        (self.dir / "icons/hicolor/scalable/apps").mkdir(parents=True)
        (self.dir / "icons/hicolor/scalable/apps/kitty.svg").write_text(self.SVG)
        with mock.patch.object(apps, "_data_dirs", lambda: [self.dir]):
            self.assertEqual(apps.kitty_window(home, None), {}, "nothing of ours there, nothing to give back")
            drawn = apps.files("christmas", p, names=["kitty"])["apps/kitty.png"]
            got = apps.kitty_window(home, drawn)
            self.assertEqual(set(got), {"kitty.app.png", "kitty.app-128.png"})
            sizes = {}
            for n, data in got.items():
                (home / n).write_bytes(data)
                sizes[n] = cairo.ImageSurface.create_from_png(str(home / n)).get_width()
            self.assertEqual(sizes, {"kitty.app.png": 192, "kitty.app-128.png": 128}, "X11 takes no more than 128")
            back = apps.kitty_window(home, None)
            self.assertEqual(set(back), set(got))
            self.assertNotEqual(back["kitty.app.png"], got["kitty.app.png"], "its own logo")
            (home / "kitty.app.png").write_bytes(self.SVG.encode())
            self.assertEqual((apps.kitty_window(home, drawn), apps.kitty_window(home, None)), ({}, {}), "a picture of your own stays")


class TestFrames(unittest.TestCase):
    def test_every_picture_the_shell_asks_for_is_there(self):
        for d in RICES.values():
            look = d["style"]["flavor"]
            if look not in DRAWN:
                continue
            p = rice(d["name"]).palette
            got = css.shell_files(look, p.roles(), p.dark)
            for floating in (True, False):
                sheet = css.shell(look, p.roles(), p.dark, "Anton", floating)
                self.assertEqual(set(re.findall(r'url\("([^"]+)"\)', sheet)), set(got), d["name"])
                self.assertEqual("#panel, #panel:overview { border-image" in sheet, floating)
                self.assertNotIn("{t[", sheet)
            for name, picture in got.items():
                if name.endswith(".png"):  # the round buttons of the quick settings: one whole picture, never cut
                    self.assertEqual((picture[:8], *struct.unpack(">II", picture[16:24])), (b"\x89PNG\r\n\x1a\n", 72, 72), f"{d['name']}: {name}")
                    continue
                root = xml.dom.minidom.parseString(picture).documentElement
                cut = KINDS[look].cuts[name == "bar.svg"].slices
                size = int(root.getAttribute("width"))
                self.assertLess(cut[0] + cut[2], size)
                self.assertLess(cut[1] + cut[3], size)

    def test_words_in_the_shell_can_be_read(self):
        for d in RICES.values():
            if d["style"]["flavor"] not in DRAWN:
                continue
            p = rice(d["name"]).palette
            sheet = css.shell(d["style"]["flavor"], p.roles(), p.dark)
            for block in re.findall(r"\{([^{}]*)\}", sheet):
                back, text = (re.search(rf"(?<![\w-]){k}: (#[0-9a-f]{{6}})", block) for k in ("background-color", "color"))
                if back and text:
                    with self.subTest(rice=d["name"], css=" ".join(block.split())[:80]):
                        self.assertGreaterEqual(C.contrast(back.group(1), text.group(1)), 4.4)

    def test_window_buttons_of_gtk_3_keep_their_shape(self):
        """Electron stretches them to the height of the bar, so the round thing is a picture of a fixed size."""
        for look, name in LOOKS.items():
            p = rice(name).palette
            sheet = css.gtk3(look, p.roles(), p.dark, "Anton")
            rule = re.search(r"headerbar button\.titlebutton\.titlebutton \{([^}]*)\}", sheet).group(1)
            for need in ("min-width", "min-height", "background-size", "background-repeat: no-repeat"):
                self.assertIn(need, rule, look)
            self.assertNotRegex(rule, r"border-radius: 50%")

    def test_title_bars_of_x11_programs_have_no_frame_of_ours(self):
        for look, name in LOOKS.items():
            p = rice(name).palette
            sheet = css.gtk4(look, p.roles(), p.dark, "Anton")
            self.assertIn("window.csd:not(.ssd-frame)", sheet, look)
            self.assertIn("window.ssd-frame { border: none;", sheet)


class TestGtk3Theme(unittest.TestCase):
    def test_every_style_draws_switches_and_check_boxes(self):
        """The default one had no knob in its switches, Starfield no switches at all, and a ticked box looked like a button held down."""
        for template in ("cybernetrunner", "wildstyle", "starfield"):
            for name in ("Nordic Calm", "Rosé Dawn"):
                r = rice(name)
                r.module_opts("gtk_theme")["template"] = template
                plan = M.get("gtk_theme").build(r, E.get())
                sheet = next(a.content for a in plan.actions if isinstance(a, FileWrite) and str(a.path).endswith("gtk-3.0/gtk.css"))

                def told(where: str) -> str:
                    return " ".join(body for heads, body in re.findall(r"([^{}]+)\{([^{}]*)\}", re.sub(r"/\*.*?\*/", "", sheet, flags=re.S))
                                    if where in [h.strip() for h in heads.split(",")])
                with self.subTest(template=template, rice=name):
                    self.assertRegex(told("switch"), "background-color: ")
                    self.assertRegex(told("switch:checked"), "background(-color)?: ")
                    for word in ("min-width: ", "min-height: ", "border-radius: 9", "background-color: "):
                        self.assertIn(word, told("switch slider"))
                    self.assertIn("color: transparent", told("switch image"))
                    self.assertIn("background: none", told("checkbutton:not(.x):not(.x)"))
                    self.assertIn("margin-right: 6px", told("checkbutton check"))
                    self.assertNotIn("-gtk-recolor(\"", sheet, "GTK 3 can't read that one")


class TestPreview(unittest.TestCase):
    """The desktop in the window, on a computer where another rice was applied before."""

    @classmethod
    def setUpClass(cls):
        try:
            from linuxricer.ui import app, skin
        except (ImportError, ValueError):
            raise unittest.SkipTest("GTK 4 or libadwaita not installed")
        cls.app, cls.skin = app, skin
        for name in ("LinuxRicer", "Ready-Made"):
            d = DATA / "themes" / name / "gtk-3.0"
            d.mkdir(parents=True, exist_ok=True)
            (d / "gtk.css").write_text("@define-color theme_bg_color #173e2b;\n@define-color theme_fg_color #fff4dc;\n@define-color theme_selected_bg_color #ff4d5a;\n")
        d = DATA / "icons/LinuxRicer-Christmas"
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.theme").write_text("[Icon Theme]\nName=x\nInherits=Papirus,Adwaita,hicolor\n")

    def setUp(self):
        self.skin.forget_themes()

    def tearDown(self):
        self.skin.forget_themes()

    def window(self, *ticked: str):
        """As much of the app as a drawing asks."""
        return mock.Mock(detections={k: mock.Mock(installed=True) for k in ("gtk_theme", "drawn_icons")}, relevant=lambda _m: True, module_on=lambda m: m.id in ticked, env=E.get())

    def test_apps_have_the_colours_of_this_rice(self):
        for name in ("Fumetti Night", "Nordic Calm"):
            r = rice(name)
            r.desktop["gtk_theme"] = "LinuxRicer"
            self.assertEqual(self.skin.Skin(r, self.window()).gtk(), {}, "not those of the rice that was applied last")
            r.desktop["gtk_theme"] = "Ready-Made"
            self.assertEqual(self.skin.Skin(r, self.window()).gtk()["bg"], "#173e2b", "a theme you chose shows as it is")
            self.assertEqual(self.skin.Skin(r, self.window("gtk_theme")).gtk(), {}, "unless LinuxRicer makes one from the rice")

    def test_bar_and_dock_are_those_of_your_desktop(self):
        """Also in the first seconds, when nobody knows yet what is installed."""
        def there(desktop: str, *found: str):
            with mock.patch.dict(os.environ, {"XDG_CURRENT_DESKTOP": desktop, "XDG_SESSION_TYPE": "x11"}):
                env = E.session()
            return mock.Mock(detections={k: mock.Mock(installed=True) for k in found}, relevant=lambda m: planner.relevant(m, env), module_on=lambda _m: True, env=env)
        for name in ("Nordic Calm", "Fumetti", "CyberNetrunner"):
            for desktop, found, bar, dock in (("XFCE", (), "xfce_panel", "xfce_panel"), ("XFCE", ("xfce_panel",), "xfce_panel", "xfce_panel"),
                                              ("XFCE", ("xfce_panel", "plank"), "xfce_panel", "plank"), ("XFCE", ("xfce_panel", "dash_to_dock"), "xfce_panel", "xfce_panel"),
                                              ("ubuntu:GNOME", (), "openbar", "dash_to_dock"), ("ubuntu:GNOME", ("dash_to_dock", "openbar"), "openbar", "dash_to_dock")):
                skin = self.skin.Skin(rice(name), there(desktop, *found))
                self.assertEqual((skin.part("bar"), skin.part("dock")), (bar, dock), (name, desktop, found))

    def test_folders_are_yours_again_in_an_ordinary_rice(self):
        r = rice("Nordic Calm")
        r.desktop["icon_theme"] = "LinuxRicer-Christmas"
        with mock.patch.object(self.skin, "themed_icon", lambda theme, name: theme):
            self.assertEqual(self.skin.Skin(r, self.window("drawn_icons")).icon("folder"), "Papirus")
            self.assertEqual(self.skin.Skin(r, self.window()).icon("folder"), "LinuxRicer-Christmas", "nothing would bring them back")

    def test_a_first_start_takes_over_only_what_was_yours(self):
        yours = self.app._your_themes
        self.assertEqual(yours({"gtk_theme": "LinuxRicer", "icon_theme": "LinuxRicer-Christmas", "cursor_theme": "LinuxRicer-Cursors"}),
                         {"gtk_theme": "", "icon_theme": "Papirus", "cursor_theme": ""})
        self.assertEqual(yours({"gtk_theme": "Arc", "icon_theme": "Tela", "cursor_theme": ""}), {"gtk_theme": "Arc", "icon_theme": "Tela", "cursor_theme": ""})


class TestTmux(unittest.TestCase):
    def bars(self):
        for d in RICES.values():
            if d["style"]["flavor"] in DRAWN:
                p = rice(d["name"]).palette
                yield d["name"], d["style"]["flavor"], p.roles(), p.dark

    def test_words_can_be_read(self):
        for name, look, c, dark in self.bars():
            b = lines.bar(look, c, dark)
            for cell in (*b.left, *b.right, *b.tab, *b.here, b.prefix):
                if cell.text.strip():
                    word = re.search(r"\w", cell.text.replace("{fuse}", ""))  # the rest is ornament: seen, not read
                    with self.subTest(rice=name, text=cell.text):
                        self.assertGreaterEqual(C.contrast(cell.fg, cell.bg or b.bg), 4.4 if word else 2)

    def test_edges_have_the_colours_of_what_is_beside_them(self):
        for name, look, c, dark in self.bars():
            b = lines.bar(look, c, dark)
            for cells in (b.left, b.right, b.tab, b.here):
                for x in lines.steps(b, cells):
                    if isinstance(x, tuple):
                        self.assertIn(x[0], lines.EDGES)
                        self.assertNotEqual(x[1], x[2], f"{name}: an edge nobody sees")

    def test_tmux_reads_them(self):
        if not shutil.which("tmux"):
            self.skipTest("no tmux")
        d = Path(tempfile.mkdtemp(prefix="lr-tmux-"))
        self.addCleanup(shutil.rmtree, d)
        env = {**os.environ, "TMUX_TMPDIR": str(d), "TERM": "xterm-256color"}
        env.pop("TMUX", None)
        t = ["tmux", "-L", "t", "-f", "/dev/null"]
        self.addCleanup(subprocess.run, [*t, "kill-server"], env=env, capture_output=True)
        subprocess.run([*t, "new", "-d", "-s", "work", "-x", "120", "-y", "5", "sleep 60"], env=env, check=True)
        for name, look, c, dark in self.bars():
            for nerd in (True, False):
                f = d / "bar.conf"
                f.write_text("\n".join(lines.tmux(look, c, dark, nerd)) + "\n")
                r = subprocess.run([*t, "source-file", str(f)], env=env, capture_output=True, text=True)
                self.assertEqual((r.returncode, r.stderr), (0, ""), name)
                for option in ("status-left", "status-right", "window-status-format", "window-status-current-format"):
                    text = subprocess.run([*t, "display", "-p", f"#{{E:{option}}}"], env=env, capture_output=True, text=True).stdout
                    self.assertTrue(re.sub(r"#\[[^]]*\]", "", text).strip(), (name, option))
                    self.assertNotRegex(text, r"\{(session|name|dir|clock|fuse)\}", name)
                    if not nerd:
                        self.assertFalse(set(text) & set("\ue0b0\ue0b2\ue0b4\ue0b6\ue0ba\ue0bc"), name)


class TestOpenShells(unittest.TestCase):
    def test_an_open_shell_follows_the_next_rice(self):
        if not shutil.which("zsh"):
            self.skipTest("no zsh")
        from linuxricer.modules import shells
        d = Path(tempfile.mkdtemp(prefix="lr-zsh-"))
        self.addCleanup(shutil.rmtree, d)
        (d / "one").write_text("PROMPT='one '\nRPROMPT='side'\n" + shells.FOLLOW)
        (d / "two").write_text("PROMPT='two '\n" + shells.FOLLOW)
        os.utime(d / "two", (1_000_000_000, 1_000_000_000))
        hooks = "for f in $precmd_functions; do $f; done"
        script = (f"cp -p {d}/one {d}/theme; source {d}/theme; {hooks}; print -r -- $PROMPT$RPROMPT; cp -p {d}/two {d}/theme; {hooks}; print -r -- $PROMPT$RPROMPT; "
                  f"mv {d}/theme {d}/gone; {hooks}; print -r -- $PROMPT $#precmd_functions")
        r = subprocess.run(["zsh", "-f", "-c", script], capture_output=True, text=True, timeout=20)
        self.assertEqual((r.stdout.splitlines(), r.stderr), (["one side", "two ", "two  1"], ""))


if __name__ == "__main__":
    unittest.main()
