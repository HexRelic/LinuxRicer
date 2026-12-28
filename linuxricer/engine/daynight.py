"""Automatic light/dark switching.

Two palettes (a light and a dark one) are kept in ``daynight.json``. A
systemd *user* timer runs ``python3 -m linuxricer --daynight`` every ten
minutes and at login; it works out whether it is day or night (fixed times,
or sunrise/sunset computed locally from the latitude/longitude you typed;
nothing is looked up online) and, only when that changed, re-applies your rice
with the other palette. Each switch is a normal, undoable transaction.
"""

from __future__ import annotations

import datetime as dt
import json
import math
import os
import sys
from pathlib import Path
from typing import Any

from .. import modules as M
from ..core import actions, desktop, fsutil, lock, paths, runner, store, wallgen
from ..core import env as E
from ..core.log import log
from ..core.palette import Palette
from ..core.schemes import by_name
from ..core.state import Rice, shipped_rices
from . import planner
from .session import Engine, Outcome

STATE = paths.APP_CONFIG / "daynight.json"
UNIT_DIR = paths.CONFIG / "systemd/user"
SERVICE = "linuxricer-daynight.service"
TIMER = "linuxricer-daynight.timer"

DEFAULT_STATE: dict[str, Any] = {
    "enabled": False, "schedule": "times",  # times | sun
    "light_at": "07:30", "dark_at": "19:30", "lat": 0.0, "lon": 0.0,
    "light": None, "dark": None, "last": "",
}

PAIRS = [("Catppuccin Latte", "Catppuccin Mocha"), ("Gruvbox Light", "Gruvbox Dark"),
         ("Solarized Light", "Solarized Dark"), ("Rosé Pine Dawn", "Rosé Pine"),
         ("Wildstyle Chrome Wall", "Wildstyle Night Yard"), ("Starfield Bone", "Starfield Void"),
         ("Adwaita Light", "Adwaita Dark"), ("Tokyo Night Day", "Tokyo Night"),
         ("Fumetti", "Fumetti Night"), ("Saturday Morning", "Saturday Night"), ("Tasogare Dawn", "Tasogare"),
         ("Shadow Matinee", "Shadow Theatre"), ("New Year's Day", "New Year"),
         ("CyberNetrunner Day", "CyberNetrunner")]


# ----------------------------------------------------------------- state
def load() -> dict[str, Any]:
    data = store.load(STATE, what="The light/dark schedule") or {}
    return {**DEFAULT_STATE, **{k: v for k, v in data.items() if k in DEFAULT_STATE}}


def save(st: dict[str, Any]) -> None:
    store.save(STATE, st)


# -------------------------------------------------------------- palettes
def counterpart(p: Palette) -> Palette:
    """The palette's other half: a known pair, an Obsidian theme's other mode,
    or one derived by flipping lightness while keeping every hue."""
    for light, dark in PAIRS:
        if p.name in (light, dark):
            other = by_name(dark if p.name == light else light)
            if other:
                return other.copy()
    if p.name.startswith("Catppuccin"):
        q = by_name("Catppuccin Latte" if p.dark else "Catppuccin Mocha")
        if q:
            return q.copy()
    from ..core.obsidian_themes import index
    for e in index().values():
        pals = e.get("palettes", {})
        names = {d.get("name"): mode for mode, d in pals.items()}
        if p.name in names and len(pals) == 2:
            want = "light" if p.dark else "dark"
            return Palette.from_dict(pals[want])
    return _flip(p)


def turn(rice: Rice, p: Palette | None = None) -> None:
    """The same rice at the other end of the day: its fonts, shapes and choices stay. One that is known by another name
    there (Fumetti, Fumetti Night) gets that name, unless you have given it one of your own."""
    before, look, shipped = rice.palette, rice.style["flavor"], shipped_rices()
    rice.palette = p.copy() if p is not None else counterpart(before)

    def called(q: Palette) -> str:
        return next((d["name"] for d in shipped if d["palette"]["name"] == q.name and d["style"]["flavor"] == look), "")
    if rice.name == called(before):
        rice.name = called(rice.palette) or rice.name


