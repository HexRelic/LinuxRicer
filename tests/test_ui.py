"""The real window on a virtual display (Xvfb): from the first start to an undo,
and every control in its place. Skipped without Xvfb or libadwaita."""

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent

# What each place has to offer. A control that goes missing shows up here.
CONTROLS = {
    "header": "LinuxRicer | Look | Apps | Rices | History | Find anything | Settings | More",
    "menu": "Undo the last change | Save a copy of my setup | Go back to the original setup… | Look for apps again | Shortcuts | "
            "Show me around | About LinuxRicer | Quit",
    "counter": "Rename this rice | Compare | Sea Aquarium, on the counter | CyberNetrunner | Scroll back | Scroll on",
    "monitor": "Change wallpaper | Change top bar | Change dock | Change terminal | Change editor | Change files and icons | Compare now and new",
    "colors": "Background | Side panels | Cards | Borders | Text | Quiet text | Accent | Second accent | Cursor | Selection | black | red | "
              "green | yellow | blue | magenta | cyan | white | bright black | bright red | bright green | bright yellow | bright blue | "
              "bright magenta | bright cyan | bright white | Hex value | Hue | Saturation | Lightness | Swap accents | Work out the rest | "
              "Nord | Dracula | This wallpaper | A picture… | Name of these colours | Dark | Light | Open colours… | Save colours…",
    "wallpaper": "Paint another | Use a picture… | Take its colours | How it fills the screen | Layered waves | Mountains | Look again | "
                 "hill.png | Apply only the wallpaper | Nothing | Snow | Fireworks | The login screen too",
    "fonts": "Menus | Documents | Terminal | Titles | Size | Text size everywhere | Hinting | Smooth edges | Install font files… | "
             "Use | Get it | Copy | Install | Apply only the fonts",
    "windows": "Corners | Gaps | Border | Solid | Room inside | Blur what is behind | Shadows | Character | "
               "Symbols in bars and prompts | Title bar buttons | Like the rice | Light | Dark | Match it | Apply only the window style",
    "themes": "Icons | Pointer | Apps | Shell | Borders | Mine | Move Mine to the trash | Install a theme from a file… | Small | Medium | "
              "Large | Huge | Dock icons | Xfce panel icons | Launcher icons | Icons on the desktop | Apply only the sizes | "
              "Apply only the themes | Folders in the accent colour | Copy | Install",
    "themes: trash": "Cancel | Move to trash",
    "apps": "Everything | Desktop | Bars & Launchers | Terminals | Shell & Prompt | Terminal Apps | Editors & Notes | AI Assistants | Browsers & Apps | "
            "GNOME extensions | Flatpak apps | For other desktops | Look for apps again | Change Alacritty | Alacritty gets this rice",
    "apps: one group": "Apply only Terminals",
    "app: missing": "How to install | Gets this rice | Apply only this",
    "app: how to install": "Copy | Install",
    "app": "All apps | Gets this rice | Apply only this | Reset | What will change | Changes | Whole file | Copy | Earlier changes | Undo | "
           "Drawn by the real program",
    "extensions": "Look again | Example dock | Settings of Example dock | Copy | Install",
    "flatpak": "Let all of them read my themes | GTK_THEME | Set | Let it | Reset",
    "flatpak: reset": "Cancel | Reset",
    "rices": "Name, font, wallpaper, character | All | Dark | Light | Character | Take only parts… | Save this look… | Save as a file… | "
             "Open a file… | Sea Aquarium | Delete Mine | Put it on the desk",
    "rices: over the desktop": "Let it snow | Light the fireworks | The login screen too",
    "rices: login": "Not now | Theme it",
    "rices: save": "Name | Save | Cancel",
    "rices: file": "With the wallpaper | Plain text",
    "rices: delete": "Cancel | Delete",
    "parts": "Take parts from | Take colours | Take wallpaper | Take fonts | Take shapes and sizes | Take themes and icons | Take app options | "
             "All rices | Tick the parts you want",
    "history: the original": "Save a copy now | Open the folder with the copies | Go back to the original | Its folder | Files and settings in it",
    "history: a copy": "Go back to this | Use as my original | Keep this one for good | Delete | Its folder | Files and settings in it",
    "history: a change": "Go back to this | Undo only this | Keep this one for good | Delete | Its folder | Files and settings in it",
    "history: Use as my original": "Cancel | Use it",
    "history: Undo only this": "Cancel | Undo it",
    "history: Delete": "Cancel | Delete",
    "settings": "Change colours by day and night | At times I set | With the sun | Day starts | Night starts | Latitude | Longitude | "
                "By day colours | At night colours | Day | Night | Colours of LinuxRicer itself | Like the system | Light | Dark | "
                "From those colours | From my rice | My own | My own accent colour | Small | Round | Very round | Roomy | Compact | On | Off | "
                "Show the bowl on the counter | New | Open | Reload | Open on | Remember the window's size | Hide apps I don't have | "
                "Show me what will change first | With the lines that change | Refresh open apps after applying | "
                "Keep a copy of every file before changing it | Changes to keep | Copy my whole setup when LinuxRicer opens | Copies to keep | "
                "Ask me | Put it back | Leave it | Allow changes outside my own folder | Show the command | Install it, with my password | "
                "Only for me | For everyone here | Get it for me | Ask me first | Keep my own font | Keep a log on this computer | With more detail | Read it | Empty it | Reset settings | "
                "Start fresh | About | Privacy policy | Terms of use | Legal notice | License | Open source credits | Look again",
    "settings: Reset settings": "Cancel | Reset",
    "settings: Start fresh": "Cancel | Start fresh",
    "notice": "Which? | Put back | Keep it",
    "drifts": "Keep them | Put back",
    "tour": "Pick a rice or colours | Wallpaper and fonts | Themes and icons | Apply everywhere",
    "about": "Website | Report a problem | Credits",
    "legal: privacy": "English | Italiano",
    "legal: terms": "English | Italiano",
    "legal: notice": "English | Italiano",
    "find anything": "Find anything | Colours, Look",
    "narrow": "Look | Apps | Rices | History | Find anything | Settings | More | Show the panel",
    "review": "All | None | Not yet | Apply now | Alacritty | Fonts, themes and light or dark | Wallpaper: The glass tunnel",
}
KEYS = {"quit": ["<Control>q"], "preferences": ["<Control>comma"], "search": ["<Control>k", "<Control>f"], "apply-rice": ["<Control>Return"],
        "undo": ["<Control>z"], "refresh": ["F5"]}


