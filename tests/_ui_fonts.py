"""The fonts of a rice in the real window, for test_ui.py: they come in the
background and replace yours, unless you changed your mind meanwhile."""

import _ui_drive as D  # first: a throw-away HOME, no desktop session

from linuxricer.core import history

out = D.out
D.pretend(("kitty",))
SLOTS = ("ui", "doc", "mono", "title")


def rice(app, name: str, ui: str, doc: str, mono: str = "JetBrains Mono", title: str = "P052") -> dict:
    data = dict(app.library.find("Sea Aquarium").data, name=name)
    data["fonts"] = {"ui": ui, "doc": doc, "mono": mono, "title": title, "ui_size": 13, "doc_size": 12, "mono_size": 11, "title_size": 10}
    return data


def steps(app):
    yield lambda: app.env_ready and app.window and not app.snapshot_busy
    win, f = app.window, app.fonts
    app.settings.set("review_before_apply", False)
    app.engine.LOOKS = (0.1,)
    app.rice.fonts.update(ui="DejaVu Sans", ui_size=9, doc="DejaVu Sans", mono="DejaVu Sans Mono", title="DejaVu Sans")

    def now() -> list:
        return [app.rice.fonts[s] for s in SLOTS]

    # yours stand in, then the rice has its own; one that is not free gets the one that looks like it
    app.choose(rice(app, "One", "Cinzel", "Georgia", "SF Mono", "Iowan Old Style"))
    yield 0.05
    out["at first"], out["line"] = now(), win.face.sub.get_text()
    yield lambda: not f.on_the_way
    out["then"], out["size"], out["got"] = now(), app.rice.fonts["ui_size"], list(D.got)
    out["told"] = [t for t in out["toasts"] if "GitHub" in t]

    # an apply waits for them
    D.got.clear()
    app.choose(rice(app, "Two", "Poppins", "Cinzel"))
    app.apply_rice()
    out["waits"] = [win.busy, out["toasts"][-1]]
    yield lambda: not win.busy and app.is_on_desktop()
    out["applied with"] = [app.now.fonts["ui"], D.got[:]]
    yield lambda: any("Two" in t.title for t in history.list_transactions())

    # another rice, or a font you pick yourself, before they are here
    app.choose(rice(app, "Three", "Anton", "Nunito"))
    app.choose(rice(app, "Four", "Cantarell", "Vollkorn"))
    f.picked("doc")
    app.rice.fonts["doc"] = "P052"
    yield lambda: not f.now and not f.queue
    out["changed my mind"], out["left alone"] = now(), "Nunito" in D.got

    # no connection: said once, and "Try again" works
    D.broken.update(("Open Sans", "Cabin"))
    n = len(out["toasts"])
    app.choose(rice(app, "Five", "Segoe UI", "P052"))
    yield lambda: not f.now and not f.queue
    app.choose(rice(app, "Six", "Gill Sans", "P052"))
    yield lambda: not f.now and not f.queue
    out["no connection"], out["keeps"] = out["toasts"][n:], now()[0]
    D.broken.clear()
    f.get(["Cabin"], asked=True)
    yield lambda: not f.now
    out["again"] = now()[0]

    # a font nobody can get
    n = len(out["toasts"])
    app.choose(rice(app, "Seven", "Some Font", "P052"))
    yield 0.1
    out["unknown"] = out["toasts"][n:]

    # as you set it: ask first, or never
    D.got.clear()
    n = len(out["toasts"])
    app.settings.set("get_fonts", "ask")
    app.choose(rice(app, "Eight", "Chakra Petch", "P052"))
    yield 0.4
    out["asks"] = [out["toasts"][n:], D.got[:]]
    app.apply_rice()  # and an apply doesn't wait for an answer
    out["goes on"] = win.busy
    yield lambda: not win.busy and app.is_on_desktop()
    app.settings.set("get_fonts", "off")
    n = len(out["toasts"])
    app.choose(rice(app, "Nine", "Fira Code", "P052"))
    yield 0.4
    out["never"] = [out["toasts"][n:], D.got[:]]

    # looking for one by name
    win.show_tab("fonts")
    yield 0.1

    def entry():
        return next(w for w in D.inside(win.panel) if isinstance(w, D.Gtk.Entry) and "free ones" in (w.get_placeholder_text() or ""))
    entry().set_text("barlow")
    yield lambda: "Barlow Semi Condensed, free to get" in D.controls(win.panel)
    D.press(win.panel, "Barlow Semi Condensed, free to get")
    yield lambda: "Barlow Semi Condensed" in D.controls(win.panel)
    out["by name"] = [app.rice.fonts["ui"], D.got[:], entry().get_text()]
    win.refresh_panel()
    out["by name"].append(entry().get_text())

    # the rice you point at says what it brings
    app.settings.set("get_fonts", "auto")
    win.go("rices")
    yield 0.1
    win.about.show(rice(app, "Ten", "Nunito", "P052"))
    out["before"] = win.about.warn.get_text()
    f.get(["Nunito"], asked=True)
    yield lambda: not f.now
    out["after"] = win.about.warn.get_visible()


D.run(steps)
