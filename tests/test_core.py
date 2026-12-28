"""Core tests. Run with:  python3 -m unittest discover -s tests

Every test runs against a throw-away HOME, so nothing on the machine changes.
Only file actions are executed; gsettings/dconf/xfconf actions are filtered out.
"""

import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import tomllib
import unittest
import zipfile
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock
from xml.dom import minidom

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _isolated import TMP_HOME  # noqa: E402 - first: a throw-away HOME, no desktop session

from linuxricer.core import actions, archive, color, desktop, dsettings, executor, fonts, fsutil, history, paths, runner  # noqa: E402
from linuxricer.core import env as E  # noqa: E402
from linuxricer.core.palette import Palette  # noqa: E402
from linuxricer.core.state import Rice, read_import, shipped_rices  # noqa: E402
from linuxricer import modules as M  # noqa: E402

H = Path(TMP_HOME)


def files_only(plan):
    plan.actions = [a for a in plan.actions if isinstance(a, actions.FileWrite)]
    return plan


class TestIsolationGuard(unittest.TestCase):
    def test_settings_writes_refused_with_fake_home(self):
        self.assertIsNotNone(actions.settings_isolated())
        plan = actions.Plan("x", [actions.GSet("org.gnome.desktop.interface", "gtk-theme", "'X'")])
        res = executor.Executor().apply([plan], "guard")
        self.assertEqual(res.changed, 0)
        self.assertTrue(any("Skipped" in w for w in res.warnings))


class TestPaths(unittest.TestCase):
    def test_home_is_temp(self):
        self.assertEqual(str(paths.HOME), TMP_HOME)

    def test_refuses_outside_home(self):
        with self.assertRaises(fsutil.UnsafePath):
            fsutil.real_target(Path("/etc/passwd"))

    def test_symlink_escape_refused(self):
        link = H / "evil-link"
        if not link.exists():
            link.symlink_to("/etc")
        with self.assertRaises(fsutil.UnsafePath):
            fsutil.atomic_write(link / "x.conf", "nope")

    def test_symlink_inside_home_followed(self):
        real = H / "dotfiles" / "kitty.conf"
        real.parent.mkdir(parents=True, exist_ok=True)
        real.write_text("a\n")
        link = H / "linked.conf"
        if not link.exists():
            link.symlink_to(real)
        fsutil.atomic_write(link, "b\n")
        self.assertTrue(link.is_symlink(), "dotfile symlink must be preserved")
        self.assertEqual(real.read_text(), "b\n")

    def test_written_files_not_executable(self):
        p = H / "perm-test.conf"
        fsutil.atomic_write(p, "x")
        self.assertFalse(os.stat(p).st_mode & 0o111)


class TestBlocks(unittest.TestCase):
    def test_upsert_idempotent_and_remove(self):
        t = "user line\n"
        t1 = fsutil.upsert_block(t, "theme", "include a")
        t2 = fsutil.upsert_block(t1, "theme", "include a")
        self.assertEqual(t1, t2)
        t3 = fsutil.upsert_block(t2, "theme", "include b")
        self.assertIn("include b", t3)
        self.assertNotIn("include a", t3)
        self.assertEqual(fsutil.remove_block(t3, "theme").strip(), "user line")

    def test_css_block_at_start(self):
        t = fsutil.upsert_block("body{}\n", "x", '@import "a";', fsutil.CSS, position="start")
        self.assertTrue(t.startswith("/* >>> linuxricer:x"))

    def test_ini_set(self):
        t = "[a]\nk = 1\n\n[b]\nz = 2\n"
        t = fsutil.ini_set(t, "a", "k", "9")
        t = fsutil.ini_set(t, "b", "new", "3")
        t = fsutil.ini_set(t, "c", "x", "4")
        self.assertIn("k = 9", t)
        self.assertEqual(fsutil.ini_get(t, "b", "new"), "3")
        self.assertEqual(fsutil.ini_get(t, "c", "x"), "4")

    def test_jsonc(self):
        src = '{\n  // comment\n  "a": 1,\n  "workbench.colorTheme": "Old",\n}\n'
        out = fsutil.jsonc_set_top(src, "workbench.colorTheme", "LinuxRicer")
        self.assertIn('"workbench.colorTheme": "LinuxRicer"', out)
        self.assertIn("// comment", out)
        self.assertEqual(fsutil.load_jsonc(out)["a"], 1)
        empty = fsutil.jsonc_set_top("", "x", True)
        self.assertEqual(json.loads(empty), {"x": True})

    def test_one_key_at_the_top_of_a_json_file(self):
        put = fsutil.jsonc_set_top
        nested = put('{\n  "[markdown]": {"font": "a"},\n  "x": 1\n}', "font", "b")
        self.assertEqual(json.loads(nested), {"font": "b", "[markdown]": {"font": "a"}, "x": 1}, "the one inside is another setting")
        for old in ('{"t": {"name": "a", "mode": "dark"}, "x": 1}', '{\n  "t": { // "}" mine\n    "name": "a" },\n  "x": 1 }', '{"x": "\\"}, \\"t\\": 1", "t": [1, {"t": 2}]}'):
            with self.subTest(old):
                x = fsutil.load_jsonc(old)["x"]
                once = put(old, "t", {"name": "b"})
                self.assertEqual(fsutil.load_jsonc(once), {"x": x, "t": {"name": "b"}})
                self.assertEqual(put(once, "t", {"name": "b"}), once, "a second time changes nothing")
        # until 1.12.1 every apply added one more of these to the cli.json of OpenCode
        many = '{\n    "t": {"name": "b"},\n    "t": {"name": "b"},\n  // mine\n    "t": {"name": "b"},\n  "x": 1\n}\n'
        self.assertEqual(put(many, "t", {"name": "b"}), '{\n  // mine\n    "t": {"name": "b"},\n  "x": 1\n}\n')
        self.assertEqual(put('{"t": 1, "x": 2, "t": 3}', "t", 4), '{"x": 2, "t": 4}')
        for bad in ("[1]", "{broken", '{"a": }', '{"a": 1', '{"a" 1}'):
            with self.subTest(bad), self.assertRaises(ValueError):
                put(bad, "t", 1)


class TestAssignments(unittest.TestCase):
    def test_empty_lines_around_the_setting_stay(self):
        old = 'pane_frames true\n\n  theme "nord"  \n\nkeybinds {\n}\n'
        new = fsutil.replace_assignment(old, r'^\s*theme\s+"[^"]*"\s*$', 'theme "linuxricer"')
        self.assertEqual(new, old.replace('  theme "nord"  ', 'theme "linuxricer"'))
        self.assertEqual(fsutil.replace_assignment(new, r'^\s*theme\s+"[^"]*"\s*$', 'theme "linuxricer"'), new)


class TestPalette(unittest.TestCase):
    def test_validation(self):
        with self.assertRaises(ValueError):
            Palette.from_dict({"bg": "red; rm -rf ~"})
        with self.assertRaises(ValueError):
            Palette.from_dict({"ansi": ["#000000"] * 3})
        p = Palette.from_dict({"bg": "#ABC", "name": "x" * 500})
        self.assertEqual(p.bg, "#aabbcc")
        self.assertEqual(len(p.name), 64)

    def test_contrast(self):
        self.assertGreater(color.contrast("#000000", "#ffffff"), 20)
        fg = color.ensure_contrast("#444444", "#000000", 4.5)
        self.assertGreaterEqual(color.contrast(fg, "#000000"), 4.5)


class TestRiceImport(unittest.TestCase):
    def test_untrusted_rice_is_sanitised(self):
        evil = Rice().to_dict()
        evil["modules"] = {"kitty": {"font": "../../etc/passwd", "opacity": 0.9, "x": "a\nb"},
                           "../bad": {"a": 1}, "tmux": {"layout": "hud", "__class__": "x"}}
        evil["wallpaper"] = "/etc/shadow"
        evil["fonts"]["mono"] = "Mono; $(reboot)"
        evil["desktop"]["gtk_theme"] = "../../.ssh"
        f = H / "evil.json"
        f.write_text(json.dumps(evil))
        d = read_import(f)
        self.assertNotIn("../bad", d["modules"])
        self.assertNotIn("font", d["modules"]["kitty"])
        self.assertNotIn("x", d["modules"]["kitty"])
        self.assertEqual(d["wallpaper"], "")
        self.assertEqual(d["fonts"]["mono"], "JetBrains Mono")
        self.assertEqual(d["desktop"]["gtk_theme"], "")

    def test_icons_are_32_pixels_and_the_panel_has_room_for_them(self):
        rice = Rice()
        self.assertEqual((rice.style["panel_icons"], rice.style["launcher_icons"], rice.style["dock_icons"]), (32, 32, 48))
        size = {o.key: o for o in M.get("xfce_panel").options}
        self.assertEqual(M.get("xfce_panel").default_options(rice, E.get())["size"], 44)
        self.assertEqual(M.get("xfce_panel").default_options(rice, E.get())["icon_size"], 32)
        rice.style["panel_icons"] = 96
        self.assertEqual(M.get("xfce_panel").default_options(rice, E.get())["size"], size["size"].max)
        # version 1 says 24 and 28 without anyone choosing them. Anything else was chosen
        old = {**Rice().to_dict(), "version": 1}
        old["style"] = {**old["style"], "panel_icons": 24, "launcher_icons": 28}
        rice.load_dict(old)
        self.assertEqual((rice.style["panel_icons"], rice.style["launcher_icons"]), (32, 32))
        old["style"].update(panel_icons=20, launcher_icons=40)
        rice.load_dict(old)
        self.assertEqual((rice.style["panel_icons"], rice.style["launcher_icons"]), (20, 40))
        new = rice.to_dict()
        new["style"]["panel_icons"] = 24
        rice.load_dict(new)
        self.assertEqual(rice.style["panel_icons"], 24, "now it is a choice")

    def test_not_a_rice(self):
        f = H / "nope.json"
        f.write_text('{"hello": 1}')
        with self.assertRaises(ValueError):
            read_import(f)


class TestArchive(unittest.TestCase):
    def _tar(self, members):
        p = H / f"t{len(members)}{os.getpid()}.tar.gz"
        with tarfile.open(p, "w:gz") as tf:
            for name, data, kind in members:
                ti = tarfile.TarInfo(name)
                if kind == "sym":
                    ti.type = tarfile.SYMTYPE
                    ti.linkname = data
                    tf.addfile(ti)
                else:
                    ti.size = len(data)
                    ti.mode = 0o755
                    tf.addfile(ti, io.BytesIO(data))
        return p

    def test_traversal_and_symlinks_skipped(self):
        p = self._tar([("MyTheme/gtk-3.0/gtk.css", b"window{}", "f"),
                       ("../../escape.txt", b"x", "f"),
                       ("/abs.txt", b"x", "f"),
                       ("MyTheme/link", "/etc/passwd", "sym"),
                       ("MyTheme/install.sh", b"#!/bin/sh\necho hi", "f")])
        rep = archive.install_theme_archive(p)
        self.assertEqual([n for _k, n, _d in rep.installed], ["MyTheme"])
        dest = paths.DATA / "themes/MyTheme"
        self.assertTrue((dest / "gtk-3.0/gtk.css").is_file())
        self.assertFalse((dest / "link").exists())
        self.assertFalse(os.stat(dest / "install.sh").st_mode & 0o111, "extracted files must not be executable")
        self.assertFalse((H.parent / "escape.txt").exists())
        self.assertGreaterEqual(len(rep.skipped), 3)

    def test_icon_theme_symlinks_kept_only_inside(self):
        p = self._tar([("Linky/index.theme", b"[Icon Theme]\nName=L\nDirectories=16\n", "f"),
                       ("Linky/16/a.svg", b"<svg/>", "f"),
                       ("Linky/16/b.svg", "a.svg", "sym"),
                       ("Linky/22", "16", "sym"),
                       ("Linky/16/up.svg", "../../../../outside.svg", "sym"),
                       ("Linky/16/abs.svg", "/usr/share/icons/x.svg", "sym")])
        dest = archive.install_theme_archive(p).installed[0][2]
        self.assertEqual(os.readlink(dest / "16/b.svg"), "a.svg")
        self.assertTrue((dest / "22/a.svg").is_file())
        self.assertFalse((dest / "16/up.svg").is_symlink())
        self.assertFalse((dest / "16/abs.svg").is_symlink())

    def test_bundled_themes_unpack_whole(self):
        found = sorted((paths.DATA_ROOT / "bundled").glob("*/*.tar.xz"))
        self.assertTrue(found)
        for a in found:
            with tarfile.open(a) as tf:
                self.assertEqual({n.split("/")[0] for n in tf.getnames()}, {a.name[:-7]}, a.name)
                for m in tf.getmembers():
                    self.assertTrue(m.isfile() or m.isdir() or m.issym(), m.name)
                    if m.issym():
                        self.assertTrue(archive._link_ok(archive._safe_rel(m.name), m.linkname), m.name)

    def test_zip_icons(self):
        p = H / "icons.zip"
        with zipfile.ZipFile(p, "w") as zf:
            zf.writestr("Cool-Icons/index.theme", "[Icon Theme]\nName=Cool\nDirectories=scalable\n")
            zf.writestr("Cool-Icons/scalable/a.svg", "<svg/>")
        rep = archive.install_theme_archive(p)
        self.assertEqual(rep.installed[0][0], "icons")

    def test_fonts_only_font_files(self):
        p = H / "fonts.zip"
        with zipfile.ZipFile(p, "w") as zf:
            zf.writestr("a/Font-Regular.ttf", b"\x00\x01")
            zf.writestr("a/readme.sh", "rm -rf ~")
        inst, _sk = archive.install_fonts([p])
        self.assertEqual([x.name for x in inst], ["Font-Regular.ttf"])


class Presets:
    """Every target with every preset. In three parts, so that they can run at the same time."""
    part = 0

    @classmethod
    def setUpClass(cls):
        from linuxricer.modules.drawn import apps
        few = mock.patch.object(apps, "installed", lambda: ["org.gnome.Nautilus", "utilities-terminal"])  # not every app of whoever runs this
        few.start()
        cls.addClassCleanup(few.stop)

    def test_every_module_plans_with_every_preset(self):
        from linuxricer.core.state import BUILTIN_RICES
        env = E.get()
        for preset in BUILTIN_RICES[self.part::3]:
            rice = Rice()
            rice.load_dict(preset, trusted=True)
            for m in M.all_modules():
                with self.subTest(preset=preset["name"], m=m.id):
                    items = actions.preview([m.build(rice, env)])
                    self.assertFalse([i for i in items if i.kind == "error"], m.id)


class TestPresets1(Presets, unittest.TestCase):
    part = 0


class TestPresets2(Presets, unittest.TestCase):
    part = 1


class TestPresets3(Presets, unittest.TestCase):
    part = 2


