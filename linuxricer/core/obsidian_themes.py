"""Obsidian community/hand-made themes shipped with LinuxRicer, and the code
that turns one Obsidian theme.css into a whole-desktop palette.

The themes live in ``data/obsidian-themes/<Name>/`` (theme.css, manifest.json,
optional LICENSE). ``index.json`` next to them caches what the parser found
(palette, fonts, corner radius, mode) so the app never parses 4 MB of CSS at
start-up; ``tools/import_obsidian_themes.py`` regenerates it.

Only plain CSS is read. Remote references (``@import url(https://…)``) are
stripped when themes are imported, so a theme can never make Obsidian reach
the network on LinuxRicer's behalf.
"""

from __future__ import annotations

import ast
import colorsys
import operator
import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

from . import color as C
from .palette import Palette
from .paths import DATA_ROOT

THEMES_DIR = DATA_ROOT / "obsidian-themes"
INDEX = THEMES_DIR / "index.json"

# Obsidian's own defaults (app.css), used when a theme leaves a variable alone.
OBSIDIAN_DEFAULTS = {
    "dark": {
        "--background-primary": "#1e1e1e", "--background-primary-alt": "#242424",
        "--background-secondary": "#262626", "--background-secondary-alt": "#363636",
        "--background-modifier-border": "#363636", "--text-normal": "#dadada", "--text-muted": "#b3b3b3",
        "--text-faint": "#666666", "--accent-h": "254", "--accent-s": "80%", "--accent-l": "68%",
        "--color-red": "#fb464c", "--color-orange": "#e9973f", "--color-yellow": "#e0de71",
        "--color-green": "#44cf6e", "--color-cyan": "#53dfdd", "--color-blue": "#027aff",
        "--color-purple": "#a882ff", "--color-pink": "#fa99cd",
    },
    "light": {
        "--background-primary": "#ffffff", "--background-primary-alt": "#fafafa",
        "--background-secondary": "#f6f6f6", "--background-secondary-alt": "#e3e3e3",
        "--background-modifier-border": "#e0e0e0", "--text-normal": "#222222", "--text-muted": "#5c5c5c",
        "--text-faint": "#ababab", "--accent-h": "254", "--accent-s": "80%", "--accent-l": "68%",
        "--color-red": "#e93147", "--color-orange": "#ec7500", "--color-yellow": "#e0ac00",
        "--color-green": "#08b94e", "--color-cyan": "#00bfbc", "--color-blue": "#086ddd",
        "--color-purple": "#7852ee", "--color-pink": "#d53984",
    },
}

NAMED = {"white": "#ffffff", "black": "#000000", "transparent": "#00000000", "red": "#ff0000",
         "orange": "#ffa500", "gold": "#ffd700", "silver": "#c0c0c0", "gray": "#808080", "grey": "#808080"}

_BASE_SEL = re.compile(r"^(html|:root|body|\.app-container|\.workspace)$")
_MODE_SEL = re.compile(r"^(?:body)?\.theme-(dark|light)(?:\s+body)?$|^(?::root|html|body)\s+\.theme-(dark|light)$")


def _strip_comments(css: str) -> str:
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def blocks(css: str) -> list[tuple[str, str]]:
    """Top-level (selector, own declarations) pairs. Understands nested CSS:
    child rules are cut out of their parent's declarations. Rules inside
    @layer/@supports count as top level; @media, @keyframes, @font-face don't."""
    out: list[tuple[str, str]] = []
    i, n, start = 0, len(css), 0
    while i < n:
        ch = css[i]
        if ch == "}" or ch == ";":
            start = i + 1
        elif ch == "{":
            sel = css[start:i].strip()
            depth, j = 1, i + 1
            own: list[str] = []
            seg = j
            while j < n and depth:
                if css[j] == "{":
                    if depth == 1:
                        # drop the nested rule's selector, which sits after the last ';' or '}'
                        cut = max(css.rfind(";", seg, j), css.rfind("}", seg, j))
                        own.append(css[seg:cut + 1] if cut >= seg else "")
                    depth += 1
                elif css[j] == "}":
                    depth -= 1
                    if depth == 1:
                        seg = j + 1
                j += 1
            if depth == 0 and seg <= j - 1:
                own.append(css[seg:j - 1])
            body = "".join(own)
            if sel.startswith("@"):
                if re.match(r"@(layer|supports)\b", sel):
                    out.extend(blocks(css[i + 1:j - 1]))
            else:
                out.append((sel, body))
            i, start = j, j
            continue
        i += 1
    return out


