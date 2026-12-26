"""One size in every state.

A style sheet may give a button other colours while the pointer is over it or its window is in the background, but never
another size: everything next to it would move. That happens without anyone writing it, as soon as
``toolbar, toolbar:backdrop { padding: 2px }`` meets ``.app toolbar { padding: 6px }``: the second one wins, except in
the background. So sizes are only ever taken from rules about a widget at rest."""

from __future__ import annotations

import re

_TEXT = r'(?:/\*.*?\*/|"[^"]*"|[^{}"/]|/(?!\*))'
_RULE = re.compile(rf"({_TEXT}+)\{{({_TEXT}*)\}}", re.S)
_BEFORE = re.compile(r"(.*(?:\*/|;))?(.*)", re.S)  # comments and @define-color lines stand before the first selector
_DECLARATION = re.compile(r'([\w-]+)\s*:\s*((?:"[^"]*"|[^;"])*)')
_STATE = re.compile(r":(?:hover|active|checked|selected|focus(?:-within|-visible)?|backdrop|disabled|indeterminate|drop|link|visited)\b")
_SIZE = re.compile(r"(?:padding|margin)(?:-\w+)?|min-(?:width|height)|border(?:-(?:top|right|bottom|left))?-(?:width|style)|border-spacing"
                   r"|font(?:-(?:size|weight|family|style|stretch))?|letter-spacing|line-height|-gtk-icon-size")
_LINE = re.compile(r"border(?:-(?:top|right|bottom|left))?")
_LINE_IS = re.compile(r"(?:[\d.]+(?:px|em)?\s+)?(?:solid|dashed|dotted|double|inset|outset|groove|ridge)\s+(.+)", re.S)
# Files and rows in a list are painted, not laid out: a line around a chosen one takes no room.
_PAINTED = re.compile(r"(?:iconview|treeview|\.view|\.cell)[^\s>]*$")


def _selectors(text: str) -> list[str]:
    """At the commas, but not at those inside :not(...)."""
    return [s.strip() for s in re.split(r",(?![^(]*\))", text) if s.strip()]


def _moves(selector: str) -> bool:
    return bool(_STATE.search(selector)) and not (":selected" in selector and _PAINTED.search(selector))


def _only_paint(body: str) -> str:
    out = []
    for name, value in _DECLARATION.findall(re.sub(r"/\*.*?\*/", "", body, flags=re.S)):
        if _LINE.fullmatch(name):  # keep its colour; no line at all is one that can't be seen
            line = _LINE_IS.fullmatch(value.strip())
            name, value = f"{name}-color", line.group(1) if line else "transparent"
        elif _SIZE.fullmatch(name):
            continue
        out.append(f"{name}: {value.strip()};")
    return " ".join(out)


def steady(css: str) -> str:
    """The same style sheet, in which only colours, pictures and shadows depend on the state of a widget."""
    def one(m: re.Match[str]) -> str:
        head, body = m.groups()
        before, where = _BEFORE.fullmatch(head).groups()  # type: ignore[union-attr]  # it matches anything
        every = _selectors(where)
        moving = [s for s in every if _moves(s)]
        if not moving or not any(_LINE.fullmatch(n) or _SIZE.fullmatch(n) for n, _ in _DECLARATION.findall(body)):
            return m.group(0)
        rest, paint = [s for s in every if s not in moving], _only_paint(body)
        rules = [f"{', '.join(rest)} {{{body}}}"] if rest else []
        rules += [f"{', '.join(moving)} {{ {paint} }}"] if paint else []
        return f"{before or ''}\n" + "\n".join(rules)
    return _RULE.sub(one, css)