class TestModules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.env = E.get()
        cls.rice = Rice()

    def test_every_module_plans(self):
        for m in M.all_modules():
            with self.subTest(m=m.id):
                plan = m.build(self.rice, self.env)
                items = actions.preview([plan])
                self.assertFalse([i for i in items if i.kind == "error"], m.id)

    def test_graffiti_flavor_picks_graffiti_layouts(self):
        from linuxricer.core.state import BUILTIN_RICES
        rice = Rice()
        rice.load_dict(next(d for d in BUILTIN_RICES if d["name"] == "Wildstyle Graffiti"), trusted=True)
        rice.style["flavor"] = "graffiti"  # the plain one, which any rice can choose
        self.assertEqual(M.get("tmux").default_options(rice, self.env)["layout"], "graffiti")
        self.assertEqual(M.get("gtk_theme").default_options(rice, self.env)["template"], "wildstyle")
        self.assertEqual(M.get("obsidian").default_options(rice, self.env)["theme"], "wildstyle")
        from linuxricer.modules.gtk import xfwm_theme
        files = xfwm_theme(rice.palette.roles(), 32, 10, "paint", "center", True)
        self.assertIn("close-prelight.png", files)
        self.assertIn("themerc", files)

    def test_generated_toml_parses(self):
        ids = ["alacritty", "starship", "yazi", "tuios", "fcmgr"]
        plans = [files_only(M.get(i).build(self.rice, self.env)) for i in ids]
        res = executor.Executor().apply(plans, "toml test")
        self.assertTrue(res.ok, res.warnings)
        for f in (".config/alacritty/alacritty.toml", ".config/alacritty/linuxricer.toml",
                  ".config/linuxricer/starship.toml", ".config/yazi/theme.toml",
                  ".config/yazi/flavors/linuxricer.yazi/flavor.toml", ".config/tuios/config.toml", ".config/fcmgr/theme.toml"):
            tomllib.loads((H / f).read_text())
        history.restore(next(t for t in history.list_transactions() if t.id == res.txn_id))

    def test_apply_restore_roundtrip(self):
        kitty = H / ".config/kitty/kitty.conf"
        kitty.parent.mkdir(parents=True, exist_ok=True)
        kitty.write_text("font_size 14\n")
        fish = mock.patch.object(runner, "which", lambda n, real=runner.which: "/usr/bin/fish" if n == "fish" else real(n))  # installed, never started
        fish.start()
        self.addCleanup(fish.stop)
        ids = ["kitty", "tmux", "vim", "neovim", "rofi", "waybar", "hyprland", "gtk_theme", "obsidian", "fish", "fcmgr", "yazi", "tuios", "herdr", "eza", "micro", "ulauncher"]
        plans = [files_only(M.get(i).build(self.rice, self.env)) for i in ids]
        ex = executor.Executor()
        res = ex.apply(plans, "roundtrip")
        self.assertTrue(res.ok and res.changed > 10, res.warnings)
        self.assertIn("include linuxricer.conf", kitty.read_text())
        again = ex.apply([files_only(M.get(i).build(self.rice, self.env)) for i in ids], "again")
        self.assertEqual(again.changed, 0, "re-applying must be idempotent")
        txn = next(t for t in history.list_transactions() if t.id == res.txn_id)
        self.assertEqual(history.restore(txn), [])
        self.assertEqual(kitty.read_text(), "font_size 14\n")
        self.assertFalse((H / ".config/kitty/linuxricer.conf").exists())
        self.assertFalse((paths.DATA / "themes/LinuxRicer/xfwm4/themerc").exists())
        for f in ("fcmgr/theme.toml", "herdr/config.toml", "eza/theme.yml", "micro/settings.json", "ulauncher/user-themes/linuxricer/theme.css", "tuios/glyphs/linuxricer.json"):
            self.assertFalse((H / ".config" / f).exists(), f)

    def test_restore_keeps_user_edits(self):
        f = H / ".config/foot/foot.ini"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("[main]\nfont=x\n")
        res = executor.Executor().apply([files_only(M.get("foot").build(self.rice, self.env))], "foot")
        f.write_text(f.read_text() + "user-edit=1\n")
        txn = next(t for t in history.list_transactions() if t.id == res.txn_id)
        warns = history.restore(txn)
        self.assertTrue(any("changed after applying" in w for w in warns))
        kept = list((txn.dir / "conflicts").glob("*foot.ini"))
        self.assertTrue(kept and "user-edit=1" in kept[0].read_text())


class TestFcmgr(unittest.TestCase):
    """fcmgr doesn't use a theme file with a mistake in it, so every rice has to give a good one."""

    FILE = H / ".config/fcmgr/theme.toml"

    @staticmethod
    def theme(rice, **style):
        rice.style.update(style)
        plan = M.get("fcmgr").build(rice, E.get())
        return tomllib.loads(plan.actions[0].resolve().decode())

    def test_every_rice_gives_a_theme_fcmgr_can_use(self):
        for d in shipped_rices():
            with self.subTest(rice=d["name"]):
                rice = Rice()
                rice.load_dict(d, trusted=True)
                t = self.theme(rice)
                self.assertEqual(t["background"], rice.palette.roles()["bg"], "the background the terminals get")
                self.assertIn(t.pop("buttons"), ("round", "block", "square"))
                self.assertEqual(t.pop("name"), rice.palette.name)
                self.assertGreaterEqual(t.keys(), {"background", "text", "surface", "selection", "border", "muted", "accent"})
                for key, colour in t.items():
                    self.assertRegex(colour, r"^#[0-9a-f]{6}$", key)

    def test_buttons_go_with_the_rice(self):
        for want, style in (("square", {"radius": 2}), ("square", {"radius": 12, "flavor": "hud"}), ("square", {"radius": 0, "nerd_font": False}),
                            ("round", {"radius": 12}), ("block", {"radius": 12, "nerd_font": False})):
            with self.subTest(style=style):
                self.assertEqual(self.theme(Rice(), **style)["buttons"], want)
        for shape in ("round", "block", "square"):
            rice = Rice()
            rice.modules["fcmgr"] = {"buttons": shape}
            self.assertEqual(self.theme(rice, radius=0 if shape == "round" else 12)["buttons"], shape, "what was chosen wins")

    def test_undo_brings_back_the_theme_that_was_there(self):
        for before in (None, 'background = "#101010"\ntext = "#eeeeee"\n'):
            with self.subTest(before=before):
                self.FILE.parent.mkdir(parents=True, exist_ok=True)
                if before:
                    self.FILE.write_text(before)
                plan = M.get("fcmgr").build(Rice(), E.get())
                self.assertEqual([type(a) for a in plan.actions], [actions.FileWrite], "a running fcmgr notices by itself")
                res = executor.Executor().apply([plan], "fcmgr")
                self.assertTrue(res.ok, res.warnings)
                self.assertNotEqual(self.FILE.read_text(), before)
                self.assertEqual(history.restore(next(t for t in history.list_transactions() if t.id == res.txn_id)), [])
                self.assertEqual(self.FILE.read_text() if self.FILE.exists() else None, before)
        self.FILE.unlink()


def every_rice():
    for d in shipped_rices():
        rice = Rice()
        rice.load_dict(d, trusted=True)
        yield rice


def files_of(mid, rice, **options):
    """{name of the file: what an apply would write into it}, when there is nothing yet"""
    rice.modules[mid] = options
    return {a.path.name: a.resolve().decode("utf-8", "replace") for a in M.get(mid).build(rice, E.get()).actions if isinstance(a, actions.FileWrite) and a.path.suffix != ".png"}


class TestTerminalProgramFiles(unittest.TestCase):
    """What eza, herdr, micro, TUIOS and Yazi read has to be right in every rice, and in their own language."""

    def test_every_rice_gives_files_they_can_read(self):
        colour = r"#[0-9a-f]{6}"
        for rice in every_rice():
            c = rice.palette.roles()
            with self.subTest(rice=rice.name):
                tomllib.loads(files_of("yazi", rice)["flavor.toml"])  # the official one, where there is one
                got = files_of("yazi", rice, official=False)
                flavor = tomllib.loads(got["flavor.toml"])
                self.assertEqual(tomllib.loads(got["theme.toml"])["flavor"]["dark"], "linuxricer")
                self.assertEqual(flavor["mgr"], flavor["manager"], "the same for the old name and the new one")
                for mode in ("normal", "select", "unset"):
                    st = flavor["mode"][f"{mode}_alt"]
                    self.assertGreaterEqual(color.contrast(st["fg"], st["bg"]), 4.4, mode)

                got = files_of("tuios", rice)
                glyphs, conf = json.loads(got["linuxricer.json"]), tomllib.loads(got["config.toml"])["appearance"]
                self.assertEqual((conf["theme"], conf["glyphs"]), ("linuxricer", "linuxricer"))
                self.assertIn(conf["border_style"], ("glyphs", "normal", "rounded"))
                self.assertEqual({len(v) for v in glyphs["border"].values()}, {1})

                conf = tomllib.loads(files_of("herdr", rice)["config.toml"])
                self.assertEqual(conf["ui"]["accent"], c["accent"])
                custom = conf["theme"]["custom"]
                self.assertEqual(custom.pop("panel_bg"), "reset", "the terminal shows through")
                for k, v in custom.items():
                    self.assertRegex(v, f"^{colour}$", k)
                self.assertGreaterEqual(color.contrast(custom["overlay0"], custom["sidebar_bg"]), 3)
                self.assertGreaterEqual(color.contrast(custom["surface_dim"], custom["accent"]), 2.5, "words on the tab you are in")

                got = files_of("micro", rice)
                conf = json.loads(got["settings.json"])
                self.assertEqual((conf["colorscheme"], len(conf["divchars"]), len(conf["scrollbarchar"])), ("linuxricer", 2, 1))
                for ln in got["linuxricer.micro"].splitlines()[1:]:
                    self.assertRegex(ln, f'^color-link [a-zA-Z.-]+ "(bold |italic |underline )?({colour})?(,{colour})?"$')

                theme = dict(ln.split(": ", 1) for ln in files_of("eza", rice)["theme.yml"].splitlines() if not ln.startswith("#"))
                self.assertGreater(len(theme), 12)
                for k, v in theme.items():  # JSON is YAML too
                    self.assertRegex(json.dumps(json.loads(v)), colour, k)

    def test_the_glyphs_of_tuios_reach_it(self):
        """It passes over "border.top" without a word: the border is an object of its own."""
        rice = next(r for r in every_rice() if r.name == "Christmas Night")
        glyphs = json.loads(files_of("tuios", rice)["linuxricer.json"])
        self.assertEqual("".join(glyphs["border"].values()), "❄─❄│❄─❄│")
        self.assertFalse([k for k in glyphs if "." in k])
        self.assertEqual(tomllib.loads(files_of("tuios", rice, border="double")["config.toml"])["appearance"]["border_style"], "double", "what was chosen wins")
        rice.style["nerd_font"] = False
        plain = files_of("tuios", rice)
        self.assertEqual(json.loads(plain["linuxricer.json"])["inherits"], "unicode")
        self.assertNotRegex(plain["linuxricer.json"] + files_of("yazi", rice)["flavor.toml"], "[\ue000-\uf8ff\U000f0000-\U000fffff]", "no symbols of a font that is not there")

    def test_eza_and_ls_agree(self):
        from linuxricer.modules.cli import ls_colors
        rc = H / ".bashrc"
        had = rc.read_text() if rc.exists() else None
        self.addCleanup(lambda: rc.write_text(had) if had is not None else rc.unlink(missing_ok=True))
        rc.write_text("# mine\n")
        text = files_of("eza", Rice())[".bashrc"]
        self.assertTrue(text.startswith("# mine\n"))
        self.assertNotIn(".bashrc", files_of("eza", Rice(), ls=False), "only when it is wanted")
        line = ls_colors(Rice().palette.roles())
        self.assertIn(f'export LS_COLORS="{line}"', text)
        for part in line.split(":"):
            self.assertRegex(part, r"^(\*\.)?[a-z0-9]+=(\d;)*38;2;\d{1,3};\d{1,3};\d{1,3}$")
        out = subprocess.run(["ls", "-d", "--color=always", str(H)], capture_output=True, text=True, env={"LS_COLORS": line, "PATH": os.environ["PATH"], "TERM": "xterm-256color"})
        self.assertEqual(out.stderr, "")
        r, g, b = (int(Rice().palette.accent[i:i + 2], 16) for i in (1, 3, 5))
        self.assertIn(f"38;2;{r};{g};{b}m", out.stdout)

    def test_ghostty_only_gets_words_it_knows(self):
        """It opens a window with the mistakes in it at every start."""
        def theme(said):
            with mock.patch.object(runner, "which", lambda n: "/usr/bin/" + n if said else None), \
                    mock.patch.object(runner, "run", lambda *a, **k: mock.Mock(out=said, ok=True)):
                return files_of("ghostty", Rice())["linuxricer"]
        for said, split, search in ((None, False, False), ("Ghostty 1.0.1\n\nVersion\n  - version: 1.0.1\n", False, False), ("Ghostty 1.2.3\n", True, False),
                                    ("Ghostty 1.3.0-dev+0000000\n\nVersion\n", True, True), ("what?", False, False)):
            with self.subTest(said):
                text = theme(said)
                self.assertEqual(("split-divider-color" in text, "search-background" in text), (split, search))


class TestUlauncher(unittest.TestCase):
    def test_the_files_of_every_rice(self):
        for rice in every_rice():
            with self.subTest(rice=rice.name):
                got = files_of("ulauncher", rice)
                names = json.loads(got["manifest.json"])
                self.assertEqual((names["name"], names["css_file"]), ("linuxricer", "theme.css"))
                self.assertEqual(got["theme.css"].count("{"), got["theme.css"].count("}"))
                self.assertNotRegex(got["theme.css"], r"https?:|@import|\$")
                row = re.findall(r"\.selected\.item-box \{ background-color: (#[0-9a-f]{6})", got["theme.css"])[0]
                self.assertGreaterEqual(color.contrast(names["matched_text_hl_colors"]["when_selected"], row), 3, "the letters you typed")

    def test_your_settings_stay(self):
        a = next(a for a in M.get("ulauncher").build(Rice(), E.get()).actions if getattr(a, "path", Path()).name == "settings.json")
        for old, key in (('{"hotkey-show-app": "<Primary>space", "theme-name": "dark"}', "theme-name"), ('{"theme_name": "dark", "grab_mouse_pointer": false}', "theme_name")):
            new = a.content(old)
            self.assertEqual(json.loads(new), {**json.loads(old), key: "linuxricer"})
            self.assertEqual(a.content(new), new)


class TestThunderbird(unittest.TestCase):
    def setUp(self):
        from linuxricer.modules import apps
        self.apps = apps
        base = Path(self.enterContext(tempfile.TemporaryDirectory(dir=H)))
        self.profile = base / "abc.default"
        self.profile.mkdir()
        (base / "profiles.ini").write_text("[Profile0]\nName=default\nIsRelative=1\nPath=abc.default\nDefault=1\n")
        (self.profile / "user.js").write_text('user_pref("mail.mine", 1);\n')
        self.enterContext(mock.patch.object(apps, "THUNDERBIRD_BASES", [("Thunderbird", base)]))

    def test_every_rice_colours_the_window_and_nothing_else(self):
        for rice in every_rice():
            with self.subTest(rice=rice.name):
                css = files_of("thunderbird", rice)["linuxricer.css"]
                self.assertEqual(css.count("{"), css.count("}"))
                self.assertNotRegex(css, r"https?:|file:|@import|\$|alpha\(")
                for pic in re.findall(r"""url\(["']?([^"')]*)""", css):
                    self.assertTrue(pic.startswith("data:image/"), pic[:50])
                v = dict(re.findall(r"--([\w-]+): (#[0-9a-f]{6}) !important", css))
                for words, ground in (("toolbox-text-color", "toolbox-background-color"), ("sidebar-text-color", "sidebar-background-color"), ("spaces-button-text-color", "spaces-bg-color"),
                                      ("color-text-base", "color-surface-base")):
                    self.assertGreaterEqual(color.contrast(v[words], v[ground]), 4.4, words)

    def test_undo_leaves_the_profile_as_it_was(self):
        def state():
            return {str(f.relative_to(self.profile)): f.read_text() for f in self.profile.rglob("*") if f.is_file()}
        before = state()
        res = executor.Executor().apply([files_only(M.get("thunderbird").build(Rice(), E.get()))], "mail")
        self.assertTrue(res.ok, res.warnings)
        self.assertIn('user_pref("mail.mine", 1);', state()["user.js"])
        self.assertIn('@import url("linuxricer.css");', state()["chrome/userChrome.css"])
        self.assertEqual(executor.Executor().apply([files_only(M.get("thunderbird").build(Rice(), E.get()))], "again").changed, 0)
        self.assertEqual(history.restore(next(t for t in history.list_transactions() if t.id == res.txn_id)), [])
        self.assertEqual(state(), before)

    def test_without_a_profile_it_says_so(self):
        self.apps.THUNDERBIRD_BASES[:] = [("Thunderbird", H / "never-started")]
        plan = M.get("thunderbird").build(Rice(), E.get())
        self.assertFalse(plan.actions)
        self.assertTrue(plan.notes)


