"""The real window in a process of its own, with a throw-away HOME, for the
scripts test_ui.py starts. Import this first; then call run() with a generator:
each yield waits until its condition holds (or a minute passes: other machines are slower), or so many seconds."""

import ctypes
import gc
import json
import sys
import threading
import time
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _isolated  # noqa: E402,F401 - first: a throw-away HOME, no desktop session

import gi  # noqa: E402

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gio, GLib, Gtk  # noqa: E402

from linuxricer import modules  # noqa: E402
from linuxricer.core import bundled, fonts  # noqa: E402
from linuxricer.engine import planner  # noqa: E402
from linuxricer.modules.base import Detection  # noqa: E402
from linuxricer.ui import widgets as W  # noqa: E402

out: dict = {"errors": [], "toasts": []}
sys.excepthook = lambda *e: out["errors"].append("".join(traceback.format_exception(*e))[-900:])
bundled.install = bundled.Report  # tested in test_core.py; unpacking takes seconds

# The same few fonts on every machine, and downloads that never leave this process
have = [("DejaVu Sans", False), ("DejaVu Sans Mono", True), ("JetBrains Mono", True), ("P052", False)]
got: list = []  # what was downloaded
broken: set = set()  # what can't be
W.families = lambda: sorted(have)


def get(family):
    time.sleep(0.15)
    got.append(family)
    if family in broken:
        raise fonts.FontError("there is no connection to GitHub")
    have.append((family, fonts.catalogue()["fonts"][family]["kind"] == "mono"))


fonts.get = get
_named = W.named


def named(widget, name):
    """What a screen reader calls it can't be read back from GTK, so remember it."""
    widget.lr_name = name
    return _named(widget, name)


W.named = named


WHOLE = (Gtk.Switch, Gtk.Scale, Gtk.Entry, Gtk.SpinButton, Gtk.DropDown, Gtk.ColorDialogButton)
CONTROLS = (Gtk.Button, Gtk.CheckButton, Gtk.MenuButton, *WHOLE)


def pretend(ids) -> None:
    """These apps are on this computer, and no others."""
    planner.installed = lambda _env: {m.id: Detection(True, ["native"]) if m.id in ids else Detection(False) for m in modules.all_modules()}


def inside(root, parts=True):
    """Every widget in ``root``, itself first; ``parts``: also what drop-downs and the like are made of."""
    yield root
    c = root.get_first_child() if parts or not isinstance(root, WHOLE) else None
    while c is not None:
        yield from inside(c, parts)
        c = c.get_next_sibling()


def words(w) -> str:
    """The name of a control, or the text on it."""
    name = getattr(w, "lr_name", "")
    if name:
        return name
    text = " ".join(k.get_text() for k in inside(w) if isinstance(k, Gtk.Label) and k.get_text())
    return text or w.get_tooltip_text() or ""


def controls(root) -> list[str]:
    """The names of everything in ``root`` that is on the screen and can be used."""
    return sorted({words(w) for w in inside(root, False)
                   if w.get_mapped() and (isinstance(w, CONTROLS) or w.get_focusable() and getattr(w, "lr_name", ""))} - {""})


def tall(root) -> list[str]:
    """Buttons with words that are higher than one line of them needs: what is beside them has pulled them up."""
    found = []
    for w in inside(root, False):
        if isinstance(w, Gtk.Button) and w.get_mapped() and w.get_height() and any(isinstance(k, Gtk.Label) for k in inside(w)):
            needs = w.measure(Gtk.Orientation.VERTICAL, w.get_width())[1]
            if w.get_height() > needs + 1:
                found.append(f"{words(w)[:40]} is {w.get_height()} high and needs {needs}")
    return found


def press(root, name: str) -> None:
    """Click the button of this name."""
    for w in inside(root):
        if isinstance(w, Gtk.Button) and words(w) == name:
            w.emit("clicked")
            return
    raise LookupError(f"no button “{name}” among {controls(root)}")


class Pointer:
    """The pointer of the virtual display (XTest). OSError: there is no libXtst."""

    def __init__(self) -> None:
        self.xt, self.xl = ctypes.CDLL("libXtst.so.6"), ctypes.CDLL("libX11.so.6")
        self.xl.XOpenDisplay.restype = ctypes.c_void_p
        self.dpy = ctypes.c_void_p(self.xl.XOpenDisplay(None))

    def move(self, x: float, y: float) -> None:
        self.xt.XTestFakeMotionEvent(self.dpy, 0, round(x), round(y), 0)
        self.xl.XFlush(self.dpy)

    def press(self, down: bool, button: int = 1) -> None:
        self.xt.XTestFakeButtonEvent(self.dpy, button, int(down), 0)
        self.xl.XFlush(self.dpy)

    def click(self, button: int = 1) -> None:
        """4 and 5 are the wheel, up and down."""
        self.press(True, button)
        self.press(False, button)


def _collected(phase: str, _info: dict) -> None:
    """GTK's objects may only be thrown away on the main thread, so that is where garbage is collected."""
    t = threading.current_thread()
    if t is not threading.main_thread() and not out["errors"]:
        out["errors"].append(f"garbage collected in the thread {t.name}: see ui/rubbish.py")


def run(steps) -> None:
    gc.callbacks.append(_collected)
    from linuxricer.ui.app import LinuxRicerApp
    app = LinuxRicerApp()
    app.set_flags(app.get_flags() | Gio.ApplicationFlags.NON_UNIQUE)
    said = app.toast

    def toast(text, *a, **k):
        out["toasts"].append(text)
        return said(text, *a, **k)
    app.toast = toast
    it = steps(app)
    state: dict = {"wait": None, "until": 0.0}

    def tick():
        w, now = state["wait"], time.monotonic()
        done = w() if callable(w) else now >= state["until"]
        if not done and now < state["until"]:
            return True
        if not done or out["errors"]:  # stop at the first problem
            out["errors"].append(f"stopped at line {it.gi_frame.f_lineno if it.gi_frame else '?'}, with {controls(app.window)[:200]}")
            app.quit()
            return False
        try:
            state["wait"] = next(it)
            state["until"] = time.monotonic() + (60 if callable(state["wait"]) else state["wait"])
            return True
        except StopIteration:
            pass
        except Exception:  # noqa: BLE001
            out["errors"].append(traceback.format_exc()[-900:])
        app.quit()
        return False
    GLib.timeout_add(15, tick)
    app.run([])
    print(json.dumps(out))
