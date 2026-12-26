"""From a rice to a changed desktop, and back. No GTK in here.

  targets.py   which targets "Apply rice" includes on this machine
  planner.py   rice + targets -> plans, with one owner for every setting
  session.py   Engine: apply, check, repair, undo, roll back, recover
  drift.py     what was applied, and what other programs changed since
  snapshot.py  the state of everything LinuxRicer could change
  daynight.py  the light/dark switch and its timer

The window (ui/), the command line and the timer are thin layers on top, so
they all behave the same and all of it can be tested without a display.
Imports go one way: ui -> engine -> modules -> core.
"""
