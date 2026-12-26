"""What will change: every app with a tick, and under each its files, settings and commands."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk  # noqa: E402

from ... import modules as M  # noqa: E402
from ...engine import planner  # noqa: E402
from .. import widgets as W  # noqa: E402
from ..library import wall_name  # noqa: E402
from .plan_view import count, plan_list  # noqa: E402

NAMES = {planner.APPEARANCE: "Fonts, themes and light or dark", planner.WALLPAPER: "Wallpaper"}


class Review:
    def __init__(self, win) -> None:
        self.win, self.app, self.job = win, win.app, win.job
        self.ticks = set(self.job.ids)
        self.checks: dict[str, Gtk.CheckButton] = {}
        self.boot: set[str] = set()  # never ticked by "All"
        self.locked: set[str] = set()  # outside your own folder, which Settings don't allow yet: a tick asks first
        self.folds: dict[str, W.Fold] = {}
        self.boxes: dict[str, Gtk.Box] = {}
        self.got: dict[str, tuple[list[str], list]] = {}
        self._run = 0
        self.total = W.label("Counting…", wrap=True)
        self.go = W.button("Apply now", self.apply, "", "go", "big")
        self.go.set_hexpand(True)
        win.reviewing = self

    # -------------------------------------------------------------- the list
    def panel(self) -> tuple[Gtk.Widget, Gtk.Widget]:
        app, job, allowed = self.app, self.job, self.app.settings.get("allow_system")
        copies = "A copy of everything is kept, and Undo puts it back." if app.settings.get("backups") else \
            "Copies are off in Settings, so Undo can only remove new files."
        body = W.vbox(W.link("Not yet", self.win.cancel, "go-next", "lr-flip"), W.h2("What will change" if job.whole else job.title), self.total,
                      W.lead(copies + (" Drag the line on the monitor to compare." if self.win.comparing else "")), gap=8)
        rows = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        if job.whole:
            body.append(W.Flow(W.button("All", lambda: self.all(True), "", "small"), W.button("None", lambda: self.all(False), "", "small")))
            ids = [planner.APPEARANCE, *([planner.WALLPAPER] if app.rice.wallpaper or app.rice.wallpaper_style else [])]
            mods = app.targets_here()
            for i in (*ids, *(m.id for m in mods if not m.boot)):
                rows.append(self._row(i, allowed))
            body.append(rows)
            boot = [m for m in mods if m.boot]
            if boot:
                body.append(W.h3("Before Linux starts"))
                body.append(W.note("Never ticked for you. " + ("Needs your password." if allowed else "They lie outside your own folder, so a tick asks you first.")))
                for m in boot:
                    body.append(self._row(m.id, allowed))
        else:
            for i in job.ids:
                rows.append(self._row(i, True, len(job.ids) == 1))
            body.append(rows)
        self.count()
        return body, self.go

    def _row(self, tid: str, allowed: bool, is_open: bool = False) -> Gtk.Widget:
        m = M.get(tid)
        name = m.name if m else f"{NAMES[tid]}: {wall_name(self.app.rice.to_dict())}" if tid == planner.WALLPAPER else NAMES[tid]
        c = Gtk.CheckButton(active=tid in self.ticks, css_classes=["lr-check"], valign=Gtk.Align.CENTER)
        W.named(c, name)
        if m is not None and m.boot:
            self.boot.add(tid)
        if m is not None and m.needs_admin and not allowed:
            self.locked.add(tid)
        c.connect("toggled", lambda w: self._tick(tid, w.get_active()))
        self.checks[tid] = c
        inside = self.boxes[tid] = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        f = self.folds[tid] = W.Fold(name, lambda: (self._show(tid), inside)[1], lead_widget=c, is_open=is_open)
        return f

    def _tick(self, tid: str, on: bool) -> None:
        if tid in self.locked:
            if on:
                self.checks[tid].set_active(False)  # until you have answered
                self.app.ask_outside(tid, lambda: self._unlock(tid))
            return
        (self.ticks.add if on else self.ticks.discard)(tid)
        self.job.ids = [i for i in self.checks if i in self.ticks]
        self.count()

    def _unlock(self, tid: str) -> None:
        """Ticked, and no other: the panel is made again as soon as the setting changes, from what the job says."""
        self.ticks.add(tid)
        self.job.ids = [i for i in self.checks if i in self.ticks]
        self.app.settings.set("allow_system", True)

    def all(self, on: bool) -> None:
        for tid, c in self.checks.items():
            if tid not in self.locked:
                c.set_active(on and tid not in self.boot)

    # --------------------------------------------------------- worked out live
    def count(self) -> None:
        """Ask the engine again what the ticked ones would do together."""
        self._run += 1
        run = self._run
        self.go.set_sensitive(bool(self.job.ids))

        def done(got) -> None:
            if run != self._run or self.win.job is not self.job:
                return
            if isinstance(got, Exception):
                self.total.set_text(f"This could not be worked out: {got}")
                return
            _rice, prepared, items = got
            self.got = {p.module_id: (p.notes, its) for p, its in zip(prepared.plans, items)}
            self.total.set_text(f"{count([i for its in items for i in its])}." if any(items) else "Nothing would change.")
            for e in prepared.errors:
                self.total.set_text(f"{self.total.get_text()} Left out: {e}")
            for tid, f in self.folds.items():
                if f.made:
                    self._show(tid)
        if self.job.ids:
            self.app.plan(self.job, done)
        else:
            self.got = {}
            self.total.set_text("Nothing is ticked.")

    def _show(self, tid: str) -> None:
        box = self.boxes[tid]
        W.clear(box)
        if tid not in self.ticks:
            box.append(W.lead("Not ticked, so it stays as it is." + (" It lies outside your own folder: tick it, and LinuxRicer asks whether that is allowed." if tid in self.locked else "")))
        elif tid in self.got:
            box.append(plan_list(self.win, *self.got[tid]))
        else:
            box.append(W.lead("Working it out…"))

    def apply(self) -> None:
        if self.job.whole:  # remembered for the next time; what changes how the computer starts never is
            self.app.engine.targets.set({m: m.id in self.ticks for m in self.app.targets_here() if m.id not in self.locked})
        self.app.carry_out(self.job)


def review(win) -> tuple[Gtk.Widget, Gtk.Widget]:
    return Review(win).panel()
