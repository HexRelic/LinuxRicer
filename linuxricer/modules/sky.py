"""Snow and fireworks over the desktop.

GNOME 50 gets a Shell extension (snow that lies on windows, dock and top bar; fireworks whose sparks
bounce on them). Everywhere else a small transparent program shows the same, see data/effects.
"""

from __future__ import annotations

import json
import re
import sys
from functools import lru_cache
from pathlib import Path

from ..core import color as C
from ..core import env as E
from ..core import fsutil, runner, sky
from ..core.actions import Command, DconfWrite, FileWrite, Plan, dconf_read
from ..core.desktop import hypr_main
from ..core.paths import CONFIG, DATA, DATA_ROOT
from .base import Context, Detection, Module, Option
from .x11 import _desktop_entry

EFFECTS = DATA_ROOT / "effects"
EXTENSIONS = DATA / "gnome-shell/extensions"
OVERLAY = DATA / "linuxricer/effects"
NAMES = {"snow": "Snow", "fireworks": "Fireworks"}
AMOUNT = {"calm": 0.5, "normal": 1.0, "lots": 2.5}
AUTOSTART = {"xfce", "kde", "cinnamon", "mate", "lxqt", "budgie", "gnome", "ubuntu", "pantheon", "cosmic"}
# what the overlay needs from the two extensions: everything that isn't written for GNOME Shell
SHARED = {"christmas-snow@localhost": ("decor.js", "pile.js"), "new-year-fireworks@localhost": ("art.js", "pace.js", "show.js")}


def files(uuid: str) -> dict[str, bytes]:
    """An extension as LinuxRicer brings it."""
    base = EFFECTS / uuid
    return {str(p.relative_to(base)): p.read_bytes() for p in sorted(base.rglob("*")) if p.is_file()}


def _version(folder: Path) -> tuple[int, ...]:
    try:
        text = str(json.loads((folder / "metadata.json").read_text(encoding="utf-8")).get("version-name", ""))
    except (OSError, ValueError, AttributeError):
        return ()
    return tuple(int(x) for x in re.findall(r"\d+", text)[:4])


@lru_cache(maxsize=1)
def shell_major() -> str:
    m = re.search(r"(\d+)", runner.run(["gnome-shell", "--version"], timeout=5, quiet=True).out)
    return m.group(1) if m else ""


def made_for() -> list[str]:
    """The versions of GNOME the extensions were tested with."""
    return json.loads((EFFECTS / sky.UUIDS["fireworks"] / "metadata.json").read_text(encoding="utf-8"))["shell-version"]


def _typelib(name: str) -> bool:
    try:
        import gi
        return bool(gi.Repository.get_default().enumerate_versions(name))
    except (ImportError, AttributeError):
        return False


def way(env: E.Environment) -> tuple[str, str]:
    """How it is shown here ("extension", "overlay" or ""), and if not at all, why."""
    if env.desktop in ("gnome", "ubuntu"):
        if shell_major() in made_for():
            return "extension", ""
        if env.session != "x11":
            return "", f"GNOME on Wayland needs version {' or '.join(made_for())} for it, and this is {shell_major() or 'another one'}"
    if not runner.which("gjs") or not _typelib("Gtk"):
        return "", "needs gjs"
    if env.session == "wayland" and not _typelib("GtkLayerShell"):
        return "", "needs gtk-layer-shell"
    return "overlay", ""