def parse_vars(css: str) -> dict[str, dict[str, str]]:
    """Custom properties of the base scope and of each mode, in cascade order."""
    out: dict[str, dict[str, str]] = {"base": {}, "dark": {}, "light": {}}
    for sel, body in blocks(_strip_comments(css)):
        scopes = set()
        for part in sel.split(","):
            part = " ".join(part.split())
            if _BASE_SEL.match(part):
                scopes.add("base")
            m = _MODE_SEL.match(part)
            if m:
                scopes.add(m.group(1) or m.group(2))
        if not scopes:
            continue
        for name, value in re.findall(r"(--[\w-]+)\s*:\s*([^;]+);?", body):
            for s in scopes:
                out[s][name] = value.strip()
    return out


def scope(vars_: dict[str, dict[str, str]], mode: str) -> dict[str, str]:
    merged = dict(OBSIDIAN_DEFAULTS[mode])
    merged.update(vars_["base"])
    merged.update(vars_[mode])
    return merged


_VAR = re.compile(r"var\(\s*(--[\w-]+)\s*(?:,((?:[^()]|\([^()]*\))*))?\)")


def _subst(value: str, env: dict[str, str], _seen: frozenset = frozenset()) -> str:
    """Replace var(--x, fallback) references. Cycles resolve to the fallback
    (or nothing) and results are capped, so hostile CSS can't blow up."""
    def rep(m: re.Match) -> str:
        name, fallback = m.group(1), m.group(2)
        if name in env and name not in _seen and len(_seen) < 16:
            return _subst(env[name], env, _seen | {name})
        return _subst(fallback.strip(), env, _seen) if fallback else ""
    out = _VAR.sub(rep, value)
    return out if len(out) < 4000 else ""


def _num(tok: str, scale: float = 1.0) -> float:
    tok = tok.strip()
    if tok.endswith("%"):
        return float(tok[:-1]) / 100 * scale
    if tok.endswith("deg"):
        return float(tok[:-3])
    return float(tok)


_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


