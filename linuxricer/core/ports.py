"""Official theme ports.

When the rice palette *is* a well-known theme family (Catppuccin, Nord, or
the Starfield rice), targets use that family's own, hand-made port instead
of generating one from the palette: the official tmux status line, Vim
colorscheme, kitty/Alacritty colours and so on. The files are vendored in
``data/ports/<family>/`` (see each SOURCES.md for upstream, commit and
licence); nothing is downloaded and no upstream script is ever run.

A palette belongs to a family when its background and foreground match the
family variant exactly, so an edited palette falls back to generated configs.
"""

from __future__ import annotations

from pathlib import Path

from . import color as C
from .palette import Palette
from .paths import DATA_ROOT

PORTS = DATA_ROOT / "ports"

# family -> variant -> (background, foreground)
FAMILIES: dict[str, dict[str, tuple[str, str]]] = {
    "catppuccin": {"mocha": ("#1e1e2e", "#cdd6f4"), "macchiato": ("#24273a", "#cad3f5"),
                   "frappe": ("#303446", "#c6d0f5"), "latte": ("#eff1f5", "#4c4f69")},
    "nord": {"nord": ("#2e3440", "#eceff4")},
    "starfield": {"void": ("#171b1f", "#eceae5"), "bone": ("#f8f7f4", "#22282e")},
    "cybernetrunner": {"cybernetrunner": ("#090b10", "#eaf2f4")},
    "dracula": {"dracula": ("#282a36", "#f8f8f2")},
    "gruvbox": {"dark": ("#282828", "#ebdbb2"), "light": ("#fbf1c7", "#3c3836")},
    "tokyonight": {"night": ("#1a1b26", "#c0caf5"), "day": ("#e1e2e7", "#3760bf")},
    "rosepine": {"main": ("#191724", "#e0def4"), "dawn": ("#faf4ed", "#575279")},
}
LABELS = {"catppuccin": "Catppuccin", "nord": "Nord", "starfield": "Starfield", "cybernetrunner": "CyberNetrunner",
          "dracula": "Dracula", "gruvbox": "Gruvbox", "tokyonight": "Tokyo Night", "rosepine": "Rosé Pine"}

# family -> app -> path pattern ({v} = variant, {V} = Variant)
FILES: dict[str, dict[str, str]] = {
    "catppuccin": {
        "kitty": "kitty/{v}.conf", "alacritty": "alacritty/catppuccin-{v}.toml", 
        "btop": "btop/catppuccin_{v}.theme", "bat": "bat/catppuccin-{v}.tmTheme", "yazi": "yazi/catppuccin-{v}.toml",
        "zsh_highlight": "zsh/catppuccin_{v}-zsh-syntax-highlighting.zsh",
        "xfce_terminal": "xfce4-terminal/catppuccin-{v}.theme", "konsole": "konsole/catppuccin-{v}.colorscheme",
        "tilix": "tilix/catppuccin-{v}.json", "tmux": "tmux/catppuccin_tmux.conf",
        "mdpad": "mdpad/catppuccin-{v}.css",
    },
    "nord": {
        "kitty": "kitty/nord.conf", "alacritty": "alacritty/nord.toml", "btop": "btop/nord.theme",
        "xfce_terminal": "xfce4-terminal/nord.theme", "konsole": "konsole/nord.colorscheme", "tilix": "tilix/nord.json",
        "tmux": "tmux/nord.conf",
    },
    "starfield": {
        "kitty": "kitty/starfield-{v}.conf", "starship": "starship/starfield.toml",
        "ohmyzsh": "ohmyzsh/starfield.zsh-theme", "sourceview": "sourceview/starfield-void.xml",
        "tmux": "tmux/starfield-{v}.conf", "vscode": "vscode/starfield-{v}.json",
        "chromium": "chromium/starfield-{v}.json",
    },
    "cybernetrunner": {
        "kitty": "kitty/cybernetrunner.conf", "tmux": "tmux/cybernetrunner.conf",
        "ohmyzsh": "ohmyzsh/cybernetrunner.zsh-theme", "rofi": "rofi/cybernetrunner.rasi",
        "conky": "conky/cybernetrunner.conf", "sourceview": "sourceview/cybernetrunner.xml",
        "xfce_terminal": "xfce4-terminal/cybernetrunner.theme", "picom": "picom/picom.conf",
        "obsidian": "obsidian/theme.css",
    },
    "dracula": {"kitty": "kitty/dracula.conf", "alacritty": "alacritty/dracula.toml"},
    "gruvbox": {"alacritty": "alacritty/gruvbox-{v}.toml"},
    "tokyonight": {"kitty": "kitty/tokyonight-{v}.conf", "alacritty": "alacritty/tokyonight-{v}.toml",
                   "tmux": "tmux/tokyonight-{v}.conf", "btop": "btop/tokyonight-{v}.theme",
                   "xfce_terminal": "xfce4-terminal/tokyonight-{v}.theme", "konsole": "konsole/tokyonight-{v}.colorscheme",
                   "tilix": "tilix/tokyonight-{v}.json", "yazi": "yazi/tokyonight-{v}.toml"},
    "rosepine": {"kitty": "kitty/rose-pine-{v}.conf", "alacritty": "alacritty/rose-pine-{v}.toml",
                 "btop": "btop/rose-pine-{v}.theme", "tmux": "tmux/rose-pine-{v}.conf"},
}
# variants a file only exists for
ONLY: dict[tuple[str, str], set[str]] = {
    ("starfield", "vim"): {"void"}, ("starfield", "starship"): {"void"}, ("starfield", "ohmyzsh"): {"void"},
    ("starfield", "sourceview"): {"void"},
}
# Vim: colorscheme / airline / lightline names inside each family's vimrt/ runtime tree
VIM_NAMES = {"catppuccin": "catppuccin_{v}", "nord": "nord", "starfield": "starfield", "dracula": "dracula",
             "gruvbox": "gruvbox", "tokyonight": "tokyonight-{v}", "rosepine": "rosepine{_dawn}"}
