"""Which targets "Apply rice" includes on this machine.

This is a choice about your computer, not about a look, so it lives next to
the app's settings and not in the rice: loading, importing or sharing a rice
never changes what gets themed.

Targets that change how the computer boots (``Module.boot``) are never
included by themselves: the choice isn't remembered, whatever a file says.
"""

from __future__ import annotations

from ..core import paths, store
from ..modules.base import Module

FILE = paths.APP_CONFIG / "targets.json"


class Targets:
    def __init__(self) -> None:
        data = store.load(FILE, lambda d: isinstance(d.get("on"), dict), "The list of targets to theme")
        older = _from_older_rice() if data is None else {}
        self._on: dict[str, bool] = {k: v for k, v in (data or {"on": older})["on"].items() if isinstance(v, bool)}
        if older:  # now: the next save of the rice drops them
            self.set({})

    def on(self, m: Module) -> bool:
        return not m.boot and (self._on[m.id] if m.id in self._on else m.by_itself())

    def set(self, choices: dict[Module, bool]) -> None:
        self._on.update({m.id: on for m, on in choices.items() if not m.boot})
        store.save(FILE, {"on": dict(sorted(self._on.items()))})


def _from_older_rice() -> dict[str, bool]:
    """Ticks stored in a rice, as an option "_on"."""
    data = store.load(paths.RICE_FILE) or {}
    mods = data.get("modules")
    if not isinstance(mods, dict):
        return {}
    return {mid: o["_on"] for mid, o in mods.items() if isinstance(o, dict) and isinstance(o.get("_on"), bool)}
