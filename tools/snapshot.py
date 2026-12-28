#!/usr/bin/env python3
"""Developer tool: pictures of the running window, one per place.

Usage: python3 tools/snapshot.py OUTDIR [RICE] [WIDTHxHEIGHT]
       python3 tools/snapshot.py --docs      the four pictures of the README

It works in a throw-away HOME, on a made-up computer that has every app, so
nothing of yours is changed or shown. It stays offline: fonts of a rice that this
computer hasn't got are replaced in the pictures. GDK_SCALE=2 makes them twice as sharp.
"""

import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# Before anything of LinuxRicer is imported: no real HOME, no desktop session.
os.environ["HOME"] = tempfile.mkdtemp(prefix="lr-shots-")
os.environ["GSETTINGS_BACKEND"] = "memory"
os.environ["DBUS_SESSION_BUS_ADDRESS"] = "unix:path=/nonexistent"
for var in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME", "XDG_CACHE_HOME"):
    os.environ.pop(var, None)

import gi  # noqa: E402

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("Graphene", "1.0")
from gi.repository import Gio, GLib, Graphene, Gtk  # noqa: E402

from linuxricer import modules as M  # noqa: E402
from linuxricer.core import bundled  # noqa: E402
from linuxricer.core import env as E  # noqa: E402
from linuxricer.core.settings import DEFAULTS  # noqa: E402
from linuxricer.engine import planner  # noqa: E402
from linuxricer.modules.base import Detection  # noqa: E402
from linuxricer.ui import appicons  # noqa: E402
from linuxricer.ui.app import LinuxRicerApp  # noqa: E402

TABS = ("colors", "wallpaper", "fonts", "windows", "themes")
_detect = E.detect


def made_up(*a, **k):
    e = _detect(*a, **k)
    e.distro_id, e.distro_name, e.session, e.desktop, e.desktop_label, e.desktops = "debian", "Debian GNU/Linux", "wayland", "gnome", "GNOME", ["gnome"]
    e.flatpaks = set()
    return e


E.detect = made_up
planner.installed = lambda _env: {m.id: Detection(True, ["native"]) for m in M.all_modules()}
bundled.install = bundled.Report


def picture(win, out: Path) -> None:
    w, h, k = win.get_width(), win.get_height(), win.get_scale_factor()
    snap = Gtk.Snapshot()
    snap.scale(k, k)
    Gtk.WidgetPaintable.new(win).snapshot(snap, w, h)
    node = snap.to_node()
    if node is not None:
        win.get_native().get_renderer().render_texture(node, Graphene.Rect().init(0, 0, w * k, h * k)).save_to_png(str(out))
        print("saved", out, flush=True)


def everything(app, win, out: Path, rice: str):
    """(name, seconds to wait) of every place, after going there."""
    yield "", 3.0  # first the look of this computer is read
    app.choose(app.library.find(rice).data)
    yield "", 3.0
    for tab in TABS:
        win.show_tab(tab)
        yield f"look-{tab}", 1.2
    win.go("apps")
    yield "apps", 1.2
    for m in ("tmux", "kitty", "grub"):
        win.open_app(m)
        yield f"app-{m}", 1.0
    win.close_app()
    for page in ("rices", "history", "settings"):
        win.go(page)
        yield page, 1.2
    app.apply_rice()
    yield "review", 2.5


def docs(app, win, out: Path, rice: str):
    # a drawn rice changes the logos of apps, and those of others have no place in a public picture: only GNOME's own
    appicons.SLOTS = {k: tuple(n for n in v if n.startswith("org.gnome.")) for k, v in appicons.SLOTS.items()}
    appicons.SLOTS |= {"browser": ("org.gnome.Loupe",), "music": ("org.gnome.Calculator",)}
    yield "", 3.0  # first the look of this computer is read
    for k in ("gtk_theme", "icon_theme", "cursor_theme", "shell_theme"):
        app.rice.desktop[k] = ""  # a rice leaves the theme of a computer alone; here every window wears the rice
    app.engine.targets.set({M.get("sky"): True})  # let it snow
    app.choose(app.library.find("Christmas Night").data)
    app.engine.looks.set(app.library.find("Rosé Dawn").data)
    yield "screenshot-look", 5.0
    app.engine.targets.set({M.get("sky"): False})
    app.engine.looks.set(app.library.find("Sea Aquarium").data)
    app.choose(app.library.find("Arcane Rift Day").data)
    yield "", 4.0
    win.compare()
    yield "screenshot-compare", 2.0
    win.compare()
    app.choose(app.library.find("Christmas Night").data)
    win.go("apps")
    yield "screenshot-apps", 4.0
    app.choose(app.library.find("Sea Aquarium").data)
    app.engine.looks.set(app.rice.to_dict())
    win.go("rices")
    yield "screenshot-rices", 4.0


def main() -> None:
    args = sys.argv[1:]
    for_docs = args[:1] == ["--docs"]
    out = ROOT / "docs/assets" if for_docs else Path(args[0] if args else "/tmp/lrsnap")
    rice = args[1] if len(args) > 1 else "Sea Aquarium"
    w, h = (int(x) for x in (args[2] if len(args) > 2 else "1280x830").split("x"))
    out.mkdir(parents=True, exist_ok=True)
    DEFAULTS.update(window_width=w, window_height=h, snapshot_on_start=False, get_fonts="off")
    app = LinuxRicerApp()
    app.set_flags(app.get_flags() | Gio.ApplicationFlags.NON_UNIQUE)
    app.toast = lambda *_a, **_k: None
    state = {"it": None, "name": "", "until": 0.0}

    def tick() -> bool:
        win = app.window
        if win is None or not app.env_ready or time.monotonic() < state["until"]:
            return True
        if state["it"] is None:
            state["it"] = (docs if for_docs else everything)(app, win, out, rice)
        elif state["name"]:
            picture(win, out / f"{state['name']}.png")
        try:
            state["name"], wait = next(state["it"])
        except StopIteration:
            app.quit()
            return False
        state["until"] = time.monotonic() + wait
        return True
    GLib.timeout_add(50, tick)
    app.run([])


if __name__ == "__main__":
    main()
