#!/usr/bin/env python3
"""Developer tool: render the tmux status line LinuxRicer generates for presets.

Usage: python3 tools/render_tmux.py OUT.png PRESET [PRESET...]

Uses linuxricer.preview.tmux (throw-away HOME, private tmux server). Nothing on
the machine changes.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from linuxricer.preview import tmux as T  # noqa: E402  (isolates HOME on import)
from linuxricer.core.state import BUILTIN_RICES, obsidian_rices  # noqa: E402

ALL = {d["name"]: d for d in BUILTIN_RICES + obsidian_rices()}
T.paint([(p, ALL[p]) for p in (sys.argv[2:] or ["Mocha Pastel"])], sys.argv[1])
print("saved", sys.argv[1])
