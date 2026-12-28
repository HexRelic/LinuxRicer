"""The controls of the window: buttons, sliders, switches, choices, folds, and helpers around them."""

from __future__ import annotations

import ctypes
import difflib
import math
from pathlib import Path
from typing import Any, Callable, Iterable, Sequence

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("PangoCairo", "1.0")
gi.require_version("PangoFc", "1.0")
from gi.repository import Adw, Gdk, Gio, GLib, GObject, Gsk, Gtk, Pango, PangoCairo, PangoFc  # noqa: E402,F401 - PangoFc: fonts_changed()

from ..core import color as C  # noqa: E402
from ..core.log import log  # noqa: E402
from . import pen as P  # noqa: E402

VERTICAL, HORIZONTAL = Gtk.Orientation.VERTICAL, Gtk.Orientation.HORIZONTAL


# ------------------------------------------------------------------- basics
def icon(name: str, size: int = 16) -> Gtk.Image:
    img = Gtk.Image.new_from_icon_name(name if name.startswith("lr-") else f"lr-{name}-symbolic")
    img.set_pixel_size(size)
    return img


def label(text: str, *classes: str, wrap: bool = False, ellipsize: bool = False, xalign: float = 0.0, lines: int = 0,
          grow: bool = False, select: bool = False) -> Gtk.Label:
    lbl = Gtk.Label(label=text, xalign=xalign, css_classes=list(classes), hexpand=grow, selectable=select)
    if wrap:
        lbl.set_wrap(True)
        lbl.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
        lbl.set_natural_wrap_mode(Gtk.NaturalWrapMode.WORD)
    if ellipsize:
        lbl.set_ellipsize(Pango.EllipsizeMode.END)
    if lines:
        lbl.set_lines(lines)
    if select:
        lbl.set_can_focus(False)
    return lbl


def h2(text: str) -> Gtk.Label:
    return label(text, "lr-h2", wrap=True)


def h3(text: str) -> Gtk.Label:
    return label(text, "lr-h3", wrap=True)


def lead(text: str) -> Gtk.Label:
    return label(text, "lr-lead", wrap=True)


def note(text: str) -> Gtk.Label:
    return label(text, "lr-note", wrap=True)


def vbox(*kids: Gtk.Widget | None, gap: int = 0, css: Sequence[str] = (), **kw) -> Gtk.Box:
    return _box(VERTICAL, kids, gap, css, kw)


def hbox(*kids: Gtk.Widget | None, gap: int = 0, css: Sequence[str] = (), **kw) -> Gtk.Box:
    return _box(HORIZONTAL, kids, gap, css, kw)


def _box(way, kids, gap, css, kw) -> Gtk.Box:
    b = Gtk.Box(orientation=way, spacing=gap, css_classes=list(css), **kw)
    for k in kids:
        if k is not None:
            b.append(k)
    return b


def clear(box: Gtk.Widget) -> None:
    while (child := box.get_first_child()) is not None:
        box.remove(child)


def named(widget: Gtk.Widget, name: str) -> Gtk.Widget:
    """What a screen reader calls it."""
    widget.update_property([Gtk.AccessibleProperty.LABEL], [name])
    return widget


def and_(names: Sequence[str]) -> str:
    """One, two and three."""
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def later(fn: Callable[[], Any]) -> None:
    GLib.idle_add(lambda: (fn(), False)[1])


# ------------------------------------------------------------------ buttons
def button(text: str, on_click: Callable[[], Any] | None = None, glyph: str = "", *classes: str, tip: str = "") -> Gtk.Button:
    b = Gtk.Button(css_classes=["lr-btn", *classes], valign=Gtk.Align.CENTER)  # what is beside it can be higher: it stays as it is
    fill_button(b, text, glyph)
    if tip:
        b.set_tooltip_text(tip)
    if on_click:
        b.connect("clicked", lambda *_: on_click())
    return b


def fill_button(b: Gtk.Button, text: str, glyph: str = "") -> None:
    lbl = Gtk.Label(label=text, ellipsize=Pango.EllipsizeMode.END)
    b.set_child(hbox(icon(glyph, 15), lbl, gap=8, halign=Gtk.Align.CENTER) if glyph else lbl)
    named(b, text)


