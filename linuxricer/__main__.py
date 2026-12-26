"""Entry point: python3 -m linuxricer"""

import os
import sys
from pathlib import Path


def _check() -> str | None:
    if os.geteuid() == 0:
        return "LinuxRicer must not be run as root. It only changes your own user's settings."
    try:
        import gi
        gi.require_version("Gtk", "4.0")
        gi.require_version("Adw", "1")
        from gi.repository import Adw, Gtk
    except (ImportError, ValueError) as e:
        return (f"Missing GTK4/libadwaita Python bindings ({e}).\n"
                "Debian/Ubuntu/Mint: sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 python3-cairo librsvg2-common\n"
                "Arch: sudo pacman -S python-gobject gtk4 libadwaita python-cairo librsvg")
    if (Adw.get_major_version(), Adw.get_minor_version()) < (1, 5):
        return (f"LinuxRicer needs libadwaita 1.5 or newer (found {Adw.get_major_version()}.{Adw.get_minor_version()}). "
                "Debian 13, Ubuntu 24.04, Linux Mint 22, Fedora 40 and Arch all qualify.")
    if (Gtk.get_major_version(), Gtk.get_minor_version()) < (4, 14):
        return "LinuxRicer needs GTK 4.14 or newer."
    return None


def _without_gpu() -> None:
    """GTK draws with Vulkan or OpenGL even where a processor has to play the graphics card (a virtual
    machine). Its plain renderer is half again as fast there, and idles at half the cost."""
    if not any(Path("/dev/dri").glob("renderD*")) and not Path("/dev/nvidia0").exists():
        os.environ.setdefault("GSK_RENDERER", "cairo")


USAGE = """usage: linuxricer [--check | --repair | --mode light|dark | --daynight | --version | --help]

  (no option)        open the app
  --check            list what is no longer as you applied it (exit status 1 if anything)
  --repair           put those things back; one undo in the app takes it back
  --mode light|dark  switch the rice to its light or dark palette now, without the window
  --daynight         what the light/dark timer runs: switch only if day turned into night or back
  --version          print the version
"""


def _check_applied(repair: bool) -> int:
    if os.geteuid() == 0:
        return 1
    from .core import env as E
    from .engine.session import Engine
    engine, env = Engine(), E.detect()
    for r in engine.recover(interactive=False):
        if not r.unchanged:
            print(f"“{r.txn.title}” was interrupted: {'finished' if r.finished else 'taken back'}.")
    drifts = engine.check(env)
    if drifts is None:
        print("LinuxRicer is busy changing something. Try again in a moment.", file=sys.stderr)
        return 1
    for d in drifts:
        print(d.text)
    if not drifts:
        print("Everything is as you applied it." if any(engine.record.d[k] for k in ("files", "settings"))
              else "Nothing to compare with yet: LinuxRicer keeps a record from the next apply on.")
        return 0
    if not repair:
        return 1
    try:
        out = engine.repair(drifts, env)
    except RuntimeError as e:  # busy, or no room on the disk
        print(e, file=sys.stderr)
        return 1
    for w in out.result.warnings if out else ():
        print(w, file=sys.stderr)
    left = engine.check(env) or []
    print(f"Put back {len(drifts) - len(left)} of {len(drifts)}.")
    return 1 if left else 0


def main() -> int:
    if "--version" in sys.argv[1:]:
        from . import VERSION
        print(f"linuxricer {VERSION}")
        return 0
    if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]:
        print(USAGE, end="")
        return 0
    if "--check" in sys.argv[1:] or "--repair" in sys.argv[1:]:
        return _check_applied("--repair" in sys.argv[1:])
    if "--daynight" in sys.argv[1:] or "--mode" in sys.argv[1:]:
        # headless: run by the systemd user timer (or by hand: --mode light|dark)
        if os.geteuid() == 0:
            return 1
        from .engine import daynight
        if "--mode" in sys.argv:
            i = sys.argv.index("--mode")
            mode = sys.argv[i + 1] if i + 1 < len(sys.argv) else ""
            if mode not in ("light", "dark"):
                print("usage: linuxricer --mode light|dark", file=sys.stderr)
                return 2
            try:
                out = daynight.apply_mode(mode)
            except RuntimeError as e:  # busy, or no room on the disk
                print(e, file=sys.stderr)
                return 1
            return 0 if out is not None and out.result.ok else 1
        return daynight.run_scheduled()
    _without_gpu()
    err = _check()
    if err:
        print(err, file=sys.stderr)
        return 1
    from .ui.app import main as run
    return run()


if __name__ == "__main__":
    sys.exit(main())
