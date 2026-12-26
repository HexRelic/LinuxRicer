"""Rice packs: one shareable file holding a rice, its wallpaper and the fonts it uses.

A pack is a zip with exactly these members (anything else is ignored):

  rice.json        the rice (portable: no local paths)
  wallpaper.<ext>  optional; png/jpg/jpeg/webp, at most 30 MB, must decode as an image
  fonts.txt        the font families the rice uses (names only; no font files are shipped)
  README.txt       a human note

Importing never executes anything and never writes outside LinuxRicer's own
wallpaper folder; the rice goes through the same validation as any import.
"""

from __future__ import annotations

import hashlib
import io
import json
import zipfile
from pathlib import Path
from typing import Any

from . import fsutil, paths
from .state import MAX_IMPORT_BYTES, Rice

IMAGE_EXT = (".png", ".jpg", ".jpeg", ".webp")
MAX_WALLPAPER = 30 * 1024 * 1024


def export_pack(rice: Rice, dest: Path) -> list[str]:
    """Write a .lrpack; returns notes for the user."""
    notes = []
    data = rice.to_dict(portable=True)
    fonts = sorted({rice.fonts[k] for k in ("ui", "doc", "mono", "title") if rice.fonts.get(k)})
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("rice.json", json.dumps(data, indent=2))
        z.writestr("fonts.txt", "\n".join(fonts) + "\n")
        wp = Path(rice.wallpaper) if rice.wallpaper else None
        if wp and wp.is_file() and wp.suffix.lower() in IMAGE_EXT and wp.stat().st_size <= MAX_WALLPAPER:
            z.writestr(f"wallpaper{wp.suffix.lower()}", wp.read_bytes())
        elif rice.wallpaper:
            notes.append("The wallpaper was left out (not a PNG/JPEG/WebP under 30 MB).")
        z.writestr("README.txt", f"LinuxRicer rice pack: {rice.name}\nOpen it in LinuxRicer → Rices → Import.\n"
                                 f"Fonts used: {', '.join(fonts)}\n")
    fsutil.atomic_write(dest, buf.getvalue())
    return notes


def import_pack(path: Path) -> tuple[dict[str, Any], list[str]]:
    """Validate a pack and unpack its wallpaper. Returns (rice data, fonts it needs)."""
    if path.stat().st_size > MAX_WALLPAPER + MAX_IMPORT_BYTES + 64 * 1024:
        raise ValueError("This pack is too large.")
    with zipfile.ZipFile(path) as z:
        names = {i.filename: i for i in z.infolist() if not i.is_dir()}
        if "rice.json" not in names:
            raise ValueError("This is not a LinuxRicer rice pack (no rice.json).")
        if names["rice.json"].file_size > MAX_IMPORT_BYTES:
            raise ValueError("rice.json is too large.")
        data = json.loads(z.read("rice.json").decode("utf-8"))
        probe = Rice()
        probe.load_dict(data, trusted=False)  # raises on bad data
        clean = probe.to_dict(portable=True)
        fonts: list[str] = []
        if "fonts.txt" in names and names["fonts.txt"].file_size < 8192:
            fonts = [ln.strip()[:80] for ln in z.read("fonts.txt").decode("utf-8", "replace").splitlines() if ln.strip()][:8]
        wp = next((n for n in names if n.startswith("wallpaper") and Path(n).suffix.lower() in IMAGE_EXT
                   and "/" not in n), None)
        if wp and names[wp].file_size <= MAX_WALLPAPER:
            raw = z.read(wp)
            if _is_image(raw):
                paths.ensure_app_dirs()
                out = paths.WALLPAPER_DIR / f"pack-{hashlib.sha1(raw).hexdigest()[:12]}{Path(wp).suffix.lower()}"
                fsutil.atomic_write(out, raw)
                clean["wallpaper"] = str(out)
    return clean, fonts


def _is_image(raw: bytes) -> bool:
    try:
        import gi
        gi.require_version("GdkPixbuf", "2.0")
        from gi.repository import GdkPixbuf
        loader = GdkPixbuf.PixbufLoader()
        loader.write(raw)
        loader.close()
        return loader.get_pixbuf() is not None
    except Exception:  # noqa: BLE001 - anything that doesn't decode is rejected
        return False