def whole(b: Gtk.Widget) -> None:
    """The words on this button are never cut short; what is beside it wraps."""
    c = b.get_first_child()
    while c is not None:
        if isinstance(c, Gtk.Label):
            c.set_ellipsize(Pango.EllipsizeMode.NONE)
        whole(c)
        c = c.get_next_sibling()


def round_button(glyph: str, tip: str, on_click: Callable[[], Any] | None = None, *classes: str) -> Gtk.Button:
    b = Gtk.Button(child=icon(glyph, 16), tooltip_text=tip, css_classes=["lr-round", *classes], valign=Gtk.Align.CENTER)
    named(b, tip)
    if on_click:
        b.connect("clicked", lambda *_: on_click())
    return b


def link(text: str, on_click: Callable[[], Any], glyph: str = "", *classes: str) -> Gtk.Button:
    b = Gtk.Button(css_classes=["lr-link", *classes], halign=Gtk.Align.START)
    lbl = Gtk.Label(label=text, ellipsize=Pango.EllipsizeMode.END)
    b.set_child(hbox(icon(glyph, 13), lbl, gap=6) if glyph else lbl)
    b.connect("clicked", lambda *_: on_click())
    return b


class Holder(Gtk.Box):
    """The base of every container that places its children itself.

    Something has to let go of the children when the container is thrown away, or they keep
    pointing at freed memory. A ``do_dispose`` in Python can't be relied on: PyGObject 3.50
    (Debian 13) skips it once the Python side is gone. Gtk.Box does it in C, every time."""

    def __init__(self, layout: Gtk.LayoutManager | None = None, **kw) -> None:
        super().__init__(css_name="widget", **kw)
        self.set_layout_manager(layout)


class Flow(Holder):
    """Widgets in a row that go on to the next line when there is no room."""

    def __init__(self, *kids: Gtk.Widget | None, gap: int = 8, row_gap: int | None = None, **kw) -> None:
        super().__init__(**kw)
        self.gap, self.row_gap = gap, gap if row_gap is None else row_gap
        for k in kids:
            if k is not None:
                self.append(k)

    def append(self, child: Gtk.Widget) -> None:
        child.insert_before(self, None)

    def remove(self, child: Gtk.Widget) -> None:
        child.unparent()

    def kids(self) -> list[Gtk.Widget]:
        out, k = [], self.get_first_child()
        while k is not None:
            if k.get_visible():
                out.append(k)
            k = k.get_next_sibling()
        return out

    def _lines(self, width: int) -> list[list[tuple[Gtk.Widget, int, int]]]:
        lines: list[list[tuple[Gtk.Widget, int, int]]] = [[]]
        used = 0
        for k in self.kids():
            least, natural, _a, _b = k.measure(HORIZONTAL, -1)
            w = max(least, min(natural, width))
            h = k.measure(VERTICAL, w)[1]
            if lines[-1] and used + self.gap + w > width:
                lines.append([])
                used = 0
            used += w + (self.gap if lines[-1] else 0)
            lines[-1].append((k, w, h))
        return lines

    def do_get_request_mode(self):
        return Gtk.SizeRequestMode.HEIGHT_FOR_WIDTH

    def do_measure(self, way, for_size):
        kids = self.kids()
        if way == HORIZONTAL:
            sizes = [k.measure(HORIZONTAL, -1) for k in kids]
            return max((s[0] for s in sizes), default=0), sum(s[1] for s in sizes) + self.gap * max(0, len(kids) - 1), -1, -1
        lines = self._lines(for_size if for_size > 0 else 10000)
        h = sum(max((x[2] for x in line), default=0) for line in lines) + self.row_gap * (len(lines) - 1)
        return h, h, -1, -1

    def do_size_allocate(self, width, _height, _base):
        y = 0
        rtl = self.get_direction() == Gtk.TextDirection.RTL
        for line in self._lines(width):
            tall, x = max((i[2] for i in line), default=0), 0
            for k, w, h in line:
                r = Gdk.Rectangle()
                r.x, r.y, r.width, r.height = width - x - w if rtl else x, y + (tall - h) // 2, w, h
                k.size_allocate(r, -1)
                x += w + self.gap
            y += tall + self.row_gap


