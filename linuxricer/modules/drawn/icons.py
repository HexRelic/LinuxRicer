"""Folders, places and files in the drawn looks, as SVG.

Each look has its own idea of a folder: a book of comics, a character with a
face, the sky at some hour, a glass slide for a lamp, a firework that draws a
shape. They are drawn in looks/, in the colours of the rice the set was made
for; ``Tint`` moves them to any other palette, as it does for the wallpapers.
"""

from __future__ import annotations

import re
from pathlib import Path

from ...core.color import contrast
from ...core.palette import Palette
from ...core.scenes.ink import Tint
from ...core.schemes import find
from . import emblems, symbols
from .css import side_ink
from .looks import LOOKS
from .signs import FILES, PLACES

ADWAITA_SIGNS = Path("/usr/share/icons/Adwaita/symbolic/status")
HOME = {k: v.home for k, v in LOOKS.items()}
LATE = {k: v.late for k, v in LOOKS.items()}
# what a drawing is called in icon themes
NAMES = {
    "folder": ("folder", "folder-open", "inode-directory", "folder-drag-accept", "folder-visiting", "folder-new"),
    "documents": ("folder-documents", "user-bookmarks"), "download": ("folder-download", "folder-downloads"), "music": ("folder-music", "folder-sound"),
    "pictures": ("folder-pictures", "folder-images", "folder-image"), "videos": ("folder-videos", "folder-video"),
    "projects": ("folder-projects", "folder-development", "folder-code", "folder-git"), "public": ("folder-publicshare", "folder-public"),
    "templates": ("folder-templates",), "desktop": ("user-desktop", "folder-desktop"), "home": ("user-home", "folder-home", "go-home"),
    "remote": ("folder-remote", "network-workgroup", "network-server"), "trash": ("user-trash",), "trash-full": ("user-trash-full",),
    "text": ("text-x-generic", "text-plain", "x-office-document", "application-pdf"), "image": ("image-x-generic",), "audio": ("audio-x-generic",),
    "video": ("video-x-generic",), "archive": ("package-x-generic", "application-x-archive"), "program": ("application-x-executable", "text-x-script"),
}
# Icon themes also have icons for single formats, and those win from the general ones above, whichever theme they are in
_FORMATS = {
    "archive": "zip x-zip x-zip-compressed x-tar x-compressed-tar x-bzip-compressed-tar x-bzip2-compressed-tar x-xz-compressed-tar x-zstd-compressed-tar gzip x-gzip x-bzip "
               "x-bzip2 x-xz zstd x-7z-compressed vnd.rar x-rar x-rar-compressed x-deb vnd.debian.binary-package x-rpm x-java-archive java-archive vnd.flatpak "
               "vnd.flatpak.ref vnd.snap x-cd-image x-iso9660-image vnd.efi.iso",
    "program": "x-shellscript x-python javascript typescript x-ruby x-perl x-php json xml x-yaml yaml toml x-desktop x-appimage vnd.appimage x-ms-dos-executable x-msdownload "
               "vnd.microsoft.portable-executable x-sharedlib x-pie-executable sql text/x-sh text/x-python text/x-python3 text/javascript text/x-csrc text/x-chdr text/x-c++src "
               "text/x-java text/rust text/x-rust text/x-go text/x-lua text/html text/css text/xml",
    "text": "rtf msword vnd.oasis.opendocument.text vnd.oasis.opendocument.spreadsheet vnd.oasis.opendocument.presentation vnd.openxmlformats-officedocument.wordprocessingml.document "
            "vnd.openxmlformats-officedocument.spreadsheetml.sheet vnd.openxmlformats-officedocument.presentationml.presentation vnd.ms-excel vnd.ms-powerpoint epub+zip x-zerosize "
            "text/markdown text/x-markdown text/csv text/x-log text/x-readme text/x-tex text/x-makefile",
    "audio": "audio/mpeg audio/x-mp3 audio/flac audio/x-flac audio/ogg audio/x-vorbis+ogg audio/x-opus+ogg audio/opus audio/wav audio/x-wav audio/vnd.wave audio/mp4 audio/aac "
             "audio/x-m4a audio/midi audio/x-mpegurl audio/webm audio/x-ms-wma",
    "video": "video/mp4 video/x-matroska video/webm video/mpeg video/x-msvideo video/vnd.avi video/quicktime video/ogg video/x-theora+ogg video/x-flv video/3gpp video/x-ms-wmv",
    "image": "image/png image/jpeg image/gif image/svg+xml image/webp image/avif image/bmp image/tiff image/x-icon image/vnd.microsoft.icon image/heif image/jxl image/x-xcf "
             "image/vnd.adobe.photoshop",
}
for _what, _types in _FORMATS.items():
    NAMES[_what] += tuple((x if "/" in x else f"application/{x}").replace("/", "-") for x in _types.split())
NAMES["text"] += ("x-office-spreadsheet", "x-office-presentation", "x-office-drawing")
_HEX = re.compile(r"#[0-9a-fA-F]{6}\b")


def tint(look: str, p: Palette) -> Tint:
    """Moves the colours of a set to this palette, starting from the rice it was made for: the light or the dark one."""
    home = find(HOME[look])
    return Tint(p, HOME[look] if home is None or home.dark == p.dark else LATE[look])


