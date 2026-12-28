"""Programs that are open, or have changed the way they read their files: Obsidian, the Xfce panel, Hyprland, hyprpaper, Polybar."""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _isolated import TMP_HOME  # noqa: E402  first: a throw-away HOME

from linuxricer import modules as M, preview  # noqa: E402
from linuxricer.core import actions, color as C, desktop as D, env as E, fsutil, history, packages, paths, ports, refresh, runner  # noqa: E402
from linuxricer.core import obsidian_themes as OT  # noqa: E402
from linuxricer.core.actions import Command, FileWrite  # noqa: E402
from linuxricer.core.schemes import BUILTIN, find  # noqa: E402
from linuxricer.core.settings import Settings  # noqa: E402
from linuxricer.core.state import Rice, shipped_rices  # noqa: E402
from linuxricer.engine import daynight, planner  # noqa: E402
from linuxricer.engine.session import Engine  # noqa: E402
from linuxricer.modules import desktops, editors, gnome, panels, sky, terminals, wayland, x11  # noqa: E402
from linuxricer.modules.drawn import css, icons, symbols  # noqa: E402
from linuxricer.modules.drawn.looks import LOOKS  # noqa: E402

H = Path(TMP_HOME)
RICES = {d["name"]: d for d in shipped_rices()}
ENV = E.Environment()


def rice(name: str, called: str = "") -> Rice:
    r = Rice()
    r.load_dict({**RICES[name], **({"name": called} if called else {})}, trusted=True)
    return r


def files(plan) -> dict[Path, str]:
    return {Path(a.path): a.resolve().decode("utf-8", "replace") for a in plan.actions if isinstance(a, FileWrite)}


class Vaults(unittest.TestCase):
    def setUp(self):
        self.vault = Path(tempfile.mkdtemp(prefix="vault-", dir=H))
        self.known(self.vault)
        self.addCleanup((paths.CONFIG / "obsidian/obsidian.json").unlink, True)

    def known(self, *vaults):
        for v in vaults:
            (v / ".obsidian").mkdir(exist_ok=True)
        f = paths.CONFIG / "obsidian/obsidian.json"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps({"vaults": {str(i): {"path": str(v)} for i, v in enumerate(vaults)}}))

    def plan(self, r):
        return M.get("obsidian").build(r, ENV)

    def chosen(self, r) -> str:
        got = files(self.plan(r))
        name = json.loads(got[self.vault / ".obsidian/appearance.json"])["cssTheme"]
        there = self.vault / ".obsidian/themes" / name
        self.assertIn(there / "theme.css", got)
        self.assertEqual(json.loads(got[there / "manifest.json"])["name"], name, "Obsidian lists a theme only when the two are the same")
        return name


class TestObsidian(Vaults):
    def test_every_rice_names_a_theme_it_brings(self):
        for name in RICES:
            with self.subTest(name):
                self.assertNotEqual(self.chosen(rice(name)), "LinuxRicer")

    def test_a_recoloured_theme_is_called_what_the_rice_is_called(self):
        self.assertEqual(self.chosen(rice("Tasogare")), "Tasogare")
        for called, folder in (("Rosé / Dawn: 2", "Rosé Dawn 2"), ("../../etc", "etc"), ("...", "LinuxRicer"), ("con", "con rice"), ("Wildstyle", "Wildstyle (LinuxRicer)")):
            self.assertEqual(self.chosen(rice("Tasogare", called)), folder, called)

    def test_somebody_elses_theme_is_not_overwritten(self):
        theirs = self.vault / ".obsidian/themes/Tasogare"
        theirs.mkdir(parents=True)
        (theirs / "theme.css").write_text("theirs")
        (theirs / "manifest.json").write_text('{"name": "Tasogare", "author": "Somebody"}')
        self.assertEqual(self.chosen(rice("Tasogare")), "Tasogare (LinuxRicer)")
        for path, text in files(self.plan(rice("Tasogare"))).items():
            self.assertNotEqual(path.parent, theirs)
            if path.parent.name == "Tasogare (LinuxRicer)":
                path.parent.mkdir(exist_ok=True)
                path.write_text(text)
        self.assertEqual(self.chosen(rice("Tasogare")), "Tasogare (LinuxRicer)", "the second time it is ours")

    def test_an_open_obsidian_is_told_last(self):
        for name in ("Tasogare", "Kemet"):
            last = self.plan(rice(name)).actions[-1]
            self.assertIsInstance(last, Command)
            self.assertEqual(last.argv[1:], [str(Path(refresh.__file__)), "obsidian", str(self.vault)])
            self.assertFalse(last.only_if_changed)

    def test_the_sign_for_obsidian_comes_and_goes(self):
        seen = []
        unlink = Path.unlink
        with mock.patch.object(Path, "unlink", lambda p, *a: seen.append((p.name, p.exists())) or unlink(p, *a)):
            self.assertEqual(refresh.main(["obsidian", str(self.vault), str(H / "gone")]), 0)
        self.assertEqual(seen, [("themes-linuxricer.css", True)])
        self.assertEqual([p.name for p in (self.vault / ".obsidian").iterdir()], [])
        mine = self.vault / ".obsidian/themes-linuxricer.css"
        mine.write_text("a file of yours")
        refresh.main(["obsidian", str(self.vault)])
        self.assertEqual(mine.read_text(), "a file of yours")

    def test_a_vault_outside_your_home_is_named(self):
        with tempfile.TemporaryDirectory() as tmp:
            away = Path(tmp).resolve() / "Notes"
            away.mkdir()
            self.known(self.vault, away)
            plan = self.plan(rice("Tasogare"))
        self.assertIn(str(away), " ".join(plan.notes))
        self.assertFalse([p for p in files(plan) if away in p.parents])
        self.assertTrue([p for p in files(plan) if self.vault in p.parents])

    def test_the_bundled_themes_have_the_name_of_their_folder(self):
        for name, info in OT.index().items():
            self.assertEqual(json.loads(OT.theme_files(name)["manifest.json"])["name"], name, info["dir"])


class TestRepairAfterAnUpdate(Vaults):
    def test_a_setting_never_names_a_theme_that_is_not_there(self):
        """1.11.2 put every recoloured theme in a folder called LinuxRicer. Put back by this version, the setting names another one."""
        r, eng = rice("Tasogare"), Engine(Settings(), sleep=lambda _s: None)
        with mock.patch.object(editors, "_own_theme_name", lambda *_a: "LinuxRicer"):
            eng.apply(planner.build(["obsidian"], r, ENV).plans, "Tasogare", r, ENV)
            self.assertEqual(eng.check(ENV), [])
        setting, new = self.vault / ".obsidian/appearance.json", self.vault / ".obsidian/themes/Tasogare"
        setting.write_text('{"cssTheme": "", "theme": "moonstone"}')
        out = eng.repair(eng.check(ENV), ENV)
        self.assertEqual(json.loads(setting.read_text())["cssTheme"], "Tasogare")
        self.assertEqual({p.name for p in new.iterdir()}, {"theme.css", "manifest.json", "LICENSE"})
        self.assertEqual(eng.check(ENV), [])
        (new / "theme.css").write_text("x")
        self.assertEqual([d.name.rsplit("/", 2)[1:] for d in eng.check(ENV)], [["Tasogare", "theme.css"]], "and it is watched")
        eng.repair(eng.check(ENV), ENV)
        eng.undo(history.get(out.result.txn_id))
        self.assertEqual(setting.read_text(), '{"cssTheme": "", "theme": "moonstone"}')
        self.assertEqual(eng.check(ENV), [])