class Fit(Holder):
    """A few words that have to stay on one line: in a wide font they get smaller until they fit, down to 70%."""

    def __init__(self, child: Gtk.Label, **kw) -> None:
        super().__init__(hexpand=True, **kw)
        self.words = child
        child.set_ellipsize(Pango.EllipsizeMode.END)
        child.insert_before(self, None)

    def do_get_request_mode(self):
        return Gtk.SizeRequestMode.CONSTANT_SIZE

    def do_measure(self, way, _for):
        natural = self.words.measure(way, -1)[1]
        return round(natural * 0.7) if way == HORIZONTAL else natural, natural, -1, -1

    def do_size_allocate(self, width, height, _base):
        natural = self.words.measure(HORIZONTAL, -1)[1]
        size = max(0.7, min(1.0, width / max(1, natural)))
        smaller = Gsk.Transform().translate(P.point(0, height * (1 - size) / 2)).scale(size, size) if size < 1 else None
        self.words.allocate(math.ceil(width / size), height, -1, smaller)


# ----------------------------------------------------------------- controls
def no_wheel(w: Gtk.Widget) -> None:
    """The mouse wheel scrolls the page, it never changes a value on the way."""
    found = w.observe_controllers()
    for c in [found.get_item(i) for i in range(found.get_n_items())]:
        if isinstance(c, Gtk.EventControllerScroll):
            w.remove_controller(c)


def slide(handle: Gtk.Widget, still: Gtk.Widget, start: Callable[[], Any], move: Callable[[float], Any], end: Callable[[], Any] | None = None) -> None:
    """Lets a handle be dragged sideways: ``move`` gets how far the pointer has come.

    It is measured on ``still``, a widget that stays where it is. GestureDrag measures on the
    handle, which has moved by then: the handle would jump back and forth and fall behind."""
    drag, at = Gtk.GestureDrag(), [0.0]

    def x() -> float:
        _ok, px, py = drag.get_point(None)
        return handle.compute_point(still, P.point(px, py))[1].x

    def begin(*_a) -> None:
        handle.grab_focus()
        at[0] = x()
        start()
    drag.connect("drag-begin", begin)
    drag.connect("drag-update", lambda *_a: move(x() - at[0]))
    if end:
        drag.connect("drag-end", lambda *_a: end())
    handle.add_controller(drag)


def show_value(v: float, unit: str, digits: int = 0) -> str:
    return f"{round(v * 100)}%" if unit == "%" else f"{v:.{digits}f}{unit}"


class Range(Gtk.Box):
    """A slider with its name and value."""

    def __init__(self, name: str, value: float, least: float, most: float, step: float, on_change: Callable[[float], Any], unit: str = "",
                 digits: int = 0, sub: str = "") -> None:
        super().__init__(orientation=VERTICAL, css_classes=["lr-row"])
        whole = float(step).is_integer() and not digits and unit != "%"
        self.shown = label(show_value(value, unit, digits), "lr-num")
        self.append(hbox(label(name, grow=True, wrap=True), self.shown, gap=8))
        if sub:
            self.append(label(sub, "lr-small", wrap=True))
        self.scale = Gtk.Scale.new_with_range(HORIZONTAL, least, most, step)
        self.scale.add_css_class("lr-range")
        self.scale.set_draw_value(False)
        self.scale.set_value(value)
        self.scale.set_digits(-1 if whole else 3)
        named(self.scale, name)
        no_wheel(self.scale)
        self.append(self.scale)
        self.value = value

        def changed(s):
            v = round(least + round((s.get_value() - least) / step) * step, 4)
            v = int(v) if whole else v
            self.shown.set_text(show_value(v, unit, digits))
            if v != self.value:
                self.value = v
                on_change(v)
        self.scale.connect("value-changed", changed)


class Switch(Gtk.Box):
    """A name, a line about it, and a switch."""

    def __init__(self, name: str, active: bool, on_change: Callable[[bool], Any], sub: str = "", tail: Gtk.Widget | None = None) -> None:
        super().__init__(spacing=14, css_classes=["lr-row"])
        words = vbox(label(name, wrap=True), label(sub, "lr-small", wrap=True) if sub else None, gap=2, hexpand=True, valign=Gtk.Align.CENTER)
        self.append(words)
        if tail is not None:
            self.append(tail)
        self.switch = Gtk.Switch(active=active, valign=Gtk.Align.CENTER)
        named(self.switch, name)
        self._id = self.switch.connect("notify::active", lambda s, _p: on_change(s.get_active()))
        self.append(self.switch)

    def set_quietly(self, active: bool) -> None:
        self.switch.handler_block(self._id)
        self.switch.set_active(active)
        self.switch.handler_unblock(self._id)


