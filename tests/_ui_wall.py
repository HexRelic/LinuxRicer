"""What a rice says about GTK programs must not reach LinuxRicer's own window, for test_ui.py: ~/.config/gtk-4.0/gtk.css is read by
every GTK 4 program, and on Xfce, Cinnamon and MATE it holds a whole theme. Then the same window with a wide font and a long message."""

import _ui_drive as D  # first: a throw-away HOME, no desktop session

from gi.repository import Adw, Gtk

from linuxricer.core import actions, paths, state
from linuxricer.engine import planner
from linuxricer.engine.drift import Drift
from linuxricer.modules import gtk
from linuxricer.ui import dialogs, skin

out = D.out
out["looks different"], out["rows"], out["notice"], out["tall"], out["kinds"] = [], {}, [], [], []
def small_things(win) -> None:
    """What is only there for a moment: the note under the pointer, and the menu of a field."""
    note, field, box = Gtk.Box(css_name="tooltip", css_classes=["background"]), Gtk.Entry(text="a word"), Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    note.append(Gtk.Label(label="Change Snow and fireworks"))
    box.append(note)
    box.append(field)
    Adw.Dialog(child=box).present(win)
    field.get_delegate().activate_action("menu.popup", None)


WAYS = (Gtk.Orientation.HORIZONTAL, Gtk.Orientation.VERTICAL)


def sheets(app) -> dict[str, str]:
    """The files of a few rices, and the two themes a rice without drawings builds on."""
    found = {}
    for name in ("Wildstyle Graffiti", "Christmas Night", "Fumetti", "Nordic Calm"):
        r = state.Rice()
        r.load_dict(app.library.find(name).data, trusted=True)
        for p in planner.build(["gtk_colors"], r, app.env).plans:
            for a in p.actions:
                if isinstance(a, actions.FileWrite) and "gtk-4.0" in str(a.path):
                    found[name] = a.resolve(None).decode()
        c = r.palette.roles()
    pal = gtk.gtk4_palette(c, True)
    found["theme"] = (gtk.TEMPLATES / "gtk-theme/gtk-4.0/gtk.css").read_text().replace("/*@@PALETTE@@*/", pal) + gtk.pasteup_css(gtk.pasteup_literals(c))
    found["graffiti theme"] = (gtk.TEMPLATES / "wildstyle-theme/gtk-4.0/gtk.css").read_text().replace(
        "/*@@PALETTE@@*/", gtk.wildstyle_palette(c, True) + pal).replace("/*@@PASTEUP@@*/", gtk.pasteup_css(gtk.WILDSTYLE_VARS))
    return found


def looks(root) -> dict:
    """The colour of the words and the size of everything on the screen."""
    return {w: (w.get_color().to_string(), *(w.measure(way, -1)[1] for way in WAYS)) for w in D.inside(root) if w.get_mapped()}


def steps(app):
    yield lambda: app.env_ready and app.window and not app.snapshot_busy
    win, gs = app.window, Gtk.Settings.get_default()
    gs.props.gtk_enable_animations = False
    app.choose(app.library.find("Wildstyle Graffiti").data)
    yield lambda: not app.fonts.now and not app.fonts.queue
    icons = Gtk.IconTheme.get_for_display(win.get_display())  # GTK 4.18 paints a symbol it doesn't know as one in the grey of its file
    own = [f.stem for f in (paths.ICONS / "hicolor/scalable/actions").glob("lr-*.svg")]
    out["symbols"] = [len(own), [n for n in own if not icons.lookup_icon(n, None, 16, 1, Gtk.TextDirection.NONE, 0).is_symbolic()]]
    out["folder"] = skin.icon_theme("Not installed here").has_icon("folder")
    made = sheets(app)
    out["sheets"] = {k: len(v) for k, v in made.items()}
    places = {"colours": lambda: (win.go("look"), win.show_tab("colors")), "themes": lambda: win.show_tab("themes"), "apps": lambda: win.go("apps"),
              "settings": lambda: win.go("settings"), "small things": lambda: small_things(win), "about": lambda: (win.get_visible_dialog().force_close(), dialogs.about(win))}
    app.set_drifts([Drift("a", "files", "tmux.conf")])
    app.toast("Applied", "Undo", lambda: None, timeout=0)  # it stays: libadwaita 1.9 crashes when a message is dismissed while it slides in
    for place, go in places.items():
        go()
        yield 0.8
        for name, text in made.items():
            sheet = Gtk.CssProvider()
            sheet.load_from_string(text)
            before = looks(win)
            out["kinds"] = sorted({*out["kinds"], *(w.get_css_name() for w in before)})
            Gtk.StyleContext.add_provider_for_display(win.get_display(), sheet, Gtk.STYLE_PROVIDER_PRIORITY_USER)
            yield 0.1
            after = looks(win)
            Gtk.StyleContext.remove_provider_for_display(win.get_display(), sheet)
            yield 0.05
            for w, was in before.items():
                if w in after and after[w] != was and not isinstance(w, Gtk.Window) and not w.get_first_child():
                    up = w.get_parent()
                    out["looks different"].append(f"{place}, {name}: {up.get_css_name()} {up.get_css_classes()} > {w.get_css_name()} {w.get_css_classes()} “{D.words(w)[:24]}”: {was} became {after[w]}")
    win.get_visible_dialog().force_close()
    yield lambda: win.get_visible_dialog() is None

    # ---- a wide font, and a lot to tell
    win.go("look")
    win.show_tab("colors")
    app.set_drifts([Drift(str(i), "files", f"~/.config/a-program-with-a-long-name-{i}/settings.ini") for i in range(5)])
    for size in (9, 12, 15):
        gs.props.gtk_font_name = f"DejaVu Sans {size}"
        yield 0.4
        out["rows"][size] = [win.mixer.slots[k].get_height() for k in list(win.mixer.slots)[:10]]
        line = win.notice_text.create_pango_layout("Xg").get_pixel_size()[1]
        out["notice"].append([size, win.notice.get_child().get_height(), 2 * line + 18])
        out["tall"] += D.tall(win.notice)


D.run(steps)
