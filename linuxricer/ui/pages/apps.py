"""Apps: one live screen per app on a wall, all in the rice on the counter."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

from .. import live, screens  # noqa: E402
from .. import pen as P  # noqa: E402
from .. import walls as WL  # noqa: E402
from .. import widgets as W  # noqa: E402
from ..skin import Skin  # noqa: E402

COLUMNS, GAP, NARROW = 12, 22, 720


class Screen(Gtk.Widget):
    """The drawing of one app. Its height follows from its width."""

    def __init__(self, mid: str, skin: Skin) -> None:
        super().__init__(hexpand=True, accessible_role=Gtk.AccessibleRole.PRESENTATION)
        self.mid, self.skin = mid, skin
        self.on, self.dim = False, False
        self._made: dict[int, P.Drawing] = {}
        self._live = False
        self._flat, self._n = P.Flat(self), 0

    def show(self, skin: Skin) -> None:
        self.skin = skin
        self._n += 1
        before = {w: d.h for w, d in self._made.items()}
        self._made.clear()
        w = self.get_width()
        if w > 0 and before.get(w) != self.drawing(w).h:
            self.queue_resize()
        self.queue_draw()

    def drawing(self, w: int) -> P.Drawing:
        if w not in self._made:
            if len(self._made) > 3:
                self._made.clear()
            d = self._made[w] = screens.draw(self.mid, self.skin, w)
            if d.live and not self._live:
                self._live = True
                live.HEART.watch(self)
        return self._made[w]

    def do_get_request_mode(self):
        return Gtk.SizeRequestMode.HEIGHT_FOR_WIDTH

    def do_measure(self, way, for_size):
        if way == Gtk.Orientation.HORIZONTAL:
            return 100, 300, -1, -1
        h = round(self.drawing(for_size if for_size > 0 else 300).h) + 2
        return h, h, -1, -1

    def do_snapshot(self, snapshot):
        w = self.get_width()
        if w <= 0:
            return
        d, pen = self.drawing(w), P.Pen(snapshot)
        if self.dim:
            snapshot.push_opacity(0.4)
        if d.node is not None and d.live:
            snapshot.translate(P.point(-4, -4))  # windows have a shadow around them
            self._flat.draw(snapshot, self._n, w + 24, d.h + 24, lambda p: (p.s.translate(P.point(4, 4)), p.s.append_node(d.node)))
            snapshot.translate(P.point(4, 4))
        elif d.node is not None:
            snapshot.append_node(d.node)
        live.paint(pen, d.live)
        if self.dim:
            snapshot.pop()
        if self.on:
            pen.line(-6, -6, w + 12, d.h + 12, 3, W.ink(self, "c_accent"), 14)


class Tile(Gtk.Box):
    """A screen, the app's name, and the switch that gives it the rice."""

    def __init__(self, win, m, skin: Skin) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=9, valign=Gtk.Align.END)
        self.m, self.span = m, 4 if m.boot else screens.SPAN.get(m.id, 4)
        self.screen = Screen(m.id, skin)
        b = Gtk.Button(child=self.screen, css_classes=["lr-app"], tooltip_text=f"Change {m.name}")
        W.named(b, f"Change {m.name}")
        b.connect("clicked", lambda *_: win.open_app(m.id))
        self.append(b)
        foot = W.hbox(W.label(m.name, ellipsize=True, grow=True), gap=8)
        if not m.boot:
            on = win.app.module_on(m)
            self.screen.dim = not on

            def tick(s, _p) -> None:
                win.app.set_module_on(m, s.get_active())
                self.screen.dim = not s.get_active()
                self.screen.queue_draw()
                win.monitor.new.again()
                win.refresh_panel()
                win.repaint()
            self.switch = Gtk.Switch(active=on, valign=Gtk.Align.CENTER)
            W.named(self.switch, f"{m.name} gets this rice")
            self.switch.connect("notify::active", tick)
            foot.append(self.switch)
        self.append(foot)

    def set_on(self, on: bool) -> None:
        if self.screen.on != on:
            self.screen.on = on
            self.screen.queue_draw()


class Wall(Gtk.Widget):
    """Tiles in twelve columns (six in a narrow window), standing on the bottom of their row."""

    def __init__(self, tiles: list[Tile]) -> None:
        super().__init__()
        self.tiles = tiles
        for t in tiles:
            t.set_parent(self)

    def _rows(self, width: int) -> list[list[tuple[Tile, int, int, int]]]:
        """[[(tile, x, width, height)]]"""
        cols = 6 if width < NARROW else COLUMNS
        one = (width - GAP * (cols - 1)) / cols
        rows, at = [[]], 0
        for t in self.tiles:
            span = min(cols, t.span if cols == COLUMNS else 6 if t.span >= 6 else 3)
            if at + span > cols:
                rows.append([])
                at = 0
            w = round(one * span + GAP * (span - 1))
            w = max(w, t.measure(Gtk.Orientation.HORIZONTAL, -1)[0])
            rows[-1].append((t, round(at * (one + GAP)), w, t.measure(Gtk.Orientation.VERTICAL, w)[1]))
            at += span
        return [r for r in rows if r]

    def do_get_request_mode(self):
        return Gtk.SizeRequestMode.HEIGHT_FOR_WIDTH

    def do_measure(self, way, for_size):
        if way == Gtk.Orientation.HORIZONTAL:
            return 260, 900, -1, -1
        rows = self._rows(for_size if for_size > 0 else 900)
        h = sum(max(t[3] for t in r) for r in rows) + 26 * max(0, len(rows) - 1)
        return h, h, -1, -1

    def do_size_allocate(self, w, _h, _b):
        y = 0
        for r in self._rows(w):
            tall = max(t[3] for t in r)
            for t, x, tw, th in r:
                q = Gdk.Rectangle()
                q.x, q.y, q.width, q.height = x, y + tall - th, tw, th
                t.size_allocate(q, -1)
            y += tall + 26

    def do_dispose(self):
        for t in self.tiles:
            if t.get_parent() is self:
                t.unparent()
        Gtk.Widget.do_dispose(self)


