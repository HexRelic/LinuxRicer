"""Windows on top: how to install an app, documents, the tour, what changed on its own, about."""

from __future__ import annotations

from typing import Callable

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gtk, Pango  # noqa: E402

from .. import HOMEPAGE, VERSION  # noqa: E402
from ..core import legal, packages  # noqa: E402
from . import widgets as W  # noqa: E402
from .counter import Bowl  # noqa: E402
from .panels import command, install_packages  # noqa: E402


def sheet(win, title: str, body: Gtk.Widget, width: int = 560, height: int = -1, pad: bool = True) -> Adw.Dialog:
    """A dialog with a title and something to read or do."""
    dlg = Adw.Dialog(title=title, content_width=width)
    if height > 0:
        dlg.set_content_height(height)
    bar = Adw.HeaderBar(css_classes=["flat"])
    view = Adw.ToolbarView()
    view.add_top_bar(bar)
    if pad:
        for side in ("start", "end"):
            getattr(body, f"set_margin_{side}")(24)
        body.set_margin_bottom(24)
    view.set_content(Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, propagate_natural_height=True, child=body) if pad else body)
    dlg.set_child(view)
    dlg.bar = bar
    dlg.present(win)
    return dlg


# ------------------------------------------------------------------ install
def how_to_install(win, m) -> Adw.Dialog:
    app, env, scope = win.app, win.app.env, win.app.settings.get("flatpak_scope")
    body = W.vbox(W.lead("Only from your system's own store or Flathub. LinuxRicer never runs an install script from the internet."), gap=10)
    if m.install_note:
        body.append(W.note(m.install_note))
    pkgs = m.packages.get(env.family, [])
    cmd = packages.display_command(env, pkgs) if pkgs else None

    def run(fn: Callable) -> Callable:
        return lambda: (dlg.close(), install_packages(win, m.name, fn, win.refresh_panel))
    if cmd:
        body.append(W.h3("From your system's store"))
        body.append(command(win, cmd, run(lambda: packages.run_install(env, pkgs))))
    elif pkgs and env.pkg_manager:
        body.append(W.lead(f"The store of {env.distro_name or 'your system'} doesn't have it."))
    if m.flatpak_install and env.has_flatpak:
        body.append(W.h3("From Flathub"))
        body.append(command(win, packages.flatpak_display(m.flatpak_install, scope), run(lambda: packages.run_flatpak(m.flatpak_install, scope))))
    if m.url:
        body.append(W.h3("The project"))
        body.append(W.link(m.url, lambda: W.open_uri(win, m.url), "external"))
    if not (cmd or m.flatpak_install or m.url or m.install_note):
        body.append(W.lead("No official package is known for your system."))
    if (cmd or m.flatpak_install) and app.settings.get("package_mode") != "pkexec":
        body.append(W.link("Want an Install button here? Turn it on in Settings, Installing software", lambda: (dlg.close(), win.settings_at("software"))))
    dlg = sheet(win, f"Install {m.name}", body)
    return dlg


# ---------------------------------------------------------- short questions
def drifts(win) -> Adw.Dialog:
    """What changed since it was applied, and by whom."""
    rows = [W.hbox(W.icon("note" if d.kind == "files" else "sliders"), W.vbox(W.label(d.name, wrap=True), W.label(f"Changed by {d.who}" if d.who else "Changed by something else, or by you",
                                                                                                               "lr-small", wrap=True), hexpand=True), gap=12, css=["lr-row"])
            for d in win.app.drifts]
    keep = W.button("Keep them", lambda: (dlg.close(), win.app.keep_drifts()), tip="Leave everything as it is now")
    back = W.button("Put back", lambda: (dlg.close(), win.app.repair()), "", "go", tip="Set these again as you applied them. You can undo it")
    dlg = sheet(win, "Changed since you applied", W.vbox(*rows, W.hbox(keep, back, gap=8, halign=Gtk.Align.END, margin_top=12)), 460)
    return dlg


def send_rice(win, pack: Callable, plain: Callable) -> Adw.Dialog:
    lst = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, css_classes=["lr-list", "soft"])
    for name, sub, do in (("With the wallpaper", "One .lrpack file, the best one to share", pack), ("Plain text", "One .json file you can read and edit, without the wallpaper", plain)):
        b = Gtk.Button(child=W.hbox(W.vbox(W.label(name), W.label(sub, "lr-small", wrap=True), hexpand=True), W.icon("go-next", 14), gap=10))
        W.named(b, name)
        b.connect("clicked", lambda _b, do=do: (dlg.close(), do()))
        lst.append(b)
    dlg = sheet(win, "Save as a file", W.vbox(W.lead("A rice file holds colours, fonts and choices. It can't run anything."), lst, gap=10), 440)
    return dlg


def tour(win) -> Adw.Dialog:
    lst = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, css_classes=["lr-list", "soft"])
    steps = (("Pick a rice or colours", "Take a box from the counter, or pull colours from your wallpaper.", lambda: win.show_tab("colors")),
             ("Wallpaper and fonts", "Paint a wallpaper that matches, choose your fonts.", lambda: win.show_tab("wallpaper")),
             ("Themes and icons", "Icons, pointer and app themes, or install one from a file.", lambda: win.show_tab("themes")),
             ("Apply everywhere", "See every change first. Undo any time.", win.app.apply_rice))
    for i, (name, sub, do) in enumerate(steps, 1):
        b = Gtk.Button(child=W.hbox(W.label(str(i), "lr-h2"), W.vbox(W.label(name, wrap=True), W.label(sub, "lr-small", wrap=True), hexpand=True), gap=14))
        W.named(b, name)
        b.connect("clicked", lambda _b, do=do: (dlg.close(), do()))
        lst.append(b)
    dlg = sheet(win, "Make it yours in four steps", lst, 440)
    return dlg


