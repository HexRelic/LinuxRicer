"""Isolate a preview process. Import this before anything from linuxricer.core."""

import json
import os
import sys
import tempfile

REAL_HOME = os.path.expanduser("~")
_home = tempfile.TemporaryDirectory(prefix="lr-preview-", ignore_cleanup_errors=True)  # goes by itself at the end
HOME = _home.name
os.environ.update(HOME=HOME, GSETTINGS_BACKEND="memory")
os.environ.pop("DBUS_SESSION_BUS_ADDRESS", None)
for _v in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME", "XDG_CACHE_HOME", "TMUX"):
    os.environ.pop(_v, None)
_fonts = os.path.join(REAL_HOME, ".local", "share", "fonts")
if os.path.isdir(_fonts):  # read-only link so Nerd Font glyphs render
    os.makedirs(os.path.join(HOME, ".local", "share"), exist_ok=True)
    os.symlink(_fonts, os.path.join(HOME, ".local", "share", "fonts"))


def args():
    out, src = sys.argv[1], sys.argv[2]
    extra = sys.argv[3] if len(sys.argv) > 3 else ""
    with open(src, encoding="utf-8") as fh:
        rice = json.load(fh)
    return out, rice, extra
