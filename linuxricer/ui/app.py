"""Adw.Application: state, background work, and picking, applying and undoing a rice."""

from __future__ import annotations

import threading
import traceback
from dataclasses import dataclass, field
from typing import Any, Callable

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk  # noqa: E402

from .. import APP_ID, APP_NAME  # noqa: E402
from ..core import actions, desktop, executor, history, lock, paths, store, themes, wallgen  # noqa: E402
from ..core import env as E  # noqa: E402
from ..core import color as C  # noqa: E402
from ..core import log as L  # noqa: E402
from ..core.settings import Settings  # noqa: E402
from ..core.state import Rice  # noqa: E402
from ..engine import daynight, drift, look, planner  # noqa: E402
from ..engine.session import Engine, Outcome  # noqa: E402
from .. import modules as M  # noqa: E402
from ..modules import system  # noqa: E402
from . import style  # noqa: E402
from . import widgets as W  # noqa: E402
from .getfonts import Fit, GetFonts  # noqa: E402
from .library import Library  # noqa: E402
from . import rubbish  # noqa: E402
from .walls import Walls, screen_size  # noqa: E402


@dataclass
class Job:
    """Something to apply: the whole rice, or only some targets or parts of it."""
    title: str
    ids: list[str] = field(default_factory=list)
    parts: frozenset[str] = planner.ALL_PARTS
    whole: bool = False


