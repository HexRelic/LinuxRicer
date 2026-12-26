"""One change at a time, across processes.

The window and the light/dark timer are separate processes that write the
same configs, backups and rice file. Whoever changes something holds the
lock. The kernel drops it when its process ends, however it ends, so a crash
never leaves LinuxRicer locked out.
"""

from __future__ import annotations

import fcntl
import os
import threading
import time
from contextlib import contextmanager
from typing import Iterator

from . import paths

_held = threading.local()


class Busy(RuntimeError):
    """Another LinuxRicer process (or thread) is changing something."""


@contextmanager
def exclusive(what: str, wait: float = 30.0, name: str = "lock") -> Iterator[None]:
    """Hold the lock for the block; ``Busy`` when it isn't free within ``wait``
    seconds. A thread that already holds it goes straight through."""
    depth: dict[str, int] = _held.__dict__.setdefault("depth", {})
    if depth.get(name):
        depth[name] += 1
        try:
            yield
        finally:
            depth[name] -= 1
        return
    paths.APP_STATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd = os.open(paths.APP_STATE / name, os.O_RDWR | os.O_CREAT | os.O_CLOEXEC | os.O_NOFOLLOW, 0o600)
    try:
        end = time.monotonic() + wait
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= end:
                    holder = os.pread(fd, 200, 0).decode("utf-8", "replace").strip()
                    raise Busy(f"LinuxRicer is still busy{f' ({holder})' if holder else ''}. Try again in a moment.") from None
                time.sleep(0.05)
        os.ftruncate(fd, 0)
        os.pwrite(fd, what.encode("utf-8")[:200], 0)
        depth[name] = 1
        try:
            yield
        finally:
            depth[name] = 0
            os.ftruncate(fd, 0)
    finally:
        os.close(fd)  # also releases the lock
