"""GSettings and dconf writes without one process per key.

`gsettings set` and `dconf write` each start a process, connect to the
session bus and wait for dconf to save its database to disk. That costs about
70 ms a key, and a rice sets around a hundred keys. Here GSettings is used
in-process instead: the writes are queued and saved together by one sync.
Raw dconf keys (terminal profiles and the like, which have no schema) go
through a single `dconf load`, which dconf applies as one change.

Values already in place are not written again, so re-applying a rice doesn't
make every open app restyle itself for nothing.

Without PyGObject, or when GSettings isn't backed by dconf (the tests use the
memory backend), everything goes through the command-line tools one key at a
time, as before.
"""

from __future__ import annotations

import re
import threading
from dataclasses import dataclass
from typing import Callable

from . import runner

try:
    import gi
    gi.require_version("Gio", "2.0")
    from gi.repository import Gio, GLib
except (ImportError, ValueError):  # pragma: no cover - PyGObject is a dependency of the app
    Gio = GLib = None

_LOCK = threading.Lock()
_GS_PATH = re.compile(r"^/(?:[^/]+/)*$")  # what GSettings accepts as a path; anything else aborts the process
_DCONF_NAME = re.compile(r"^[A-Za-z0-9_.:@+-]+$")  # safe inside a `dconf load` key file


@dataclass
class Change:
    old: str | None  # the value before, as `gsettings get` / `dconf read` print it; None = unset or unknown
    changed: bool
    error: str | None = None
    unset: bool = False  # ``old`` was only the default: undo should unset the key again, not pin the default


# ------------------------------------------------------------------ gsettings
Before = Callable[[list], None]  # receives the list of Changes
GSetOp = tuple  # (schema, key, path | None, schemadir | None, value text | None = reset)


def in_process() -> bool:
    """True when GSettings in this process writes to the same dconf database
    the `gsettings` tool would."""
    if Gio is None:
        return False
    try:
        backend = Gio.SettingsBackend.get_default()
    except Exception:  # noqa: BLE001
        return False
    return backend is not None and backend.__gtype__.name == "DConfSettingsBackend"


class _Missing(Exception):
    """Schema or key not known to this process: let the command-line tool try
    (it sees schemas installed after the app started)."""


class _Invalid(Exception):
    pass


class _Schemas:
    def __init__(self) -> None:
        self._sources: dict = {}
        self._settings: dict = {}

    def _source(self, schemadir: str | None):
        if schemadir not in self._sources:
            default = Gio.SettingsSchemaSource.get_default()
            if schemadir:
                try:
                    self._sources[schemadir] = Gio.SettingsSchemaSource.new_from_directory(schemadir, default, False)
                except GLib.Error as e:
                    raise _Missing(e.message) from None
            else:
                self._sources[schemadir] = default
        src = self._sources[schemadir]
        if src is None:
            raise _Missing("no schemas installed")
        return src

    def open(self, schema: str, key: str, path: str | None, schemadir: str | None):
        ident = (schemadir, schema, path)
        if ident not in self._settings:
            sc = self._source(schemadir).lookup(schema, True)
            if sc is None:
                raise _Missing(f"No such schema “{schema}”")
            fixed = sc.get_path()
            if fixed is None and not (path and _GS_PATH.match(path)):
                raise _Invalid(f"Schema “{schema}” is relocatable and needs a valid path")
            if fixed is not None and path and path != fixed:
                raise _Invalid(f"Schema “{schema}” is not relocatable (path must not be specified)")
            self._settings[ident] = (Gio.Settings.new_full(sc, None, path if fixed is None else None), sc)
        s, sc = self._settings[ident]
        if not sc.has_key(key):
            raise _Missing(f"No such key “{key}”")
        return s, sc.get_key(key)


def _parse(skey, text: str):
    """Parse like `gsettings set`: a string key also takes an unquoted string."""
    vt = skey.get_value_type()
    try:
        return GLib.Variant.parse(vt, text, None, None)
    except GLib.Error as e:
        if vt.dup_string() == "s" and text[:1] not in ("'", '"'):
            return GLib.Variant("s", text)
        raise _Invalid(e.message) from None


def _cli_env(schemadir: str | None) -> dict[str, str] | None:
    return {"GSETTINGS_SCHEMA_DIR": schemadir} if schemadir else None


def _cli_target(schema: str, path: str | None) -> str:
    return f"{schema}:{path}" if path else schema


def _cli_get(schema: str, key: str, path: str | None, schemadir: str | None) -> str | None:
    res = runner.run(["gsettings", "get", _cli_target(schema, path), key], timeout=10,
                     env=_cli_env(schemadir), quiet=True)
    return res.out.strip() if res.ok else None