class TestPanel(unittest.TestCase):
    """`xfce4-panel -r` starts the new one while the old one still has its place: every now and then both ended."""

    def restart(self, ends=True, starts=(True,), session_starts_one=False):
        now, asked, started = {"7": Path("/proc/7")}, [], []
        tries = iter(starts)

        def run(argv, **_k):
            asked.append(argv)
            if ends:
                now.clear()
                if session_starts_one:
                    now["8"] = Path("/proc/8")
            return runner.Result(True, 0, "", "")

        def popen(argv, env, **_k):
            self.assertFalse(now, "never two at once")
            started.append(env)
            if next(tries, False):
                now["9"] = Path("/proc/9")
        clock = iter(range(100_000))
        p = refresh.Panel.__new__(refresh.Panel)
        with mock.patch.object(refresh, "_mine", lambda _n: dict(now)), mock.patch.object(p, "owner", lambda: f":1.{next(iter(now))}" if now else ""), \
                mock.patch.object(p, "surroundings", lambda _p: {"FROM": "the old one"}), mock.patch.object(refresh.runner, "run", run), \
                mock.patch.object(refresh.subprocess, "Popen", popen), mock.patch.object(refresh.time, "sleep", lambda _s: None), \
                mock.patch.object(refresh.time, "monotonic", lambda: next(clock)), mock.patch.object(refresh.signal, "signal", lambda *_a: None):
            return p.restart(), asked, started

    def test_the_new_one_starts_when_the_old_one_is_gone(self):
        self.assertEqual(self.restart(), ("", [["xfce4-panel", "-q"]], [{"FROM": "the old one"}]))

    def test_it_tries_again(self):
        said, _asked, started = self.restart(starts=(False, True))
        self.assertEqual((said, len(started)), ("", 2))
        said, _asked, started = self.restart(starts=())
        self.assertEqual(len(started), 3)
        self.assertIn("xfce4-panel", said)

    def test_the_session_can_be_first(self):
        self.assertEqual(self.restart(session_starts_one=True)[::2], ("", []))

    def test_an_old_one_that_stays_is_left_alone(self):
        said, _asked, started = self.restart(ends=False)
        self.assertEqual(started, [])
        self.assertIn("log in again", said)

    def test_it_starts_with_what_the_old_one_was_started_with(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "environ").write_bytes(b"A=1\0B=x=y\0DESKTOP_AUTOSTART_ID=abc\0broken\0")
            self.assertEqual(refresh.Panel.surroundings(Path(tmp)), {"A": "1", "B": "x=y"})

    def test_undoing_an_older_change_uses_it_too(self):
        ran = []
        with mock.patch.object(history.runner, "run", lambda argv, **_k: ran.append(argv) or runner.Result(True, 0, "", "")):
            history.run_commands([{"argv": ["xfce4-panel", "-r"], "optional": True}, {"argv": ["true"], "optional": True}])
        self.assertEqual([a[-1] for a in ran], ["panel", "true"])

    def listing(self, text: str, ok: bool = True):
        return mock.patch.object(D.runner, "run", lambda argv, **_k: runner.Result(ok, 0 if ok else 1, text, ""))

    def test_the_bar_at_the_top_is_not_as_high_as_the_dock(self):
        here, r = E.Environment(desktop="xfce", session="x11"), rice("Tasogare")
        for comma in ".,":  # some languages
            listed = (f"/panels/panel-1/length    100{comma}000000\n/panels/panel-1/position  p=6;x=0;y=0\n/panels/panel-1/size      26\n"
                      f"/panels/panel-2/length    1{comma}000000\n/panels/panel-2/position  p=10;x=0;y=0\n")
            with self.listing(listed):
                panel, looks = ([(a.prop[len("/panels/panel-"):], a.values[0][1]) for a in acts if isinstance(a, actions.Xfconf) and a.prop.startswith("/panels/panel-") and a.prop.endswith("size")]
                                for acts in (M.get("xfce_panel").build(r, here).actions, D.icon_size_actions(here, r)))
            self.assertEqual(dict(panel), {"1/size": "30", "1/icon-size": "20", "2/size": "44", "2/icon-size": "32"})
            self.assertEqual(dict(looks), {"1/icon-size": "20", "2/icon-size": "32"}, "both must say the same")

    def test_docklike_gets_the_colours_of_the_rice_and_keeps_its_programs(self):
        f = paths.CONFIG / "xfce4/panel/docklike-3.rc"
        with self.listing("/plugins/plugin-1            whiskermenu\n/plugins/plugin-3            docklike\n/plugins/plugin-3/docklike   true\n/plugins/plugin-30           docklike-other\n"):
            self.assertEqual(D.xfce_plugins(), {"1": "whiskermenu", "3": "docklike", "30": "docklike-other"})
            plan = M.get("xfce_panel").build(rice("Wildstyle Graffiti"), E.Environment(desktop="xfce", session="x11"))
        write, = [a for a in plan.actions if isinstance(a, FileWrite) and a.path == f]
        c = rice("Wildstyle Graffiti").palette.roles()
        colours = ["indicatorColor=rgb({},{},{})".format(*C.to_rgb(c["accent"])), "inactiveColor=rgb({},{},{})".format(*C.to_rgb(c["accent2"]))]
        self.assertEqual(write.resolve(b"[user]\npinned=/usr/share/applications/thunar.desktop;\nindicatorColor=rgb(1,2,3)\n").decode().splitlines(),
                         ["[user]", "pinned=/usr/share/applications/thunar.desktop;", *colours])
        self.assertEqual(write.resolve(None).decode().splitlines(), ["[user]", *colours])

    def test_the_menu_and_show_desktop_have_a_picture_of_their_own_in_every_rice(self):
        here, made = E.Environment(desktop="xfce", session="x11"), {}
        with self.listing("/plugins/plugin-1   whiskermenu\n/plugins/plugin-1/button-icon   /home/me/tux.png\n/plugins/plugin-2   applicationsmenu\n/plugins/plugin-7   showdesktop\n"):
            for name in RICES:
                r = rice(name)
                look, p = r.style["flavor"], r.palette
                for what in ("menu", "show"):
                    data = icons.emblem(look, what, p)
                    made.setdefault((look if look in LOOKS else "", what), []).append(data)
            plan = M.get("xfce_panel").build(rice("Christmas Night"), here)
            r = rice("Christmas Night")
            r.modules["xfce_panel"] = {"buttons": False}
            left = M.get("xfce_panel").build(r, here)
        self.assertEqual(len(made), 2 * len(LOOKS) + 2)
        self.assertEqual(len({v[0] for v in made.values()}), len(made), "no two looks share one")
        for (look, what), pictures in made.items():
            with self.subTest(look=look, what=what):
                ET.fromstring(pictures[0])
                self.assertNotIn(pictures[0], [icons.svg(look, x, icons.tint(look, find(icons.HOME[look]))).encode() for x in ("folder", "desktop", "home")] if look else [], "not a folder")
        panel = paths.APP_DATA / "panel"
        self.assertEqual({a.prop: a.values for a in plan.actions if isinstance(a, actions.Xfconf) and a.prop.endswith("button-icon")},
                         {f"/plugins/plugin-{i}/button-icon": [("string", str(panel / "menu.svg"))] for i in (1, 2)})
        self.assertLessEqual({panel / "menu.svg", panel / "show.svg"}, set(files(plan)))
        self.assertIn((panel / "show.svg").as_uri(), files(plan)[paths.CONFIG / "gtk-3.0/gtk.css"])
        self.assertEqual([a for a in left.actions if "button-icon" in getattr(a, "prop", "") or str(getattr(a, "path", "")).startswith(str(panel))], [], "yours stay")

    def test_words_on_a_bar_you_can_see_through_have_the_colour_of_the_bar_around_them(self):
        r, here = rice("Christmas Night"), E.Environment(desktop="xfce", session="x11")
        for opacity, there in ((0.0, True), (0.95, False)):
            r.modules["xfce_panel"] = {"opacity": opacity, "buttons": False}
            with self.listing(""):
                self.assertEqual("text-shadow" in files(M.get("xfce_panel").build(r, here))[paths.CONFIG / "gtk-3.0/gtk.css"], there)

    def test_which_panel_is_a_bar(self):
        def bars(*panels):
            listed = "/panels  <<UNSUPPORTED>>\n" + "".join(
                f"/panels/panel-{i}/length  {n}\n/panels/panel-{i}/position  {p};x=5;y={y}\n/panels/panel-{i}/mode  {mode}\n" for i, (n, p, y, mode) in enumerate(panels, 1))
            with self.listing(listed):
                return list(D.xfce_panels().values())
        self.assertEqual(bars((100, "p=6", 0, 0)), [True])
        self.assertEqual(bars((100, "p=0", 13, 0)), [True], "put at the top by hand")
        self.assertEqual(bars((100, "p=8", 0, 0)), [False], "the only one, at the bottom: a task bar, which people want big")
        self.assertEqual(bars((100, "p=8", 0, 0), (10, "p=9", 0, 0)), [True, False], "the dock is the other one")
        self.assertEqual(bars((100, "p=1", 0, 1)), [False], "upright")
        self.assertEqual(bars(*[(1, "p=10", 0, 0)] * 11), [False] * 11)
        with self.listing("", ok=False):
            self.assertEqual(D.xfce_panels(), {"1": False}, "without xfconf")

    def test_no_plan_restarts_it_the_old_way(self):
        plan = M.get("xfce_panel").build(rice("Tasogare"), E.Environment(desktop="xfce", session="x11"))
        self.assertEqual([a.argv[-1] for a in plan.actions if isinstance(a, Command)], ["panel"])


