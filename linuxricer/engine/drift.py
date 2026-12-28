"""What was applied, and what changed since.

Saying "done" after writing files is not enough: another program can put its
own version back a second later (Open Bar rewrites gtk.css, Ubuntu's accent
setting switches the GTK theme), at the next login, or in a month. So every
apply records what it covered: a value per setting, and per file a checksum
and the rice it was made from. check() compares that with the system.

A difference is not an error by itself. You may have picked another theme on
purpose, so the app tells you and offers both ways: put it back, or keep it.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Collection

from ..core import actions, dsettings, fsutil, paths, store
from ..core.env import Environment
from ..core.executor import ApplyResult
from ..core.log import log
from ..core.state import Rice
from ..modules.gtk import OPENBAR_MARK
from . import planner

FILE = paths.APP_STATE / "applied.json"
SECTIONS = ("files", "settings")
NAMES = {"gtk-theme": "GTK theme", "icon-theme": "icon theme", "cursor-theme": "cursor theme", "cursor-size": "cursor size",
         "color-scheme": "light/dark setting", "accent-color": "accent colour", "font-name": "interface font",
         "document-font-name": "document font", "monospace-font-name": "monospace font", "titlebar-font": "title bar font",
         "picture-uri": "wallpaper", "picture-uri-dark": "wallpaper (dark mode)", "picture-options": "wallpaper mode",
         "/Net/ThemeName": "GTK theme", "/Net/IconThemeName": "icon theme", "/Gtk/CursorThemeName": "cursor theme",
         "/Gtk/FontName": "interface font", "/Gtk/MonospaceFontName": "monospace font"}
MAX_AUTO = 3  # after that many automatic repairs of one thing, something keeps changing it: stop and tell


@dataclass(frozen=True)
class Drift:
    key: str  # the entry in the record
    kind: str  # "files" | "settings"
    name: str  # what it is, for people
    who: str = ""  # the program that changed it, when it can be told

    @property
    def text(self) -> str:
        return self.name + (f" (changed by {self.who})" if self.who else "")


def _ident(a: actions.Action) -> tuple[str, dict] | None:
    """(record key, entry) of a settings action."""
    if isinstance(a, actions.GSet):
        return f"gsettings {a.schema}:{a.path or ''} {a.key}", {
            "kind": "gsettings", "schema": a.schema, "key": a.key, "path": a.path, "schemadir": a.schemadir, "value": a.value}
    if isinstance(a, actions.DconfWrite):
        return f"dconf {a.key}", {"kind": "dconf", "key": a.key, "value": a.value}
    if isinstance(a, actions.Xfconf):
        return f"xfconf {a.channel} {a.prop}", {
            "kind": "xfconf", "channel": a.channel, "prop": a.prop, "value": [v for _t, v in a.values],
            "types": [t for t, _v in a.values], "array": a.force_array}
    return None


def _action(e: dict) -> actions.Action:
    """The settings action a record entry stands for."""
    if e["kind"] == "gsettings":
        return actions.GSet(e["schema"], e["key"], e["value"], e.get("schemadir"), e.get("path"))
    if e["kind"] == "dconf":
        return actions.DconfWrite(e["key"], e["value"])
    return actions.Xfconf(e["channel"], e["prop"], list(zip(e["types"], e["value"])), bool(e.get("array")))


def manifest_ident(s: dict) -> str:
    """The record key of a manifest's settings entry."""
    if s.get("kind") == "gsettings":
        return f"gsettings {s['schema']}:{s.get('path') or ''} {s['key']}"
    if s.get("kind") == "app":
        return f"app {s['app']}"
    return f"dconf {s['key']}" if s.get("kind") == "dconf" else f"xfconf {s.get('channel')} {s.get('prop')}"


def real(path) -> str:
    return os.path.realpath(os.path.expanduser(str(path)))


def live_settings(entries: list[dict]) -> list[object]:
    """What the desktop has now for manifest or record entries, in order."""
    gs = [e for e in entries if e["kind"] == "gsettings"]
    values = iter(dsettings.gsettings_read([(e["schema"], e["key"], e.get("path"), e.get("schemadir")) for e in gs]))
    dconf = dsettings.dconf_read_all([e["key"] for e in entries if e["kind"] == "dconf"])
    return [next(values) if e["kind"] == "gsettings" else dconf[e["key"]] if e["kind"] == "dconf"
            else actions.xfconf_get(e["channel"], e["prop"]) for e in entries]