def gsettings_get(schema: str, key: str, schemadir: str | None = None, path: str | None = None) -> str | None:
    """The current value, printed exactly like `gsettings get` prints it."""
    if in_process():
        try:
            with _LOCK:
                s, _k = _Schemas().open(schema, key, path, schemadir)
                return s.get_value(key).print_(True)
        except _Invalid:
            return None
        except _Missing:
            pass
    return _cli_get(schema, key, path, schemadir)


def gsettings_state(ops: list[tuple]) -> list[tuple[str | None, bool]]:
    """(value, whether it is only the default) of many (schema, key, path,
    schemadir) keys; (None, False) where the key is gone."""
    if not in_process():
        return [(_cli_get(*op), False) for op in ops]
    out: list[tuple[str | None, bool]] = []
    with _LOCK:
        sch = _Schemas()
        for schema, key, path, schemadir in ops:
            try:
                s = sch.open(schema, key, path, schemadir)[0]
                out.append((s.get_value(key).print_(True), s.get_user_value(key) is None))
            except _Invalid:
                out.append((None, False))
            except _Missing:
                out.append((_cli_get(schema, key, path, schemadir), False))
    return out


def gsettings_read(ops: list[tuple]) -> list[str | None]:
    return [value for value, _unset in gsettings_state(ops)]


def _cli_write(schema: str, key: str, path: str | None, schemadir: str | None, value: str | None,
               old: str | None) -> Change:
    if value is None:
        argv = ["gsettings", "reset", _cli_target(schema, path), key]
    else:
        argv = ["gsettings", "set", _cli_target(schema, path), key, value]
    res = runner.run(argv, timeout=10, env=_cli_env(schemadir))
    return Change(old, True) if res.ok else Change(old, False, (res.err or res.out).strip())


def gsettings_write(ops: list[GSetOp], before: Before | None = None) -> list[Change]:
    """Set (or, with value None, reset) many keys, in order, and save them
    together. One Change per op; a key already at its value is left alone.
    ``before`` gets the changes that are about to be made, old values
    included, before the first one is made."""
    out: list[Change] = []
    cli: dict[int, None] = {}
    todo: dict[int, tuple] = {}  # in-process writes: index -> (settings, key, value or None)
    now: dict[tuple, object] = {}  # what a key will hold after the ops so far (None = reset)
    in_proc = in_process()
    with _LOCK:
        sch = _Schemas() if in_proc else None
        for i, (schema, key, path, schemadir, value) in enumerate(ops):
            ident = (schemadir, schema, path, key)
            try:
                if sch is None:
                    raise _Missing
                s, skey = sch.open(schema, key, path, schemadir)
            except _Missing:
                old = now[ident] if ident in now else _cli_get(schema, key, path, schemadir)
                if value is not None and old == value:
                    out.append(Change(old, False))
                else:
                    out.append(Change(old, True))
                    cli[i], now[ident] = None, value
                continue
            except _Invalid as e:
                out.append(Change(None, False, str(e)))
                continue
            if ident not in now:
                current = s.get_value(key)
            else:  # an earlier op of this batch; after a reset the key holds its default
                current = now[ident] if now[ident] is not None else s.get_default_value(key)
            old = current.print_(True)
            try:
                if value is None:
                    if (now[ident] if ident in now else s.get_user_value(key)) is None:
                        out.append(Change(old, False))
                        continue
                    new = None
                else:
                    new = _parse(skey, value)
                    if not skey.range_check(new):
                        raise _Invalid("The provided value is outside of the valid range")
                    if current.equal(new):
                        out.append(Change(old, False))
                        continue
                if not s.is_writable(key):
                    raise _Invalid("The key is not writable")
            except _Invalid as e:
                out.append(Change(old, False, str(e)))
                continue
            out.append(Change(old, True, unset=(now[ident] if ident in now else s.get_user_value(key)) is None))
            todo[i], now[ident] = (s, key, new), new
        if before and (todo or cli):
            before(out)
        last: dict[tuple, int] = {}  # key identity -> index of its last write, which is the one to verify
        for i, (s, key, new) in todo.items():
            if new is None:
                s.reset(key)
            elif not s.set_value(key, new):
                out[i] = Change(out[i].old, False, "The value was refused")
                continue
            schema, _k, path, schemadir, _v = ops[i]
            last[(schemadir, schema, path, key)] = i
        if last:
            Gio.Settings.sync()  # one save for everything queued above
            failed = set()
            for ident, i in last.items():
                s, key, new = todo[i]
                if not (s.get_user_value(key) is None if new is None else s.get_value(key).equal(new)):
                    failed.add(ident)
            for i in todo:
                schema, key, path, schemadir, _v = ops[i]
                if out[i].changed and (schemadir, schema, path, key) in failed:
                    out[i] = Change(out[i].old, False, "dconf did not save the new value")
    for i in cli:
        schema, key, path, schemadir, value = ops[i]
        out[i] = _cli_write(schema, key, path, schemadir, value, out[i].old)
    return out