class TestUserThemes(unittest.TestCase):
    """Installed and switched off is what Ubuntu and Debian have: GNOME's bar stayed black and nobody was told."""

    def plan(self, enabled):
        ext = None if enabled is None else mock.Mock(enabled=enabled)
        with mock.patch.object(gnome.gnome_ext, "find", lambda _u: ext), mock.patch.object(gnome.E, "has_key", lambda *_a: ext is not None):
            return M.get("gnome_shell").build(rice("Christmas Night"), E.Environment(desktop="gnome", session="wayland"))

    def test_it_is_switched_on_and_off_again(self):
        got = [a for a in self.plan(False).actions if isinstance(a, Command) and a.argv[0] == "gnome-extensions"]
        self.assertEqual([(a.argv, a.undo, a.rerun_on_restore) for a in got], [(["gnome-extensions", "enable", gnome.USER_THEMES], ["gnome-extensions", "disable", gnome.USER_THEMES], False)])

    def test_nothing_to_do_or_not_there(self):
        for enabled in (True, None):
            self.assertEqual([a for a in self.plan(enabled).actions if isinstance(a, Command) and a.argv[0] == "gnome-extensions"], [])
        self.assertIn("User Themes", " ".join(self.plan(None).notes))


class TestPtyxis(unittest.TestCase):
    def test_one_that_was_never_opened_gets_its_first_profile(self):
        for known, uuid in (({}, "4c696e75785269636572507479786973"), ({"profile-uuids": "['abc']"}, "abc"), ({"default-profile-uuid": "'def'", "profile-uuids": "['abc', 'def']"}, "def")):
            with mock.patch.object(terminals, "dconf_read", lambda key: known.get(key.rsplit("/", 1)[1])):
                got = {a.key.removeprefix("/org/gnome/Ptyxis/"): a.value for a in M.get("ptyxis").build(rice("Tasogare"), E.Environment(desktop="gnome", session="wayland")).actions if isinstance(a, actions.DconfWrite)}
            self.assertEqual(got[f"Profiles/{uuid}/palette"], "'linuxricer'")
            self.assertEqual([got.get("default-profile-uuid"), got.get("profile-uuids")], [None, None] if known else [f"'{uuid}'", f"['{uuid}']"])


class TestGraffitiTheme(unittest.TestCase):
    def test_links_have_a_colour_and_nothing_is_outdated(self):
        made = files(M.get("gtk_theme").build(rice("Graffiti2"), E.Environment(desktop="xfce", session="x11")))
        sheets = [t for f, t in made.items() if f.parts[-2:] == ("gtk-3.0", "gtk.css")]
        self.assertTrue(sheets)
        for text in sheets:
            self.assertNotIn("-GtkWidget-", text, "GTK 3 warns about these in every program, and passes over them")
            self.assertRegex(text, r"\*:link[^{]*\{ color: @gf_cyan")


class TestYazi(unittest.TestCase):
    def test_every_rule_for_files_has_the_new_name_and_the_old_one(self):
        """With "name" alone Yazi 26.9 stops with a parse error: Tokyo Neon did that, its theme comes from Tokyo Night."""
        brought = set()
        for p in BUILTIN:
            r = Rice()
            r.palette = p
            made = files(M.get("yazi").build(r, E.Environment(desktop="xfce", session="x11")))
            rules = tomllib.loads(next(t for f, t in made.items() if f.name == "flavor.toml"))["filetype"]["rules"]
            self.assertFalse([x for x in rules if x.get("name") != x.get("url") or not (x.get("url") or x.get("mime"))], p.name)
            if ports.text(p, "yazi"):
                brought.add(ports.family(p))
        self.assertGreaterEqual(len(brought), 6, "the test has to reach the themes that come with a palette")


class TestPlasma(unittest.TestCase):
    def build(self, mid, desktop):
        return M.get(mid).build(rice("Fumetti"), E.Environment(desktop=desktop, session="x11"))

    def test_no_drawing_that_qt_can_not_cut_out(self):
        for desktop, cut in (("kde", False), ("xfce", True)):
            made = {Path(a.path): a.resolve() for a in self.build("drawn_icons", desktop).actions if isinstance(a, FileWrite)}
            self.assertEqual(any(b"clip-path" in d for f, d in made.items() if f.suffix == ".svg"), cut, desktop)
            self.assertTrue(any(f.stem == "folder" for f in made))
            for name in ("user-desktop-symbolic.svg", "folder-documents-symbolic.svg", "go-next-symbolic-rtl.svg"):
                small = next(d for f, d in made.items() if f.name == name)
                root = ET.fromstring(small)
                if desktop == "kde":   # Qt reads from top to bottom: the style before the shapes that use it, and nothing on the outermost element
                    self.assertEqual([(x.tag.split("}")[1], x.get("fill"), x.get("class")) for x in root], [("style", None, None), ("g", "currentColor", "ColorScheme-Text")], name)
                self.assertEqual(root.get("fill"), None if desktop == "kde" else "#222222", name)
            index = next(d for f, d in made.items() if f.name == "index.theme").decode()
            self.assertIn("\nFollowsColorScheme=true\n", index, "or Breeze's own icons are black on black")

    def test_the_pointer_is_where_plasma_looks(self):
        for desktop, there in (("kde", paths.HOME / ".icons"), ("xfce", paths.DATA / "icons")):
            made = [Path(a.path) for a in self.build("cursor_theme_gen", desktop).actions if isinstance(a, FileWrite) and str(a.path).endswith("LinuxRicer-Cursors/index.theme")]
            self.assertEqual(made, [there / "LinuxRicer-Cursors/index.theme"])


    def test_a_running_plasma_is_told_and_all_its_fonts_are_ours(self):
        got = D.appearance_actions(E.Environment(desktop="kde", session="x11"), rice("Fumetti"), {"icons", "fonts"})
        write, = [a for a in got if isinstance(a, FileWrite) and Path(a.path).name == "kdeglobals"]
        text = write.resolve(b"[General]\nmenuFont=Noto Sans,10\n").decode()
        for key, font in (("font", "Balsamiq Sans"), ("menuFont", "Balsamiq Sans"), ("toolBarFont", "Balsamiq Sans"), ("smallestReadableFont", "Balsamiq Sans"), ("fixed", "ComicShannsMono Nerd Font Mono"), ("activeFont", "Londrina Solid")):
            self.assertIn(f"\n{key}={font},", text)
        self.assertEqual([(a.argv[-1], a.only_if_changed) for a in got if isinstance(a, Command) and a.argv[-1] == "plasma"], [("plasma", (paths.CONFIG / "kdeglobals",))])

    def test_qt_programs_outside_plasma(self):
        installed = mock.patch.object(desktops.runner, "which", lambda n: f"/usr/bin/{n}" if n in ("qt5ct", "qt6ct", "kate") else None)
        r = rice("Fumetti")
        r.desktop["icon_theme"] = icons = "Papirus"
        with installed:
            look = D.appearance_actions(E.Environment(desktop="xfce", session="x11"), r, {"icons", "fonts"})
            plasma = D.appearance_actions(E.Environment(desktop="kde", session="x11"), r, {"icons", "fonts"})
            colours = self.build("qt", "xfce").actions
            theirs = self.build("qt", "kde").actions
        self.assertFalse([a for a in (*plasma, *theirs) if isinstance(a, FileWrite) and Path(a.path).name == "qt6ct.conf" and b"icon_theme" in a.resolve(b"")])
        self.assertFalse([a for a in theirs if isinstance(a, FileWrite) and Path(a.path).name in ("kdeglobals", "katerc")], "the Plasma target does it")
        text = {}
        for a in (*look, *colours):
            if isinstance(a, FileWrite):
                text[Path(a.path).name] = a.resolve(text.get(Path(a.path).name, "").encode()).decode()
        for tool, line in (("qt5ct", ",-1,5,50,0,0,0,0,0"), ("qt6ct", ",-1,5,400,0,0,0,0,0,0,0,0,0,0,1")):
            t = text[f"{tool}.conf"]
            self.assertEqual(fsutil.ini_get(t, "Appearance", "icon_theme"), icons)
            self.assertEqual(fsutil.ini_get(t, "Appearance", "custom_palette"), "true")
            for key, role in (("general", "ui"), ("fixed", "mono")):   # without the quotes Qt reads a list of words
                self.assertEqual(fsutil.ini_get(t, "Fonts", key), f'"{r.fonts[role]},{int(r.fonts[role + "_size"])}{line}"')
        self.assertEqual(fsutil.ini_get(text["kdeglobals"], "Icons", "Theme"), icons)
        self.assertEqual(fsutil.ini_get(text["kdeglobals"], "Colors:View", "ForegroundNormal"), ",".join(map(str, C.to_rgb(r.palette.fg))))
        self.assertEqual(fsutil.ini_get(text["katerc"], "KTextEditor Renderer", "Color Theme"), "LinuxRicer")

    def test_dolphin_alone_is_enough(self):
        xfce, plasma = (E.Environment(desktop=d, session="x11") for d in ("xfce", "kde"))
        qt = M.get("qt")
        with mock.patch.object(desktops.runner, "which", lambda n: "/usr/bin/dolphin" if n == "dolphin" else None):
            self.assertTrue(qt.detect(xfce).installed)
            self.assertFalse(qt.detect(plasma).installed, "the Plasma target does it")
            for both, name in ((False, "LinuxRicer"), (True, None)):
                with mock.patch.object(desktops, "_plasma_too", lambda both=both: both):
                    made = files(self.build("qt", "xfce"))
                self.assertEqual({f.name for f in made}, {"kdeglobals", "LinuxRicer.colors"})
                text = made[paths.CONFIG / "kdeglobals"]
                self.assertEqual(fsutil.ini_get(text, "UiSettings", "ColorScheme"), name, "in Plasma it would win over what you choose there")
            self.assertEqual(fsutil.ini_get(made[paths.DATA / "color-schemes/LinuxRicer.colors"], "General", "Name"), "LinuxRicer")
            drawn = files(self.build("drawn_icons", "xfce"))
            self.assertFalse([f for f, text in drawn.items() if "clip-path" in text], "Qt can't cut")

    def test_the_signs_of_gnome_follow_the_words_in_qt(self):
        """Kate asks for dialog-warning-symbolic. Our looks don't draw it, and Adwaita's is black on a dark window."""
        there = Path(tempfile.mkdtemp(dir=H))
        head = '<?xml version="1.0" encoding="UTF-8"?>\n<svg height="16px" viewBox="0 0 16 16" width="16px" xmlns="http://www.w3.org/2000/svg">\n'
        (there / "dialog-warning-symbolic.svg").write_text(head + '<path d="m 1 1 h 4 v 4 z" fill="#2e3436"/>\n</svg>\n')
        (there / "dialog-error-symbolic.svg").write_text(head + '<path d="m 1 1 h 4 v 4 z" fill="#ff0000"/>\n</svg>\n')
        with mock.patch.object(icons, "ADWAITA_SIGNS", there):
            made = icons.for_qt({})
        self.assertEqual(list(made), ["symbolic/dialog-warning-symbolic.svg"], "one with colours of its own keeps them")
        root = ET.fromstring(made["symbolic/dialog-warning-symbolic.svg"])
        self.assertEqual([(x.tag.split("}")[1], x.get("fill"), x.get("class")) for x in root], [("style", None, None), ("g", "currentColor", "ColorScheme-Text")])
        self.assertFalse([x for x in root.iter() if x.get("fill") not in (None, "currentColor")])
        with mock.patch.object(icons, "ADWAITA_SIGNS", there / "none"):
            self.assertEqual(icons.for_qt({}), {}, "no Adwaita, no signs")

    def test_nothing_of_qt_where_no_program_wants_it(self):
        with mock.patch.object(desktops.runner, "which", lambda _n: None):
            got = D.appearance_actions(E.Environment(desktop="xfce", session="x11"), rice("Fumetti"), {"icons", "fonts"})
            self.assertFalse(M.get("qt").detect(E.Environment(desktop="xfce", session="x11")).installed)
        self.assertFalse([a for a in got if isinstance(a, FileWrite) and Path(a.path).name in ("qt5ct.conf", "qt6ct.conf", "kdeglobals")])

    def test_kate_gets_the_colours_and_keeps_its_settings(self):
        with mock.patch.object(desktops.runner, "which", lambda n: f"/usr/bin/{n}" if n == "kate" else None):
            plan = self.build("kde", "kde")
        got = {Path(a.path).name: a for a in plan.actions if isinstance(a, FileWrite)}
        self.assertNotIn("kwriterc", got)
        theme, c = json.loads(got["LinuxRicer.theme"].resolve()), rice("Fumetti").palette.roles()
        self.assertEqual((theme["metadata"]["name"], theme["editor-colors"]["background-color"], theme["text-styles"]["Normal"]["text-color"]), ("LinuxRicer", c["bg"], c["fg"]))
        self.assertEqual(got["katerc"].resolve(b"[General]\nShow Menu Bar=false\n[KTextEditor Renderer]\nColor Theme=Breeze Dark\n").decode().replace("\n\n", "\n"),
                         "[General]\nShow Menu Bar=false\n[KTextEditor Renderer]\nColor Theme=LinuxRicer\nAuto Color Theme Selection=false\n")


