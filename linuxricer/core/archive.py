"""Safe installation of theme / icon / cursor / font archives.

Guarantees:
  * no absolute paths, no ``..`` traversal, hard links or device nodes are
    ever extracted; symlinks only when they are relative and stay inside the
    extracted tree (icon themes are mostly symlinks);
  * size and file-count limits defend against archive bombs;
  * extracted files are never executable (themes are data);
  * nothing is executed - bundled install scripts are ignored.
"""

from __future__ import annotations

import os
import shutil
import stat
import tarfile
import tempfile
import zipfile
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

from . import paths

MAX_TOTAL = 800 * 1024 * 1024
MAX_FONTS_TOTAL = 4 * 1024 * 1024 * 1024  # font packs (Iosevka alone is ~1 GB unpacked)
MAX_FILES = 80_000
FONT_EXT = {".ttf", ".otf", ".ttc", ".otc"}


class ArchiveError(Exception):
    pass


@dataclass
class InstallReport:
    installed: list[tuple[str, str, Path]] = field(default_factory=list)  # (kind, name, dest)
    skipped: list[str] = field(default_factory=list)


def _safe_rel(name: str) -> PurePosixPath | None:
    if "\x00" in name or name.startswith("/") or "\\" in name:
        return None
    p = PurePosixPath(name)
    parts = [x for x in p.parts if x not in ("", ".")]
    if not parts or any(x == ".." for x in parts):
        return None
    return PurePosixPath(*parts)


def _link_ok(rel: PurePosixPath, target: str) -> bool:
    """A symlink is kept only if it is relative and resolves inside the archive."""
    if not target or target.startswith("/") or "\x00" in target or "\\" in target:
        return False
    depth = len(rel.parts) - 1
    for part in PurePosixPath(target).parts:
        depth += -1 if part == ".." else 0 if part == "." else 1
        if depth < 0:
            return False
    return True


def _members(path: Path):
    """Yield (relpath, raw name, size, is_dir, opener) for regular files/dirs, and
    (relpath, raw name, 0, False, link target as str) for safe symlinks."""
    if zipfile.is_zipfile(path):
        zf = zipfile.ZipFile(path)
        for info in zf.infolist():
            rel = _safe_rel(info.filename)
            if rel is None:
                yield None, info.filename, 0, False, None
                continue
            mode = (info.external_attr >> 16) & 0o170000
            if mode and not (stat.S_ISREG(mode) or stat.S_ISDIR(mode)):
                yield None, info.filename, 0, False, None  # symlink etc.
                continue
            if info.is_dir():
                yield rel, info.filename, 0, True, None
            else:
                yield rel, info.filename, info.file_size, False, (lambda i=info: zf.open(i))
        return
    try:
        tf = tarfile.open(path, "r:*")
    except tarfile.TarError as e:
        raise ArchiveError(f"Unsupported or damaged archive: {e}") from e
    for m in tf:  # in archive order: compressed tars cannot seek backwards cheaply
        rel = _safe_rel(m.name)
        if rel is not None and m.issym() and _link_ok(rel, m.linkname):
            yield rel, m.name, 0, False, m.linkname
            continue
        if rel is None or not (m.isfile() or m.isdir()):
            yield None, m.name, 0, False, None
            continue
        if m.isdir():
            yield rel, m.name, 0, True, None
        else:
            yield rel, m.name, m.size, False, (lambda mm=m: tf.extractfile(mm))


