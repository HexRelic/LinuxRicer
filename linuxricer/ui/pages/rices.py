"""Rices: every rice as a box, kept by colour."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk  # noqa: E402

from .. import pen as P  # noqa: E402
from .. import widgets as W  # noqa: E402
from ..counter import RiceBox  # noqa: E402


class RicesPage:
    def __init__(self, win) -> None:
        self.win, self.app = win, win.app
        self.jumps = Gtk.Box(spacing=2, css_classes=["lr-jump"])
        bar = Gtk.ScrolledWindow(vscrollbar_policy=Gtk.PolicyType.NEVER, hscrollbar_policy=Gtk.PolicyType.EXTERNAL, child=self.jumps)
        self.scroller = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True)
        self.widget = W.vbox(bar, self.scroller)
        self.boxes: list[RiceBox] = []
        self.heads: dict[str, Gtk.Widget] = {}
        self._peek = 0
        self.fill()

    def shown(self) -> None:
        self.paint()

    def _wanted(self, e) -> bool:
        m = self.win.memory
        q, shade, char = m.get("find", "").strip().lower(), m.get("shade", "all"), m.get("char", "all")
        return (shade == "all" or e.data["palette"].get("variant", "dark") == shade) and (char == "all" or e.data["style"]["flavor"] == char) and \
            all(w in e.words() for w in q.split())

    def fill(self) -> None:
        groups = self.app.library.groups(self._wanted)
        W.clear(self.jumps)
        self.boxes, self.heads = [], {}
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=20, margin_start=22, margin_end=22, margin_top=8, margin_bottom=30)
        for gid, name, entries in groups:
            colours = [e.shade for e in entries]
            band = W.Art(lambda pen, w, h, c=colours: _band(pen, w, h, c), 40, 8, hexpand=True)
            jump = Gtk.Button(child=W.vbox(W.hbox(W.label(name), W.label(str(len(entries)), "lr-num"), gap=7), band, gap=6), hexpand=True)
            W.named(jump, f"{name}, {len(entries)}")
            jump.connect("clicked", lambda _b, g=gid: self._jump(g))
            self.jumps.append(jump)
            head = W.h2(name)
            self.heads[gid] = head
            flow = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, homogeneous=True, min_children_per_line=1, max_children_per_line=8, column_spacing=4, row_spacing=4,
                               valign=Gtk.Align.START, activate_on_single_click=False)
            for e in entries:
                b = RiceBox(self.app, e.name, e.data, self.win._pick, big=True, name=e.name)
                over = Gtk.EventControllerMotion()
                over.connect("enter", lambda _c, _x, _y, e=e: self._point(e))
                over.connect("leave", lambda _c: self._point(None))
                b.add_controller(over)
                b.connect("notify::has-focus", lambda w, _p, e=e: self._point(e if w.has_focus() else None))
                self.boxes.append(b)
                item: Gtk.Widget = b
                if e.path:
                    from ..panels.rices import delete
                    bin_ = W.round_button("trash", f"Delete {e.name}", lambda e=e: delete(self.win, e))
                    bin_.set_halign(Gtk.Align.END)
                    bin_.set_valign(Gtk.Align.END)
                    item = Gtk.Overlay(child=b)
                    item.add_overlay(bin_)
                child = Gtk.FlowBoxChild(child=item, focusable=False)
                flow.append(child)
            body.append(W.vbox(head, flow, gap=8))
        if not groups:
            q = self.win.memory.get("find", "").strip()
            body.append(W.lead(f"No rice is called “{q}”. Try a colour or a shorter word." if q else "No rice is like that. Try another character."))
        self.scroller.set_child(body)
        self.paint()

    def _jump(self, gid: str) -> None:
        ok, r = self.heads[gid].compute_bounds(self.scroller.get_child())
        if ok:
            from ..stage import animate
            adj = self.scroller.get_vadjustment()
            animate(self.scroller, adj.get_value(), min(r.get_y(), adj.get_upper() - adj.get_page_size()), 380, adj.set_value)

    def _point(self, entry) -> None:
        """The small desktop in the panel shows the box you point at."""
        if self._peek:
            GLib.source_remove(self._peek)

        def go() -> bool:
            self._peek = 0
            if self.win.page == "rices" and self.win.mix is None and self.win.job is None:
                self.win.about.show(entry.data if entry is not None else self.app.rice.to_dict())
            return False
        self._peek = GLib.timeout_add(90 if entry is not None else 160, go)

    def paint(self) -> None:
        now = self.app.now
        for b in self.boxes:
            b.mark(b.key == self.app.rice.name, now is not None and b.key == now.name)


def _band(pen: P.Pen, w: float, h: float, colours: list[str]) -> None:
    pen.s.push_rounded_clip(P.rounded(0, 0, w, h, h / 2))
    for i, c in enumerate(colours):
        pen.fill(i * w / len(colours), 0, w / len(colours) + 1, h, c)
    pen.s.pop()
    pen.line(0, 0, w, h, 1, ("#808080", 0.35), h / 2)