SHEET = """stage {
  color: white; }
.popup-menu-content { background-color: #242424; border: 1px solid #333333; border-radius: 16px; box-shadow: 0 0 6px rgba(0, 0, 0, 0.5); }
  .popup-menu-item:active { background-color: #393939; }
.panel-top, .panel-bottom { color: white; background-color: #1a1a1a; }
.dialog .dialog-button:default { color: white; background-color: #3584e4; }
.dialog .dialog-button:destructive-action { color: white; background-color: #c01c28; }
.check-box StBin { background-image: url("checkbox-off.svg"); }
.ripple-box { background-image: url("corner-ripple.png"); }
"""


class TestCinnamonAndMate(unittest.TestCase):
    def theme(self, name, desktop, sheet=None):
        with mock.patch.object(panels.cinnamon, "__defaults__", (sheet or Path("/nowhere"),)):
            plan = M.get("gtk_theme").build(rice(name), E.Environment(desktop=desktop, session="x11"))
        return {str(Path(a.path).relative_to(paths.DATA / "themes/LinuxRicer")): a.resolve() for a in plan.actions if isinstance(a, FileWrite) and "themes/LinuxRicer" in str(a.path)}

    def test_the_wallpaper_shows_through_the_desktop_of_cinnamon(self):
        """It is a window of Nemo with a notebook in it, and a notebook has a ground of its own in each of our styles."""
        for name in ("Christmas Night", "Nordic Calm", "Wildstyle Graffiti", "Starfield Void"):
            sheet = self.theme(name, "cinnamon")["gtk-3.0/gtk.css"].decode()
            rule = sheet[sheet.rindex("window.background.nemo-desktop-window,"):]
            self.assertIn("nemo-desktop-window notebook > stack {", rule)
            self.assertIn("background-color: transparent", rule)
            self.assertEqual([x for x in re.findall(r"[^,{}]+(?=[,{])", rule) if "notebook" in x and "nemo-desktop-window" not in x], [], "nothing may come after it")

    def test_a_frame_around_other_windows_has_no_shadow(self):
        for name in ("Christmas Night", "Nordic Calm"):
            self.assertRegex(self.theme(name, "cinnamon")["gtk-3.0/gtk.css"].decode(), r"(?m)^\.ssd decoration \{ box-shadow: none; margin: 0; \}")

    def test_lines_around_a_window_lie_the_right_way_round_in_gtk3(self):
        """It paints the last shadow of a list on top, CSS and GTK 4 the first. Three lines were one broad one."""
        for name in RICES:
            sheet = self.theme(name, "xfce")["gtk-3.0/gtk.css"].decode()
            for lines in re.findall(r"(?m)^decoration \{ border-radius: \d+px; box-shadow: ([^;]+);", sheet):
                wide = [int(w) for w in re.findall(r"(?:^|, )0 0 0 (\d+)px", lines)]
                self.assertEqual(wide, sorted(wide, reverse=True), name)

    def test_gtk3_draws_the_small_parts(self):
        """Without a size it draws no arrow in a drop-down box, no tick in a menu and no handle on a slider, and a busy wheel stands still for ever."""
        for name in ("Fumetti", "Wildstyle Graffiti", "Nordic Calm"):
            sheet = re.sub(r"/\*.*?\*/", "", self.theme(name, "xfce")["gtk-3.0/gtk.css"].decode(), flags=re.S)
            said: dict[str, str] = {}
            for m in re.finditer(r"([^{}]*)\{([^{}]*)\}", sheet):
                for one in m[1].split(","):
                    key = " ".join(one.split())
                    said[key] = said.get(key, "") + m[2]
            for part in ("combobox arrow", "expander arrow", "menuitem arrow", "check", "radio", "scale slider"):
                self.assertRegex(said.get(part, ""), r"min-width: 1\dpx", f"{name}: {part}")
            for part in ("combobox arrow", "expander arrow:checked", "menuitem arrow", "menuitem check:checked", "menuitem radio:checked", "spinner"):
                self.assertIn("-gtk-icon-source", said.get(part, ""), f"{name}: {part}")
            self.assertIn("@lr_bad;", said["button.destructive-action:not(:disabled)"])
            self.assertIn("opacity: 0", said["spinner"])
            self.assertIn("background-color", said["calendar:selected"])
            self.assertIn("border: 1px solid", said["treeview.view check"])

    def test_the_gtk4_theme_stands_on_gtk_s_own(self):
        """A theme takes the place of GTK's sheet in programs without libadwaita. Ours was only a layer of colours: no arrows, ticks or handles."""
        for name, half in (("Nordic Calm", "dark"), ("Fumetti", "light"), ("Wildstyle Graffiti", "dark")):
            sheet = self.theme(name, "xfce")["gtk-4.0/gtk.css"].decode()
            self.assertTrue(sheet.startswith(f'@import url("resource:///org/gtk/libgtk/theme/Default/Default-{half}.css");'), name)
            self.assertEqual(sheet.count("@import"), 1, "nothing may come before it")
            self.assertIn("scale > trough > slider:not(.x)", sheet)

    def test_a_menu_has_one_edge_and_not_that_of_a_window_as_well(self):
        """GTK 3 puts a menu in a window with decorations when a compositor runs: Fumetti's menus had three frames there and white corners."""
        for name in ("Fumetti", "Volcanic", "Nordic Calm"):
            sheet = self.theme(name, "xfce")["gtk-3.0/gtk.css"].decode()
            rules = [(m[1].split("\n")[-1], m[2]) for m in re.finditer(r"([^{}]*)\{([^{}]*)\}", sheet)]
            self.assertIn("background: none", next(b for s, b in rules if s.strip() == "window.background.csd.popup"))
            last = [b for s, b in rules if ".csd.popup decoration" in s][-1]
            self.assertIn("border: none", last)
            self.assertRegex(last, "box-shadow: (none|0 2px 6px)", name)

    def test_cinnamon_s_own_style_gets_the_colours(self):
        there = Path(tempfile.mkdtemp(dir=H))
        (there / "cinnamon.css").write_text(SHEET)
        (there / "checkbox-off.svg").write_text('<svg><rect fill="#242424" stroke="#ffffff"/></svg>')
        for name in RICES:
            got = self.theme(name, "cinnamon", there / "cinnamon.css")
            text = got["cinnamon/cinnamon.css"].decode()
            with self.subTest(name):
                self.assertEqual([x for x in ("#242424", "#393939", "#1a1a1a", "#3584e4", "#c01c28", "white") if x in text], [])
                self.assertIn("rgba(0, 0, 0, 0.5)", text)
                self.assertIn(f'url("file://{there}/corner-ripple.png")', text)
                self.assertNotIn(b"#242424", got["cinnamon/checkbox-off.svg"])
                for rule, on, ink in re.findall(r"(?m)^\.(panel-top, \.panel-bottom|dialog [\w. :-]+?) \{([^}]*)()\}", text):
                    on, ink = re.search(r"background-color: (#\w{6})", on), re.search(r"(?<!-)color: (#\w{6})", on)
                    self.assertGreaterEqual(C.contrast(on[1], ink[1]), 4 if rule.startswith("panel") else 3, rule)
        self.assertNotIn("cinnamon/cinnamon.css", self.theme("Fumetti", "xfce", there / "cinnamon.css"))
        self.assertNotIn("cinnamon/cinnamon.css", self.theme("Fumetti", "cinnamon"), "a version without that file keeps its own look")

    def test_marco_finds_every_picture_and_every_button(self):
        for name in ("Christmas Night", "Nordic Calm", "Abyssal & Sea Glass"):
            got = self.theme(name, "mate")
            root = ET.fromstring(got["metacity-1/metacity-theme-2.xml"])
            ops = {x.get("name") for x in root.findall("draw_ops")}
            self.assertEqual([i.get("filename") for i in root.iter("image") if i.get("filename").removeprefix("../") not in got], [])
            self.assertEqual({x.get("draw_ops") for x in (*root.iter("piece"), *root.iter("button")) if x.get("draw_ops")} - ops, set())
            for style in root.findall("frame_style"):
                states = {(b.get("function"), b.get("state")) for b in style.findall("button")}
                self.assertLessEqual({(f, s) for f in ("close", "maximize", "minimize", "menu", "shade", "unshade", "above", "unabove", "stick", "unstick") for s in ("normal", "pressed")}, states, style.get("name"))
        self.assertNotIn("metacity-1/metacity-theme-2.xml", self.theme("Fumetti", "xfce"))

    def test_mate_terminal(self):
        have = {"mate-terminal"}
        with mock.patch.object(terminals.runner, "which", lambda n: n if n in have else None), mock.patch.object(terminals, "dconf_read", lambda _k: None):
            only = {a.key: a.value for a in M.get("gnome_terminal").build(rice("Fumetti"), ENV).actions if isinstance(a, actions.DconfWrite)}
            have.add("gnome-terminal")
            both = {a.key: a.value for a in M.get("gnome_terminal").build(rice("Fumetti"), ENV).actions if isinstance(a, actions.DconfWrite)}
        self.assertEqual(only["/org/mate/terminal/global/profile-list"], "['default', 'linuxricer']")
        self.assertEqual(only["/org/mate/terminal/profiles/linuxricer/palette"].count("#"), 16)
        self.assertTrue(all(k.startswith("/org/mate/") for k in only))
        self.assertGreater(len(both), len(only) + 10)