class Seg(Gtk.Box):
    """A few choices next to each other; one of them is on."""

    def __init__(self, choices: Iterable[tuple[Any, str]], current: Any, on_change: Callable[[Any], Any], name: str = "") -> None:
        super().__init__(css_classes=["lr-seg"], homogeneous=False, accessible_role=Gtk.AccessibleRole.RADIO_GROUP)
        self.buttons: dict[Any, Gtk.ToggleButton] = {}
        if name:
            named(self, name)
        first = None
        for value, text in choices:
            b = Gtk.ToggleButton(child=Gtk.Label(label=text, ellipsize=Pango.EllipsizeMode.END), active=value == current, hexpand=True,
                                 group=first, tooltip_text=text if len(text) > 12 else None)
            named(b, text)
            first = first or b
            b.connect("toggled", lambda w, v=value: w.get_active() and on_change(v))
            self.buttons[value] = b
            self.append(b)


def pick(choices: Iterable[tuple[Any, str]], current: Any, on_change: Callable[[Any], Any], name: str) -> Gtk.DropDown:
    """A drop-down; long lists can be searched."""
    choices = list(choices)
    values = [v for v, _t in choices]
    dd = Gtk.DropDown.new_from_strings([t for _v, t in choices])
    dd.add_css_class("lr-pick")
    dd.set_hexpand(True)
    if len(choices) > 12:
        dd.set_enable_search(True)
        dd.set_expression(Gtk.PropertyExpression.new(Gtk.StringObject, None, "string"))
        dd.set_search_match_mode(Gtk.StringFilterMatchMode.SUBSTRING)
    dd.set_selected(values.index(current) if current in values else 0)
    dd.connect("notify::selected", lambda w, _p: w.get_selected() < len(values) and on_change(values[w.get_selected()]))
    named(dd, name)
    return dd


def field(name: str, body: Gtk.Widget, sub: str = "") -> Gtk.Box:
    """A name, a line about it, and any control under them."""
    return vbox(label(name, wrap=True), label(sub, "lr-small", wrap=True) if sub else None, vbox(body, margin_top=6), gap=1, css=["lr-row"])


def entry(text: str, on_change: Callable[[str], Any] | None = None, hint: str = "", most: int = 200, on_enter: Callable[[str], Any] | None = None,
          name: str = "") -> Gtk.Entry:
    e = Gtk.Entry(text=text, placeholder_text=hint, max_length=most, hexpand=True, css_classes=["lr-field"])
    named(e, name or hint)
    if on_change:
        e.connect("changed", lambda w: on_change(w.get_text()))
    if on_enter:
        e.connect("activate", lambda w: on_enter(w.get_text()))
    return e


def search_entry(text: str, hint: str, on_change: Callable[[str], Any]) -> Gtk.Entry:
    e = entry(text, on_change, hint)
    e.set_icon_from_icon_name(Gtk.EntryIconPosition.PRIMARY, "lr-search-symbolic")
    return e


class Fold(Gtk.Box):
    """A line that opens. What is inside is made the first time it does."""

    def __init__(self, title: str, make: Callable[[], Gtk.Widget], hint: str = "", is_open: bool = False,
                 on_toggle: Callable[[bool], Any] | None = None, lead_widget: Gtk.Widget | None = None) -> None:
        super().__init__(orientation=VERTICAL, css_classes=["lr-fold"])
        self.make, self.made = make, False
        turn = icon("go-next", 13)
        turn.add_css_class("lr-turn")
        self.title = label(title, grow=True, ellipsize=True)
        head = hbox(self.title, label(hint, "lr-lead") if hint else None, turn, gap=10)
        self.head = Gtk.ToggleButton(child=head, hexpand=True)
        named(self.head, title)
        self.inside = Gtk.Revealer(transition_type=Gtk.RevealerTransitionType.SLIDE_DOWN, transition_duration=140)
        if lead_widget is not None:
            self.remove_css_class("lr-fold")
            self.append(hbox(lead_widget, vbox(self.head, css=["lr-fold"], hexpand=True), gap=10))
        else:
            self.append(self.head)
        self.append(self.inside)
        self.head.connect("toggled", self._toggled)
        self._on_toggle = on_toggle
        if is_open:
            self.head.set_active(True)

    def _toggled(self, b) -> None:
        on = b.get_active()
        if on and not self.made:
            self.made = True
            child = self.make()
            child.set_margin_bottom(14)
            self.inside.set_child(child)
        self.inside.set_reveal_child(on)
        b.update_state([Gtk.AccessibleState.EXPANDED], [int(on)])
        if self._on_toggle:
            self._on_toggle(on)