class AppsPage:
    def __init__(self, win) -> None:
        self.win, self.app = win, win.app
        self.widget = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
        self.tiles: list[Tile] = []
        self.sheet = None  # extensions or Flatpak apps instead of the wall
        self._key, self._src, self._idle = "", None, 0

    def shown(self) -> None:
        self.fill()

    def _skin(self) -> Skin:
        skin = Skin(self.app.rice.copy(), self.app)
        self._src = src = WL.source(self.app.rice.to_dict())
        skin.wall = self.app.walls.ready(src, WL.MIDDLE, WL.BIG) or self.app.walls.get(src, WL.MIDDLE, lambda _t: self._src == src and self.paint(True))
        return skin

    def fill(self) -> None:
        win, app, cat = self.win, self.app, self.win.cat
        self.sheet = None
        self.tiles = []
        if cat in ("@ext", "@flat"):
            from .lists import Extensions, Flatpaks
            self.sheet = (Extensions if cat == "@ext" else Flatpaks)(win)
            self.widget.set_child(self.sheet.widget)
            return
        if not app.env_ready:
            self.widget.set_child(W.vbox(W.lead("Looking for your apps…"), margin_top=40, halign=Gtk.Align.CENTER))
            return
        skin = self._skin()
        self._key = skin.key
        mods = [m for m in app.targets_here() if cat == "all" or m.category == cat]
        self.tiles = [Tile(win, m, skin) for m in mods]
        usual, boot = [t for t in self.tiles if not t.m.boot], [t for t in self.tiles if t.m.boot]
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        if usual:
            wall = Wall(usual)
            for side in ("top", "bottom", "start", "end"):
                getattr(wall, f"set_margin_{side}")(26)
            body.append(wall)
        elif not boot:
            body.append(W.vbox(W.lead("Nothing from this group is on this computer. The panel lists what there is."), margin_top=40, margin_start=26, margin_end=26))
        if boot:
            locked = "" if app.settings.get("allow_system") else " Changes outside your folder are off in Settings."
            words = W.vbox(W.h2("Before Linux starts"), W.lead("A mistake here can stop the computer from starting, so these are off until you tick them, every time." + locked), gap=6,
                           margin_bottom=16)
            inner = W.vbox(words, Wall(boot), margin_top=24, margin_start=26, margin_end=26, margin_bottom=26)
            body.append(W.vbox(inner, css=["lr-boot"]))
        body.append(Gtk.Box(height_request=150))
        self.widget.set_child(body)
        self.mark(win.app_id)

    def mark(self, mid: str | None) -> None:
        for t in self.tiles:
            t.set_on(t.m.id == mid)
        chosen = next((t for t in self.tiles if t.m.id == mid), None)
        if chosen is not None:
            W.later(lambda: self._reach(chosen))

    def _reach(self, t: Tile) -> None:
        """Bring a tile into view."""
        child = self.widget.get_child()
        if t.get_root() is None or child is None:
            return
        ok, r = t.compute_bounds(self.widget)
        adj = self.widget.get_vadjustment()
        if ok and not (0 <= r.get_y() and r.get_y() + r.get_height() <= self.widget.get_height() - 160):
            adj.set_value(adj.get_value() + r.get_y() - 60)

    def paint(self, again: bool = False) -> None:
        """The rice changed: first the screens you can see, then the others, a few at a time."""
        if not self.tiles:
            return
        skin = self._skin()
        if skin.key == self._key and not again:
            return
        self._key = skin.key
        h = self.widget.get_height()

        def seen(t: Tile) -> bool:
            ok, r = t.compute_bounds(self.widget)
            return ok and r.get_y() < h and r.get_y() + r.get_height() > 0
        rest = []
        for t in self.tiles:
            t.screen.show(skin) if seen(t) else rest.append(t)
        if self._idle:
            GLib.source_remove(self._idle)
            self._idle = 0

        def more() -> bool:
            if not rest:
                self._idle = 0
                return False
            rest.pop(0).screen.show(skin)
            return True
        if rest:
            self._idle = GLib.idle_add(more, priority=GLib.PRIORITY_LOW)
