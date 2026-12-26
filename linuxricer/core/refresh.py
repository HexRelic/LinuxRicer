"""Makes programs that are already open show the theme that was just written.

A desktop reloads a theme when its *name* changes. Those LinuxRicer makes keep
their names, so with the second rice nothing would happen: windows, icons, the
top bar would go on with the rice before. This runs as one of the last steps of
an apply or an undo, once for each kind of theme whose files changed:

  gtk, icons, shell   the name is set to another theme for a moment, and back
  files               GTK 4 programs read their colours only when they start. GNOME's
                      Files is the one that is always open, so it is started again
                      with the same folders, unless it is copying something
  frames              the title bars GNOME puts on X11 programs (most AppImages) are
                      drawn by a small GTK 4 program of its own, with the same habit

  openbar             Open Bar takes over new colours when its switch for that is turned

    python3 refresh.py gtk|icons|shell|files|frames|openbar
"""

from __future__ import annotations

import ctypes
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

if __package__ in (None, ""):
    sys.path[0] = str(Path(__file__).resolve().parents[2])

from linuxricer.core import dsettings, runner  # noqa: E402
from linuxricer.core.actions import Command  # noqa: E402

OURS = "LinuxRicer"
BLINK = 0.15  # seconds: shorter, and the two changes could be taken for none
# (schema, key, another theme that is always there)
SCHEMAS = {
    "gtk": [("org.gnome.desktop.interface", "gtk-theme", "Adwaita"), ("org.cinnamon.desktop.interface", "gtk-theme", "Adwaita"),
            ("org.mate.interface", "gtk-theme", "Adwaita")],
    "icons": [("org.gnome.desktop.interface", "icon-theme", "Adwaita"), ("org.cinnamon.desktop.interface", "icon-theme", "Adwaita"),
              ("org.mate.interface", "icon-theme", "Adwaita")],
    "shell": [("org.cinnamon.theme", "name", "cinnamon")],
}
DCONF = {"shell": [("/org/gnome/shell/extensions/user-theme/name", "")]}
XFCONF = {"gtk": [("xsettings", "/Net/ThemeName", "Adwaita"), ("xfwm4", "/general/theme", "Default")],
          "icons": [("xsettings", "/Net/IconThemeName", "Adwaita")]}
LABELS = {"gtk": "Show the new theme in open windows", "icons": "Show the new icons", "shell": "Show the new top bar and menus",
          "files": "Open Files again, with the same folders", "frames": "Draw the title bars of X11 programs again",
          "openbar": "Show the new top bar"}
OPENBAR = "/org/gnome/shell/extensions/openbar/trigger-reload"
FRAMES = "mutter-x11-frames"
NAUTILUS, NAUTILUS_PATH = "org.gnome.Nautilus", "/org/gnome/Nautilus"


def command(kind: str, *paths) -> Command:
    """The step for a plan. It only runs when one of these files changed."""
    return Command([sys.executable, str(Path(__file__)), kind], LABELS[kind], optional=True, only_if_changed=paths)


def blink(kind: str) -> None:
    """Only where a theme of ours is in use: another one didn't change."""
    now = dsettings.gsettings_read([(s, k, None, None) for s, k, _o in SCHEMAS[kind]])
    gs = [(s, k, o, v) for (s, k, o), v in zip(SCHEMAS[kind], now) if v and v.strip("'").startswith(OURS)]
    keys = DCONF.get(kind, [])
    live = dsettings.dconf_read_all([k for k, _o in keys]) if keys else {}
    dc = [(k, o, live[k]) for k, o in keys if (live.get(k) or "").strip("'").startswith(OURS)]
    xf = []
    if runner.which("xfconf-query"):
        for channel, prop, other in XFCONF.get(kind, []):
            v = runner.run(["xfconf-query", "-c", channel, "-p", prop], timeout=5, quiet=True).out.strip()
            if v.startswith(OURS):
                xf.append((channel, prop, other, v))
    if not (gs or dc or xf):
        return

    def put(other: bool) -> None:
        if gs:
            dsettings.gsettings_write([(s, k, None, None, f"'{o}'" if other else v) for s, k, o, v in gs])
        if dc:
            dsettings.dconf_write([(k, f"'{o}'" if other else v) for k, o, v in dc])
        for channel, prop, o, v in xf:
            runner.run(["xfconf-query", "-c", channel, "-p", prop, "-s", o if other else v], timeout=5, quiet=True)
    for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(s, signal.SIG_IGN)  # not between the two
    try:
        put(True)
        time.sleep(BLINK)
    finally:
        put(False)


