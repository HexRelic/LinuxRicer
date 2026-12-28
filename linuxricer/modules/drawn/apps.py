"""App icons in the drawn looks.

Nobody can draw every app there is, so each app's own logo is printed again the
way the rice draws: as a panel of a comic, a figure with boots, a tile of evening
sky, a puppet in front of a lamp, or gold on a night of fireworks. The logo stays
what you know it by, and every app on the computer gets one, also those nobody
has heard of. No icon theme can change an app whose launcher names a picture file
instead of an icon. Where that launcher is your own (AppImages, most installers that
need no password), it gets a name for the same picture; one of the system keeps it.
"""

from __future__ import annotations

import configparser
import io
import os
import re
import struct
import zlib
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
from typing import Iterable, NamedTuple

import cairo

from ...core import color as C
from ...core import paths
from ...core.log import log
from ...core.palette import Palette
from ...core.scenes.ink import Tint
from . import icons
from .looks import LOOKS
from .stamp import S, alphas, put, spread, surface

CACHE = paths.APP_CACHE / "logos"
FILES_APPS = {"org.gnome.Nautilus", "system-file-manager", "org.kde.dolphin", "org.xfce.thunar", "thunar", "Thunar", "nemo", "caja", "pcmanfm", "folder-manager"}


# ------------------------------------------------------------ what is installed
def _data_dirs() -> list[Path]:
    dirs = os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share"
    extra = [paths.DATA / "flatpak/exports/share", Path("/var/lib/flatpak/exports/share"), Path("/var/lib/snapd/desktop")]
    return list(dict.fromkeys([paths.DATA, *(Path(d) for d in dirs.split(":") if d.startswith("/")), *extra]))


def installed() -> list[str]:
    """The icon names of the apps in the menu."""
    out, seen = set(), set()
    for base in _data_dirs():
        for f in sorted((base / "applications").glob("**/*.desktop")):
            if f.name in seen:
                continue  # the first folder wins, as in the menu
            seen.add(f.name)
            try:
                text = f.read_text(encoding="utf-8", errors="replace")[:20_000]
            except OSError:
                continue
            entry = text.split("[Desktop Entry]", 1)[-1].split("\n[", 1)[0]
            if re.search(r"^(NoDisplay|Hidden)\s*=\s*true", entry, re.M | re.I):
                continue
            m = re.search(r"^Icon\s*=\s*(.+?)\s*$", entry, re.M)
            if m and re.fullmatch(r"[\w.+@-]{1,120}", m.group(1)):
                out.add(re.sub(r"\.(png|svg|xpm)$", "", m.group(1)))
    return sorted(out)


class Launcher(NamedTuple):
    """A launcher in your own folder that names a picture file, and the name that picture gets."""
    file: Path
    picture: Path
    name: str


OUR_NAME = "linuxricer-app-"


def _icon_line(text: str) -> re.Match[str] | None:
    """The Icon= line of the app itself, not one of its menu entries."""
    head = re.search(r"^\[Desktop Entry\][^\n]*\n(?:(?!\[)[^\n]*(?:\n|\Z))*", text, re.M)
    return re.compile(r"^(Icon[ \t]*=[ \t]*)([^\r\n]*?)[ \t\r]*$", re.M).search(text, head.start(), head.end()) if head else None


def with_pictures() -> list[Launcher]:
    """Your own launchers whose icon is a picture file somewhere on the disk."""
    base, out = paths.DATA / "applications", []
    for f in sorted(base.glob("**/*.desktop")):
        try:
            text = f.read_text(encoding="utf-8")
            line = _icon_line(text)
            if len(text) > 20_000 or line is None or re.search(r"^(NoDisplay|Hidden)\s*=\s*true", text, re.M | re.I):
                continue
            picture = Path(line[2].replace("\\s", " ").replace("\\\\", "\\"))
            if picture.is_absolute() and picture.is_file() and picture.stat().st_size <= 4_000_000:
                out.append(Launcher(f, picture, OUR_NAME + re.sub(r"[^\w.+@-]+", "-", f.relative_to(base).with_suffix("").as_posix())[:80]))
        except (OSError, UnicodeDecodeError):
            continue
    return out


def renamed(name: str):
    """The edit that gives a launcher the name of an icon. Nothing else in it changes."""
    def edit(old: str | None) -> str | None:
        line = _icon_line(old or "")
        return old[:line.start(2)] + name + old[line.end(2):] if old and line else None
    return edit


def original(a: Launcher) -> tuple[str, bytes] | None:
    """(place in the hicolor theme, picture): what the launcher showed until now, for every rice that draws no icons."""
    kind = a.picture.suffix.lower()
    if kind in (".svg", ".png"):
        return f"scalable/apps/{a.name}.svg" if kind == ".svg" else f"256x256/apps/{a.name}.png", a.picture.read_bytes()
    s = _load(a.picture, 256)
    return (f"256x256/apps/{a.name}.png", _bytes(s)) if s is not None else None