class TestTheirWords(unittest.TestCase):
    def test_every_setting_is_one_the_program_knows(self):
        """A key that doesn't exist is written without a word and read by nobody: Ptyxis kept its colours that way. Where a program is installed, its own list is asked."""
        from gi.repository import Gio
        source = Gio.SettingsSchemaSource.get_default()
        for mid, schema, start in (("ptyxis", "org.gnome.Ptyxis.Profile", "/org/gnome/Ptyxis/Profiles/"), ("gnome_terminal", "org.gnome.Terminal.Legacy.Profile", "/org/gnome/terminal/legacy/profiles:/:"),
                                   ("gnome_terminal", "org.mate.terminal.profile", "/org/mate/terminal/profiles/"), ("tilix", "com.gexperts.Tilix.Profile", "/com/gexperts/Tilix/profiles/")):
            known = source and source.lookup(schema, True)
            if not known:
                continue
            keys = {a.key.rsplit("/", 1)[1] for a in M.get(mid).build(rice("Fumetti"), ENV).actions if isinstance(a, actions.DconfWrite) and re.match(re.escape(start) + "[^/]+/[^/]+$", a.key)}
            self.assertEqual({k for k in keys if not known.has_key(k)}, set(), schema)
        self.assertIn("palette", {a.key.rsplit("/", 1)[1] for a in M.get("ptyxis").build(rice("Fumetti"), ENV).actions if isinstance(a, actions.DconfWrite)})

    def test_no_sign_of_a_nerd_font_got_lost(self):
        """Nine of Fastfetch's fourteen signs and the arrows and round ends of two Starship styles were empty texts."""
        r = rice("Mocha Pastel")
        made = next(a for a in M.get("fastfetch").build(r, ENV).actions if isinstance(a, FileWrite)).resolve().decode()
        keys = [m["key"] for m in json.loads("\n".join(x for x in made.splitlines() if not x.startswith("//")))["modules"] if isinstance(m, dict) and "key" in m]
        self.assertGreater(len(keys), 12)
        for key in keys:
            self.assertRegex(key, "^(│ )?[\ue000-\uf8ff\U000f0000-\U000fffff] [A-Z]")
        for preset, _label in next(o for o in M.get("starship").options if o.key == "preset").choices:
            r.modules["starship"] = {"preset": preset}
            text = next(a for a in M.get("starship").build(r, ENV).actions if isinstance(a, FileWrite)).resolve().decode()
            self.assertNotIn("[](", text, preset)
            if preset in ("powerline", "pills"):
                self.assertIn("\ue0b6", text, preset)

    def test_fastfetch_names_the_font_where_only_gtk_has_one(self):
        """i3 tells Fastfetch nothing about fonts, so its first field is empty there and only GTK 3's and 4's are filled."""
        made = next(a for a in M.get("fastfetch").build(rice("Fumetti"), ENV).actions if isinstance(a, FileWrite))
        mods = {m["type"]: m for m in json.loads("\n".join(x for x in made.resolve().decode().splitlines() if not x.startswith("//")))["modules"] if isinstance(m, dict)}
        self.assertEqual([mods[k]["format"] for k in ("theme", "icons", "font")], ["{?1}{1}{?}{/1}{2}{/}", "{?1}{1}{?}{/1}{2}{/}", "{?1}{1}{?}{/1}{5}{/}"])

    def test_no_editor_keeps_the_font_of_the_system(self):
        """The font is written, and stays unused as long as the switch next to it says so. Mousepad calls that switch something else than the others."""
        with mock.patch.object(editors.E, "has_key", lambda s, k: (s, k) != ("org.xfce.mousepad.preferences.view", "use-default-font")):
            got = {(a.schema, a.key): a.value for a in M.get("sourceview").build(rice("Fumetti"), ENV).actions if isinstance(a, actions.GSet)}
        for schema, key in ((s, k) for s, k in got if k.endswith("font") or k == "font-name"):
            switches = [v for (s, k), v in got.items() if s == schema and k.startswith("use-")]
            self.assertEqual(switches, ["false"], schema)

    def test_the_newer_gedit_takes_the_scheme(self):
        for name, kind in (("Christmas Night", "dark"), ("Fumetti", "light"), ("Nordic Calm", "dark"), ("Starfield Void", "dark")):
            text = next(t for p, t in files(M.get("sourceview").build(rice(name), ENV)).items() if "libgedit-gtksourceview-300" in str(p))
            head = ET.fromstring(text.split("?>", 1)[-1]).attrib
            self.assertEqual({k: v for k, v in head.items() if k not in ("name", "_name")}, {"id": "linuxricer", "kind": kind})

    def test_ubuntu_s_own_style_does_not_win(self):
        for name in ("Christmas Night", "Nordic Calm"):
            sheet = files(M.get("gnome_shell").build(rice(name), E.Environment(desktop="gnome", session="wayland")))[paths.DATA / "themes/LinuxRicer/gnome-shell/gnome-shell.css"]
            self.assertRegex(sheet, r"(?m)^#panel, #panel:overview \{ background-color: [^;]+ !important;")
            self.assertRegex(sheet, r"\.popup-menu-item\.selected \{ background-color: [^;]+ !important;")
            self.assertRegex(sheet, r"#dashtodockContainer\.bottom #dash \.dash-background")