class Files:
    """GNOME's Files, over the session bus."""

    def __init__(self) -> None:
        from gi.repository import Gio, GLib
        self.Gio, self.GLib = Gio, GLib
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION)

    def call(self, dest: str, path: str, iface: str, method: str, args=None):
        flags = self.Gio.DBusCallFlags.NO_AUTO_START
        return self.bus.call_sync(dest, path, iface, method, args, None, flags, 4000).unpack()

    def runs(self) -> bool:
        return self.call("org.freedesktop.DBus", "/", "org.freedesktop.DBus", "NameHasOwner", self.GLib.Variant("(s)", (NAUTILUS,)))[0]

    def windows(self) -> list[list[str]]:
        """The folders in each window, one per tab."""
        v = self.call("org.freedesktop.FileManager1", "/org/freedesktop/FileManager1", "org.freedesktop.DBus.Properties", "Get",
                      self.GLib.Variant("(ss)", ("org.freedesktop.FileManager1", "OpenWindowsWithLocations")))[0]
        return [list(v[k]) for k in sorted(v) if v[k]]

    def busy(self) -> bool:
        """It asks the session not to end while it copies, moves or deletes."""
        try:
            paths = self.call("org.gnome.SessionManager", "/org/gnome/SessionManager", "org.gnome.SessionManager", "GetInhibitors")[0]
            return any(self.call("org.gnome.SessionManager", p, "org.gnome.SessionManager.Inhibitor", "GetAppId")[0].startswith(NAUTILUS) for p in paths)
        except self.GLib.Error:
            return False  # no such service, or that one has just ended

    def _gone(self, seconds: float) -> bool:
        end = time.monotonic() + seconds
        while self.runs():
            if time.monotonic() > end:
                return False
            time.sleep(0.1)
        return True

    def _windows_left(self) -> bool:
        try:
            return bool(self.windows())
        except self.GLib.Error:
            return not self._gone(0)  # it is just going

    def restart(self) -> str:
        """Returns something to tell the user, or nothing."""
        if not self.runs():
            return ""
        try:
            open_now = self.windows()
        except self.GLib.Error:
            return "Close Files and open it again to see the theme there."  # a version that doesn't tell
        if self.busy():
            return "Files is busy. Close it and open it again when it is done, to see the theme there."
        pid = self.call("org.freedesktop.DBus", "/", "org.freedesktop.DBus", "GetConnectionUnixProcessID", self.GLib.Variant("(s)", (NAUTILUS,)))[0]
        self.call(NAUTILUS, NAUTILUS_PATH, "org.gtk.Actions", "Activate", self.GLib.Variant("(sava{sv})", ("quit", [], {})))
        if not self._gone(1.5):  # its windows are closed, but the program waits ten seconds for the next one
            if self._windows_left() or self.busy():
                return "Files didn't close. Close it and open it again to see the theme there."
            os.kill(pid, signal.SIGTERM)
            if not self._gone(3):
                return "Files didn't close. Close it and open it again to see the theme there."
        for tabs in open_now:
            for i, uri in enumerate(tabs[:12]):
                subprocess.Popen(["nautilus", *(["--new-window"] if i == 0 else []), uri], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL, start_new_session=True)
                time.sleep(0.4)
        return ""


