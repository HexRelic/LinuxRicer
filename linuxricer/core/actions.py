"""Plans and actions: what a change is made of.

A module never touches the system directly: it returns a :class:`Plan` made
of declarative actions. preview() shows them, conflicts() and unmet() compare
them with each other and with the system, core/executor.py carries them out
and core/history.py takes them back.
"""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Union

from . import appsettings, dsettings, fsutil, paths, runner

Content = Union[str, bytes, Callable[[Union[str, None]], Union[str, None]]]
_DISK = object()


# ------------------------------------------------------------------ actions
@dataclass
class FileWrite:
    path: Path
    content: Content  # str/bytes, or fn(old_text|None) -> new_text (None = leave untouched)
    label: str = ""
    part: str = ""  # a section of a shared file (a managed block) that only one target may own at a time

    def resolve(self, current: bytes | None | object = _DISK) -> bytes | None:
        """The new bytes. An edit function sees ``current`` (what an earlier
        action in the same apply made of the file) or, by default, the file on disk."""
        if callable(self.content):
            if current is _DISK:
                old = fsutil.read_text(Path(os.path.expanduser(str(self.path))))
            elif current is None or len(current) > fsutil.MAX_READ:
                old = None
            else:
                old = current.decode("utf-8", "replace")
            new = self.content(old)
            return None if new is None else new.encode("utf-8")
        return self.content if isinstance(self.content, bytes) else self.content.encode("utf-8")


@dataclass
class GSet:
    schema: str
    key: str
    value: str  # GVariant text, e.g. "'Adwaita'" or "true" or "24"
    schemadir: str | None = None
    path: str | None = None  # for relocatable schemas


@dataclass
class DconfWrite:
    key: str  # full dconf path
    value: str  # GVariant text


@dataclass
class Xfconf:
    channel: str
    prop: str
    values: list[tuple[str, str]]  # [(type, value)] - >1 means array
    force_array: bool = False


@dataclass
class AppSetting:
    """Keys in a program's own store, see core/appsettings.py. No copy is made of the store: undo sets the old values."""
    app: str
    values: dict[str, object]


@dataclass
class Command:
    """A program to run after everything else. Undo must be able to deal with
    it, so it is one of three kinds: a reload that is simply run again
    (``rerun_on_restore``), a change with an ``undo`` command, or something
    undo leaves in place, which ``keeps`` says in words for the review."""
    argv: list[str]
    label: str = ""
    rerun_on_restore: bool = True  # reload-type commands
    timeout: float = 60
    optional: bool = False  # failures are not reported (e.g. "reload if running")
    only_if_changed: tuple = ()  # files: run only when this apply changed one of them (e.g. a cache rebuild)
    undo: list[str] | None = None  # run before the files go back
    keeps: str = ""  # what stays after an undo
    critical: bool = False  # pkexec only: when it fails, the system files of the same plan are taken back


@dataclass
class SystemFile:
    """A file outside $HOME, installed with pkexec after explicit opt-in."""
    path: str
    content: str | bytes
    label: str = ""


Action = Union[FileWrite, GSet, DconfWrite, Xfconf, AppSetting, Command, SystemFile]


@dataclass
class Plan:
    title: str
    actions: list[Action] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    module_id: str = ""
    parts: tuple[str, ...] = ()  # of the desktop appearance: which ones this plan covers
    also: tuple[str, ...] = ()  # the targets it was made next to, see modules.base.Context.also

    def add(self, *acts: Action) -> "Plan":
        self.actions.extend(acts)
        return self

    @property
    def files(self) -> list[FileWrite]:
        return [a for a in self.actions if isinstance(a, FileWrite)]

    @property
    def empty(self) -> bool:
        return not self.actions


@dataclass
class PreviewItem:
    kind: str  # file | setting | command | system
    target: str
    before: str | None
    after: str | None
    binary: bool = False


# ----------------------------------------------------------- safety guard
def settings_isolated() -> str | None:
    """gsettings/dconf/xfconf are per *session*, not per $HOME. If HOME has
    been redirected (tests, sandboxes), reads would come from a different
    profile than writes, so refuse every settings write. Returns a reason."""
    import pwd
    try:
        real = os.path.realpath(pwd.getpwuid(os.getuid()).pw_dir)
    except KeyError:
        return "cannot determine the real home directory"
    if os.path.realpath(str(paths.HOME)) != real:
        return f"HOME ({paths.HOME}) is not your real home ({real}); desktop settings are left untouched"
    return None


# ------------------------------------------------------------ value readers
def _gs_target(a: GSet) -> str:
    return f"{a.schema}:{a.path}" if a.path else a.schema


gsettings_get = dsettings.gsettings_get
dconf_read = dsettings.dconf_read


def xfconf_get(channel: str, prop: str) -> list[str] | None:
    res = runner.run(["xfconf-query", "-c", channel, "-p", prop], timeout=10, quiet=True)
    if not res.ok:
        return None
    out = res.out.rstrip("\n")
    if out.startswith("Value is an array"):
        lines = out.split("\n")[2:]
        return [ln for ln in lines]
    return [out]


def xfconf_same(a: list[str] | None, b: list[str] | None) -> bool:
    """xfconf-query writes every number with six decimals: 0.0706 comes back as 0.070600."""
    def one(x: str, y: str) -> bool:
        try:
            return x == y or abs(float(x) - float(y)) < 1e-6
        except ValueError:
            return False
    return a == b if a is None or b is None else len(a) == len(b) and all(map(one, a, b))