class TestLibreOffice(unittest.TestCase):
    MINE = '<item oor:path="/org.openoffice.Office.Common/Misc"><prop oor:name="FirstRun" oor:op="fuse"><value>false</value></prop></item>\n'

    def setUp(self):
        from linuxricer.modules import apps
        self.apps = apps
        self.file = Path(self.enterContext(tempfile.TemporaryDirectory(dir=H))) / "registrymodifications.xcu"
        self.before = ('<?xml version="1.0" encoding="UTF-8"?>\n<oor:items xmlns:oor="http://openoffice.org/2001/registry" xmlns:xs="http://www.w3.org/2001/XMLSchema" '
                       f'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">\n{self.MINE}</oor:items>\n')
        self.file.write_text(self.before)
        self.enterContext(mock.patch.object(apps, "office_profiles", lambda: [self.file]))

    def plan(self, rice=None, running=False, **options):
        rice = rice or Rice()
        rice.modules["libreoffice"] = options
        with mock.patch.object(self.apps.runner, "process_running", lambda _n: running):
            return M.get("libreoffice").build(rice, E.get())

    def test_every_rice_adds_one_scheme(self):
        for rice in every_rice():
            with self.subTest(rice=rice.name):
                edit = self.plan(rice, page=True).actions[0].content
                new = edit(self.before)
                minidom.parseString(new)
                self.assertIn(self.MINE, new)
                self.assertEqual(new.count('<node oor:name="LinuxRicer"'), 1)
                self.assertIn(f'<node oor:name="DocColor"><prop oor:name="Color" oor:op="fuse"><value>{int(rice.palette.bg[1:], 16)}</value>', new)
                self.assertEqual(edit(new), new, "applying again changes nothing")

    def test_what_libreoffice_made_of_it_goes_too(self):
        """It writes each value on a line of its own when it closes."""
        theirs = ('<item oor:path="/org.openoffice.Office.UI/ColorScheme/ColorSchemes/org.openoffice.Office.UI:ColorScheme[\'LinuxRicer\']/AppBackground">'
                  '<prop oor:name="Color" oor:op="fuse"><value>1</value></prop></item>\n')
        other = theirs.replace("LinuxRicer", "Mine")
        new = self.plan().actions[0].content(self.before.replace(self.MINE, self.MINE + theirs + other))
        self.assertNotIn(theirs, new)
        self.assertIn(other, new)

    def test_the_page_stays_white_unless_you_want_it(self):
        text = self.plan().actions[0].content(self.before)
        self.assertIn(f'<node oor:name="DocColor"><prop oor:name="Color" oor:op="fuse"><value>{0xffffff}</value>', text)
        self.assertIn('<prop oor:name="UseOnlyWhiteDocBackground" oor:op="fuse"><value>true</value>', text)

    def test_nothing_is_written_while_it_runs(self):
        plan = self.plan(running=True)
        self.assertFalse(plan.actions)
        self.assertIn("Close it", " ".join(plan.notes))

    def test_a_file_it_does_not_understand_stays(self):
        self.assertEqual(self.plan().actions[0].content("<broken"), "<broken")

    def test_undo(self):
        res = executor.Executor().apply([self.plan()], "office")
        self.assertTrue(res.ok, res.warnings)
        self.assertIn("LinuxRicer", self.file.read_text())
        self.assertEqual(history.restore(next(t for t in history.list_transactions() if t.id == res.txn_id)), [])
        self.assertEqual(self.file.read_text(), self.before)


class TestObsidianThemes(unittest.TestCase):
    def test_the_themes_talk_to_their_readers(self):
        """Not about how they came to be: these comments are read by whoever opens the file."""
        for f in sorted((paths.DATA_ROOT / "obsidian-themes").glob("*/theme.css")):
            css = f.read_text(encoding="utf-8")  # with lines of a megabyte: look for the words only
            said = [css[max(0, m.start() - 60):m.end() + 60] for m in re.finditer(r"(?i)\bthe user\b|user-supplied|\(you\)|supplied (?:by|artwork|five)|reference theme", css)]
            self.assertEqual(said, [], f.parent.name)

    def test_the_tab_bar_is_level_with_the_window_buttons(self):
        """Obsidian never moves its window buttons, so a theme that moves the tab bar needs the section that moves its
        icons back. What each theme needs was measured in the real Obsidian (see tools/level_obsidian_bars.py)."""
        from linuxricer.core import obsidian_themes as O
        from tools import level_obsidian_bars as L
        for path, bars in L.files().items():
            with self.subTest(path.parent.name):
                css = path.read_text(encoding="utf-8")
                self.assertEqual(css.count(L.START), 1)
                self.assertTrue(css == L.level(css, bars), "run tools/level_obsidian_bars.py")
        space = re.compile(r"(?:^|[;{\s])(?:padding(?:-top)?|margin-top|border-top(?:-width)?|min-height)\s*:\s*(?!0(?:px)?[\s;}]|none|unset|initial)")
        for name, info in O.index().items():
            if info["author"] != "LinuxRicer" or info["dir"] in L.BARS:
                continue
            css = re.sub(r"/\*.*?\*/", "", O.theme_files(name)["theme.css"], flags=re.S)
            for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", css):
                for sel in m[1].split(","):
                    if re.search(r"(\.workspace-split\.mod-(root|left-split)|\.workspace-tab-header-container)\s*$", sel) and ".is-mobile" not in sel:
                        self.assertIsNone(space.search(m[2]), f"{name}: {sel.strip()} moves the tab bar. Measure it and name it in BARS")

    def test_nested_css_blocks(self):
        from linuxricer.core import obsidian_themes as O
        got = O.blocks(".theme-dark{--a:#111; .x{color:red} --b:#222;} @media print{.theme-dark{--c:#333}}")
        self.assertEqual(got, [(".theme-dark", "--a:#111; --b:#222;")])

    def test_cyclic_vars_terminate(self):
        from linuxricer.core import obsidian_themes as O
        env = {"--a": "var(--b)", "--b": "var(--a, #123456)", "--c": "calc(var(--c) + 1)"}
        self.assertEqual(O.to_hex("var(--a)", env), "#123456")
        self.assertIsNone(O.to_hex("var(--c)", env))

    def test_bundled_themes_are_local_only(self):
        from linuxricer.core import obsidian_themes as O
        idx = O.index()
        self.assertGreaterEqual(len(idx), 70)
        for name in idx:
            files = O.theme_files(name)
            self.assertIn("theme.css", files, name)
            self.assertNotRegex(files["theme.css"], r"(?i)(@import|url\()\s*['\"]?https?://", name)
            self.assertEqual(json.loads(files["manifest.json"])["name"], name)

    def test_community_themes_are_their_authors_files(self):
        """An edited copy or a palette from somewhere else must never carry an author's name."""
        import hashlib

        from linuxricer.core import obsidian_themes as O
        from tools import official_themes as T
        for name, o in T.OFFICIAL.items():
            css = O.theme_files(name)["theme.css"]
            head, _, body = css.partition("*/\n")
            self.assertIn(o["commit"][:10], head, name)
            self.assertEqual(O.index()[name], T.entry(name, body), f"{name}: palette is not the theme's own")
            if "left out" not in head:
                self.assertEqual(hashlib.sha256(body.encode()).hexdigest(), o["sha256"], name)

    def test_no_two_rices_look_the_same(self):
        from linuxricer.core.state import BUILTIN_RICES, obsidian_rices
        seen: dict[tuple, str] = {}
        for d in BUILTIN_RICES + obsidian_rices():
            p = d["palette"]
            key = (p["bg"], p["fg"], p["accent"], p["accent2"], *p["ansi"])
            self.assertNotIn(key, seen, f"{d['name']} has the palette of {seen.get(key)}")
            seen[key] = d["name"]

    def test_brutalist_stays_square(self):
        from linuxricer.core.state import obsidian_rices
        d = next(d for d in obsidian_rices() if d["name"] == "Carbon Brutalist")
        self.assertEqual(d["style"]["radius"], 0)

    def _vault(self):
        vault = H / "Notes"
        (vault / ".obsidian").mkdir(parents=True, exist_ok=True)
        cfg = paths.CONFIG / "obsidian/obsidian.json"
        cfg.parent.mkdir(parents=True, exist_ok=True)
        cfg.write_text(json.dumps({"vaults": {"abc": {"path": str(vault)}}}))
        return vault

    def test_obsidian_rice_installs_original_theme(self):
        from linuxricer.core.state import obsidian_rices
        vault = self._vault()
        rice = Rice()
        rice.load_dict(next(d for d in obsidian_rices() if d["name"] == "Kemet"), trusted=True)
        res = executor.Executor().apply([files_only(M.get("obsidian").build(rice, E.get()))], "obsidian kemet")
        self.assertTrue(res.ok, res.warnings)
        self.assertTrue((vault / ".obsidian/themes/Kemet/theme.css").is_file())
        self.assertEqual(json.loads((vault / ".obsidian/appearance.json").read_text())["cssTheme"], "Kemet")
        history.restore(next(t for t in history.list_transactions() if t.id == res.txn_id))

    def test_wildstyle_recolour_changes_only_colour_tokens(self):
        from linuxricer.core.schemes import by_name
        from linuxricer.modules.base import Context
        from linuxricer.modules.editors import wildstyle_obsidian_css
        rice = Rice()
        rice.set_palette(by_name("Catppuccin Mocha"))
        css = wildstyle_obsidian_css(Context(rice, E.get(), M.get("obsidian")))
        orig = (paths.DATA_ROOT / "obsidian-themes/Wildstyle/theme.css").read_text()

        def outside_tokens(text):
            a = text.index(".theme-dark {")
            b = text.index("\n}\n", text.index(".theme-light {"))
            return text[text.index("/* ===", 0):a] + text[b:]
        self.assertEqual(outside_tokens(css), outside_tokens(orig))
        self.assertIn("--gf-void: #1e1e2e;", css)
        self.assertNotIn("#C6FF3D", css[css.index(".theme-dark {"):css.index("\n}\n", css.index(".theme-dark {"))])

    def test_wildstyle_wins_from_obsidians_own_rules(self):
        """Obsidian styles every second table header and the note title with stronger selectors than a plain
        `th` or `.inline-title`; the theme has to answer both, in the original and in the recoloured one."""
        original = (paths.DATA_ROOT / "obsidian-themes/Wildstyle/theme.css").read_text()
        self.assertRegex(original, r"\.markdown-rendered th,\n\.markdown-rendered thead tr > th:nth-child\(2n\+2\) \{\n  background-color: var\(--gf-accent\);")
        self.assertIn("--table-column-alt-background: transparent;", original)
        self.assertRegex(original, r"\.inline-title:not\(\[data-level\]\) \{\n  font-family: var\(--gf-font-display\);")
        self.assertIn("--inline-title-font: var(--gf-font-display);", original)

    def test_wildstyle_table_header_can_be_read_in_every_palette(self):
        from linuxricer.core.schemes import by_name
        from linuxricer.modules.base import Context
        from linuxricer.modules.editors import wildstyle_obsidian_css
        rices = [Rice(), Rice()]
        for rice, name in zip(rices, ("Catppuccin Latte", "Nord")):
            rice.set_palette(by_name(name))
        for preset in shipped_rices():
            rices.append(Rice())
            rices[-1].load_dict(preset, trusted=True)
        for rice in rices:
            with self.subTest(rice.palette.name):
                css = wildstyle_obsidian_css(Context(rice, E.get(), M.get("obsidian")))
                letters = re.search(r"body \.markdown-rendered th, .*\{ color: (#\w+); \}", css)[1]
                self.assertGreaterEqual(color.contrast(letters, re.search(r"--gf-lime: (#\w+);", css)[1]), 4.5)

    def test_modules_plan_with_obsidian_rices(self):
        from linuxricer.core.state import obsidian_rices
        env = E.get()
        for preset in obsidian_rices()[::6]:
            rice = Rice()
            rice.load_dict(preset, trusted=True)
            for m in M.all_modules():
                with self.subTest(preset=preset["name"], m=m.id):
                    items = actions.preview([m.build(rice, env)])
                    self.assertFalse([i for i in items if i.kind == "error"], m.id)


class TestOfficialPorts(unittest.TestCase):
    def _files(self, palette, mid):
        from linuxricer.core.schemes import by_name
        rice = Rice()
        rice.set_palette(by_name(palette) if isinstance(palette, str) else palette)
        plan = M.get(mid).build(rice, E.get())
        return {str(a.path).replace(TMP_HOME, "~"): a.content for a in plan.actions if isinstance(a, actions.FileWrite)}

    def test_family_detection_is_exact(self):
        from linuxricer.core import ports
        from linuxricer.core.schemes import by_name
        self.assertEqual(ports.family(by_name("Catppuccin Mocha")), ("catppuccin", "mocha"))
        self.assertEqual(ports.family(by_name("Nord")), ("nord", "nord"))
        self.assertEqual(ports.family(by_name("Starfield Void")), ("starfield", "void"))
        edited = by_name("Catppuccin Mocha").copy()
        edited.bg = "#1f1f2f"
        self.assertIsNone(ports.family(edited), "an edited palette must fall back to generated configs")
        self.assertIsNone(ports.family(by_name("Kanagawa")))

    def test_catppuccin_uses_official_files(self):
        from linuxricer.core import ports
        f = self._files("Catppuccin Mocha", "tmux")
        self.assertIn("~/.config/tmux/linuxricer/catppuccin/catppuccin_tmux.conf", f)
        self.assertIn("@catppuccin_flavor 'mocha'", f["~/.config/tmux/linuxricer.conf"])
        v = self._files("Catppuccin Mocha", "vim")
        self.assertEqual(v["~/.vim/colors/catppuccin_mocha.vim"], (ports.PORTS / "catppuccin/vimrt/colors/catppuccin_mocha.vim").read_text())
        k = self._files("Catppuccin Mocha", "kitty")["~/.config/kitty/linuxricer.conf"]
        self.assertIn((ports.PORTS / "catppuccin/kitty/mocha.conf").read_text(), k)
        b = self._files("Catppuccin Mocha", "btop")
        def but_the_row(t):  # the chosen row is made to be seen, the rest is theirs
            return [ln for ln in t.splitlines() if "selected_bg" not in ln]
        self.assertIn(but_the_row((ports.PORTS / "catppuccin/btop/catppuccin_mocha.theme").read_text()),
                      [but_the_row(t) for t in b.values() if isinstance(t, str)])
        z = next(c for c in self._files("Catppuccin Mocha", "zsh").values() if callable(c))("")
        self.assertIn("ZSH_HIGHLIGHT_STYLES[comment]='fg=#585b70'", z)

    def test_nord_wears_agnoster_in_oh_my_zsh(self):
        from linuxricer.engine import daynight
        from linuxricer.modules import shells
        home = Path(tempfile.mkdtemp())
        (home / "themes").mkdir()
        got = {}
        with mock.patch.object(shells, "omz_dir", lambda: home):
            for d in shipped_rices():
                for flip in (False, True):
                    rice = Rice()
                    rice.load_dict(d, trusted=True)
                    if flip:
                        rice.set_palette(daynight.counterpart(rice.palette))
                    plan = M.get("ohmyzsh").build(rice, E.get())
                    got[rice.palette.name] = next(a.content for a in plan.actions if str(a.path).endswith("linuxricer.zsh-theme"))
        nord = {n for n, t in got.items() if "agnoster" in t}
        self.assertEqual(nord, {n for n in got if "Nord" in n.split()})
        self.assertGreaterEqual(len(nord), 4, "by day and by night")
        self.assertIn("AGNOSTER_DIR_BG='#81a1c1'", got["Nord"])
        for name in nord:
            pairs = dict(re.findall(r"^AGNOSTER_(\w+)='(#\w{6})'$", got[name], re.M))
            for k in [k[:-3] for k in pairs if k.endswith("_BG")]:
                self.assertGreater(color.contrast(pairs[k + "_FG"], pairs[k + "_BG"]), 3, (name, k))

    def test_official_can_be_turned_off(self):
        from linuxricer.core.schemes import by_name
        rice = Rice()
        rice.set_palette(by_name("Catppuccin Mocha"))
        rice.module_opts("vim")["official"] = False
        plan = M.get("vim").build(rice, E.get())
        self.assertTrue(any(str(a.path).endswith("colors/linuxricer.vim") for a in plan.actions
                            if isinstance(a, actions.FileWrite)))

    def test_starfield_ports(self):
        from linuxricer.core import ports
        st = self._files("Starfield Void", "starship")
        self.assertIn((ports.PORTS / "starfield/starship/starfield.toml").read_text(), st.values())
        sv = self._files("Starfield Void", "sourceview")
        xml = next(iter(sv.values()))
        self.assertRegex(xml, r'<style-scheme\b[^>]*\bid="linuxricer"')
        nv = self._files("Starfield Void", "neovim")
        self.assertIn("~/.config/nvim/colors/starfield.vim", nv)
        self.assertNotIn("s:starfield3_gui_bright = [", nv["~/.config/nvim/colors/starfield.vim"])

    @unittest.skipUnless(__import__("shutil").which("tmux"), "tmux not installed")
    def test_official_tmux_configs_load_cleanly(self):
        import subprocess
        for pal in ("Catppuccin Mocha", "Catppuccin Latte", "Nord", "Starfield Void", "Starfield Bone", "CyberNetrunner",
                    "Tokyo Night", "Rosé Pine", "Rosé Pine Dawn", "Dracula", "Gruvbox Dark"):
            res = executor.Executor().apply([files_only(M.get("tmux").build(self._rice(pal), E.get()))], "tmux " + pal)
            self.assertTrue(res.ok, res.warnings)
            sock = tempfile.mkdtemp(prefix="lr-tmux-")
            env = dict(os.environ, TMUX_TMPDIR=sock, HOME=TMP_HOME)
            env.pop("TMUX", None)
            run = lambda *a: subprocess.run(["tmux", "-f", "/dev/null", *a], env=env, capture_output=True, text=True)  # noqa: E731
            run("new-session", "-d")
            out = run("source-file", str(H / ".config/tmux/linuxricer.conf"))
            style = run("show-options", "-g", "status-style").stdout
            run("kill-server")
            self.assertEqual(out.stderr.strip(), "", pal)
            self.assertNotIn("default", style, pal)
            history.restore(next(t for t in history.list_transactions() if t.id == res.txn_id))

    @unittest.skipUnless(__import__("shutil").which("tmux"), "tmux not installed")
    def test_every_generated_tmux_layout_loads_cleanly(self):
        """tmux stops at the first failing command of a file, so one bad line breaks the whole bar."""
        import subprocess
        from linuxricer.core.state import BUILTIN_RICES
        for preset in BUILTIN_RICES:
            for layout in ("modules", "pills", "hud", "graffiti", "minimal", "classic"):
                rice = Rice()
                rice.load_dict(preset, trusted=True)
                rice.module_opts("tmux").update(official=False, layout=layout)
                plan = M.get("tmux").build(rice, E.get())
                conf = next(a.content for a in plan.actions if str(getattr(a, "path", "")).endswith("linuxricer.conf"))
                f = H / "tmux-check.conf"
                f.write_text(conf)
                sock = tempfile.mkdtemp(prefix="lr-tmux-")
                env = dict(os.environ, TMUX_TMPDIR=sock)
                env.pop("TMUX", None)
                run = lambda *a: subprocess.run(["tmux", "-f", "/dev/null", *a], env=env, capture_output=True, text=True)  # noqa: E731
                run("new-session", "-d")
                out = run("source-file", str(f))
                run("kill-server")
                with self.subTest(preset=preset["name"], layout=layout):
                    self.assertEqual(out.stderr.strip(), "")

    def _rice(self, name):
        from linuxricer.core.schemes import by_name
        r = Rice()
        r.set_palette(by_name(name))
        return r


