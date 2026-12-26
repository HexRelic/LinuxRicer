"""Two lists on the Apps page: GNOME Shell extensions, and what Flatpak apps may see."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk  # noqa: E402

from ...core import flatpak, gnome_ext, packages, runner  # noqa: E402
from .. import widgets as W  # noqa: E402
from ..panels import command, install_packages  # noqa: E402

MANAGER = "com.mattjakeman.ExtensionManager"


class Sheet:
    def __init__(self, win, title: str, about: str, tool: Gtk.Widget | None = None) -> None:
        self.win, self.app = win, win.app
        self.body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        head = W.hbox(W.vbox(W.h2(title), W.lead(about), hexpand=True), tool, gap=16, margin_bottom=14)
        from gi.repository import Adw
        inner = W.vbox(head, self.body, css=["lr-wall"], margin_top=26, margin_start=28, margin_end=28, margin_bottom=170)
        self.widget = Adw.Clamp(maximum_size=860, child=inner)

    def item(self, glyph: str, name: str, sub: str, *tail: Gtk.Widget | None, tag: str = "", under: Gtk.Widget | None = None) -> Gtk.Widget:
        title = W.hbox(W.label(name, ellipsize=True), W.label(tag, "lr-tag") if tag else None, gap=9)
        line = W.hbox(W.icon(glyph, 18), W.vbox(title, W.label(sub, "lr-small", wrap=True, lines=2, ellipsize=True), hexpand=True), *tail, gap=14)
        for t in tail:
            if t is not None:
                t.set_valign(Gtk.Align.CENTER)
        box = W.vbox(line, under, gap=8, css=["lr-item"])
        self.body.append(box)
        return box


class Extensions(Sheet):
    def __init__(self, win) -> None:
        super().__init__(win, "GNOME extensions", "Turn them on and off here. LinuxRicer never downloads extensions itself.",
                         W.button("Look again", lambda: self.load(), "refresh"))
        self.switches: dict[str, Gtk.Switch] = {}
        self.load()

    def load(self) -> None:
        self.app.run_bg(gnome_ext.list_extensions, self._fill)

    def _fill(self, exts) -> None:
        W.clear(self.body)
        self.switches = {}
        exts = [] if isinstance(exts, Exception) else exts
        if not exts:
            self.body.append(W.lead("No extensions were found. Is GNOME Shell running?"))
        for e in exts:
            sw = self.switches[e.uuid] = Gtk.Switch(active=e.enabled)
            W.named(sw, e.name)
            sw.connect("state-set", lambda s, on, u=e.uuid, n=e.name: self._toggle(s, on, u, n))
            gear = W.round_button("settings", f"Settings of {e.name}", lambda u=e.uuid: gnome_ext.open_prefs(u)) if e.has_prefs else None
            self.item("puzzle", e.name, e.description or e.uuid, gear, sw, tag="Yours" if e.user else "")
        self.win.memory["extensions"] = len(exts)
        self._more({e.uuid for e in exts})

    def _toggle(self, sw: Gtk.Switch, on: bool, uuid: str, name: str) -> bool:
        def done(res) -> None:
            if isinstance(res, Exception) or not res.ok:
                sw.set_active(not on)
                self.app.toast(f"{name} could not be changed. Is GNOME Shell running?")
            else:
                sw.set_state(on)
        if on == sw.get_state():
            return False
        self.app.run_bg(lambda: gnome_ext.set_enabled(uuid, on), done)
        return True

    def _more(self, have: set[str]) -> None:
        env = self.app.env
        self.body.append(W.h3("Good for ricing"))
        for r in gnome_ext.RECOMMENDED:
            if r["uuid"] in have:
                continue
            pk = r["pkgs"].get(env.family, [])
            cmd = packages.display_command(env, pk) if pk else None
            self.item("puzzle", r["name"], r["why"], None if cmd else W.label("In Extension Manager", "lr-small"),
                      under=command(self.win, cmd, lambda pk=pk, n=r["name"]: install_packages(self.win, n, lambda: packages.run_install(env, pk), self.load)) if cmd else None)
        if env.has_flatpak:
            here, scope = MANAGER in env.flatpaks, self.app.settings.get("flatpak_scope")
            self.item("package", "Extension Manager", "Browse and install extensions, from Flathub",
                      W.button("Open", lambda: runner.spawn_detached(["flatpak", "run", MANAGER]), "external", "small") if here else None,
                      under=None if here else command(self.win, packages.flatpak_display(MANAGER, scope), lambda: install_packages(
                          self.win, "Extension Manager", lambda: packages.run_flatpak(MANAGER, scope), self.load)))


class Flatpaks(Sheet):
    def __init__(self, win) -> None:
        super().__init__(win, "Flatpak apps", "They run in a box and can't see your themes, unless you let them.")
        self.all: W.Switch | None = None
        self.load()

    @property
    def scope(self) -> str:
        return self.app.settings.get("flatpak_scope")

    def load(self) -> None:
        if not self.app.env.has_flatpak:
            W.clear(self.body)
            self.body.append(W.lead("Flatpak is not on this computer." if self.app.env_ready else "Looking at your system…"))
            return
        scope, ids = self.scope, sorted(self.app.env.flatpaks)

        def work():
            return flatpak.themes_exposed(scope), flatpak.current_env("GTK_THEME", scope), flatpak.show(None, scope), flatpak.app_names(set(ids))

        def done(got) -> None:
            if not isinstance(got, Exception):
                self._fill(ids, *got)
        self.app.run_bg(work, done)

    def _fill(self, ids, exposed: bool, forced: str | None, raw: str, names: dict[str, str]) -> None:
        W.clear(self.body)
        self.all = W.Switch("Let all of them read my themes", exposed, self._expose, "Read only: your GTK 4 colours, themes and icons. The target All other Flatpak apps does it with every rice")
        self.theme = W.entry(forced or "", hint="Leave empty for none", most=120, on_enter=self._force, name="GTK_THEME")
        self.body.append(self.all)
        self.body.append(W.field("Force one theme on older apps (GTK_THEME)", W.hbox(self.theme, W.button("Set", lambda: self._force(self.theme.get_text())), gap=8),
                                 "This can break newer apps. The colours from your rice work without it, once they may read your themes, so an apply takes it back unless you choose it there."))
        self.body.append(W.h3("One by one"))
        for i in ids:
            self.item("package", names.get(i, i), i, W.button("Let it", lambda i=i: self._run(
                lambda: flatpak.expose_themes(True, self.scope, i), f"{names.get(i, i)} can read your themes."), "", "small"),
                W.button("Reset", lambda i=i: self._reset(i, names.get(i, i)), "undo", "small"))
        if not ids:
            self.body.append(W.lead("There are none on this computer."))
        self.body.append(W.h3("What is set now"))
        self.body.append(W.vbox(W.code_view(raw.strip() or "(nothing)", 220), margin_top=8))

    def _run(self, fn, said: str) -> None:
        def done(res) -> None:
            bad = isinstance(res, Exception) or not res.ok
            self.app.toast(f"That did not work: {getattr(res, 'err', res)}"[:160] if bad else said)
            self.load()
        self.app.run_bg(fn, done)

    def _expose(self, on: bool) -> None:
        self._run(lambda: flatpak.expose_themes(on, self.scope), "Flatpak apps can read your themes." if on else "Flatpak apps can't read your themes any more.")

    def _force(self, text: str) -> None:
        v = text.strip()
        if v and not all(ch.isalnum() or ch in "-_.+ " for ch in v):
            self.app.toast("That is not a theme name.")
            return
        self._run(lambda: flatpak.set_env("GTK_THEME", v or None, self.scope), f"Older Flatpak apps use {v}." if v else "No theme is forced.")

    def _reset(self, aid: str, name: str) -> None:
        W.ask(self.win, f"Reset {name}?", f"Every permission you changed for {aid} goes back to how it came.", "Reset",
              lambda: self._run(lambda: flatpak.reset_app(aid, self.scope), f"{name} is as it came."), danger=True)
