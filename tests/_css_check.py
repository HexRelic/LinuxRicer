"""Ask the real GTK what it thinks of style sheets: python3 _css_check.py 3|4 FILE...  One line for every complaint."""

import sys

import gi

version = sys.argv[1]
gi.require_version("Gtk", f"{version}.0")
from gi.repository import Gtk  # noqa: E402

for path in sys.argv[2:]:
    provider = Gtk.CssProvider()

    def say(_p, section, error, path=path):
        line = section.get_start_line() if version == "3" else section.get_start_location().lines
        print(f"{path}:{line + 1}: {error.message}")
    provider.connect("parsing-error", say)
    try:
        provider.load_from_path(path)
    except Exception as e:  # noqa: BLE001 - GTK 3 raises as well
        print(f"{path}: {e}")