class TestAdoptCurrentTheme(unittest.TestCase):
    def test_known_theme_names(self):
        from linuxricer.core import adopt
        self.assertEqual(adopt.known_palette("catppuccin-macchiato-blue-standard").name, "Catppuccin Macchiato")
        self.assertEqual(adopt.known_palette("CyberNetrunner").name, "CyberNetrunner")
        self.assertEqual(adopt.known_palette("Wildstyle-Graffiti-XFCE", dark_hint=False).name, "Wildstyle Chrome Wall")
        self.assertIsNone(adopt.known_palette("Greybird"))

    def test_dark_detection(self):
        from linuxricer.core import adopt
        self.assertTrue(adopt.theme_is_dark("Mint-Y-Dark-Aqua", {}))
        self.assertFalse(adopt.theme_is_dark("Foo-Light", {}))
        self.assertTrue(adopt.theme_is_dark("CyberNetrunner", {"window_bg_color": "#090b10"}))
        self.assertIsNone(adopt.theme_is_dark("Greybird", {}))

    def test_palette_from_theme_colours(self):
        from linuxricer.core import adopt
        p = adopt.palette_from_colors("Mine", {"window_bg_color": "#101418", "window_fg_color": "#d0d8e0",
                                               "accent_bg_color": "#ff4056", "card_bg_color": "#1a2028"})
        self.assertTrue(p.dark)
        self.assertEqual(p.bg, "#101418")
        self.assertGreaterEqual(color.contrast(p.fg, p.bg), 7.0)
        self.assertEqual(len(p.ansi), 16)


class TestAlacritty(unittest.TestCase):
    def test_our_import_goes_last_and_main_font_follows(self):
        from linuxricer.modules.terminals import _alacritty_import_last, _alacritty_main_font
        inc = '"~/.config/alacritty/linuxricer.toml"'
        user = ('[font]\nnormal = { family = "Iosevka", style = "Mono" }\nsize = 13\n\n[general]\n'
                'import = ["~/.config/alacritty/linuxricer.toml",\n  # "~/a.toml"\n  "~/b.toml"\n  # "~/c.toml"\n]\n')
        out = _alacritty_main_font(_alacritty_import_last(user, inc), "JetBrains Mono", 11)
        d = tomllib.loads(out)
        self.assertEqual(d["general"]["import"], ["~/b.toml", "~/.config/alacritty/linuxricer.toml"])
        self.assertEqual(d["font"], {"normal": {"family": "JetBrains Mono", "style": "Mono"}, "size": 11.0})
        self.assertEqual(_alacritty_import_last(out, inc), out, "must be idempotent")


class TestWallpapers(unittest.TestCase):
    def test_every_style_renders(self):
        from linuxricer.core import wallgen
        from linuxricer.core.schemes import by_name
        for style, _label in wallgen.STYLES:
            for pal in ("Catppuccin Mocha", "Catppuccin Latte"):
                with self.subTest(style=style, pal=pal):
                    out = wallgen.render(style, by_name(pal), 160, 90)
                    self.assertTrue(out.is_file() and out.stat().st_size > 100)

    def test_the_same_picture_is_painted_once_and_never_half(self):
        from linuxricer.core import wallgen
        from linuxricer.core.schemes import by_name
        out = wallgen.render("waves", by_name("Nord"), 120, 80, 3)
        os.utime(out, (1, 1))
        self.assertEqual(wallgen.render("waves", by_name("Nord"), 120, 80, 3), out)
        self.assertEqual(out.stat().st_mtime, 1)
        for other in (("waves", by_name("Nord"), 120, 80, 4), ("waves", by_name("Dracula"), 120, 80, 3), ("waves", by_name("Nord"), 121, 80, 3)):
            self.assertNotEqual(wallgen.render(*other), out)
        self.assertEqual(list(out.parent.glob(".*")), [], "nothing unfinished is left behind")

    def test_a_painted_wallpaper_is_told_from_a_picture(self):
        from linuxricer.core import paths, wallgen
        r = Rice()
        r.wallpaper_style, r.wallpaper = "waves", ""
        self.assertTrue(wallgen.painted(r))
        r.wallpaper = str(paths.WALLPAPER_DIR / "waves-1x1-0123456789.png")
        self.assertTrue(wallgen.painted(r))
        r.wallpaper = "/usr/share/backgrounds/a.png"
        self.assertFalse(wallgen.painted(r))
        for bad in (True, "7", None, 1.5):
            r.modules["wallpaper"] = {"seed": bad}
            self.assertEqual(wallgen.seed_of(r), 0)


class TestSettingsLayout(unittest.TestCase):
    """The window wears the rice, unless someone chose something else."""

    def _load(self, **saved):
        from linuxricer.core.settings import Settings
        paths.SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
        paths.SETTINGS_FILE.write_text(json.dumps(saved))
        s = Settings()
        paths.SETTINGS_FILE.unlink()
        return s.get("app_theme"), s.get("backup_keep"), s.get("design")

    def test_what_was_only_the_default_changes_and_choices_stay(self):
        self.assertEqual(self._load(app_theme="system", backup_keep=7), ("rice", 7, 2))
        self.assertEqual(self._load(app_theme="wildstyle", backup_keep=7), ("wildstyle", 7, 2))
        self.assertEqual(self._load(app_theme="system", design=2), ("system", 40, 2), "a choice")


class TestPinning(unittest.TestCase):
    def test_pinned_changes_survive_pruning_and_original_can_move(self):
        f = H / ".config/pin-test.conf"
        res = [executor.Executor().apply([actions.Plan("p").add(actions.FileWrite(f, f"v{i}\n"))], f"pin {i}")
               for i in range(3)]
        first = next(t for t in history.list_transactions() if t.id == res[0].txn_id)
        history.set_pinned(first, True)
        history.prune(0)
        ids = {t.id for t in history.list_transactions()}
        self.assertIn(res[0].txn_id, ids)
        self.assertNotIn(res[2].txn_id, ids)
        from linuxricer.engine import snapshot
        a = snapshot.take(E.get(), Rice(), None, title="A", force=True)
        b = snapshot.take(E.get(), Rice(), None, title="B", force=True)
        self.assertIsNotNone(snapshot.original())
        history.set_original(b)
        self.assertEqual(snapshot.original().id, b.id)
        self.assertTrue(next(t for t in history.list_transactions() if t.id == b.id).pinned)
        self.assertNotEqual(a.id, b.id)


class TestGeneratedThemes(unittest.TestCase):
    def test_cursor_files_are_valid_xcursor(self):
        import struct
        from linuxricer.core.schemes import by_name
        from linuxricer.modules.system import cursor_files
        files = cursor_files(by_name("Nord").roles(), sizes=(24,))
        for name in ("left_ptr", "default", "pointer", "hand2", "text", "watch", "col-resize", "not-allowed"):
            b = files[name]
            magic, hsize, _ver, ntoc = struct.unpack("<4sIII", b[:16])
            self.assertEqual((magic, hsize), (b"Xcur", 16), name)
            _t, nominal, pos = struct.unpack("<III", b[16:28])
            w, h = struct.unpack("<II", b[pos + 16:pos + 24])
            self.assertEqual((nominal, w, h), (24, 24, 24))
            self.assertEqual(len(b) >= pos + 36 + w * h * 4, True)

    def test_recolor_keeps_greys_and_moves_hues(self):
        from linuxricer.modules.system import recolor_svg
        out = recolor_svg('<path fill="#5294e2"/><path fill="#ffffff"/><path fill="#333333"/>', "#e8722a")
        self.assertIn("#ffffff", out)
        self.assertIn("#333333", out)
        self.assertNotIn("#5294e2", out)
        hue = color.to_hls(out.split('"')[1])[0]
        self.assertAlmostEqual(hue, color.to_hls("#e8722a")[0], places=2)


class TestRicePacks(unittest.TestCase):
    def test_roundtrip_and_hostile_members_are_ignored(self):
        from linuxricer.core import pack, wallgen
        from linuxricer.core.schemes import by_name
        rice = Rice()
        rice.set_palette(by_name("Nord"))
        rice.name = "Pack Test"
        rice.wallpaper = str(wallgen.render("gradient", rice.palette, 64, 36))
        out = H / "test.lrpack"
        pack.export_pack(rice, out)
        with zipfile.ZipFile(out, "a") as z:
            z.writestr("../../evil.sh", "echo pwned")
            z.writestr("wallpaper2.png", b"not an image")
        data, fonts = pack.import_pack(out)
        self.assertEqual(data["name"], "Pack Test")
        self.assertEqual(data["palette"]["name"], "Nord")
        self.assertTrue(data["wallpaper"].startswith(str(paths.WALLPAPER_DIR)))
        self.assertTrue(Path(data["wallpaper"]).is_file())
        self.assertIn(rice.fonts["mono"], fonts)
        self.assertFalse((H.parent / "evil.sh").exists())


class TestSway(unittest.TestCase):
    def setUp(self):
        from linuxricer.modules import x11
        self.x11 = x11
        (H / ".config/sway").mkdir(parents=True, exist_ok=True)

    def _apply(self, fx):
        from unittest import mock
        from linuxricer.core.schemes import by_name
        rice = Rice()
        rice.set_palette(by_name("Dracula"))
        with mock.patch.object(self.x11, "swayfx", return_value=fx), \
             mock.patch.object(self.x11, "_default_config", return_value="bindsym $mod+Return exec foot\ngaps inner 0\n"):
            plan = M.get("i3sway").build(rice, E.get())
            executor.Executor().apply([files_only(plan)], "sway")
        return plan, (H / ".config/sway/config").read_text(), (H / ".config/sway/linuxricer.conf").read_text()

    def test_missing_config_starts_from_default_and_include_is_last(self):
        cfg = H / ".config/sway/config"
        if cfg.exists():
            cfg.unlink()
        _plan, main, conf = self._apply(False)
        self.assertIn("bindsym $mod+Return", main)
        self.assertTrue(main.rstrip().endswith("# <<< linuxricer:theme <<<"))
        self.assertIn("gaps inner ", conf)
        self.assertNotIn("corner_radius", conf)

    def test_swayfx_gets_rounded_corners(self):
        plan, _main, conf = self._apply(True)
        self.assertIn("corner_radius ", conf)
        self.assertIn('layer_effects "waybar"', conf)
        self.assertFalse(any("SwayFX" in n for n in plan.notes))


class TestTmuxPlugins(unittest.TestCase):
    def test_plugins_install_runs_pinned_fetcher(self):
        from linuxricer.core import fetch
        rice = Rice()
        rice.module_opts("tmux").update(plugins=True)
        plan = M.get("tmux").build(rice, E.get())
        cmd = next(a for a in plan.actions if isinstance(a, actions.Command) and "tmux-plugins" in a.argv)
        self.assertEqual(cmd.argv[1], fetch.__file__)
        self.assertFalse(cmd.optional, "a failed plugin install must be reported")
        for _repo, commit, _ref, sha in fetch.PLUGINS.values():
            self.assertRegex(commit, r"^[0-9a-f]{40}$")
            self.assertRegex(sha, r"^[0-9a-f]{64}$")