def svg(look: str, what: str, tint: Tint | None = None) -> str:
    body = LOOKS[look].folder(what)
    out = f'<svg xmlns="http://www.w3.org/2000/svg" width="96" height="96" viewBox="0 -6 96 96">{body}</svg>'
    keep = LOOKS[look].keep
    return _HEX.sub(lambda m: m.group(0) if m.group(0).lower() in keep else tint.of(m.group(0).lower()), out) if tint is not None else out


def emblem(look: str, what: str, p: Palette) -> bytes:
    """The menu button of a panel (menu), or the one that shows the desktop (show). Rices that are not drawn have a plain one."""
    body = emblems.emblem(look, what) if look in LOOKS else emblems.plain(what, p.roles())
    out = f'<svg xmlns="http://www.w3.org/2000/svg" width="96" height="96" viewBox="0 -6 96 96">{body}</svg>'
    if look in LOOKS:
        colours, keep = tint(look, p), LOOKS[look].keep
        out = _HEX.sub(lambda m: m.group(0) if m.group(0).lower() in keep else colours.of(m.group(0).lower()), out)
    return out.encode()


def files(look: str, p: Palette) -> dict[str, bytes]:
    """{"places/folder.svg": …} for a whole icon theme."""
    colours, out = tint(look, p), symbols.files(look)
    for what in (*PLACES, "trash", "trash-full", *FILES):
        data = svg(look, what, colours).encode()
        for name in NAMES[what]:
            out[f"{'mimetypes' if what in FILES else 'places'}/{name}.svg"] = data
    # The sidebar of Thunar asks for a coloured disk. If a theme only has the one without colours, it gets that as it is, in dark grey.
    # A sidebar can be black beside white paper: the words' colour there, and a line around it where the paper would swallow it
    ink = side_ink(look, p.roles(), p.dark)
    line = f'<g stroke="{p.fg}" stroke-width="1.7" stroke-linejoin="round">' if contrast(ink, p.bg) < 3 else ""
    for what, names in symbols.NAMES.items():
        drawing = symbols.svg(look, what).replace('fill="#222222"', f'fill="{ink}"')
        shapes = re.sub(r"</?svg[^>]*>", "", drawing)
        data = (drawing.replace(shapes, f"{line}{shapes}</g>{shapes}") if line else drawing).encode()
        for name in names:
            out.setdefault(f"places/{name}.svg", data)
    for name in ("start-here", "start-here-kde", "start-here-kde-symbolic"):  # Plasma's menu and MATE's. On Xfce the panel does it
        out[f"places/{name}.svg"] = emblem(look, "menu", p)
    return out


def for_qt(files: dict[str, bytes]) -> dict[str, bytes]:
    """Qt can't cut a drawing out along a line (clip-path), so patterns would run over the edges there: those become pictures.
    And a small icon in one colour gets the colour of the words only when it says so, in KDE's way."""
    done: dict[bytes, bytes | None] = {}
    out = {}
    for name, data in files.items():
        cut = name.endswith(".svg") and b"clip-path" in data
        if cut and data not in done:
            done[data] = _picture(data)
        made = done.get(data) if cut else None
        if name.endswith(("-symbolic.svg", "-symbolic-rtl.svg")) and b'fill="#222222"' in data:
            data = _follows_words(data.replace(b' fill="#222222"', b"", 1))
        out[name[:-3] + "png" if made else name] = made or data
    for f in sorted(ADWAITA_SIGNS.glob("dialog-*-symbolic.svg")):  # Kate's warnings. GNOME's own are always dark in Qt
        data, n = re.subn(rb' fill="#(?:2e343[46]|222222)"', b"", f.read_bytes())
        if n and b"<svg" in data and b"style=" not in data:
            out.setdefault(f"symbolic/{f.name}", _follows_words(data[data.index(b"<svg"):].strip()))
    return out


def _follows_words(svg: bytes) -> bytes:
    """The style first and the drawing in a group after it: Qt reads from top to bottom, on the outermost element the class would mean nothing yet."""
    head, body = svg.split(b">", 1)
    return head + b'><style id="current-color-scheme" type="text/css">.ColorScheme-Text { color: #222222; }</style><g class="ColorScheme-Text" fill="currentColor">' + body.removesuffix(b"</svg>") + b"</g></svg>"


def _picture(svg: bytes, size: int = 192) -> bytes | None:
    import gi
    gi.require_version("GdkPixbuf", "2.0")
    from gi.repository import GdkPixbuf, Gio, GLib
    try:
        picture = GdkPixbuf.Pixbuf.new_from_stream_at_scale(Gio.MemoryInputStream.new_from_bytes(GLib.Bytes.new(svg)), size, size, True, None)
        return bytes(picture.save_to_bufferv("png", [], [])[1])
    except GLib.Error:
        return None  # nothing here can read SVG


def index(name: str, inherits: str, apps: bool = False) -> str:
    dirs = (("places", "Places", 96), ("mimetypes", "MimeTypes", 96), *((("apps", "Applications", 192),) if apps else ()))
    small = "[symbolic]\nSize=16\nMinSize=8\nMaxSize=512\nType=Scalable\nContext=Actions\n"
    return "\n".join(["[Icon Theme]", f"Name={name}", "Comment=Icons drawn by LinuxRicer for your rice", f"Inherits={inherits}", "FollowsColorScheme=true",  # Plasma: Breeze's icons are written in the colour of the words
                      "Directories=" + ",".join([*(d for d, _c, _n in dirs), "symbolic"]), "",
                      *(f"[{d}]\nSize={n}\nMinSize=16\nMaxSize=1024\nType=Scalable\nContext={c}\n" for d, c, n in dirs), small])