class Sky(Module):
    id = "sky"
    name = "Snow and fireworks"
    category = "desktop"
    icon = "lr-snow-symbolic"
    rice_default = False
    description = ("Snow over your windows with the Christmas rice, fireworks with the New Year one. Clicks go through it. "
                   "It is off until you switch it on, and other rices stop it.")
    keywords = "christmas new year winter overlay extension effect"
    packages = {"debian": ["gjs", "gir1.2-gtk-3.0", "gir1.2-gtklayershell-0.1", "gir1.2-wnck-3.0"], "arch": ["gjs", "gtk-layer-shell", "libwnck3"],
                "fedora": ["gjs", "gtk-layer-shell", "libwnck3"]}
    options = [Option("amount", "How much", "choice", "normal", choices=[("calm", "Calm"), ("normal", "Normal"), ("lots", "Lots")]),
               Option("corner", "Something in the corner", "bool", True, subtitle="A snowman that gets built, or a box with a burning fuse. On GNOME"),
               Option("flurries", "Spare the processor", "bool", True, subtitle="Without a graphics card every frame is painted by the processor. Then it snows in flurries, and what lies stays")]
    apply_note = "On GNOME, an extension that was not there before shows up after you log out and back in once."

    def by_itself(self) -> bool:
        """You have the snow already (it is also an extension of its own): then the rices take care of it."""
        return sky.falls_now()

    def detect(self, env) -> Detection:
        how, why = way(env)
        return Detection(bool(how), [{"extension": "GNOME extension", "overlay": "overlay"}[how]] if how else [], why)

    def plan(self, ctx: Context) -> Plan:
        plan, o = Plan(self.name), ctx.o
        effect = ctx.style.get("sky", "none")
        how, why = way(ctx.env)
        if effect not in NAMES or not how:
            if effect in NAMES:
                plan.notes.append(f"No {NAMES[effect].lower()} here: {why}.")
            if sky.read(sky.CONFIG) is None and not sky.falls_now():
                return plan  # nothing falls: nothing to take away
            effect = "none"
        c = ctx.c
        colors = [C.ensure_contrast(c[k], "#101418", 3) for k in ("yellow", "red", "green", "blue", "magenta")] + [C.mix(c["yellow"], "#ffffff", 0.75)]
        plan.add(FileWrite(sky.CONFIG, json.dumps({"effect": effect, "how": how, "amount": AMOUNT[o["amount"]], "colors": colors}, indent=2) + "\n"))
        if effect != "none" and how == "extension":
            self._extension(plan, effect, colors, o)
        elif how == "overlay":
            self._overlay(plan, ctx, effect)
        return plan.add(Command([sys.executable, str(Path(sky.__file__))], {"none": "Clear the sky", "snow": "Let it snow", "fireworks": "Light the fireworks"}[effect]))

    @staticmethod
    def _extension(plan: Plan, effect: str, colors: list[str], o: dict) -> None:
        uuid = sky.UUIDS[effect]
        # GNOME only finds new extensions when you log in, so the other one comes along: later it can start at once
        for u in sky.UUIDS.values():
            if _version(EXTENSIONS / u) < _version(EFFECTS / u):
                for name, data in files(u).items():
                    plan.add(FileWrite(EXTENSIONS / u / name, data))
        if not sky.known(uuid):
            plan.notes.append(f"{NAMES[effect]}: new for GNOME. Log out and back in once, and it starts.")
        key = f"/org/gnome/shell/extensions/{uuid.split('@')[0]}/"
        many, base, corner, tall = ("flake-count", 150, "snowman-height", 90) if effect == "snow" else ("per-minute", 8, "box-height", 74)
        if effect == "snow" and (not o["flurries"] or dconf_read(key + "flurries") == "false"):
            plan.add(DconfWrite(key + "flurries", "true" if o["flurries"] else "false"))
        if effect == "fireworks":
            plan.add(DconfWrite(key + "colors", "[" + ", ".join(f"'{x}'" for x in colors) + "]"))
        for name, value, usual, ours in ((many, round(base * AMOUNT[o["amount"]]), base, {round(base * v) for v in AMOUNT.values()}),
                                         (corner, tall if o["corner"] else 0, tall, {0, tall})):
            now = dconf_read(key + name)
            if value != usual or now in {str(v) for v in ours}:  # a number you chose in the extension's own settings stays
                plan.add(DconfWrite(key + name, str(value)))

    @staticmethod
    def _overlay(plan: Plan, ctx: Context, effect: str) -> None:
        main = OVERLAY / "overlay/main.js"
        if effect != "none":
            for f in sorted((EFFECTS / "overlay").glob("*.js")):
                plan.add(FileWrite(OVERLAY / "overlay" / f.name, f.read_bytes()))
            for uuid, names in SHARED.items():
                for n in names:
                    plan.add(FileWrite(OVERLAY / uuid / n, (EFFECTS / uuid / n).read_bytes()))
        argv, on = ["gjs", "-m", str(main)], effect != "none"
        desktop = ctx.env.desktop
        if desktop in AUTOSTART:
            entry = _desktop_entry("Snow and fireworks (LinuxRicer)", argv, "Shows what your rice asks for, and nothing if it asks for nothing")
            path = CONFIG / "autostart/linuxricer-sky.desktop"
            if on or path.exists():
                plan.add(FileWrite(path, entry if on else entry.replace("Hidden=false", "Hidden=true").replace("enabled=true", "enabled=false")))
        elif desktop in ("hyprland", "sway", "i3"):
            hypr, lua = hypr_main()
            conf, start = {"hyprland": (hypr, "exec-once = "), "sway": (CONFIG / "sway/config", "exec "), "i3": (CONFIG / "i3/config", "exec --no-startup-id ")}[desktop]
            line, mark = f"{start}{' '.join(argv)}", fsutil.HASH
            if desktop == "hyprland" and lua:
                line, mark = f'hl.on("hyprland.start", function() hl.exec_cmd({json.dumps(" ".join(argv))}) end)', fsutil.DASH
            if conf.exists():  # a new file would replace the one of the system
                plan.add(FileWrite(conf, lambda old: fsutil.upsert_block(old, "sky", line if on else f"{mark[0]} nothing at the moment", mark)))
            elif on:
                plan.notes.append(f"It starts now. For every login, add this to your config: {line}")
        elif on:
            plan.notes.append(f"It starts now. For every login, let your window manager start: {' '.join(argv)}")

    def check(self, env) -> list[str]:
        want = sky.read(sky.CONFIG) or {}
        if want.get("how") != "extension" or want.get("effect") not in NAMES:
            return []
        name = sky.UUIDS[want["effect"]].split("@")[0]
        if dconf_read(f"/org/gnome/shell/extensions/{name}/safe-mode") == "true":
            return [f"{NAMES[want['effect']]}: paused for safety, because the desktop stopped soon after it started last time. Its settings can turn it back on."]
        return []


MODULES = [Sky]