@unittest.skipUnless(shutil.which("tmux"), "tmux not installed")
class TestTmuxLooksTheSameWhateverRanBefore(unittest.TestCase):
    """tmux keeps every option it already has. A theme plugin loaded earlier in tmux.conf, or the previous rice in a
    running server, must not show through: the old catppuccin plugin's status-bg kept bars purple under any rice."""

    # what the old catppuccin plugin leaves behind (it only sets options, so this stands in for it)
    PLUGIN = ("set -g status-bg '#24273a'\nset -g status-fg '#cad3f5'\n"
              "setw -g window-status-style 'fg=#cad3f5,bg=#24273a,none'\n"
              "setw -g window-status-activity-style 'fg=#cad3f5,bg=#24273a,none'\n")
    # hidden (the second row's content), or a preference that a theme may leave alone
    IGNORED = ("@", "status-format[1]", "status-interval", "status-left-length", "status-right-length", "terminal-",
               "status-left ", "status-right ")

    def _conf(self, palette, **opts):
        from linuxricer.core.schemes import by_name
        rice = Rice()
        rice.set_palette(by_name(palette))
        rice.module_opts("tmux").update(opts)
        plan = M.get("tmux").build(rice, E.get())
        for a in plan.actions:  # the ports' own files; the main config is returned instead
            if isinstance(a, actions.FileWrite) and not callable(a.content) and a.path.name != "linuxricer.conf":
                fsutil.atomic_write(a.path, a.content)
        return next(a.content for a in plan.actions if getattr(a, "path", Path()).name == "linuxricer.conf")

    def _look(self, *confs):
        d = Path(tempfile.mkdtemp(prefix="lr-tmux-"))
        env = dict(os.environ, TMUX_TMPDIR=str(d))
        env.pop("TMUX", None)

        def run(*a):
            return subprocess.run(["tmux", "-f", "/dev/null", *a], env=env, capture_output=True, text=True, timeout=20)
        run("new-session", "-d", "-s", "w", "-n", "shell", "-x", "150", "-y", "10")  # -n: no automatic renames
        try:
            for i, conf in enumerate(confs):
                (d / f"{i}.conf").write_text(conf)
                self.assertEqual(run("source-file", str(d / f"{i}.conf")).stderr, "")
            out = run("show", "-g").stdout + run("show", "-gw").stdout
            bar = [re.sub(r"\b\d\d?:\d\d\b", "00:00", run("display", "-p", "#{T:" + o + "}").stdout) for o in ("status-left", "status-right")]  # a minute may pass in between
        finally:
            run("kill-server")
        return [ln for ln in out.splitlines() if not ln.startswith(self.IGNORED)], bar

    def test_earlier_themes_do_not_show_through(self):
        before = [self.PLUGIN, self._conf("CyberNetrunner"), self._conf("Dracula", layout="hud"),
                  self._conf("Catppuccin Mocha")]
        themes = [("Dracula", {"layout": x}) for x in ("modules", "pills", "hud", "graffiti", "minimal", "classic")]
        themes += [(p, {}) for p in ("Catppuccin Latte", "Nord", "Tokyo Night", "Rosé Pine Dawn", "Starfield Void")]
        for palette, opts in themes:
            with self.subTest(palette=palette, **opts):
                conf = self._conf(palette, **opts)
                self.assertEqual(self._look(*before, conf), self._look(conf))

    def test_your_own_catppuccin_colours_survive_a_reload(self):
        conf = self._conf("Catppuccin Mocha")
        mine = "set -g @catppuccin_directory_color '#123456'\n"
        self.assertIn("#123456", self._look(mine, conf, mine, conf)[1][1])


class TestChromium(unittest.TestCase):
    BRAVE = "com.brave.Browser"

    def _plan(self, flatpaks, **opts):
        rice = Rice()
        rice.module_opts("chromium").update(opts)
        with mock.patch.object(runner, "which", lambda _n: None):
            return M.get("chromium").build(rice, E.Environment(has_flatpak=True, flatpaks=set(flatpaks)))

    def _flags(self, plan):
        return [a for a in plan.actions if isinstance(a, actions.FileWrite) and a.path.name.endswith("-flags.conf")]

    def test_flathub_brave_loads_the_theme_by_itself(self):
        plan = self._plan([self.BRAVE])
        flags, = self._flags(plan)
        self.assertEqual(flags.path, H / f".var/app/{self.BRAVE}/config/brave-flags.conf")
        old = "--ozone-platform=wayland\n#--disable-gpu\n"
        new = flags.content(old)
        theme = next(a.path.parent for a in plan.actions if getattr(a, "path", Path()).name == "manifest.json")
        self.assertTrue(new.startswith(old))
        self.assertIn(f"\n--load-extension={theme}\n", new)
        self.assertEqual(flags.content(new), new, "applying again changes nothing")
        self.assertFalse(any("chrome://extensions" in n for n in plan.notes))

    def test_your_own_extensions_stay_loaded(self):
        """Chromium only uses the last --load-extension."""
        flags, = self._flags(self._plan([self.BRAVE]))
        new = flags.content("--load-extension=/x/one,/x/two\n")
        last = [ln for ln in new.splitlines() if ln.startswith("--load-extension=")][-1]
        self.assertTrue(last.startswith("--load-extension=/x/one,/x/two,/"), last)
        self.assertEqual(flags.content(new), new)

    def test_other_browsers_get_the_manual_steps(self):
        plan = self._plan(["com.google.Chrome"])  # Chrome's own builds ignore --load-extension
        self.assertEqual(self._flags(plan), [])
        self.assertTrue(any("Load unpacked" in n for n in plan.notes))
        plan = self._plan([self.BRAVE], autoload=False)
        self.assertEqual(self._flags(plan), [])
        self.assertTrue(any("Load unpacked" in n for n in plan.notes))


class TestNoteApps(unittest.TestCase):
    def test_mdpad_theme_follows_mdpads_contract(self):
        import re
        from linuxricer.core.schemes import by_name
        rice = Rice()
        rice.set_palette(by_name("Dracula"))
        plan = M.get("mdpad").build(rice, E.get())
        css = next(a.resolve().decode() for a in plan.actions
                   if isinstance(a, actions.FileWrite) and str(a.path).endswith("/linuxricer.css"))
        self.assertEqual(set(re.findall(r':root\[data-theme="([^"]+)"\]', css)), {"linuxricer"})
        for var in ("background-primary", "text-normal", "text-accent", "code-keyword", "selection-background"):
            self.assertIn(f"--{var}:", css)
        self.assertNotIn("@import", css)

    def test_joplin_keeps_rules_and_swaps_colours(self):
        from linuxricer.core.schemes import by_name
        rice = Rice()
        rice.set_palette(by_name("Nord"))
        plan = M.get("joplin").build(rice, E.get())
        css = next(a.resolve().decode() for a in plan.actions
                   if isinstance(a, actions.FileWrite) and str(a.path).endswith("userchrome.css"))
        self.assertIn("--sf-text: #eceff4", css)
        self.assertNotIn("#E8722A", css)
        tpl = (paths.TEMPLATES / "joplin-starfield/userchrome.css").read_text()
        self.assertEqual(css.count("{"), tpl.count("{"))


class TestSourceView(unittest.TestCase):
    def test_gtksourceview4_scheme_has_no_v5_only_nodes(self):
        plan = M.get("sourceview").build(Rice(), E.get())
        files = {str(a.path): a.content for a in plan.actions if isinstance(a, actions.FileWrite)}
        v4 = next(c for p, c in files.items() if "gtksourceview-4/" in p)
        v5 = next(c for p, c in files.items() if "gtksourceview-5/" in p)
        self.assertNotIn("<metadata", v4)
        self.assertNotIn(' kind="', v4)
        self.assertIn("<metadata", v5)

    def test_scheme_is_valid_xml_for_names_with_ampersand(self):
        import xml.etree.ElementTree as ET
        from linuxricer.core.schemes import by_name
        rice = Rice()
        p = by_name("Nord")
        p.name = "Abyssal & Sea Glass"
        rice.set_palette(p)
        plan = M.get("sourceview").build(rice, E.get())
        for a in plan.actions:
            if isinstance(a, actions.FileWrite) and str(a.path).endswith(".xml"):
                ET.fromstring(a.content.encode())


class TestPaletteNameInjection(unittest.TestCase):
    """A palette name from an imported rice ends up in comments of shell-, tmux-, Vim-
    and Lua-read files. It must never be able to start a new line there."""

    EVIL = "Evil\nrun-shell 'touch /tmp/pwned' */ @import url(https://x.test/a.css);"

    def _rice(self):
        from linuxricer.core.schemes import by_name
        evil = Rice().to_dict()
        evil["palette"] = by_name("Graphite").to_dict()  # no official port, so the generators run
        evil["palette"]["name"] = self.EVIL
        f = H / "evil-name.json"
        f.write_text(json.dumps(evil))
        rice = Rice()
        rice.load_dict(read_import(f))
        return rice

    def test_import_strips_line_breaks_and_markup(self):
        name = self._rice().palette.name
        for bad in ("\n", "\r", "*/", "/", ";", "@", "<", ">", '"'):
            self.assertNotIn(bad, name)
        self.assertTrue(name.startswith("Evil"))

    def test_every_constructor_cleans_the_name(self):
        self.assertEqual(Palette(name="a\nb").name, "a b")
        p = Palette()
        p.name = "x\x1b]52;c;evil\x07"
        self.assertNotIn("\x1b", p.name)
        self.assertEqual(Palette(name="\n\n").name, "Custom")

    def test_generated_files_get_no_extra_lines(self):
        rice = self._rice()
        env = E.get()
        for mid in ("tmux", "vim", "neovim", "firefox", "micro", "eza", "yazi", "ulauncher", "ghostty"):
            with self.subTest(m=mid):
                for a in M.get(mid).build(rice, env).actions:
                    if not isinstance(a, actions.FileWrite):
                        continue
                    text = a.resolve()
                    if text is None:
                        continue
                    for line in text.decode("utf-8", "replace").splitlines():
                        self.assertFalse(line.lstrip().startswith("run-shell"), line)
                        self.assertNotIn("@import url(https", line)


# ----------------------------------------------------------- batched apply
def _no_process(argv, *a, **k):
    raise AssertionError(f"no process may run in this test: {argv}")


class TestBatchedFiles(unittest.TestCase):
    """Files are staged, saved to disk together, then replaced."""

    def setUp(self):
        paths.CONFIG.mkdir(parents=True, exist_ok=True)
        self.d = Path(tempfile.mkdtemp(prefix="batch-", dir=H / ".config"))

    def _txn(self, res):
        return next(t for t in history.list_transactions() if t.id == res.txn_id)

    def test_same_file_edited_twice_in_one_apply(self):
        # .zshrc gets four managed blocks in one real apply: each edit must see the one before
        f = self.d / "rc"
        f.write_text("mine\n")
        plan = actions.Plan("p").add(actions.FileWrite(f, lambda old: (old or "") + "one\n"),
                                     actions.FileWrite(f, lambda old: (old or "") + "two\n"))
        items = actions.preview([plan])
        self.assertEqual(items[1].before, items[0].after)
        res = executor.Executor().apply([plan], "twice")
        self.assertEqual(f.read_text(), "mine\none\ntwo\n")
        txn = self._txn(res)
        self.assertEqual(len(txn.files), 1)
        self.assertEqual(history.restore(txn), [])
        self.assertEqual(f.read_text(), "mine\n")

    def test_restores_an_older_backup_that_lists_a_file_twice(self):
        # backups made before batching have one entry per edit of the same file
        f = self.d / "rc"
        f.write_text("v2\n")
        tdir = paths.BACKUP_DIR / "20000101-000000-old-format"
        (tdir / "files").mkdir(parents=True)
        (tdir / "files/000-rc").write_text("orig\n")
        (tdir / "files/001-rc").write_text("v1\n")
        sha = lambda s: actions.sha(s.encode())  # noqa: E731
        (tdir / "manifest.json").write_text(json.dumps({
            "id": tdir.name, "title": "old", "created": 1.0, "settings": [], "reload": [], "system": [],
            "files": [{"path": str(f), "existed": True, "backup": "000-rc", "new_sha": sha("v1\n")},
                      {"path": str(f), "existed": True, "backup": "001-rc", "new_sha": sha("v2\n")}]}))
        txn = next(t for t in history.list_transactions() if t.id == tdir.name)
        self.assertEqual(history.restore(txn), [])
        self.assertEqual(f.read_text(), "orig\n")

    def test_a_file_that_cannot_be_saved_is_left_alone(self):
        good, bad = self.d / "good.conf", self.d / "bad.conf"
        good.write_text("old\n")
        bad.write_text("old\n")
        real = fsutil.fsync_all

        def failing(items, *a, **k):
            errors = real(items, *a, **k)
            errors.update({str(p): OSError(5, "I/O error") for p in items if ".bad.conf." in str(p)})
            return errors
        plan = actions.Plan("p").add(actions.FileWrite(good, "new\n"), actions.FileWrite(bad, "new\n"))
        with mock.patch.object(fsutil, "fsync_all", failing):
            res = executor.Executor().apply([plan], "eio")
        self.assertEqual(good.read_text(), "new\n")
        self.assertEqual(bad.read_text(), "old\n")
        self.assertTrue(any("bad.conf" in w for w in res.warnings), res.warnings)
        self.assertEqual([e["path"] for e in self._txn(res).files], [str(good)])
        self.assertEqual(list(self.d.glob("*.lrtmp")), [], "no temp files may be left behind")

    def test_backup_and_manifest_reach_the_disk_before_files_change(self):
        f = self.d / "x.conf"
        f.write_text("old\n")
        events = []
        real_sync, real_commit = fsutil.fsync_all, fsutil.commit_staged

        def sync(items, *a, **k):
            events.append(("sync", [Path(str(p)).name for p in items]))
            return real_sync(items, *a, **k)

        def commit(tmp, target):
            events.append(("commit", [p.parent.name for p in paths.BACKUP_DIR.glob("*/manifest.json")]))
            return real_commit(tmp, target)
        with mock.patch.object(fsutil, "fsync_all", sync), mock.patch.object(fsutil, "commit_staged", commit):
            res = executor.Executor().apply([actions.Plan("p").add(actions.FileWrite(f, "new\n"))], "order")
        self.assertEqual(events[0][0], "sync")
        self.assertTrue(any(n.endswith("-x.conf") for n in events[0][1]), "the backup copy is synced too")
        self.assertEqual(events[1][0], "commit")
        self.assertIn(res.txn_id, events[1][1], "the manifest is on disk before the first file is replaced")
        self.assertEqual((paths.BACKUP_DIR / res.txn_id / "files" / self._txn(res).files[0]["backup"]).read_text(),
                         "old\n")

    def test_commands_that_depend_on_files_run_only_when_they_changed(self):
        f = self.d / "theme"
        ran = []

        def fake(argv, *a, **k):
            ran.append(argv[0])
            return runner.Result(True, 0, "", "")

        def plan():
            return actions.Plan("p").add(actions.FileWrite(f, "v1\n"),
                                         actions.Command(["rebuild"], only_if_changed=(f,)),
                                         actions.Command(["reload"], optional=True))
        with mock.patch.object(actions, "settings_isolated", lambda: None), \
                mock.patch.object(runner, "run", fake):
            first = executor.Executor().apply([plan()], "first")
            second = executor.Executor().apply([plan()], "second")
        self.assertEqual(ran, ["rebuild", "reload", "reload"])
        self.assertEqual((first.changed, first.ran), (1, 2))
        self.assertEqual((second.changed, second.ran, second.txn_id), (0, 1, None))


TEST_SCHEMA = """<schemalist>
  <schema id="io.github.hexrelic.LinuxRicer.Test" path="/io/github/hexrelic/linuxricer/test/">
    <key name="theme" type="s"><default>'Adwaita'</default></key>
    <key name="size" type="i"><range min="8" max="64"/><default>24</default></key>
    <key name="mode" type="s"><choices><choice value="light"/><choice value="dark"/></choices>
      <default>'light'</default></key>
  </schema>
  <schema id="io.github.hexrelic.LinuxRicer.TestReloc">
    <key name="name" type="s"><default>''</default></key>
  </schema>
</schemalist>
"""
S, R = "io.github.hexrelic.LinuxRicer.Test", "io.github.hexrelic.LinuxRicer.TestReloc"


@unittest.skipUnless(dsettings.Gio is not None and runner.which("glib-compile-schemas"),
                     "needs PyGObject and glib-compile-schemas")
