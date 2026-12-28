"""Whatever you pick has to be seen: words, lines, rows, and the rectangle you pull over files."""

import json
import os
import re
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

import _isolated  # noqa: F401 - first: nothing of this may reach the real desktop

from linuxricer import modules as M
from linuxricer.core import actions, ports
from linuxricer.core import color as C
from linuxricer.core import env as E
from linuxricer.core import obsidian_themes as OT
from linuxricer.core.palette import Palette
from linuxricer.core.schemes import BUILTIN, by_name
from linuxricer.core.state import Rice, shipped_rices
from linuxricer.engine import daynight
from linuxricer.modules.editors import _obsidian_picked
from test_ui import _xvfb

HERE = Path(__file__).parent


def palettes() -> dict[str, Palette]:
    """Every palette a rice can have here, with its other half."""
    out = {p.name: p for p in (BUILTIN.values() if isinstance(BUILTIN, dict) else BUILTIN)}
    for d in shipped_rices():
        p = Palette.from_dict(d["palette"])
        for q in (p, daynight.counterpart(p)):
            out.setdefault(q.name, q)
    return out


def files(name: str, target: str) -> dict[str, str]:
    rice = Rice()
    rice.set_palette(by_name(name))
    return {str(a.path): a.content if isinstance(a.content, str) else a.content(None) or "" for a in M.get(target).build(rice, E.get()).actions
            if isinstance(a, actions.FileWrite) and not isinstance(a.content, bytes)}


def text(name: str, target: str, end: str) -> str:
    return next(t for p, t in files(name, target).items() if p.endswith(end))


OFFICIAL = [p.name for p in (BUILTIN.values() if isinstance(BUILTIN, dict) else BUILTIN) if ports.family(p)]


class TestPickedColours(unittest.TestCase):
    def test_selected_words_in_every_palette(self):
        every = palettes()
        self.assertGreater(len(every), 150)
        for name, p in every.items():
            c = p.roles()
            with self.subTest(name):
                self.assertTrue(C.seen(c["selection"], p.bg), f"{c['selection']} on {p.bg}")
                self.assertGreaterEqual(C.contrast(c["sel_fg"], c["selection"]), 4.5)

    def test_the_ground_under_words_that_keep_their_colours(self):
        for name, p in palettes().items():
            tint = p.roles()["sel_tint"]
            with self.subTest(name):
                self.assertTrue(C.contrast(tint, p.bg) >= 1.5 or C._marker(tint, p.bg), f"{tint} on {p.bg}: {C.contrast(tint, p.bg):.2f}")
                self.assertGreaterEqual(C.contrast(p.fg, tint), min(4.4, 0.6 * C.contrast(p.fg, p.bg)))

    def test_a_colour_that_can_be_seen_is_left_alone(self):
        marker = by_name("Fumetti").roles()
        self.assertEqual([marker["selection"], marker["sel_tint"], marker["pick"]], ["#ffd21f"] * 3, "a highlighter on paper")
        self.assertEqual(C.picked("#4a6fb5", "#0b1026", "#f2f5ff", "#c6ff3d"), ("#4a6fb5", "#f2f5ff"))
        self.assertEqual(by_name("Nord").roles()["pick"], by_name("Nord").selection, "drawings keep the colour of the palette")


