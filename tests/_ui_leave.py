"""Leaves the Apps page while its tiles are still being painted, for test_ui.py. On a slow
computer the wallpaper arrives that late, and the rest of the tiles must not outlive their wall."""

import _ui_drive as D  # first: a throw-away HOME, no desktop session

from linuxricer import modules as M

D.pretend([m.id for m in M.all_modules()])


def steps(app):
    yield lambda: app.env_ready and app.window and not app.snapshot_busy
    win = app.window
    win.go("apps")
    yield 0.2
    page = win._pages["apps"]
    for n in range(4):
        for cat in ("terminals", "editors", "all"):
            win.open_cat(cat)
            yield 0.15
            app.choose(app.library.find(("Sea Aquarium", "Fumetti", "Christmas Night")[n % 3]).data)
            page.paint(True)  # what a late picture does
            win.open_cat("@ext" if n % 2 else "@flat")
            yield 0.15
    D.out["rounds"] = n + 1


D.run(steps)
