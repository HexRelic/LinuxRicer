"""Safe subprocess execution.

Rules enforced here:
  * argv lists only - never a shell, never string interpolation into a shell;
  * executables are resolved to absolute paths first;
  * every call has a timeout;
  * the environment is inherited (needed for D-Bus / display access) but can
    only be extended with explicit keys.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from .log import log
from .paths import HOME

EXTRA_PATHS = [
    str(HOME / ".local/bin"),
    str(HOME / ".cargo/bin"),
    str(HOME / "go/bin"),
    "/usr/local/bin",
    "/usr/bin",
    "/bin",
    "/usr/games",
    "/snap/bin",
    "/var/lib/flatpak/exports/bin",
    str(HOME / ".local/share/flatpak/exports/bin"),
]


@dataclass
class Result:
    ok: bool
    code: int
    out: str
    err: str

    def __bool__(self) -> bool:  # pragma: no cover - convenience
        return self.ok


@lru_cache(maxsize=256)
def which(name: str) -> str | None:
    if "/" in name:
        p = Path(name).expanduser()
        return str(p) if p.is_file() and os.access(p, os.X_OK) else None
    found = shutil.which(name)
    if found:
        return found
    path = os.pathsep.join(EXTRA_PATHS)
    found = shutil.which(name, path=path)
    if found:
        return found
    # Common tarball installs (e.g. /opt/nvim-linux-x86_64/bin/nvim)
    opt = Path("/opt")
    if opt.is_dir():
        try:
            for d in opt.iterdir():
                cand = d / "bin" / name
                if cand.is_file() and os.access(cand, os.X_OK):
                    return str(cand)
        except OSError:
            pass
    return None


def clear_cache() -> None:
    which.cache_clear()


def run(argv: list[str], timeout: float = 30, env: dict[str, str] | None = None,
        input_text: str | None = None, quiet: bool = False) -> Result:
    if not argv or not isinstance(argv, list) or not all(isinstance(a, str) for a in argv):
        raise ValueError("argv must be a non-empty list of strings")
    exe = which(argv[0])
    if exe is None:
        return Result(False, 127, "", f"{argv[0]}: not found")
    full_env = None
    if env:
        full_env = dict(os.environ)
        full_env.update(env)
    try:
        cp = subprocess.run([exe, *argv[1:]], capture_output=True, text=True, timeout=timeout,
                            env=full_env, input=input_text, check=False, shell=False)
    except subprocess.TimeoutExpired:
        log.warning("timeout: %s", " ".join(argv))
        return Result(False, 124, "", "timed out")
    except OSError as e:
        return Result(False, 126, "", str(e))
    if cp.returncode != 0 and not quiet:
        log.debug("cmd failed (%s): %s :: %s", cp.returncode, " ".join(argv), cp.stderr.strip()[:300])
    return Result(cp.returncode == 0, cp.returncode, cp.stdout, cp.stderr)


def staying(argv: list[str]) -> list[str]:
    """The command that starts a program which goes on running. Without this, run()
    would wait until its time is up: such a program never closes the output it was given."""
    return ["setsid", "-f", "sh", "-c", 'exec "$@" </dev/null >/dev/null 2>&1', "sh", *argv]


def spawn_detached(argv: list[str]) -> bool:
    """Start a GUI program without waiting for it (e.g. opening a folder)."""
    exe = which(argv[0])
    if exe is None:
        return False
    try:
        subprocess.Popen([exe, *argv[1:]], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         stdin=subprocess.DEVNULL, start_new_session=True, shell=False)
        return True
    except OSError:
        return False


def process_running(name: str) -> bool:
    return run(["pgrep", "-x", "-u", str(os.getuid()), name], timeout=5, quiet=True).ok


def my_processes() -> set[str]:
    """Names of this user's running programs (the first 15 characters, as the kernel keeps them)."""
    out, uid = set(), os.getuid()
    for d in Path("/proc").iterdir():
        try:
            if d.name.isdigit() and d.stat().st_uid == uid:
                out.add((d / "comm").read_text().strip())
        except OSError:
            continue  # it ended meanwhile
    return out