def _extract(path: Path, dest: Path, only_ext: set[str] | None = None, max_total: int = MAX_TOTAL) -> list[str]:
    skipped: list[str] = []
    links: list[tuple[Path, str]] = []
    total = 0
    count = 0
    for rel, raw, size, is_dir, opener in _members(path):
        if rel is None:
            skipped.append(raw)
            continue
        count += 1
        total += size
        if count > MAX_FILES or total > max_total:
            raise ArchiveError("Archive is too large (possible archive bomb).")
        target = dest.joinpath(*rel.parts)
        if isinstance(opener, str):
            if only_ext is None:
                links.append((target, opener))
            continue
        if is_dir:
            if only_ext is None:
                target.mkdir(parents=True, exist_ok=True, mode=0o755)
            continue
        if only_ext is not None and target.suffix.lower() not in only_ext:
            continue
        if only_ext is not None:
            target = dest / rel.name  # flatten fonts
        target.parent.mkdir(parents=True, exist_ok=True, mode=0o755)
        src = opener()
        if src is None:
            continue
        with src, open(target, "wb") as out:
            remaining = size + 1
            while True:
                chunk = src.read(1 << 16)
                if not chunk:
                    break
                remaining -= len(chunk)
                if remaining < 0:
                    raise ArchiveError("Archive entry larger than declared.")
                out.write(chunk)
        os.chmod(target, 0o644)
    # links last, and never through a path that is itself a link
    for target, link in links:
        if target.exists() or target.is_symlink() or any(p.is_symlink() for p in target.parents if p.is_relative_to(dest)):
            skipped.append(str(target.relative_to(dest)))
            continue
        target.parent.mkdir(parents=True, exist_ok=True, mode=0o755)
        os.symlink(link, target)
    return skipped


def _classify(root: Path) -> list[tuple[str, Path]]:
    """Find theme roots inside an extracted tree."""
    found: list[tuple[str, Path]] = []
    candidates = [root] + [p for p in root.rglob("*") if p.is_dir() and len(p.relative_to(root).parts) <= 3]
    seen: set[Path] = set()
    for d in candidates:
        if any(d.is_relative_to(s) for s in seen):
            continue
        index = d / "index.theme"
        is_icons = False
        if index.is_file():
            try:
                txt = index.read_text(encoding="utf-8", errors="replace")
                is_icons = "[Icon Theme]" in txt
            except OSError:
                pass
        if (d / "cursors").is_dir():
            found.append(("cursor", d))
            seen.add(d)
        elif is_icons:
            found.append(("icons", d))
            seen.add(d)
        elif any((d / sub).is_dir() for sub in ("gtk-3.0", "gtk-4.0", "gtk-2.0", "xfwm4", "gnome-shell", "cinnamon", "metacity-1")):
            found.append(("theme", d))
            seen.add(d)
    return found


def install_theme_archive(archive: Path) -> InstallReport:
    paths.ensure_app_dirs()
    rep = InstallReport()
    with tempfile.TemporaryDirectory(prefix="lr-extract-", dir=str(paths.APP_CACHE)) as tmp:
        root = Path(tmp)
        rep.skipped = _extract(archive, root)
        roots = _classify(root)
        if not roots:
            raise ArchiveError("No GTK, icon or cursor theme was found in this archive.")
        for kind, d in roots:
            name = d.name if d != root else archive.name.split(".")[0]
            if not name or name.startswith("."):
                continue
            base = paths.DATA / ("themes" if kind == "theme" else "icons")
            dest = base / name
            base.mkdir(parents=True, exist_ok=True)
            if dest.exists():
                # keep the previous copy instead of deleting it
                old = paths.APP_DATA / "replaced-themes" / f"{name}-{os.getpid()}-{int(os.path.getmtime(dest))}"
                old.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(dest), str(old))
            shutil.move(str(d), str(dest))
            rep.installed.append((kind, name, dest))
    return rep


def install_fonts(files: list[Path]) -> tuple[list[Path], list[str]]:
    paths.ensure_app_dirs()
    dest = paths.DATA / "fonts" / "LinuxRicer"
    dest.mkdir(parents=True, exist_ok=True)
    installed: list[Path] = []
    skipped: list[str] = []
    for f in files:
        if f.suffix.lower() in FONT_EXT:
            target = dest / f.name
            shutil.copyfile(f, target)
            os.chmod(target, 0o644)
            installed.append(target)
        elif zipfile.is_zipfile(f) or tarfile.is_tarfile(f):
            with tempfile.TemporaryDirectory(prefix="lr-fonts-", dir=str(paths.APP_CACHE)) as tmp:
                skipped += _extract(f, Path(tmp), only_ext=FONT_EXT, max_total=MAX_FONTS_TOTAL)
                for p in Path(tmp).iterdir():
                    target = dest / p.name
                    shutil.move(str(p), str(target))
                    installed.append(target)
        else:
            skipped.append(f.name)
    return installed, skipped