class X11Windows:
    """Where the windows of X11 programs are. A new title bar moves them a little, so they are put back."""

    def __init__(self) -> None:
        x = self.x = ctypes.CDLL("libX11.so.6")
        x.XOpenDisplay.restype = ctypes.c_void_p
        x.XOpenDisplay.argtypes = [ctypes.c_char_p]
        x.XDefaultRootWindow.restype = ctypes.c_ulong
        x.XInternAtom.restype = ctypes.c_ulong
        self.handler = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p)(lambda _d, _e: 0)
        x.XSetErrorHandler(self.handler)  # a window can close at any moment: that must not end this program
        display = x.XOpenDisplay(None)
        if not display:
            raise OSError("no X11 display")
        self.d = ctypes.c_void_p(display)
        self.root = ctypes.c_ulong(x.XDefaultRootWindow(self.d))

    def atom(self, name: str) -> ctypes.c_ulong:
        return ctypes.c_ulong(self.x.XInternAtom(self.d, name.encode(), 0))

    def values(self, window: int, name: str) -> list[int]:
        kind, form, n, rest, data = ctypes.c_ulong(), ctypes.c_int(), ctypes.c_ulong(), ctypes.c_ulong(), ctypes.POINTER(ctypes.c_ulong)()
        bad = self.x.XGetWindowProperty(self.d, ctypes.c_ulong(window), self.atom(name), ctypes.c_long(0), ctypes.c_long(1024), 0, ctypes.c_ulong(0),
                                        ctypes.byref(kind), ctypes.byref(form), ctypes.byref(n), ctypes.byref(rest), ctypes.byref(data))
        if bad or not data:
            return []
        out = [data[i] for i in range(n.value)] if form.value == 32 else []
        self.x.XFree(data)
        return out

    def places(self) -> dict[int, tuple[int, int]]:
        full = {self.atom(f"_NET_WM_STATE_{s}").value for s in ("MAXIMIZED_VERT", "MAXIMIZED_HORZ", "FULLSCREEN", "HIDDEN")}
        out = {}
        for w in self.values(self.root.value, "_NET_CLIENT_LIST"):
            if full & set(self.values(w, "_NET_WM_STATE")):
                continue  # these stay where they are by themselves
            x, y, child = ctypes.c_int(), ctypes.c_int(), ctypes.c_ulong()
            if self.x.XTranslateCoordinates(self.d, ctypes.c_ulong(w), self.root, 0, 0, ctypes.byref(x), ctypes.byref(y), ctypes.byref(child)):
                out[w] = (x.value, y.value)
        return out

    def move(self, window: int, x: int, y: int) -> None:
        """Asks the window manager. The place is that of what is inside the frame."""
        class Message(ctypes.Structure):
            _fields_ = [("type", ctypes.c_int), ("serial", ctypes.c_ulong), ("send_event", ctypes.c_int), ("display", ctypes.c_void_p), ("window", ctypes.c_ulong),
                        ("message_type", ctypes.c_ulong), ("format", ctypes.c_int), ("data", ctypes.c_long * 5), ("room", ctypes.c_long * 24)]
        m = Message(33, 0, 1, self.d, window, self.atom("_NET_MOVERESIZE_WINDOW").value, 32)
        m.data[:] = [10 | 1 << 8 | 1 << 9 | 2 << 12, x, y, 0, 0]  # as it is, x, y, on behalf of the user
        self.x.XSendEvent(self.d, self.root, 0, ctypes.c_long(1 << 19 | 1 << 20), ctypes.byref(m))
        self.x.XFlush(self.d)


def frame_programs() -> dict[int, str]:
    """{process: program} of the title bar painter of this user."""
    out = {}
    for d in Path("/proc").glob("[0-9]*"):
        try:
            if d.stat().st_uid == os.getuid() and Path(exe := os.readlink(d / "exe")).name == FRAMES:
                out[int(d.name)] = exe
        except OSError:
            continue  # it has ended, or isn't ours to read
    return out


def frames(wait: float = 4.0) -> str:
    """Returns something to tell the user, or nothing."""
    old = frame_programs()
    if not old:
        return ""
    try:
        windows = X11Windows()
        before = windows.places()
    except (OSError, AttributeError):
        windows, before = None, {}
    for pid in old:
        try:
            os.kill(pid, signal.SIGHUP)  # the shell starts it again after this one; after TERM it wouldn't
        except ProcessLookupError:
            pass
    end = time.monotonic() + wait
    while time.monotonic() < end and not (set(frame_programs()) - set(old)):
        time.sleep(0.1)
    if not frame_programs():  # better one of ours than windows without a title bar
        subprocess.Popen([next(iter(old.values()))], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        time.sleep(1)
        if not frame_programs():
            return "The title bars of X11 programs come back when you log in again."
    if windows and before:
        time.sleep(0.8)  # the new frames
        for w, (x, y) in windows.places().items():
            if w in before and before[w] != (x, y):
                windows.move(w, *before[w])
    return ""


def main(argv: list[str]) -> int:
    kind = argv[0] if argv else ""
    if kind in SCHEMAS:
        blink(kind)
    elif kind == "openbar":
        now = dsettings.dconf_read_all([OPENBAR]).get(OPENBAR)
        dsettings.dconf_write([(OPENBAR, "false" if now == "true" else "true")])
    elif kind in ("files", "frames"):
        said = Files().restart() if kind == "files" else frames()
        if said:
            print(said, file=sys.stderr)
            return 1
    else:
        print(__doc__, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
