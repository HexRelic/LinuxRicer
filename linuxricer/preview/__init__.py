"""Real previews: the actual tmux status line, zsh prompt and GTK3 windows for a rice.

Each kind runs in its own short-lived process (``python3 -m linuxricer.preview.<kind>``)
with a throw-away HOME, GSettings in memory and no session bus, so building a
preview can never touch the real desktop. Your fonts folder is linked in
read-only so Nerd Font glyphs render.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

KINDS = ("tmux", "prompt", "gtk3")


def render(kind: str, rice: dict, out: Path, extra: str = "", timeout: float = 40) -> bool:
    if kind not in KINDS:
        return False
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
        json.dump(rice, fh)
        src = fh.name
    env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parent.parent.parent))
    try:
        res = subprocess.run([sys.executable, "-P", "-m", f"linuxricer.preview.{kind}", str(out), src, extra],
                             env=env, capture_output=True, text=True, timeout=timeout)
        return res.returncode == 0 and out.is_file()
    except (OSError, subprocess.TimeoutExpired):
        return False
    finally:
        os.unlink(src)
