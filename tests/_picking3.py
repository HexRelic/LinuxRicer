"""Draws the rectangle you pull over files the way Thunar does, with the real GTK 3, for test_picking.py. Prints JSON:
{theme: [ground, the ground inside the rectangle, a file under it, that file before, its edge]} as colours.

Thunar's view (exo-icon-view.c, the end of exo_icon_view_draw) adds the class "rubberband" to its own style and renders
background and frame over the files. A theme without a word about it gives the rectangle the ground of the view."""

import json
import os
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
import cairo  # noqa: E402
from gi.repository import GLib, Gtk  # noqa: E402

BOX = (20, 20, 160, 160)


def pixel(s: cairo.ImageSurface, x: int, y: int) -> str:
    s.flush()
    b, g, r = bytes(s.get_data())[y * s.get_stride() + x * 4:][:3]
    return f"#{r:02x}{g:02x}{b:02x}"


def look(name: str) -> list[str]:
    Gtk.Settings.get_default().set_property("gtk-theme-name", name)
    win, view = Gtk.OffscreenWindow(), Gtk.IconView()
    view.set_size_request(200, 200)
    win.add(view)
    win.show_all()
    for _ in range(20):
        GLib.MainContext.default().iteration(False)
    style = view.get_style_context()
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, 200, 200)
    cr = cairo.Context(s)
    Gtk.render_background(style, cr, 0, 0, 200, 200)
    cr.set_source_rgb(.5, .5, .55)
    cr.rectangle(90, 90, 30, 30)
    cr.fill()
    before = pixel(s, 10, 10), pixel(s, 100, 100)
    style.save()
    style.add_class(Gtk.STYLE_CLASS_RUBBERBAND)
    Gtk.render_background(style, cr, *BOX)
    Gtk.render_frame(style, cr, *BOX)
    style.restore()
    win.destroy()
    return [before[0], pixel(s, 60, 60), pixel(s, 100, 100), before[1], pixel(s, 100, 20)]


names = sorted(p.name for p in (Path(os.environ["XDG_DATA_HOME"]) / "themes").iterdir())
print(json.dumps({n: look(n) for n in names}))
