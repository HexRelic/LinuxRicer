"""GTK3 preview: builds the LinuxRicer GTK theme and the Mousepad colour scheme in a
throw-away HOME, then renders a Mousepad-like and a Thunar-like window offscreen
with real GTK3 widgets (incl. a real GtkSourceView).

python3 -m linuxricer.preview.gtk3 OUT.png RICE.json [mousepad|thunar|both]
"""

import os

from ._env import args

from .. import modules as M  # noqa: E402
from ..core import actions, executor  # noqa: E402
from ..core import env as E  # noqa: E402
from ..core.state import Rice  # noqa: E402

OUT, DATA, WHICH = args() if __name__ == "__main__" else ("", {}, "")
rice = Rice()
if DATA:
    rice.load_dict(DATA, trusted=True)
    plans = [M.get(m).build(rice, E.detect()) for m in ("gtk_theme", "sourceview")]
    for _plan in plans:
        _plan.actions = [a for a in _plan.actions if isinstance(a, actions.FileWrite)]
    executor.Executor().apply(plans, "preview gtk3")
    os.environ["GTK_THEME"] = "LinuxRicer"

import cairo  # noqa: E402
import gi  # noqa: E402

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
try:
    gi.require_version("GtkSource", "4")
    from gi.repository import GtkSource  # noqa: E402
except (ValueError, ImportError):
    GtkSource = None
from gi.repository import Gdk, GLib, Gtk  # noqa: E402


def menubar():
    mb = Gtk.MenuBar()
    for name in ("File", "Edit", "Search", "View", "Document", "Help"):
        mb.append(Gtk.MenuItem.new_with_mnemonic("_" + name))
    return mb


def mousepad():
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    box.pack_start(menubar(), False, False, 0)
    tb = Gtk.Toolbar()
    for icon in ("document-new", "document-open", "document-save", "edit-undo", "edit-redo", "edit-find"):
        tb.insert(Gtk.ToolButton.new(Gtk.Image.new_from_icon_name(icon, Gtk.IconSize.LARGE_TOOLBAR), None), -1)
    box.pack_start(tb, False, False, 0)
    nb = Gtk.Notebook()
    for title in ("rice.py", "notes.md"):
        sw = Gtk.ScrolledWindow()
        text = "# notes\ndef rice(palette):\n    \"\"\"make it pretty\"\"\"\n    return load(42, 'x')\n\nfor i in range(3):\n    print(i)\n"
        if GtkSource is not None:
            buf = GtkSource.Buffer()
            buf.set_language(GtkSource.LanguageManager.get_default().get_language("python"))
            buf.set_style_scheme(GtkSource.StyleSchemeManager.get_default().get_scheme("linuxricer"))
            buf.set_text(text)
            tv = GtkSource.View.new_with_buffer(buf)
            tv.set_show_line_numbers(True)
            tv.set_highlight_current_line(True)
        else:
            tv = Gtk.TextView()
            tv.get_buffer().set_text(text)
        tv.set_monospace(True)
        sw.add(tv)
        nb.append_page(sw, Gtk.Label(label=title))
    box.pack_start(nb, True, True, 0)
    sb = Gtk.Statusbar()
    sb.push(0, "Filetype: Python")
    sb.pack_end(Gtk.Label(label="Line: 1 Column: 0"), False, False, 6)
    box.pack_start(sb, False, False, 0)
    return box


def thunar():
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    box.pack_start(menubar(), False, False, 0)
    tb = Gtk.Box(spacing=4)
    tb.get_style_context().add_class("toolbar")
    for icon in ("go-previous", "go-next", "go-up", "go-home"):
        b = Gtk.Button.new_from_icon_name(icon, Gtk.IconSize.BUTTON)
        b.set_relief(Gtk.ReliefStyle.NONE)
        tb.pack_start(b, False, False, 0)
    path = Gtk.Box()
    path.get_style_context().add_class("linked")
    for seg in ("home", "Documents", "Projects"):
        path.pack_start(Gtk.ToggleButton(label=seg), False, False, 0)
    tb.pack_start(path, False, False, 6)
    tb.pack_end(Gtk.SearchEntry(), False, False, 4)
    box.pack_start(tb, False, False, 0)
    paned = Gtk.Paned()
    side = Gtk.ListBox()
    side.get_style_context().add_class("sidebar")
    for i, (icon, name) in enumerate((("user-home", "Home"), ("user-desktop", "Desktop"), ("folder-documents", "Documents"),
                                      ("user-trash", "Trash"), ("drive-harddisk", "File System"))):
        row = Gtk.Box(spacing=8)
        row.pack_start(Gtk.Image.new_from_icon_name(icon, Gtk.IconSize.MENU), False, False, 6)
        row.pack_start(Gtk.Label(label=name), False, False, 0)
        side.add(row)
        if i == 2:
            side.select_row(side.get_row_at_index(i))
    side.set_size_request(160, -1)
    paned.pack1(side, False, False)
    store = Gtk.ListStore(str, str, str)
    for n in ("Desktop", "Documents", "Downloads", "Music", "Pictures", "notes.txt"):
        store.append([n, "Folder" if "." not in n else "Text", "12 KiB"])
    tv = Gtk.TreeView(model=store)
    for i, t in enumerate(("Name", "Type", "Size")):
        tv.append_column(Gtk.TreeViewColumn(t, Gtk.CellRendererText(), text=i))
    tv.get_selection().select_path(Gtk.TreePath.new_from_string("1"))
    sw = Gtk.ScrolledWindow()
    sw.add(tv)
    paned.pack2(sw, True, False)
    box.pack_start(paned, True, True, 0)
    sb = Gtk.Statusbar()
    sb.push(0, "6 items, Free space: 18 GiB")
    box.pack_start(sb, False, False, 0)
    return box


def main():
    builders = {"mousepad": [mousepad], "thunar": [thunar]}.get(WHICH, [mousepad, thunar])
    wins = []
    for b in builders:
        win = Gtk.OffscreenWindow()
        win.set_default_size(560, 360)
        win.add(b())
        win.show_all()
        wins.append(win)

    def grab():
        pbs = [w.get_pixbuf() for w in wins]
        gap = 16
        width = sum(p.get_width() for p in pbs) + gap * (len(pbs) - 1)
        height = max(p.get_height() for p in pbs)
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, height)
        cr = cairo.Context(surf)
        bg = rice.palette.roles()["bg"]
        x = 0
        for pb in pbs:
            # offscreen windows don't paint their own background: put the theme's window colour under it
            cr.set_source_rgb(*(int(bg[i:i + 2], 16) / 255 for i in (1, 3, 5)))
            cr.rectangle(x, 0, pb.get_width(), pb.get_height())
            cr.fill()
            Gdk.cairo_set_source_pixbuf(cr, pb, x, 0)
            cr.paint()
            x += pb.get_width() + gap
        surf.write_to_png(OUT)
        Gtk.main_quit()
        return False
    GLib.timeout_add(500, grab)
    GLib.timeout_add(15000, Gtk.main_quit)
    Gtk.main()


if __name__ == "__main__":
    main()