def _arith(expr: str) -> float | None:
    """+ - * / on plain numbers only (never eval)."""
    try:
        tree = ast.parse(expr.strip(), mode="eval").body
    except SyntaxError:
        return None

    def ev(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return float(n.value)
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
            return -ev(n.operand)
        if isinstance(n, ast.BinOp) and type(n.op) in _OPS:
            return _OPS[type(n.op)](ev(n.left), ev(n.right))
        raise ValueError
    try:
        return ev(tree)
    except (ValueError, ZeroDivisionError):
        return None


def _calc(value: str) -> str:
    """Evaluate simple calc() of numbers/percentages (what accent-l tweaks use)."""
    def rep(m: re.Match) -> str:
        expr = m.group(1)
        units = re.findall(r"(?<=[\d.])(%|px|deg|rem|em)", expr)
        if len(set(units)) > 1:
            return m.group(0)
        clean = re.sub(r"(?<=[\d.])(%|px|deg|rem|em)", "", expr)
        v = _arith(clean)
        if v is None:
            return m.group(0)
        return f"{v:g}{units[0] if units else ''}"
    prev = None
    while prev != value:
        prev = value
        value = re.sub(r"calc\(([^()]*)\)", rep, value)
    return value


def to_hex(value: str, env: dict[str, str], over: str = "#000000") -> str | None:
    """Resolve a CSS colour expression to #rrggbb (alpha is flattened over ``over``)."""
    v = _calc(_subst(value, env)).strip().lower()
    v = re.sub(r"\s*!important$", "", v)
    if v in NAMED:
        v = NAMED[v]
    m = re.fullmatch(r"#([0-9a-f]{3,8})", v)
    if m:
        h = m.group(1)
        if len(h) in (3, 4):
            h = "".join(ch * 2 for ch in h)
        rgb, a = "#" + h[:6], (int(h[6:8], 16) / 255 if len(h) == 8 else 1.0)
        return C.mix(over, rgb, a) if a < 1 else rgb
    m = re.fullmatch(r"(rgba?|hsla?)\((.*)\)", v)
    if m:
        kind, args = m.group(1), m.group(2)
        parts = [p for p in re.split(r"[\s,/]+", args.strip()) if p]
        try:
            if kind.startswith("rgb"):
                r, g, b = (_num(p, 255) for p in parts[:3])
                rgb = C.from_rgb(r, g, b)
            else:
                h, s, l = _num(parts[0]), _num(parts[1], 1), _num(parts[2], 1)
                if s > 1:
                    s /= 100
                if l > 1:
                    l /= 100
                rr, gg, bb = colorsys.hls_to_rgb((h % 360) / 360, l, s)
                rgb = C.from_rgbf(rr, gg, bb)
            a = _num(parts[3], 1) if len(parts) > 3 else 1.0
        except (ValueError, IndexError):
            return None
        return C.mix(over, rgb, max(0.0, min(1.0, a))) if a < 1 else rgb
    m = re.fullmatch(r"color-mix\(in \w+,\s*(.+?)(?:\s+([\d.]+)%)?,\s*(.+?)(?:\s+([\d.]+)%)?\)", v)
    if m:
        a = to_hex(m.group(1), env, over)
        b = to_hex(m.group(3), env, over)
        if a and b:
            pa = float(m.group(2)) / 100 if m.group(2) else (1 - float(m.group(4)) / 100 if m.group(4) else 0.5)
            return C.mix(b, a, pa)
    return None


def _first(env: dict[str, str], names: list[str], over: str) -> str | None:
    for n in names:
        if n in env:
            h = to_hex(env[n], env, over)
            if h:
                return h
    return None


def _font(env: dict[str, str], names: list[str]) -> str:
    """The first real font. Words that mean "the font of the system" are not one."""
    for n in names:
        raw = _subst(env.get(n, ""), env)
        for fam in raw.split(","):
            fam = fam.strip().strip("'\"")
            if fam and not fam.startswith("-") and fam.lower() not in (
                    "inherit", "initial", "sans-serif", "serif", "monospace", "system-ui", "blinkmacsystemfont", "ui-sans-serif",
                    "ui-monospace", "??", "var", "") and "var(" not in fam:
                return fam
    return ""


def _hue_dist(a: str, b: str) -> float:
    ha, _la, sa = C.to_hls(a)
    hb, _lb, sb = C.to_hls(b)
    d = abs(ha - hb)
    return min(d, 1 - d) * min(sa, sb) + abs(sa - sb) * 0.2


def modes(vars_: dict[str, dict[str, str]]) -> list[str]:
    """Modes the theme really designs, best first (dark wins a tie: it's a ricer)."""
    nd, nl = len(vars_["dark"]), len(vars_["light"])
    if nd >= 8 and nl >= 8:
        return ["dark", "light"]
    if nl > nd:
        return ["light"]
    return ["dark"]


def _radius(css: str, env: dict[str, str]) -> int:
    """The theme's corner radius: its --radius-m if it sets one, else the
    typical border-radius it uses (so a brutalist theme stays square)."""
    if "--radius-m" in env:
        m = re.match(r"\s*([\d.]+)px", _calc(_subst(env["--radius-m"], env)))
        if m:
            return int(round(float(m.group(1))))
    vals = [float(x) for x in re.findall(r"border-radius\s*:\s*([\d.]+)(?:px)?\s*[;}!]", _strip_comments(css))]
    vals = [v for v in vals if v < 40]
    if not vals:
        return 8
    vals.sort()
    return int(round(vals[len(vals) // 2]))


def derive(css: str, name: str, mode: str | None = None) -> dict[str, Any]:
    """Everything LinuxRicer needs from a theme: palette, fonts, radius, mode."""
    vars_ = parse_vars(css)
    if mode is None:
        mode = modes(vars_)[0]
    env = scope(vars_, mode)
    dark = mode == "dark"
    bg = _first(env, ["--background-primary", "--color-base-00"], "#000000" if dark else "#ffffff") or \
        OBSIDIAN_DEFAULTS[mode]["--background-primary"]
    # a theme may say "dark" while painting light: trust the pixels
    if C.is_dark(bg) != dark:
        dark = C.is_dark(bg)
        mode = "dark" if dark else "light"
        env = scope(vars_, mode)
    pick = lambda names, d=None: _first(env, names, bg) or d  # noqa: E731
    bg_alt = pick(["--background-secondary", "--background-primary-alt", "--color-base-05"], C.shift(bg, -0.03, dark))
    surface = pick(["--background-secondary-alt", "--background-modifier-form-field", "--interactive-normal",
                    "--color-base-20"], C.shift(bg, 0.06, dark))
    if C.distance(surface, bg) < 6:
        surface = C.shift(bg, 0.07, dark)
    fg = pick(["--text-normal", "--color-base-100"], "#dadada" if dark else "#222222")
    fg = C.ensure_contrast(fg, bg, 7.0)
    muted = pick(["--text-muted", "--color-base-70", "--text-faint"], C.mix(fg, bg, 0.4))
    muted = C.ensure_contrast(muted, bg, 3.6)
    border = pick(["--background-modifier-border", "--color-base-30", "--divider-color"], C.mix(bg, fg, 0.18))
    if C.contrast(border, bg) < 1.25:
        border = C.mix(bg, fg, 0.2)
    accent = pick(["--interactive-accent", "--color-accent", "--text-accent", "--accent"])
    if not accent:
        accent = to_hex("hsl(var(--accent-h), var(--accent-s), var(--accent-l))", env, bg) or "#8a5cf5"
    accent = C.ensure_contrast(accent, bg, 3.0)
    cands = [pick([n]) for n in ("--text-accent", "--link-color", "--h2-color", "--h1-color", "--color-pink",
                                  "--color-purple", "--color-cyan", "--color-orange")]
    cands = [x for x in cands if x]
    accent2 = max(cands, key=lambda x: (_hue_dist(x, accent) > 0.06, C.contrast(x, bg) >= 3, _hue_dist(x, accent)),
                  default=C.shift(accent, 0.2, dark))
    accent2 = C.ensure_contrast(accent2, bg, 3.0)
    cursor = pick(["--caret-color", "--cursor-color"], accent)
    sel = _first(env, ["--text-selection"], bg) or C.mix(bg, accent, 0.3)
    if C.contrast(fg, sel) < 4.5:
        sel = C.mix(bg, accent, 0.22)

    hue = lambda n, d: C.ensure_contrast(pick([n], d), bg, 3.0)  # noqa: E731
    defaults = OBSIDIAN_DEFAULTS[mode]
    red, green, yellow = hue("--color-red", defaults["--color-red"]), hue("--color-green", defaults["--color-green"]), \
        hue("--color-yellow", defaults["--color-yellow"])
    blue, magenta, cyan = hue("--color-blue", defaults["--color-blue"]), \
        hue("--color-purple", defaults["--color-purple"]), hue("--color-cyan", defaults["--color-cyan"])
    brighten = lambda h: C.shift(h, 0.08, dark)  # noqa: E731
    black = C.mix(bg, fg, 0.16) if dark else C.mix(fg, bg, 0.1)
    white = C.mix(fg, bg, 0.12) if dark else C.mix(bg, fg, 0.3)
    ansi = [black, red, green, yellow, blue, magenta, cyan, white,
            C.mix(bg, fg, 0.38) if dark else C.mix(fg, bg, 0.3), brighten(red), brighten(green), brighten(yellow),
            brighten(blue), brighten(magenta), brighten(cyan), fg if dark else C.mix(fg, "#000000", 0.4)]
    pal = Palette(name=name, variant=mode, bg=bg, bg_alt=bg_alt, surface=surface, border=border, fg=fg,
                  muted=muted, accent=accent, accent2=accent2, cursor=cursor, selection=sel, ansi=ansi)

    radius = _radius(css, env)
    fonts = {"ui": _font(env, ["--font-interface-theme", "--font-interface", "--font-default"]),
             "doc": _font(env, ["--font-text-theme", "--font-text"]),
             "mono": _font(env, ["--font-monospace-theme", "--font-monospace"]),
             "title": _font(env, ["--h1-font", "--inline-title-font", "--font-text-theme"])}
    return {"name": name, "mode": mode, "palette": pal.to_dict(), "radius": max(0, min(radius, 18)),
            "fonts": {k: v for k, v in fonts.items() if v}}


@lru_cache(maxsize=1)
def index() -> dict[str, dict[str, Any]]:
    """name -> derived info for every bundled Obsidian theme."""
    try:
        data = json.loads(INDEX.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {e["name"]: e for e in data.get("themes", []) if isinstance(e, dict) and "name" in e}


# Other names of a theme that a saved rice may use.
RENAMED = {"Cyberpunk 2077": "Cyberpunk"}


def theme_dir(name: str) -> Path | None:
    name = RENAMED.get(name, name)
    if name not in index():
        return None
    d = THEMES_DIR / index()[name]["dir"]
    return d if (d / "theme.css").is_file() else None


def theme_files(name: str) -> dict[str, str]:
    """Files to copy into a vault's .obsidian/themes/<name>/."""
    d = theme_dir(name)
    if d is None:
        return {}
    out = {}
    for fn in ("theme.css", "manifest.json", "LICENSE"):
        p = d / fn
        if p.is_file():
            out[fn] = p.read_text(encoding="utf-8")
    return out
