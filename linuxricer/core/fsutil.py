"""File helpers: atomic writes, managed blocks and minimal structured edits.

LinuxRicer never rewrites a user's main config wholesale when it can avoid it.
Instead it writes its own files and adds a small *managed block* (an include,
import or source line) to the user's file, delimited by clear markers so it
can be updated or removed later without touching anything else.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path

from .paths import HOME

MAX_READ = 8 * 1024 * 1024
BRAND = "linuxricer"

# comment styles: (prefix, suffix)
HASH = ("#", "")
SLASH = ("//", "")
DASH = ("--", "")
VIM = ('"', "")
CSS = ("/*", " */")
SEMI = (";", "")
BANG = ("!", "")


class UnsafePath(Exception):
    pass


def real_target(path: Path) -> Path:
    """Resolve symlinks (dotfile managers!) and refuse anything outside $HOME."""
    p = Path(os.path.realpath(os.path.expanduser(str(path))))
    home = Path(os.path.realpath(HOME))
    try:
        p.relative_to(home)
    except ValueError as e:
        raise UnsafePath(f"refusing to write outside your home directory: {p}") from e
    return p


def read_text(path: Path) -> str | None:
    try:
        if not path.is_file():
            return None
        if path.stat().st_size > MAX_READ:
            raise OSError(f"{path} is unexpectedly large")
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def read_bytes(path: Path) -> bytes | None:
    try:
        if not path.is_file():
            return None
        return path.read_bytes()
    except OSError:
        return None


def atomic_write(path: Path, data: bytes | str, mode: int | None = None) -> None:
    target, tmp = stage_write(path, data, mode)
    try:
        _fsync_path(tmp)
        os.replace(tmp, target)
    except BaseException:
        discard_staged(tmp)
        raise


# Many files are written in two steps, so that they share one wait for the disk
# instead of paying one each (an fsync is ~35 ms on a VM disk, and a theme
# switch writes 200+ files):
#   stage_write() every file -> fsync_all() on the temp files -> commit_staged()
# Each file is still atomic: it is replaced only after its new bytes are on disk.

def stage_write(path: Path, data: bytes | str, mode: int | None = None) -> tuple[Path, str]:
    """Write the new content to a hidden temp file next to the target.
    Returns (target, temp path). The target is untouched until commit_staged()."""
    target = real_target(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, str):
        data = data.encode("utf-8")
    old_mode = None
    try:
        old_mode = target.stat().st_mode & 0o7777
    except OSError:
        pass
    fd, tmp = tempfile.mkstemp(prefix=f".{target.name}.", suffix=".lrtmp", dir=str(target.parent))
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        final_mode = mode if mode is not None else (old_mode if old_mode is not None else 0o644)
        # never create executable files - configs are data
        os.chmod(tmp, final_mode & 0o666 if mode is None else final_mode)
    except BaseException:
        discard_staged(tmp)
        raise
    return target, tmp


def commit_staged(tmp: str, target: Path) -> None:
    os.replace(tmp, target)


def discard_staged(tmp: str) -> None:
    try:
        os.unlink(tmp)
    except OSError:
        pass


def _fsync_path(path: str | Path) -> None:
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def fsync_all(items, workers: int = 128) -> dict[str, OSError]:
    """fsync files (or folders) together. One after the other, each fsync
    waits for its own journal commit; concurrent ones share commits, so 100
    files take about as long as a handful. Returns {path: error} for failures."""
    from concurrent.futures import ThreadPoolExecutor
    todo = list(dict.fromkeys(str(p) for p in items))
    errors: dict[str, OSError] = {}
    if not todo:
        return errors
    with ThreadPoolExecutor(max_workers=min(workers, len(todo))) as ex:
        futures = [(p, ex.submit(_fsync_path, p)) for p in todo]
        for p, fut in futures:
            exc = fut.exception()
            if exc is not None:
                errors[p] = exc if isinstance(exc, OSError) else OSError(str(exc))
    return errors


def syncfs(path: Path) -> bool:
    """Flush the whole filesystem that holds ``path`` (Linux syncfs). One call
    instead of thousands of fsyncs, for bulk background writes such as
    unpacking an icon theme; not for anything the user is waiting on, since it
    also waits for other programs' pending writes on that disk. False when
    unavailable or failed: then fsync the files with fsync_all()."""
    import ctypes
    try:
        libc = ctypes.CDLL(None, use_errno=True)
        fn = libc.syncfs
    except (OSError, AttributeError):
        return False
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC)
    try:
        return fn(fd) == 0
    finally:
        os.close(fd)


def write_durable(path: Path, data: bytes | str, mode: int = 0o600) -> None:
    """Atomic, fsynced write for LinuxRicer's own state (backup manifests),
    which may live outside $HOME when XDG_STATE_HOME points elsewhere."""
    if isinstance(data, str):
        data = data.encode("utf-8")
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".lrtmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    except BaseException:
        discard_staged(tmp)
        raise


# ------------------------------------------------------------- managed blocks
def markers(tag: str, comment: tuple[str, str]) -> tuple[str, str]:
    pre, suf = comment
    start = f"{pre} >>> {BRAND}:{tag} >>> managed by LinuxRicer, edits inside are replaced{suf}"
    end = f"{pre} <<< {BRAND}:{tag} <<<{suf}"
    return start, end


def _block_re(tag: str, comment: tuple[str, str]) -> re.Pattern[str]:
    pre, suf = comment
    p, s = re.escape(pre), re.escape(suf)
    return re.compile(rf"(?m)^[ \t]*{p} >>> {BRAND}:{re.escape(tag)} >>>.*?{s}[ \t]*\n.*?^[ \t]*{p} <<< {BRAND}:{re.escape(tag)} <<<{s}[ \t]*\n?",
                      re.S)


def has_block(text: str, tag: str, comment: tuple[str, str]) -> bool:
    return bool(_block_re(tag, comment).search(text or ""))


def upsert_block(text: str | None, tag: str, body: str, comment: tuple[str, str] = HASH,
                 position: str = "end", after: str | None = None, last: bool = False) -> str:
    """Insert or replace a managed block. ``after`` is a regex anchoring the
    insertion point (block goes right after the first matching line). With
    ``last`` the block is always moved to the end of the file, for configs where
    later lines win (kitty, tmux) and other tools append their own blocks."""
    text = text or ""
    start, end = markers(tag, comment)
    block = f"{start}\n{body.rstrip()}\n{end}\n"
    rx = _block_re(tag, comment)
    if last:
        rest = rx.sub("", text).rstrip("\n")
        return (rest + "\n\n" if rest else "") + block
    if rx.search(text):
        return rx.sub(lambda _m: block, text, count=1)
    if after:
        m = re.search(after, text, re.M)
        if m:
            eol = text.find("\n", m.end())
            eol = len(text) if eol == -1 else eol + 1
            prefix = text[:eol]
            if prefix and not prefix.endswith("\n"):
                prefix += "\n"
            return prefix + block + text[eol:]
    if position == "start":
        return block + ("\n" + text if text and not text.startswith("\n") else text)
    if text and not text.endswith("\n"):
        text += "\n"
    sep = "\n" if text else ""
    return text + sep + block


def remove_block(text: str, tag: str, comment: tuple[str, str] = HASH) -> str:
    return _block_re(tag, comment).sub("", text or "")


# ------------------------------------------------------------- INI / TOML-ish
_SECTION_RE = re.compile(r"^\s*\[([^\]]+(?:\]\[[^\]]+)*)\]\s*$")  # also KDE's [Group][Subgroup]


def ini_set(text: str | None, section: str | None, key: str, value: str, sep: str = "=",
            spaced: bool = True) -> str:
    """Set ``key`` inside ``[section]`` (or before any section when None),
    preserving every other line. Works for INI, simple TOML and similar."""
    lines = (text or "").splitlines()
    cur = None
    sec_start = None
    sec_end = None
    key_rx = re.compile(rf"^\s*{re.escape(key)}\s*{re.escape(sep)}")
    assign = f"{key} {sep} {value}" if spaced else f"{key}{sep}{value}"
    first_section_idx = None
    for i, line in enumerate(lines):
        m = _SECTION_RE.match(line)
        if m:
            if first_section_idx is None:
                first_section_idx = i
            if cur == section and sec_start is not None and sec_end is None:
                sec_end = i
            cur = m.group(1).strip()
            if cur == section:
                sec_start = i
                sec_end = None
            continue
        if cur == section and key_rx.match(line) and not line.lstrip().startswith(("#", ";")):
            lines[i] = assign
            return "\n".join(lines) + "\n"
    if section is None:
        idx = first_section_idx if first_section_idx is not None else len(lines)
        lines.insert(idx, assign)
        return "\n".join(lines) + "\n"
    if sec_start is None:
        if lines and lines[-1].strip():
            lines.append("")
        lines += [f"[{section}]", assign]
        return "\n".join(lines) + "\n"
    end = sec_end if sec_end is not None else len(lines)
    # insert after the last non-blank line of the section
    ins = end
    while ins - 1 > sec_start and not lines[ins - 1].strip():
        ins -= 1
    lines.insert(ins, assign)
    return "\n".join(lines) + "\n"


def ini_get(text: str | None, section: str | None, key: str, sep: str = "=") -> str | None:
    cur = None
    for line in (text or "").splitlines():
        m = _SECTION_RE.match(line)
        if m:
            cur = m.group(1).strip()
            continue
        if cur == section:
            mm = re.match(rf"^\s*{re.escape(key)}\s*{re.escape(sep)}\s*(.*)$", line)
            if mm:
                return mm.group(1).strip()
    return None


def ini_sections(text: str | None) -> list[str]:
    return [m.group(1).strip() for m in map(_SECTION_RE.match, (text or "").splitlines()) if m]


# ----------------------------------------------------------------- JSON(C)
_JSON_SCALAR = r'("(?:[^"\\]|\\.)*"|true|false|null|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)'


def jsonc_set_top(text: str | None, key: str, value: object) -> str:
    """Set a top-level scalar in a JSON-with-comments object (VS Code style),
    leaving formatting and comments intact."""
    val = json.dumps(value)
    text = text if text and text.strip() else "{\n}\n"
    rx = re.compile(r'("' + re.escape(key) + r'"\s*:\s*)' + _JSON_SCALAR)
    if rx.search(text):
        return rx.sub(lambda m: m.group(1) + val, text, count=1)
    brace = text.find("{")
    if brace == -1:
        raise ValueError("not a JSON object")
    rest = text[brace + 1:]
    stripped = re.sub(r"//[^\n]*|/\*.*?\*/", "", rest, flags=re.S).strip()
    comma = "" if stripped.startswith("}") else ","
    return text[:brace + 1] + f'\n    "{key}": {val}{comma}' + rest


def strip_jsonc(text: str) -> str:
    """Remove comments and trailing commas so json.loads can parse."""
    out = []
    i, n = 0, len(text)
    in_str = False
    while i < n:
        c = text[i]
        if in_str:
            out.append(c)
            if c == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if c == '"':
                in_str = False
            i += 1
            continue
        if c == '"':
            in_str = True
            out.append(c)
            i += 1
            continue
        if text.startswith("//", i):
            j = text.find("\n", i)
            i = n if j == -1 else j
            continue
        if text.startswith("/*", i):
            j = text.find("*/", i + 2)
            i = n if j == -1 else j + 2
            continue
        out.append(c)
        i += 1
    return re.sub(r",(\s*[}\]])", r"\1", "".join(out))


def load_jsonc(text: str | None) -> object:
    if not text or not text.strip():
        return {}
    return json.loads(strip_jsonc(text))


def replace_assignment(text: str | None, pattern: str, replacement: str, append_if_missing: bool = True) -> str:
    """Replace the first line matching ``pattern`` with ``replacement``;
    optionally append when not found. Line by line, so that a ``\\s`` in the
    pattern can't swallow the empty lines around it."""
    text = text or ""
    rx = re.compile(pattern)
    lines = text.split("\n")
    for i, line in enumerate(lines):
        if rx.search(line):
            lines[i] = rx.sub(lambda _m: replacement, line, count=1)
            return "\n".join(lines)
    if not append_if_missing:
        return text
    if text and not text.endswith("\n"):
        text += "\n"
    return text + replacement + "\n"
