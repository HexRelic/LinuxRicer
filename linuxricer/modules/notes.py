"""Note apps: Joplin (userchrome.css + userstyle.css) and mdpad.

Joplin uses the Starfield Joplin stylesheets as the template: every rule is kept,
only the --sf-* colour tokens (and the few literal fallbacks next to them) are
rewritten from the rice palette. Starfield palettes get the files unchanged.

mdpad loads themes from ~/.local/share/mdpad/themes/<id>.css, each declaring
:root[data-theme="<id>"]; LinuxRicer writes 'linuxricer.css' with the variables
of mdpad's own theme contract and selects it. Catppuccin Macchiato gets its
hand-made port, Starfield the themes mdpad ships with.
"""

from __future__ import annotations

import json
import re

from ..core import color as C
from ..core import ports
from ..core.actions import FileWrite, GSet, Plan
from ..core.desktop import gv
from ..core.paths import CONFIG, DATA, HOME, TEMPLATES
from ..core import env as E
from .base import Context, Detection, Module, Option, official_option

JOPLIN_DIRS = [CONFIG / "joplin-desktop", HOME / ".var/app/net.cozic.joplin_desktop/config/joplin-desktop"]


def _rgb(h: str) -> str:
    return ", ".join(str(x) for x in C.to_rgb(h))


def joplin_css(c: dict[str, str], dark: bool) -> dict[str, str]:
    tokens = {
        # the void is the recessed backdrop: darker than the lit panel in both modes
        "void": c["bg_deep"] if dark else C.mix(c["bg_alt"], c["fg"], 0.05), "card": c["bg_alt"], "panel": c["bg"], "well": c["surface"], "line": c["border"],
        "ring": c["line_hot"], "text": c["fg"], "dim": C.mix(c["fg"], c["muted"], 0.45), "faint": c["muted"],
        "accent": c["accent"], "accent-deep": C.ensure_contrast(c["accent"], c["bg"], 4.5),
        "on-accent": c["accent_fg"], "gold": c["accent2"], "navy": c["sel_tint"], "crimson": c["red"],
        "blue": C.ensure_contrast(c["blue"], c["bg"], 4.5), "green": C.ensure_contrast(c["green"], c["bg"], 4.5),
        "cyan": C.ensure_contrast(c["cyan"], c["bg"], 4.5), "plum": C.ensure_contrast(c["magenta"], c["bg"], 4.5),
    }
    literal = {  # rgba()/hex literals the Starfield files spell out next to the tokens
        "30, 34, 38": _rgb(c["bg"]), "46, 78, 126": _rgb(c["sel_tint"]), "217, 179, 106": _rgb(c["accent2"]),
        "232, 114, 42": _rgb(c["accent"]), "178, 58, 47": _rgb(c["red"]),
    }
    out = {}
    for name in ("userchrome.css", "userstyle.css"):
        css = (TEMPLATES / "joplin-starfield" / name).read_text(encoding="utf-8")
        css = re.sub(r"(--sf-([a-z-]+)\s*:\s*)#[0-9A-Fa-f]{6}",
                     lambda m: m.group(1) + tokens.get(m.group(2), m.group(0)[len(m.group(1)):]), css)
        for old, new in literal.items():
            css = css.replace(f"rgba({old},", f"rgba({new},")
        css = re.sub(r"#14171a\b", tokens["void"], css, flags=re.I)
        css = re.sub(r"#eceae5\b", tokens["text"], css, flags=re.I)
        out[name] = (f"/* LinuxRicer: Starfield for Joplin, recoloured with your palette. Only colour tokens differ. */\n"
                     + css)
    return out