def facts(rows: Iterable[tuple[str, str]]) -> Gtk.Box:
    return vbox(*(hbox(label(a, "lr-lead", grow=True), label(b, xalign=1.0, wrap=True), gap=12) for a, b in rows), css=["lr-facts"])


class Art(Gtk.Widget):
    """A widget drawn with a pen: draw(pen, width, height)."""

    def __init__(self, draw: Callable[[P.Pen, float, float], None], w: int = 0, h: int = 0, name: str = "", **kw) -> None:
        super().__init__(accessible_role=Gtk.AccessibleRole.IMG if name else Gtk.AccessibleRole.PRESENTATION, **kw)
        self.draw, self.w, self.h = draw, w, h
        if name:
            named(self, name)

    def do_measure(self, way, _for):
        n = self.w if way == HORIZONTAL else self.h
        return n, n, -1, -1

    def do_snapshot(self, snapshot):
        self.draw(P.Pen(snapshot), self.get_width(), self.get_height())


def ink(widget: Gtk.Widget, name: str) -> Gdk.RGBA:
    """A colour of the window by its name in ui/style.py."""
    ok, c = widget.get_style_context().lookup_color(name)
    return c if ok else widget.get_color()


# -------------------------------------------------------------------- texts
def code_view(text: str, height: int = 280) -> Gtk.Widget:
    tv = Gtk.TextView(editable=False, monospace=True, cursor_visible=False, css_classes=["lr-code"])
    tv.get_buffer().set_text(text)
    return _frame(tv, text.count("\n") + 1, height)


def diff_view(before: str | None, after: str | None, height: int = 360) -> Gtk.Widget:
    tv = Gtk.TextView(editable=False, monospace=True, cursor_visible=False, css_classes=["lr-code"])
    buf = tv.get_buffer()
    add = buf.create_tag("add", foreground="#2ec27e", background="rgba(46,194,126,0.10)")
    rem = buf.create_tag("rem", foreground="#e35d6a", background="rgba(224,27,36,0.09)")
    hdr = buf.create_tag("hdr", foreground="#62a0ea", weight=Pango.Weight.BOLD)
    if before is None:
        lines = [("+ " + ln, add) for ln in (after or "").splitlines()]
        if len(lines) > 1500:
            lines = lines[:1500] + [("… (truncated)", hdr)]
    else:
        lines = []
        for ln in difflib.unified_diff(before.splitlines(), (after or "").splitlines(), "current", "new", lineterm="", n=3):
            if ln.startswith(("+++", "---")):
                continue
            lines.append((ln, add if ln.startswith("+") else rem if ln.startswith("-") else hdr if ln.startswith("@@") else None))
        if not lines:
            lines = [("(no changes)", hdr)]
    for ln, tag in lines:
        it = buf.get_end_iter()
        if tag is not None:
            buf.insert_with_tags(it, ln + "\n", tag)
        else:
            buf.insert(it, ln + "\n")
    return _frame(tv, len(lines), height)


def _frame(tv: Gtk.TextView, lines: int, height: int) -> Gtk.Widget:
    sw = Gtk.ScrolledWindow(min_content_height=min(height, 34 + 17 * lines), max_content_height=height, propagate_natural_height=True,
                            child=tv, overflow=Gtk.Overflow.HIDDEN, hexpand=True)
    return sw


def copy_text(widget: Gtk.Widget, text: str) -> None:
    widget.get_clipboard().set_content(Gdk.ContentProvider.new_for_value(GObject.Value(str, text)))


# ------------------------------------------------------------ outside world
def open_uri(parent: Gtk.Window | None, uri: str) -> None:
    Gtk.UriLauncher.new(uri).launch(parent, None, None, None)


def open_folder(parent: Gtk.Window | None, path: Path | str) -> None:
    p = Path(path)
    if p.exists():
        Gtk.FileLauncher.new(Gio.File.new_for_path(str(p))).launch(parent, None, None, None)