AIRLINE_NAMES = {"catppuccin": "catppuccin_{v}", "nord": "nord", "starfield": "starfield_{v}", "dracula": "dracula",
                 "gruvbox": "gruvbox"}
LIGHTLINE_NAMES = {"catppuccin": "catppuccin_{v}", "nord": "nord", "dracula": "dracula", "gruvbox": "gruvbox",
                   "rosepine": "rosepine{_dawn}"}


def family(p: Palette) -> tuple[str, str] | None:
    bg, fg = C.norm(p.bg), C.norm(p.fg)
    for fam, variants in FAMILIES.items():
        for var, (b, f) in variants.items():
            if bg == b and fg == f:
                return fam, var
    return None


def path(p: Palette, app: str) -> Path | None:
    """The vendored official file for this palette and app, if there is one."""
    hit = family(p)
    if hit is None:
        return None
    fam, var = hit
    pat = FILES.get(fam, {}).get(app)
    if pat is None or var not in ONLY.get((fam, app), {var}):
        return None
    f = PORTS / fam / pat.format(v=var, V=var.capitalize())
    return f if f.is_file() else None


def text(p: Palette, app: str) -> str | None:
    f = path(p, app)
    return f.read_text(encoding="utf-8") if f else None


def label(p: Palette) -> str:
    hit = family(p)
    return f"official {LABELS[hit[0]]}" if hit else ""


def vim_runtime(p: Palette) -> Path | None:
    hit = family(p)
    d = PORTS / hit[0] / "vimrt" if hit else None
    return d if d is not None and d.is_dir() else None


def _vim_named(p: Palette, table: dict[str, str], sub: str) -> str | None:
    hit, rt = family(p), vim_runtime(p)
    if hit is None or rt is None or hit[0] not in table:
        return None
    fam, var = hit
    name = table[fam].format(v=var, _dawn="_dawn" if var == "dawn" else "")
    return name if (rt / sub / f"{name}.vim").is_file() else None


def vim_name(p: Palette) -> str | None:
    return _vim_named(p, VIM_NAMES, "colors")


def airline_name(p: Palette) -> str | None:
    return _vim_named(p, AIRLINE_NAMES, "autoload/airline/themes")


def lightline_name(p: Palette) -> str | None:
    return _vim_named(p, LIGHTLINE_NAMES, "autoload/lightline/colorscheme")