class Hypr(unittest.TestCase):
    """Three ways Hyprland can find its settings, in a folder of its own."""

    def setUp(self):
        self.dir, self.shipped = Path(tempfile.mkdtemp(prefix="hypr-", dir=H)), Path(tempfile.mkdtemp(prefix="share-", dir=H))
        for m, name, v in ((D, "HYPR", self.dir), (D, "HYPR_SHIPPED", self.shipped), (wayland, "program_version", lambda _n: (0, 57))):
            p = mock.patch.object(m, name, v)
            p.start()
            self.addCleanup(p.stop)

    def plan(self, name="Christmas Night", **options):
        r = rice(name)
        r.modules.setdefault("hyprland", {}).update(options)
        return M.get("hyprland").build(r, E.Environment(desktop="hyprland", session="wayland"))


class TestHyprland(Hypr):
    def test_a_new_one_reads_lua(self):
        (self.shipped / "hyprland.lua").write_text('hl.bind("SUPER + Q", hl.dsp.exec_cmd("kitty"))\n')
        got = files(self.plan())
        self.assertEqual(set(got), {self.dir / "linuxricer.lua", self.dir / "hyprland.lua"})
        main = got[self.dir / "hyprland.lua"]
        self.assertIn('hl.bind("SUPER + Q"', main, "with our line alone there would be no shortcuts")
        self.assertLess(main.index("hl.bind"), main.index('require("linuxricer")'))

    def test_your_old_file_is_not_hidden(self):
        (self.shipped / "hyprland.lua").write_text("--\n")
        (self.dir / "hyprland.conf").write_text("bind = SUPER, Q, exec, kitty\n")
        plan = self.plan()
        self.assertEqual(set(files(plan)), {self.dir / "linuxricer.conf", self.dir / "hyprland.conf"})
        self.assertIn("no longer reads hyprland.conf", " ".join(plan.notes))
        (self.dir / "hyprland.conf").write_text(D.fsutil.upsert_block("", "theme", "source = x"))
        self.assertIn(self.dir / "hyprland.lua", files(self.plan()), "a file with nothing but our own line is not yours")

    def test_without_any_configuration_it_says_so(self):
        plan = self.plan()
        self.assertNotIn(self.dir / "hyprland.conf", files(plan))
        self.assertIn("Start it once", " ".join(plan.notes))

    def test_the_lua_is_lua(self):
        """Every look and every animation, read by a Lua with a stand-in for Hyprland."""
        (self.dir / "hyprland.lua").write_text("-- mine\n")
        option = next(o for o in M.get("hyprland").options if o.key == "animations")
        texts = [files(self.plan(n))[self.dir / "linuxricer.lua"] for n in list(RICES)[::9]]
        texts += [files(self.plan(animations=c[0]))[self.dir / "linuxricer.lua"] for c in option.choices]
        for text in texts:
            self.assertEqual(text.count("{"), text.count("}"))
            self.assertNotRegex(text, r"(?m)^\s*(source|bezier|animation|env) =|\$lr_")
            self.assertRegex(text, r"active_border = (\"rgba?\(|\{ colors)")
        lua = next((p for p in ("lua5.4", "lua5.3", "lua", "lua5.1") if shutil.which(p)), None)
        if lua:
            stand_in = ("local n = 0\nhl = setmetatable({}, { __index = function(_, k) return function(a) assert(a ~= nil, k); n = n + 1 end end })\n")
            code = "\n".join(f"do\n{t}\nend" for t in texts)
            res = subprocess.run([lua, "-"], input=stand_in + code + "\nassert(n > 20)\n", capture_output=True, text=True, timeout=60)
            self.assertEqual((res.returncode, res.stderr), (0, ""))

    def test_the_sky_at_login(self):
        env = E.Environment(desktop="hyprland", session="wayland")

        def line(name):
            with mock.patch.object(E, "get", lambda: env), mock.patch.object(sky, "way", lambda _env: ("overlay", "")):  # also where gjs is not installed
                got = files(M.get("sky").build(rice("Christmas Night"), env))
            return re.search(r"linuxricer:sky >>>[^\n]*\n(.*)\n", got[self.dir / name])[1]
        (self.dir / "hyprland.lua").write_text("-- mine\n")
        self.assertRegex(line("hyprland.lua"), r'^hl\.on\("hyprland\.start", function\(\) hl\.exec_cmd\("[^"]+"\) end\)$')
        (self.dir / "hyprland.lua").unlink()
        (self.dir / "hyprland.conf").write_text("bind = SUPER, Q, exec, kitty\n")
        self.assertRegex(line("hyprland.conf"), r"^exec-once = \S")


class TestHyprpaper(Hypr):
    def acts(self, version, running=False):
        with mock.patch.object(D, "program_version", lambda _n: version), mock.patch.object(D.runner, "which", lambda n: f"/usr/bin/{n}"), \
                mock.patch.object(D.runner, "process_running", lambda _n: running), mock.patch.object(D, "_monitor_names", lambda: ["DP-1"]):
            got = D._hyprpaper("/home/a/b.png")
        return got[0].resolve().decode(), [a.argv for a in got if isinstance(a, Command)]

    def test_both_ways_to_write_it(self):
        self.assertIn("preload = /home/a/b.png\nwallpaper = , /home/a/b.png", self.acts((0, 7))[0])
        for version in ((0, 8), (0, 0)):
            text = self.acts(version)[0]
            self.assertRegex(text, r"wallpaper \{\n    monitor =\n    path = /home/a/b\.png\n    fit_mode = cover\n\}")
            self.assertNotIn("preload", text)

    def test_one_that_runs_is_told(self):
        self.assertEqual([a[2] for a in self.acts((0, 7), True)[1]], ["preload", "wallpaper"])
        self.assertEqual([a[3] for a in self.acts((0, 8), True)[1]], [",/home/a/b.png", "DP-1,/home/a/b.png"], "a screen that was named before needs its name")

    def test_the_picture_from_before_is_known(self):
        for said in ("DP-1 = /home/a/old one.png\n", "DP-1: /home/a/old one.png\n"):  # until 0.7, and since 0.8
            with mock.patch.object(D.runner, "run", return_value=mock.Mock(out=said)):
                self.assertEqual(D._shown_wallpaper("hyprpaper"), "/home/a/old one.png")


class TestPolybar(unittest.TestCase):
    def test_a_new_file_starts_as_the_one_of_the_system(self):
        mine = paths.CONFIG / "polybar/config.ini"
        mine.parent.mkdir(parents=True, exist_ok=True)
        self.addCleanup(mine.unlink, True)
        shipped = {"/etc/polybar/config.ini": "[bar/example]\nwidth = 100%\n"}
        real = x11.fsutil.read_text
        for there, yours, wanted in ((shipped, None, "[bar/example]"), (shipped, "[bar/mine]\n", "[bar/mine]"), ({}, None, None)):
            mine.unlink(missing_ok=True)
            if yours:
                mine.write_text(yours)
            with mock.patch.object(x11.fsutil, "read_text", lambda p: there.get(str(p)) if str(p).startswith("/etc/") else real(p)):
                plan = M.get("polybar").build(rice("Tasogare"), ENV)
                got = files(plan)
            if wanted is None:
                self.assertNotIn(mine, got)
                self.assertIn("no configuration", " ".join(plan.notes))
            else:
                self.assertIn(wanted, got[mine])
                self.assertLess(got[mine].index("include-file"), got[mine].index(wanted))