def _flip(p: Palette) -> Palette:
    from ..core import color as C
    dark = not p.dark

    def surface(h: str) -> str:  # backgrounds: near-white paper / near-black ink, hue kept
        hh, ll, ss = C.to_hls(h)
        return C.from_hls(hh, 0.97 - ll * 0.3 if not dark else 0.06 + (1 - ll) * 0.3, ss * 0.6)

    def text(h: str) -> str:
        hh, ll, ss = C.to_hls(h)
        return C.from_hls(hh, (1 - ll) * 0.55 if not dark else 0.45 + (1 - ll) * 0.5, ss)
    flip = surface
    q = p.copy()
    q.name = f"{p.name} ({'Dark' if dark else 'Light'})"
    q.variant = "dark" if dark else "light"
    q.bg, q.bg_alt, q.surface, q.border = surface(p.bg), surface(p.bg_alt), surface(p.surface), surface(p.border)
    q.fg, q.muted, q.selection = text(p.fg), text(p.muted), surface(p.selection)
    q.fg = C.ensure_contrast(q.fg, q.bg, 7.0)
    q.muted = C.ensure_contrast(q.muted, q.bg, 3.6)
    q.accent = C.ensure_contrast(p.accent, q.bg, 3.0)
    q.accent2 = C.ensure_contrast(p.accent2, q.bg, 3.0)
    q.cursor = q.accent
    q.ansi = [flip(p.ansi[0]), *[C.ensure_contrast(c, q.bg, 3.0) for c in p.ansi[1:7]], flip(p.ansi[7]),
              flip(p.ansi[8]), *[C.ensure_contrast(c, q.bg, 3.0) for c in p.ansi[9:15]], flip(p.ansi[15])]
    return q


# ------------------------------------------------------------------ sun
def sun_times(lat: float, lon: float, day: dt.date) -> tuple[dt.datetime, dt.datetime] | None:
    """Local sunrise and sunset (NOAA's simplified algorithm). None at polar day/night."""
    n = day.timetuple().tm_yday
    gamma = 2 * math.pi / 365 * (n - 1)
    eqtime = 229.18 * (0.000075 + 0.001868 * math.cos(gamma) - 0.032077 * math.sin(gamma)
                       - 0.014615 * math.cos(2 * gamma) - 0.040849 * math.sin(2 * gamma))
    decl = (0.006918 - 0.399912 * math.cos(gamma) + 0.070257 * math.sin(gamma) - 0.006758 * math.cos(2 * gamma)
            + 0.000907 * math.sin(2 * gamma) - 0.002697 * math.cos(3 * gamma) + 0.00148 * math.sin(3 * gamma))
    la = math.radians(lat)
    cos_ha = (math.cos(math.radians(90.833)) / (math.cos(la) * math.cos(decl))) - math.tan(la) * math.tan(decl)
    if cos_ha < -1 or cos_ha > 1:
        return None
    ha = math.degrees(math.acos(cos_ha))
    utc_mid = dt.datetime(day.year, day.month, day.day, tzinfo=dt.timezone.utc)
    rise = utc_mid + dt.timedelta(minutes=720 - 4 * (lon + ha) - eqtime)
    sset = utc_mid + dt.timedelta(minutes=720 - 4 * (lon - ha) - eqtime)
    return rise.astimezone(), sset.astimezone()


def _hm(s: str, default: str) -> dt.time:
    try:
        h, m = (int(x) for x in (s or default).split(":"))
        return dt.time(max(0, min(h, 23)), max(0, min(m, 59)))
    except ValueError:
        h, m = (int(x) for x in default.split(":"))
        return dt.time(h, m)


def wanted_mode(st: dict[str, Any], now: dt.datetime | None = None) -> str:
    now = now or dt.datetime.now().astimezone()
    if st.get("schedule") == "sun":
        times = sun_times(float(st.get("lat", 0)), float(st.get("lon", 0)), now.date())
        if times is None:  # polar summer/winter: decide by the sun's season at that latitude
            return "light" if (now.month in range(4, 10)) == (float(st.get("lat", 0)) >= 0) else "dark"
        rise, sset = times
        return "light" if rise <= now < sset else "dark"
    light, dark = _hm(st.get("light_at"), "07:30"), _hm(st.get("dark_at"), "19:30")
    t = now.time()
    if light <= dark:
        return "light" if light <= t < dark else "dark"
    return "dark" if dark <= t < light else "light"


def next_change(st: dict[str, Any]) -> str:
    """Human description of the next switch, for the Settings page."""
    now = dt.datetime.now().astimezone()
    mode = wanted_mode(st, now)
    for minutes in range(10, 60 * 48, 10):
        t = now + dt.timedelta(minutes=minutes)
        if wanted_mode(st, t) != mode:
            return f"now {mode}; switches to {'dark' if mode == 'light' else 'light'} around {t:%a %H:%M}"
    return f"now {mode}"


