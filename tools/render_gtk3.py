#!/usr/bin/env python3
"""Developer tool: build the LinuxRicer GTK theme into a throw-away HOME and
render GTK3 mock-ups of Mousepad- and Thunar-like windows to PNG.

Usage: python3 tools/render_gtk3.py OUTDIR [PRESET] [cybernetrunner|wildstyle]

Nothing on the machine changes: HOME is a temp dir, GSettings uses the memory
backend and only file actions of the theme plan are executed.
"""

import os
import sys
import tempfile

OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/lr-gtk3"
PRESET = sys.argv[2] if len(sys.argv) > 2 else "Catppuccin Mocha"
TEMPLATE = sys.argv[3] if len(sys.argv) > 3 else ""
os.makedirs(OUT, exist_ok=True)

os.environ["HOME"] = tempfile.mkdtemp(prefix="lr-gtk3-home-")
os.environ["GSETTINGS_BACKEND"] = "memory"
os.environ.pop("DBUS_SESSION_BUS_ADDRESS", None)
for var in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME", "XDG_CACHE_HOME"):
    os.environ.pop(var, None)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from linuxricer.core import actions  # noqa: E402
from linuxricer.core import env as E  # noqa: E402
from linuxricer.core.state import BUILTIN_RICES as PRESETS, Rice  # noqa: E402
from linuxricer import modules as M  # noqa: E402

rice = Rice()
rice.load_dict(next(p for p in PRESETS if p["name"] == PRESET), trusted=True)
if TEMPLATE:
    rice.module_opts("gtk_theme")["template"] = TEMPLATE
plans = [M.get(m).build(rice, E.detect()) for m in ("gtk_theme", "sourceview")]
for plan in plans:
    plan.actions = [a for a in plan.actions if isinstance(a, actions.FileWrite)]
actions.Executor().apply(plans, "render")
os.environ["GTK_THEME"] = "LinuxRicer"

import gi  # noqa: E402

gi.require_version("Gtk", "3.0")
gi.require_version("GtkSource", "4")
from gi.repository import GLib, Gtk, GtkSource  # noqa: E402


def menubar():
    mb = Gtk.MenuBar()
    for name in ("File", "Edit", "Search", "View", "Document", "Help"):
        item = Gtk.MenuItem.new_with_mnemonic("_" + name)
        sub = Gtk.Menu()
        for s in ("New", "Open…", "Save"):
            sub.append(Gtk.MenuItem.new_with_label(s))
        item.set_submenu(sub)
        mb.append(item)
    return mb


def mousepad():
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    box.pack_start(menubar(), False, False, 0)
    tb = Gtk.Toolbar()
    for icon in ("document-new", "document-open", "document-save", "edit-undo", "edit-redo", "edit-find"):
        tb.insert(Gtk.ToolButton.new(Gtk.Image.new_from_icon_name(icon, Gtk.IconSize.LARGE_TOOLBAR), None), -1)
    box.pack_start(tb, False, False, 0)
    nb = Gtk.Notebook()
    for title in ("Untitled 1", "notes.md"):
        sw = Gtk.ScrolledWindow()
        buf = GtkSource.Buffer()
        buf.set_language(GtkSource.LanguageManager.get_default().get_language("python"))
        buf.set_style_scheme(GtkSource.StyleSchemeManager.get_default().get_scheme("linuxricer"))
        buf.set_text("# notes\ndef rice(palette):\n    \"\"\"make it pretty\"\"\"\n    return load(42, 'x')\n\nfor i in range(3):\n    print(i)\n")
        tv = GtkSource.View.new_with_buffer(buf)
        tv.set_show_line_numbers(True)
        tv.set_highlight_current_line(True)
        tv.set_monospace(True)
        sw.add(tv)
        nb.append_page(sw, Gtk.Label(label=title))
    box.pack_start(nb, True, True, 0)
    sb = Gtk.Statusbar()
    sb.push(0, "Filetype: None")
    sb.pack_end(Gtk.Label(label="Line: 1 Column: 0"), False, False, 6)
    sb.pack_end(Gtk.Label(label="OVR"), False, False, 6)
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
    for seg in ("user", "Documents", "Projects"):
        path.pack_start(Gtk.ToggleButton(label=seg), False, False, 0)
    tb.pack_start(path, False, False, 6)
    entry = Gtk.SearchEntry()
    tb.pack_end(entry, False, False, 4)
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
    side.set_size_request(170, -1)
    paned.pack1(side, False, False)
    store = Gtk.ListStore(str, str, str)
    for n in ("Desktop", "Documents", "Downloads", "Music", "Pictures", "Videos", "notes.txt"):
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
    sb.push(0, "7 items (36 KiB), Free space: 18 GiB")
    box.pack_start(sb, False, False, 0)
    return box


if os.environ.get("LR_DEBUG_CSS"):
    from gi.repository import Gdk
    prov = Gtk.CssProvider()
    prov.load_from_data(os.environ["LR_DEBUG_CSS"].encode())
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), prov, 900)


def render(name, widget, w=760, h=440):
    win = Gtk.OffscreenWindow()
    win.set_default_size(w, h)
    win.add(widget)
    win.show_all()

    def grab():
        # offscreen windows don't paint their own background: put the theme's window colour under it
        import cairo
        gi.require_version("Gdk", "3.0")
        from gi.repository import Gdk
        pb = win.get_pixbuf()
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, pb.get_width(), pb.get_height())
        cr = cairo.Context(surf)
        bg = rice.palette.roles()["bg"]
        cr.set_source_rgb(*(int(bg[i:i + 2], 16) / 255 for i in (1, 3, 5)))
        cr.paint()
        Gdk.cairo_set_source_pixbuf(cr, pb, 0, 0)
        cr.paint()
        surf.write_to_png(os.path.join(OUT, f"{name}.png"))
        print("saved", os.path.join(OUT, f"{name}.png"), flush=True)
        return False
    GLib.timeout_add(400, grab)


tag = f"{PRESET.lower().replace(' ', '-')}{'-' + TEMPLATE if TEMPLATE else ''}"
render(f"mousepad-{tag}", mousepad())
render(f"thunar-{tag}", thunar())
GLib.timeout_add(900, Gtk.main_quit)
Gtk.main()