class TestFoot(unittest.TestCase):
    def test_each_version_gets_the_names_it_knows(self):
        """1.23 moved the colour of the cursor, 1.26 renamed the sections, 1.28 refuses the old names."""
        for ver, heads, cursor_in in (((1, 21), ["main", "cursor", "colors"], "cursor"), ((1, 25), ["main", "cursor", "colors"], "colors"),
                                      ((1, 29), ["main", "cursor", "colors-dark", "colors-light"], "colors-dark")):
            with mock.patch.object(terminals, "program_version", lambda _n, ver=ver: ver):
                text = files(M.get("foot").build(rice("Tasogare"), E.Environment(session="wayland")))[paths.CONFIG / "foot/linuxricer.ini"]
            self.assertEqual(re.findall(r"^\[(.+)\]", text, re.M), heads, ver)
            parts = dict(zip(heads, re.split(r"^\[.+\]\n", text, flags=re.M)[1:]))
            self.assertRegex(parts[cursor_in], r"(?m)^(color|cursor)=\w{6} \w{6}$")
            for h in heads[2:]:
                self.assertRegex(parts[h], r"(?m)^background=\w{6}$")


class TestConky(unittest.TestCase):
    def conf(self, ver, screen=True, desktop="xfce", name="Tasogare"):
        with mock.patch.object(x11, "program_version", lambda _n: ver), mock.patch.object(x11, "composited", lambda: screen):
            return files(M.get("conky").build(rice(name), E.Environment(desktop=desktop, session="x11")))[paths.CONFIG / "conky/linuxricer.conf"]

    def test_its_background_is_never_black(self):
        for name in ("Tasogare", "CyberNetrunner"):
            new, old, bare = self.conf((1, 27), name=name), self.conf((1, 22), name=name), self.conf((1, 22), False, name=name)
            self.assertRegex(new, r"own_window_color = '#00000000'")
            self.assertIn("output_backend = 'x11'", new)
            self.assertNotRegex(new, r"own_window_(transparent|argb|colour)|out_to_x")
            self.assertIn("own_window_argb_visual = true", old)
            self.assertNotIn("own_window_color ", old)
            self.assertRegex(bare, r"own_window_argb_visual = false, own_window_transparent = true")
            self.assertEqual(bare.count("own_window_transparent"), 1)
            for text in (new, old, bare):
                self.assertEqual((text.count("{") - text.count("${"), text.count("conky.config")), (text.count("}") - text.count("${"), 1))

    def test_it_stays_under_the_windows_of_i3(self):
        self.assertIn("own_window_type = 'override'", self.conf((1, 22), desktop="i3"))
        self.assertIn("own_window_type = 'normal'", self.conf((1, 22)))


class TestTheirOwnBar(unittest.TestCase):
    SWAY = "bar {\n    position top\n    colors {\n        statusline #ffffff\n    }\n}\nbindsym x exec y\n"

    def test_the_colours_go_inside_and_last(self):
        got = x11._in_bars(self.SWAY, "    colors { }")
        self.assertRegex(got, r"(?s)statusline #ffffff\n    \}\n    # >>> linuxricer:bar >>>[^\n]*\n    colors \{ \}\n    # <<< linuxricer:bar <<<\n\}\nbindsym x")
        self.assertEqual(x11._in_bars(got, "    colors { }"), got)
        self.assertEqual(x11._in_bars(got, ""), self.SWAY, "switched off: as it was")

    def test_the_time_on_the_bar_can_be_read(self):
        """Three title fonts have figures half as high as their letters."""
        for name, font in (("Christmas Night", "Nunito"), ("Solarpunk Canopy", "Quicksand"), ("Ex Libris", "EB Garamond"), ("Fumetti", "Londrina Solid")):
            got = {p.name: t for p, t in files(M.get("waybar").build(rice(name), E.Environment(desktop="sway", session="wayland"))).items()}
            self.assertIn(f'#clock {{ font-family: "{font}";', got["style.css"], name)

    def test_every_bar_but_not_waybar(self):
        two = "bar bar-0 {\n}\n# bar {\nbar {\n  swaybar_command waybar\n}\nmode \"x\" {\n}\n"
        got = x11._in_bars(two, "    x")
        self.assertEqual(got.count(">>> linuxricer:bar >>>"), 1)
        self.assertTrue(got.startswith("bar bar-0 {\n    # >>>"))
        self.assertEqual(x11._in_bars("no bar here", "    x"), "no bar here")


class TestWaybar(unittest.TestCase):
    WORDS = ("#clock", "#cpu", "#custom-power", "#network.disconnected", "#workspaces button", "#battery.charging",
             "#battery.warning:not(.charging)", "#battery.critical:not(.charging)")

    def test_every_word_can_be_read(self):
        """The bars of the drawn looks have a colour of their own: Christmas had a red clock on a red bar."""
        for name in RICES:
            got = {p.name: t for p, t in files(M.get("waybar").build(rice(name), E.Environment(desktop="sway", session="wayland"))).items()}
            named = dict(re.findall(r"@define-color (lr_\w+) (#\w+);", got["linuxricer-colors.css"]))
            sheet = re.sub(r"@(lr_\w+)", lambda m: named.get(m[1], m[0]), re.sub(r"/\*.*?\*/", "", got["style.css"], flags=re.S))
            said: dict[tuple[str, str], str] = {}
            for heads, body in re.findall(r"([^{};]+)\{([^{}]*)\}", sheet):
                for head in (h.strip() for h in heads.split(",")):
                    for key, value in re.findall(r"(background|color)(?:-color)?\s*:[^;#]*(#[0-9a-fA-F]{6})", body):
                        said[head, key] = value
            ground = said.get((".modules-right", "background")) or said["window#waybar", "background"]
            for word in self.WORDS:
                self.assertGreaterEqual(C.contrast(said[word, "color"], ground), 4.4, f"{name}: {word}")


class TestSidebarIcons(unittest.TestCase):
    def test_every_symbol_has_a_coloured_one(self):
        """Thunar asks for the coloured disk. A theme that only has the one without colours gives it that, in dark grey on any ground."""
        for name in ("Christmas Night", "Fumetti", "Volcanic", "Wildstyle Graffiti"):
            r = rice(name)
            got = icons.files(r.style["flavor"], r.palette)
            for names in symbols.NAMES.values():
                for n in names:
                    self.assertIn(f"places/{n}.svg", got, name)
            c = r.palette.roles()
            ink = css.side_ink(r.style["flavor"], c, r.palette.dark)
            disk = got["places/drive-harddisk.svg"].decode().lower()
            self.assertIn(f'fill="{ink}"'.lower(), disk, "the colour of the words beside it")
            self.assertTrue(C.contrast(ink, c["bg"]) >= 3 or f'stroke="{c["fg"]}"'.lower() in disk, f"{name}: also seen on the ground of the files")
            self.assertEqual(got["places/go-home.svg"], got["places/user-home.svg"])
            self.assertIn("#222222", got["symbolic/go-home-symbolic.svg"].decode(), "GTK colours this one itself")


class TestStore(unittest.TestCase):
    """A command that can't work is not offered: what a store has differs from one release to the next."""

    def command(self, names, *pkgs):
        env = E.Environment(family="debian", pkg_manager="apt-get")
        packages.store.cache_clear()
        self.addCleanup(packages.store.cache_clear)
        with mock.patch.object(packages.runner, "which", lambda n: n), mock.patch.object(packages.runner, "run", lambda *_a, **_k: runner.Result(True, 0, "\n".join(names), "")):
            return packages.display_command(env, list(pkgs))

    def test_only_what_the_store_has(self):
        many = [f"p{i}" for i in range(6000)]
        self.assertEqual(self.command([*many, "kitty"], "kitty"), "sudo apt install kitty")
        self.assertIsNone(self.command(many, "hyprland"))
        self.assertIsNone(self.command([*many, "kitty"], "kitty", "hyprland"))

    def test_without_a_list_nobody_knows(self):
        for names in ([], ["bash", "dpkg"]):
            self.assertEqual(self.command(names, "hyprland"), "sudo apt install hyprland")