# ------------------------------------------------------------- systemd
def units() -> dict[Path, str]:
    """The timer and its service. The service gets no network and can't gain
    privileges: switching palettes needs neither. KillMode: what it starts again
    (Conky, the snow, a wallpaper program) goes on after it."""
    pkg_parent = Path(__file__).resolve().parent.parent.parent
    return {
        UNIT_DIR / SERVICE: f"""[Unit]
Description=LinuxRicer automatic light/dark switch

[Service]
Type=oneshot
Environment="PYTHONPATH={pkg_parent}"
ExecStart="{sys.executable}" -P -m linuxricer --daynight
Nice=10
TimeoutStartSec=10min
UMask=0077
KillMode=process
NoNewPrivileges=yes
RestrictAddressFamilies=AF_UNIX
LockPersonality=yes
RestrictRealtime=yes
SystemCallArchitectures=native
""",
        UNIT_DIR / TIMER: """[Unit]
Description=LinuxRicer light/dark check every 10 minutes

[Timer]
OnStartupSec=30s
OnCalendar=*:0/10
AccuracySec=1min

[Install]
WantedBy=timers.target
"""}


def unit_actions(st: dict[str, Any]) -> list[actions.Action]:
    """Switch the timer on or off, together with the schedule it reads, so that undo takes both back."""
    on, off = (["systemctl", "--user", *verb, TIMER] for verb in (("enable", "--now"), ("disable", "--now")))
    acts: list[actions.Action] = [actions.FileWrite(STATE, json.dumps(st, indent=2), "Light/dark schedule")]
    if st["enabled"]:
        acts += [actions.FileWrite(p, text) for p, text in units().items()]
        acts += [actions.Command(["systemctl", "--user", "daemon-reload"], "Reload systemd user units", optional=True),
                 actions.Command(on, "Start the light/dark timer", rerun_on_restore=False, undo=off)]
    else:
        acts.append(actions.Command(off, "Stop the light/dark timer", optional=True, rerun_on_restore=False, undo=on))
    return acts


def heal_units() -> bool:
    """The timer runs LinuxRicer from a fixed path. After an upgrade moved it
    (say, from install.sh to a package) the old path would fail in silence:
    write the current one. True when something was repaired."""
    if not load()["enabled"] or actions.settings_isolated():
        return False
    stale = {p: text for p, text in units().items() if fsutil.read_text(p) != text}
    if not stale:
        return False
    for p, text in stale.items():
        fsutil.atomic_write(p, text)
    runner.run(["systemctl", "--user", "daemon-reload"], timeout=20, quiet=True)
    runner.run(["systemctl", "--user", "enable", "--now", TIMER], timeout=20)
    log.info("daynight: refreshed the timer units")
    return True


# --------------------------------------------------------------- apply
def apply_mode(mode: str, st: dict[str, Any] | None = None, engine: Engine | None = None) -> Outcome | None:
    """Re-apply the saved rice with the light or dark palette, without the
    window. Targets that need a password are left alone."""
    engine = engine or Engine()
    st = st or load()
    pal = st.get(mode)
    if not isinstance(pal, dict):
        log.warning("daynight: no %s palette configured", mode)
        return None
    with lock.exclusive(f"switching to {mode}", wait=60):
        rice = Rice()
        if not rice.load():
            return None
        turn(rice, Palette.from_dict(pal))
        env = E.detect()
        found = planner.installed(env)
        ids = [m.id for m in M.all_modules() if engine.targets.on(m) and not m.needs_admin and found.get(m.id)
               and found[m.id].installed and planner.relevant(m, env)]
        if wallgen.painted(rice) and rice.wallpaper and desktop.current(env)["wallpaper"] == rice.wallpaper:
            wallgen.follow(rice)  # a wallpaper painted in the rice's colours changes with them
            ids.append(planner.WALLPAPER)
        ready = planner.build([planner.APPEARANCE, *ids], rice, env, engine.settings, parts={"scheme", "accent"})
        for e in ready.errors:
            log.warning("daynight: %s", e)
        out = engine.apply(ready.plans, f"Automatic {mode} mode", rice, env, kind="auto", whole=True)
        rice.save()
        st["last"] = mode
        save(st)
    for d in engine.settle(out, env).left:
        log.warning("daynight: %s did not stay", d.text)
    return out


def run_scheduled() -> int:
    """Entry point for the timer: switch only when the wanted mode changed.
    When the app is in the middle of something, the next run does it."""
    if os.geteuid() == 0:
        return 1
    st = load()
    if not st.get("enabled"):
        return 0
    mode = wanted_mode(st)
    if mode == st.get("last") or not E.join_session():
        return 0
    engine = Engine()
    engine.recover(interactive=False)
    log.info("daynight: switching to %s", mode)
    try:
        apply_mode(mode, st, engine)
    except lock.Busy as e:
        log.info("daynight: %s", e)
    return 0
