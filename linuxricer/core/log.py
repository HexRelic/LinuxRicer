"""Local-only logging. Nothing is ever transmitted anywhere."""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler

from . import paths

log = logging.getLogger("linuxricer")
_file_handler: logging.Handler | None = None


def setup(enable_file: bool = True, debug: bool = False) -> None:
    global _file_handler
    log.setLevel(logging.DEBUG if debug else logging.INFO)
    if not log.handlers:
        sh = logging.StreamHandler()
        sh.setFormatter(logging.Formatter("%(levelname)s %(message)s"))
        log.addHandler(sh)
    if enable_file and _file_handler is None:
        paths.ensure_app_dirs()
        _file_handler = RotatingFileHandler(paths.LOG_FILE, maxBytes=512_000, backupCount=1, encoding="utf-8")
        _file_handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        log.addHandler(_file_handler)
    elif not enable_file and _file_handler is not None:
        log.removeHandler(_file_handler)
        _file_handler.close()
        _file_handler = None


def clear() -> None:
    try:
        if _file_handler is not None:
            _file_handler.flush()
        paths.LOG_FILE.write_text("", encoding="utf-8")
        for extra in paths.LOG_FILE.parent.glob(paths.LOG_FILE.name + ".*"):
            extra.unlink(missing_ok=True)
    except OSError:
        pass


def read_tail(max_chars: int = 40_000) -> str:
    try:
        return paths.LOG_FILE.read_text(encoding="utf-8", errors="replace")[-max_chars:]
    except OSError:
        return ""
