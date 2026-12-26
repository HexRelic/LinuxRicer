#!/usr/bin/env python3
"""Bundle the icon and GTK themes installed on THIS machine into the app.

Usage: python3 tools/bundle_themes.py

Reads ~/.local/share/icons, ~/.icons, ~/.local/share/themes and ~/.themes and
writes one reproducible archive per theme to

  linuxricer/data/bundled/icons/<Name>.tar.xz
  linuxricer/data/bundled/themes/<Name>.tar.xz
  linuxricer/data/bundled/SOURCES.md

install.sh unpacks them into <prefix>/share/icons and <prefix>/share/themes
(/usr for the .deb and Arch packages, ~/.local for a user install), so every
machine gets them without downloading anything.

Only themes listed in KNOWN are bundled: their upstream and licence were checked
by hand. A theme whose folder has no licence file gets the licence text added
(GPL-3.0 from /usr/share/common-licenses), as the GPL asks for a copy.

Left out: themes not in KNOWN, hicolor/default, LinuxRicer's own generated themes, icon-theme.cache
files (rebuilt or rescanned on the target), and symlinks that are absolute or
point outside their theme (they would dangle on another machine).
"""

from __future__ import annotations

import io
import lzma
import os
import re
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "linuxricer/data/bundled"
HOME = Path.home()
SOURCES = {"icons": [HOME / ".local/share/icons", HOME / ".icons"],
           "themes": [HOME / ".local/share/themes", HOME / ".themes"]}
SKIP = re.compile(r"^(hicolor|default|locolor|LinuxRicer.*)$")
GTK_SUBDIRS = ("gtk-2.0", "gtk-3.0", "gtk-4.0", "xfwm4", "gnome-shell", "cinnamon", "metacity-1")
# name -> (author, upstream, licence; the GPL texts carry no "or later" statement, so no version suffix)
KNOWN = {
    "BeautyDream": ("Sajjad Abdollahzadeh (sajjad606)", "https://store.kde.org/p/1425426", "GPL-3.0"),
    "BeautySolar": ("Sajjad Abdollahzadeh (sajjad606)", "https://www.opendesktop.org/p/2037657", "GPL-3.0"),
    "candy-icons": ("Eliver Lara", "https://github.com/EliverLara/candy-icons", "GPL-3.0"),
    "Dracula": ("Dracula Theme", "https://github.com/dracula/gtk", "GPL-3.0"),
    "catppuccin-macchiato-blue-standard": ("Catppuccin", "https://github.com/catppuccin/gtk", "GPL-3.0"),
    "catppuccin-macchiato-blue-standard+default-hdpi": ("Catppuccin", "https://github.com/catppuccin/gtk", "GPL-3.0"),
    "catppuccin-macchiato-blue-standard+default-xhdpi": ("Catppuccin", "https://github.com/catppuccin/gtk", "GPL-3.0"),
}
GPL3 = Path("/usr/share/common-licenses/GPL-3")
MTIME = 1767225600  # 2026-01-01, fixed so archives are reproducible


def wanted(kind: str, d: Path) -> bool:
    if not d.is_dir() or d.is_symlink() or SKIP.match(d.name):
        return False
    if d.name not in KNOWN:
        print(f"skipped  {d.name}: not in KNOWN (upstream and licence not checked)")
        return False
    if kind == "icons":
        return (d / "index.theme").is_file() or (d / "cursors").is_dir()
    return any((d / s).is_dir() for s in GTK_SUBDIRS)


def licence_files(d: Path) -> list[str]:
    return sorted(x.name for x in d.iterdir() if x.name.lower().startswith(("license", "licence", "copying")))


def pack(d: Path, dest: Path) -> tuple[int, int, int]:
    """Deterministic tar.xz of d (top folder = theme name). Returns files, links, dropped links."""
    files = links = dropped = 0
    root = d.resolve()
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.GNU_FORMAT) as tf:
        for dirpath, dirnames, filenames in os.walk(d):
            dirnames.sort()
            here = Path(dirpath)
            entries = [here] + [here / n for n in sorted(filenames)] + \
                      [here / n for n in dirnames if (here / n).is_symlink()]
            for p in entries:
                if p.name == "icon-theme.cache":
                    continue
                arc = str(Path(d.name) / p.relative_to(d)) if p != d else d.name
                if p.is_symlink():
                    tgt = os.readlink(p)
                    real = Path(os.path.realpath(p))
                    if tgt.startswith("/") or not real.is_relative_to(root) or not real.exists():
                        dropped += 1
                        continue
                    ti = tarfile.TarInfo(arc)
                    ti.type, ti.linkname, ti.mode = tarfile.SYMTYPE, tgt, 0o777
                    links += 1
                elif p.is_dir():
                    ti = tarfile.TarInfo(arc)
                    ti.type, ti.mode = tarfile.DIRTYPE, 0o755
                else:
                    ti = tarfile.TarInfo(arc)
                    ti.size, ti.mode = p.stat().st_size, 0o644
                ti.mtime, ti.uid, ti.gid, ti.uname, ti.gname = MTIME, 0, 0, "root", "root"
                if ti.isreg():
                    with open(p, "rb") as fh:
                        tf.addfile(ti, fh)
                    files += 1
                else:
                    tf.addfile(ti)
        if not licence_files(d):
            text = GPL3.read_bytes()
            ti = tarfile.TarInfo(f"{d.name}/LICENSE")
            ti.size, ti.mode, ti.mtime, ti.uid, ti.gid, ti.uname, ti.gname = len(text), 0o644, MTIME, 0, 0, "root", "root"
            tf.addfile(ti, io.BytesIO(text))
            files += 1
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(lzma.compress(buf.getvalue(), preset=9 | lzma.PRESET_EXTREME))
    return files, links, dropped


def main() -> int:
    rows = []
    for kind, bases in SOURCES.items():
        seen: set[str] = set()
        for base in bases:
            if not base.is_dir():
                continue
            for d in sorted(base.iterdir()):
                if d.name in seen or not wanted(kind, d):
                    continue
                seen.add(d.name)
                dest = OUT / kind / f"{d.name}.tar.xz"
                files, links, dropped = pack(d, dest)
                lic = ", ".join(licence_files(d)) or "LICENSE (added, GPL-3.0 text)"
                rows.append((kind, d.name, lic, files, links, dest.stat().st_size))
                print(f"{kind:6} {d.name:50} {files:6} files {links:6} links {dropped} dropped  "
                      f"{dest.stat().st_size / 1e6:5.1f} MB")
    for kind in SOURCES:
        names = {r[1] for r in rows if r[0] == kind}
        for old in (OUT / kind).glob("*.tar.xz") if (OUT / kind).is_dir() else []:
            if old.name[:-7] not in names:
                old.unlink()
    lines = ["# Bundled icon and GTK themes", "",
             "These themes are other people's work, shipped unchanged (minus caches and dangling links) under",
             "their own licence. `tools/bundle_themes.py` packs them; each archive carries its licence file.",
             "", "| Kind | Theme | Author | Upstream | Licence | Licence file | Files | Links | Size |",
             "|---|---|---|---|---|---|---|---|---|"]
    lines += [f"| {k} | {n} | {KNOWN[n][0]} | {KNOWN[n][1]} | {KNOWN[n][2]} | {lic} | {f} | {ln} | {s / 1e6:.1f} MB |"
              for k, n, lic, f, ln, s in rows]
    (OUT / "SOURCES.md").write_text("\n".join(lines) + "\n")
    print(f"total {sum(r[5] for r in rows) / 1e6:.1f} MB in {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
