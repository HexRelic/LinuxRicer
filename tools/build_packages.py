#!/usr/bin/env python3
"""Build release artefacts into dist/:

  linuxricer_<ver>_all.deb             Debian / Ubuntu / Mint
  linuxricer-<ver>-1-any.pkg.tar.zst   Arch (pacman -U)
  linuxricer-<ver>-source.zip          source tree (tracked files)
  linuxricer-<ver>.bundle              git bundle of the repository

Only local tools are used (dpkg-deb, fakeroot, tar, zstd, git). Nothing is
downloaded. Packages contain only files from this repository.

Every date in them is the date of the last commit (or $SOURCE_DATE_EPOCH), so
the same commit gives the same packages and the same zip.
"""

from __future__ import annotations

import gzip
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from linuxricer import APP_ID, HOMEPAGE, VERSION  # noqa: E402

DIST = ROOT / "dist"
DESC = "Theme (rice) your whole Linux desktop from one app"
LONG = ("LinuxRicer turns one palette, one set of fonts and one wallpaper into consistent configuration "
        "for your desktop, terminals, shells, editors, bars, launchers and browsers. Local-first: no "
        "telemetry, and it only goes online for what you pick: the free fonts of a rice, at pinned versions, or the "
        "optional tmux plugin manager. Every change is previewed, backed up and "
        "can be undone, and your original setup is snapshotted before anything changes.")


def _when() -> int:
    if os.environ.get("SOURCE_DATE_EPOCH", "").isdigit():
        return int(os.environ["SOURCE_DATE_EPOCH"])
    return int(subprocess.run(["git", "log", "-1", "--format=%ct"], cwd=ROOT, capture_output=True, text=True, check=True).stdout)


WHEN = _when()
os.environ["SOURCE_DATE_EPOCH"] = str(WHEN)  # for dpkg-deb


def same_dates(root: Path) -> None:
    for p in (root, *root.rglob("*")):
        os.utime(p, (WHEN, WHEN), follow_symlinks=False)


def run(argv, **kw):
    print("+", " ".join(str(a) for a in argv))
    return subprocess.run([str(a) for a in argv], check=True, **kw)


def tracked_files() -> list[str]:
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    return [f for f in out.decode().split("\0") if f]


def stage(dest: Path) -> None:
    """Install into dest with the project's own installer (system layout, /usr)."""
    env = dict(os.environ, PREFIX="/usr", DESTDIR=str(dest))
    run([ROOT / "install.sh", "--system"], env=env, cwd=ROOT)
    for cache in list(dest.rglob("__pycache__")):  # never ship bytecode from the working tree
        shutil.rmtree(cache)
    lic = dest / "usr/share/licenses/linuxricer"
    lic.mkdir(parents=True, exist_ok=True)
    for name in ("LICENSE", "NOTICE", "TRADEMARKS.md", "THIRD_PARTY_LICENSES.md"):
        shutil.copy(ROOT / name, lic / name)
    for p in dest.rglob("*"):
        if p.is_symlink():
            continue
        if p.is_dir():
            p.chmod(0o755)
        elif p.is_file():
            p.chmod(0o755 if p.parent.name == "bin" else 0o644)