def _xvfb() -> tuple[subprocess.Popen, str] | None:
    """A display of our own; Xvfb picks a free number."""
    r, w = os.pipe()
    try:
        p = subprocess.Popen(["Xvfb", "-displayfd", str(w), "-screen", "0", "1280x860x24", "-nolisten", "tcp"], pass_fds=(w,),
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except FileNotFoundError:
        return None
    finally:
        os.close(w)
    with os.fdopen(r) as fh:
        num = fh.readline().strip()
    return (p, f":{num}") if num else None


def _has_adw() -> bool:
    try:
        import gi
        gi.require_version("Adw", "1")
        return True
    except (ImportError, ValueError):
        return False


@unittest.skipUnless(_has_adw(), "libadwaita not installed")
class TestWindow(unittest.TestCase):
    maxDiff = None

    def drive(self, script: str) -> dict:
        got = _xvfb()
        if got is None:
            self.skipTest("Xvfb not installed")
        server, display = got
        try:
            env = {**os.environ, "DISPLAY": display, "GDK_BACKEND": "x11", "GSK_RENDERER": "cairo", "NO_AT_BRIDGE": "1",
                   "GTK_A11Y": "none", "LR_KEEP_DISPLAY": "1", "PYTHONFAULTHANDLER": "1",
                   "MALLOC_PERTURB_": "165"}  # freed memory is overwritten: what still uses it fails here, not on another computer
            res = subprocess.run([sys.executable, str(HERE / script)], env=env, capture_output=True, text=True, timeout=400)
        finally:
            server.terminate()
            server.wait()
        self.assertTrue(res.stdout.strip(), f"it ended with {res.returncode}\n{res.stderr[-2000:]}")
        self.assertNotIn("still has children left", res.stderr, "a container was thrown away with its children in it: use W.Holder")
        out = json.loads(res.stdout.strip().splitlines()[-1])
        self.assertEqual(out["errors"], [], res.stderr[-1500:])
        self.assertNotIn("Traceback", res.stderr)
        self.assertNotIn("CRITICAL", res.stderr)
        return out

    def test_from_the_first_start_to_undo(self):
        out = self.drive("_ui_session.py")
        self.assertTrue(out["original"], "the first start saves the original setup")
        self.assertEqual(out["tried"], ["Sea Aquarium", False, "font_size 11\n", True], "trying a rice changes no file")
        self.assertEqual(out["desktop"], out["was"], "the window still knows what is on the desktop")
        self.assertEqual(out["grub"], [False, True], "the boot menu has no tick for the whole rice")
        self.assertTrue(out["applied"])
        self.assertIn("~/.config/kitty/kitty.conf", out["notice"])
        self.assertTrue(out["repaired"])
        self.assertEqual(out["followed"], "Nord")
        self.assertEqual(out["ticks"], {"kitty": True, "grub": False})
        self.assertIn("include linuxricer.conf", out["nothing yet"])
        self.assertTrue(out["cancelled"])
        self.assertTrue(out["asks for grub"])
        self.assertEqual(out["outside"], [False, [False, False, False], False, [True, True, True]], "a box that can't be ticked yet asks, and then it is ticked")
        self.assertTrue(out["not without asking"])
        self.assertEqual([out["whole"], out["looks"]], ["Sea Aquarium", [True, "Sea Aquarium"]])
        self.assertTrue(out["restored"])
        self.assertTrue(out["after undo"], "after an undo the desktop has the earlier look again")
        self.assertEqual(out["undone"], "font_size 11\n")

    def test_a_rice_gets_its_fonts(self):
        out = self.drive("_ui_fonts.py")
        self.assertEqual(out["at first"], ["DejaVu Sans", "DejaVu Sans", "DejaVu Sans Mono", "P052"], "yours stand in, one that is here is used at once")
        self.assertIn("Getting Cascadia Code, Cinzel and Gelasio…", out["line"])
        self.assertEqual([out["then"], out["size"]], [["Cinzel", "Gelasio", "Cascadia Code", "P052"], 13])
        self.assertEqual(sorted(out["got"]), ["Cascadia Code", "Cinzel", "Gelasio"])
        self.assertEqual(len(out["told"]), 1, "said once, where they come from")
        self.assertEqual(len([t for t in out["toasts"] if "background" in t]), 1, "and not again for the next rice")
        self.assertEqual(out["waits"], [False, "First getting Poppins…"])
        self.assertEqual(out["applied with"], ["Poppins", ["Poppins"]], "what is already here is not downloaded again")
        self.assertEqual(out["changed my mind"], ["Cantarell", "P052", "JetBrains Mono", "P052"])
        self.assertFalse(out["left alone"], "a font of a rice you left again is not downloaded")
        self.assertEqual(out["no connection"], ["Could not get Open Sans: there is no connection to GitHub. Your own font stays."])
        self.assertEqual([out["keeps"], out["again"]], ["Cantarell", "Cabin"])
        self.assertEqual(out["unknown"], ["There is no free copy of Some Font, so your own font stays."])
        self.assertEqual([out["asks"], out["goes on"]], [[["Eight uses Chakra Petch."], []], True])
        self.assertEqual(out["never"], [[], []])
        self.assertEqual(out["by name"], ["Barlow Semi Condensed", ["Barlow Semi Condensed"], "barlow", "barlow"], "the search stays as you typed it")
        self.assertEqual([out["before"], out["after"]], ["Uses the free font Nunito. LinuxRicer gets it for you.", False])

    def test_a_handle_stays_under_the_pointer(self):
        out = self.drive("_ui_drag.py")
        if "skip" in out:
            self.skipTest(out["skip"])
        for name, by, rest in zip(("line", "sun"), (240, 80), out["at rest"]):
            with self.subTest(name):
                back = sum(max(0, one - two) for one, two in zip(out[name], out[name][1:]))
                self.assertLessEqual(back, 8, "it doesn't jump back and forth")  # on a busy computer an old event of the pointer can come after a newer one
                self.assertLessEqual(max(abs(at - 4 * (i + 1)) for i, at in enumerate(out[name])), 24, "close to the pointer, also on a busy computer")
                self.assertAlmostEqual(rest, by, delta=2)
        self.assertGreater(out["strips"][0], 5)
        self.assertLess(out["strips"][1], 0.002, "no seams between the strips")
        self.assertEqual([out["meanwhile"], len(out["saved"])], [[], 1], "written once, when it is let go")
        self.assertEqual([out["quarter"][0], out["quarter"][1]], [0, out["saved"][0]])

    def test_the_rices_stay_where_you_scrolled_them(self):
        """On a computer without the fonts, each one that arrived pulled the row back to the rice you had picked."""
        out = self.drive("_ui_shelf.py")
        if "skip" in out:
            self.skipTest(out["skip"])
        self.assertEqual([out["finds it"], out["clicked"], out["away"]], [True, True, True], "a rice you pick comes into sight, and you can scroll away from it")
        self.assertEqual({k: v for k, v in out["moved"].items() if v}, {}, "nothing moves the row but you")
        self.assertGreater(out["on the way"], 1)
        self.assertEqual(out["looked around"], 600, "its fonts arrived meanwhile")
        self.assertEqual(out["held"], -60, "the wheel wins from a row that is on its way")
        for when in ("made again", "back"):
            self.assertTrue(out[when][0], "the rice on the counter is in sight, not the beginning of the row")
            self.assertGreater(out[when][1], 300)

    def test_a_page_can_be_left_while_it_is_painted(self):
        self.assertEqual(self.drive("_ui_leave.py")["rounds"], 4)

    def test_a_rice_stays_out_of_this_window(self):
        """What it says about GTK programs made the chosen words black on dark, and "Undo" a dark box."""
        out = self.drive("_ui_wall.py")
        self.assertGreater(out["symbols"][0], 60)
        self.assertEqual(out["symbols"][1], [], "GTK doesn't colour these")
        self.assertTrue(out["folder"], "an icon theme that is not installed: Adwaita's")
        self.assertEqual(len(out["sheets"]), 6)
        self.assertTrue(all(n > 1500 for n in out["sheets"].values()), out["sheets"])
        self.assertLessEqual({"tooltip", "toast", "modelbutton", "separator", "entry", "switch"}, set(out["kinds"]), "they were all there to be looked at")
        self.assertEqual(out["looks different"][:12], [], f"{len(out['looks different'])} in all")
        for size, heights in out["rows"].items():
            self.assertEqual(len(set(heights)), 1, f"every colour has a row of the same height, with {size} points too: {heights}")
        for size, height, most in out["notice"]:
            self.assertLessEqual(height, max(most, 60), f"two lines at most, with {size} points")
        self.assertEqual(out["tall"], [])

    def test_every_control_is_in_its_place(self):
        out = self.drive("_ui_controls.py")
        self.assertEqual(sorted(set(out["tall"])), [], "a button stays as high as it asks to be")
        for place, names in CONTROLS.items():
            with self.subTest(place):
                self.assertEqual([n for n in names.split(" | ") if n not in out["places"].get(place, [])], [])
        self.assertEqual({k: out["keys"].get(k) for k in KEYS}, KEYS)
        self.assertEqual(out["sky"], [["Let it snow", "snow", True], ["Light the fireworks", "", False]], "the monitor shows it at once")
        self.assertEqual(out["halves"], [["Fumetti Night", "Fumetti Night", True, 3], ["Fumetti", "Fumetti", False, 3], ["Nordic Calm", False], ["Nordic Calm", True], []])
        self.assertEqual(out["login"], [[False, False, False, False], [True, True, True, False]], "only after a yes, and only the one that is in use")
        self.assertEqual({k: v for k, v in out["options"].items() if v}, {}, "every choice of every app can be changed")
        self.assertGreater(len(out["options"]), 60)
        self.assertEqual(out["blank"], [])
        self.assertEqual({k: v for k, v in out["narrow"].items() if v > 360}, {}, "every page fits in 360 pixels")
        self.assertEqual(out["drawings"], [], "every target has a drawing in ui/screens.py, and no drawing is left over")


BUSY = """
import gc, time
from gi.repository import GLib
from linuxricer.ui import rubbish

rubbish.keep_here()
loop, left, rounds = GLib.MainLoop(), [300], []
gc.callbacks.append(lambda phase, info: phase == "stop" and rounds.append(info["collected"]))

def draw():
    for _ in range(100):
        a = []
        a.append(a)
    time.sleep(0.003)
    left[0] -= 1
    return bool(left[0]) or loop.quit()

GLib.idle_add(draw)
loop.run()
print(len(rounds), sum(rounds))
"""


class TestRubbish(unittest.TestCase):
    def test_garbage_goes_while_a_page_is_painted(self):
        """Not all at once when the page is ready: that stops the window."""
        p = subprocess.run([sys.executable, "-c", BUSY], cwd=HERE.parent, capture_output=True, text=True, timeout=60)
        rounds, gone = map(int, p.stdout.split() or (0, 0))
        self.assertGreaterEqual(rounds, 3, p.stderr)
        self.assertGreater(gone, 5000)


@unittest.skipUnless(_has_adw(), "libadwaita not installed")
class TestNarrowBar(unittest.TestCase):
    def test_the_end_that_fits(self):
        sys.path.insert(0, str(HERE))
        import _isolated  # noqa: F401 - a throw-away HOME
        import gi
        gi.require_version("Gtk", "4.0")
        from linuxricer.ui.drawn import Roomy
        from linuxricer.ui.pen import Gap
        whole, part, nothing = ends = [Gap(50), Gap(20), Gap()]
        bar = Roomy(ends, Gap(60), Gap(grow=1), pad=(0, 5))
        for wide, end in ((200, whole), (120, whole), (119, part), (90, part), (89, nothing), (40, nothing), (200, whole)):
            bar.place(0, 0, wide, 10)
            with self.subTest(wide=wide):
                self.assertIs(bar.kids[-1], end)
                self.assertEqual(end.x + end.w, max(65, wide - 5) if wide > 60 else wide - 5, "it stays at the right")


if __name__ == "__main__":
    unittest.main()
