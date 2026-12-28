"""Opens everything the window has, for test_ui.py, and prints the names of the
controls it finds in each place."""

import _ui_drive as D  # first: a throw-away HOME, no desktop session

from pathlib import Path

from gi.repository import GdkPixbuf

from linuxricer import modules as M
from linuxricer.core import env as E
from linuxricer.core import flatpak, gnome_ext, history, packages, paths, state
from linuxricer.engine.drift import Drift
from linuxricer.modules import login
from linuxricer.ui import dialogs, screens
from linuxricer.ui import widgets as W

# A computer that has a bit of everything, the same on every machine
APPS = [m.id for m in M.all_modules()]
MISSING = ("kitty", "obsidian")  # one from the system's store, one from Flathub
D.pretend([i for i in APPS if i not in MISSING])
_detect = E.detect


def detect(*a, **k):
    e = _detect(*a, **k)
    e.distro_id, e.distro_name, e.family, e.pkg_manager = "debian", "Debian GNU/Linux", "debian", "apt-get"
    e.session, e.desktop, e.desktop_label, e.desktops = "wayland", "gnome", "GNOME", ["gnome"]
    e.has_flatpak, e.flatpaks = True, {"org.example.App"}
    return e


E.detect = detect
packages.store = lambda _m: frozenset()  # not the one of the computer this runs on
login.manager = lambda: "gdm"
gnome_ext.list_extensions = lambda: [gnome_ext.Extension("dock@example", "Example dock", "", Path("/"), True, True, True)]
flatpak.themes_exposed = lambda *_a: False
flatpak.current_env = lambda *_a: None
flatpak.show = lambda *_a: ""
flatpak.app_names = lambda ids: {"org.example.App": "Example app"}
for d, inside in ((".themes/Mine", "gtk-3.0/gtk.css"), (".themes/Mine", "gnome-shell/gnome-shell.css"), (".themes/Mine", "xfwm4/themerc"),
                  (".icons/Mine", "index.theme"), (".icons/Mine", "cursors/left_ptr")):
    f = paths.HOME / d / inside
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("[Icon Theme]\nName=Mine\nDirectories=\n" if f.name == "index.theme" else "")
(paths.HOME / "Pictures").mkdir()
GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, 32, 20).savev(str(paths.HOME / "Pictures/hill.png"), "png", [], [])
(paths.CONFIG / "tmux").mkdir(parents=True)
(paths.CONFIG / "tmux/tmux.conf").write_text("set -g mouse on\n")

places: dict = {}
D.out["places"], D.out["options"], D.out["keys"], D.out["blank"], D.out["tall"] = places, {}, {}, [], []
D.out["drawings"] = sorted(set(APPS) ^ set(screens.SCREENS))