class TestBatchedSettings(unittest.TestCase):
    """In-process GSettings, on the memory backend only: no process may start."""

    @classmethod
    def setUpClass(cls):
        cls.sdir = tempfile.mkdtemp(prefix="lr-schemas-")
        Path(cls.sdir, "linuxricer-test.gschema.xml").write_text(TEST_SCHEMA)
        subprocess.run(["glib-compile-schemas", cls.sdir], check=True)

    def setUp(self):
        self.assertEqual(dsettings.Gio.SettingsBackend.get_default().__gtype__.name, "GMemorySettingsBackend")
        for p in (mock.patch.object(dsettings, "in_process", lambda: True),
                  mock.patch.object(runner, "run", _no_process)):
            p.start()
            self.addCleanup(p.stop)
        dsettings.gsettings_write([(S, k, None, self.sdir, None) for k in ("theme", "size", "mode")])

    def get(self, key):
        return dsettings.gsettings_get(S, key, self.sdir)

    def test_writes_together_and_skips_values_already_set(self):
        ops = [(S, "theme", None, self.sdir, "'Nordic'"), (S, "size", None, self.sdir, "32"),
               (S, "mode", None, self.sdir, "'light'")]
        res = dsettings.gsettings_write(ops)
        self.assertEqual([(r.old, r.changed, r.error) for r in res],
                         [("'Adwaita'", True, None), ("24", True, None), ("'light'", False, None)])
        self.assertEqual((self.get("theme"), self.get("size")), ("'Nordic'", "32"))
        self.assertFalse(any(r.changed for r in dsettings.gsettings_write(ops)))

    def test_checks_values_like_the_gsettings_tool(self):
        res = dsettings.gsettings_write([(S, "theme", None, self.sdir, "Plain Name"),  # unquoted string is ok
                                         (S, "size", None, self.sdir, "999"),
                                         (S, "mode", None, self.sdir, "'sepia'"),
                                         (S, "size", None, self.sdir, "'text'")])
        self.assertTrue(res[0].changed and res[0].error is None)
        self.assertEqual(self.get("theme"), "'Plain Name'")
        for r in res[1:]:
            self.assertFalse(r.changed)
            self.assertTrue(r.error)
        self.assertEqual((self.get("size"), self.get("mode")), ("24", "'light'"))

    def test_bad_paths_are_errors_not_crashes(self):
        # GSettings aborts the whole process on these; they must be refused before
        res = dsettings.gsettings_write([(R, "name", None, self.sdir, "'x'"),
                                         (R, "name", "no/slashes", self.sdir, "'x'"),
                                         (R, "name", "/a//b/", self.sdir, "'x'"),
                                         (S, "theme", "/somewhere/else/", self.sdir, "'x'"),
                                         (R, "name", "/io/github/hexrelic/reloc/", self.sdir, "'ok'")])
        self.assertTrue(all(r.error for r in res[:4]), res)
        self.assertTrue(res[4].changed and res[4].error is None)
        self.assertEqual(dsettings.gsettings_get(R, "name", self.sdir, "/io/github/hexrelic/reloc/"), "'ok'")

    def test_reset_and_repeated_keys_undo_in_reverse(self):
        res = dsettings.gsettings_write([(S, "theme", None, self.sdir, "'A'"), (S, "theme", None, self.sdir, "'B'")])
        self.assertEqual([r.old for r in res], ["'Adwaita'", "'A'"])
        back = dsettings.gsettings_write([(S, "theme", None, self.sdir, res[1].old),
                                          (S, "theme", None, self.sdir, None)])
        self.assertTrue(all(r.changed for r in back))
        self.assertEqual(self.get("theme"), "'Adwaita'")
        self.assertFalse(dsettings.gsettings_write([(S, "theme", None, self.sdir, None)])[0].changed)

    def test_executor_records_only_real_changes_and_undoes_them(self):
        plan = actions.Plan("s").add(actions.GSet(S, "theme", "'Nordic'", schemadir=self.sdir),
                                     actions.GSet(S, "size", "24", schemadir=self.sdir))
        with mock.patch.object(actions, "settings_isolated", lambda: None):
            res = executor.Executor().apply([plan], "settings")
            self.assertEqual(res.changed, 1)
            txn = next(t for t in history.list_transactions() if t.id == res.txn_id)
            self.assertEqual([(s["key"], s["old"]) for s in txn.settings], [("theme", "'Adwaita'")])
            again = executor.Executor().apply([plan], "settings again")
            self.assertEqual((again.changed, again.txn_id), (0, None))
            self.assertEqual(history.restore(txn), [])
        self.assertEqual(dsettings.gsettings_state([(S, "theme", None, self.sdir)]), [("'Adwaita'", True)],
                         "unset again, not pinned to today's default")


class FakeDconf:
    def __init__(self, db):
        self.db, self.calls = dict(db), []

    def run(self, argv, timeout=30, env=None, input_text=None, quiet=False):
        self.calls.append(argv[1])
        if argv[:2] == ["dconf", "read"]:
            return runner.Result(True, 0, self.db.get(argv[2], "") + "\n", "")
        if argv[:2] == ["dconf", "write"]:
            if argv[3] == "BAD":
                return runner.Result(False, 1, "", "invalid value")
            self.db[argv[2]] = argv[3]
        elif argv[:2] == ["dconf", "reset"]:
            self.db.pop(argv[2], None)
        elif argv[:3] == ["dconf", "load", "/"]:
            new, group = {}, ""
            for line in input_text.splitlines():
                if line.startswith("["):
                    group = line[1:-1]
                elif "=" in line:
                    k, v = line.split("=", 1)
                    if v == "BAD":
                        return runner.Result(False, 1, "", "invalid value")  # all or nothing, like dconf
                    new[f"/{group}/{k}"] = v
            self.db.update(new)
        return runner.Result(True, 0, "", "")


class TestBatchedDconf(unittest.TestCase):
    def test_one_load_for_many_keys(self):
        fake = FakeDconf({"/a/b/old": "1", "/a/gone": "'x'"})
        ops = [("/a/b/c", "'x'"), ("/a/b/:profile/d", "uint32 5"), ("/a/b/c", "'x'"), ("/a/b/old", "1"),
               ("/a/gone", None), ("/a/b/multi", "'line\nbreak'")]
        with mock.patch.object(runner, "run", fake.run):
            res = dsettings.dconf_write(ops)
        self.assertEqual([r.changed for r in res], [True, True, False, False, True, True])
        self.assertEqual(fake.calls.count("load"), 1)
        self.assertEqual(fake.calls.count("write"), 1, "a value with a line break can't go in the key file")
        self.assertEqual(fake.calls.count("reset"), 1)
        self.assertEqual(fake.db, {"/a/b/old": "1", "/a/b/c": "'x'", "/a/b/:profile/d": "uint32 5",
                                   "/a/b/multi": "'line\nbreak'"})

    def test_a_bad_value_does_not_stop_the_others(self):
        fake = FakeDconf({})
        with mock.patch.object(runner, "run", fake.run):
            res = dsettings.dconf_write([("/a/x", "1"), ("/a/y", "BAD"), ("/a/z", "3")])
        self.assertEqual([bool(r.error) for r in res], [False, True, False])
        self.assertEqual(fake.db, {"/a/x": "1", "/a/z": "3"})


class TestCommandsSkippedWhenNothingChanged(unittest.TestCase):
    def test_flatpak_grant_read_from_the_override_file(self):
        from linuxricer.core import flatpak
        d = paths.DATA / "flatpak/overrides"
        d.mkdir(parents=True, exist_ok=True)
        theme = f"{paths.HOME}/.local/share/linuxricer/exports/chromium-theme"
        (d / "com.example.Browser").write_text(f"[Context]\nfilesystems={theme}:ro;~/Downloads;\n\n"
                                               "[Environment]\nGTK_THEME=\n")
        (d / "com.example.Tilde").write_text("[Context]\nfilesystems=~/.local/share/linuxricer/exports/"
                                             "chromium-theme:ro\n")
        for app in ("com.example.Browser", "com.example.Tilde"):
            self.assertTrue(actions.is_met(flatpak.grant_read(app, Path(theme))), app)
        grant = flatpak.grant_read("com.example.Hardened", Path(theme))
        old = "[Context]\nsockets=!cups;!x11\nfilesystems=~/Downloads;!host-etc\n\n[Environment]\nGTK_THEME=\n"
        new = grant.content(old)
        self.assertEqual(new, old.replace("!host-etc", f"!host-etc;{theme}:ro;"), "only that one line changes")
        self.assertIsNone(grant.content(new))
        self.assertEqual(grant.content(None), f"[Context]\nfilesystems={theme}:ro;\n")

    def test_every_flatpak_app_sees_the_rice(self):
        from linuxricer.core import flatpak
        everywhere = Path(tempfile.mkdtemp())
        (everywhere / "overrides").mkdir()
        (everywhere / "overrides/global").write_text("[Environment]\nGTK_THEME=Dracula\n")
        (everywhere / "runtime/org.kde.Platform").mkdir(parents=True)
        mine = flatpak.overrides("global")
        mine.parent.mkdir(parents=True, exist_ok=True)
        # Open Bar adds its two folders again at every start
        mine.write_text("[Context]\nfilesystems=" + "xdg-config/gtk-3.0:ro;xdg-config/gtk-4.0:ro;;" * 40 + "!xdg-data/themes;\n\n[Environment]\nGTK_THEME=Dracula\nA=1\n")
        rice, env = Rice(), E.Environment(has_flatpak=True, flatpaks={"a.b.C"}, desktops=["gnome"], desktop="gnome")
        m = M.get("flatpak_apps")

        def apply(**opts):
            rice.modules["flatpak_apps"] = opts
            plan = m.build(rice, env, None, frozenset({"gtk_theme"}))
            for a in plan.actions:
                new = a.resolve()
                if new is not None:
                    a.path.parent.mkdir(parents=True, exist_ok=True)
                    a.path.write_bytes(new)
                self.assertTrue(actions.is_met(a))
            return plan, {k: fsutil.ini_get(mine.read_text(), s, k) for s, k in (("Context", "filesystems"), ("Context", "unset-environment"),
                                                                                 ("Environment", "GTK_THEME"), ("Environment", "QT_QPA_PLATFORMTHEME"), ("Environment", "A"))}
        try:
            with mock.patch.dict(os.environ, {"FLATPAK_SYSTEM_DIR": str(everywhere)}):
                plan, got = apply()
                self.assertEqual(got, {
                    "filesystems": "xdg-config/gtk-3.0:ro;xdg-config/gtk-4.0:ro;!xdg-data/themes;~/.themes:ro;xdg-config/kdeglobals:ro;",
                    "unset-environment": "GTK_THEME;", "GTK_THEME": "", "QT_QPA_PLATFORMTHEME": "kde", "A": "1"},
                    "each folder once, what you refused stays refused, and a theme that was forced on all apps is gone")
                self.assertIn("Dracula", plan.notes[0])
                colours = (paths.CONFIG / "kdeglobals").read_text()
                self.assertEqual(fsutil.ini_get(colours, "Colors:Window", "ForegroundNormal"), ",".join(map(str, color.to_rgb(rice.palette.fg))))
                self.assertFalse(apply()[0].notes, "said once")
                mine.write_text(mine.read_text().replace("filesystems=", "filesystems=xdg-config/gtk-4.0:ro;;"))
                self.assertTrue(all(actions.is_met(a) for a in m.build(rice, env, None, frozenset()).actions), "what others add to the file is not our business")
                got = apply(force=True)[1]
                self.assertEqual((got["GTK_THEME"], got["unset-environment"]), ("LinuxRicer", ""))
                self.assertEqual(apply()[1]["GTK_THEME"], "")
                self.assertNotIn("gtk-3.0", " ".join(flatpak.THEME_FS), "your bookmarks are in that folder")
        finally:
            mine.unlink()
            (paths.CONFIG / "kdeglobals").unlink(missing_ok=True)

    def test_bat_cache_rebuilt_only_when_needed(self):
        theme = paths.CONFIG / "bat/themes/LinuxRicer.tmTheme"
        cache = paths.CACHE / "bat/themes.bin"
        for p in (theme, cache):
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("x")

        def cond():
            plan = M.get("bat").build(Rice(), E.get())
            return next(a for a in plan.actions if isinstance(a, actions.Command)).only_if_changed
        os.utime(theme, (1000, 1000))
        os.utime(cache, (2000, 2000))
        self.assertEqual([Path(p) for p in cond()], [theme], "cache newer than theme: only if the theme changes")
        os.utime(cache, (500, 500))
        self.assertEqual(cond(), (), "stale cache: always rebuild")
        cache.unlink()
        self.assertEqual(cond(), (), "no cache: always rebuild")


class TestBundledThemes(unittest.TestCase):
    """The bundled themes ship compressed and are unpacked into ~/.local/share by the app."""

    def setUp(self):
        from linuxricer.core import bundled
        self.b = bundled
        self.src = Path(tempfile.mkdtemp(prefix="lr-bundled-"))
        self.other = Path(tempfile.mkdtemp(prefix="lr-xdg-"))  # stands in for /usr/share
        self.cached = []
        for p in (mock.patch.object(bundled, "BUNDLED", self.src),
                  mock.patch.object(bundled, "_icon_cache", lambda d: self.cached.append(d.name)),
                  mock.patch.dict(os.environ, {"XDG_DATA_DIRS": str(self.other)})):
            p.start()
            self.addCleanup(p.stop)
        bundled.STATE.unlink(missing_ok=True)
        self.addCleanup(lambda: bundled.STATE.unlink(missing_ok=True))
        self.names = {"LrTestIcons": "icons", "LrTestGtk": "themes"}
        for name, kind in self.names.items():
            self.pack(kind, name)
            self.addCleanup(shutil.rmtree, paths.DATA / kind / name, True)

    def pack(self, kind, name, extra=None, top=None):
        top = top or name
        (self.src / kind).mkdir(parents=True, exist_ok=True)
        with tarfile.open(self.src / kind / f"{name}.tar.xz", "w:xz") as tf:
            def add(rel, data=None, link=None):
                ti = tarfile.TarInfo(f"{top}/{rel}")
                if link:
                    ti.type, ti.linkname = tarfile.SYMTYPE, link
                    tf.addfile(ti)
                else:
                    ti.size = len(data)
                    tf.addfile(ti, io.BytesIO(data))
            add("index.theme", b"[Icon Theme]\nName=x\n" if kind == "icons" else b"[Desktop Entry]\nName=x\n")
            add("16x16/apps/a.svg", b"<svg/>")
            add("16x16/apps/b.svg", link="a.svg")
            if extra:
                add(extra, b"new")

    def dest(self, name):
        return paths.DATA / self.names[name] / name

    def leftovers(self):
        return [p for k in ("icons", "themes") for p in (paths.DATA / k).glob(".lr-*")]

    def test_unpacked_once_with_links_and_icon_cache(self):
        rep = self.b.install()
        self.assertEqual(sorted(rep.installed), ["LrTestGtk", "LrTestIcons"])
        self.assertEqual(os.readlink(self.dest("LrTestIcons") / "16x16/apps/b.svg"), "a.svg")
        self.assertEqual(self.cached, ["LrTestIcons"], "icon cache for icon themes only")
        again = self.b.install()
        self.assertFalse(again.changed or again.failed or again.kept)
        self.assertEqual(self.leftovers(), [])

    def test_without_syncfs_every_file_is_synced(self):
        synced = []
        real = fsutil.fsync_all
        with mock.patch.object(fsutil, "syncfs", lambda p: False), \
                mock.patch.object(fsutil, "fsync_all", lambda items, *a, **k: (synced.extend(items), real(items))[1]):
            self.assertEqual(len(self.b.install().installed), 2)
        names = {Path(p).name for p in synced}
        self.assertTrue({"index.theme", "a.svg"} <= names)
        self.assertNotIn("b.svg", names, "links are not opened")

    def test_a_theme_you_have_is_never_replaced(self):
        mine = self.dest("LrTestIcons")
        mine.mkdir(parents=True)
        (mine / "index.theme").write_text("mine")
        (self.other / "themes/LrTestGtk").mkdir(parents=True)  # e.g. from the distribution
        rep = self.b.install()
        self.assertEqual(sorted(rep.kept), ["LrTestGtk", "LrTestIcons"])
        self.assertEqual((mine / "index.theme").read_text(), "mine")
        self.assertFalse(self.dest("LrTestGtk").exists())

    def test_ours_is_updated_and_the_old_copy_kept(self):
        self.b.install()
        self.pack("icons", "LrTestIcons", extra="new.svg")
        rep = self.b.install()
        self.assertEqual(rep.updated, ["LrTestIcons"])
        self.assertTrue((self.dest("LrTestIcons") / "new.svg").is_file())
        self.assertTrue(any(p.name.startswith("LrTestIcons-") for p in (paths.APP_DATA / "replaced-themes").iterdir()))

    def test_a_theme_you_removed_stays_removed(self):
        self.b.install()
        shutil.rmtree(self.dest("LrTestGtk"))
        self.assertFalse(self.b.install().changed)
        self.assertFalse(self.dest("LrTestGtk").exists())

    def test_a_broken_archive_does_not_stop_the_others(self):
        self.pack("icons", "LrTestIcons", top="SomethingElse")
        rep = self.b.install()
        self.assertEqual((rep.failed, rep.installed), (["LrTestIcons"], ["LrTestGtk"]))
        self.assertEqual(self.leftovers(), [])

    def test_shipped_archives_unpack_to_their_own_folder(self):
        from linuxricer.core import archive
        real = paths.DATA_ROOT / "bundled"
        found = [(k, a) for k in ("icons", "themes") for a in sorted((real / k).glob("*.tar.xz"))]
        self.assertGreaterEqual(len(found), 5)
        for kind, a in found:
            name = a.name[: -len(".tar.xz")]
            with self.subTest(theme=name), tarfile.open(a) as tf:
                members = tf.getnames()
                self.assertTrue(all(m == name or m.startswith(name + "/") for m in members))
                self.assertTrue(all(archive._safe_rel(m) is not None for m in members))
                if kind == "icons":
                    self.assertIn(f"{name}/index.theme", members)
                else:  # GTK and/or Xfce window themes (the Catppuccin hdpi variants are xfwm4 only)
                    self.assertTrue(any(f"{name}/{d}" in members for d in ("gtk-3.0", "gtk-4.0", "xfwm4")))


