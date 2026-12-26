#!/usr/bin/env python3
"""Pack the fonts installed on THIS machine into font packs for LinuxRicer.

Usage: python3 tools/build_fonts.py

Writes one zip per font family to dist/:

  linuxricer-fonts-<Family>-<date>.zip

Import them on another machine from Fonts > Install fonts (several at once is
fine); LinuxRicer unpacks only the font files into ~/.local/share/fonts and
refreshes the font cache. Nothing is downloaded.

Fonts are kept out of the app itself because they are big (~1.5 GB here,
Iosevka alone ~1 GB). Archives already inside the fonts folder (for example
JetBrainsMono.zip) are skipped: their fonts are normally installed next to them.
"""

from __future__ import annotations

import re
import sys
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
HOME = Path.home()
FONT_DIRS = [HOME / ".local/share/fonts", HOME / ".fonts"]
FONT_EXT = {".ttf", ".otf", ".ttc", ".otc"}
LICENCE = re.compile(r"^(licen[cs]e|copying|ofl)", re.I)


def family(name: str) -> str:
    """'JetBrainsMonoNLNerdFontMono-Bold.ttf' -> 'JetBrainsMono'."""
    stem = re.split(r"NerdFont|-", Path(name).stem)[0]
    return re.sub(r"NL$", "", stem) or "Other"


def main() -> int:
    DIST.mkdir(exist_ok=True)
    groups: dict[str, list[Path]] = {}
    licences: dict[Path, list[Path]] = {}
    for base in FONT_DIRS:
        if not base.is_dir():
            continue
        for f in sorted(base.rglob("*")):
            if f.is_file() and f.suffix.lower() in FONT_EXT:
                groups.setdefault(family(f.name), []).append(f)
            elif f.is_file() and LICENCE.match(f.name):
                licences.setdefault(f.parent, []).append(f)
    stamp = time.strftime("%Y.%m.%d")
    for fam, files in sorted(groups.items()):
        out = DIST / f"linuxricer-fonts-{fam}-{stamp}.zip"
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
            for f in files:
                zf.write(f, f"{fam}/{f.name}")
            for lic in sorted({x for f in files for x in licences.get(f.parent, [])}):
                zf.write(lic, f"{fam}/{lic.name}")
        raw = sum(f.stat().st_size for f in files)
        print(f"{out.relative_to(ROOT)}  {len(files)} fonts  {raw / 1e6:.0f} MB -> {out.stat().st_size / 1e6:.0f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
