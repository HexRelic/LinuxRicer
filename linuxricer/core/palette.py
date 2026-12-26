"""The palette model: one source of truth that every generator reads from."""

from __future__ import annotations

import copy
import re
from dataclasses import dataclass, field

from . import color as C

# The name is written into comments of generated configs (tmux.conf, vimrc, Lua, CSS, GRUB theme).
# One line of plain characters only, so a shared rice can never add a command line to them.
_NAME_DROP = re.compile(r"[^\w .,'&+\-()!]")


def clean_name(value: object) -> str:
    text = _NAME_DROP.sub(" ", str(value or ""))
    return " ".join(text.split())[:64] or "Custom"

ANSI_NAMES = [
    "black", "red", "green", "yellow", "blue", "magenta", "cyan", "white",
    "bright black", "bright red", "bright green", "bright yellow",
    "bright blue", "bright magenta", "bright cyan", "bright white",
]

# Editable semantic slots, in display order: (key, label, help)
SLOTS = [
    ("bg", "Background", "Main window / terminal background"),
    ("bg_alt", "Background (alt)", "Sidebars, panels, title bars"),
    ("surface", "Surface", "Cards, popovers, selected rows"),
    ("border", "Border", "Separators and outlines"),
    ("fg", "Foreground", "Main text"),
    ("muted", "Muted text", "Comments, secondary labels"),
    ("accent", "Accent", "Focus, selection, primary highlights"),
    ("accent2", "Secondary accent", "Complementary highlights"),
    ("cursor", "Cursor", "Text cursor colour"),
    ("selection", "Selection", "Behind selected text; made stronger where it could not be seen"),
]


@dataclass
class Palette:
    name: str = "Custom"
    variant: str = "dark"  # "dark" | "light"
    bg: str = "#1e1e2e"
    bg_alt: str = "#181825"
    surface: str = "#313244"
    border: str = "#45475a"
    fg: str = "#cdd6f4"
    muted: str = "#7f849c"
    accent: str = "#89b4fa"
    accent2: str = "#f5c2e7"
    cursor: str = "#f5e0dc"
    selection: str = "#45475a"
    ansi: list[str] = field(default_factory=lambda: [
        "#45475a", "#f38ba8", "#a6e3a1", "#f9e2af", "#89b4fa", "#f5c2e7", "#94e2d5", "#bac2de",
        "#585b70", "#f38ba8", "#a6e3a1", "#f9e2af", "#89b4fa", "#f5c2e7", "#94e2d5", "#a6adc8",
    ])

    def __setattr__(self, key: str, value) -> None:
        if key == "name":
            value = clean_name(value)
        object.__setattr__(self, key, value)

    # ------------------------------------------------------------------ io
    def to_dict(self) -> dict:
        d = {k: getattr(self, k) for k, _l, _h in SLOTS}
        d.update(name=self.name, variant=self.variant, ansi=list(self.ansi))
        return d

    @classmethod
    def from_dict(cls, data: dict) -> "Palette":
        """Strictly validated construction; unknown keys are ignored."""
        if not isinstance(data, dict):
            raise ValueError("palette must be an object")
        p = cls()
        p.name = data.get("name", "Custom")
        p.variant = "light" if data.get("variant") == "light" else "dark"
        for key, _l, _h in SLOTS:
            if key in data:
                setattr(p, key, C.norm(str(data[key])))
        ansi = data.get("ansi")
        if ansi is not None:
            if not isinstance(ansi, list) or len(ansi) != 16:
                raise ValueError("ansi must be a list of 16 colours")
            p.ansi = [C.norm(str(x)) for x in ansi]
        return p

    def copy(self) -> "Palette":
        return copy.deepcopy(self)

    @property
    def dark(self) -> bool:
        return self.variant != "light"

    # --------------------------------------------------------------- roles
    def roles(self) -> dict[str, str]:
        """Flattened colour roles used by all templates."""
        a = self.ansi
        dark = self.dark
        r: dict[str, str] = {
            "bg": self.bg, "bg_alt": self.bg_alt, "surface": self.surface,
            "border": self.border, "fg": self.fg, "muted": self.muted,
            "accent": self.accent, "accent2": self.accent2,
            "cursor": self.cursor,
            "black": a[0], "red": a[1], "green": a[2], "yellow": a[3],
            "blue": a[4], "magenta": a[5], "cyan": a[6], "white": a[7],
            "br_black": a[8], "br_red": a[9], "br_green": a[10], "br_yellow": a[11],
            "br_blue": a[12], "br_magenta": a[13], "br_cyan": a[14], "br_white": a[15],
        }
        for i, c in enumerate(a):
            r[f"color{i}"] = c
        r["orange"] = C.mix(a[1], a[3], 0.45)
        r["accent_fg"] = C.best_fg(self.accent, self.bg if dark else "#ffffff", "#0b0b0b" if not dark else self.bg)
        if C.contrast(r["accent_fg"], self.accent) < 3.0:
            r["accent_fg"] = C.best_fg(self.accent)
        r["accent2_fg"] = C.best_fg(self.accent2)
        # Selected words. Most palettes, the well-known ones too, choose a colour for them that hardly differs from the
        # background: "selection" and "sel_fg" are the pair for programs that let us say both. "sel_tint" goes behind words
        # that keep their own colours, and behind chosen rows. "pick" is the colour as the palette has it, for drawings.
        r["selection"], r["sel_fg"] = C.picked(self.selection, self.bg, self.fg, self.accent)
        r["sel_tint"], r["pick"] = C.tinted(self.selection, self.bg, self.fg), self.selection
        r["accent_hover"] = C.shift(self.accent, 0.07, dark)
        r["accent_active"] = C.shift(self.accent, -0.08, dark)
        r["surface_hi"] = C.shift(self.surface, 0.05, dark)
        r["bg_deep"] = C.shift(self.bg, -0.03, dark)
        r["subtle"] = C.mix(self.muted, self.bg, 0.45)
        r["shadow"] = "#000000"
        # "ink": the hard keyline / blur-free slap shadow of the graffiti paste-up look
        r["ink"] = C.mix(self.bg, "#000000", 0.62) if dark else C.mix(self.fg, "#000000", 0.25)
        r["line_hot"] = C.shift(self.border, 0.12, dark)
        return r

    # ----------------------------------------------------------- analysis
def derive_from_base(name: str, bg: str, fg: str, accent: str, ansi: list[str], variant: str | None = None,
                     accent2: str | None = None) -> Palette:
    """Fill in the semantic slots from a minimal description."""
    dark = C.is_dark(bg) if variant is None else variant == "dark"
    return Palette(
        name=name,
        variant="dark" if dark else "light",
        bg=C.norm(bg),
        bg_alt=C.shift(bg, -0.025, dark),
        surface=C.shift(bg, 0.06, dark),
        border=C.shift(bg, 0.13, dark),
        fg=C.norm(fg),
        muted=C.mix(fg, bg, 0.45),
        accent=C.norm(accent),
        accent2=C.norm(accent2 or ansi[5]),
        cursor=C.norm(accent),
        selection=C.mix(accent, bg, 0.7),
        ansi=[C.norm(x) for x in ansi],
    )