class LinuxRicerApp(Adw.Application):
    def __init__(self) -> None:
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        GLib.set_application_name(APP_NAME)
        paths.ensure_app_dirs()
        self.settings = Settings()
        L.setup(self.settings.get("log_to_file"), self.settings.get("debug"))
        self.engine = Engine(self.settings)  # before the rice is saved: it takes the ticks out of older rice files
        self.drifts: list[drift.Drift] = []  # what no longer is as it was applied
        self.rice = Rice()
        if not self.rice.load():
            from ..core.state import pick_installed_fonts
            self.rice.fonts = pick_installed_fonts(self.rice.fonts)
            self.first_run = True
            self.rice.save()
        else:
            self.first_run = False
        self.env: E.Environment = E.session()  # the rest follows with refresh_detection()
        self.env_ready = False
        self.detections: dict[str, Any] = {}
        self.window = None
        self.walls = Walls()
        self.library = Library()
        self.previous: dict[str, Any] | None = None  # the rice that was on the counter before this one
        self._css, self._colours = Gtk.CssProvider(), Gtk.CssProvider()
        self._last_css: dict[Gtk.CssProvider, str] = {}
        self._style_id = 0
        self._half: tuple[dict | None, Any] = (None, None)  # colours other_half() made, and what they were made from
        self.fonts = GetFonts(self)
        self._listeners: dict[str, list[Callable]] = {}
        self._save_id = 0
        self.snapshot_busy = False
        self._after_snapshot: list[Callable] = []
        self.rice.connect(self._on_rice)
        self.settings.connect(self._on_setting)

    # ------------------------------------------------------------ events
    def on(self, event: str, fn: Callable) -> None:
        self._listeners.setdefault(event, []).append(fn)

    def emit(self, event: str, *args) -> None:
        for fn in list(self._listeners.get(event, [])):
            try:
                fn(*args)
            except Exception:  # noqa: BLE001
                traceback.print_exc()

    def _on_rice(self, what: str) -> None:
        """The rice changed: palette, fonts, style, desktop, modules, wallpaper, name, or all of it (rice)."""
        self.save_rice_soon()
        if what == "rice":
            self.fonts.replaced()
        if self.settings.get("app_theme") == "rice" or self.settings.get("app_accent") == "rice":
            self._style_soon()
        self.emit("rice", what)

    def touch(self, what: str) -> None:
        self.rice.emit(what)

    def _style_soon(self) -> None:
        """A colour slider sends many changes a second: the window follows a few times a second."""
        if not self._style_id:
            def go():
                self._style_id = 0
                self.apply_app_style()
                return False
            self._style_id = GLib.timeout_add(60, go)

    @property
    def now(self) -> Rice | None:
        """The look on the desktop."""
        data = self.engine.looks.now
        if data is None:
            return None
        rice = Rice()
        rice.load_dict(data, trusted=True)
        return rice

    def is_on_desktop(self) -> bool:
        return look.same(self.rice.to_dict(), self.engine.looks.now)

    def _on_setting(self, key: str, _value) -> None:
        if key in ("color_mode", "app_theme", "app_accent", "density", "corner_style", "animations", "*"):
            self.apply_app_style()
        if key in ("log_to_file", "debug", "*"):
            L.setup(self.settings.get("log_to_file"), self.settings.get("debug"))
        self.emit("settings", key)

    def save_rice_soon(self) -> None:
        if self._save_id:
            GLib.source_remove(self._save_id)

        def save():
            self._save_id = 0
            try:
                self.rice.save()
            except (OSError, lock.Busy) as e:
                L.log.error("could not save rice: %s", e)
            return False
        self._save_id = GLib.timeout_add(400, save)

    def _watch_rice_file(self) -> None:
        """The light/dark timer switches the palette in the rice file while the
        window is open: follow it, instead of writing the old one back later."""
        self._rice_monitor = Gio.File.new_for_path(str(paths.RICE_FILE)).monitor_file(Gio.FileMonitorFlags.WATCH_MOVES, None)

        def changed(_m, _f, _o, event) -> None:
            if event not in (Gio.FileMonitorEvent.CHANGES_DONE_HINT, Gio.FileMonitorEvent.RENAMED, Gio.FileMonitorEvent.MOVED_IN):
                return
            try:
                if self.rice.sync():
                    self.engine.looks = look.Looks(self.engine.record)  # the timer applied it, so this is the look now
                    self.touch("rice")
                    self.emit("backups")
            except (OSError, RuntimeError, ValueError) as e:
                L.log.warning("could not follow the rice file: %s", e)
        self._rice_monitor.connect("changed", changed)

    # ------------------------------------------------------------ startup
    def do_startup(self) -> None:
        Adw.Application.do_startup(self)
        rubbish.keep_here()
        display = Gdk.Display.get_default()
        Gtk.IconTheme.get_for_display(display).add_search_path(str(paths.ICONS))
        # Above USER priority: ~/.config/gtk-4.0/gtk.css (often written by other tools, e.g. Open Bar) must not
        # override the app theme the user picked in Settings.
        for provider in (self._colours, self._css):
            Gtk.StyleContext.add_provider_for_display(display, provider, Gtk.STYLE_PROVIDER_PRIORITY_USER + 1)
        gs = Gtk.Settings.get_default()
        if gs is not None:
            gs.connect("notify::gtk-theme-name", lambda *_: self.settings.get("app_theme") == "system" and self.apply_app_style())
        Adw.StyleManager.get_default().connect(
            "notify::dark", lambda *_: self.settings.get("app_theme") != "rice" and self.apply_app_style())
        Gtk.Window.set_default_icon_name(APP_ID)
        self.apply_app_style()
        for name, accels, cb in (
                ("quit", ["<Control>q"], lambda *_: self.quit()),
                ("preferences", ["<Control>comma"], lambda *_: self.window and self.window.go("settings")),
                ("search", ["<Control>k", "<Control>f"], lambda *_: self.window and self.window.search()),
                ("apply-rice", ["<Control>Return"], lambda *_: self.window and self.window.apply_key()),
                ("undo", ["<Control>z"], lambda *_: self.undo_last()),
                ("about", [], lambda *_: self.show_about()),
                ("restore-original", [], lambda *_: self.restore_original()),
                ("snapshot", [], lambda *_: self.take_snapshot(title="Saved by hand")),
                ("refresh", ["F5"], lambda *_: self.refresh_detection(full=True))):
            act = Gio.SimpleAction.new(name, None)
            act.connect("activate", cb)
            self.add_action(act)
            if accels:
                self.set_accels_for_action(f"app.{name}", accels)

    def do_activate(self) -> None:
        if self.window is None:
            from .window import MainWindow
            self.window = MainWindow(self)
        self.window.present()
        if not self.env_ready and not getattr(self, "_started", False):
            self._started = True
            self._watch_rice_file()
            self.run_bg(self.engine.recover, self._after_recovery)
        self._unpack_bundled_themes()

    def _after_recovery(self, got) -> None:
        """An apply that a crash or power cut interrupted is dealt with before
        anything else looks at the desktop; then the usual start."""
        for r in [] if isinstance(got, Exception) else [r for r in got if not r.unchanged]:
            self.toast(f"“{r.txn.title}” was interrupted last time. " +
                       ("It is finished now." if r.finished else "Your previous setup is back."), timeout=10)
            for w in r.warnings:
                L.log.warning("recovery: %s", w)
        for text in store.take_notices():
            self.toast(text, timeout=10)
        self.refresh_detection(full=True)
        self.run_bg(daynight.heal_units)

    def _unpack_bundled_themes(self) -> None:
        """Unpack the bundled icon and GTK themes into ~/.local/share, in the
        background (seconds, once; at later starts only a quick check)."""
        if getattr(self, "_bundled_started", False):
            return
        self._bundled_started = True
        from ..core import bundled

        def done(rep):
            if not isinstance(rep, Exception) and rep.changed:
                self.emit("themes")
        self.run_bg(bundled.install, done)

    # -------------------------------------------------------------- style
    def _system_dark_hint(self) -> bool | None:
        """Dark or light, judged from the active GTK theme itself. Desktops like
        Xfce don't publish a dark-mode preference, so a dark theme would
        otherwise leave libadwaita in light mode."""
        from ..core.adopt import theme_is_dark
        from .app_themes import system_colors, system_theme_name
        name = system_theme_name()
        if not name or name.lower().startswith(("adwaita", "default", "highcontrast")):
            return None
        return theme_is_dark(name, system_colors(name, False))

    def apply_app_style(self) -> None:
        sm = Adw.StyleManager.get_default()
        mode = self.settings.get("color_mode")
        theme = self.settings.get("app_theme")
        if theme == "rice":
            sm.set_color_scheme(Adw.ColorScheme.FORCE_DARK if self.rice.palette.dark else Adw.ColorScheme.FORCE_LIGHT)
        elif mode in ("light", "dark"):
            sm.set_color_scheme(Adw.ColorScheme.FORCE_LIGHT if mode == "light" else Adw.ColorScheme.FORCE_DARK)
        else:
            # follow the system: the GTK theme's own darkness wins when we're wearing its colours, or when
            # the desktop has no dark-mode setting at all
            hint = self._system_dark_hint() if (theme == "system" or not sm.get_system_supports_color_schemes()) else None
            if hint is None:
                sm.set_color_scheme(Adw.ColorScheme.DEFAULT)
            else:
                sm.set_color_scheme(Adw.ColorScheme.FORCE_DARK if hint else Adw.ColorScheme.FORCE_LIGHT)
        anim = self.settings.get("animations")
        gs = Gtk.Settings.get_default()
        if gs is not None and anim in ("on", "off"):
            gs.set_property("gtk-enable-animations", anim == "on")
        elif gs is not None:
            gs.reset_property("gtk-enable-animations")
        own = self.settings.get("app_accent")
        base = style.base(theme, self.rice.palette, sm.get_dark())
        accent = self.rice.palette.accent if own == "rice" else own if C.is_hex(own) else None
        font = self.rice.fonts["ui"] if theme == "rice" and W.font_installed(self.rice.fonts["ui"]) else ""
        for provider, css in ((self._colours, style.colours(style.tones(base, accent))), (self._css, style.rules(self.settings, font))):
            if css != self._last_css.get(provider):
                self._last_css[provider] = css
                provider.load_from_string(css)
        self.emit("style")

    # --------------------------------------------------------- background
    def run_bg(self, fn: Callable[[], Any], done: Callable[[Any], None] | None = None) -> None:
        """``fn`` in a thread of its own, then ``done`` with what it gave (or its error) on the main thread."""
        job = [fn, done]  # emptied on the main thread: the other one must never be the last to let go of a widget

        def finish() -> bool:
            _fn, then, res = job
            job.clear()
            if then:
                then(res)
            return False

        def work() -> None:
            try:
                job.append(job[0]())
            except Exception as e:  # noqa: BLE001
                traceback.print_exc()
                job.append(e)
            GLib.idle_add(finish)
        threading.Thread(target=work, daemon=True).start()

    def refresh_detection(self, full: bool = False) -> None:
        def work():
            env = E.refresh() if full or not self.env_ready else E.get()
            return env, planner.installed(env)

        def done(res):
            if isinstance(res, Exception):
                return
            self.env, self.detections = res
            self.env_ready = True
            self.emit("detected")
            first_detection = not getattr(self, "_snapshotted", False)
            if first_detection and self.settings.get("snapshot_on_start"):
                self._snapshotted = True
                self.take_snapshot(startup=True)
            if not getattr(self, "_checked", False):
                self._checked = True
                if self.snapshot_busy:  # it holds the lock
                    self._after_snapshot.append(lambda: self.check_applied(startup=True))
                else:
                    self.check_applied(startup=True)
            if self.first_run or not (self.rice.wallpaper or self.rice.wallpaper_style):
                self._adopt_current_desktop()
        self.run_bg(work, done)

    # ------------------------------------------------------------ snapshots
    def take_snapshot(self, startup: bool = False, title: str = "Copy of your setup") -> None:
        if self.snapshot_busy:
            return
        self.snapshot_busy = True
        rice, env = self.rice.copy(), self.env

        def done(res):
            self.snapshot_busy = False
            if isinstance(res, Exception):
                self.toast(f"Could not save a copy of your setup: {res}")
            elif res is not None:
                if res.original:
                    self.toast("Your original setup is saved. You can always go back to it.", "Show it",
                               lambda: self.window.show_change(res.id), timeout=6)
                elif not startup:
                    self.toast("Your setup is saved.", "Show it", lambda: self.window.show_change(res.id))
                self.emit("backups")
            pending, self._after_snapshot = self._after_snapshot, []
            for fn in pending:
                fn()
        self.run_bg(lambda: self.engine.snapshot(rice, env, title, force=not startup), done)

    def rollback(self, txn) -> None:
        def done(warns):
            self.set_drifts([])
            if not isinstance(warns, Exception):
                self.window.back(self._back_to_now)
            self.emit("backups")
            if isinstance(warns, Exception):
                self.toast(f"Could not go back: {warns}")
            elif warns:
                W.alert(self.window, "Back, with warnings", "\n\n".join(warns[:12]), [("ok", "OK", None)])
            else:
                self.toast(f"Back to “{txn.title}”. Restart open apps to see it everywhere.", timeout=6)
        rice, env = self.rice.copy(), self.env
        self.run_bg(lambda: self.engine.rollback(txn, rice, env), done)

    def _back_to_now(self) -> None:
        """After going back, the rice that is on the desktop again is also the one on the counter."""
        if self.engine.looks.now is not None:
            self.rice.load_dict(self.engine.looks.now, trusted=True)
            self.touch("rice")

    def confirm_rollback(self, txn) -> None:
        import time
        when = time.strftime("%d %b %Y, %H:%M", time.localtime(txn.created))
        W.ask(self.window, f"Go back to “{txn.title}”?",
              f"Every config file and setting LinuxRicer manages goes back to how it was on {when}. "
              "A copy of today is saved first, so you can undo this too.", "Go back", lambda: self.rollback(txn), danger=True)

    def restore_original(self) -> None:
        from ..engine import snapshot
        orig = snapshot.original()
        if orig is None:
            self.toast("Your original setup has not been saved yet.")
            return
        self.confirm_rollback(orig)

    def _adopt_current_desktop(self) -> None:
        """On first run, start from what the user already has (read-only):
        wallpaper, fonts and GTK/icon/cursor themes. Applying a fresh rice
        then never changes these unexpectedly."""
        from pathlib import Path

        def gather():
            cur = desktop.current(self.env)
            pal = None
            if self.first_run:
                from ..core import adopt
                from .app_themes import system_colors
                theme = cur.get("gtk_theme") or ""
                cols = system_colors(theme, False) if theme else {}
                hint = adopt.theme_is_dark(theme, cols) if theme else None
                if hint is None and cur.get("color_scheme"):
                    hint = cur["color_scheme"] == "prefer-dark"
                if theme.lower().startswith(("adwaita", "default")) or not theme:
                    from ..core.schemes import by_name
                    pal = by_name("Adwaita Dark" if hint else "Adwaita Light")
                    pal = pal.copy() if pal else None
                else:
                    pal = adopt.known_palette(theme, hint) or adopt.palette_from_colors(theme, cols)
                if pal is None and hint is not None:  # a theme we can't read (e.g. compiled into a gresource)
                    from ..core.schemes import by_name
                    base = by_name("Adwaita Dark" if hint else "Adwaita Light")
                    pal = base.copy() if base else None
            return cur, pal

        def done(res):
            if isinstance(res, Exception):
                return
            cur, pal = res
            changed = False
            if pal is not None:
                # start from the look the user already has, not from a stock preset. A theme that *is* one of
                # our presets (e.g. CyberNetrunner) brings the preset's style and per-target layouts too.
                from ..core.state import shipped_rices
                preset = next((d for d in shipped_rices() if d["palette"]["name"] == pal.name), None)
                if preset is not None:
                    fonts, desk, wall = dict(self.rice.fonts), dict(self.rice.desktop), self.rice.wallpaper
                    self.rice.load_dict(preset, trusted=True)
                    self.rice.fonts, self.rice.desktop, self.rice.wallpaper = fonts, desk, wall
                self.rice.palette = pal
                self.rice.name = "My current setup"
                self.toast(f"Started from your current theme: {cur.get('gtk_theme') or pal.name}")
            wp = cur.get("wallpaper", "")
            if not self.rice.wallpaper and wp and Path(wp).is_file():
                self.rice.wallpaper, self.rice.wallpaper_style = wp, ""
                changed = True
            if self.first_run:
                ui = desktop.split_font(cur.get("font", ""))
                mono = desktop.split_font(cur.get("mono_font", ""))
                if ui:
                    self.rice.fonts.update(ui=ui[0], ui_size=ui[1], doc=ui[0], doc_size=ui[1], title=ui[0])
                if mono:
                    self.rice.fonts.update(mono=mono[0], mono_size=mono[1])
                for k, name in _your_themes(cur).items():
                    if name and not self.rice.desktop.get(k):
                        self.rice.desktop[k] = name
                self.first_run = False
                changed = True
            if self.engine.looks.now is None and changed:
                self.engine.looks.set(self.rice.to_dict())  # nothing was applied yet: this is what is on the desktop
                for t in history.list_transactions():
                    if t.kind == "snapshot" and self.engine.looks.of(t) == (None, None):
                        self.engine.looks.note(t.id, self.engine.looks.now, self.engine.looks.now)
                self.emit("backups")
            if changed or pal is not None:
                self.touch("rice")
        self.run_bg(gather, done)

    def relevant(self, m) -> bool:
        return not self.env_ready or planner.relevant(m, self.env)

    # -------------------------------------------------------------- toasts
    def toast(self, text: str, button: str | None = None, on_button: Callable | None = None, timeout: int = 4) -> None:
        if self.window is None:
            return
        t = Adw.Toast(title=GLib.markup_escape_text(text), timeout=timeout, priority=Adw.ToastPriority.HIGH)  # what you just did comes first
        if button and on_button:
            t.set_button_label(button)
            t.connect("button-clicked", lambda *_: on_button())
        self.window.toasts.add_toast(t)

    # ----------------------------------------------------------- picking a rice
    def choose(self, data: dict[str, Any], source: Gtk.Widget | None = None) -> None:
        """Put a rice on the counter. Nothing on the desktop changes."""
        new = Rice()
        try:
            new.load_dict(data, trusted=True)
        except (ValueError, TypeError) as e:
            W.alert(self.window, "Not a valid rice", str(e), [("ok", "OK", None)])
            return
        was, fit = self.rice.to_dict(), self.fit(new)

        def change():
            self.previous = was
            self.rice.load_dict(new.to_dict(), trusted=True)
            self.touch("rice")
            self.fonts.expect(fit)
        self.window.pour(source, change)

    def other_half(self) -> None:
        """The rice on the counter, light instead of dark or the other way round. Twice is back to where you were."""
        was, before = self.rice.to_dict(), self.rice.palette.copy()
        made, back = self._half

        def change():
            self.previous = was
            daynight.turn(self.rice, back if made == was["palette"] else None)
            self._half = (self.rice.palette.to_dict(), before)
            self.touch("palette")  # and only that: fonts on their way still arrive
        self.window.pour(None, change)

    def fit(self, new: Rice) -> Fit:
        """Make a rice fit this computer: a font you don't have never replaces yours, and rices leave your icon,
        pointer and app themes alone. Give the answer to ``fonts.expect()`` once the rice is on the counter."""
        fit = self.fonts.fit(new)
        for k in ("gtk_theme", "icon_theme", "cursor_theme", "shell_theme"):
            new.desktop[k] = new.desktop.get(k) or self.rice.desktop.get(k, "")
        return fit

    # --------------------------------------------------------------- applying
    def targets_here(self) -> list:
        """The apps a whole rice can go to, the ones that change how the computer starts last."""
        found = [m for m in M.all_modules() if self.detections.get(m.id) and self.detections[m.id].installed and self.relevant(m)]
        return sorted(found, key=lambda m: m.boot)

    def ready(self) -> bool:
        if not self.env_ready:
            self.toast("Still looking at your system…")
        return self.env_ready

    def apply_rice(self) -> None:
        """The whole rice, to every app with a tick."""
        if not self.ready():
            return
        ids = [planner.APPEARANCE, *([planner.WALLPAPER] if self.rice.wallpaper or self.rice.wallpaper_style else []),
               *(m.id for m in self.targets_here() if self.module_on(m) and (not m.needs_admin or self.settings.get("allow_system")))]
        self.start(Job(f"Rice “{self.rice.name}”", ids, whole=True))

    def apply_targets(self, ids: list[str], title: str, parts=planner.ALL_PARTS) -> None:
        """Only these targets (and @appearance, @wallpaper)."""
        if self.ready():
            self.start(Job(title, ids, frozenset(parts)))

    def start(self, job: Job) -> None:
        if self.window.busy or self.fonts.wait(lambda: self.start(job)):
            return
        outside = [] if job.whole or self.settings.get("allow_system") else [m for m in map(M.get, job.ids) if m and m.needs_admin]
        if outside:
            def allowed() -> None:
                self.settings.set("allow_system", True)
                self.start(job)
            self.ask_outside(outside[0].id, allowed)
            return
        boot = any(m.boot for m in map(M.get, job.ids) if m)  # never change how the computer starts without showing it first
        if self.settings.get("review_before_apply") or boot:
            self.window.review(job)
        else:
            self.carry_out(job)

    def ask_outside(self, tid: str, then: Callable[[], Any]) -> None:
        """Before the first change outside your own folder. The answer is the switch in Settings, and goes for later too."""
        m = M.get(tid)
        assert m is not None
        risk = "A mistake here can stop the computer from starting. " if m.boot else "Everybody who uses this computer sees it. " if m.category == "desktop" else ""
        copies = "A copy of what was there is kept, and Undo puts it back." if self.settings.get("backups") else "Copies are off in Settings, so Undo can only take new files away."
        W.ask(self.window, "Allow changes outside your own folder?",
              f"{m.name} belongs to the whole computer, so its files lie outside your own folder. {risk}{copies} "
              "Nothing is written before you type your password. You can turn this off again in Settings, under Safety.", "Allow it", then, danger=m.boot)

    def plan(self, job: Job, done: Callable[[Any], None]) -> None:
        """done((rice, planner.Prepared, [preview items per plan])) or done(exception)."""
        rice, env, size = self.rice.copy(), self.env, screen_size()
        also = [m.id for m in self.targets_here() if self.module_on(m)]

        def work():
            if wallgen.painted(rice):  # in the colours of today; boot menu, lock and login screens show it too
                wallgen.follow(rice, *size)
            got = planner.build(job.ids, rice, env, self.settings, job.parts, also)
            return rice, got, [actions.preview([p]) for p in got.plans]
        self.run_bg(work, done)

    def carry_out(self, job: Job) -> None:
        """Plan again from the rice of this moment, and apply."""
        if self.snapshot_busy:
            self.toast("First finishing the copy of your setup…")
            self._after_snapshot.append(lambda: self.carry_out(job))
            return
        self.window.working(job.title)

        def planned(got):
            if isinstance(got, Exception):
                self.window.worked(False)
                self.toast(f"Could not prepare the changes: {got}")
                return
            rice, prepared, _items = got
            for e in prepared.errors:
                self.toast(e)
            if not any(p.actions for p in prepared.plans):
                self.window.worked(False)
                W.alert(self.window, "Nothing to apply", "\n".join(prepared.notes) or "This would change nothing.", [("ok", "OK", None)])
                return
            if self.rice.wallpaper_style == rice.wallpaper_style:
                self.rice.wallpaper = rice.wallpaper
            self.apply_plans(prepared.plans, job.title, rice, job.whole)
        self.plan(job, planned)

    def apply_plans(self, plans: list[actions.Plan], title: str, rice: Rice | None = None, whole: bool = False,
                    on_done: Callable[[Outcome | None], None] | None = None) -> None:
        """Carry out plans that were already shown, or that need no showing."""
        rice, env = rice or self.rice.copy(), self.env
        self.window.working(title)

        def progress(frac, text):
            GLib.idle_add(lambda: (self.window.progress(frac, text), False)[1])

        def done(out):
            ok = not isinstance(out, Exception)
            self.window.worked(ok)
            if on_done:
                on_done(out if ok else None)
            if not ok:
                W.alert(self.window, "Nothing was applied" if isinstance(out, (executor.Refused, lock.Busy)) else "Something went wrong",
                        str(out), [("ok", "Close", None)])
                return
            res = out.result
            self.emit("backups")
            if res.warnings:
                n = len(res.warnings)
                W.alert(self.window, f"Applied, with {n} warning{'s' if n != 1 else ''}", "\n\n".join(res.warnings[:12]), [("ok", "OK", None)])
            restart = f" Restart {W.and_(out.restart)} to see it there." if out.restart else ""
            if res.txn_id:
                self.toast(f"{title}: {res.changed} change{'s' if res.changed != 1 else ''} applied.{restart}", "Undo",
                           lambda tid=res.txn_id: self.undo(tid), timeout=8)
            elif not res.warnings:
                self.toast(f"{title}: done" if res.ran else "Everything was already like this")
            self.run_bg(lambda: self.engine.settle(out, env), lambda got: self._settled(got, title))
        self.run_bg(lambda: self.engine.apply(plans, title, rice, env, progress, whole=whole), done)

    def _settled(self, got, title: str) -> None:
        """The second look, a few seconds after an apply."""
        if isinstance(got, Exception):
            L.log.warning("could not check %s: %s", title, got)
            return
        if got.repaired:
            self.emit("backups")
            self.toast(f"Something changed {_things(got.repaired)} right after the apply. LinuxRicer put "
                       f"{'it' if len(got.repaired) == 1 else 'them'} back.", timeout=8)
        if got.problems or got.left:
            W.alert(self.window, "Not everything is as applied",
                    "\n\n".join(got.problems + [f"{d.text} keeps changing back." for d in got.left[:10]]), [("ok", "OK", None)])
        self.check_applied()

    # ------------------------------------------- is it still as it was applied?
    def set_drifts(self, drifts: list[drift.Drift]) -> None:
        self.drifts = drifts
        self.emit("drift")

    def check_applied(self, startup: bool = False) -> None:
        if self.settings.get("repair") == "off":
            self.set_drifts([])
            return
        env = self.env

        def done(got):
            if got is None or isinstance(got, Exception):
                return  # no answer: leave what is shown
            self.set_drifts(got)
            if startup and self.settings.get("repair") == "auto" and any(not self.engine.record.comes_back(d) for d in got):
                self.repair(automatic=True)
        self.run_bg(lambda: self.engine.check(env), done)

    def repair(self, automatic: bool = False) -> None:
        """Put back what changed since the apply, as a change of its own."""
        drifts, env = list(self.drifts), self.env

        def done(out):
            if isinstance(out, Exception):
                self.toast(f"Could not repair: {out}")
            elif out is not None and out.result.txn_id:
                self.emit("backups")
                self.toast(f"Put back {_things(drifts)}", "Undo", lambda: self.undo(out.result.txn_id), timeout=8)
            self.check_applied()
        self.run_bg(lambda: self.engine.repair(drifts, env, automatic), done)

    def keep_drifts(self) -> None:
        drifts = list(self.drifts)
        self.run_bg(lambda: self.engine.keep(drifts), lambda _r: self.check_applied())

    def undo(self, txn_id: str) -> None:
        txn = history.get(txn_id)
        if txn is None:
            self.toast("That one no longer exists.")
            return

        # what is on the counter goes back too, unless you were already working on something else
        mine = self.rice.to_dict()
        follows = look.same(mine, self.engine.looks.now) or look.same(mine, self.engine.looks.of(txn)[1])

        def done(warns):
            if not isinstance(warns, Exception) and follows:
                self.window.back(self._back_to_now)
            self.emit("backups")
            self.emit("undone")
            if isinstance(warns, Exception):
                self.toast(f"Could not undo: {warns}")
                return
            if warns:
                W.alert(self.window, "Undone, with warnings", "\n\n".join(warns[:12]), [("ok", "OK", None)])
            else:
                self.toast(f"Undone: {txn.title}. Every file is as it was.")
            self.run_bg(lambda: self.engine.settle_undo(txn), lambda _left: self.check_applied())
        self.run_bg(lambda: self.engine.undo(txn), done)

    def undo_last(self) -> None:
        txns = [t for t in history.list_transactions() if not t.restored and t.kind != "snapshot"]
        if not txns:
            self.toast("There is nothing to undo.")
            return
        self.undo(txns[0].id)

    # ------------------------------------------------------------ helpers
    def module_on(self, m) -> bool:
        return self.engine.targets.on(m)

    def set_module_on(self, m, on: bool) -> None:
        self.engine.targets.set({m: on})

    def show_about(self) -> None:
        from .dialogs import about
        about(self.window)


def _your_themes(cur: dict[str, str]) -> dict[str, str]:
    """The themes you had. One LinuxRicer made follows the rice, so it doesn't count; its icons stand on yours."""
    out = {k: cur.get(k) or "" for k in ("gtk_theme", "icon_theme", "cursor_theme")}
    return {k: v if not themes.ours(v) else system.yours(v) if k == "icon_theme" else "" for k, v in out.items()}


def _things(drifts: list[drift.Drift]) -> str:
    return drifts[0].name if len(drifts) == 1 else f"{len(drifts)} things"


def main(argv: list[str] | None = None) -> int:
    import sys
    app = LinuxRicerApp()
    return app.run(argv if argv is not None else sys.argv)
