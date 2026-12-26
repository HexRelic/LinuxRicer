"""From the first start to an undo in the real window, for test_ui.py. Prints
one JSON object: what happened at each step."""

import _ui_drive as D  # first: a throw-away HOME, no desktop session

from linuxricer.core import history, paths, settings
from linuxricer.core.schemes import by_name
from linuxricer.core.state import Rice
from linuxricer.engine import planner

out = D.out
main = paths.CONFIG / "kitty/kitty.conf"
main.parent.mkdir(parents=True)
main.write_text("font_size 11\n")
D.pretend(("kitty", "vim", "grub", "gtk_colors"))


def steps(app):
    yield lambda: app.env_ready and app.window and not app.snapshot_busy
    win = app.window
    out["original"] = any(t.original for t in history.list_transactions())
    out["wears"] = settings.Settings().get("app_theme")
    app.settings.set("review_before_apply", False)
    app.engine.LOOKS = (0.1, 0.2, 0.2)
    before = app.rice.palette.name

    # trying a rice only changes the window
    app.choose(app.library.find("Sea Aquarium").data)
    yield 0.1
    out["tried"] = [app.rice.name, app.is_on_desktop(), main.read_text(), "Compare" in D.controls(win.face)]
    out["desktop"] = app.now.palette.name if app.now else None
    out["was"] = before

    # the boot menu has no switch for the whole rice, only a button of its own
    win.open_app("grub")
    yield 0.3
    out["grub"] = [n in D.controls(win.panel) for n in ("Gets this rice", "Apply only this")]
    win.close_app()

    # apply one target
    app.rice.set_palette(by_name("Dracula"))
    app.apply_targets(["kitty"], "Kitty")
    yield lambda: any("Kitty:" in t for t in out["toasts"])
    out["applied"] = "include linuxricer.conf" in main.read_text()
    yield lambda: "Undo" in D.controls(win)  # in the message, and on the counter
    yield 1.0  # the second look

    # another program changes it: the window says so, and puts it back
    main.write_text("font_size 11\n")
    app.check_applied()
    yield lambda: app.drifts
    win.go("look")
    yield lambda: D.controls(win.notice)
    out["notice"] = win.notice_text.get_text()
    D.press(win.notice, "Put back")
    yield lambda: not app.drifts
    yield lambda: not win.notice.get_reveal_child()
    out["repaired"] = "include linuxricer.conf" in main.read_text()

    # the timer switches the palette while the window is open
    app.rice.save()
    other = Rice()
    other.load()
    other.set_palette(by_name("Nord"))
    other.save()
    yield lambda: app.rice.palette.name == "Nord"
    out["followed"] = app.rice.palette.name

    # what will change: the boot menu is never ticked, and "All" leaves it alone
    app.settings.set("allow_system", True)
    app.settings.set("review_before_apply", True)
    app.apply_rice()
    yield lambda: "Apply now" in D.controls(win.foot)
    D.press(win.panel, "All")
    yield 0.1
    out["ticks"] = {k: k in win.job.ids for k in ("kitty", "grub")}
    out["nothing yet"] = main.read_text()
    win.cancel()
    yield 0.1
    out["cancelled"] = win.job is None
    app.settings.set("allow_system", False)

    # what lies outside your own folder: a click on its box always does something, it asks
    app.apply_rice()
    yield lambda: "Apply now" in D.controls(win.foot)
    said = []
    for answer in ("Cancel", "Allow it"):
        win.reviewing.checks["grub"].activate()
        yield lambda: win.get_visible_dialog() is not None and answer in D.controls(win.get_visible_dialog())
        said.append(win.reviewing.checks["grub"].get_active())
        D.press(win.get_visible_dialog(), answer)
        yield lambda: win.get_visible_dialog() is None or "Allow it" not in D.controls(win.get_visible_dialog())  # an older message may lie below it
        yield 0.2
        said.append([app.settings.get("allow_system"), "grub" in win.job.ids, win.reviewing.checks["grub"].get_active()])
    out["outside"] = said
    win.cancel()
    app.settings.set("allow_system", False)
    yield 0.1

    # one boot target alone is always shown first, after the same question
    app.settings.set("review_before_apply", False)
    app.apply_targets(["grub"], "GRUB")
    yield lambda: win.get_visible_dialog() is not None and "Allow it" in D.controls(win.get_visible_dialog())
    out["not without asking"] = win.job is None
    D.press(win.get_visible_dialog(), "Allow it")
    yield lambda: win.job is not None
    yield 0.1
    out["asks for grub"] = win.job is not None and win.job.ids == ["grub"]
    win.cancel()
    app.settings.set("allow_system", False)

    # the whole rice, with the line moving over the monitor, and the look it leaves in History
    app.choose(app.library.find("Sea Aquarium").data)
    app.apply_rice()
    yield lambda: not win.busy and app.is_on_desktop()
    out["whole"] = app.now.name
    txn = next(t for t in history.list_transactions() if "Sea Aquarium" in t.title)
    before_it, after_it = app.engine.looks.of(txn)
    out["looks"] = [bool(before_it), after_it["name"]]

    # "restored" is written a moment before the look goes back, so wait for the end of the undo
    undone: list = []
    app.on("undone", lambda *_a: undone.append(1))
    app.undo(txn.id)
    yield lambda: undone and not win.busy
    out["restored"] = history.get(txn.id).restored
    out["after undo"] = app.now.name != "Sea Aquarium"
    txn = next(t for t in history.list_transactions() if t.title == "Kitty")
    app.undo(txn.id)
    yield lambda: len(undone) == 2
    out["undone"] = main.read_text()
    out["plans whole"] = "buttons" in planner.ALL_PARTS
    yield 0.4


D.run(steps)