class TestFonts(unittest.TestCase):
    def test_gnome_understands_every_name(self):
        """Pango takes the last words of a name for a style if it can: Barlow Semi Condensed became Barlow Semi, and then something else."""
        try:
            import gi
            gi.require_version("Pango", "1.0")
            from gi.repository import Pango
        except (ImportError, ValueError):
            self.skipTest("Pango not installed")
        names = {*fonts.catalogue()["fonts"], "Roboto Condensed", "Fira Sans Extra Condensed", "Archivo Black", "Noto Sans Light", "Noto Sans Demi-Bold", "Inter"}
        names |= {d["fonts"][k] for d in shipped_rices() for k in ("ui", "doc", "mono", "title")}
        for name in names:
            for style in ("", "Bold"):
                with self.subTest(font=name, style=style):
                    got = Pango.FontDescription.from_string(desktop.font_str(name, 12, style))
                    self.assertEqual((got.get_family(), got.get_size() / Pango.SCALE, int(got.get_weight())), (name, 12, 700 if style else 400))
            self.assertEqual(desktop.split_font(desktop.font_str(name, 12)), (name, 12), "and we read it back")
        self.assertEqual(desktop.font_str("Inter", 11), "Inter 11", "no comma where none is needed")
        self.assertEqual([desktop.split_font(s) for s in ("Cantarell 11", "Sans", " ", "M PLUS 1 Code 10.5")], [("Cantarell", 11), ("Sans", 11), None, ("M PLUS 1 Code", 10)])

    """The fonts a rice asks for: what is used instead, and the downloads (from a server in this process)."""

    def test_no_shipped_rice_is_left_without_a_font(self):
        from linuxricer.core.state import BUILTIN_RICES, DEFAULT_FONTS, obsidian_rices
        asked = {d["fonts"][k] for d in (*BUILTIN_RICES, *obsidian_rices(), {"fonts": DEFAULT_FONTS}) for k in ("ui", "doc", "mono", "title")}
        self.assertGreater(len(asked), 25)
        self.assertEqual({f for f in asked if fonts.look(f, set()) is None}, set())
        self.assertFalse({f for f in asked if "system" in f.lower()}, "a word for the system's font is not the name of one")

    def test_what_is_installed_comes_first(self):
        self.assertEqual(fonts.look("georgia", {"georgia", "gelasio"}), fonts.Found("georgia", False))
        self.assertEqual(fonts.look("Georgia", {"gelasio"}), fonts.Found("Gelasio", False))
        self.assertEqual(fonts.look("Georgia", {"inter"}), fonts.Found("Gelasio", True))
        self.assertEqual(fonts.look("cinzel", set()), fonts.Found("Cinzel", True))
        self.assertIsNone(fonts.look("Some Font", {"inter"}))
        self.assertEqual(fonts.search("cascadia", mono=True), ["Cascadia Code", "Cascadia Mono"])
        self.assertEqual(fonts.search("cinzel", mono=True), [])

    def test_the_list_is_pinned(self):
        data = fonts.catalogue()
        for r in data["repos"].values():
            self.assertRegex(r["commit"], r"^[0-9a-f]{40}$")
            self.assertTrue(r["raw"].startswith(fonts.HOST) and fonts.HOST.startswith("https://"))
        for name, f in data["fonts"].items():
            with self.subTest(name):
                self.assertRegex(name, r"^[\w ]+$")  # it becomes a folder
                files = [Path(e["path"]).name for e in f["files"]]
                self.assertEqual(len(files), len(set(files)))
                self.assertTrue({"OFL.txt", "LICENSE", "LICENSE.md", "LICENSE.txt"} & set(files), "the licence comes with it")
                self.assertNotIn("[", f["copyright"], "a form nobody filled in")
                self.assertTrue(all(n.endswith((".ttf", ".otf", ".txt")) or n in ("LICENSE", "LICENSE.md", "COPYING") for n in files))
                self.assertTrue(all(re.fullmatch(r"[0-9a-f]{64}", e["sha256"]) and 0 < e["size"] < 5_000_000 for e in f["files"]))
        for name, like in data["like"].items():
            self.assertNotIn(name, like)

    def serve(self, answer):
        """A catalogue with one font, on a server that ``answer``s: (status, headers, body)."""
        asked: list = []

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                asked.append((self.path, dict(self.headers)))
                status, headers, body = answer(self.path)
                self.send_response(status)
                for k, v in headers.items():
                    self.send_header(k, v)
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *_a):
                pass
        server = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        host = f"http://127.0.0.1:{server.server_port}/"
        files = [{"path": f"d/{n}", "size": len(b), "sha256": hashlib.sha256(b).hexdigest()} for n, b in self.FILES.items()]
        data = {"repos": {"r": {"page": "p", "raw": host, "commit": "c0"}}, "like": {}, "fonts": {"Demo Font": {"kind": "sans", "repo": "r", "files": files}}}
        self.folder = Path(tempfile.mkdtemp(prefix="lr-fonts-", dir=TMP_HOME)) / "LinuxRicer"
        for p in (mock.patch.object(fonts, "HOST", host), mock.patch.object(fonts, "catalogue", lambda: data), mock.patch.object(fonts, "FOLDER", self.folder),
                  mock.patch.dict(os.environ, no_proxy="*")):
            p.start()
            self.addCleanup(p.stop)
        return asked

    FILES = {"Demo[wght].ttf": b"letters" * 9000, "OFL.txt": b"free"}

    def body(self, path: str) -> bytes:
        return self.FILES[path.rsplit("/", 1)[-1].replace("%5B", "[").replace("%5D", "]")]

    def test_a_font_is_downloaded_whole(self):
        asked = self.serve(lambda p: (200, {}, self.body(p)))
        dest = fonts.get("Demo Font")
        self.assertEqual({p.name: p.read_bytes() for p in dest.iterdir()}, self.FILES)
        self.assertEqual({oct(p.stat().st_mode & 0o777) for p in dest.iterdir()} | {oct(dest.stat().st_mode & 0o777)}, {"0o644", "0o755"})
        self.assertEqual([p.name for p in self.folder.iterdir()], ["Demo Font"])
        self.assertEqual({p for p, _h in asked}, {"/c0/d/Demo%5Bwght%5D.ttf", "/c0/d/OFL.txt"})
        for _p, headers in asked:  # and nothing in the request tells who asks
            self.assertEqual({k: v for k, v in headers.items() if k not in ("Host", "Connection", "Accept-Encoding")}, {"User-Agent": "LinuxRicer"})
        (dest / "OFL.txt").unlink()  # a file that got lost comes back
        fonts.get("Demo Font")
        self.assertEqual({p.name: p.read_bytes() for p in dest.iterdir()}, self.FILES)

    def test_what_is_not_the_pinned_file_is_thrown_away(self):
        good = self.body
        for what, answer in {
                "changed": lambda p: (200, {}, good(p).replace(b"l", b"L")), "longer": lambda p: (200, {}, good(p) + b"x" * 500_000),
                "cut off": lambda p: (200, {}, good(p)[:-1]), "gone": lambda p: (404, {}, b"")}.items():
            with self.subTest(what):
                self.serve(answer)
                self.assertRaises(fonts.FontError, fonts.get, "Demo Font")
                self.assertFalse(self.folder.exists())

    def test_nobody_can_send_it_elsewhere(self):
        asked = self.serve(lambda p: (302, {"Location": "/elsewhere/" + p.rsplit("/", 1)[-1]}, b"") if "elsewhere" not in p else (200, {}, self.body(p)))
        self.assertRaises(fonts.FontError, fonts.get, "Demo Font")
        self.assertFalse([p for p, _h in asked if "elsewhere" in p])
        with mock.patch.object(fonts, "HOST", "https://raw.githubusercontent.com/"):
            self.assertRaisesRegex(fonts.FontError, "trusts", fonts.get, "Demo Font")

    def test_a_link_out_of_your_home_is_not_followed(self):
        self.serve(lambda p: (200, {}, self.body(p)))
        out = Path(tempfile.mkdtemp(prefix="lr-outside-"))
        self.folder.symlink_to(out)
        self.assertRaisesRegex(fonts.FontError, "outside your home", fonts.get, "Demo Font")
        self.assertEqual(list(out.iterdir()), [])

    def test_without_a_connection(self):
        self.serve(lambda p: (200, {}, b""))
        with mock.patch.object(fonts, "_open", side_effect=OSError("no route")):
            self.assertRaisesRegex(fonts.FontError, "no connection", fonts.get, "Demo Font")
        self.assertFalse(self.folder.exists())


class TestStaying(unittest.TestCase):
    def test_an_apply_does_not_wait_for_a_program_that_goes_on_running(self):
        t = time.monotonic()
        self.assertTrue(runner.run(runner.staying(["sleep", "8"]), timeout=6).ok)
        self.assertLess(time.monotonic() - t, 4)


class TestXfconfNumbers(unittest.TestCase):
    def test_the_way_xfconf_writes_a_number_is_not_a_change(self):
        same = actions.xfconf_same
        self.assertTrue(same(["0.070600", "0.950000"], ["0.0706", "0.95"]) and same(["true"], ["true"]) and same(None, None))
        self.assertFalse(same(["0.0706"], ["0.0707"]) or same(["Sans 10"], ["Sans 11"]) or same(["1"], ["1", "2"]) or same(None, ["1"]) or same(["true"], ["false"]))
        from linuxricer.engine import drift
        self.assertTrue(drift.is_same(["0.930000"], ["0.93"]))


class TestPicomOnXfce(unittest.TestCase):
    """Without a compositor every transparent window is black, so Xfwm4's never goes off unless Picom runs."""

    AUTO = paths.CONFIG / "autostart/linuxricer-picom.desktop"

    def plan(self, mid, also=("picom", "xfwm"), desktop="xfce", **options):
        from linuxricer.modules.base import Context
        rice = Rice()
        rice.modules["picom"] = options
        env = mock.Mock(desktop=desktop, is_wayland=False)
        return M.get(mid).plan(Context(rice, env, M.get(mid), None, frozenset(also)))

    def compositing(self, plan):
        return [a.values[0][1] for a in plan.actions if isinstance(a, actions.Xfconf) and a.prop == "/general/use_compositing"]

    def test_picom_alone_changes_nothing_about_xfwm(self):
        plan = self.plan("picom")
        self.assertEqual([a.path.name for a in plan.files], ["picom.conf"], "it would fight with Xfwm4 at every login")
        self.assertEqual(self.compositing(plan) + self.compositing(self.plan("xfwm")), ["true"])
        self.assertEqual(self.compositing(self.plan("picom", also=("picom",))), ["true"], "earlier versions turned it off")

    def test_an_old_autostart_file_is_switched_off(self):
        self.AUTO.parent.mkdir(parents=True, exist_ok=True)
        self.AUTO.write_text("[Desktop Entry]")
        self.addCleanup(self.AUTO.unlink)
        plan = self.plan("picom")
        self.assertIn("Hidden=true", next(a.content for a in plan.files if a.path == self.AUTO))
        self.assertEqual([a.label for a in plan.actions if isinstance(a, actions.Command)], ["Give transparency back to Xfwm4"])

    def test_picom_may_replace_it_and_other_desktops_are_as_before(self):
        plan = self.plan("picom", xfwm_off=True)
        self.assertEqual(self.compositing(plan) + self.compositing(self.plan("xfwm", xfwm_off=True)), [], "only the script switches it")
        self.assertIn("linuxricer-start.sh", next(a.content for a in plan.files if a.path == self.AUTO))
        self.assertIn("Exec=picom --config", next(a.content for a in self.plan("picom", desktop="i3").files if a.path == self.AUTO))

    def test_xfwm_takes_over_again_when_picom_ends_or_fails(self):
        script = next(a.content for a in self.plan("picom", xfwm_off=True).files if a.path.name == "linuxricer-start.sh")
        for running, fails in ((False, False), (False, True), (True, False)):
            with self.subTest(running=running, fails=fails), tempfile.TemporaryDirectory(prefix="lr-picom-") as d:
                log = Path(d) / "log"
                for name, body in (("xfconf-query", 'echo "$@" | sed "s/.* //" >> %s'), ("picom", "echo picom >> %s; exit " + str(int(fails))),
                                   ("pkill", "true %s; exit " + str(int(not running))), ("sleep", "true %s")):
                    (Path(d) / name).write_text("#!/bin/sh\n" + body % log + "\n")
                    (Path(d) / name).chmod(0o755)
                subprocess.run(["sh", "-c", script], env={"PATH": f"{d}:/usr/bin:/bin"}, check=True, timeout=20)
                self.assertEqual(log.read_text().split(), ["false"] if running else ["false", "picom", "false", "true"])


