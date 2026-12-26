"""Settings: the contents of the page, and what LinuxRicer found out about this computer."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk  # noqa: E402

from .. import widgets as W  # noqa: E402

SECTIONS = (("day", "Day and night", "contrast"), ("window", "This window", "window"), ("applying", "Starting and applying", "apply"), ("safety", "Safety", "shield"),
            ("software", "Software and fonts", "download"), ("privacy", "Privacy", "eye"), ("files", "Your files", "folder"), ("keys", "Shortcuts", "keyboard"),
            ("about", "About", "info"), ("legal", "Legal", "scale"))


def contents(win) -> Gtk.Widget:
    app, env = win.app, win.app.env
    links = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1, css_classes=["lr-list"])
    for key, name, glyph in SECTIONS:
        b = Gtk.Button(child=W.hbox(W.icon(glyph), W.label(name), gap=12))
        b.connect("clicked", lambda _b, k=key: win.settings_at(k))
        links.append(b)
    session = env.session.upper() if env.session == "x11" else env.session.capitalize()
    rows = (("System", env.distro_name), ("Desktop", env.desktop_label), ("Session", session), ("Packages", (env.pkg_manager or "none").replace("apt-get", "apt")),
            ("Flatpak apps", str(len(env.flatpaks)) if env.has_flatpak else "Flatpak is not installed"))
    return W.vbox(W.h2("Settings"), links, W.h3("This computer"), W.facts(rows) if app.env_ready else W.lead("Looking at your system…"),
                  W.lead("Found here. Nothing ever leaves your computer."), W.Flow(W.button("Look again", lambda: app.refresh_detection(full=True), "refresh")), gap=10)
