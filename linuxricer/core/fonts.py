"""The fonts a rice asks for, on a computer that doesn't have them.

``look()`` answers what to use for a font: the font itself or one that looks
like it if it is installed, else a free one LinuxRicer can get. ``get()``
downloads one.

  * Only the families in ``data/fonts.json``. A rice names a font, never an
    address, so a rice from a stranger can't make LinuxRicer fetch anything else.
  * Every file is pinned to a commit, a size and a SHA-256
    (``tools/pin_fonts.py``). What doesn't match is thrown away unread.
  * The request says nothing about you or your computer: no cookies, no
    version, no system. GitHub sees an address asking for a file, as with any
    download. Redirects are refused.
  * A family appears in ``~/.local/share/fonts/LinuxRicer`` with one rename,
    complete and with its licence. Nothing in it is run.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import ssl
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from . import fsutil, paths, runner
from .log import log

FOLDER = paths.DATA / "fonts" / "LinuxRicer"
HOST = "https://raw.githubusercontent.com/"
SILENCE = 15  # seconds without a byte
LONGEST = 120  # seconds for one file


class FontError(Exception):
    """Why a font could not be fetched, in words for the person using the app."""


@dataclass(frozen=True)
class Found:
    name: str
    get: bool  # it has to be downloaded first


@lru_cache(maxsize=1)
def catalogue() -> dict[str, Any]:
    return json.loads((paths.DATA_ROOT / "fonts.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _names() -> tuple[dict[str, str], dict[str, list[str]]]:
    data = catalogue()
    return {n.lower(): n for n in data["fonts"]}, {n.lower(): like for n, like in data["like"].items()}


def free(family: str) -> str | None:
    """The font as the list spells it, if LinuxRicer can get it."""
    return _names()[0].get(family.lower())


def search(text: str, mono: bool = False) -> list[str]:
    """Families in the list with this in their name."""
    text = text.strip().lower()
    return [n for n, f in catalogue()["fonts"].items() if text and text in n.lower() and (f["kind"] == "mono" or not mono)]


def megabytes(family: str) -> float:
    return sum(f["size"] for f in catalogue()["fonts"][family]["files"]) / 1e6


def look(family: str, have: set[str]) -> Found | None:
    """What to use for this font. ``have``: the installed families, in small letters."""
    like = _names()[1].get(family.lower(), [])
    for name in (family, *like):
        if name.lower() in have:
            return Found(name, False)
    for name in (family, *like):
        if free(name):
            return Found(free(name), True)
    return None


# ------------------------------------------------------------------ download
class _Stay(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_a, **_k):
        return None  # an address that sends us elsewhere is an error


def _open(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": "LinuxRicer"})
    return urllib.request.build_opener(_Stay).open(req, timeout=SILENCE)


def _download(url: str, size: int, sha256: str) -> bytes:
    name = urllib.parse.unquote(url.rsplit("/", 1)[-1])
    if not url.startswith(HOST):
        raise FontError(f"{name} is not in a place LinuxRicer trusts")
    start, data = time.monotonic(), bytearray()
    try:
        with _open(url) as r:
            while len(data) <= size and (chunk := r.read(65536)):
                data += chunk
                if time.monotonic() - start > LONGEST:
                    raise TimeoutError
    except urllib.error.HTTPError as e:
        raise FontError(f"GitHub answered with error {e.code}") from e
    except TimeoutError as e:
        raise FontError("the connection is too slow") from e
    except (OSError, urllib.error.URLError) as e:
        why = getattr(e, "reason", e)
        log.info("font %s: %s", name, why)
        if isinstance(why, ssl.SSLError):
            raise FontError("the connection to GitHub is not secure") from e
        raise FontError("the connection is too slow" if isinstance(why, TimeoutError) else "there is no connection to GitHub") from e
    if len(data) != size or hashlib.sha256(data).hexdigest() != sha256:
        raise FontError(f"{name} is not the file it should be, so it was thrown away")
    return bytes(data)


def get(family: str) -> Path:
    """Download a family from the list into your own font folder. Returns its folder."""
    entry = catalogue()["fonts"][family]
    repo = catalogue()["repos"][entry["repo"]]

    def one(f: dict[str, Any]) -> tuple[str, bytes]:
        return Path(f["path"]).name, _download(f"{repo['raw']}{repo['commit']}/{urllib.parse.quote(f['path'])}", f["size"], f["sha256"])
    with ThreadPoolExecutor(4) as pool:
        files = list(pool.map(one, entry["files"]))
    dest = FOLDER / family
    try:
        _place(files, dest)
    except (OSError, fsutil.UnsafePath) as e:
        raise FontError(f"it could not be saved: {e}") from e
    runner.run(["fc-cache", str(dest)], timeout=60, quiet=True)
    log.info("font %s: %d files from %s", family, len(files), repo["page"])
    return dest


def _place(files: list[tuple[str, bytes]], dest: Path) -> None:
    dest = fsutil.real_target(dest)  # never outside your home, whatever is a link
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.is_dir():  # it lost a file, or there is a newer version
        for name, data in files:
            fsutil.atomic_write(dest / name, data, 0o644)
        return
    tmp = Path(tempfile.mkdtemp(prefix=".lr-", dir=dest.parent))  # hidden: fontconfig doesn't look into it
    try:
        for name, data in files:
            (tmp / name).write_bytes(data)
            os.chmod(tmp / name, 0o644)
        os.chmod(tmp, 0o755)
        fsutil.fsync_all([*(tmp / name for name, _d in files), tmp])
        os.rename(tmp, dest)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
