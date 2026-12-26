"""Which look is on the desktop now, and which one every change put there.

The rice file holds what you are working on; the desktop has whatever was
applied last. Comparing the two, and showing a change in the history as the
look it made, needs both. So the engine keeps the applied rice in
``look.json``, and next to every backup a small file with the look before and
after it. They are only for showing: undo and repair never read them.
"""

from __future__ import annotations

import copy
import json
from collections import Counter
from typing import Any, Iterable

from ..core import fsutil, history, paths, store
from ..core.log import log
from ..core.state import Rice
from . import drift, planner

FILE = paths.APP_STATE / "look.json"
BESIDE = "look.json"  # in a backup's folder: {"before": rice, "after": rice}

# the parts of planner.APPEARANCE, as the places of a rice they come from
PARTS: dict[str, list[tuple[str, tuple[str, ...]]]] = {
    "fonts": [("fonts", ())], "gtk": [("desktop", ("gtk_theme",))], "icons": [("desktop", ("icon_theme",))],
    "cursor": [("desktop", ("cursor_theme", "cursor_size"))], "shell": [("desktop", ("shell_theme",))],
    "scheme": [("desktop", ("color_scheme",))], "buttons": [("desktop", ("button_layout",))],
    "rendering": [("desktop", ("antialias", "hinting", "text_scale"))],
    "iconsizes": [("style", ("dock_icons", "panel_icons", "launcher_icons", "desktop_icons", "files_icons"))],
}


def essence(rice: dict[str, Any]) -> dict[str, Any]:
    """What a rice looks like, without its name, its age, and options that say nothing."""
    pal = {k: v for k, v in rice.get("palette", {}).items() if k != "name"}
    mods = {k: v for k, v in rice.get("modules", {}).items() if v}
    painted = rice.get("wallpaper_style", "")
    return {"palette": pal, "fonts": rice.get("fonts"), "style": rice.get("style"), "desktop": rice.get("desktop"),
            "modules": mods, "wallpaper": painted or rice.get("wallpaper", "")}


def same(a: dict[str, Any] | None, b: dict[str, Any] | None) -> bool:
    return a is not None and b is not None and essence(a) == essence(b)


def covered(now: dict[str, Any] | None, new: dict[str, Any], plans: Iterable) -> dict[str, Any]:
    """The look after applying only some targets: their parts of ``new``, the rest as it was."""
    if now is None:
        return copy.deepcopy(new)
    out, new = copy.deepcopy(now), copy.deepcopy(new)
    for p in plans:
        if p.module_id == planner.WALLPAPER:
            out["wallpaper"], out["wallpaper_style"] = new.get("wallpaper", ""), new.get("wallpaper_style", "")
            out["modules"]["wallpaper"] = new["modules"].get("wallpaper", {})
        elif p.module_id == planner.APPEARANCE:
            for part in p.parts:
                for section, keys in PARTS.get(part, []):
                    out[section].update({k: new[section][k] for k in keys or new[section]})
        elif p.module_id:
            out["modules"][p.module_id] = new["modules"].get(p.module_id, {})
    return out


class Looks:
    def __init__(self, record: drift.Record | None = None) -> None:
        got = store.load(FILE, lambda d: _valid(d.get("rice")), "The look on your desktop")
        self.now: dict[str, Any] | None = got["rice"] if got else _from_record(record)

    def set(self, rice: dict[str, Any] | None) -> None:
        self.now = copy.deepcopy(rice)
        if self.now is not None:
            store.save(FILE, {"rice": self.now})

    # ------------------------------------------------------- with each change
    def applied(self, txn_id: str | None, rice: Rice, plans: list, whole: bool) -> None:
        before, new = self.now, rice.to_dict()
        self.set(new if whole else covered(before, new, plans))
        self.note(txn_id, before, self.now)

    def undone(self, txn: history.Transaction) -> None:
        """Only taking back the newest change brings the earlier look back."""
        before, _after = self.of(txn)
        later = [t for t in history.list_transactions() if t.kind in ("change", "auto") and not t.restored
                 and t.created > txn.created and t.id != txn.id]
        if before is not None and not later:
            self.set(before)

    # ------------------------------------------------------ beside the backups
    def note(self, txn_id: str | None, before: dict[str, Any] | None, after: dict[str, Any] | None) -> None:
        d = paths.BACKUP_DIR / txn_id if txn_id else None
        if d is None or not d.is_dir():
            return
        try:
            fsutil.atomic_write(d / BESIDE, json.dumps({"before": before, "after": after}), mode=0o600)
        except OSError as e:
            log.warning("could not note the look of %s: %s", txn_id, e)

    def of(self, txn: history.Transaction) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
        """(before, after) of a change; a snapshot has the same look on both sides. None: not known (older backups)."""
        try:
            d = json.loads((txn.dir / BESIDE).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None, None
        return tuple(d.get(k) if isinstance(d, dict) and _valid(d.get(k)) else None for k in ("before", "after"))  # type: ignore[return-value]


def _valid(rice: object) -> bool:
    try:
        Rice().load_dict(rice, trusted=True)  # type: ignore[arg-type]
        return True
    except (ValueError, TypeError, AttributeError):
        return False


def _from_record(record: drift.Record | None) -> dict[str, Any] | None:
    """Before this file existed: the rice most of the applied files were made from."""
    if record is None:
        return None
    count = Counter(m.get("rice") for f in record.d["files"].values() for m in f.get("by", {}).values())
    for rid, _n in count.most_common():
        rice = record.d["rices"].get(rid)
        if _valid(rice):
            return rice
    return None
