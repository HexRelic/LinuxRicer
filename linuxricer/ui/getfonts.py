"""Gets the fonts of a rice while you go on. Until they are here your own fonts stand in, then the rice has its own."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Iterable

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import GLib  # noqa: E402

from ..core import fonts  # noqa: E402
from ..core.state import Rice  # noqa: E402
from . import widgets as W  # noqa: E402

SLOTS = ("ui", "doc", "mono", "title")
PATIENCE = 25  # seconds an apply waits for fonts that are on their way


@dataclass
class Fit:
    """What fitting a rice to this computer left open."""
    coming: dict[str, tuple[str, int]] = field(default_factory=dict)  # slot: a font LinuxRicer can get, and its size
    missing: list[str] = field(default_factory=list)  # no free copy of these


def _stay(names: list[str]) -> str:
    return "font stays" if len(names) == 1 else "fonts stay"


class GetFonts:
    def __init__(self, app) -> None:
        self.app = app
        self.coming: dict[str, tuple[str, int, str]] = {}  # slot: the font, its size, and the font standing in for it
        self.queue: list[str] = []
        self.now = ""  # being downloaded
        self.asked: set[str] = set()  # these you asked for by name, whatever is on the counter
        self.failed: dict[str, str] = {}
        self._told: set[str] = set()
        self._told_why = ""
        self._then: Callable[[], Any] | None = None
        self._timer = 0

    # -------------------------------------------------------------- a new rice
    def fit(self, new: Rice) -> Fit:
        """Give a rice the fonts there are: its own, one that looks the same, or yours."""
        mine, have, fit = self.app.rice.fonts, {n.lower() for n, _m in W.families()}, Fit()
        for slot in SLOTS:
            want, size = new.fonts[slot], f"{slot}_size"
            got = fonts.look(want, have)
            if got is not None and not got.get:
                new.fonts[slot] = got.name
                continue
            if got is not None:
                fit.coming[slot] = (got.name, new.fonts[size])
            else:
                fit.missing.append(want)
            new.fonts[slot], new.fonts[size] = mine[slot], mine[size]
        return fit

    def expect(self, fit: Fit) -> None:
        """The rice is on the counter: get what it still needs."""
        self.replaced()
        self.coming = {slot: (name, size, self.app.rice.fonts[slot]) for slot, (name, size) in fit.coming.items()}
        self.queue = [n for n in self.queue if n in self.asked]  # not started yet, for a rice you left again
        none = sorted(set(fit.missing) - self._told)
        if none:
            self._told |= set(none)
            self.app.toast(f"There is no free copy of {W.and_(none)}, so your own {_stay(none)}.", "Fonts", lambda: self.app.window.show_tab("fonts"), timeout=6)
        names = sorted({name for name, _size in fit.coming.values()})
        how = self.app.settings.get("get_fonts")
        if names and how == "auto":
            if not self.app.settings.get("fonts_told"):
                self.app.settings.set("fonts_told", True)
                self.app.toast("The fonts of this rice are free ones, and come from GitHub in the background.", "Settings",
                               lambda: self.app.window.settings_at("software"), timeout=8)
            self.get(names)
        elif names and how == "ask":
            self.app.toast(f"{self.app.rice.name} uses {W.and_(names)}.", "Get them" if len(names) > 1 else "Get it", lambda: self.get(names), timeout=10)

    def replaced(self) -> None:
        """Another rice took the place of the one these fonts were for."""
        self.coming, self._then = {}, None
        if self._timer > 0:
            GLib.source_remove(self._timer)
            self._timer = 0

    def picked(self, slot: str) -> None:
        """You chose a font yourself."""
        self.coming.pop(slot, None)

    def put(self, slot: str, name: str) -> None:
        """You chose one that is not here yet: get it, then use it."""
        f = self.app.rice.fonts
        self.coming[slot] = (name, f[f"{slot}_size"], f[slot])
        self.get([name], asked=True)

    # ----------------------------------------------------------- the downloads
    @property
    def on_the_way(self) -> list[str]:
        """What the rice on the counter is still waiting for."""
        return sorted({name for name, _size, _mine in self.coming.values() if self.fetching(name)})

    def fetching(self, name: str) -> bool:
        return name == self.now or name in self.queue

    def get(self, names: Iterable[str], asked: bool = False) -> None:
        """The latest wish comes first."""
        names = [n for n in names if n != self.now]
        self.asked |= set(names) if asked else set()
        self.queue = [*names, *(n for n in self.queue if n not in names)]
        self._next()

    def _next(self) -> None:
        if self.now:
            return
        if not self.queue:
            self._all_here()
            return
        self.now = name = self.queue.pop(0)

        def work():
            try:
                return fonts.get(name)
            except fonts.FontError as e:  # an answer, not a mistake in the program
                return e
        self.app.run_bg(work, lambda res: self._arrived(name, res))
        self._changed()

    def _arrived(self, name: str, res: Any) -> None:
        self.now = ""
        if not isinstance(res, Exception):
            W.fonts_changed()
            res = None if W.font_installed(name) else "this computer doesn't see it"
        if res is None:
            self._told_why = ""
        elif name in self.asked or any(name == n for n, _size, _mine in self.coming.values()):
            self.failed[name] = str(res)
        for slot, (n, size, stand_in) in list(self.coming.items()):
            if n != name or res is not None:
                continue
            del self.coming[slot]
            f = self.app.rice.fonts
            if f[slot] == stand_in:
                f[slot], f[f"{slot}_size"] = name, size
                self.app.touch("fonts")
        self._changed()
        self._next()

    def _all_here(self) -> None:
        if self.failed:
            names, why = sorted(self.failed), next(iter(self.failed.values()))
            if why != self._told_why or self.asked & set(names):  # without a connection, not again for every rice
                self.app.toast(f"Could not get {W.and_(names)}: {why}. Your own {_stay(names)}.", "Try again", lambda: self.get(names, asked=True), timeout=8)
            self._told_why, self.failed = why, {}
        self.asked.clear()
        self._go_on()

    def _changed(self) -> None:
        self.app.emit("fonts")

    # ---------------------------------------------------- an apply waits a moment
    def wait(self, then: Callable[[], Any]) -> bool:
        """True if ``then`` will be called when the fonts of this rice are here (or don't come)."""
        if not self.on_the_way or self._timer < 0:
            return False
        first, self._then = self._then is None, then
        if first:
            self.app.toast(f"First getting {W.and_(self.on_the_way)}…")
        if not self._timer:
            self._timer = GLib.timeout_add_seconds(PATIENCE, self._go_on)
        return True

    def _go_on(self) -> bool:
        timer, then = self._timer, self._then
        self._then = None
        if timer > 0:
            GLib.source_remove(timer)
        self._timer = -1  # what is still on its way is not waited for again
        try:
            if then is not None:
                then()
        finally:
            self._timer = 0
        return False
