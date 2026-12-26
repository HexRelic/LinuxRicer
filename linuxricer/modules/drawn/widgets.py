"""Selectors and rules for GTK 4 that the looks share."""

from __future__ import annotations

ICON = "headerbar button.image-button:not(.star):not(.minimize):not(.maximize):not(.close)"  # not the window's own buttons
WC = "headerbar windowcontrols > button"
SMALL = "headerbar button.image-button, headerbar menubutton > button { padding: 2px; min-width: 24px; min-height: 24px; }"


def controls(size: int) -> str:
    """The window's buttons are drawn on the picture inside them: that one stays round however high the bar is."""
    return (f"{WC} {{ background: none; border: none; box-shadow: none; padding: 0; margin: 0 2px; min-width: {size}px; min-height: {size}px; }}\n"
            f"{WC} > image {{ min-width: {size}px; min-height: {size}px; padding: 0; }}")


def arrow(paper: str, line: str) -> str:
    return f"popover > arrow {{ background: {paper}; border: {line}; }}"
