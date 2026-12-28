"""Single settings of programs that keep them next to private things: ChatGPT and OpenCode Desktop.

Their stores can hold keys and conversations, so nothing here copies one. A backup has only the old value
of the setting itself, and undo sets that and leaves the rest as it is by then.
"""

from __future__ import annotations

import copy
import json
import re
import sqlite3
import time
import tomllib
from typing import Any
from urllib.parse import quote

from . import fsutil
from .paths import DATA, HOME

CHATGPT = HOME / ".codex/config.toml"
OPENCODE = DATA / "rune-opencode.stable/opencode.sqlite"
ROW = ("opencode.global.dat", "rune.settings")
NAMES = {"chatgpt": "ChatGPT", "opencode": "OpenCode Desktop"}


def exists(app: str) -> bool:
    """Whether there is a place to write to. ChatGPT reads a file that somebody else made; the database is for OpenCode to make."""
    return app == "chatgpt" or OPENCODE.is_file()


def read(app: str, keys) -> dict[str, Any]:
    """The values now, None for a key that isn't there."""
    have = _desktop(_toml(fsutil.read_text(CHATGPT))) if app == "chatgpt" else _look()
    return {k: have.get(k) for k in keys}


def write(app: str, values: dict[str, Any]) -> None:
    """Set these keys, or remove those that are None. The rest stays as it is, or nothing is written and this raises."""
    if app == "chatgpt":
        old = fsutil.read_text(CHATGPT)
        fsutil.atomic_write(CHATGPT, toml_edit(old, "desktop", values), None if old is not None else 0o600)
    else:
        _change(values)


def words(values: dict[str, Any]) -> str:
    """For the review: name and value of each, one a line."""
    def flat(v: Any, name: str) -> list[str]:
        if isinstance(v, dict):
            return [line for k, x in v.items() for line in flat(x, f"{name}.{k}")]
        return [f"{name}: {'not set' if v is None else v}"]
    return "\n".join(line for k, v in values.items() for line in flat(v, k))


# ----------------------------------------------------------------- ChatGPT
def _toml(text: str | None) -> dict[str, Any]:
    return tomllib.loads(text or "")


def _desktop(doc: dict[str, Any]) -> dict[str, Any]:
    got = doc.get("desktop", {})
    return got if isinstance(got, dict) else {}


def _header(line: str) -> tuple[str, ...] | None:
    """The names in a line like ``[a."b c".d]``."""
    if not line.lstrip().startswith("["):
        return None
    try:
        at: Any = tomllib.loads(line)
    except tomllib.TOMLDecodeError:
        return None
    out = []
    while at:
        if isinstance(at, list):
            at = at[0]
            continue
        (name, at), = at.items()
        out.append(name)
    return tuple(out)


def _dump(name: str, table: dict[str, Any]) -> list[str]:
    out = [f"[{name}]\n", *(f"{k} = {json.dumps(v, ensure_ascii=False)}\n" for k, v in table.items() if not isinstance(v, dict) and v is not None), "\n"]
    return out + [line for k, v in table.items() if isinstance(v, dict) for line in _dump(f"{name}.{k}", v)]


def toml_edit(text: str | None, table: str, values: dict[str, Any]) -> str:
    """Set keys of one table in a TOML file. Every other line stays, and the result is read again:
    if anything but these keys would change, this raises."""
    text = text or ""
    want = copy.deepcopy(_toml(text))
    mine = want.setdefault(table, {})
    if not isinstance(mine, dict):
        raise ValueError(f"{table} is not a table")
    for k, v in values.items():
        mine.pop(k, None)
        if v is not None:
            mine[k] = v
    out: list[str] = []
    here: tuple[str, ...] = ()
    head = None  # where the table's own keys start
    for line in text.splitlines(keepends=True):
        got = _header(line)
        here = here if got is None else got
        if len(here) > 1 and here[0] == table and here[1] in values:
            if line.lstrip().startswith("#"):
                out.append(line)
            continue
        key = re.match(r"""\s*(?:"([^"]+)"|'([^']+)'|([A-Za-z0-9_-]+))\s*=""", line)
        if got is None and here == (table,) and key and (key[1] or key[2] or key[3]) in values:
            continue
        out.append(line)
        if got == (table,):
            head = len(out)
    if out and not out[-1].endswith("\n"):
        out[-1] += "\n"
    if head is None:
        out += ["\n"] * bool(out) + [f"[{table}]\n"]
        head = len(out)
    out[head:head] = [f"{k} = {json.dumps(v, ensure_ascii=False)}\n" for k, v in values.items() if v is not None and not isinstance(v, dict)]
    end = next((i for i in range(head, len(out)) if _header(out[i]) is not None), len(out))
    tables = [line for k, v in values.items() if isinstance(v, dict) for line in _dump(f"{table}.{k}", v)]
    if tables and out[end - 1].strip():
        tables.insert(0, "\n")
    out[end:end] = tables if end < len(out) else tables[:-1]
    new = "".join(out)
    if _toml(new) != want:
        raise ValueError("it is written in a way that can't be changed safely, so it was left as it is")
    return new


# -------------------------------------------------------- OpenCode Desktop
OPEN = ("it is open and keeps its settings locked, so LinuxRicer couldn't be chosen there. "
        "If you haven't chosen it yourself, close OpenCode and apply again")
ODD = "its settings are not as expected, so they were left as they are"


def _look() -> dict[str, Any]:
    """OpenCode keeps its database to itself while it is open. Then this reads what the file has without
    a lock, which can be a little old: what was written last may still be in the -wal file."""
    wal = OPENCODE.with_name(OPENCODE.name + "-wal")
    busy = False
    if wal.exists() and wal.stat().st_size:
        try:
            return _ask("mode=ro")
        except sqlite3.OperationalError as e:
            busy = "locked" in str(e)
    try:
        return _ask("mode=ro&immutable=1")
    except sqlite3.Error as e:
        raise ValueError(OPEN if busy else ODD) from e


def _ask(way: str) -> dict[str, Any]:
    db = sqlite3.connect(f"file:{quote(str(OPENCODE))}?{way}", uri=True, timeout=0)
    try:
        return _settings(db)[1]
    finally:
        db.close()


def _settings(db: sqlite3.Connection) -> tuple[bool, dict[str, Any]]:
    row = db.execute("SELECT value FROM state WHERE name = ? AND key = ?", ROW).fetchone()
    got = json.loads(row[0]) if row else {}
    if not isinstance(got, dict):
        raise ValueError(ODD)
    return row is not None, got


def _change(values: dict[str, Any]) -> None:
    db = sqlite3.connect(f"file:{quote(str(OPENCODE))}?mode=rw", uri=True, timeout=1, isolation_level=None)
    try:
        db.execute("BEGIN IMMEDIATE")
        there, now = _settings(db)
        new = {k: v for k, v in {**now, **values}.items() if v is not None or k not in values}
        if new == now:
            return
        text, when = json.dumps(new, ensure_ascii=False, separators=(",", ":")), int(time.time() * 1000)
        if there:
            db.execute("UPDATE state SET value = ?, updated_at = ? WHERE name = ? AND key = ?", (text, when, *ROW))
        else:
            db.execute("INSERT INTO state (name, key, value, updated_at) VALUES (?, ?, ?, ?)", (*ROW, text, when))
        db.execute("COMMIT")
    except sqlite3.Error as e:
        raise ValueError(OPEN if "locked" in str(e) else ODD) from e
    finally:
        db.close()