class Joplin(Module):
    id = "joplin"
    name = "Joplin"
    category = "editors"
    icon = "lr-note-symbolic"
    description = ("Restyles the Joplin app and its note viewer (userchrome.css and userstyle.css) and switches "
                   "Joplin to its matching light or dark base theme.")
    binaries = ["joplin-desktop", "joplin"]
    flatpaks = ["net.cozic.joplin_desktop"]
    options = [Option("base", "Set Joplin's base theme to match", "bool", True,
                      subtitle="The stylesheets are designed on top of Joplin's Dark (or Light) theme"),
               official_option()]
    apply_note = "Restart Joplin to load the new stylesheets (close it first: Joplin rewrites its settings on exit)."
    restart = {"joplin": "Joplin", "joplin-desktop": "Joplin", "@joplinapp-desktop": "Joplin"}

    def detect(self, env: E.Environment) -> Detection:
        d = super().detect(env)
        if not d.installed and any(p.is_dir() for p in JOPLIN_DIRS):
            d.installed, d.sources = True, ["config"]
        return d

    def plan(self, ctx: Context) -> Plan:
        plan = Plan("Joplin")
        fam = ports.family(ctx.p)
        if ctx.o["official"] and fam and fam[0] == "starfield":
            files = {n: (TEMPLATES / "joplin-starfield" / n).read_text(encoding="utf-8")
                     for n in ("userchrome.css", "userstyle.css")}
        else:
            files = joplin_css(ctx.c, ctx.dark)
        dirs = [d for d in JOPLIN_DIRS if d.is_dir()] or [JOPLIN_DIRS[0]]
        for d in dirs:
            for n, text in files.items():
                plan.add(FileWrite(d / n, text))
            if ctx.o["base"]:
                def edit(old, dark=ctx.dark):
                    try:
                        data = json.loads(old) if old and old.strip() else {}
                    except ValueError:
                        return old
                    data["theme"] = 2 if dark else 1  # Joplin: 1 = Light, 2 = Dark
                    data["themeAutoDetect"] = False
                    return json.dumps(data, indent=2)
                plan.add(FileWrite(d / "settings.json", edit))
        return plan


# ------------------------------------------------------------------- mdpad
MDPAD_THEMES = DATA / "mdpad/themes"


def mdpad_css(ctx: Context, theme_id: str = "linuxricer") -> str:
    c, f, dark = ctx.c, ctx.fonts, ctx.dark
    r = int(ctx.style.get("radius", 10))
    t = lambda h: C.ensure_contrast(h, c["bg"], 4.5)  # noqa: E731
    v = {
        "background-primary": c["bg"], "background-primary-alt": c["bg_deep"] if dark else c["bg_alt"],
        "background-secondary": c["bg_alt"], "background-modifier-border": c["border"],
        "background-modifier-hover": c["surface"], "background-modifier-error": C.mix(c["bg"], c["red"], 0.18),
        "text-normal": c["fg"], "text-muted": C.mix(c["fg"], c["muted"], 0.45), "text-faint": c["muted"],
        "text-accent": t(c["accent"]), "text-accent-hover": t(C.shift(c["accent"], 0.08, dark)),
        "text-selection": c["fg"], "text-highlight-bg": C.mix(c["bg"], c["yellow"], 0.35), "text-error": t(c["red"]),
        "h1-color": t(c["accent"]), "h2-color": t(c["orange"]), "h3-color": t(c["yellow"]), "h4-color": t(c["green"]),
        "h5-color": t(c["blue"]), "h6-color": t(c["accent2"]),
        "link-color": t(c["blue"]), "link-color-hover": t(C.shift(c["blue"], 0.1, dark)),
        "link-external-color": t(c["accent2"]),
        "code-background": c["bg_alt"], "code-normal": c["fg"], "code-comment": c["muted"],
        "code-keyword": t(c["magenta"]), "code-string": t(c["green"]), "code-function": t(c["blue"]),
        "code-property": t(c["cyan"]), "code-value": t(c["orange"]), "code-operator": t(c["cyan"]),
        "table-header-background": c["surface"], "table-row-alt-background": c["bg_alt"],
        "table-border-color": c["border"], "table-text-color": c["fg"],
        "blockquote-border-color": c["accent"], "blockquote-background": c["bg_alt"], "hr-color": c["border"],
        "checkbox-color": c["muted"], "checkbox-color-checked": t(c["green"]),
        "callout-note": t(c["blue"]), "callout-tip": t(c["cyan"]), "callout-info": t(c["cyan"]),
        "callout-warning": t(c["yellow"]), "callout-danger": t(c["red"]), "callout-success": t(c["green"]),
        "callout-question": t(c["accent"]), "callout-quote": c["muted"], "callout-bug": t(c["red"]),
        "callout-example": t(c["magenta"]),
        "ribbon-navy": c["blue"], "ribbon-gold": c["yellow"], "ribbon-orange": c["orange"], "ribbon-crimson": c["red"],
        "ribbon-navy-hi": C.shift(c["blue"], 0.1, dark), "ribbon-gold-hi": C.shift(c["yellow"], 0.1, dark),
        "ribbon-on-dark": C.best_fg(c["blue"], "#ffffff", c["bg_deep"]),
        "ribbon-on-light": C.best_fg(c["yellow"], "#ffffff", c["bg_deep"]),
        "cursor-color": c["cursor"], "active-line-background": C.raised(c["bg"], c["surface"], c["fg"], 0.5),
        "selection-background": c["sel_tint"], "scrollbar-thumb-bg": c["border"],
        "scrollbar-active-thumb-bg": c["line_hot"],
    }
    fixed = {"h1-size": "2.074em", "h2-size": "1.728em", "h3-size": "1.440em", "h4-size": "1.200em",
             "h5-size": "1.000em", "h6-size": "0.940em", "h1-weight": "700", "h2-weight": "650", "h3-weight": "600",
             "h4-weight": "600", "h5-weight": "600", "h6-weight": "650", "callout-border-opacity": "0.12",
             "callout-radius": f"{r}px", "radius-s": f"{max(2, r // 2)}px", "radius-m": f"{r}px",
             "radius-l": f"{r + 4}px", "line-height-normal": "1.65", "line-width": "68ch",
             "font-text-size": f"{max(13, int(f['doc_size']) + 4)}px",
             "font-text": f'"{f["doc"]}", "Inter", "Cantarell", system-ui, sans-serif',
             "font-monospace": f'"{f["mono"]}", "JetBrains Mono", ui-monospace, monospace'}
    lines = [f"/* LinuxRicer theme for mdpad ({ctx.p.name}). Generated locally from your palette. */",
             f':root[data-theme="{theme_id}"] {{', f"  color-scheme: {'dark' if dark else 'light'};"]
    lines += [f"  --{k}: {val};" for k, val in {**v, **fixed}.items()]
    return "\n".join(lines) + "\n}\n"