def is_same(live: object, wanted: object) -> bool:
    if isinstance(live, list) or isinstance(wanted, list):  # xfconf
        return actions.xfconf_same(live, wanted)  # type: ignore[arg-type]
    return dsettings.same(live, wanted)  # type: ignore[arg-type]


class Record:
    def __init__(self) -> None:
        self.reload()

    def reload(self) -> None:
        def valid(d: dict) -> bool:
            return all(isinstance(d.get(k), dict) for k in SECTIONS)
        d = store.load(FILE, valid, "The record of applied changes") or {}
        self.d: dict[str, dict] = {k: d.get(k, {}) for k in (*SECTIONS, "rices", "repairs")}

    def save(self) -> None:
        used = {m["rice"] for f in self.d["files"].values() for m in f["by"].values()}
        self.d["rices"] = {k: v for k, v in self.d["rices"].items() if k in used}
        store.save(FILE, self.d)

    # ---------------------------------------------------------- apply, undo
    def _covered(self, plans: list[actions.Plan], rid: str = "", failed: Collection[tuple] = ()) -> dict[str, dict[str, dict]]:
        out: dict[str, dict[str, dict]] = {k: {} for k in SECTIONS}
        for p in plans:
            if not p.module_id:
                continue
            for a in p.actions:
                got = _ident(a)
                if got and actions.owned(a) not in failed:
                    out["settings"][got[0]] = got[1]
                elif isinstance(a, actions.FileWrite):
                    by = out["files"].setdefault(real(a.path), {"by": {}})["by"]
                    by[p.module_id] = {"rice": rid, "parts": list(p.parts)}
        return out

    def before(self, plans: list[actions.Plan]) -> dict:
        """The entries these plans will replace, for the backup manifest: undo puts them back."""
        out = {k: {key: self.d[k].get(key) for key in keys} for k, keys in self._covered(plans).items()}
        rids = {m["rice"] for f in out["files"].values() if f for m in f["by"].values()}
        return {**out, "rices": {r: self.d["rices"].get(r) for r in rids}}

    def remember(self, plans: list[actions.Plan], rice: Rice, res: ApplyResult, before: dict) -> None:
        data = {k: v for k, v in rice.to_dict().items() if k != "saved"}
        data["also"] = sorted({i for p in plans for i in p.also})  # not a part of a rice, but the files depend on it
        rid = hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()[:16]
        new = self._covered(plans, rid, res.failed)
        if actions.settings_isolated():
            new["settings"] = {}  # the executor refused them
        self.d["rices"][rid] = data
        for path, e in new["files"].items():
            if path in res.files:  # else it was refused or failed, and the apply said so
                others = (before["files"].get(path) or {}).get("by", {})  # targets with their own part of the file
                self.d["files"][path] = {"sha": res.files[path], "by": {**others, **e["by"]}}
        self.d["settings"].update(new["settings"])
        for key in (*new["files"], *new["settings"]):
            self.d["repairs"].pop(key, None)
        self.save()

    def forget(self, before: dict) -> None:
        if any(e for k in SECTIONS for e in before[k].values()):
            for k in SECTIONS:
                for key in before[k]:
                    self.d[k].pop(key, None)
            self.save()

    def put_back(self, before: dict) -> None:
        for k in SECTIONS:
            for key, e in (before.get(k) or {}).items():
                if e:
                    self.d[k][key] = e
                else:
                    self.d[k].pop(key, None)
        self.d["rices"].update({k: v for k, v in (before.get("rices") or {}).items() if v})
        self.save()

    def clear(self) -> None:
        self.d = {k: {} for k in self.d}
        self.save()

    def accept(self, drifts: list[Drift]) -> None:
        """You want these as they are now: stop watching them."""
        for d in drifts:
            self.d[d.kind].pop(d.key, None)
        self.save()

    def count_repair(self, drifts: list[Drift]) -> None:
        for d in drifts:
            self.d["repairs"][d.key] = self.d["repairs"].get(d.key, 0) + 1
        self.save()

    def comes_back(self, d: Drift) -> bool:
        return self.d["repairs"].get(d.key, 0) >= MAX_AUTO

    # ---------------------------------------------------------------- check
    def _plans(self, path: str, env: Environment, settings, cache: dict) -> list[actions.Plan]:
        """The plans that write a file, as they were applied: with their own rice, not today's."""
        out = []
        for tid, made in self.d["files"][path]["by"].items():
            key = (tid, made["rice"], tuple(made.get("parts") or ()))
            if key not in cache:
                data, cache[key] = self.d["rices"].get(made["rice"]), None
                if data is not None:
                    rice = Rice()
                    rice.load_dict(data, trusted=True)
                    got = planner.build([tid], rice, env, settings, parts=key[2] or planner.ALL_PARTS, also=data.get("also") or ())
                    cache[key] = got.plans[0] if got.plans else None
            if cache[key] is not None:
                out.append(cache[key])
        return out

    def check(self, env: Environment, settings=None) -> list[Drift]:
        """Everything that is no longer as it was applied. Your own edits in
        the rest of a shared file are fine; so are targets whose program is gone."""
        out: list[Drift] = []
        entries = list(self.d["settings"].items())
        for (key, e), live in zip(entries, live_settings([e for _k, e in entries])):
            if live is None and e["kind"] == "gsettings":
                continue  # the schema was uninstalled
            if not is_same(live, e["value"]):
                name = e.get("prop") or e["key"].rsplit("/", 1)[-1]
                out.append(Drift(key, "settings", NAMES.get(name, name), _who_set(e, live)))
        cache: dict = {}
        dirty = False
        for path, e in self.d["files"].items():
            data = fsutil.read_bytes(Path(path))
            now = None if data is None else actions.sha(data)
            if now == e["sha"]:
                continue
            mine = [a for p in self._plans(path, env, settings, cache) for a in p.files if real(a.path) == path]
            try:
                met = all(actions.is_met(a) for a in mine)
            except Exception:  # noqa: BLE001 - a file the edit can't read any more
                log.exception("checking %s failed", path)
                met = False
            if met:  # only your own parts of the file changed
                e["sha"], dirty = now, True
            else:
                who = "Open Bar" if data and OPENBAR_MARK.encode() in data else ""
                out.append(Drift(path, "files", paths.home_rel(path), who))
        if dirty:
            self.save()
        return out

    def _never_made(self, a: actions.FileWrite) -> bool:
        return real(a.path) not in self.d["files"] and not os.path.lexists(a.path)

    def adopt(self, drifts: list[Drift], plans: list[actions.Plan]) -> list[str]:
        """The files these repairs make for the first time are watched from now on, like the one they belong to."""
        made = {mid: by for d in drifts if d.kind == "files" for mid, by in self.d["files"].get(d.key, {}).get("by", {}).items()}
        fresh = {real(a.path): p.module_id for p in plans if p.module_id in made for a in p.files if self._never_made(a)}
        self.d["files"].update({path: {"sha": "", "by": {mid: made[mid]}} for path, mid in fresh.items()})
        return list(fresh)

    def repair_plans(self, drifts: list[Drift], env: Environment, settings=None, never_made: bool = False) -> list[actions.Plan]:
        """Plans that set only the given things, as they were applied, and reload the programs concerned.
        With ``never_made`` also the files that go with them and that the version which applied them didn't know."""
        out: dict[str, actions.Plan] = {}
        cache: dict = {}
        for d in drifts:
            if d.kind == "settings":
                e = self.d["settings"].get(d.key)
                if e:
                    out.setdefault("settings", actions.Plan("Settings")).add(_action(e))
                continue
            for p in self._plans(d.key, env, settings, cache) if d.key in self.d["files"] else []:
                new = p.module_id not in out
                plan = out.setdefault(p.module_id, actions.Plan(p.title, module_id=p.module_id, parts=p.parts))
                plan.actions[:0] = [a for a in p.files if real(a.path) == d.key or never_made and self._never_made(a) and a not in plan.actions]
                if new:
                    plan.add(*(a for a in p.actions if isinstance(a, actions.Command) and a.rerun_on_restore and not a.critical))
        return planner.one_owner(list(out.values()))


def _who_set(entry: dict, live: object) -> str:
    if entry.get("key") in ("gtk-theme", "icon-theme") and str(live).strip("'").startswith("Yaru-"):
        return "Ubuntu's accent colour setting, it seems"
    return ""