def choose_file(parent: Gtk.Window, title: str, name: str, patterns: Iterable[str], done: Callable[[Path], Any], many: bool = False) -> None:
    """The file chooser. ``patterns``: "*.json", or "image/*" for a kind of file. With ``many``, done() gets a list."""
    dlg = Gtk.FileDialog(title=title)
    flt = Gtk.FileFilter(name=name)
    for p in patterns:
        (flt.add_mime_type if "/" in p else flt.add_pattern)(p)
    store = Gio.ListStore.new(Gtk.FileFilter)
    store.append(flt)
    dlg.set_filters(store)

    def finish(d, res):
        try:
            if many:
                files = d.open_multiple_finish(res)
                got = [files.get_item(i).get_path() for i in range(files.get_n_items())]
                done([Path(p) for p in got if p])
            elif path := d.open_finish(res).get_path():
                done(Path(path))
        except GLib.Error:
            return  # closed without a choice
    (dlg.open_multiple if many else dlg.open)(parent, None, finish)


def save_file(parent: Gtk.Window, title: str, name: str, done: Callable[[Path], Any]) -> None:
    dlg = Gtk.FileDialog(title=title, initial_name=name)

    def finish(d, res):
        try:
            path = d.save_finish(res).get_path()
        except GLib.Error:
            return
        if path:
            done(Path(path))
    dlg.save(parent, None, finish)


def families() -> list[tuple[str, bool]]:
    """(name, monospace) of every font family on this computer."""
    return sorted(((f.get_name(), f.is_monospace()) for f in PangoCairo.FontMap.get_default().list_families()), key=lambda f: f[0].lower())


def font_installed(family: str) -> bool:
    fam = family.lower()
    return any(name.lower() == fam for name, _m in families())


def fonts_changed() -> None:
    """Fonts were added: this window uses them from now on. GTK only looks again by itself where the desktop tells it to,
    and never into a font folder that is new. Other programs see them when they start."""
    try:
        ctypes.CDLL("libfontconfig.so.1").FcInitReinitialize()
        PangoCairo.FontMap.get_default().config_changed()
    except (OSError, AttributeError) as e:
        log.warning("new fonts show up after a restart: %s", e)
    P.forget_text()


def color_button(hex_: str, on_change: Callable[[str], None], name: str) -> Gtk.ColorDialogButton:
    btn = Gtk.ColorDialogButton(dialog=Gtk.ColorDialog(with_alpha=False, modal=True), valign=Gtk.Align.CENTER, rgba=P.rgba(hex_), tooltip_text=name)
    btn.connect("notify::rgba", lambda b, _p: on_change(C.from_rgbf(b.get_rgba().red, b.get_rgba().green, b.get_rgba().blue)))
    return btn


# ------------------------------------------------------------------ dialogs
def alert(parent: Gtk.Widget, heading: str, body: str, responses: list[tuple[str, str, str | None]],
          on_response: Callable[[str], None] | None = None, default: str | None = None, extra: Gtk.Widget | None = None) -> Adw.AlertDialog:
    """responses: [(id, label, appearance: None|'suggested'|'destructive')]; the first one is also Escape."""
    dlg = Adw.AlertDialog(heading=heading, body=body)
    for rid, lbl, app in responses:
        dlg.add_response(rid, lbl)
        if app:
            dlg.set_response_appearance(rid, Adw.ResponseAppearance.SUGGESTED if app == "suggested" else Adw.ResponseAppearance.DESTRUCTIVE)
    if extra is not None:
        dlg.set_extra_child(extra)
    if default:
        dlg.set_default_response(default)
    dlg.set_close_response(responses[0][0])
    if on_response:
        dlg.connect("response", lambda _d, r: on_response(r))
    dlg.present(parent)
    return dlg


def ask(parent: Gtk.Widget, heading: str, body: str, yes: str, then: Callable[[], Any], danger: bool = False) -> None:
    alert(parent, heading, body, [("cancel", "Cancel", None), ("yes", yes, "destructive" if danger else "suggested")],
          lambda r: r == "yes" and then(), None if danger else "yes")


def ask_name(parent: Gtk.Widget, heading: str, body: str, yes: str, text: str, then: Callable[[str], Any]) -> None:
    e = Gtk.Entry(text=text, max_length=64, activates_default=True)
    named(e, "Name")

    def go(r):
        if r == "yes" and e.get_text().strip():
            then(e.get_text().strip())
    alert(parent, heading, body, [("cancel", "Cancel", None), ("yes", yes, "suggested")], go, "yes", e)
