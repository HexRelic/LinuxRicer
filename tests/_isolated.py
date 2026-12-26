"""Import this before linuxricer: it gives the test process a throw-away HOME
and cuts it off from the real desktop session."""

import os
import socket
import sys
import tempfile
from pathlib import Path

# linuxricer.core.paths reads HOME once, when it is imported. Too late here means the tests would write into the real home.
if any(m == "linuxricer" or m.startswith("linuxricer.") for m in sys.modules):
    sys.exit("tests: linuxricer was imported before _isolated, so its paths point at the real home. Stopped before any test ran.")

# Everything the tests make lies in one folder that goes by itself when they are done: /tmp is often kept in memory
_run = tempfile.TemporaryDirectory(prefix="lr-test-", ignore_cleanup_errors=True)
tempfile.tempdir = os.environ["TMPDIR"] = _run.name

TMP_HOME = tempfile.mkdtemp(prefix="home-")
os.environ["HOME"] = TMP_HOME
# Never touch the real desktop session from tests: GSettings goes to memory and
# dconf/xfconf cannot reach the session bus. Unsetting the bus address is not
# enough (clients fall back to $XDG_RUNTIME_DIR/bus), so point both at nothing.
os.environ["GSETTINGS_BACKEND"] = "memory"
os.environ["XDG_RUNTIME_DIR"] = tempfile.mkdtemp(prefix="run-")
os.environ["FLATPAK_SYSTEM_DIR"] = f"{TMP_HOME}/no-flatpak-for-all"  # what this computer has set for everyone is none of a test's business
os.environ["DBUS_SESSION_BUS_ADDRESS"] = f"unix:path={TMP_HOME}/no-such-bus"
for var in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME", "XDG_CACHE_HOME", "ZDOTDIR", "WAYLAND_DISPLAY",
            "FLATPAK_USER_DIR", "BAT_CACHE_PATH"):
    os.environ.pop(var, None)
if not os.environ.get("LR_KEEP_DISPLAY"):  # test_ui.py brings its own virtual display
    os.environ.pop("DISPLAY", None)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

_connect = socket.create_connection


def _only_here(address, *a, **k):
    """No test talks to the internet."""
    if address[0] not in ("127.0.0.1", "localhost"):
        raise OSError(f"a test tried to reach {address[0]}")
    return _connect(address, *a, **k)


socket.create_connection = _only_here

# Not every computer has GDM or btop, and what gets written for them is tested on all of them.
(Path(TMP_HOME) / ".config/btop").mkdir(parents=True)
from linuxricer.modules import login  # noqa: E402

_profile = Path(TMP_HOME) / "gdm-profile"
_profile.write_text("user-db:user\nsystem-db:gdm\n")
login.PROFILES = (*login.PROFILES, _profile)