# ---------------------------------------------------------------------- dconf
def dconf_read(key: str) -> str | None:
    res = runner.run(["dconf", "read", key], timeout=10, quiet=True)
    out = res.out.strip()
    return out if res.ok and out else None


def dconf_read_all(keys: list[str]) -> dict[str, str | None]:
    """Many dconf keys with one process instead of one each."""
    if not keys:
        return {}
    res = runner.run(["dconf", "dump", "/"], timeout=15, quiet=True)
    if not res.ok:
        return {k: dconf_read(k) for k in keys}
    have: dict[str, str] = {}
    group = "/"
    for line in res.out.splitlines():
        if line.startswith("[") and line.endswith("]"):
            inner = line[1:-1].strip("/")
            group = f"/{inner}/" if inner else "/"
        elif "=" in line:
            name, value = line.split("=", 1)
            have[group + name] = value
    return {k: have.get(k) for k in keys}


def same(a: str | None, b: str | None) -> bool:
    """Whether two printed values mean the same: 0.95 and 0.94999999999999996,
    uint32 5 and 5. Unset only equals unset."""
    if a is None or b is None:
        return a is b
    if a == b:
        return True
    if GLib is None:
        return False
    try:
        va, vb = (GLib.Variant.parse(None, x, None, None) for x in (a, b))
    except GLib.Error:
        return False
    if va.equal(vb):
        return True
    na, nb = va.unpack(), vb.unpack()
    if isinstance(na, (int, float)) and isinstance(nb, (int, float)) and not isinstance(na, bool) and not isinstance(nb, bool):
        return abs(na - nb) <= 1e-9 * max(1.0, abs(na), abs(nb))
    return na == nb and type(na) is type(nb)


def _equal(a: str, b: str) -> bool:
    """The same value of the same type (dconf keys have no schema to fix the type)."""
    if a == b or GLib is None:
        return a == b
    try:
        return GLib.Variant.parse(None, a, None, None).equal(GLib.Variant.parse(None, b, None, None))
    except GLib.Error:
        return False


def _loadable(key: str, value: str) -> bool:
    parts = key.split("/")
    return (key.startswith("/") and len(parts) >= 3 and all(_DCONF_NAME.match(p) for p in parts[1:])
            and "\n" not in value and "\r" not in value)


def load_keyfile(items: dict[str, str]) -> str:
    """`dconf load /` input for {"/full/key": "gvariant text"}."""
    groups: dict[str, list[str]] = {}
    for key, value in items.items():
        d, name = key.rsplit("/", 1)
        groups.setdefault(d.strip("/"), []).append(f"{name}={value}")
    return "".join(f"[{d}]\n" + "\n".join(lines) + "\n\n" for d, lines in groups.items())


def _dconf_one(key: str, value: str | None) -> str | None:
    argv = ["dconf", "reset", key] if value is None else ["dconf", "write", key, value]
    res = runner.run(argv, timeout=10)
    return None if res.ok else (res.err or res.out).strip() or "dconf failed"


def dconf_write(ops: list[tuple[str, str | None]], before: Before | None = None) -> list[Change]:
    """Write (or, with value None, reset) raw dconf keys, in order. Writes go
    through one `dconf load` when every value fits in its key file; a key
    already at its value is left alone. ``before``: see gsettings_write()."""
    out: list[Change] = []
    seen: dict[str, str | None] = {}
    for key, value in ops:
        old = seen[key] if key in seen else dconf_read(key)
        if (value is None and old is None) or (value is not None and old is not None and _equal(old, value)):
            out.append(Change(old, False))
        else:
            out.append(Change(old, True))
            seen[key] = value
    todo = [(i, k, v) for i, ((k, v), c) in enumerate(zip(ops, out)) if c.changed]
    if before and todo:
        before(out)
    # a key goes through the batch only if all of its writes can; resets can't
    single_keys = {k for _i, k, v in todo if v is None or not _loadable(k, v)}
    batch = {k: v for _i, k, v in todo if k not in single_keys}
    batch_failed = False
    if batch:
        res = runner.run(["dconf", "load", "/"], timeout=20, input_text=load_keyfile(batch))
        batch_failed = not res.ok  # dconf load is all or nothing: retry key by key to find the bad one
    for i, k, v in todo:
        if k in single_keys or batch_failed:
            err = _dconf_one(k, v)
            if err:
                out[i] = Change(out[i].old, False, err)
    return out