class Mdpad(Module):
    id = "mdpad"
    name = "mdpad"
    category = "editors"
    icon = "lr-text-symbolic"
    description = ("Installs a 'linuxricer' theme for the mdpad Markdown editor (its window chrome follows the "
                   "theme automatically) and selects it.")
    binaries = ["mdpad"]
    options = [official_option(),
               Option("export", "Also export the theme for mdpad on Android", "bool", False,
                      subtitle="Writes linuxricer.css to LinuxRicer's export folder; copy it to "
                               "Documents/mdpad/themes on the phone")]
    apply_note = "mdpad picks the theme up on its next start, or via Menu → Rescan themes and plugins."

    def plan(self, ctx: Context) -> Plan:
        from ..core.paths import EXPORT_DIR
        plan = Plan("mdpad")
        fam = ports.family(ctx.p)
        theme_id, css = "linuxricer", None
        if ctx.o["official"] and fam:
            if fam == ("starfield", "void"):
                theme_id = "starfield"
            elif fam == ("starfield", "bone"):
                theme_id = "starfield-light"
            elif ports.path(ctx.p, "mdpad"):
                theme_id = ports.path(ctx.p, "mdpad").stem
                css = re.sub(r"(--selection-background:) *#\w{6}", rf"\1 {ctx.c['sel_tint']}", ports.text(ctx.p, "mdpad"))  # one you can see
        if theme_id == "linuxricer":
            css = mdpad_css(ctx)
        if css is not None:
            plan.add(FileWrite(MDPAD_THEMES / f"{theme_id}.css", css))
            if ctx.o["export"]:
                plan.add(FileWrite(EXPORT_DIR / "mdpad" / f"{theme_id}.css", css))
                plan.notes.append(f"Android: copy {EXPORT_DIR / 'mdpad' / (theme_id + '.css')} to Documents/mdpad/themes.")
        if E.has_key("org.mdpad.Mdpad", "theme"):
            plan.add(GSet("org.mdpad.Mdpad", "theme", gv(theme_id)))
        else:
            def edit(old, tid=theme_id):
                try:
                    data = json.loads(old) if old and old.strip() else {}
                except ValueError:
                    return old
                data["theme"] = tid
                return json.dumps(data, indent=2)
            plan.add(FileWrite(CONFIG / "mdpad/settings.json", edit))
        return plan


MODULES = [Joplin, Mdpad]
