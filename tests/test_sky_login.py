"""Snow and fireworks over the desktop, and the login screens."""

import json
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _isolated  # noqa: E402,F401  first: a throw-away HOME

from linuxricer import modules as M  # noqa: E402
from linuxricer.core import color as C  # noqa: E402
from linuxricer.core import env as E  # noqa: E402
from linuxricer.core import privileged, sky, state  # noqa: E402
from linuxricer.core.actions import Command, DconfWrite, FileWrite, SystemFile  # noqa: E402
from linuxricer.core.settings import DEFAULTS, Settings  # noqa: E402
from linuxricer.engine.targets import Targets  # noqa: E402
from linuxricer.modules import login, sky as S  # noqa: E402

RICES = {d["name"]: d for d in state.BUILTIN_RICES + state.obsidian_rices()}
SNOW, FIREWORKS = sky.UUIDS["snow"], sky.UUIDS["fireworks"]


def rice(name: str) -> state.Rice:
    r = state.Rice()
    r.load_dict(RICES[name], trusted=True)
    return r


def env(desktop: str = "gnome", session: str = "wayland") -> E.Environment:
    e = E.Environment()
    e.desktop, e.session, e.desktops = desktop, session, [desktop]
    return e


def files(plan) -> dict:
    return {str(a.path): a.content for a in plan.actions if isinstance(a, (FileWrite, SystemFile))}


