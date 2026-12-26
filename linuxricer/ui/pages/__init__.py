"""What fills the room instead of the monitor: the wall of apps, all rices by colour, settings.

A page has a ``widget``, ``shown()`` for when it opens, ``fill()`` to make it
again, and may have ``paint()`` for when the rice changes.
"""

from __future__ import annotations


def build(page: str, win):
    if page == "apps":
        from .apps import AppsPage
        return AppsPage(win)
    if page == "rices":
        from .rices import RicesPage
        return RicesPage(win)
    from .settings import SettingsPage
    return SettingsPage(win)
