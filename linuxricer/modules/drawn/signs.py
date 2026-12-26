"""What stands on folders and files, in every look: the names of the places, and their signs."""

from __future__ import annotations

PLACES = ("folder", "documents", "download", "music", "pictures", "videos", "projects", "public", "templates", "desktop", "home", "remote")
FILES = ("text", "image", "audio", "video", "archive", "program")
# Signs, in the middle of a folder (around 48, 55); lines, except the solid ones
SIGN = {
    "folder": "", "documents": "M36 46h24M36 54h24M36 62h15", "download": "M48 40v22M38 53l10 10 10-10", "music": "M42 64V44l17-4v19",
    "pictures": "M32 65l11-15 8 9 5-6 9 12Z", "projects": "M52 38 39 55h9l-4 13 14-18h-9Z", "videos": "M41 42v23l19-11.5Z",
    "public": "M37 55 59 45M37 55l22 10", "templates": "M35 68l2.500-9L56 40.500l6.500 6.500L44 65.500Z", "desktop": "M33 42h30v19H33ZM41 68h14", "home": "M31 55 48 40l17 15M36 52v16h24V52",
    "remote": "M34 54a14 14 0 1 0 28 0a14 14 0 1 0-28 0M34.500 54h27M48 40.500c-8 8-8 19 0 27M48 40.500c8 8 8 19 0 27", "archive": "M48 24v30M44 28h8M44 36h8M44 44h8",
    "program": "M34 40l11 9-11 9M50 60h14",
}
SOLID = {"pictures", "projects", "videos"}
ON_PAPER = {"audio": SIGN["music"], "video": SIGN["videos"], "archive": SIGN["archive"], "program": SIGN["program"]}


def notes(col: str) -> str:
    return "".join(f'<ellipse cx="{x}" cy="{y}" rx="5.5" ry="4.2" fill="{col}" transform="rotate(-18 {x} {y})"/>' for x, y in ((38.5, 64.5), (55.5, 59.5)))