class TestSky(unittest.TestCase):
    def setUp(self):
        self.settings = Settings()
        for p in (mock.patch.object(S, "shell_major", lambda: "50"), mock.patch.object(S, "_typelib", lambda _n: True),
                  mock.patch.object(S.runner, "which", lambda n: f"/usr/bin/{n}"), mock.patch.object(sky, "falls_now", lambda: False),
                  mock.patch.object(sky, "known", lambda _u: False), mock.patch.object(S, "dconf_read", lambda _k: None)):
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(lambda: sky.CONFIG.unlink(missing_ok=True))

    def plan(self, name="Christmas Night", e=None, **opts):
        r = rice(name)
        r.module_opts("sky").update(opts)
        return M.get("sky").build(r, e or env(), self.settings)

    def test_which_rices_have_it(self):
        self.assertEqual({n: d["style"]["sky"] for n, d in RICES.items() if d["style"]["sky"] != "none"}, {"Christmas Night": "snow", "Christmas Morning": "snow", "New Year": "fireworks", "New Year's Day": "fireworks"})
        r = rice("Nordic Calm")
        r.load_dict({**r.to_dict(), "style": {**r.style, "sky": "$(rm)"}}, trusted=False)
        self.assertEqual(r.style["sky"], "none", "a rice from a stranger can only name what exists")

    def test_nothing_happens_until_you_switch_it_on(self):
        m = M.get("sky")
        on = Targets()
        on._on.pop("sky", None)
        self.assertFalse(on.on(m), "one switch, and it is off")
        with mock.patch.object(sky, "falls_now", lambda: True):
            self.assertTrue(on.on(m), "you have the snow already: from now on it follows the rice")
        on._on["sky"] = False
        with mock.patch.object(sky, "falls_now", lambda: True):
            self.assertFalse(on.on(m), "unless you said no")
        self.assertNotIn("sky", DEFAULTS, "there was a second switch once, and nobody found it")

    def test_snow_you_had_before_makes_room_for_fireworks(self):
        with mock.patch.object(sky, "falls_now", lambda: True):
            plan = self.plan("Nordic Calm")
        self.assertEqual(json.loads(files(plan)[str(sky.CONFIG)])["effect"], "none")
        got = files(self.plan("New Year"))
        for uuid in (SNOW, FIREWORKS):  # GNOME finds new ones only at login, so both are there for the next time
            self.assertIn(str(S.EXTENSIONS / uuid / "extension.js"), got)

    def test_gnome_gets_an_extension_and_everybody_else_the_overlay(self):
        plan = self.plan()
        self.assertIn(str(S.EXTENSIONS / SNOW / "extension.js"), files(plan))
        self.assertIn("Log out", plan.notes[0])
        with mock.patch.object(sky, "known", lambda _u: True):
            self.assertEqual(self.plan().notes, [], "nothing to say when GNOME knows it")
        self.assertEqual(json.loads(files(plan)[str(sky.CONFIG)])["how"], "extension")
        for desktop, session in (("xfce", "x11"), ("kde", "wayland"), ("cinnamon", "x11")):
            got = files(self.plan("New Year", env(desktop, session)))
            self.assertIn(str(S.OVERLAY / "overlay/main.js"), got, desktop)
            entry = got[str(S.CONFIG / "autostart/linuxricer-sky.desktop")]
            self.assertIn("Hidden=false", entry)
            self.assertFalse([p for p in got if "gnome-shell" in p])
        with mock.patch.object(S, "shell_major", lambda: "46"):
            self.assertEqual(S.way(env())[0], "", "a version nobody tested it with")
            self.assertEqual(S.way(env(session="x11"))[0], "overlay")
        with mock.patch.object(S, "_typelib", lambda n: n != "GtkLayerShell"):
            self.assertEqual(S.way(env("sway")), ("", "needs gtk-layer-shell"))

    def test_the_overlay_brings_all_it_imports(self):
        got = {Path(p).relative_to(S.OVERLAY): c for p, c in files(self.plan("New Year", env("xfce", "x11"))).items() if Path(p).is_relative_to(S.OVERLAY)}
        for path, text in got.items():
            for other in re.findall(r"from '(\.[^']+)'", text.decode()):
                self.assertIn((S.OVERLAY / path.parent / other).resolve().relative_to(S.OVERLAY.resolve()), got, f"{path} imports {other}")

    def test_your_own_newer_snow_stays(self):
        mine = S.EXTENSIONS / SNOW
        mine.mkdir(parents=True)
        self.addCleanup(shutil.rmtree, mine)
        for version, written in (("9.0", False), ("1.3.0", False), ("1.2.0", True)):
            (mine / "metadata.json").write_text(json.dumps({"version-name": version}))
            self.assertEqual(any(SNOW in p for p in files(self.plan())), written, version)

    def test_numbers_you_chose_stay(self):
        def keys(now, **o):
            with mock.patch.object(S, "dconf_read", lambda k: now if "flake" in k else None):
                return {a.key.rsplit("/", 1)[1]: a.value for a in self.plan(**o).actions if isinstance(a, DconfWrite)}
        self.assertEqual(keys("222"), {})
        self.assertEqual(keys("222", amount="lots"), {"flake-count": "375"})
        self.assertEqual(keys("375"), {"flake-count": "150"}, "back from lots to normal")
        self.assertEqual(keys(None, corner=False), {"snowman-height": "0"})

    def test_only_our_two_are_ever_touched(self):
        enabled, disabled = ["a@b", SNOW, "c@d"], [FIREWORKS, "e@f"]
        self.assertEqual(sky.lists(enabled, disabled, {FIREWORKS}), (["a@b", "c@d", FIREWORKS], ["e@f"]))
        self.assertEqual(sky.lists(enabled, disabled, {SNOW}), (enabled, disabled))
        self.assertEqual(sky.lists(enabled, disabled, set()), (["a@b", "c@d"], disabled))

    def test_another_rice_clears_the_sky(self):
        self.assertEqual(self.plan("Nordic Calm").actions, [], "never used: nothing to clear")
        sky.CONFIG.parent.mkdir(parents=True, exist_ok=True)
        sky.CONFIG.write_text('{"effect": "snow", "how": "extension"}')
        plan = self.plan("Nordic Calm")
        self.assertEqual(json.loads(files(plan)[str(sky.CONFIG)])["effect"], "none")
        self.assertEqual([a.label for a in plan.actions if isinstance(a, Command)], ["Clear the sky"])

    def test_the_scripts_go_nowhere_near_the_network(self):
        for f in S.EFFECTS.rglob("*.js"):
            code = re.sub(r"//[^\n]*|/\*.*?\*/", "", f.read_text(), flags=re.S)
            self.assertIsNone(re.search(r"Soup|fetch\(|XMLHttp|WebSocket|NetworkMonitor|https?:|InetSocket|connect_to_", code), f.name)
            self.assertIsNone(re.search(r"\beval\(|new Function|\bspawn|Subprocess", code), f.name)
        used = {f.name for f in S.EFFECTS.rglob("*.js") if "Gio.Socket" in f.read_text()}
        self.assertEqual(used, {"windows.js"}, "the local socket of Sway and Hyprland")

    def test_what_is_shipped_fits_together(self):
        for name in ("guard.js", "pace.js"):
            self.assertEqual((S.EFFECTS / SNOW / name).read_bytes(), (S.EFFECTS / FIREWORKS / name).read_bytes(), name)
        tool = shutil.which("glib-compile-schemas")
        for uuid in (SNOW, FIREWORKS):
            meta = json.loads((S.EFFECTS / uuid / "metadata.json").read_text())
            self.assertEqual((meta["uuid"], meta["settings-schema"]), (uuid, f"org.gnome.shell.extensions.{uuid.split('@')[0]}"))
            if tool:
                with tempfile.TemporaryDirectory() as tmp:
                    subprocess.run([tool, "--strict", f"--targetdir={tmp}", str(S.EFFECTS / uuid / "schemas")], check=True)
                    self.assertEqual((Path(tmp) / "gschemas.compiled").read_bytes(), (S.EFFECTS / uuid / "schemas/gschemas.compiled").read_bytes(), "compile it again")

    @unittest.skipUnless(shutil.which("gjs"), "gjs not installed")
    def test_the_fireworks(self):
        res = subprocess.run(["gjs", "-m", str(Path(__file__).parent / "effects/show-test.js")], capture_output=True, text=True, timeout=60)
        self.assertEqual((res.returncode, res.stdout.strip()), (0, "ok: show"), res.stderr[-500:])

    @unittest.skipUnless(shutil.which("gjs"), "gjs not installed")
    def test_snow_without_a_graphics_card(self):
        res = subprocess.run(["gjs", "-m", str(Path(__file__).parent / "effects/flurry-test.js")], capture_output=True, text=True, timeout=60)
        self.assertEqual((res.returncode, res.stdout.strip()), (0, "ok: flurry"), res.stderr[-500:])


