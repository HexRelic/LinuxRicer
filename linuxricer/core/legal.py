"""The legal documents shown under Settings, Legal: privacy policy, terms of use, legal notice,
license and open source credits.

The texts ship in ``data/legal`` (copies of ``docs/legal``, ``LICENSE``, ``NOTICE``,
``TRADEMARKS.md`` and ``THIRD_PARTY_LICENSES.md``; ``tools/sync_legal.py`` refreshes them and a
test checks they match). This module only reads files that are part of LinuxRicer itself.

The Markdown is turned into simple blocks for a text view: headings, paragraphs, list items,
table rows and preformatted text, with bold and code spans. Links keep their text; web links
also show the address, since a link to another document of the repository means nothing here.
"""

from __future__ import annotations

import locale
import os
import re
from pathlib import Path

from .paths import DATA_ROOT

LEGAL = DATA_ROOT / "legal"

# id -> (title, file stem); these three come in English and Italian
DOCS = {
    "privacy": ("Privacy policy", "PRIVACY"),
    "terms": ("Terms of use", "TERMS"),
    "notice": ("Legal notice", "LEGAL-NOTICE"),
}
LANGS = (("en", "English"), ("it", "Italiano"))

_INDEX_RE = re.compile(r"^- \S+ \[[^\]]*\]\(#[^)]*\)\s*$")  # the emoji index at the top of each document
_OTHER_LANG_RE = re.compile(r"\s*\[(?:Versione italiana|English version)\]\([^)]*\)\.?")
_LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
_SPAN_RE = re.compile(r"(\*\*[^*]+\*\*|`[^`]+`)")


def default_lang() -> str:
    for var in ("LC_ALL", "LC_MESSAGES", "LANG", "LANGUAGE"):
        value = os.environ.get(var, "")
        if value:
            return "it" if value.lower().startswith("it") else "en"
    try:
        loc = locale.getlocale()[0] or ""
    except ValueError:
        loc = ""
    return "it" if loc.lower().startswith("it") else "en"


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return ""


def doc_text(doc: str, lang: str = "en") -> str:
    """Markdown source of one of :data:`DOCS` in ``lang`` (falls back to English)."""
    _title, stem = DOCS[doc]
    text = _read(LEGAL / f"{stem}.it.md") if lang == "it" else ""
    return text or _read(LEGAL / f"{stem}.md")


def license_text() -> str:
    """The NOTICE, then the full GPL text."""
    parts = [_read(LEGAL / "NOTICE").strip(), _read(LEGAL / "LICENSE").strip()]
    return "\n\n\n".join(p for p in parts if p)


def trademarks_text() -> str:
    return _read(LEGAL / "TRADEMARKS.md")


def credit_license_files() -> list[tuple[str, str]]:
    """(label, text) of every licence text shipped with third-party files, identical texts once."""
    found: list[Path] = []
    font = DATA_ROOT / "bundled" / "fonts" / "OFL.txt"
    if font.is_file():
        found.append(font)
    for pattern in ("ports/*/licenses/*", "obsidian-themes/*/LICENSE", "templates/*/LICENSE*"):
        found.extend(sorted(p for p in DATA_ROOT.glob(pattern) if p.is_file()))
    seen: dict[str, int] = {}
    out: list[tuple[str, str]] = []
    for p in found:
        text = _read(p).strip()
        if not text:
            continue
        label = str(p.relative_to(DATA_ROOT.parent))
        if text in seen:
            i = seen[text]
            out[i] = (out[i][0] + "\n" + label, text)
            continue
        seen[text] = len(out)
        out.append((label, text))
    return out


def credits_text() -> str:
    return _read(LEGAL / "THIRD_PARTY_LICENSES.md")


# ------------------------------------------------------------------ markdown -> blocks
def spans(text: str) -> list[tuple[str, str]]:
    """Inline text as (text, style) pairs, style "" | "b" | "code"."""
    def link(m: re.Match) -> str:
        label, url = m.group(1), m.group(2)
        if url.startswith("mailto:") or not url.startswith(("http://", "https://")) or label == url:
            return label
        return f"{label} ({url})"

    text = _LINK_RE.sub(link, text)
    out: list[tuple[str, str]] = []
    for part in _SPAN_RE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            out.append((part[2:-2], "b"))
        elif part.startswith("`") and part.endswith("`") and len(part) > 2:
            out.append((part[1:-1], "code"))
        else:
            out.append((part, ""))
    return out


def blocks(md: str) -> list[tuple[str, list[tuple[str, str]]]]:
    """Markdown as (kind, spans) blocks; kind is h1 | h2 | h3 | p | li | head | row | pre."""
    out: list[tuple[str, list[tuple[str, str]]]] = []
    para: list[str] = []
    pre: list[str] | None = None

    def flush() -> None:
        if para:
            out.append(("p", spans(" ".join(s.strip() for s in para))))
            para.clear()

    for raw in md.splitlines():
        line = raw.rstrip()
        if line.startswith("```"):
            flush()
            if pre is None:
                pre = []
            else:
                out.append(("pre", [("\n".join(pre), "code")]))
                pre = None
            continue
        if pre is not None:
            pre.append(raw)
            continue
        if _INDEX_RE.match(line):
            continue
        line = _OTHER_LANG_RE.sub("", line)
        if not line.strip():
            flush()
            continue
        m = re.match(r"^(#{1,3}) (.*)$", line)
        if m:
            flush()
            out.append((f"h{len(m.group(1))}", spans(m.group(2))))
        elif re.match(r"^\s*[-*] ", line):
            flush()
            out.append(("li", spans(re.sub(r"^\s*[-*] ", "", line))))
        elif line.startswith("|"):
            flush()
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if all(re.fullmatch(r":?-{3,}:?", c) for c in cells if c) or not any(cells):
                if any(cells) and out and out[-1][0] == "row":
                    out[-1] = ("head", out[-1][1])  # the row above a |---| line is a header
                continue
            row: list[tuple[str, str]] = []
            for i, c in enumerate(x for x in cells if x):
                if i:
                    row.append(("  ·  ", ""))
                row.extend(spans(c))
            out.append(("row", row))
        else:
            para.append(line)
    flush()
    if pre is not None:
        out.append(("pre", [("\n".join(pre), "code")]))
    return out