def xfconf_set_argv(channel: str, prop: str, values: list[tuple[str, str]], force_array: bool) -> list[str]:
    argv = ["xfconf-query", "-c", channel, "-p", prop, "-n"]
    if force_array or len(values) > 1:
        argv.append("--force-array")
    for t, v in values:
        argv += ["-t", t, "-s", v]
    return argv


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def describe(a: Action) -> str:
    if isinstance(a, FileWrite):
        return paths.home_rel(a.path)
    if isinstance(a, GSet):
        return f"gsettings {_gs_target(a)} {a.key}"
    if isinstance(a, DconfWrite):
        return f"dconf {a.key}"
    if isinstance(a, Xfconf):
        return f"xfconf {a.channel} {a.prop}"
    if isinstance(a, AppSetting):
        return f"{appsettings.NAMES[a.app]} settings"
    if isinstance(a, Command):
        return a.label or " ".join(a.argv)
    if isinstance(a, SystemFile):
        return f"{a.path} (administrator)"
    return str(a)


# ----------------------------------------------------------------- preview
def preview(plans: list[Plan]) -> list[PreviewItem]:
    items: list[PreviewItem] = []
    pending: dict[str, bytes | None] = {}  # a file edited twice shows the second edit on top of the first
    for plan in plans:
        for a in plan.actions:
            try:
                if isinstance(a, FileWrite):
                    p = Path(os.path.expanduser(str(a.path)))
                    key = os.path.realpath(p)
                    old_b = pending[key] if key in pending else fsutil.read_bytes(p)
                    new = a.resolve(old_b)
                    if new is None:
                        continue
                    pending[key] = new
                    binary = _is_binary(new) or (old_b is not None and _is_binary(old_b))
                    items.append(PreviewItem(
                        "file", paths.home_rel(p),
                        None if old_b is None else ("<binary>" if binary else old_b.decode("utf-8", "replace")),
                        "<binary>" if binary else new.decode("utf-8", "replace"), binary))
                elif isinstance(a, GSet):
                    items.append(PreviewItem("setting", describe(a),
                                             gsettings_get(a.schema, a.key, a.schemadir, a.path), a.value))
                elif isinstance(a, DconfWrite):
                    items.append(PreviewItem("setting", describe(a), dconf_read(a.key), a.value))
                elif isinstance(a, Xfconf):
                    old = xfconf_get(a.channel, a.prop)
                    items.append(PreviewItem("setting", describe(a), None if old is None else ", ".join(old),
                                             ", ".join(v for _t, v in a.values)))
                elif isinstance(a, AppSetting):
                    items.append(PreviewItem("setting", describe(a), appsettings.words(appsettings.read(a.app, a.values)), appsettings.words(a.values)))
                elif isinstance(a, Command):
                    note = f" (undo leaves {a.keeps})" if a.keeps else ""
                    items.append(PreviewItem("command", " ".join(a.argv), None, a.label + note))
                elif isinstance(a, SystemFile):
                    binary = isinstance(a.content, bytes)
                    old = None if binary else fsutil.read_text(Path(a.path))
                    items.append(PreviewItem("system", a.path, old, "<binary>" if binary else a.content, binary))
            except Exception as e:  # noqa: BLE001 - surfaced to the user
                items.append(PreviewItem("error", describe(a), None, f"cannot preview: {e}"))
    return items


def _is_binary(b: bytes) -> bool:
    return b"\x00" in b[:4096]


# ------------------------------------------------- one owner, and live checks
def owned(a: Action) -> tuple | None:
    """What an action decides: two actions with the same answer can't both
    have their way. Edits of different parts of one file don't clash."""
    if isinstance(a, GSet):
        return ("gsettings", a.schema, a.path, a.key)
    if isinstance(a, DconfWrite):
        return ("dconf", a.key)
    if isinstance(a, Xfconf):
        return ("xfconf", a.channel, a.prop)
    if isinstance(a, AppSetting):
        return ("app", a.app)
    if isinstance(a, SystemFile):
        return ("system", a.path)
    if isinstance(a, FileWrite) and (a.part or not callable(a.content)):
        return ("file", os.path.realpath(os.path.expanduser(str(a.path))), a.part)
    return None


def _wants(a: Action) -> object:
    return a.values if isinstance(a, (Xfconf, AppSetting)) else a.value if isinstance(a, (GSet, DconfWrite)) else a.content


def conflicts(acts: list[Action]) -> list[tuple[Action, Action]]:
    """Pairs (earlier, later) that decide the same thing differently."""
    seen: dict[tuple, Action] = {}
    out = []
    for a in acts:
        what = owned(a)
        if what is None:
            continue
        if what in seen and _wants(seen[what]) != _wants(a):
            out.append((seen[what], a))
        seen[what] = a
    return out


def is_met(a: Action) -> bool:
    """Whether the system already is as the action wants it. A file edit is
    met when making it again would change nothing, so your own changes in the
    rest of the file don't count."""
    if isinstance(a, FileWrite):
        live = fsutil.read_bytes(Path(os.path.expanduser(str(a.path))))
        new = a.resolve(live)
        return new is None or new == live
    if isinstance(a, GSet):
        return dsettings.same(gsettings_get(a.schema, a.key, a.schemadir, a.path), a.value)
    if isinstance(a, DconfWrite):
        return dsettings.same(dconf_read(a.key), a.value)
    if isinstance(a, Xfconf):
        return xfconf_get(a.channel, a.prop) == [v for _t, v in a.values]
    if isinstance(a, AppSetting):
        return appsettings.read(a.app, a.values) == a.values
    return True  # commands and system files have no state to compare