class TestAssistants(unittest.TestCase):
    """Claude, ChatGPT, OpenCode and Hermes: files that can hold keys, so only one line of them may change."""

    def ctx(self, mid, rice=None, **options):
        from linuxricer.modules.base import Context
        rice = rice or Rice()
        rice.modules[mid] = options
        return Context(rice, None, M.get(mid))

    def test_only_the_theme_changes_in_a_settings_file(self):
        from linuxricer.modules.ai import _pick_in_cli_json, set_key
        for old in (None, "", "{}", '{"env": {"KEY": "x"}, "theme": "dark"}', '{\n  "hooks": {"a": [1, {"theme": "dark"}]}\n}', '{"a": {"theme": 1}, "theme": {"b": 2}}'):
            with self.subTest(old):
                was = json.loads(old) if old else {}
                self.assertEqual(json.loads(set_key(old, "theme", "custom:linuxricer")), {**was, "theme": "custom:linuxricer"})
        kept = set_key('{\n  // mine\n  "theme": "dark", "x": 1\n}', "theme", "l")
        self.assertIn("// mine", kept)
        for bad in ("[1]", "{broken", "not json"):
            self.assertIsNone(set_key(bad, "theme", "l"), "left alone")
        self.assertIn("// kept", set_key('{ // kept\n "theme": {"b": 2}}', "theme", "l"))
        got = json.loads(_pick_in_cli_json('{"tabs": {"mode": "off"}, "theme": {"name": "nord", "mode": "dark"}}'))
        self.assertEqual(got, {"tabs": {"mode": "off"}, "theme": {"name": "linuxricer", "mode": "dark"}})
        self.assertEqual(json.loads(_pick_in_cli_json('{"mouse": true}')), {"mouse": True, "theme": {"name": "linuxricer"}})

    def test_opencode_keeps_its_own_move_to_version_2(self):
        from linuxricer.modules.ai import OPENCODE
        files = [a.path.name for a in M.get("opencode").plan(self.ctx("opencode")).files]
        self.assertEqual(files, ["linuxricer.json", "tui.json"], "a cli.json of ours would stop it from taking over the old settings")
        OPENCODE.mkdir(parents=True, exist_ok=True)
        (OPENCODE / "cli.json").write_text("{}")
        self.addCleanup((OPENCODE / "cli.json").unlink)
        plan = M.get("opencode").plan(self.ctx("opencode", transparent=True))
        self.assertEqual([a.path.name for a in plan.files], ["linuxricer.json", "cli.json"])
        theme = json.loads(plan.files[0].content)
        self.assertEqual([theme["id"], theme["theme"]["background"]], ["linuxricer", "none"])
        self.assertEqual({len(theme[m]["palette"]) for m in ("light", "dark")}, {11})

    def apply(self, *actions):
        from linuxricer.core import history
        from linuxricer.core.actions import Plan
        from linuxricer.core.executor import Executor
        res = Executor().apply([Plan("x", list(actions))], "x")
        return res, history.get(res.txn_id) if res.txn_id else None

    def test_chatgpt_gets_its_own_kind_of_theme(self):
        from linuxricer.core.state import shipped_rices
        from linuxricer.modules.ai import CODE_THEMES, _chatgpt
        named = {}
        for d in shipped_rices():
            r = Rice()
            r.load_dict(d, trusted=True)
            got = _chatgpt(self.ctx("chatgpt", r))
            with self.subTest(d["name"]):
                mode = r.palette.variant
                big = mode.capitalize()
                self.assertEqual(list(got), ["appearanceTheme", f"appearance{big}CodeThemeId", f"appearance{big}ChromeTheme"])
                t = got[f"appearance{big}ChromeTheme"]
                # the app drops a theme with one key too few, and takes a contrast above its own as a wish for high contrast
                self.assertEqual(sorted(t), ["accent", "contrast", "fonts", "ink", "opaqueWindows", "semanticColors", "surface"])
                self.assertEqual([got["appearanceTheme"], t["contrast"]], [mode, {"dark": 60, "light": 45}[mode]])
                for v in (t["accent"], t["ink"], t["surface"], *t["semanticColors"].values()):
                    self.assertRegex(v, "^#[0-9a-f]{6}$")
                self.assertGreaterEqual(color.contrast(t["ink"], t["surface"]), 6.9)
                code = got[f"appearance{big}CodeThemeId"]
                self.assertTrue(code == "codex" or mode in CODE_THEMES[code].split())
                named[r.palette.name] = code
        self.assertEqual([named[n] for n in ("Nord", "Catppuccin Mocha", "CyberNetrunner")], ["nord", "catppuccin", "codex"])

    def test_chatgpt_keeps_the_rest_of_its_settings(self):
        import tomllib
        from linuxricer.core import appsettings as S, history
        from linuxricer.core.actions import AppSetting
        old = ('model = "x" # mine\n\n[desktop]\nappearanceTheme = "system"\nfollowUpQueueMode = "steer"\n\n[desktop.appearanceDarkChromeTheme]\naccent = "#111111"\n'
               '# a note\n\n[desktop.appearanceDarkChromeTheme.fonts]\nui = "Old"\n\n[mcp_servers.a]\nargs = [\n  "[desktop]",\n]\n\n[mcp_servers.a.env]\nTOKEN = "secret"\n')
        S.CHATGPT.parent.mkdir(parents=True, exist_ok=True)
        S.CHATGPT.write_text(old)
        S.CHATGPT.chmod(0o600)
        self.addCleanup(S.CHATGPT.unlink, missing_ok=True)
        want = {"appearanceTheme": "dark", "appearanceDarkChromeTheme": {"accent": "#ff0000", "fonts": {"ui": "A \"B\""}, "opaqueWindows": True}}
        res, txn = self.apply(AppSetting("chatgpt", want))
        self.assertEqual([res.warnings, res.changed, S.read("chatgpt", want)], [[], 1, want])
        new = S.CHATGPT.read_text()
        self.assertEqual({**tomllib.loads(new), "desktop": 0}, {**tomllib.loads(old), "desktop": 0})
        self.assertEqual(tomllib.loads(new)["desktop"]["followUpQueueMode"], "steer")
        for kept in ('model = "x" # mine', "# a note", 'args = [\n  "[desktop]",\n]'):
            self.assertIn(kept, new)
        self.assertEqual(S.CHATGPT.stat().st_mode & 0o777, 0o600)
        self.assertNotIn("secret", "".join(p.read_text() for p in txn.dir.rglob("*") if p.is_file()), "no copy of a file with keys in it")
        self.assertEqual(self.apply(AppSetting("chatgpt", want))[1], None, "nothing to do the second time")
        # you trust another folder meanwhile: undo leaves that alone
        S.CHATGPT.write_text(new + '\n[projects."/x"]\ntrust_level = "trusted"\n')
        self.assertEqual(history.restore(txn), [])
        back = tomllib.loads(S.CHATGPT.read_text())
        self.assertEqual(back.pop("projects"), {"/x": {"trust_level": "trusted"}})
        self.assertEqual(back, tomllib.loads(old))

    def test_chatgpt_settings_of_every_shape(self):
        import tomllib
        from linuxricer.core.appsettings import toml_edit
        want = {"a": "dark", "b": {"c": 1, "d": {"e": "f"}}, "gone": None}
        for old in (None, "", "x = 1", "[desktop]", "[desktop]\na = 1\ngone = 3\n", "[desktop.b]\nc = 2\n[y]\nz = 1\n", "[y]\n[desktop]\nb = { c = 3 }\n\n# end\n[z]\n",
                    "[ desktop . \"b\" . d ]\ne = 1\n[desktop]\n\"a\" = 1\nk = [\n  1,\n]\n", "[desktop]\r\na = 1\r\nq = 2\r\n"):
            with self.subTest(old):
                new = toml_edit(old, "desktop", want)
                doc, was = tomllib.loads(new), tomllib.loads(old or "")
                self.assertEqual({**doc.pop("desktop")}, {**{k: v for k, v in was.pop("desktop", {}).items() if k not in want}, "a": "dark", "b": want["b"]})
                self.assertEqual(doc, was)
                self.assertEqual(toml_edit(new, "desktop", want), new, "it doesn't grow")
        for bad in ("desktop = 1", "[[desktop]]\n", "desktop.a = 1", "desktop = { a = 1 }", "broken ["):
            with self.subTest(bad), self.assertRaises(ValueError):
                toml_edit(bad, "desktop", want)

    def test_opencode_desktop_is_chosen_in_its_database(self):
        import sqlite3
        from linuxricer.core import appsettings as S, history
        from linuxricer.core.actions import AppSetting
        self.assertFalse([a for a in M.get("opencode").plan(self.ctx("opencode")).actions if isinstance(a, AppSetting)], "never started: nothing to write to")
        S.OPENCODE.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(S.OPENCODE, isolation_level=None)
        self.addCleanup(lambda: [db.close(), *(p.unlink() for p in S.OPENCODE.parent.glob("opencode.sqlite*"))])
        db.execute("PRAGMA journal_mode = WAL")
        db.execute("CREATE TABLE state (name TEXT NOT NULL, key TEXT NOT NULL, value TEXT NOT NULL, updated_at INTEGER NOT NULL, PRIMARY KEY (name, key)) WITHOUT ROWID")
        db.execute("INSERT INTO state VALUES ('opencode.global.dat', 'chats', 'secret', 1)")
        acts = []
        for told in (False, True):
            with mock.patch("linuxricer.modules.ai._mode_is_told", return_value=told):
                acts += [a for a in M.get("opencode").plan(self.ctx("opencode")).actions if isinstance(a, AppSetting)]
        bare, act = acts
        self.assertEqual([bare.values, act.values], [{"theme": "linuxricer", "appearance": "dark"}, {"theme": "linuxricer"}])

        def row():
            got = db.execute("SELECT value FROM state WHERE key = 'rune.settings'").fetchone()
            return got and json.loads(got[0])
        for was in (None, {"appearance": "system", "theme": "nord", "x": [1, None]}, {"x": 1}):
            with self.subTest(was):
                db.execute("DELETE FROM state WHERE key = 'rune.settings'")
                if was is not None:
                    db.execute("INSERT INTO state VALUES ('opencode.global.dat', 'rune.settings', ?, 1)", (json.dumps(was),))
                res, txn = self.apply(act)
                self.assertEqual([res.warnings, row()], [[], {**(was or {}), "theme": "linuxricer"}])
                self.assertNotIn("secret", "".join(p.read_text() for p in txn.dir.rglob("*") if p.is_file()))
                self.assertIsNone(self.apply(act)[1], "it is chosen already")
                self.assertEqual([history.restore(txn), row()], [[], was or {}])
        db.execute("PRAGMA locking_mode = EXCLUSIVE")  # as OpenCode does while it is open
        db.execute("BEGIN EXCLUSIVE")
        db.execute("COMMIT")
        res, txn = self.apply(act)
        self.assertIn("close OpenCode and apply again", " ".join(res.warnings))
        self.assertEqual([row(), txn], [{"x": 1}, None])
        self.assertEqual(db.execute("SELECT value FROM state WHERE key = 'chats'").fetchone(), ("secret",))

    def test_a_snapshot_has_the_old_colours_of_chatgpt(self):
        from linuxricer.core import appsettings as S
        from linuxricer.engine import snapshot
        S.CHATGPT.parent.mkdir(parents=True, exist_ok=True)
        S.CHATGPT.write_text('[desktop]\nappearanceTheme = "light"\n')
        self.addCleanup(S.CHATGPT.unlink, missing_ok=True)
        env, rice = E.get(), Rice()
        txn = snapshot.take(env, rice, force=True)
        S.write("chatgpt", {"appearanceTheme": "dark", "appearanceDarkChromeTheme": {"accent": "#ffffff"}})
        snapshot.rollback(env, rice, txn)
        self.assertEqual(S.read("chatgpt", ["appearanceTheme", "appearanceDarkChromeTheme"]), {"appearanceTheme": "light", "appearanceDarkChromeTheme": None})

    def test_hermes_changes_its_own_settings(self):
        from linuxricer.modules import ai
        self.assertEqual(ai.hermes_skin_now(None), "default")
        self.assertEqual(ai.hermes_skin_now("model:\n  skin: no\ndisplay:\n  compact: false\n\n  skin: 'ares'  # x\nother:\n  skin: no\n"), "ares")
        self.assertEqual(ai.hermes_skin_now("display:\n  compact: true\nx:\n  skin: no\n"), "default")
        with mock.patch.object(ai.runner, "which", return_value="/usr/bin/hermes"):
            plan = M.get("hermes").plan(self.ctx("hermes"))
        self.assertEqual([a.path.name for a in plan.files], ["linuxricer.yaml"], "config.yaml can hold keys: no edit, and so no copy of it")
        cmd = plan.actions[-1]
        self.assertEqual([cmd.argv, cmd.undo], [["hermes", "skin", "use", "linuxricer"], ["hermes", "skin", "use", "default"]])
        self.assertNotIn("\n", json.loads(re.search(r"^description: (.*)$", plan.files[0].content, re.M)[1]))

    def test_claude_can_be_read_in_every_rice(self):
        from linuxricer.core.palette import derive_from_base
        from linuxricer.core.state import obsidian_rices
        from linuxricer.modules.ai import _claude_desktop
        rices = []
        for d in obsidian_rices():
            r = Rice()
            r.load_dict(d, trusted=True)
            rices.append(r)
        for i, (bg, fg, ac) in enumerate((("#808080", "#7f7f7f", "#818181"), ("#3a3a3a", "#ff0000", "#00ff00"), ("#c0c0c0", "#ffffff", "#ffff00"))):
            r = Rice()
            r.palette = derive_from_base(f"odd {i}", bg, fg, ac, [ac, fg] * 8)
            rices.append(r)
        # words, on the darkest or lightest surface they stand on: the app ignores the whole palette if these can't be read
        pairs = {"dark": (("gray-50", "gray-800"), ("gray-400", "gray-800"), *((f"role-{r}-{n}", "gray-800") for r, n in
                          (("accent", 300), ("danger", 250), ("success", 250), ("warning", 300), ("pro", 300)))),
                 "light": (("gray-900", "gray-20"), ("gray-400", "gray-20"), *((f"role-{r}-600", "gray-20") for r in ("accent", "danger", "success", "warning", "pro")))}
        for r in rices:
            with self.subTest(r.palette.name):
                look = _claude_desktop(self.ctx("claude_desktop", r))
                (mode, c), = look["inputs"].items()
                self.assertEqual(mode, r.palette.variant, "one mode only, so the app follows the rice")
                self.assertEqual([v for v in c.values() if not re.fullmatch("#[0-9a-f]{6}", v)], [])
                for text, on in pairs[mode]:
                    self.assertGreaterEqual(color.contrast(c[text], c[on]), 4.5, (text, on))
                self.assertGreaterEqual(color.contrast(c["text-user-message"], c["bg-user-message"]), 4.5)
                if mode == "dark":  # surfaces keep the hue of the page: the green and red of Christmas Night once met in brown
                    for k in ("gray-900", "gray-880", "gray-850", "gray-830", "gray-800"):
                        self.assertTrue(color.near_hue(c[k], r.palette.bg, 0.13), (k, c[k], r.palette.bg))

    def test_the_page_of_claude_is_the_page_of_the_rice(self):
        from linuxricer.core.state import obsidian_rices
        from linuxricer.modules.ai import _claude_desktop
        r = Rice()
        r.load_dict(next(d for d in obsidian_rices() if d["name"] == "Christmas Night"), trusted=True)
        c = _claude_desktop(self.ctx("claude_desktop", r))["inputs"]["dark"]
        self.assertEqual([c["gray-850"], c["bg-user-message"]], [r.palette.bg, r.palette.surface], "green, with the red of the cards for your words")

    def test_the_mod_is_yours_to_switch_on(self):
        from linuxricer.modules.ai import CLAUDE, LOOK
        m = M.get("claude_desktop")
        self.assertFalse(m.rice_default)
        other = CLAUDE / "skills/paper/hooks"
        other.mkdir(parents=True)
        (other / "register.js").write_text("await $.theme.set({ colors })")
        plan = m.plan(self.ctx("claude_desktop"))
        self.assertIn("paper", plan.notes[-1])
        self.assertEqual({str(a.path.relative_to(LOOK)) for a in plan.files}, {".claude-plugin/plugin.json", "hooks/hooks.json", "hooks/register.js"})
        code = re.sub(r"const colors = \{.*?\n\}\n", "", plan.files[-1].content, flags=re.S)
        self.assertEqual(sorted(set(re.findall(r"\$\.[\w.]+", code))), ["$.theme.set", "$.ui.log"], "it does nothing else")


class TestSystemInstall(unittest.TestCase):
    def test_packages_ship_the_themes_compressed(self):
        root = Path(tempfile.mkdtemp(prefix="lr-destdir-"))
        env = dict(os.environ, PREFIX="/usr", DESTDIR=str(root))
        res = subprocess.run([str(paths.PKG_ROOT.parent / "install.sh"), "--system"], env=env,
                             capture_output=True, text=True)
        if res.returncode != 0 and "missing:" in res.stdout:
            self.skipTest("GTK 4 / libadwaita not installed")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        share = root / "usr/share"
        self.assertEqual([p.name for p in (share / "icons").iterdir()], ["hicolor"], "no unpacked icon themes")
        self.assertFalse((share / "themes").exists())
        bundled = share / "linuxricer/linuxricer/data/bundled"
        self.assertTrue((bundled / "icons/BeautyDream.tar.xz").is_file())
        self.assertEqual(sorted(p.name for p in (bundled / "fonts").iterdir()), ["OFL.txt"])
        self.assertTrue((share / "fonts/linuxricer/JetBrainsMonoNerdFont-Regular.ttf").is_file())
        files = sum(1 for _ in root.rglob("*"))
        self.assertLess(files, 2000, f"{files} files: dpkg would sync each one on every upgrade")


if __name__ == "__main__":
    unittest.main()
