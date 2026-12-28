"""Asks the real GTK 3 how much room widgets take in every state, for test_steady.py. Prints JSON:
{theme: {"widget [state]": "at rest -> then"}}.

Nothing is shown: a style can be asked about a widget that is only described by its path."""

import json
import os
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

S = Gtk.StateFlags
STATES = {"backdrop": S.BACKDROP, "hover": S.PRELIGHT, "active": S.ACTIVE | S.PRELIGHT, "checked": S.CHECKED, "checked, backdrop": S.CHECKED | S.BACKDROP,
          "selected": S.SELECTED, "selected, backdrop": S.SELECTED | S.BACKDROP, "focus": S.FOCUSED, "disabled": S.INSENSITIVE, "disabled, backdrop": S.INSENSITIVE | S.BACKDROP}
THUNAR = "window.background.csd.thunar > "
WIDGETS = [
    "window.background > headerbar.titlebar", "window.background > headerbar.titlebar > button.titlebutton.close", "window.background > headerbar.titlebar > button.toggle.image-button",
    *(THUNAR + x for x in (
        "box > toolbar", "box > toolbar > toolitem > button.flat.image-button", "box > toolbar > toolitem > button.image-button", "box > entry",
        "box > box.path-bar.linked > button.text-button.toggle", "box > box.path-bar.linked > button.image-button", "box > button.text-button", "box > button.toggle",
        "menubar", "menubar > menuitem", "menubar > menuitem > menu.menu > menuitem", "paned > separator", "statusbar",
        "paned > scrolledwindow.sidebar.shortcuts-pane", "scrolledwindow.sidebar > treeview.view", "scrolledwindow.standard-view.frame", "scrolledwindow.standard-view > widget.view.iconview",
        "scrolledwindow > treeview.view", "scrolledwindow > treeview.view > header > button", "scrolledwindow > scrollbar.vertical > contents > trough > slider",
        "notebook", "notebook > header.top", "notebook > header.top > tabs > tab", "notebook > header.top > tabs > tab > button.flat.image-button")),
    "menu.menu > menuitem", "popover.background > modelbutton.flat",
    *("window.background > " + x for x in (
        "list > row.activatable", "placessidebar.sidebar > list > row.sidebar-row.activatable", "flowbox > flowboxchild", "switch", "switch > slider", "checkbutton", "checkbutton > check",
        "radiobutton > radio", "spinbutton", "spinbutton > entry", "spinbutton > button.up", "combobox > box.linked > button.combo", "scale.horizontal > contents > trough > slider",
        "progressbar.horizontal > trough", "textview.view > text", "frame > border", "expander > title", "actionbar > revealer > box", "infobar", "label",
        "button.suggested-action", "button.destructive-action"))]


def path(words: str) -> Gtk.WidgetPath:
    p = Gtk.WidgetPath()
    for part in words.split(" > "):
        name, *classes = part.split(".")
        p.append_type(Gtk.Widget)
        p.iter_set_object_name(-1, name)
        for c in classes:
            p.iter_add_class(-1, c)
    return p


def room(p: Gtk.WidgetPath, state: Gtk.StateFlags) -> str:
    p = p.copy()
    p.iter_set_state(-1, state)
    if state & S.BACKDROP:  # the whole window has it
        for i in range(p.length()):
            p.iter_set_state(i, p.iter_get_state(i) | S.BACKDROP)
    c = Gtk.StyleContext()
    c.set_screen(Gdk.Screen.get_default())
    c.set_path(p)
    c.set_state(state)
    sides = [c.get_border(state), c.get_padding(state), c.get_margin(state)]
    font = c.get_property("font", state)
    return (f"{sum(s.left + s.right for s in sides)} x {sum(s.top + s.bottom for s in sides)}, at least {c.get_property('min-width', state)} x "
            f"{c.get_property('min-height', state)}, letters {int(font.get_weight())} {font.get_size()}")


out: dict[str, dict[str, str]] = {}
for theme in sorted(p.name for p in (Path(os.environ["XDG_DATA_HOME"]) / "themes").iterdir()):
    Gtk.Settings.get_default().set_property("gtk-theme-name", theme)
    while GLib.MainContext.default().iteration(False):
        pass
    out[theme] = {}
    for w in WIDGETS:
        rest = room(path(w), S.NORMAL)
        out[theme].update({f"{w} [{name}]": f"{rest} -> {then}" for name, state in STATES.items()
                           if (then := room(path(w), state)) != rest and not (state & S.SELECTED and w.endswith("treeview.view"))})  # painted: see steady._PAINTED
print(json.dumps(out))