class TestPickedInPrograms(unittest.TestCase):
    """The last word of each file, because that is the one that counts. Most official themes choose a grey next to the background."""

    def seen(self, ground: str, words: str, bg: str) -> None:
        self.assertTrue(C.seen(C.norm(ground), bg), f"{ground} on {bg}: {C.contrast(ground, bg):.2f}")
        self.assertGreaterEqual(C.contrast(words, ground), 3, f"{words} on {ground}")

    def test_terminals(self):
        for name in [*OFFICIAL, "Wildstyle Night Yard", "Everforest", "Solarized Light"]:
            bg = by_name(name).bg
            with self.subTest(name, app="kitty"):
                said = dict(re.findall(r"^(selection_\w+)\s+(#\w{6})", text(name, "kitty", "linuxricer.conf"), re.M))
                self.seen(said["selection_background"], said["selection_foreground"], bg)
            with self.subTest(name, app="alacritty"):
                t = tomllib.loads(text(name, "alacritty", "linuxricer.toml"))["colors"]
                if "selection" in t:  # without one Alacritty turns the colours around
                    self.seen(t["selection"]["background"], t["selection"]["text"], bg)
            with self.subTest(name, app="xfce_terminal"):
                said = dict(re.findall(r"^(\w+)=(.*)$", text(name, "xfce_terminal", "linuxricer.theme"), re.M))
                self.seen(said["ColorSelectionBackground"], said["ColorSelection"], bg)
            with self.subTest(name, app="tmux"):
                made = files(name, "tmux")
                own = re.findall(r"^setw -g mode-style '?bg=(#\w{6})", text(name, "tmux", "tmux/linuxricer.conf"), re.M)
                theirs = [g for p, t in made.items() if p.endswith(".conf") for g in re.findall(r"^set\S* -\S+ mode-style .*?bg=(#\w{6})", t, re.M)]
                self.assertTrue(C.seen(C.norm((own or theirs)[-1]), bg), (own, theirs))

    def test_editors(self):
        for name in [*OFFICIAL, "Wildstyle Night Yard", "Everforest"]:
            p = by_name(name)
            if not name.startswith("Gruvbox"):  # that one turns the colours of the words around
                for target, end in (("vim", ".vimrc"), ("neovim", "init.lua")):
                    with self.subTest(name, app=target):
                        scheme = "\n".join(t for f, t in files(name, target).items() if f.endswith((end, "colors/linuxricer.vim", "colors/linuxricer.lua")))
                        words, ground = [x for x in re.findall(r"hi Visual guifg=(#\w+) guibg=(#\w+)|hl\('Visual', \{ fg = '(#\w+)', bg = '(#\w+)'", scheme)[-1] if x]
                        self.seen(ground, words, p.bg)
            with self.subTest(name, app="sourceview"):
                line = re.search(r'<style name="selection"[^>]*>', text(name, "sourceview", "gtksourceview-4/styles/linuxricer.xml"))[0]
                self.seen(re.search(r'background="(#\w+)"', line)[1], re.search(r'foreground="(#\w+)"', line)[1], p.bg)
            with self.subTest(name, app="vscode"):
                said = json.loads(text(name, "vscode", "color-theme.json"))["colors"]
                self.seen(said["terminal.selectionBackground"], said["terminal.selectionForeground"], p.bg)
                for key in ("editor.selectionBackground", "list.activeSelectionBackground", "menu.selectionBackground"):
                    self.assertEqual(said[key], p.roles()["sel_tint"], key + " is opaque: a hint of colour is lost")

    def test_rows(self):
        for name in OFFICIAL:
            p = by_name(name)
            tint = p.roles()["sel_tint"]
            with self.subTest(name, app="btop"):
                said = dict(re.findall(r'^theme\[(\w+)\]="(#\w{6})"', text(name, "btop", ".theme"), re.M))
                self.assertGreaterEqual(C.contrast(said["selected_bg"], p.bg), C.contrast(tint, p.bg) - 0.06)
            with self.subTest(name, app="yazi"):
                for part in tomllib.loads(text(name, "yazi", "flavor.toml")).values():
                    for key in ("hovered", "selected"):
                        row = part.get(key) if isinstance(part, dict) else None
                        if isinstance(row, dict) and row.get("bg"):
                            self.assertGreaterEqual(C.contrast(row["bg"], p.bg), min(1.5, C.contrast(tint, p.bg)))

    def test_notes(self):
        for name in ("Starfield Void", "Starfield Bone", "Nord", "Wildstyle Night Yard"):
            css, p = text(name, "joplin", "userchrome.css"), by_name(name)
            with self.subTest(name):
                self.assertIn("--joplin-text-selection-color: var(--sf-navy);", css)
                self.assertRegex(css, r"::selection \{\n  background-color: var\(--sf-navy\)")
                self.assertGreaterEqual(C.contrast(re.search(r"--sf-navy: (#\w{6})", css)[1], p.bg), 2 if p.dark else 1.55)
                for over in (r"\.cm-content", r"\.cm-activeLine"):  # they lie over what the editor paints as selected
                    self.assertRegex(css, r"(?m)^" + over + r" \{\n  background-color: transparent !important;")
        for name in ("Catppuccin Mocha", "Catppuccin Latte"):
            css = next(t for f, t in files(name, "mdpad").items() if f.endswith(".css"))
            self.assertIn(f"--selection-background: {by_name(name).roles()['sel_tint']};", css)

    def test_every_obsidian_theme(self):
        without = []
        for name, e in OT.index().items():
            css, halves = OT.theme_files(name)["theme.css"], [Palette.from_dict(d) for d in e["palettes"].values()]
            more = _obsidian_picked(css, halves)
            if not more:
                without.append(name)
                continue
            with self.subTest(name):
                self.assertEqual(more.count("{"), more.count("}"))
                for p in halves:
                    self.assertIn(f"body.theme-{p.variant} ::selection", more)
                    self.assertIn(f"{{ background-color: {p.roles()['sel_tint']} !important; }}", more)
        self.assertEqual(without, ["Graffiti2"], "says both colours itself: black on yellow")


