"""Launchers and lock screens in the drawn looks, and the plain frame of a notification."""

from __future__ import annotations

from string import Template
from typing import Any, Callable

from ...core import color as C
from ...core.desktop import font_str
from . import tones
from .look import Lock
from .looks import LOOKS


def popup(look: str, c: dict[str, str], dark: bool, radius: int) -> dict[str, Any]:
    """For programs that only know a box: its colours, the width of its line, and one radius."""
    t, s = tones(look, c, dark), LOOKS[look].shape
    return {"bg": t[s["paper"]], "fg": c["fg"], "line": t[s["line"]], "wide": s.get("thin") or max(2, s["wide"]), "radius": radius,
            "hot": t[s["hot"]], "on_hot": t[s["on_hot"]]}


# ------------------------------------------------------------------------ rofi
def rofi(look: str, c: dict[str, str], dark: bool, title_font: str, icon: int) -> str:
    """The layout, after the usual colours of a LinuxRicer rofi theme."""
    t, s = tones(look, c, dark), LOOKS[look].shape
    k, line, paper, hot, on_hot = LOOKS[look], t[s["line"]], t[s["paper"]], t[s["hot"]], t[s["on_hot"]]
    head, field, chosen = (Template(x).substitute({**c, **t, "line": line, "paper": paper, "dim": C.mix(line, c["bg"], 0.45)}) for x in (k.rofi_head, k.rofi_field, k.rofi_on))
    small = s.get("row", s["small"])
    return f"""
window {{ width: 620px; location: center; anchor: center; border: {max(1, s['wide'])}px; border-color: {line}; border-radius: {s['big']}; background-color: {paper}; }}
mainbox {{ padding: 20px 22px; spacing: 14px; children: [ textbox-title, inputbar, listview ]; }}
textbox-title {{ expand: false; str: "{k.rofi_title()}"; font: "{font_str(title_font, k.rofi_size)}"; {head} }}
inputbar {{ padding: 10px 16px; spacing: 12px; children: [ prompt, entry ]; {field} }}
prompt {{ text-color: {c['accent']}; }}
entry {{ placeholder: "{k.ask}"; placeholder-color: {c['muted']}; text-color: {c['fg']}; }}
listview {{ lines: 8; spacing: 5px; scrollbar: false; fixed-height: false; dynamic: true; }}
element {{ padding: 8px 14px; spacing: 12px; border-radius: {small}; }}
element normal.normal, element alternate.normal {{ text-color: {c['fg']}; }}
element selected.normal {{ background-color: {hot}; text-color: {on_hot}; {chosen} }}
element-icon {{ size: {icon}px; }}
"""


# -------------------------------------------------------------------- hyprlock
def hyprlock(look: str, c: dict[str, str], dark: bool, fonts: dict[str, Any], label: Callable, shape: Callable, field: Callable) -> list[str]:
    """The widgets of a lock screen, made with hyprlock's own building blocks (modules/wayland.py)."""
    t, k = tones(look, c, dark), LOOKS[look]
    return k.lock(Lock(t, c, fonts["ui"], fonts["mono"], fonts.get("title", fonts["ui"]), Lock.rgb(t[k.shape["line"]]), Lock.rgb(t[k.shape["paper"]]), label, shape, field))