def steps(app):
    yield lambda: app.env_ready and app.window and not app.snapshot_busy
    win = app.window
    app.settings.set("package_mode", "pkexec")
    app.settings.set("review_before_apply", False)
    app.engine.LOOKS = (0.1,)

    def note(place: str, root) -> None:
        places[place] = sorted({*places.get(place, []), *D.controls(root)})
        D.out["tall"] += [f"{place}: {t}" for t in D.tall(root)]

    def open_folds():
        """Folds can hold folds."""
        for _ in range(4):
            shut = [w for w in D.inside(win) if isinstance(w, W.Fold) and not w.head.get_active()]
            if not shut:
                return
            for w in shut:
                w.head.set_active(True)
            yield lambda shut=shut: all(w.inside.get_child().get_mapped() for w in shut if w.get_root())  # they slide open

    def question(place: str, name: str, root=None):
        """What is asked when ``name`` is clicked."""
        D.press(root or win, name)
        yield lambda: win.get_visible_dialog() is not None and D.controls(win.get_visible_dialog())
        note(place, win.get_visible_dialog())
        win.get_visible_dialog().force_close()
        yield lambda: win.get_visible_dialog() is None

    # ---- always there
    note("header", win)
    pop = next(iter(win.menu.values())).get_ancestor(D.Gtk.Popover)
    pop.popup()
    yield 0.05
    note("menu", pop)
    pop.popdown()
    for name in app.list_actions():
        D.out["keys"][name] = app.get_accels_for_action(f"app.{name}")

    # ---- Look
    app.choose(app.library.find("Sea Aquarium").data)
    yield 0.1
    note("counter", win.shelf)
    note("counter", win.face)
    for tab in ("colors", "wallpaper", "fonts", "windows", "themes"):
        win.show_tab(tab)
        yield 0.1
        yield from open_folds()
        if tab == "wallpaper":
            yield lambda: "hill" in " ".join(D.controls(win.panel)).lower()
        note(tab, win.panel)
    for kind in ("Icons", "Pointer", "Apps", "Shell", "Borders"):
        D.press(win.panel, kind) if kind != "Icons" else None
        next(w for w in D.inside(win.panel) if D.words(w) == kind and hasattr(w, "set_active")).set_active(True)
        yield lambda: "Move Mine to the trash" in D.controls(win.panel)
        note("themes", win.panel)
    yield from question("themes: trash", "Move Mine to the trash", win.panel)
    note("monitor", win.monitor)
    win.compare()
    yield lambda: "Compare now and new" in D.controls(win.monitor)
    note("monitor", win.monitor)
    win.compare()

    # ---- the choices, the numbers and the switches of every app
    win.go("apps")
    yield 0.1
    yield from open_folds()
    note("apps", win.panel)
    note("apps", win._pages["apps"].widget)
    win.open_cat("terminals")
    yield 0.05
    note("apps: one group", win.panel)
    for m in M.all_modules():
        win.open_app(m.id)
        yield 0.01
        have = D.controls(win.panel)
        D.out["options"][m.id] = [o.label for o in m.options if not any(o.label in h for h in have)
                                  and not any(o.label == w.get_text() for w in D.inside(win.panel) if isinstance(w, D.Gtk.Label))]
        if len(have) < 3:
            D.out["blank"].append(m.id)
    for mid in MISSING:
        win.open_app(mid)
        yield 0.2
        note("app: missing", win.panel)
        yield from question("app: how to install", "How to install", win.panel)
    app.apply_targets(["btop"], "btop")
    yield lambda: any(t.kind != "snapshot" for t in history.list_transactions()) and not win.busy
    win.go("apps")
    for mid in ("btop", "tmux"):  # one that was applied, and one the real program can draw
        win.open_app(mid)
        yield 0.1
        yield from open_folds()
        yield lambda: any(c.startswith("~/") for c in D.controls(win.panel))  # the plan is made in the background
        for w in D.inside(win.panel):
            if D.words(w).startswith("~/") and isinstance(w, D.Gtk.ToggleButton):
                w.set_active(True)
        yield lambda: "Copy" in D.controls(win.panel)
        note("app", win.panel)
    for cat, sign in (("@ext", "Example dock"), ("@flat", "Let it")):
        win.open_cat(cat)
        yield lambda sign=sign: sign in D.controls(win)
        note({"@ext": "extensions", "@flat": "flatpak"}[cat], win._pages["apps"].sheet.widget)
    yield from question("flatpak: reset", "Reset")

    # ---- Rices
    app.rice.name = "Mine"
    state.save_profile(app.rice, "Mine")
    app.library.reload()
    app.emit("library")
    win.go("rices")
    yield 0.2
    note("rices", win)
    for place, name in (("rices: save", "Save this look…"), ("rices: file", "Save as a file…"), ("rices: delete", "Delete Mine")):
        yield from question(place, name)
    for rice, name in (("Christmas Night", "Let it snow"), ("New Year", "Light the fireworks")):
        app.choose(app.library.find(rice).data)
        yield 0.1
        note("rices: over the desktop", win.panel)
        sky = next(w for w in D.inside(win.panel) if isinstance(w, D.Gtk.Switch) and D.words(w) == name)
        sky.set_active(not sky.get_active())
        yield 0.2
        D.out.setdefault("sky", []).append([name, win.monitor.new.skin.sky, app.module_on(M.get("sky"))])
    app.choose(app.library.find("Fumetti").data)
    yield 0.1
    app.rice.style["radius"] = 3
    for button in ("Dark", "Light"):  # the same rice at the other end of the day, and back
        D.press(win.face, button)
        yield 0.1
        D.out.setdefault("halves", []).append([app.rice.name, app.rice.palette.name, app.rice.palette.dark, app.rice.style["radius"]])
    app.choose(app.library.find("Nordic Calm").data)
    yield lambda: not app.fonts.now and not app.fonts.queue  # its fonts take the place of yours when they are here
    was = app.rice.to_dict()
    for button in ("Light", "Dark"):  # a rice without a second half gets one made from its colours
        D.press(win.face, button)
        yield 0.1
        D.out["halves"].append([app.rice.name, app.rice.palette.dark])
    D.out["halves"].append([k for k, v in app.rice.to_dict().items() if v != was[k] and k != "saved"])
    lock = next(w for w in D.inside(win.panel) if isinstance(w, D.Gtk.Switch) and D.words(w) == "The login screen too")
    for answer in ("Not now", "Theme it"):
        lock.set_active(True)
        yield lambda: win.get_visible_dialog() is not None and D.controls(win.get_visible_dialog())
        note("rices: login", win.get_visible_dialog())
        D.press(win.get_visible_dialog(), answer)
        yield lambda: win.get_visible_dialog() is None
        D.out.setdefault("login", []).append([lock.get_active(), app.settings.get("allow_system"), app.module_on(M.get("gdm")), app.module_on(M.get("sddm"))])
    lock.set_active(False)
    app.settings.set("allow_system", False)
    app.choose(app.library.find("Sea Aquarium").data)
    yield 0.1
    D.press(win.panel, "Take only parts…")
    yield 0.1
    note("parts", win)
    win.mix.stop()

    # ---- History: the change, a copy, and the original
    win.go("history")
    app.take_snapshot(title="Saved by hand")
    yield lambda: not app.snapshot_busy and len(history.list_transactions()) >= 3
    for t in history.list_transactions():
        win.show_change(t.id)
        yield 0.1
        yield from open_folds()
        place = "history: a change" if t.kind != "snapshot" else "history: the original" if t.original else "history: a copy"
        note(place, win.panel)
        note(place, win.face)
        for name in ("Undo only this", "Use as my original", "Delete"):
            if name in D.controls(win.panel):
                yield from question(f"history: {name}", name, win.panel)

    # ---- Settings
    win.go("settings")
    yield 0.1
    note("settings", win)
    for name in ("Reset settings", "Start fresh"):
        yield from question(f"settings: {name}", name)
    page = win._pages["settings"]
    for name in ("With the sun", "My own"):
        next(w for w in D.inside(page.widget) if D.words(w) == name and hasattr(w, "set_active")).set_active(True)
    yield 0.1
    note("settings", win)

    # ---- windows of their own
    for place, show in (("drifts", lambda: dialogs.drifts(win)), ("tour", lambda: dialogs.tour(win)), ("about", lambda: dialogs.about(win)),
                        ("licence", lambda: dialogs.licence(win)), ("credits", lambda: dialogs.credits(win)),
                        *((f"legal: {d}", lambda d=d: dialogs.legal_doc(win, d)) for d in ("privacy", "terms", "notice"))):
        if place == "drifts":
            win.go("look")
            app.set_drifts([Drift("a", "files", "tmux.conf")])
            yield lambda: D.controls(win.notice)
            note("notice", win.notice)
        dlg = show()
        yield lambda dlg=dlg: D.controls(dlg)
        note(place, dlg)
        dlg.force_close()
        yield lambda: win.get_visible_dialog() is None
    app.set_drifts([])
    win.search()
    yield lambda: win.get_visible_dialog() is not None and D.controls(win.get_visible_dialog())
    note("find anything", win.get_visible_dialog())
    win.get_visible_dialog().force_close()

    # ---- what will change
    app.settings.set("review_before_apply", True)
    app.apply_rice()
    yield lambda: any("Apply" in c for c in D.controls(win.foot))
    note("review", win.panel)
    note("review", win.foot)
    win.cancel()

    # ---- as narrow as a phone
    win.set_default_size(360, 700)
    yield lambda: win.tiny
    D.out["narrow"] = {}
    for page in ("look", "apps", "rices", "history", "settings"):
        win.go(page)
        yield 0.3
        D.out["narrow"][page] = win.get_content().measure(D.Gtk.Orientation.HORIZONTAL, -1)[0]
    note("narrow", win)


D.run(steps)
