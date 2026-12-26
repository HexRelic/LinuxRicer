"""LinuxRicer's own state files (settings, rice, ticks, records): JSON that repairs itself.

Every save is atomic and on disk before it replaces the old file, and keeps
the previous version next to it as ``<name>.bak``. A file that no longer
parses (a full disk, a power cut on a filesystem that reorders writes, a hand
edit gone wrong) is set aside as ``<name>.damaged-<time>`` and the last good
version takes its place, so one broken file never costs you your setup.
"""

from __future__ import annotations

import json
import os
import shutil
import threading
import time
from pathlib import Path
from typing import Any, Callable

from . import fsutil
from .log import log

MAX_BYTES = 8 * 1024 * 1024
_LOCK = threading.Lock()
_NOTICES: list[str] = []


def take_notices() -> list[str]:
    """What was repaired since the last call, in words for the user."""
    with _LOCK:
        out, _NOTICES[:] = list(_NOTICES), []
    return out


def _decode(raw: bytes | None, valid: Callable[[dict], bool] | None = None) -> dict[str, Any] | None:
    if not raw or len(raw) > MAX_BYTES:
        return None
    try:
        data = json.loads(raw.decode("utf-8"))
        return data if isinstance(data, dict) and (valid is None or valid(data)) else None
    except (ValueError, TypeError, KeyError, AttributeError, RecursionError):
        return None


def _backup_of(path: Path) -> Path:
    return path.with_name(path.name + ".bak")


def load(path: Path, valid: Callable[[dict], bool] | None = None, what: str = "") -> dict[str, Any] | None:
    """The file's content, or None when there is none. Damaged files are
    repaired from the last good copy (see the module docstring)."""
    real = Path(os.path.realpath(path))
    try:
        raw = real.read_bytes()
    except OSError:
        return None  # not there, or not readable: nothing to repair
    data = _decode(raw, valid)
    if data is not None:
        return data
    what = what or path.name
    good = _decode(fsutil.read_bytes(_backup_of(real)), valid)
    kept = real.with_name(f"{real.name}.damaged-{time.strftime('%Y%m%d-%H%M%S')}")
    try:
        os.replace(real, kept)
        if good is not None:
            fsutil.write_durable(real, json.dumps(good, indent=2))
    except OSError as e:
        log.error("could not repair %s: %s", real, e)
    msg = (f"{what} was damaged. The last good copy is back" if good is not None
           else f"{what} was damaged and had no good copy, so it starts fresh") + f"; the broken file is kept as {kept.name}."
    log.warning("%s", msg)
    with _LOCK:
        _NOTICES.append(msg)
    return good


def save(path: Path, data: dict[str, Any]) -> None:
    real = Path(os.path.realpath(path))
    real.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    raw = json.dumps(data, indent=2).encode("utf-8")
    old = fsutil.read_bytes(real)
    if old == raw:
        return
    if _decode(old) is not None:  # only a readable file may become the last good copy
        _keep(real)
    fsutil.write_durable(real, raw)


def _keep(real: Path) -> None:
    """Make the current file the last good copy: a second name for the same
    bytes, so there is no moment without the main file."""
    bak = _backup_of(real)
    tmp = bak.with_name(f".{bak.name}.{os.getpid()}-{threading.get_ident()}.lrtmp")
    try:
        try:
            os.link(real, tmp)
        except OSError:  # a filesystem without hard links
            shutil.copyfile(real, tmp)
            os.chmod(tmp, 0o600)
        os.replace(tmp, bak)
    except OSError as e:
        log.warning("no backup copy of %s: %s", real, e)
        fsutil.discard_staged(str(tmp))