class Sources:
    """Where the logo of an app is: as its makers draw it (hicolor), or else in your icon theme."""

    def __init__(self, themes: Iterable[str]) -> None:
        self.found: dict[str, tuple[int, Path]] = {}
        bases = [b / "icons" for b in _data_dirs()] + [paths.HOME / ".icons"]
        for rank, theme in enumerate(dict.fromkeys(["hicolor", *(t for t in themes if t), "Yaru", "Adwaita", "Papirus", "breeze"])):
            for base in bases:
                self._read(base / theme, rank)
        for base in (Path("/usr/share/pixmaps"),):
            self._take(base.glob("*.*") if base.is_dir() else (), 90, 48)

    def _read(self, root: Path, rank: int) -> None:
        if not (root / "index.theme").is_file() and root.name != "hicolor":
            return
        cp = configparser.ConfigParser(strict=False, interpolation=None)
        try:
            cp.read(root / "index.theme", encoding="utf-8")
        except (configparser.Error, UnicodeDecodeError, OSError):
            pass
        dirs = {d for d in cp.sections() if "symbolic" not in d and cp.get(d, "Context", fallback="") in ("Applications", "Categories", "Legacy", "")}
        dirs |= {f"{s}/apps" for s in ("scalable", "512x512", "256x256", "192x192", "128x128", "96x96", "64x64", "48x48")} if root.name == "hicolor" else set()
        for d in dirs:
            m = re.search(r"(\d+)", d)
            size = 1000 if "scalable" in d else int(cp.get(d, "Size", fallback=m.group(1) if m else "48") or 48) if d in cp or m else 48
            if (root / d).is_dir():
                self._take((root / d).iterdir(), rank, size)

    def _take(self, files: Iterable[Path], rank: int, size: int) -> None:
        for f in files:
            if f.suffix not in (".svg", ".png"):
                continue
            score = rank * 10_000 - (2000 if f.suffix == ".svg" else min(size, 512)) + (5000 if f.suffix == ".png" and size < 64 else 0)
            old = self.found.get(f.stem)
            if old is None or score < old[0]:
                self.found[f.stem] = (score, f)

    def get(self, name: str) -> Path | None:
        got = self.found.get(name)
        return got[1] if got else None


# ------------------------------------------------------------------- pictures
def _png(data: bytes) -> cairo.ImageSurface:
    return cairo.ImageSurface.create_from_png(io.BytesIO(data))


def _bytes(s: cairo.ImageSurface) -> bytes:
    buf = io.BytesIO()
    s.write_to_png(buf)
    return buf.getvalue()


def _load(path: Path, size: int) -> cairo.ImageSurface | None:
    """A picture file as a square, without the empty edge many have. Decoding is most of the work, so the result is kept."""
    try:
        kept = CACHE / f"{zlib.crc32(f'{path} {path.stat().st_mtime} {size}'.encode()):08x}.png"
        if kept.is_file():
            return cairo.ImageSurface.create_from_png(str(kept))
    except (OSError, cairo.Error):
        return None
    s = _decode(path, size)
    if s is not None:
        try:
            CACHE.mkdir(parents=True, exist_ok=True)
            part = kept.with_suffix(f".{os.getpid()}")
            s.write_to_png(str(part))
            part.replace(kept)
        except (OSError, cairo.Error):
            pass  # then it is decoded again next time
    return s


def _decode(path: Path, size: int) -> cairo.ImageSurface | None:
    try:
        import gi
        gi.require_version("GdkPixbuf", "2.0")
        from gi.repository import GdkPixbuf, GLib
    except (ImportError, ValueError):
        return None
    try:
        if path.stat().st_size > 4_000_000:
            return None
        pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(path), size, size, True)
        ok, data = pb.save_to_bufferv("png", [], [])
    except (GLib.Error, OSError):
        return None
    return _square(_png(bytes(data)), size) if ok else None


def _from_svg(svg: str, size: int) -> cairo.ImageSurface | None:
    import gi
    gi.require_version("GdkPixbuf", "2.0")
    from gi.repository import GdkPixbuf, Gio, GLib
    try:
        stream = Gio.MemoryInputStream.new_from_bytes(GLib.Bytes.new(svg.encode()))
        pb = GdkPixbuf.Pixbuf.new_from_stream_at_scale(stream, size, size, True, None)
        ok, data = pb.save_to_bufferv("png", [], [])
    except GLib.Error:
        return None
    return _square(_png(bytes(data)), size) if ok else None


