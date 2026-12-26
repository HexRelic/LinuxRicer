"""The row of rices on the counter stays where you scrolled it, for test_ui.py. With real clicks and a real wheel: what
moves a list without being asked can also be the focus, and that doesn't show when only functions are called."""

import time

import _ui_drive as D  # first: a throw-away HOME, no desktop session

from gi.repository import Graphene

out = D.out
D.pretend(("kitty",))
quick = D.fonts.get
D.fonts.get = lambda family: (time.sleep(0.7), quick(family))[1]  # long enough to look around meanwhile


def steps(app):
    yield lambda: app.env_ready and app.window and not app.snapshot_busy
    try:
        ptr = D.Pointer()
    except OSError:
        out["skip"] = "no libXtst"
        return
    win, shelf = app.window, app.window.shelf
    adj = shelf.adj
    ox, oy = win.get_surface_transform()

    def at(widget) -> tuple[float, float]:
        p = widget.compute_point(win, Graphene.Point().init(widget.get_width() / 2, 40))[1]
        return p.x + ox, p.y + oy

    def seen(box) -> bool:
        x = at(box)[0] - at(shelf.edges)[0] + shelf.edges.get_width() / 2
        return 0 < x < shelf.edges.get_width()

    def box(name: str):
        return next(b for b in shelf.boxes if b.key == name)

    def still():
        """Until the row has come to rest."""
        last = [None, 0]

        def done() -> bool:
            last[1] = last[1] + 1 if adj.get_value() == last[0] else 0
            last[0] = adj.get_value()
            return last[1] > 25
        return done

    def fonts_here() -> bool:
        return not app.fonts.now and not app.fonts.queue

    def wheel(n: int):
        ptr.move(*at(shelf.edges))
        yield 0.05
        for _ in range(abs(n)):
            ptr.click(5 if n > 0 else 4)
            yield 0.02
        yield still()

    # a rice from the middle of the row, clicked
    yield still()
    app.choose(app.library.find("Sea Aquarium").data)
    yield still()
    out["finds it"] = seen(box("Sea Aquarium"))
    i = shelf.boxes.index(box("Sea Aquarium"))
    near = shelf.boxes[i + 1]
    ptr.move(*at(near))
    yield 0.1
    ptr.click()
    yield lambda: app.rice.name == near.key
    yield still()
    out["clicked"] = seen(near)
    yield fonts_here
    yield still()

    # you look around with the wheel, while things happen
    moved = {}
    out["moved"] = moved
    yield from wheel(14)
    here = adj.get_value()
    out["away"] = not seen(near)
    for name, what in (("nothing", lambda: None), ("a font", lambda: app.emit("fonts")), ("colours", lambda: app.touch("palette")),
                       ("the desktop", lambda: app.emit("backups")), ("apps", lambda: app.emit("detected"))):
        what()
        yield 0.15
        yield still()
        moved[name] = round(adj.get_value() - here)
        adj.set_value(here)
        yield still()

    # the fonts of a rice arrive one after the other after you picked it
    data = app.library.find("Rain Noir").data
    app.choose(dict(data, fonts={**data["fonts"], "ui": "Nunito", "doc": "Vollkorn", "title": "Cabin"}))
    yield 0.6
    out["on the way"] = len(app.fonts.on_the_way)
    here = adj.get_value()
    yield from wheel(-10)
    yield fonts_here
    yield still()
    out["looked around"] = round(here - adj.get_value())  # ten steps of 60 pixels

    # the wheel wins from a row that is still on its way to a rice
    app.choose(app.library.find("Sea Aquarium").data)
    yield fonts_here
    yield still()
    shelf.glide(adj.get_value() + 900)
    yield 0.1
    start, halt = [adj.get_value()], shelf._halt

    def halted() -> None:
        halt()
        start.append(adj.get_value())  # on a busy computer the row glides on until the click arrives
    shelf._halt = halted
    ptr.click(4)
    yield still()
    del shelf._halt
    out["held"] = round(adj.get_value() - start[-1])

    # the row is made again when you save a rice: the one on the counter is in sight, not the beginning
    app.choose(app.library.find("Neon Koi Pond").data)
    yield still()
    app.emit("library")
    yield 0.05
    yield still()
    out["made again"] = [seen(box("Neon Koi Pond")), round(adj.get_value())]
    # and coming back from the history
    win.go("history")
    yield 0.3
    win.go("look")
    yield 0.05
    yield still()
    out["back"] = [seen(box("Neon Koi Pond")), round(adj.get_value())]


D.run(steps)
