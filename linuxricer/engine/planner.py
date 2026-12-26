"""Turns a rice and a choice of targets into plans that agree with each other."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Collection

from .. import modules as M
from ..core import actions, desktop
from ..core.env import Environment
from ..core.log import log
from ..core.state import Rice
from ..modules.base import Detection, Module

APPEARANCE, WALLPAPER = "@appearance", "@wallpaper"
ALL_PARTS = frozenset({"gtk", "icons", "cursor", "fonts", "scheme", "accent", "rendering", "shell", "iconsizes", "buttons"})


@dataclass
class Prepared:
    plans: list[actions.Plan]
    errors: list[str] = field(default_factory=list)  # targets whose plan could not be made

    @property
    def notes(self) -> list[str]:
        return [n for p in self.plans for n in p.notes]


def relevant(m: Module, env: Environment) -> bool:
    return not (m.sessions and env.session not in m.sessions) and m.relevant(env)


def installed(env: Environment) -> dict[str, Detection]:
    out = {}
    for m in M.all_modules():
        try:
            out[m.id] = m.detect(env)
        except Exception:  # noqa: BLE001 - one broken target must not hide the others
            log.exception("detecting %s failed", m.id)
    return out


def appearance_plan(rice: Rice, env: Environment, parts=ALL_PARTS) -> actions.Plan:
    return actions.Plan("Desktop appearance", desktop.appearance_actions(env, rice, set(parts)), module_id=APPEARANCE,
                        parts=tuple(sorted(parts)))


def wallpaper_plan(rice: Rice, env: Environment) -> actions.Plan:
    mode = rice.modules.get("wallpaper", {}).get("mode", "zoom")
    plan = actions.Plan("Wallpaper", desktop.wallpaper_actions(env, rice.wallpaper, mode), module_id=WALLPAPER)
    hint = desktop.wallpaper_tools_missing(env)
    if hint:
        plan.notes.append(hint)
    elif not plan.actions:
        plan.notes.append(f"LinuxRicer doesn't know how to set the wallpaper on '{env.desktop}' yet.")
    return plan


def build(ids: list[str], rice: Rice, env: Environment, settings=None, parts=ALL_PARTS, also: Collection[str] = ()) -> Prepared:
    """Plans for target ids (and @appearance, @wallpaper), ready to apply. A
    target that fails is left out and named in ``errors``. ``also``: targets
    that dress this desktop too, but not now. They can own what one of these would otherwise decide."""
    out = Prepared([])
    everyone = frozenset(i for i in (*ids, *also) if not i.startswith("@"))
    # The desktop-wide choices come first: a target that is more specific about the same thing wins.
    for tid in sorted(ids, key=lambda i: (i != APPEARANCE, i != WALLPAPER)):
        m = M.get(tid)
        try:
            if tid == APPEARANCE:
                out.plans.append(appearance_plan(rice, env, parts))
            elif tid == WALLPAPER:
                if rice.wallpaper:
                    out.plans.append(wallpaper_plan(rice, env))
            elif m is not None:
                out.plans.append(replace(m.build(rice, env, settings, everyone), also=tuple(sorted(everyone))))
        except Exception as e:  # noqa: BLE001
            log.exception("planning %s failed", tid)
            out.errors.append(f"{m.name if m else tid}: {e}")
    out.plans = one_owner(out.plans)
    return out


def one_owner(plans: list[actions.Plan]) -> list[actions.Plan]:
    """Every setting, file and managed block is decided by one plan: the last
    one that wants it. The others lose that action, and the winner says so in
    its notes when they disagreed."""
    plans = _reload_once(plans)
    owner: dict[tuple, tuple[int, actions.Action]] = {}
    for i, p in enumerate(plans):
        for a in p.actions:
            what = actions.owned(a)
            if what is not None:
                owner[what] = (i, a)
    out = [replace(p, actions=[], notes=list(p.notes)) for p in plans]
    for i, p in enumerate(plans):
        for a in p.actions:
            what = actions.owned(a)
            j, winner = owner[what] if what is not None else (i, a)
            if winner is a:
                out[i].actions.append(a)
            elif j != i and isinstance(a, actions.GSet) and a.value != winner.value:
                out[j].notes.append(f"{plans[j].title} sets {a.key} to {_plain(winner.value)}, "
                                    f"not the {_plain(a.value)} from {p.title}.")
            elif j != i and isinstance(a, actions.Xfconf) and a.values != winner.values:
                out[j].notes.append(f"{plans[j].title} sets {a.prop} to {_plain(winner.values[0][1])}, "
                                    f"not the {_plain(a.values[0][1])} from {p.title}.")
    return out


def _reload_once(plans: list[actions.Plan]) -> list[actions.Plan]:
    """Two targets can write parts of one theme, and each asks for the same reload: the last one does it, for the files of both."""
    def key(a: actions.Action) -> tuple | None:
        return tuple(a.argv) if isinstance(a, actions.Command) and a.only_if_changed and a.rerun_on_restore and not a.undo else None
    last: dict[tuple, actions.Command] = {}
    for p in plans:
        for a in p.actions:
            if (k := key(a)) is not None and isinstance(a, actions.Command):
                old = last.get(k)
                last[k] = a if old is None else replace(a, only_if_changed=tuple(dict.fromkeys((*old.only_if_changed, *a.only_if_changed))))
    out = []
    for p in reversed(plans):
        acts: list[actions.Action] = []
        for a in reversed(p.actions):
            k = key(a)
            if k is None:
                acts.append(a)
            elif k in last:
                acts.append(last.pop(k))
        out.append(replace(p, actions=acts[::-1]))
    return out[::-1]


def _plain(value: str) -> str:
    return "“" + value.strip("'") + "”"