def about(win) -> Adw.Dialog:
    served = Bowl(120)
    served.set_palette(win.app.rice.palette)
    served.set_halign(Gtk.Align.CENTER)
    body = W.vbox(
        served, W.lead("Rice your Linux desktop from one place. LinuxRicer sends nothing anywhere. It goes online only for what you pick, like the fonts of a rice. Every change is shown first, saved and can be undone."),
        W.facts((("By", "HexRelic, © 2026"), ("Licence", "GNU GPL 3 or later"), ("Theme templates from", "CyberNetrunner-XFCE, Wildstyle-Graffiti-XFCE (MIT)"))),
        W.Flow(W.button("Website", lambda: W.open_uri(win, HOMEPAGE), "external"), W.button("Report a problem", lambda: W.open_uri(win, f"{HOMEPAGE}/issues"), "external"),
               W.button("Credits", lambda: credits(win), "heart")), gap=14)
    return sheet(win, f"LinuxRicer {VERSION}", body, 440)


# ---------------------------------------------------------------- documents
_TAGS: list[Gtk.TextTagTable] = []


def _tags() -> Gtk.TextTagTable:
    if not _TAGS:
        table = Gtk.TextTagTable()
        for name, props in (
                ("h1", dict(scale=1.6, weight=Pango.Weight.BOLD, pixels_below_lines=10)),
                ("h2", dict(scale=1.25, weight=Pango.Weight.BOLD, pixels_above_lines=18, pixels_below_lines=6)),
                ("h3", dict(weight=Pango.Weight.BOLD, pixels_above_lines=14, pixels_below_lines=4)), ("p", dict(pixels_below_lines=10)),
                ("li", dict(left_margin=46, indent=-16, pixels_below_lines=6)), ("head", dict(weight=Pango.Weight.BOLD, pixels_below_lines=4)),
                ("row", dict(pixels_below_lines=4)), ("pre", dict(scale=0.9)), ("gap", dict(pixels_above_lines=22)), ("b", dict(weight=Pango.Weight.BOLD)),
                ("code", dict(family="monospace"))):
            table.add(Gtk.TextTag(name=name, **props))
        _TAGS.append(table)
    return _TAGS[0]


def _render(buf: Gtk.TextBuffer, blocks) -> None:
    """Append legal.blocks() output to a buffer made with _tags()."""
    prev = "pre" if buf.get_char_count() else ""
    for kind, spans in blocks:
        start = buf.get_char_count()
        if kind == "li":
            buf.insert(buf.get_end_iter(), "•  ")
        for text, style in spans:
            it = buf.get_end_iter()
            if style:
                buf.insert_with_tags_by_name(it, text, style)
            else:
                buf.insert(it, text)
        buf.insert(buf.get_end_iter(), "\n")
        buf.apply_tag_by_name(kind, buf.get_iter_at_offset(start), buf.get_end_iter())
        # space after a table or a preformatted block, which have no space of their own
        if prev in ("head", "row", "pre") and kind not in ("head", "row") and start:
            line_end = buf.get_iter_at_offset(start)
            line_end.forward_to_line_end()
            buf.apply_tag_by_name("gap", buf.get_iter_at_offset(start), line_end)
        prev = kind


def document(win, title: str, fill: Callable[[Gtk.TextBuffer, str], None], languages: bool = False) -> Adw.Dialog:
    """A readable text; ``fill(buffer, language)`` writes it."""
    view = Gtk.TextView(editable=False, cursor_visible=False, wrap_mode=Gtk.WrapMode.WORD_CHAR, left_margin=28, right_margin=28, top_margin=10, bottom_margin=28)
    W.named(view, title)
    scroller = Gtk.ScrolledWindow(vexpand=True, child=view)
    dlg = sheet(win, title, scroller, 760, 640, pad=False)

    def show(lang: str) -> None:
        buf = Gtk.TextBuffer(tag_table=_tags())
        fill(buf, lang)
        view.set_buffer(buf)
        scroller.get_vadjustment().set_value(0)
    lang = legal.default_lang()
    if languages:
        dlg.languages = W.Seg(legal.LANGS, lang, show, "Language")
        dlg.bar.set_title_widget(dlg.languages)
    dlg.view = view
    show(lang)
    return dlg


def legal_doc(win, doc: str) -> Adw.Dialog:
    return document(win, legal.DOCS[doc][0], lambda buf, lang: _render(buf, legal.blocks(legal.doc_text(doc, lang))), languages=True)


def licence(win) -> Adw.Dialog:
    def fill(buf, _lang):
        notice, _sep, gpl = legal.license_text().partition("\n\n\n")
        _render(buf, [("pre", [(notice, "code")])])
        _render(buf, legal.blocks(legal.trademarks_text()))
        _render(buf, [("h2", [("GNU General Public License", "")]), ("pre", [(gpl, "code")])])
    return document(win, "License", fill)


def credits(win) -> Adw.Dialog:  # noqa: A001
    def fill(buf, _lang):
        _render(buf, legal.blocks(legal.credits_text()))
        _render(buf, [("h2", [("Licence texts", "")]), ("p", [("The texts that came with the files above. The icon and GTK themes and two Obsidian "
                                                              "themes are GPL-3.0, the same licence as LinuxRicer: see License.", "")])])
        for label, text in legal.credit_license_files():
            _render(buf, [("h3", [(label, "code")]), ("pre", [(text, "code")])])
    return document(win, "Open source credits", fill)
