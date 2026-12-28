"""The drawn rices, from Fumetti to Cappadocia: every look, by day and by night.

    python3 -m unittest tests.test_drawn
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unicodedata
import unittest
import xml.dom.minidom
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from _isolated import TMP_HOME  # noqa: E402 - first: a throw-away HOME, no desktop session

import cairo  # noqa: E402

from linuxricer import modules as M  # noqa: E402
from linuxricer.core import actions, color as C, fonts, scenes, wallgen  # noqa: E402
from linuxricer.core import env as E  # noqa: E402
from linuxricer.core.scenes.ink import Tint, dice  # noqa: E402
from linuxricer.core.schemes import by_name, find  # noqa: E402
from linuxricer.core.state import _KEPT, DRAWN, Rice, shipped_rices  # noqa: E402
from linuxricer.engine import daynight  # noqa: E402
from linuxricer.modules import drawn, gtk, system  # noqa: E402
from linuxricer.modules.drawn import css, icons, keys, lines, look, plates, symbols  # noqa: E402

H = Path(TMP_HOME)
ALL = [d for d in shipped_rices() if d["style"]["flavor"] in DRAWN]
RICES = {d["style"]["flavor"]: d for d in ALL if d["palette"]["name"] == icons.HOME[d["style"]["flavor"]]}
HALVES = {d["style"]["flavor"]: d for d in ALL if d["palette"]["name"] == icons.LATE[d["style"]["flavor"]]}  # the same at the other end of the day
OTHERS = ("Nord", "Gruvbox Light")  # a look has to work with any palette


def rice(look: str, palette: str = "") -> Rice:
    r = Rice()
    r.load_dict(RICES[look], trusted=True)
    if palette:
        r.palette = find(palette)
    return r


def every():
    """(look, palette) in its own colours, by day and by night, and in two strange ones."""
    for look, d in RICES.items():
        for pal in (d["palette"]["name"], HALVES[look]["palette"]["name"], *OTHERS):
            yield look, find(pal)


class TestEachRice(unittest.TestCase):
    def test_there_is_one_rice_for_each_look(self):
        self.assertEqual((set(RICES), set(HALVES), len(ALL)), (set(DRAWN), set(DRAWN), 2 * len(DRAWN) + 2), "Arcane has two rices")
        self.assertEqual({d["wallpaper_style"] for d in RICES.values()}, set(scenes.SCENES))
        self.assertEqual(set(icons.HOME.values()), {d["palette"]["name"] for d in RICES.values()})
        for d in RICES.values():
            for k in ("ui", "doc", "mono", "title"):
                self.assertTrue(fonts.free(d["fonts"][k]), f"{d['name']}: LinuxRicer can get {d['fonts'][k]}")

    def test_a_drawn_rice_turns_with_the_day(self):
        for d in ALL:
            with self.subTest(d["name"]):
                r = Rice()
                r.load_dict(d, trusted=True)
                daynight.turn(r)
                there = next((x for x in ALL if x["name"] == r.name), None)
                self.assertIsNotNone(there)
                self.assertNotEqual((r.name, r.palette.dark), (d["name"], d["palette"]["variant"] == "dark"))
                self.assertEqual((r.palette.to_dict(), r.style["flavor"]), (there["palette"], d["style"]["flavor"]))
                daynight.turn(r)
                self.assertEqual(r.name, d["name"])

    def test_a_bundled_port_stays_out_of_the_way(self):
        """Starfield and CyberNetrunner bring their own tmux bars, prompts and launchers: a drawn look has others."""
        env = E.get()
        for look in ("flight", "netrunner"):
            for mid in ("tmux", "ohmyzsh", "starship", "rofi"):
                with self.subTest(look=look, target=mid):
                    self.assertFalse(M.get(mid).default_options(rice(look), env)["official"])
        r = rice("flight")
        self.assertTrue(M.get("kitty").default_options(r, env)["official"], "only colours: that one fits")
        r.modules["tmux"] = {"official": True}
        self.assertTrue(M.get("tmux").default_options(r, env)["official"], "unless you ask for it")

    def test_each_has_a_light_and_a_dark_half(self):
        for look, d in RICES.items():
            other = HALVES[look]
            with self.subTest(d["name"]):
                self.assertEqual({d["palette"]["variant"], other["palette"]["variant"]}, {"light", "dark"})
                self.assertEqual({k: d[k] for k in ("fonts", "style", "modules", "wallpaper_style")}, {k: other[k] for k in ("fonts", "style", "modules", "wallpaper_style")})
                self.assertEqual(scenes.SCENES[d["wallpaper_style"]][1:], (d["palette"]["name"], other["palette"]["name"]))
                r = rice(look)
                r.style["radius"] = 7  # what you changed stays
                daynight.turn(r)
                self.assertEqual((r.name, r.palette.to_dict(), r.style["radius"]), (other["name"], other["palette"], 7))
                daynight.turn(r)
                self.assertEqual((r.name, r.palette.to_dict()), (d["name"], d["palette"]))
                r.name = "Mine"
                daynight.turn(r)
                self.assertEqual(r.name, "Mine", "a name you gave it")

    def test_every_target_with_a_choice_picks_the_look(self):
        env = E.get()
        keys = {"tmux": "layout", "rofi": "layout", "hyprlock": "layout", "starship": "preset", "ohmyposh": "style", "bash": "style", "waybar": "style", "gtk_colors": "look",
                "gtk_theme": "look", "gnome_shell": "look", "firefox": "look", "wofi": "look", "drawn_icons": "look", "ulauncher": "look", "thunderbird": "look"}
        for look in DRAWN:
            own = _KEPT.get(RICES[look]["name"], {})  # Neon Riot had prompts and a tmux bar of its own before it was drawn
            for mid, key in keys.items():
                with self.subTest(look=look, target=mid):
                    self.assertEqual(M.get(mid).default_options(rice(look), env)[key], own.get(mid, {}).get(key, look))
        plain = Rice()
        for mid in ("gtk_colors", "gtk_theme", "gnome_shell", "firefox", "wofi", "drawn_icons", "ulauncher", "thunderbird"):
            self.assertEqual(M.get(mid).default_options(plain, env)["look"], "none", mid)

    def test_words_can_be_read(self):
        """Text on every surface a look makes: 4.5 to 1 in its own colours, 3 to 1 in any other."""
        for look, p in every():
            own = p.name in (RICES[look]["palette"]["name"], HALVES[look]["palette"]["name"])
            parts = drawn.parts(look, p.roles(), p.dark)
            for name in ("row_on", "main", "item_hover", "tab_on", "menu", "card", "side", "tip", "toast", "button", "entry", "header", "bar", "thing_on"):
                text = re.search(r"(?:^|;)\s*color: (#[0-9a-f]{6})", parts[name])
                back = re.search(r"background: ([^;]+);", parts[name])
                if not text or name == "header":
                    continue
                flat = back.group(1)
                if "gradient" in flat and "px" in flat:
                    flat = flat.rsplit(",", 1)[1]  # a corner that is cut off, a few pixels wide: the words are on the rest
                if "alpha(" in flat or "rgba(" in flat:
                    continue  # see-through: what is under it counts, and that is another part
                for col in re.findall(r"#[0-9a-f]{6}", flat):
                    with self.subTest(look=look, palette=p.name, part=name, on=col):
                        self.assertGreaterEqual(C.contrast(text.group(1), col), 4.5 if own and name != "danger" else 2.9)


class TestFaces(unittest.TestCase):
    """The small desktop in the window reads what the style sheets say (ui/face.py)."""

    def setUp(self):
        try:
            from linuxricer.ui import face
        except (ImportError, ValueError):
            self.skipTest("GTK 4 not installed")
        self.face = face

    def test_it_understands_every_part_it_shows(self):
        for look, p in every():
            said = drawn.parts(look, p.roles(), p.dark, pictures=False)
            for name in ("row_on", "button", "main", "entry", "switch", "switch_on", "knob", "side"):
                with self.subTest(look=look, palette=p.name, part=name):
                    self.assertIsNotNone(self.face.read(said[name]).bg)

    def test_the_words(self):
        f = self.face.read("background: linear-gradient(90deg, #111111, #222222 60%); color: #333333; border: 2px solid alpha(#444444, 0.5); border-radius: 6px 18px 7px 20px; "
                           "box-shadow: inset 0 0 0 2px #555555, inset 0 0 0 3px #666666, inset 4px 0 0 #777777, 3px 3px 0 #888888, 0 9px 24px #999999;")
        self.assertEqual((f.bg, f.down, f.fg, f.line, f.r), ([(0.0, "#111111"), (0.6, "#222222")], False, "#333333", (2.0, ("#444444", 0.5)), (6.0, 18.0, 7.0, 20.0)))
        self.assertEqual((f.rings, f.bands, f.under), ([(0.0, 2.0, "#555555"), (2.0, 1.0, "#666666")], {"left": (4.0, "#777777")}, [(3.0, 3.0, 0.0, "#888888")]))
        self.assertEqual(self.face.corners("4px 9px"), (4, 9, 4, 9))
        self.assertEqual(self.face.read("background: linear-gradient(315deg, #aaaaaa 9px, #bbbbbb 9.5px);").bg, "#bbbbbb", "a corner that is cut off")


class TestStyleSheets(unittest.TestCase):
    def test_the_shell_gets_its_borders_in_the_order_it_paints_them(self):
        """GNOME mixes them up between reading and painting (plates.use): left, right, top, bottom is what works."""
        for look in DRAWN:
            for name, cut in zip(("plate.svg", "bar.svg"), drawn.LOOKS[look].cuts):
                top, right, bottom, left = cut.slices
                self.assertIn(f'url("{name}") {left} {right} {top} {bottom};', plates.use(look, name))

    def test_real_gtk_reads_them_without_a_complaint(self):
        d = Path(tempfile.mkdtemp(prefix="lr-css-"))
        sheets: dict[str, list[str]] = {"4": [], "3": []}
        for look, p in every():
            c, name = p.roles(), f"{look}-{p.name}".replace(" ", "")
            made = {("4", "gtk4"): css.gtk4(look, c, p.dark, "Chango"), ("3", "gtk3"): css.gtk3(look, c, p.dark, "Chango"),
                    ("3", "bars"): css.waybar(look, c, p.dark, "Chango", 13) + css.wofi(look, c, p.dark)}
            launcher, pictures = css.ulauncher(look, c, p.dark)
            for pic, data in pictures.items():
                (d / f"{name}-{pic}").write_bytes(data)
                launcher = launcher.replace(f'"{pic}"', f'"{name}-{pic}"')
            made["3", "launcher"] = launcher
            for (version, kind), text in made.items():
                self.assertNotIn("$", text)
                (d / f"{name}-{kind}.css").write_text(text)
                sheets[version].append(str(d / f"{name}-{kind}.css"))
        (d / "wrong.css").write_text("button { colour: red; }\n")
        for version, paths in sheets.items():
            with self.subTest(gtk=version):
                res = subprocess.run([sys.executable, str(HERE / "_css_check.py"), version, *paths, str(d / "wrong.css")], capture_output=True, text=True, timeout=60)
                if "ValueError" in res.stderr:
                    self.skipTest(f"GTK {version} not installed")
                said = res.stdout.splitlines()
                self.assertTrue(any("wrong.css" in ln for ln in said), "it does complain about a mistake\n" + res.stderr)
                self.assertEqual([ln for ln in said if "wrong.css" not in ln], [])

    def test_gtk_3_knows_the_shape_of_a_knob(self):
        """Without a size of its own the knob of a switch is stretched to half the switch, a square block over round ends."""
        def told(sheet: str, where: str) -> dict[str, str]:
            """What the rules for exactly this selector add up to, the last word counting."""
            bodies = re.findall(rf"^{re.escape(where)} \{{([^}}]*)\}}", sheet, re.M)
            return {k.strip(): v.strip() for body in bodies for k, _, v in (d.partition(":") for d in body.split(";")) if v}

        square = set()
        for look, p in every():
            own = told(f"knob {{ {drawn.parts(look, p.roles(), p.dark)['knob']} }}", "knob").get("border-radius")
            if own:
                square.add(look)
            with self.subTest(look=look, palette=p.name):
                sheet = css.gtk3(look, p.roles(), p.dark, "x")
                knob = told(sheet, "switch slider")
                self.assertEqual((knob.get("min-width"), knob.get("min-height"), knob.get("margin")), ("18px", "18px", "4px"))
                self.assertEqual(knob.get("border-radius"), own or "999px", "round, unless the look has a shape of its own")
                self.assertIn("border-radius", told(sheet, "switch"), "the track is round in every style too, or as the look has it")
                self.assertEqual(told(sheet, "switch image").get("color"), "transparent", "no I and O next to the knob")
                self.assertEqual(told(sheet, "checkbutton check, radiobutton radio").get("margin-right"), "6px", "the words do not touch the box")
                self.assertNotIn("switch slider", css.gtk4(look, p.roles(), p.dark, "x"), "GTK 4 has shapes of its own")
        self.assertEqual(square, {"netrunner", "flight", "lava", "redacted", "phosphor"}, "the looks with corners on purpose")

    def test_pictures_survive_the_way_to_firefox(self):
        for look, p in every():
            text = css.firefox(look, p.roles(), p.dark) + css.obsidian(look, p.roles(), p.dark, "Chango")
            self.assertNotIn("alpha(", text)
            for pic in re.findall(r'url\("([^"]*)"\)', text):
                self.assertTrue(pic.startswith("data:image/png;base64,iVBOR"), pic[:60])
            self.assertEqual(text.count("{"), text.count("}"))
            self.assertNotRegex(text, r"https?:|file:", "nothing is fetched")

    def test_the_window_of_linuxricer_answers_for_itself(self):
        """GTK reads a rice's file in this program too. What it says about a kind of widget that is found here is said in ui/style.py as
        well, also for what is only there for a moment: a note under the pointer, a menu, a message."""
        kinds = {"button", "entry", "row", "modelbutton", "contents", "tooltip", "toast", "selection", "check", "slider", "trough", "highlight", "progress", "image"}
        elsewhere = re.compile(r"gridview|columnview|notebook|tabbar|calendar|infobar|actionbar|nautilus|combobox|splitbutton|-sidebar|sidebar|placessidebar|spinbutton|levelbar|radio|treeview")

        def said(text: str) -> dict[str, set[str]]:
            """{kind of widget: what is said about it}; a word like border-top counts as border."""
            found: dict[str, set[str]] = {}
            for where, what in re.findall(r"([^{};]+)\{([^{}]*)\}", re.sub(r"/\*.*?\*/", "", text, flags=re.S)):
                names = {re.sub(r"^(background|margin|padding|outline|border(?=-(?:color|width|style|top|bottom|left|right)))-.*", r"\1", d.split(":")[0].strip())
                         for d in re.sub(r'"[^"]*"', "", what).split(";") if ":" in d}
                for one in re.split(r",(?![^()]*\))", where):
                    kind = re.match(r"[a-z]*", re.split(r"[\s>]+", re.sub(r":not\([^)]*\)", "", one).strip())[-1]).group()
                    if kind in kinds and not elsewhere.search(one):
                        found.setdefault(kind, set()).update(names)
            return found
        here = said(re.search(r'RULES = """(.*?)"""', (HERE.parent / "linuxricer/ui/style.py").read_text(), re.S).group(1))
        c = by_name("Catppuccin Mocha").roles()
        theirs = {f"{k}, {'night' if dark else 'day'}": css.gtk4(k, c, dark, "Inter") for k in DRAWN for dark in (True, False)}
        theirs["theme"] = (gtk.TEMPLATES / "gtk-theme/gtk-4.0/gtk.css").read_text() + gtk.pasteup_css(gtk.pasteup_literals(c))
        theirs["graffiti theme"] = (gtk.TEMPLATES / "wildstyle-theme/gtk-4.0/gtk.css").read_text() + gtk.pasteup_css(gtk.WILDSTYLE_VARS)
        theirs["base"], theirs["colours"] = (gtk.TEMPLATES / "gtk4-base.css").read_text(), gtk.color_layer(c, True) + gtk.picked_css(c)
        left = {}
        for name, text in theirs.items():
            for kind, names in said(text).items():
                for n in names - here.get(kind, set()) - {"color", "text-shadow", "transition"}:  # those are said about everything
                    left.setdefault(f"{kind}: {n}", name)
        self.assertEqual(left, {}, "ui/style.py has no word about these")


class TestPrompts(unittest.TestCase):
    EVIL = "x$(touch${IFS}HACKED)`touch${IFS}HACKED2`%K{red}"

    def setUp(self):
        self.d = Path(tempfile.mkdtemp(prefix="lr-prompt-"))
        self.env = {**os.environ, "HOME": str(self.d), "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null", "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "TERM": "xterm-256color"}
        (self.d / "repo").mkdir()
        if not shutil.which("git"):
            self.skipTest("git not installed")
        subprocess.run(["git", "init", "-q", "-b", self.EVIL, str(self.d / "repo")], check=True, env=self.env)

    def ask(self, shell: list[str], script: str) -> str:
        if not shutil.which(shell[0]):
            self.skipTest(f"{shell[0]} not installed")
        res = subprocess.run([*shell, "-c", f"cd {self.d}/repo\n{script}"], capture_output=True, text=True, env=self.env, timeout=20)
        self.assertEqual(res.stderr, "")
        self.assertEqual([p.name for p in (self.d / "repo").iterdir()], [".git"], "a branch name was run")
        return re.sub(r"\x1b\[[\d;]*m|[\x01\x02]", "", res.stdout)

    SAYS = {"fumetti": ("❯", r"(SBAM|SDENG|CRASH)! 127"), "cartoon": ("(•‿•)", "oops 127"), "anime": ("▶", "つづく… 127"), "shadow": ("☽", "lamp out, 127"),
            "fireworks": ("┈┈┈✺", "fizzled, 127"), "wildstyle": ("➤", "buffed, 127"), "christmas": ("*<|:-)", "lump of coal"), "netrunner": ("▸▸", "BREACH FAILED"),
            "flight": ("GO ▸", "Houston, 127"), "arcane": ("◈", "boom! 127"), "solarpunk": ("❀", "wilted"), "opera": ("≋", "guilty"),
            "blood": ("†", "it clots: 127"), "lava": ("▲", "ERUPTION"), "koi": ("><((°>", "the heron came: 127"), "halloween": ("treat ❯", "BOO!"), "styx": ("Ω", "no coin, no crossing: 127"),
            "cats": ("=^.^=", "knocked it off the table: 127"), "noir": ("▌❯", r"case closed, badly \(127\)"), "redacted": ("█❯", "neither confirm nor deny 127"), "library": ("¶❯", "overdue: 127"),
            "phosphor": ("20 ❯", r"\?ERROR 127"), "clinic": ("-^v-❯", "code blue: 127"), "riot": ("┗━❯", r"pulled the plug \(127\)"), "aquarium": ("><(((°>", r"V\(°,,°\)V it pinched: 127"),
            "balloons": ("◈", "landed in a vineyard: 127")}

    def test_zsh(self):
        for look, p in every():
            with self.subTest(look=look, palette=p.name):
                before, left, right = lines.zsh(look, p.roles(), p.dark, True, "git symbolic-ref --short HEAD 2>/dev/null")
                (self.d / "p.zsh").write_text("setopt prompt_subst\n" + "\n".join(before) + f"\nPROMPT=$'{left}'\nRPROMPT=$'{right}'\nended() {{ return $1 }}\n")
                got = self.ask(["zsh", "-f"], f"source {self.d}/p.zsh; ended 0; print -P -- $PROMPT; ended 127; print -P -- $RPROMPT; ended 0; print -P -- \"[$RPROMPT]\"")
                self.assertIn("~/repo", got)
                self.assertIn(self.EVIL, got)
                self.assertIn(self.SAYS[look][0], got)
                self.assertRegex(got, self.SAYS[look][1])
                self.assertTrue(got.rstrip().endswith("[]"), "nothing at the right after a command that worked")

    def test_bash(self):
        for look, p in every():
            with self.subTest(look=look, palette=p.name):
                (self.d / "p.sh").write_text(lines.bash(look, p.roles(), p.dark, True) + "\nend() { return $1; }\n")
                got = self.ask(["bash", "--norc"], f"source {self.d}/p.sh; source {self.d}/p.sh; echo \"$PROMPT_COMMAND\"; end 0; _lr_prompt; echo \"${{PS1@P}}\"; end 127; _lr_prompt; echo \"${{PS1@P}}\"")
                first, rest = got.split("\n", 1)
                self.assertEqual(first, "_lr_prompt", "sourcing .bashrc twice adds it once")
                self.assertIn(self.EVIL, rest)
                self.assertIn(self.SAYS[look][0], rest)
                self.assertRegex(rest, self.SAYS[look][1])

    def test_the_caption_speaks_italian_only_to_italians(self):
        with mock.patch.dict(os.environ, {"LC_ALL": "it_IT.UTF-8"}):
            self.assertEqual(look.narrator(), "Intanto, in")
        with mock.patch.dict(os.environ, {"LC_ALL": "en_GB.UTF-8"}):
            self.assertEqual(look.narrator(), "Meanwhile, in")

    def test_starship_and_oh_my_posh_files_are_valid(self):
        for look, p in every():
            for nerd in (True, False):
                t = tomllib.loads(lines.starship(look, p.roles(), p.dark, nerd))
                self.assertIn("$path", t["directory"]["format"])
                self.assertIn("$branch", t["git_branch"]["format"])
                self.assertIn("$status", t["status"]["format"])
                for part in (t["character"]["success_symbol"], t["username"]["format"], t["time"]["format"], t["directory"]["format"]):
                    bare = re.sub(r"\\.", "", part)
                    self.assertEqual(re.sub(r"\[[^\[\]()]*\]\([^()]*\)", "", bare), "", part)
                json.dumps(lines.ohmyposh(look, p.roles(), p.dark, nerd))

    def test_tmux_draws_the_fuse_of_the_year(self):
        if not shutil.which("tmux"):
            self.skipTest("tmux not installed")
        p, sock = by_name("New Year"), self.d / "s"
        bar = lines.tmux("fireworks", p.roles(), True, True)
        (self.d / "t.conf").write_text("\n".join(bar) + "\n")

        def t(*a):
            return subprocess.run(["tmux", "-S", str(sock), "-f", "/dev/null", *a], capture_output=True, text=True, env=self.env, timeout=10)
        t("new-session", "-d", "-x", "150", "-y", "5")
        try:
            self.assertEqual(t("source-file", str(self.d / "t.conf")).stderr, "")
            right = next(x for x in bar if "status-right " in x)
            for month, day, year, left, pieces in (("01", "001", "2027", 365, 12), ("12", "365", "2027", 1, 1), ("12", "366", "2028", 1, 1), ("06", "152", "2028", 215, 7)):
                fixed = right.replace("%m", month).replace("%j", day).replace("%Y", year)
                (self.d / "u.conf").write_text(fixed + "\n")
                self.assertEqual(t("source-file", str(self.d / "u.conf")).stderr, "")
                got = re.sub(r"#\[[^\]]*\]", "", t("display", "-p", "#{E:status-right}").stdout)
                if "e|" in got or not got.strip():
                    self.skipTest("this tmux can't count")
                with self.subTest(year=year, day=day):
                    self.assertIn(f"{left} days to {int(year) + 1} {'┈' * pieces}✺", got)
        finally:
            t("kill-server")


class TestWear(unittest.TestCase):
    def test_brackets_in_code(self):
        """B612 Mono draws ( and [ alike at the size of a terminal. Fine on a cockpit display, not in code."""
        for d in ALL:
            self.assertNotEqual(d["fonts"]["mono"], "B612 Mono", d["name"])

    def test_numerals_that_line_up(self):
        """In the old-style ones of Vollkorn and Alegreya Sans, 14:42 on the top bar looks like I4:42."""
        for look, p in every():
            for sheet in (css.shell(look, p.roles(), p.dark), css.gtk4(look, p.roles(), p.dark, "x"), css.gtk3(look, p.roles(), p.dark, "x"), css.waybar(look, p.roles(), p.dark, "x", 13)):
                self.assertIn('"lnum"', sheet)


class TestLetters(unittest.TestCase):
    """What a look draws with in programs that only have letters."""

    def test_each_takes_one_column(self):
        for name in DRAWN:
            own = drawn.LOOKS[name].letters
            with self.subTest(look=name):
                parts = (own.frame, own.keys, own.states, own.here, own.dot, own.scroll, own.folder)
                self.assertEqual([len(x) for x in parts], [8, 3, 5, 1, 1, 2, 1])
                for x in "".join(parts[:-1]):
                    self.assertNotIn(unicodedata.east_asian_width(x), ("W", "F"), f"{x} takes two columns, or is an emoji")
                    self.assertFalse(unicodedata.combining(x) or unicodedata.category(x).startswith(("C", "Z")), repr(x))
                self.assertEqual(unicodedata.category(own.folder), "Co", "a symbol of a Nerd Font")
                self.assertEqual(len(set(own.states)), 5, "five states that can be told apart")

    def test_no_two_looks_have_the_same_folder(self):
        folders = [drawn.LOOKS[x].letters.folder for x in DRAWN]
        self.assertEqual(len(set(folders)), len(folders))


class TestTitleBars(unittest.TestCase):
    """The buttons of a title bar and the symbols on them: no two looks have the same."""

    def test_every_look_has_buttons_of_its_own(self):
        kinds = {i: (k.key.shape, k.key.trim) for i, k in drawn.LOOKS.items()}
        self.assertEqual(len(set(kinds.values())), len(kinds), "two looks share a button")
        for name in ("menu", "search"):
            self.assertEqual(len({symbols.svg(i, name) for i in kinds}), len(kinds), f"two looks write {name} alike")

    def test_the_path_bar_can_be_read(self):
        for i, k in drawn.LOOKS.items():
            for name in (k.home, k.late, *OTHERS):
                p = find(name)
                said, t = drawn.parts(i, p.roles(), p.dark), drawn.tones(i, p.roles(), p.dark)
                rule = re.search(r"headerbar \.nautilus-query-editor \{[^}]*?color: (#[0-9a-f]{6}); \}", keys.gtk4(k.key, said, t))
                with self.subTest(look=i, palette=name):
                    self.assertGreaterEqual(C.contrast(rule.group(1), keys.faces(k.key, said, t)["field"][0]), 4.5)

    def test_a_shape_stays_in_its_box(self):
        for i, k in drawn.LOOKS.items():
            for shape, w in ((k.key.shape, keys.SIZE), (k.key.wide or k.key.shape, 200)):
                with self.subTest(look=i, shape=shape):
                    pts = keys.outline(shape, w, keys.SIZE, 1)
                    self.assertTrue(all(0 <= x <= w and 0 <= y <= keys.SIZE for x, y in pts))
                    if w > keys.SIZE:  # between its ends it is as wide as it has to be: that part gets stretched
                        self.assertFalse([x for x, _y in pts if keys.END + .01 < x < w - keys.END - .01])

    def test_symbols_are_fills_a_program_can_colour(self):
        for i in drawn.LOOKS:
            made = symbols.files(i)
            self.assertIn("symbolic/go-previous-symbolic-rtl.svg", made)
            for name, data in made.items():
                with self.subTest(look=i, symbol=name):
                    doc = xml.dom.minidom.parseString(data)
                    self.assertLessEqual({e.tagName for e in doc.getElementsByTagName("*")}, {"svg", "path"})
                    self.assertNotIn(b"stroke", data)
                    self.assertTrue(doc.getElementsByTagName("path"))
        self.assertIn("symbolic", icons.index("X", "Adwaita").split("Directories=")[1].split("\n")[0].split(","))

    def test_words_and_symbols_can_be_read_on_them(self):
        for i, k in drawn.LOOKS.items():
            for name in (k.home, k.late, *OTHERS):
                p = find(name)
                said, t = drawn.parts(i, p.roles(), p.dark), drawn.tones(i, p.roles(), p.dark)
                faces, ink = keys.faces(k.key, said, t), ""
                for state, part in (("", "button"), ("hover", "button_hover"), ("down", "button_down")):
                    ink = keys._colour(said[part], "color", p.bg) or ink
                    with self.subTest(look=i, palette=name, state=state or "waiting"):
                        self.assertGreaterEqual(C.contrast(ink, faces[state][0]), 3 if name not in OTHERS else 2.9)  # symbols, not text


class TestIcons(unittest.TestCase):
    def test_every_drawing_is_a_plain_picture(self):
        for look in DRAWN:
            made = icons.files(look, find(icons.HOME[look]))
            self.assertGreater(len(made), 40)
            for name, data in made.items():
                with self.subTest(look=look, icon=name):
                    tags = {e.tagName for e in xml.dom.minidom.parseString(data).getElementsByTagName("*")}
                    self.assertLessEqual(tags, {"svg", "g", "path", "circle", "ellipse", "rect", "defs", "clipPath", "linearGradient", "radialGradient", "stop"})
                    self.assertNotRegex(data.decode(), r"href|script|url\((?!#)")
            looks = {data for name, data in made.items()}
            self.assertGreaterEqual(len(looks), 20, "each thing has its own drawing")

    def theme(self, r: Rice, now: str):
        with mock.patch.object(system.D, "current", lambda _env: {"icon_theme": now}), \
                mock.patch.object(system.D, "appearance_actions", lambda _env, rc, parts: [("icons", rc.desktop["icon_theme"], tuple(parts))]):
            plan = M.get("drawn_icons").plan(M.base.Context(r, E.get(), M.get("drawn_icons")))
        kitty = H / ".config/kitty"  # the picture of its window, where kitty is installed: tested in test_desktop.py
        return [a for a in plan.actions if isinstance(a, actions.FileWrite) and a.path.parent != kitty], [a for a in plan.actions if isinstance(a, tuple)]

    def test_your_own_icons_stay_under_them_and_come_back(self):
        files, sets = self.theme(rice("fumetti"), "Papirus")
        self.assertEqual(sets, [("icons", "LinuxRicer-Fumetti", ("icons",))])
        root = H / ".local/share/icons"
        self.assertTrue(all(a.path.is_relative_to(root / "LinuxRicer-Fumetti") for a in files))
        index = files[-1]
        self.assertIn("Inherits=Papirus,Adwaita,hicolor", index.content)
        index.path.parent.mkdir(parents=True, exist_ok=True)
        index.path.write_text(index.content)
        files, sets = self.theme(rice("anime"), "LinuxRicer-Fumetti")
        self.assertIn("Inherits=Papirus,Adwaita,hicolor", files[-1].content, "not one drawn set on top of another")
        self.assertEqual(self.theme(Rice(), "LinuxRicer-Fumetti"), ([], [("icons", "Papirus", ("icons",))]), "a plain rice brings yours back")
        self.assertEqual(self.theme(Rice(), "Papirus"), ([], []), "and leaves them alone when they are there")
        self.assertEqual(system.yours("LinuxRicer-Fumetti"), "Papirus", "the recoloured folders start from yours too")

    def test_what_linuxricer_draws_itself_is_always_here(self):
        for mid, on in (("drawn_icons", True), ("icon_recolor", False), ("cursor_theme_gen", False)):
            self.assertTrue(M.get(mid).detect(E.get()).installed, mid)
            self.assertEqual(M.get(mid).rice_default, on, mid)


class TestScenes(unittest.TestCase):
    def test_the_dice_fall_the_same_everywhere(self):
        roll = dice(7)
        self.assertEqual([round(roll(), 9) for _ in range(3)], [0.011704753, 0.061958258, 0.976907633])

    def test_a_scene_keeps_its_colours_at_home_and_follows_other_palettes(self):
        for style, (_scene, home, late) in scenes.SCENES.items():
            for name in (home, late):
                for col in ("#ffd21f", "#3a1b60", "#15153f", "#120b10", find(name).accent):
                    self.assertEqual(Tint(find(name), name).of(col), col)
            own = find(home)
            grey = by_name("Graphite")
            for i, a in enumerate(("accent", "accent2", "selection")):
                setattr(grey, a, "#777777")
            grey.ansi = ["#777777"] * 16
            h, l, s = C.to_hls(Tint(grey, home).of(own.accent))
            self.assertLess(s, 0.12, style)
            self.assertAlmostEqual(l, C.to_hls(own.accent)[1], delta=0.02)

    def test_no_vignette_and_no_grain_on_a_drawing(self):
        for style, (_scene, home, _late) in scenes.SCENES.items():
            pictures = []
            for paint in (wallgen.draw, scenes.draw):
                surf = cairo.ImageSurface(cairo.FORMAT_RGB24, 96, 60)
                paint(cairo.Context(surf), style, find(home), 96, 60)
                surf.flush()
                pictures.append(bytes(surf.get_data()))
            self.assertEqual(*pictures, style)

    def test_a_scene_is_painted_for_day_and_for_night(self):
        def light(style, name) -> float:
            surf = cairo.ImageSurface(cairo.FORMAT_RGB24, 96, 60)
            scenes.draw(cairo.Context(surf), style, find(name), 96, 60)
            surf.flush()
            d = bytes(surf.get_data())
            return sum(d[1::4]) / len(d[1::4])
        for style, (scene, home, late) in scenes.SCENES.items():
            with self.subTest(style):
                self.assertIn("light", scene.OTHER)
                self.assertTrue(all(C.is_hex(k) and C.is_hex(v) for k, v in scene.OTHER.items() if k != "light"))
                day, night = sorted((home, late), key=lambda n: find(n).dark)
                self.assertGreater(light(style, day), light(style, night) + (10 if style == "fumetti" else 40), "a day is lighter than a night")

    def test_the_picture_of_new_year_has_its_year(self):
        p = by_name("New Year")
        times = {"june": (2026, 6, 1), "december": (2026, 12, 5), "january": (2027, 1, 2)}
        made = {}
        for name, (y, m, d) in times.items():
            with mock.patch.object(scenes.fireworks.time, "localtime", lambda y=y, m=m, d=d: mock.Mock(tm_year=y, tm_mon=m, tm_mday=d)):
                made[name] = wallgen.render("fireworks", p, 160, 100)
        self.assertNotEqual(made["june"], made["december"])
        self.assertEqual(made["december"], made["january"], "2027 is right until the next December")
        self.assertNotEqual(made["june"].read_bytes(), made["december"].read_bytes())


if __name__ == "__main__":
    unittest.main()