class TestRofi(unittest.TestCase):
    def test_one_string_a_line(self):
        """Rofi reads up to the last quote of a line. The title of every drawn launcher ended in the name of its font."""
        for name in RICES:
            r = rice(name)
            for layout in (None, "graffiti", "hud", "grid", "list", "spotlight"):
                if layout:
                    r.modules["rofi"] = {"layout": layout, "official": False}
                for text in files(M.get("rofi").build(r, ENV)).values():
                    self.assertEqual([x for x in text.splitlines() if x.count('"') > 2], [], f"{name}, {layout}")


    def test_the_corners_without_a_compositor(self):
        for session, compositor, also, fake in (("x11", False, (), True), ("x11", True, (), False), ("x11", False, ("picom",), False), ("wayland", False, (), False)):
            env = E.Environment(desktop="i3", desktops=["i3"], session=session)
            with mock.patch.object(x11, "composited", lambda c=compositor: c):
                text = "".join(files(M.get("rofi").build(rice("Christmas Night"), env, None, frozenset(also))).values())
            self.assertEqual('transparency: "screenshot"' in text, fake, (session, compositor, also))


class TestDunst(unittest.TestCase):
    """It reads the drop-ins beside the first dunstrc it finds. If you have none that is the system's, and ours was never read."""

    def own(self, system):
        with mock.patch.object(x11.fsutil, "read_text", lambda p: system.get(str(p))):
            return x11._own_dunstrc(None)

    def test_you_get_one_if_you_have_none(self):
        self.assertIn(paths.CONFIG / "dunst/dunstrc", [Path(a.path) for a in M.get("dunst").build(rice("Fumetti"), ENV).actions if isinstance(a, FileWrite)])
        self.assertEqual(self.own({"/etc/xdg/dunst/dunstrc": "[global]\n    follow = mouse\n"}), "[global]\n    follow = mouse\n")
        self.assertEqual(self.own({"/etc/dunst/dunstrc": "[global]\n"}), "[global]\n", "where Arch has it")
        self.assertTrue(self.own({}).startswith("#"))

    def test_yours_is_left_alone(self):
        for text in ("", "[global]\n    font = Mine 9\n"):
            self.assertIsNone(x11._own_dunstrc(text))


class TestWofi(unittest.TestCase):
    def test_round_corners_and_icons(self):
        """What a window paints outside its round corners is black. So the box inside it is painted, not the window."""
        for name in ("Fumetti", "Nordic Calm"):
            got = files(M.get("wofi").build(rice(name), ENV))
            style, conf = got[paths.CONFIG / "wofi/style.css"], got[paths.CONFIG / "wofi/config"]
            self.assertEqual(re.findall(r"^window \{\{? *([^}]*)", style, re.M)[0].count("background-color: transparent"), 1)
            self.assertNotIn("border", re.findall(r"^window \{ *([^}]*)", style, re.M)[0])
            self.assertIn("allow_images=true", conf)
        config = next(a for a in M.get("wofi").build(rice("Fumetti"), ENV).actions if str(a.path).endswith("wofi/config"))
        self.assertIn("allow_images=false", config.content("allow_images=false\n"), "yours stays")

    def test_the_chosen_app_can_be_read(self):
        """~/.config/gtk-3.0/gtk.css wins from Wofi's own style: black words on the black of a chosen thing."""
        text = files(M.get("gtk_colors").build(rice("Fumetti"), E.Environment(desktop="sway", desktops=["sway"])))[paths.CONFIG / "gtk-3.0/gtk.css"]
        self.assertIn("flowboxchild:not(#entry):selected", text)
        self.assertNotIn("flowboxchild:selected", text)


class TestSigns(unittest.TestCase):
    """Inter and Adwaita Sans have small numbers where Nerd Fonts keep the slanted ends of a bar."""

    def test_every_terminal_that_asks_the_system(self):
        for mid in ("alacritty", "gnome_terminal", "ptyxis", "xfce_terminal", "konsole", "tilix"):
            got = [a for a in M.get(mid).build(rice("Volcanic"), ENV).actions if isinstance(a, FileWrite) and "fontconfig" in str(a.path)]
            self.assertEqual(got, [terminals.signs()], mid)

    def test_no_other_font_changes(self):
        import xml.etree.ElementTree as ET
        root = ET.fromstring(terminals.signs().content)
        edits = root.findall("match/edit")
        self.assertEqual([e.get("mode") for e in edits], ["append_last"], "only after the fonts somebody asked for")
        self.assertTrue(all("Nerd Font" in s.text or s.text.endswith(" NF") for s in edits[0]))


class TestThunar(unittest.TestCase):
    """Its side panel is a drawn list with the class .sidebar, not a row of widgets."""

    def test_the_panel_of_a_look(self):
        for name in ("Fumetti", "Christmas Night", "Wildstyle Graffiti"):
            text = css.gtk3(rice(name).style["flavor"], rice(name).palette.roles(), rice(name).palette.dark, "Inter")
            pane = ".sidebar:not(.x):not(.x)"
            rules = {h.strip(): body for heads, body in re.findall(r"([^{}]+)\{([^{}]*)\}", text) for h in heads.split(", ")}
            self.assertIn("background", rules[pane], "stronger than the .thunar .sidebar of a theme")
            self.assertIn("transition: none", rules[f"{pane} treeview.view"], "a row the pointer has left goes back at once")
            for state in (":hover:not(:selected)", ":selected" + css.SURE):
                self.assertIn("background", rules[f"{pane} treeview.view{state}"])

    def test_a_plain_rice_shows_only_the_row_under_the_pointer(self):
        text = files(M.get("gtk_theme").build(rice("Nordic Calm"), E.Environment(desktop="xfce", desktops=["xfce"])))
        text = next(v for k, v in text.items() if str(k).endswith("gtk-3.0/gtk.css") and "themes" in str(k))
        self.assertGreater(text.rindex(".sidebar treeview.view:hover:not(:selected)"), text.rindex("treeview.view:hover:not(:selected) { background-color: @lr_base; }"))

    def test_the_whole_theme_where_programs_are_gtk_3(self):
        m = M.get("gtk_theme")
        for desktop, on in (("XFCE", True), ("i3", True), ("sway", True), ("X-Cinnamon", True), ("MATE", True), ("ubuntu:GNOME", False), ("KDE", False)):
            with mock.patch.dict("os.environ", {"XDG_CURRENT_DESKTOP": desktop}):
                self.assertEqual(m.by_itself(), on, desktop)


class TestXfceWallpaper(unittest.TestCase):
    def test_the_monitor_as_x11_calls_it(self):
        """Without a window, as at the change from day to night, it wrote the wallpaper for the kernel's HDMI-A-1. Xfce looks for HDMI-1."""
        nobody = runner.Result(False, 1, "", "")
        with mock.patch.object(D, "_x11_monitors", lambda: ["HDMI-1"]), mock.patch.dict("os.environ", {"DISPLAY": ":7", "WAYLAND_DISPLAY": ""}), \
                mock.patch.dict(sys.modules, {"gi.repository": None}), mock.patch.object(D.runner, "run", lambda *_a, **_k: nobody):
            self.assertEqual(D._monitor_names(), ["HDMI-1"])
            self.assertEqual({p.split("/")[3] for p in D.xfce_backdrop_props()}, {"monitorHDMI-1"})

    def test_no_screen_no_names(self):
        with mock.patch.dict("os.environ", {"DISPLAY": ":4242"}):
            self.assertEqual(D._x11_monitors(), [])


class TestTheRest(unittest.TestCase):
    def test_the_old_name_in_nords_alacritty_file(self):
        text = "".join(files(M.get("alacritty").build(rice("Nordic Calm"), ENV)).values())
        self.assertIn("[colors.footer_bar]", text)
        self.assertNotIn("search.bar", text, "a warning in every new window")

    def test_guard(self):
        self.assertIsNotNone(actions.settings_isolated(), "these tests only plan")


class TestPlantedFiles(unittest.TestCase):
    """LinuxRicer started from a folder with downloads in it must not run what lies there under the name of a Python module."""

    def test_the_folder_you_start_it_from_is_not_searched(self):
        with tempfile.TemporaryDirectory() as d:
            ran, was = Path(d) / "ran", os.getcwd()
            for name in ("json", "gi", "cairo", "hashlib", "linuxricer"):
                (Path(d) / f"{name}.py").write_text(f"open({str(ran)!r}, 'a').write('{name} ')\nraise ImportError('planted')\n")
            os.chdir(d)
            try:
                for kind in preview.KINDS:
                    preview.render(kind, Rice().to_dict(), Path(d) / "out.png", timeout=30)
            finally:
                os.chdir(was)
            self.assertEqual(ran.read_text() if ran.exists() else "", "")

    def test_the_timer_does_not_search_your_home(self):
        self.assertIn(" -P -m linuxricer --daynight", "".join(daynight.units().values()))


if __name__ == "__main__":
    unittest.main()