def build_deb(tmp: Path) -> Path:
    root = tmp / "deb"
    stage(root)
    doc = root / "usr/share/doc/linuxricer"
    doc.mkdir(parents=True, exist_ok=True)
    mit = (ROOT / "tools/upstream-licenses/MIT-catppuccin-obsidian.txt").read_text().split("\n\n", 2)[2]
    mit = "\n ".join(l if l.strip() else "." for l in mit.strip().splitlines())
    (doc / "copyright").write_text(
        "Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/\n"
        f"Upstream-Name: LinuxRicer\nUpstream-Contact: {HOMEPAGE}/issues\nSource: {HOMEPAGE}\n\n"
        "Files: *\nCopyright: 2026 HexRelic\nLicense: GPL-3.0+\n\n"
        "Files: usr/share/linuxricer/linuxricer/data/templates/gtk-theme/*\n"
        "Copyright: 2026 CyberNetrunner-XFCE theme contributors\nLicense: MIT\n\n"
        "Files: usr/share/linuxricer/linuxricer/data/templates/wildstyle-theme/*\n"
        "Copyright: 2026 Wildstyle Graffiti theme contributors\nLicense: MIT\n\n"
        "Files: usr/share/linuxricer/linuxricer/data/ports/*\n"
        "Copyright: the Catppuccin, Nord, Dracula, Gruvbox, Tokyo Night, Rose Pine and btop authors\n"
        "License: MIT and Apache-2.0\nComment: per-app upstream, commit and licence are in\n"
        " ports/<family>/SOURCES.md, licence texts in ports/<family>/licenses/\n\n"
        "Files: usr/share/linuxricer/linuxricer/data/bundled/icons/*\n"
        " usr/share/linuxricer/linuxricer/data/bundled/themes/*\n"
        "Copyright: Sajjad Abdollahzadeh (BeautyDream, BeautySolar), Eliver Lara (candy-icons),\n"
        " Dracula Theme (Dracula), Catppuccin (catppuccin-macchiato-blue-standard)\n"
        "License: GPL-3\nComment: shipped unchanged as .tar.xz archives, each with its licence file;\n"
        " the app unpacks them into the user's ~/.local/share/icons and ~/.local/share/themes\n\n"
        "Files: usr/share/fonts/linuxricer/*\n"
        "Copyright: 2020 The JetBrains Mono Project Authors (patched with Nerd Fonts glyphs)\n"
        "License: OFL-1.1\nComment: full text in usr/share/fonts/linuxricer/OFL.txt\n\n"
        "Files: usr/share/linuxricer/linuxricer/data/obsidian-themes/AnuPpuccin/*\n"
        " usr/share/linuxricer/linuxricer/data/obsidian-themes/Primary/*\n"
        "Copyright: Anubis (AnuPpuccin), Cecilia May (Primary)\nLicense: GPL-3\n\n"
        "Files: usr/share/linuxricer/linuxricer/data/obsidian-themes/Catppuccin/*\n"
        " usr/share/linuxricer/linuxricer/data/obsidian-themes/Obsidian-Nord/*\n"
        " usr/share/linuxricer/linuxricer/data/obsidian-themes/Wildstyle/*\n"
        "Copyright: 2021 Catppuccin; 2020 Eric Davis; 2026 HexRelic (Wildstyle)\nLicense: MIT\n"
        "Comment: licence text next to each theme.css\n\n"
        "License: GPL-3.0+\n This program is free software: you can redistribute it and/or modify it under\n"
        " the terms of the GNU General Public License as published by the Free Software Foundation,\n"
        " either version 3 of the License, or (at your option) any later version.\n"
        " .\n On Debian systems the full text is in /usr/share/common-licenses/GPL-3.\n\n"
        "License: GPL-3\n On Debian systems the full text is in /usr/share/common-licenses/GPL-3.\n\n"
        "License: Apache-2.0\n On Debian systems the full text is in /usr/share/common-licenses/Apache-2.0.\n\n"
        "License: MIT\n " + mit + "\n\n"
        "License: OFL-1.1\n See usr/share/fonts/linuxricer/OFL.txt.\n")
    for name in ("NOTICE", "TRADEMARKS.md", "THIRD_PARTY_LICENSES.md"):
        shutil.copy(ROOT / name, doc / name)
    (doc / "changelog.Debian.gz").write_bytes(gzip.compress(
        (f"linuxricer ({VERSION}) unstable; urgency=medium\n\n  * Release {VERSION}.\n\n"
                 f" -- HexRelic <>  {time.strftime('%a, %d %b %Y %H:%M:%S +0000', time.gmtime(WHEN))}\n").encode(), mtime=WHEN))
    for p in doc.iterdir():
        p.chmod(0o644)
    size_kb = sum(p.lstat().st_size for p in root.rglob("*") if p.is_file() and not p.is_symlink()) // 1024
    (root / "DEBIAN").mkdir()
    (root / "DEBIAN/control").write_text(
        f"Package: linuxricer\nVersion: {VERSION}\nSection: x11\nPriority: optional\nArchitecture: all\n"
        "Maintainer: HexRelic\n"
        f"Homepage: {HOMEPAGE}\n"
        "Depends: python3 (>= 3.11), python3-gi, python3-gi-cairo, python3-cairo, gir1.2-gtk-4.0 (>= 4.14), "
        "gir1.2-adw-1 (>= 1.5), libglib2.0-bin, librsvg2-common\n"
        "Recommends: ca-certificates, dconf-cli, fontconfig, fonts-urw-base35, gjs, gir1.2-gtk-3.0, gir1.2-gtklayershell-0.1, gir1.2-wnck-3.0, gtk-update-icon-cache\nSuggests: flatpak, xfconf, git, entr\n"
        f"Installed-Size: {size_kb}\n"
        f"Description: {DESC}\n " + LONG + "\n")
    same_dates(root)
    out = DIST / f"linuxricer_{VERSION}_all.deb"
    run(["fakeroot", "dpkg-deb", "--root-owner-group", "-Zxz", "--build", root, out])
    return out


def _mtree_name(rel: str) -> str:
    """mtree escapes: anything outside printable ASCII, plus space, '#' and backslash, as \\ooo."""
    out = []
    for b in ("./" + rel).encode():
        out.append(chr(b) if 33 <= b <= 126 and b not in (35, 92) else f"\\{b:03o}")
    return "".join(out)