class TestLogin(unittest.TestCase):
    ALL = ("gdm", "lightdm", "sddm", "plasmalogin", "regreet")

    def setUp(self):
        p = mock.patch.object(login, "_program", lambda *names: "/usr/bin/" + names[0])
        p.start()
        self.addCleanup(p.stop)

    def plan(self, mid, name="Christmas Night", **opts):
        r = rice(name)
        r.module_opts(mid).update(opts)
        return M.get(mid).build(r, env())

    def test_root_accepts_all_of_it_and_nothing_is_ticked(self):
        for mid in self.ALL:
            m = M.get(mid)
            self.assertTrue(m.needs_admin and not m.rice_default, mid)
            for a in self.plan(mid).actions:
                ok = privileged.command_allowed(a.argv) if isinstance(a, Command) else privileged.file_allowed(a.path)
                self.assertTrue(ok, a)

    def test_without_the_wallpaper_there_is_no_picture_for_everybody(self):
        for mid in self.ALL:
            self.assertFalse([p for p in files(self.plan(mid, wallpaper=False)) if p.endswith(".png")], mid)

    @unittest.skipUnless(shutil.which("dconf"), "dconf not installed")
    def test_gdm_only_gets_settings_it_can_read(self):
        self.assertTrue(login.can_be_read("[a/b]\nc='d'\n"))
        self.assertFalse(login.can_be_read("[a/b]\nc=d'\n"))
        with mock.patch.object(login, "can_be_read", lambda _t: False), self.assertRaises(ValueError):
            self.plan("gdm")

    @unittest.skipUnless(shutil.which("dconf"), "dconf not installed")
    def test_gdm(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(login, "shell_major", lambda: "50"):
            old = Path(tmp) / "dconf"
            old.mkdir()
            (old / "90-admin").write_text("[org/gnome/shell]\nenabled-extensions=['admin@example']\n")
            (Path(tmp) / "profile").write_text("user-db:user\nfile-db:/usr/share/gdm/greeter-dconf-defaults\n")
            for debian in (True, False):
                with mock.patch.object(login, "DEBIAN", old if debian else Path(tmp) / "no"), mock.patch.object(login, "GENERATE", old / "90-admin"), \
                        mock.patch.object(login, "DATABASE", Path(tmp) / "none" if debian else old), mock.patch.object(login, "PROFILES", (Path("/etc/dconf/profile/gdm"), Path(tmp) / "profile")):
                    r = rice("New Year")
                    plan = M.get("gdm").build(r, env())
                got = files(plan)
                conf = next(c for p, c in got.items() if p.endswith("95-linuxricer"))
                self.assertIn(f"enabled-extensions=['admin@example', '{login.UUID}']", conf, "what an admin switched on stays on")
                self.assertTrue(plan.actions[-1].critical, "if GDM can't take its settings, everything goes back")
                self.assertEqual("/etc/dconf/profile/gdm" in got, not debian)
                if not debian:
                    self.assertEqual(got["/etc/dconf/profile/gdm"].splitlines()[:2], ["user-db:user", "system-db:gdm"])
        meta = json.loads(next(c for p, c in got.items() if p.endswith("metadata.json")))
        self.assertEqual((meta["session-modes"], meta["shell-version"]), (["gdm"], ["50"]), "never in your session, and skipped by a GNOME it was not made for")
        code = re.sub(r"//[^\n]*", "", login.EXTENSION_JS)
        self.assertEqual(re.findall(r"\{([^{}]*)\}", code)[1:], ["", ""], "it does nothing")

    def test_names_can_be_read_in_every_rice(self):
        for name in RICES:
            r = rice(name)
            c = r.palette.roles()
            css = login.login_css(c, r.palette.dark, 8, r.style["flavor"], "", "")
            for sel, on in ((r"\.login-dialog \.user-widget \.user-widget-label", c["bg"]), (r"\.login-dialog \.login-dialog-prompt-entry", c["surface"])):
                fg = re.search(sel + r" \{[^}]*?(?<!-)color: (#[0-9a-f]{6})", css)[1]
                self.assertGreaterEqual(C.contrast(fg, on), 6.9, (name, sel))
            self.assertGreaterEqual(C.contrast(login.on_accent(c), c["accent"]), 4.5, name)
            self.assertEqual(css.count("{"), css.count("}"), name)

    def test_lightdm_also_where_its_own_file_decides(self):
        with tempfile.TemporaryDirectory() as tmp:
            main = Path(tmp) / "main.conf"
            for text, wins in (("[greeter]\n#background=\n", False), ("[greeter]\nbackground=/old.png\nposition=10 10\n", True)):
                main.write_text(text)
                with mock.patch.object(login, "MAIN_CONF", main), mock.patch.object(privileged, "file_allowed", lambda _p: True):
                    got = files(self.plan("lightdm"))
                self.assertEqual(str(main) in got, wins)
                if wins:
                    self.assertEqual(got[str(main)], f"[greeter]\nbackground={login.PICTURE}\nposition=10 10\n", "the rest stays")
        self.assertIn("theme-name=LinuxRicer-Login", got["/etc/lightdm/lightdm-gtk-greeter.conf.d/99-linuxricer.conf"])
        self.assertTrue(privileged.file_allowed("/etc/lightdm/lightdm-gtk-greeter.conf"))

    def test_only_fonts_that_everybody_has(self):
        with mock.patch.object(login.runner, "run", lambda argv, **_k: login.runner.Result(True, 0, "/home/me/.local/share/fonts/x.ttf: \n", "")):
            self.assertEqual(login.system_font("Mine"), "")
        with mock.patch.object(login.runner, "run", lambda argv, **_k: login.runner.Result(True, 0, "/home/me/x.ttf: \n/usr/share/fonts/x.ttf: \n", "")):
            self.assertEqual(login.system_font("Ours"), "Ours")

    def test_sddm(self):
        got = files(self.plan("sddm", clock='HH:mm"; x'))
        self.assertIn("Current=linuxricer", got["/etc/sddm.conf.d/zz-linuxricer.conf"])
        conf, qml = got[f"{login.SDDM}/theme.conf"], got[f"{login.SDDM}/Main.qml"]
        self.assertIn('clock="HH:mm x"', conf)
        have = set(re.findall(r'^(\w+)=".*"$', conf, re.M))
        self.assertEqual(set(re.findall(r"config\.(\w+)", qml)) - have, set(), "every value the theme asks for is there")
        self.assertEqual(set(re.findall(r"^import (\S+)", qml, re.M)), {"QtQuick", "SddmComponents"}, "nothing that has to be installed first")

    def test_nested_groups(self):
        text = login.ini("[Greeter]\nX=1\n\n[Greeter][Wallpaper][org.kde.image][General]\nImage[$e]=/old\nMode=2\n[Z]\n", "[Greeter][Wallpaper][org.kde.image][General]", "Image", "/new")
        self.assertEqual(text, "[Greeter]\nX=1\n\n[Greeter][Wallpaper][org.kde.image][General]\nImage=/new\nMode=2\n[Z]\n")
        self.assertEqual(login.ini(None, "[A]", "b", "c"), "[A]\nb=c\n")

    def test_regreet(self):
        with tempfile.TemporaryDirectory() as tmp:
            old = Path(tmp) / "regreet.toml"
            old.write_text('[commands]\nreboot = ["systemctl", "reboot"]\n\n[background]\npath = "/old.jpg"\nfit = "Contain"\n')
            with mock.patch.object(login, "REGREET", old):
                got = tomllib.loads(files(self.plan("regreet"))[str(old)])
        self.assertEqual(got["background"], {"path": login.PICTURE, "fit": "Cover"})
        self.assertEqual(got["commands"], {"reboot": ["systemctl", "reboot"]})
        self.assertIs(got["GTK"]["application_prefer_dark_theme"], True)


if __name__ == "__main__":
    unittest.main()