def _square(s: cairo.ImageSurface, size: int) -> cairo.ImageSurface:
    a, w, h = alphas(s)
    rows = [y for y in range(h) if max(a[y * w:(y + 1) * w]) > 24]
    cols = [x for x in range(w) if max(a[x::w]) > 24]
    if not rows or not cols:
        return surface(size, size)[0]
    x0, x1, y0, y1 = cols[0], cols[-1] + 1, rows[0], rows[-1] + 1
    k = size / max(x1 - x0, y1 - y0)
    out, cr = surface(size, size)
    cr.translate((size - (x1 - x0) * k) / 2, (size - (y1 - y0) * k) / 2)
    cr.scale(k, k)
    cr.set_source_surface(s, -x0, -y0)
    cr.get_source().set_filter(cairo.FILTER_BEST)
    cr.rectangle(0, 0, x1 - x0, y1 - y0)
    cr.fill()
    return out


# -------------------------------------------------------------------- the icons
def draw(look: str, name: str, source: cairo.ImageSurface, tint: Tint | None, dark: bool = False) -> bytes:
    """One app icon, as PNG. Where ink would be lost on something ``dark``, it is a sticker with a light edge."""
    out, cr = surface()

    def t(col: str) -> str:
        return C.norm(tint.of(col)) if tint is not None and col not in LOOKS[look].keep else col
    LOOKS[look].app(cr, source, t, zlib.crc32(name.encode()))
    if dark and LOOKS[look].sticker:
        art, (out, cr) = out, surface()
        cr.translate(S * 0.02, S * 0.02)
        cr.scale(0.96, 0.96)
        spread(cr, art, 0, 0, 3.6, "#f7f2e6", 20)
        put(cr, art, 0, 0)
    return _bytes(out)


@lru_cache(maxsize=600)
def _one(look: str, name: str, path: str, _changed: float, colours: tuple) -> bytes | None:
    s = _load(Path(path), 160)
    if s is None:
        return None
    p = Palette.from_dict(dict(colours[0]) | {"ansi": list(colours[1])})
    return draw(look, name, s, icons.tint(look, p), p.dark)


def _key(p: Palette) -> tuple:
    d = p.to_dict()
    return (tuple(sorted((k, v) for k, v in d.items() if isinstance(v, str))), tuple(d["ansi"]))


def files(look: str, p: Palette, base_theme: str = "", names: Iterable[str] | None = None, pictures: Iterable[Launcher] = ()) -> dict[str, bytes]:
    """{"apps/firefox.png": …} for the apps on this computer, and for these ``pictures``. An app without a logo is left out."""
    sources, key, out = Sources([base_theme]), _key(p), {}
    known = {a.name: a.picture for a in pictures}

    def one(name: str) -> bytes | None:
        path = known.get(name) or sources.get(name)
        try:
            return _one(look, name, str(path), path.stat().st_mtime, key) if path is not None else None
        except Exception:  # noqa: BLE001 - one odd picture must not cost you the others
            log.exception("drawing the icon of %s failed", name)
            return None
    wanted = list(dict.fromkeys([*(names if names is not None else installed()), *known]))
    own = [n for n in wanted if n in FILES_APPS or n.startswith("folder")]
    if own:
        folder = icons.svg(look, "folder", icons.tint(look, p)).encode()
        out.update({f"apps/{n}.svg": folder for n in own})
    others = [n for n in wanted if n not in own]
    with ThreadPoolExecutor(min(4, os.cpu_count() or 1)) as pool:  # Cairo lets others work while it paints
        out.update({f"apps/{n}.png": data for n, data in zip(others, pool.map(one, others)) if data})
    return out


# ----------------------------------------------------- the window of kitty
# On X11 kitty hangs its own logo on its window, whatever the icon theme says, and it is what panels and Alt+Tab show.
# A picture in its folder takes the place of the logo; X11 needs a second one that is no larger than 128 pixels.
KITTY = ("kitty.app.png", "kitty.app-128.png")
_NOTE = b"Software\0LinuxRicer"


def _signed(png: bytes) -> bytes:
    """With a note in the file that says who made it."""
    chunk = b"tEXt" + _NOTE
    return png[:33] + struct.pack(">I", len(_NOTE)) + chunk + struct.pack(">I", zlib.crc32(chunk)) + png[33:]


def kitty_window(home: Path, drawn: bytes | None, base_theme: str = "") -> dict[str, bytes]:
    """{file in kitty's folder: picture}. ``drawn``: None gives kitty its own logo back, if there is one of ours.
    A picture you put there yourself stays."""
    have = []
    for name in KITTY:
        try:
            have.append((home / name).read_bytes()[:200])
        except OSError:
            continue
    if any(_NOTE not in h for h in have) or drawn is None and not have:
        return {}
    logo = Sources([base_theme]).get("kitty") if drawn is None else None
    big = _png(drawn) if drawn is not None else _load(logo, 192) if logo else None
    if big is None:
        return {}
    small, cr = surface(128, 128)
    cr.scale(128 / big.get_width(), 128 / big.get_height())
    cr.set_source_surface(big, 0, 0)
    cr.get_source().set_filter(cairo.FILTER_BEST)
    cr.paint()
    return dict(zip(KITTY, (_signed(_bytes(big)), _signed(_bytes(small)))))