def _mtree(root: Path, entries: list[str]) -> bytes:
    lines = ["#mtree", "/set type=file uid=0 gid=0 mode=644"]
    for rel in entries:
        p = root / rel
        st = p.lstat()
        name = _mtree_name(rel)
        if p.is_symlink():
            lines.append(f"{name} time={int(st.st_mtime)}.0 mode=777 type=link link={_mtree_name(os.readlink(p))[2:]}")
        elif p.is_dir():
            lines.append(f"{name} time={int(st.st_mtime)}.0 mode={st.st_mode & 0o777:o} type=dir")
        else:
            data = p.read_bytes()
            mode = f" mode={st.st_mode & 0o777:o}" if (st.st_mode & 0o777) != 0o644 else ""
            lines.append(f"{name} time={int(st.st_mtime)}.0{mode} size={len(data)} "
                         f"md5digest={hashlib.md5(data).hexdigest()} sha256digest={hashlib.sha256(data).hexdigest()}")
    return gzip.compress(("\n".join(lines) + "\n").encode(), mtime=0)


def build_arch(tmp: Path) -> Path:
    root = tmp / "arch"
    stage(root)
    size = sum(p.lstat().st_size for p in root.rglob("*") if p.is_file() and not p.is_symlink())
    pkginfo = "\n".join([
        "# Generated by LinuxRicer tools/build_packages.py", "pkgname = linuxricer", "pkgbase = linuxricer",
        f"pkgver = {VERSION}-1", f"pkgdesc = {DESC}",
        f"builddate = {WHEN}", "packager = HexRelic", f"url = {HOMEPAGE}", f"size = {size}", "arch = any",
        "license = GPL-3.0-or-later", "license = GPL-3.0", "license = MIT", "license = Apache-2.0",
        "license = OFL-1.1", "depend = python", "depend = python-gobject", "depend = python-cairo", "depend = gtk4>=4.14",
        "depend = libadwaita", "depend = librsvg", "optdepend = flatpak: theme access for Flatpak apps",
        "optdepend = gsfonts: the font of the headings", "optdepend = dconf: GNOME Terminal / Ptyxis profiles", "optdepend = xfconf: Xfce settings",
        "optdepend = gjs: snow and fireworks outside of GNOME", "optdepend = gtk-layer-shell: snow and fireworks on Wayland",
        "optdepend = libwnck3: snow that lies on windows, on X11", "optdepend = git: install the tmux plugin manager", "optdepend = entr: tmux-autoreload"]) + "\n"
    (root / ".PKGINFO").write_text(pkginfo)
    same_dates(root)
    entries = [".PKGINFO"] + sorted(str(p.relative_to(root)) for p in root.rglob("*")
                                    if not p.name.startswith(".") or p.parent != root)
    (root / ".MTREE").write_bytes(_mtree(root, entries))
    same_dates(root)
    out = DIST / f"linuxricer-{VERSION}-1-any.pkg.tar.zst"
    top = [".PKGINFO", ".MTREE"] + sorted(p.name for p in root.iterdir() if not p.name.startswith("."))
    run(["tar", "--owner=0", "--group=0", "--numeric-owner", "--format=gnu", "--sort=name", "-C", root,
         "--use-compress-program", "zstd -19 -T0", "-cf", out, *top])
    return out


def build_zip() -> Path:
    import zipfile
    out = DIST / f"linuxricer-{VERSION}-source.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for rel in sorted(tracked_files()):
            p = ROOT / rel
            zi = zipfile.ZipInfo(f"linuxricer-{VERSION}/{rel}", time.gmtime(WHEN)[:6])
            zi.external_attr = (0o100755 if os.access(p, os.X_OK) else 0o100644) << 16
            zi.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(zi, p.read_bytes())
    print("+ zip", out)
    return out


def build_bundle() -> Path:
    out = DIST / f"linuxricer-{VERSION}.bundle"
    run(["git", "bundle", "create", out, "--all"], cwd=ROOT)
    run(["git", "bundle", "verify", out], cwd=ROOT)
    return out


def main() -> int:
    if subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True).stdout.strip():
        print("warning: working tree has uncommitted changes; zip and bundle contain committed files only")
    os.umask(0o022)  # folders and files made here must not depend on the builder's shell
    DIST.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="lr-build-") as t:
        tmp = Path(t)
        outs = [build_deb(tmp), build_arch(tmp), build_zip(), build_bundle()]
    print("\nBuilt:")
    for o in outs:
        print(f"  {o.relative_to(ROOT)}  {o.stat().st_size // 1024} KiB  sha256={hashlib.sha256(o.read_bytes()).hexdigest()[:16]}…")
    _ = APP_ID
    return 0


if __name__ == "__main__":
    sys.exit(main())