class TestRectangleOverFiles(unittest.TestCase):
    def test_it_never_hides_them(self):
        """Seen in Thunar: a black box while you pull it over the files, and only when you let go the files you picked."""
        names = {"Wildstyle Graffiti", "Starfield Void", "Starfield Bone", "Christmas Night", "Mocha Pastel", "Nordic Calm", "Fumetti", "Saturday Night"}
        rices, sheets = [d for d in shipped_rices() if d["name"] in names], {}
        self.assertEqual(len(rices), len(names))
        for d in rices:
            for template in ("cybernetrunner", "wildstyle", "starfield"):
                rice = Rice()
                rice.load_dict(d, trusted=True)
                rice.module_opts("gtk_theme")["template"] = template
                sheets[f"{d['name']}-{template}".replace(" ", "")] = next(
                    a.content for a in M.get("gtk_theme").build(rice, E.get()).actions if isinstance(a, actions.FileWrite) and str(a.path).endswith("gtk-3.0/gtk.css"))
        got = _xvfb()
        if got is None:
            self.skipTest("Xvfb not installed")
        server, display = got
        try:
            with tempfile.TemporaryDirectory() as tmp:
                for name, sheet in sheets.items():
                    at = Path(tmp) / "themes" / name / "gtk-3.0"
                    at.mkdir(parents=True)
                    (at / "gtk.css").write_text(sheet, encoding="utf-8")
                env = {**os.environ, "DISPLAY": display, "GDK_BACKEND": "x11", "NO_AT_BRIDGE": "1", "XDG_DATA_HOME": tmp}
                res = subprocess.run([sys.executable, str(HERE / "_picking3.py")], env=env, capture_output=True, text=True, timeout=60)
        finally:
            server.terminate()
            server.wait()
        if "ValueError" in res.stderr:
            self.skipTest("GTK 3 not installed")
        self.assertTrue(res.stdout.strip(), res.stderr[-1500:])
        out = json.loads(res.stdout.strip().splitlines()[-1])
        self.assertEqual(set(out), set(sheets))
        for name, (ground, inside, file, before, edge) in out.items():
            with self.subTest(name):
                self.assertNotEqual(file, inside, "the file under it can still be seen")
                self.assertLess(C.contrast(file, before), 1.9, "and looks much like it did")
                self.assertNotEqual(inside, ground)
                self.assertGreaterEqual(C.contrast(edge, ground), 2.4, "its edge stands out")


if __name__ == "__main__":
    unittest.main()
