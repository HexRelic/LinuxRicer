"""Python's garbage collector, kept on the main thread.

It runs in whichever thread happens to make the next object. When that is a background
thread, it throws away parts of the window there, while the main thread is drawing: GTK
allows that nowhere but on the main thread, and the app can crash. So the automatic
collector is off while the window runs, and the main loop collects instead: often and
little at a time, also between the steps of a long drawing. After a few seconds of
drawing it is hundreds of thousands of objects, and those all at once stop the window."""

from __future__ import annotations

import gc

from gi.repository import GLib

EVERY = 50  # milliseconds between two looks
ENOUGH = 2000  # new objects since the last time that are worth a round
_rounds = 0


def _look() -> bool:
    global _rounds
    if gc.get_count()[0] > ENOUGH:
        _rounds += 1
        gc.collect(2 if _rounds % 40 == 0 else 1 if _rounds % 5 == 0 else 0)  # the older the objects, the rarer
    return True


def keep_here() -> None:
    """From now on only the main loop collects."""
    if gc.isenabled():
        gc.disable()
        gc.collect()
        gc.freeze()  # the modules stay anyway: no need to look at them every time
        GLib.timeout_add(EVERY, _look, priority=GLib.PRIORITY_DEFAULT)
