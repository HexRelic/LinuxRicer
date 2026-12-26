"""Base class for every themable target ("module")."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..core import env as E
from ..core import runner
from ..core.actions import Plan
from ..core.paths import HOME
from ..core.state import DRAWN, Rice


@dataclass
class Option:
    key: str
    label: str
    kind: str  # bool | choice | int | float | text | font | color
    default: Any = None  # literal, or "@style.<k>" / "@font.<k>" / "@pal.<role>" references
    choices: list[tuple[str, str]] | None = None
    min: float = 0
    max: float = 100
    step: float = 1
    digits: int = 0
    subtitle: str = ""
    group: str = "Options"


@dataclass
class Detection:
    installed: bool
    sources: list[str] = field(default_factory=list)  # native | flatpak | snap | config
    detail: str = ""

    @property
    def label(self) -> str:
        if not self.installed:
            return "Not found"
        return " + ".join(s.capitalize() if s != "config" else "Configured" for s in self.sources) or "Installed"


class Context:
    def __init__(self, rice: Rice, env: E.Environment, module: "Module", settings=None, also: frozenset[str] = frozenset()):
        self.rice = rice
        self.env = env
        self.module = module
        self.settings = settings
        self.also = also  # the targets that dress this desktop too: some things only one of them can decide
        self.p = rice.palette
        self.c = rice.palette.roles()
        self.fonts = rice.fonts
        self.style = rice.style
        self.dark = rice.palette.dark
        stored = rice.modules.get(module.id, {})
        self.o: dict[str, Any] = {}
        for opt in module.options:
            v = stored.get(opt.key, None)
            if v is None or not _valid(opt, v):
                v = self.resolve(opt.default)
            self.o[opt.key] = v
        if "official" in self.o and "official" not in stored and any(o.kind == "choice" and self.o[o.key] in DRAWN for o in module.options):
            self.o["official"] = False  # a drawn look has its own bar, prompt or launcher: the bundled port would put another one in its place

    def resolve(self, v: Any) -> Any:
        if callable(v):
            return v(self)
        if isinstance(v, str) and v.startswith("@"):
            ns, _, k = v[1:].partition(".")
            if ns == "style":
                return self.style.get(k)
            if ns == "font":
                return self.fonts.get(k)
            if ns == "pal":
                return self.c.get(k)
        return v

    @property
    def reload(self) -> bool:
        return self.settings is None or bool(self.settings.get("reload_apps"))


def _valid(opt: Option, v: Any) -> bool:
    if opt.kind == "bool":
        return isinstance(v, bool)
    if opt.kind == "choice":
        return opt.choices is not None and v in [c for c, _l in opt.choices]
    if opt.kind in ("int", "float"):
        return isinstance(v, (int, float)) and not isinstance(v, bool) and opt.min <= v <= opt.max
    if opt.kind in ("text", "font", "color"):
        return isinstance(v, str) and len(v) <= 200
    return False


class Module:
    id: str = ""
    name: str = ""
    category: str = ""
    icon: str = "lr-generic-symbolic"
    description: str = ""
    keywords: str = ""
    binaries: list[str] = []
    flatpaks: list[str] = []
    snaps: list[str] = []
    config_markers: list[str] = []  # paths relative to $HOME whose existence means "in use"
    packages: dict[str, list[str]] = {}
    flatpak_install: str | None = None
    install_note: str = ""
    url: str = ""
    desktops: set[str] | None = None  # relevant desktops (None = everywhere)
    sessions: set[str] | None = None  # x11 / wayland restriction
    options: list[Option] = []
    apply_note: str = ""  # shown after applying (e.g. "Restart Firefox")
    experimental: bool = False
    rice_default: bool = True  # pre-selected in "Apply rice"
    needs_admin: bool = False  # writes outside $HOME: never done in the background
    boot: bool = False  # changes how the computer boots: off until you tick it, every single time
    restart: dict[str, str] = {}  # process name -> app name: programs that read their theme only when they start

    # ---------------------------------------------------------- detection
    def detect(self, env: E.Environment) -> Detection:
        sources = []
        for b in self.binaries:
            if runner.which(b):
                sources.append("native")
                break
        if any(f in env.flatpaks for f in self.flatpaks):
            sources.append("flatpak")
        if any(E.snap_installed(s) for s in self.snaps):
            sources.append("snap")
        if not sources and any((HOME / m).exists() for m in self.config_markers):
            sources.append("config")
        return Detection(bool(sources), sources)

    def relevant(self, env: E.Environment) -> bool:
        if self.desktops is not None and env.desktop not in self.desktops and not any(
                d in env.desktops for d in self.desktops):
            return False
        return True

    def by_itself(self) -> bool:
        """Whether it is ticked as long as you have not said anything about it."""
        return self.rice_default

    def check(self, env: E.Environment) -> list[str]:
        """Problems that show only in the running program, a moment after an
        apply (files and settings are checked for every target). In words for the user."""
        return []

    # ---------------------------------------------------------- generation
    def plan(self, ctx: Context) -> Plan:
        raise NotImplementedError

    def build(self, rice: Rice, env: E.Environment, settings=None, also: frozenset[str] = frozenset()) -> Plan:
        ctx = Context(rice, env, self, settings, also)
        plan = self.plan(ctx)
        plan.module_id = self.id
        if ctx.o.get("official"):
            from ..core import ports
            if ports.path(rice.palette, PORT_APP.get(self.id, self.id)):
                plan.notes.append(f"Uses the {ports.label(rice.palette)} theme for {self.name} (bundled).")
        if not plan.title:
            plan.title = self.name
        return plan

    def default_options(self, rice: Rice, env: E.Environment) -> dict[str, Any]:
        return Context(rice, env, self).o


PORT_APP = {"neovim": "vim", "zsh": "zsh_highlight"}


def official_option() -> "Option":
    return Option("official", "Use the official theme when there is one", "bool", True,
                  subtitle="Catppuccin, Nord and Starfield palettes use that theme's own hand-made port")


def by_flavor(default: Any, **mapping: Any):
    """Option default that follows the rice's style flavour (clean/hud/soft/retro/graffiti)."""
    def pick(ctx: "Context") -> Any:
        return mapping.get(ctx.style.get("flavor", "clean"), default)
    return pick


def signal(name: str, sig: str, label: str):
    """Reload command: signal this user's processes with an exact name."""
    import os

    from ..core.actions import Command
    return Command(["pkill", f"-{sig}", "-x", "-u", str(os.getuid()), name], label, optional=True)


def home(*parts: str) -> Path:
    return HOME.joinpath(*parts)
