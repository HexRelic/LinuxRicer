"""Built-in colour schemes.

Palettes are data only (colour values of well known, permissively licensed
schemes). Each entry maps directly to :class:`Palette`. Who made each scheme is
credited in THIRD_PARTY_LICENSES.md (``tools/third_party_licenses.py``); a test
fails if a palette here has no credit there.
"""

from __future__ import annotations

from .palette import Palette


def _p(name, variant, bg, bg_alt, surface, border, fg, muted, accent, accent2, cursor, selection, ansi):
    return Palette(name=name, variant=variant, bg=bg, bg_alt=bg_alt, surface=surface, border=border,
                   fg=fg, muted=muted, accent=accent, accent2=accent2, cursor=cursor,
                   selection=selection, ansi=ansi)


BUILTIN: list[Palette] = [
    # Wildstyle (graffiti paste-up) - values from the Wildstyle Obsidian theme.
    _p("Wildstyle Night Yard", "dark", "#0b1026", "#0f1533", "#141b3f", "#2e3b78", "#f2f5ff", "#8892c4",
       "#c6ff3d", "#ff3d9e", "#ff3d9e", "#2a3570",
       ["#1a2350", "#ff3d9e", "#c6ff3d", "#ffd84d", "#5b8cff", "#a45cff", "#22e6f2", "#b9c3e8",
        "#4655a8", "#ff7a45", "#3bf0a5", "#ffe27a", "#8fb0ff", "#c08cff", "#7df3fa", "#f2f5ff"]),
    _p("Wildstyle Chrome Wall", "light", "#f7f9ff", "#e9edfb", "#e1e7f8", "#c6cfec", "#14183a", "#464f80",
       "#446900", "#b3005e", "#e00077", "#d7f59a",
       ["#14183a", "#b3005e", "#446900", "#7e5a00", "#2549c9", "#6b2ecf", "#08657b", "#464f80",
        "#5a6394", "#b23a00", "#0a6e4a", "#d19a00", "#3160e8", "#7a34e0", "#0fa3b8", "#0b1026"]),
    # Starfield ("NASA-punk flight manual") - values from the Starfield rice's canonical token registry.
    _p("Starfield Void", "dark", "#171b1f", "#14171a", "#1e2226", "#3a4045", "#eceae5", "#aeb4bb",
       "#e8722a", "#d9b36a", "#e8722a", "#2e4e7e",
       ["#171b1f", "#a53838", "#729e86", "#d9b36a", "#2e4e7e", "#7a5c7a", "#5b8c85", "#aeb4bb",
        "#3a4045", "#d05050", "#95c4a8", "#f0c75e", "#4a78a8", "#9c7e9c", "#7db5ad", "#eceae5"]),
    _p("Starfield Bone", "light", "#f8f7f4", "#efede8", "#e8e6e1", "#d3d0c8", "#22282e", "#565d64",
       "#c05617", "#2e4e7e", "#9c4a12", "#c9d4e4",
       ["#22282e", "#a53838", "#4f7a63", "#8a6516", "#2e4e7e", "#7a5c7a", "#3f6f69", "#565d64",
        "#565d64", "#b03a3a", "#5b8c85", "#9c4a12", "#4a78a8", "#8a6a8a", "#4f8780", "#14171a"]),
    # Drawn rices: colours picked for LinuxRicer, each with its own scene in core/scenes.
    _p("Fumetti", "light", "#f4f5f1", "#e3e5df", "#ffffff", "#17151a", "#17151a", "#5b5a60",
       "#c4122b", "#00627f", "#c4122b", "#ffd21f",
       ["#17151a", "#c4122b", "#23703a", "#855b00", "#0f4c9a", "#8b1f6b", "#00627f", "#5b5a60",
        "#3b383f", "#d81c37", "#287d42", "#8f6400", "#2563c4", "#a8348a", "#00718f", "#000000"]),
    _p("Saturday Morning", "light", "#effaff", "#ffe56b", "#ffffff", "#3a1b60", "#3a1b60", "#6e5794",
       "#c01650", "#0063b0", "#c01650", "#ffd93b",
       ["#3a1b60", "#c41a37", "#18703a", "#8a5300", "#0063b0", "#8a2fc4", "#006f7d", "#6e5794",
        "#5a3a86", "#d62446", "#1b7a40", "#945a00", "#1a6fd0", "#9a3fd4", "#007887", "#24103f"]),
    _p("Tasogare", "dark", "#1d1b3d", "#161432", "#2b2856", "#514a8c", "#f5eeff", "#a79fd4",
       "#ff9466", "#7cd7ff", "#ffd27a", "#4a3f8e",
       ["#2b2856", "#ff6f86", "#8ce3b0", "#ffd27a", "#86adff", "#e79bff", "#7fe3f0", "#d9d0f5",
        "#6a62a8", "#ff93a4", "#abf0c6", "#ffe1a3", "#a9c5ff", "#f0b9ff", "#a8eef7", "#ffffff"]),
    _p("Shadow Theatre", "dark", "#150f14", "#0d090c", "#241a20", "#5a4038", "#ffe8c4", "#b59a80",
       "#ffb347", "#6cc9b5", "#ff7d5e", "#5a3420",
       ["#241a20", "#ff7d5e", "#9ccb7a", "#ffcb6b", "#8fb4f2", "#e79bc0", "#6cc9b5", "#e3cba8",
        "#7a5f55", "#ff9d85", "#b6de98", "#ffdb98", "#b0caf7", "#f0b8d2", "#93dccc", "#fff6e6"]),
    # New Year: the terminal colours are the ones the salts burn in, strontium to magnesium.
    _p("New Year", "dark", "#081a2e", "#051120", "#10294a", "#2c5077", "#fff6df", "#8fa9c4",
       "#ffd45e", "#ff5f8f", "#ff5f8f", "#28497a",
       ["#10294a", "#ff6470", "#52e08a", "#ffd45e", "#6aa8ff", "#d58bff", "#5fe0e6", "#dfe6ef",
        "#5d7da3", "#ff8d96", "#8bf0b0", "#ffe394", "#99c4ff", "#e4b3ff", "#97eef2", "#ffffff"]),
    # The same five at the other end of the day.
    _p("Fumetti Night", "dark", "#17161b", "#0e0d11", "#232128", "#f3f0e4", "#f3f0e4", "#a9a5b2",
       "#ff5464", "#62c8ea", "#ffd21f", "#403c4a",
       ["#232128", "#ff5464", "#7fce8a", "#ffd21f", "#7fa8ff", "#e88bd0", "#62c8ea", "#d9d6cb",
        "#807c8a", "#ff7f8a", "#a0dfa8", "#ffe066", "#a4c2ff", "#f2abe0", "#93dbf3", "#ffffff"]),
    _p("Saturday Night", "dark", "#2b2270", "#1f1857", "#3e3391", "#0d0730", "#fff7e4", "#beb4ee",
       "#ff86b4", "#6fd0ff", "#ffd93b", "#54499c",
       ["#3e3391", "#ff8a94", "#86e3a0", "#ffd93b", "#8fbcff", "#dea6ff", "#6fe0e8", "#e6e0ff",
        "#978bd6", "#ffa5ad", "#a8edba", "#ffe573", "#aed0ff", "#e9c2ff", "#9cecf2", "#ffffff"]),
    _p("Tasogare Dawn", "light", "#fff5ef", "#ffe8dd", "#ffffff", "#dcb3b4", "#33254f", "#6d5a88",
       "#b8421c", "#1b679a", "#b8421c", "#ffcfb5",
       ["#33254f", "#b3244c", "#1d6b48", "#875200", "#2a5cb8", "#8f3a9c", "#136a7e", "#6d5a88",
        "#574a75", "#c42e58", "#227a53", "#915a00", "#3468cc", "#a347b0", "#17758b", "#1c1233"]),
    _p("Shadow Matinee", "light", "#fbefd4", "#f2deb4", "#fff8e6", "#b98a4e", "#2a1712", "#6e4e39",
       "#9c4209", "#14645a", "#9c4209", "#f3c46c",
       ["#2a1712", "#a92f1c", "#4a6b1c", "#805000", "#2f5a96", "#8c3568", "#14645a", "#6e4e39",
        "#5a3d2c", "#b83a26", "#527622", "#875600", "#3a68a8", "#9c4076", "#19706a", "#170b08"]),
    _p("New Year's Day", "light", "#fbf7ea", "#f0e7cd", "#ffffff", "#c9b06a", "#14233f", "#56637e",
       "#7d5900", "#b8205c", "#b8205c", "#f4dc96",
       ["#14233f", "#b92238", "#17703f", "#7d5900", "#1f5cb0", "#7f3aa8", "#0b6a76", "#56637e",
        "#44516c", "#cc2f46", "#1d7a47", "#875f00", "#2a69c4", "#8f49ba", "#107482", "#070f20"]),
    _p("CyberNetrunner", "dark", "#090b10", "#11151e", "#171d29", "#2c3747", "#eaf2f4", "#89949e",
       "#ff4056", "#68e4ed", "#ff4056", "#17343a",
       ["#070a0f", "#ff4056", "#5ddaa4", "#ffe15a", "#55a9ff", "#c28cff", "#68e4ed", "#d8e1e5",
        "#46535a", "#ff6576", "#7ae7b8", "#ffe97a", "#76baff", "#d5a8ff", "#8ef4f8", "#f5fafc"]),
    # The same net by day: smog over a white city, printed on receipt paper.
    _p("CyberNetrunner Day", "light", "#f1f3f2", "#dfe5e6", "#ffffff", "#aebcc0", "#10161d", "#4a5862",
       "#c4102c", "#00687a", "#c4102c", "#b4eef2",
       ["#10161d", "#c4102c", "#0b6b45", "#7a5a00", "#0b5aa6", "#7438b0", "#00687a", "#4a5862",
        "#39454e", "#d92340", "#11784f", "#866300", "#1669bd", "#8444c4", "#00758a", "#05080c"]),
    _p("Catppuccin Mocha", "dark", "#1e1e2e", "#181825", "#313244", "#45475a", "#cdd6f4", "#7f849c",
       "#cba6f7", "#89b4fa", "#f5e0dc", "#45475a",
       ["#45475a", "#f38ba8", "#a6e3a1", "#f9e2af", "#89b4fa", "#f5c2e7", "#94e2d5", "#bac2de",
        "#585b70", "#f38ba8", "#a6e3a1", "#f9e2af", "#89b4fa", "#f5c2e7", "#94e2d5", "#a6adc8"]),
    _p("Catppuccin Macchiato", "dark", "#24273a", "#1e2030", "#363a4f", "#494d64", "#cad3f5", "#8087a2",
       "#c6a0f6", "#8aadf4", "#f4dbd6", "#494d64",
       ["#494d64", "#ed8796", "#a6da95", "#eed49f", "#8aadf4", "#f5bde6", "#8bd5ca", "#b8c0e0",
        "#5b6078", "#ed8796", "#a6da95", "#eed49f", "#8aadf4", "#f5bde6", "#8bd5ca", "#a5adcb"]),
    _p("Catppuccin Frappe", "dark", "#303446", "#292c3c", "#414559", "#51576d", "#c6d0f5", "#838ba7",
       "#ca9ee6", "#8caaee", "#f2d5cf", "#51576d",
       ["#51576d", "#e78284", "#a6d189", "#e5c890", "#8caaee", "#f4b8e4", "#81c8be", "#b5bfe2",
        "#626880", "#e78284", "#a6d189", "#e5c890", "#8caaee", "#f4b8e4", "#81c8be", "#a5adce"]),
    _p("Catppuccin Latte", "light", "#eff1f5", "#e6e9ef", "#ccd0da", "#bcc0cc", "#4c4f69", "#6c6f85",
       "#8839ef", "#1e66f5", "#dc8a78", "#ccd0da",
       ["#5c5f77", "#d20f39", "#40a02b", "#df8e1d", "#1e66f5", "#ea76cb", "#179299", "#acb0be",
        "#6c6f85", "#d20f39", "#40a02b", "#df8e1d", "#1e66f5", "#ea76cb", "#179299", "#bcc0cc"]),
    _p("Tokyo Night", "dark", "#1a1b26", "#16161e", "#292e42", "#3b4261", "#c0caf5", "#565f89",
       "#7aa2f7", "#bb9af7", "#c0caf5", "#283457",
       ["#15161e", "#f7768e", "#9ece6a", "#e0af68", "#7aa2f7", "#bb9af7", "#7dcfff", "#a9b1d6",
        "#414868", "#f7768e", "#9ece6a", "#e0af68", "#7aa2f7", "#bb9af7", "#7dcfff", "#c0caf5"]),
    _p("Tokyo Night Day", "light", "#e1e2e7", "#d0d5e3", "#c4c8da", "#a8aecb", "#3760bf", "#6172b0",
       "#2e7de9", "#9854f1", "#3760bf", "#b7c1e3",
       ["#b4b5b9", "#f52a65", "#587539", "#8c6c3e", "#2e7de9", "#9854f1", "#007197", "#6172b0",
        "#a1a6c5", "#ff4774", "#5c8524", "#a27629", "#358aff", "#a463ff", "#007ea8", "#3760bf"]),
    _p("Nord", "dark", "#2e3440", "#272c36", "#3b4252", "#4c566a", "#eceff4", "#7b88a1",
       "#88c0d0", "#b48ead", "#d8dee9", "#434c5e",
       ["#3b4252", "#bf616a", "#a3be8c", "#ebcb8b", "#81a1c1", "#b48ead", "#88c0d0", "#e5e9f0",
        "#4c566a", "#bf616a", "#a3be8c", "#ebcb8b", "#81a1c1", "#b48ead", "#8fbcbb", "#eceff4"]),
    _p("Gruvbox Dark", "dark", "#282828", "#1d2021", "#3c3836", "#504945", "#ebdbb2", "#928374",
       "#fe8019", "#8ec07c", "#ebdbb2", "#504945",
       ["#282828", "#cc241d", "#98971a", "#d79921", "#458588", "#b16286", "#689d6a", "#a89984",
        "#928374", "#fb4934", "#b8bb26", "#fabd2f", "#83a598", "#d3869b", "#8ec07c", "#ebdbb2"]),
    _p("Gruvbox Light", "light", "#fbf1c7", "#f2e5bc", "#ebdbb2", "#d5c4a1", "#3c3836", "#7c6f64",
       "#af3a03", "#427b58", "#3c3836", "#d5c4a1",
       ["#fbf1c7", "#cc241d", "#98971a", "#d79921", "#458588", "#b16286", "#689d6a", "#7c6f64",
        "#928374", "#9d0006", "#79740e", "#b57614", "#076678", "#8f3f71", "#427b58", "#3c3836"]),
    _p("Dracula", "dark", "#282a36", "#21222c", "#343746", "#44475a", "#f8f8f2", "#6272a4",
       "#bd93f9", "#ff79c6", "#f8f8f2", "#44475a",
       ["#21222c", "#ff5555", "#50fa7b", "#f1fa8c", "#bd93f9", "#ff79c6", "#8be9fd", "#f8f8f2",
        "#6272a4", "#ff6e6e", "#69ff94", "#ffffa5", "#d6acff", "#ff92df", "#a4ffff", "#ffffff"]),
    _p("Rosé Pine", "dark", "#191724", "#1f1d2e", "#26233a", "#403d52", "#e0def4", "#6e6a86",
       "#c4a7e7", "#ebbcba", "#e0def4", "#403d52",
       ["#26233a", "#eb6f92", "#31748f", "#f6c177", "#9ccfd8", "#c4a7e7", "#ebbcba", "#e0def4",
        "#6e6a86", "#eb6f92", "#31748f", "#f6c177", "#9ccfd8", "#c4a7e7", "#ebbcba", "#e0def4"]),
    _p("Rosé Pine Dawn", "light", "#faf4ed", "#f2e9e1", "#fffaf3", "#dfdad9", "#575279", "#9893a5",
       "#907aa9", "#d7827e", "#575279", "#dfdad9",
       ["#f2e9e1", "#b4637a", "#286983", "#ea9d34", "#56949f", "#907aa9", "#d7827e", "#575279",
        "#9893a5", "#b4637a", "#286983", "#ea9d34", "#56949f", "#907aa9", "#d7827e", "#575279"]),
    _p("Everforest", "dark", "#2d353b", "#232a2e", "#343f44", "#475258", "#d3c6aa", "#859289",
       "#a7c080", "#e69875", "#d3c6aa", "#475258",
       ["#343f44", "#e67e80", "#a7c080", "#dbbc7f", "#7fbbb3", "#d699b6", "#83c092", "#d3c6aa",
        "#859289", "#e67e80", "#a7c080", "#dbbc7f", "#7fbbb3", "#d699b6", "#83c092", "#d3c6aa"]),
    _p("Kanagawa", "dark", "#1f1f28", "#16161d", "#2a2a37", "#54546d", "#dcd7ba", "#727169",
       "#7e9cd8", "#ffa066", "#c8c093", "#2d4f67",
       ["#16161d", "#c34043", "#76946a", "#c0a36e", "#7e9cd8", "#957fb8", "#6a9589", "#c8c093",
        "#727169", "#e82424", "#98bb6c", "#e6c384", "#7fb4ca", "#938aa9", "#7aa89f", "#dcd7ba"]),
    _p("One Dark", "dark", "#282c34", "#21252b", "#2c313a", "#3e4451", "#abb2bf", "#5c6370",
       "#61afef", "#c678dd", "#528bff", "#3e4451",
       ["#3f4451", "#e06c75", "#98c379", "#e5c07b", "#61afef", "#c678dd", "#56b6c2", "#abb2bf",
        "#5c6370", "#e06c75", "#98c379", "#e5c07b", "#61afef", "#c678dd", "#56b6c2", "#e6e6e6"]),
    _p("Solarized Dark", "dark", "#002b36", "#00212b", "#073642", "#0d4a5a", "#93a1a1", "#586e75",
       "#268bd2", "#2aa198", "#93a1a1", "#073642",
       ["#073642", "#dc322f", "#859900", "#b58900", "#268bd2", "#d33682", "#2aa198", "#eee8d5",
        "#002b36", "#cb4b16", "#586e75", "#657b83", "#839496", "#6c71c4", "#93a1a1", "#fdf6e3"]),
    _p("Solarized Light", "light", "#fdf6e3", "#eee8d5", "#f5efdc", "#ddd6c1", "#586e75", "#93a1a1",
       "#268bd2", "#2aa198", "#586e75", "#eee8d5",
       ["#073642", "#dc322f", "#859900", "#b58900", "#268bd2", "#d33682", "#2aa198", "#eee8d5",
        "#002b36", "#cb4b16", "#586e75", "#657b83", "#839496", "#6c71c4", "#93a1a1", "#fdf6e3"]),
    _p("Adwaita Dark", "dark", "#222226", "#1d1d20", "#2e2e32", "#3a3a3f", "#ffffff", "#9a9996",
       "#3584e4", "#c061cb", "#ffffff", "#1c4f8c",
       ["#171421", "#c01c28", "#26a269", "#a2734c", "#12488b", "#a347ba", "#2aa1b3", "#d0cfcc",
        "#5e5c64", "#f66151", "#33d17a", "#e9ad0c", "#2a7bde", "#c061cb", "#33c7de", "#ffffff"]),
    _p("Adwaita Light", "light", "#fafafb", "#ebebed", "#ffffff", "#d8d8dc", "#323232", "#77767b",
       "#3584e4", "#9141ac", "#323232", "#c0d8f6",
       ["#171421", "#c01c28", "#26a269", "#a2734c", "#12488b", "#a347ba", "#2aa1b3", "#d0cfcc",
        "#5e5c64", "#f66151", "#33d17a", "#e9ad0c", "#2a7bde", "#c061cb", "#33c7de", "#ffffff"]),
    _p("Graphite", "dark", "#131416", "#0e0f10", "#1d1f22", "#2b2e33", "#e6e6e6", "#8b8f96",
       "#e6e6e6", "#9aa5b1", "#e6e6e6", "#33373d",
       ["#1d1f22", "#d26d6d", "#8fb08f", "#d8c27d", "#8aa5c4", "#b49ac2", "#86b6b6", "#c8c8c8",
        "#4a4e55", "#e08585", "#a3c4a3", "#e6d396", "#a3bbd6", "#c7b0d4", "#9ccaca", "#ffffff"]),
]


def by_name(name: str) -> Palette | None:
    for p in BUILTIN:
        if p.name == name:
            return p.copy()
    return None


def find(name: str) -> Palette | None:
    """by_name(), and the colours of the bundled Obsidian themes: some drawn looks were painted in those."""
    p = by_name(name)
    if p is None:
        from .obsidian_themes import index
        p = next((Palette.from_dict(d) for e in index().values() for d in e["palettes"].values() if d["name"] == name), None)
    return p
