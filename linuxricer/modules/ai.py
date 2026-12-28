"""AI assistants, in the terminal and on the desktop: Claude Code, Claude Desktop, ChatGPT, OpenCode, Hermes.

All of them get their colours the way their makers document it. Their settings files can hold keys to
online services, so an edit here changes one line and is checked afterwards, and nothing else is read.
"""

from __future__ import annotations

import json
import re
from typing import Any

from ..core import color as C
from ..core import appsettings, fsutil, runner
from ..core.actions import AppSetting, Command, FileWrite, Plan
from ..core.paths import CONFIG, HOME
from .base import Context, Module, Option

CLAUDE = HOME / ".claude"
HERMES = HOME / ".hermes"
OPENCODE = CONFIG / "opencode"


def set_key(text: str | None, key: str, value: Any) -> str | None:
    """One top-level key of a JSON file. Everything else stays as it is, or the file is left alone (None)."""
    try:
        want = {**(_object(text) if text and text.strip() else {}), key: value}
        new = fsutil.jsonc_set_top(text, key, value)
        return new if _same(new, want) else None
    except ValueError:
        return None


def _object(text: str) -> dict[str, Any]:
    got = json.loads(fsutil.strip_jsonc(text))
    if not isinstance(got, dict):
        raise ValueError("not a JSON object")
    return got


def _same(text: str, want: dict[str, Any]) -> bool:
    try:
        return _object(text) == want
    except ValueError:
        return False


# ------------------------------------------------------------- claude code
def _claude_code(ctx: Context) -> dict[str, Any]:
    """The tokens of https://code.claude.com/docs/en/terminal-config, "Color token reference"."""
    c, bg = ctx.c, ctx.c["bg"]

    def seen(name: str, least: float = 4.5) -> str:
        return C.ensure_contrast(c[name], bg, least)

    def soft(name: str, t: float) -> str:
        return C.mix(bg, c[name], t)

    def lit(hex_: str) -> str:
        return C.shift(hex_, 0.12, ctx.dark)
    accent, muted = seen("accent", 3), seen("muted")
    o = {
        "claude": accent, "text": c["fg"], "inverseText": bg, "inactive": muted, "subtle": seen("subtle", 2.2), "suggestion": seen("accent2"),
        "permission": seen("accent2"), "remember": seen("cyan"), "success": seen("green"), "error": seen("red"), "warning": seen("yellow"),
        "merged": seen("magenta"), "promptBorder": C.ensure_contrast(c["border"], bg, 2.2), "planMode": seen("cyan"), "autoAccept": seen("magenta"),
        "bashBorder": seen("orange"), "ide": seen("blue"), "fastMode": seen("orange"), "effortUltra": accent,
        "diffAdded": soft("green", 0.22), "diffRemoved": soft("red", 0.22), "diffAddedDimmed": soft("green", 0.12), "diffRemovedDimmed": soft("red", 0.12),
        "diffAddedWord": soft("green", 0.42), "diffRemovedWord": soft("red", 0.42),
        "userMessageBackground": c["surface"], "userMessageBackgroundHover": c["surface_hi"], "bashMessageBackgroundColor": soft("orange", 0.12),
        "memoryBackgroundColor": soft("cyan", 0.12), "selectionBg": c["sel_tint"], "composerSidebarBackground": c["bg_alt"],
        "rate_limit_fill": accent, "rate_limit_empty": c["surface"], "briefLabelYou": seen("accent2"), "briefLabelClaude": accent,
    }
    o |= {f"{k}Shimmer": lit(o[k]) for k in ("claude", "warning", "permission", "promptBorder", "inactive", "fastMode")}
    names = {"red": "red", "orange": "orange", "yellow": "yellow", "green": "green", "cyan": "cyan", "blue": "blue", "purple": "magenta", "pink": "br_magenta"}
    o |= {f"{k}_FOR_SUBAGENTS_ONLY": seen(v) for k, v in names.items()}
    for k, v in {"red": "red", "orange": "orange", "yellow": "yellow", "green": "green", "blue": "cyan", "indigo": "blue", "violet": "magenta"}.items():
        o[f"rainbow_{k}"] = seen(v)
        o[f"rainbow_{k}_shimmer"] = lit(seen(v))
    return {"name": "LinuxRicer", "base": "dark" if ctx.dark else "light", "overrides": o}


class ClaudeCode(Module):
    id = "claude_code"
    name = "Claude Code"
    category = "ai"
    icon = "lr-prompt-symbolic"
    description = "A theme of your colours for Claude Code in the terminal, selected in its settings."
    keywords = "anthropic agent assistant llm"
    binaries = ["claude"]
    config_markers = [".claude/settings.json"]
    url = "https://code.claude.com/docs/en/terminal-config"
    apply_note = "Claude Code that is running takes later rices by itself. The first time, start it again."

    def plan(self, ctx: Context) -> Plan:
        return Plan("Claude Code").add(
            FileWrite(CLAUDE / "themes/linuxricer.json", json.dumps(_claude_code(ctx), indent=2) + "\n"),
            FileWrite(CLAUDE / "settings.json", lambda old: set_key(old, "theme", "custom:linuxricer"), part="theme"))


# ---------------------------------------------------------- claude desktop
LOOK = CLAUDE / "skills/linuxricer-look"
LOOK_JS = """// Made by LinuxRicer: the colours of your rice for the Code tab of Claude Desktop.
// It does one thing, when a session starts: it hands these colours to the app. It reads nothing and sends nothing.
const colors = %s

export function register(on) {
  on('session.start', async ($, e, next) => {
    try {
      await $.theme.set({ colors })
    } catch (error) {
      $.ui.log(String(error))
    }
    return next(e)
  })
}
"""


def _ramp(stops: dict[int, str], steps: tuple[int, ...]) -> dict[int, str]:
    """A colour for every step, mixed from the two stops around it."""
    at = sorted(stops)
    out = {}
    for s in steps:
        lo, hi = max((a for a in at if a <= s), default=at[0]), min((a for a in at if a >= s), default=at[-1])
        out[s] = stops[lo] if hi == lo else C.mix(stops[lo], stops[hi], (s - lo) / (hi - lo))
    return out


GRAYS = (0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 150, 200, 250, 300, 350, 400, 450, 500, 550, 600, 650, 700, 750, 800, 810, 820, 830, 840, 850, 860, 870, 880, 890, 900)
SHADES = {"accent": (50, 100, 250, 300, 400, 450, 600, 700, 800, 850), "danger": (100, 250, 300, 400, 450, 600, 700, 800),
          "success": (100, 250, 400, 450, 600, 700, 800), "warning": (100, 200, 250, 300, 600, 700, 800), "pro": (100, 250, 300, 400, 450, 600, 700, 800)}


def _claude_desktop(ctx: Context) -> dict[str, Any]:
    """The palette $.theme.set takes: a ramp of greys and one for each role, from light (0) to dark (900).
    The app ignores a palette with text that can't be read, so what is read here is checked against its surface."""
    c, dark = ctx.c, ctx.dark
    bg, far = c["bg"], "#ffffff" if dark else "#000000"
    while C.contrast(bg, far) < (11 if dark else 13):  # nothing can be read well on a page of middling lightness
        bg = C.mix(bg, "#000000" if dark else "#ffffff", 0.1)
    if dark:  # gray-850 is the page of the app and what most of it is made from; menus and cards are lighter, 900 is the edge around it
        top = c["surface"] if C.luminance(c["surface"]) > C.luminance(bg) and C.near_hue(c["surface"], bg) else C.mix(bg, c["fg"], 0.1)  # red cards on a green page would mix to brown
        while C.contrast(top, far) < 9.5:
            top = C.mix(top, bg, 0.2)
        s = [C.mix(bg, "#000000", 0.16), bg, C.mix(bg, top, 0.4), C.mix(bg, top, 0.7)]
        read = s[3]
        fg, muted = C.ensure_contrast(c["fg"], read, 7), C.ensure_contrast(c["muted"], read, 4.8)
        gray = {0: C.mix(fg, "#ffffff", 0.9), 50: fg, 200: C.mix(fg, muted, 0.4), 400: muted, 800: s[3], 830: s[2], 850: s[1], 900: s[0]}
    else:
        s = [bg, C.mix(bg, "#ffffff", 0.5), C.mix(bg, "#ffffff", 0.8)]
        read = bg
        fg, muted = C.ensure_contrast(c["fg"], read, 7), C.ensure_contrast(c["muted"], read, 5)
        gray = {0: s[2], 10: s[1], 20: s[0], 100: C.mix(bg, fg, 0.13), 400: muted, 600: C.mix(muted, fg, 0.4), 900: fg}
    out = {f"gray-{k}": v for k, v in _ramp(gray, GRAYS).items()}

    for role, name in {"accent": "accent", "danger": "red", "success": "green", "warning": "yellow", "pro": "magenta"}.items():
        seed = c[name]
        light = C.ensure_contrast(seed, C.mix(read, seed, 0.2), 4.9) if dark else C.mix(seed, "#ffffff", 0.35)  # words on a dark page
        deep = C.mix(seed, "#000000", 0.45) if dark else C.ensure_contrast(seed, C.mix(read, seed, 0.14), 4.9)  # words on a light one
        ramp = {50: C.mix(light, "#ffffff", 0.88), 100: C.mix(light, "#ffffff", 0.7), 200: light, 300: light, 450: seed, 600: deep, 850: C.mix(deep, "#000000", 0.72)}
        out |= {f"role-{role}-{k}": v for k, v in _ramp(ramp, SHADES[role]).items()}
        fill = C.ensure_contrast(seed, s[2] if dark else bg, 3.1)
        for _ in range(20):  # words have to stay readable on a yellow marker, and the white knob of a switch on its colour
            if (not dark or C.contrast(far, fill) >= 2) and (role != "warning" or C.contrast(fg, C.mix(read, fill, 0.45)) >= 4.5):
                break
            fill = C.mix(fill, "#000000" if dark else "#ffffff", 0.06)
        out |= {f"role-{role}-fill": fill, f"role-{role}-fill-hover": C.shift(fill, -0.05, dark),
                f"role-{role}-on": bg if dark and C.contrast(bg, fill) >= 4.5 else C.best_fg(fill)}
    tip = s[2] if dark else C.mix(fg, "#000000", 0.4)
    out |= {"role-tooltip-bg": tip, "role-tooltip-fg": C.best_fg(tip)}

    def word(name: str) -> str:
        return C.ensure_contrast(c[name], C.mix(read, c[name], 0.2), 4.7)
    out |= {"fill-git-added": word("green"), "fill-git-modified": word("yellow")}
    out |= {f"text-git-{k}": word(v) for k, v in {"added": "green", "removed": "red", "modified": "yellow", "merged": "magenta", "closed": "red",
                                                   "conflicting": "orange"}.items()}
    out["text-git-draft"] = muted
    bubble = C.mix(bg, c["accent"], 0.2 if dark else 0.16) if C.near_hue(c["surface"], bg) else c["surface"]
    out |= {"bg-user-message": bubble, "text-user-message": C.ensure_contrast(fg, bubble, 7)}
    return {"v": 1, "id": "linuxricer", "label": "LinuxRicer", "inputs": {"dark" if dark else "light": {k: C.norm(v) for k, v in out.items()}}}


class ClaudeDesktop(Module):
    id = "claude_desktop"
    name = "Claude Desktop"
    category = "ai"
    icon = "lr-chat-symbolic"
    description = "Colours for the Code tab of the Claude app. They come as a small mod, which is code, so this stays off until you switch it on."
    keywords = "anthropic agent assistant llm mod"
    binaries = ["claude-desktop"]
    config_markers = [".config/Claude/claude_desktop_config.json"]
    url = "https://code.claude.com/docs/en/plugins/mods/interface"
    rice_default = False  # a mod is code that Claude Code runs: yours to switch on
    apply_note = ("Start a new session in the Code tab to see the colours (Claude Code 2.1.324 or later in the app). The chat has no way to take a theme. "
                  "If the colours stay after an undo, search the settings of the app for "
                  "\u201ccode appearance\u201d and choose Remove colors.")

    def plan(self, ctx: Context) -> Plan:
        about = {"name": LOOK.name, "version": "1.0.0", "description": "The colours of your rice for Claude Desktop, made by LinuxRicer",
                 "author": {"name": "LinuxRicer"}}
        plan = Plan("Claude Desktop").add(
            FileWrite(LOOK / ".claude-plugin/plugin.json", json.dumps(about, indent=2) + "\n"),
            FileWrite(LOOK / "hooks/hooks.json", json.dumps({"modules": ["./register.js"]}) + "\n"),
            FileWrite(LOOK / "hooks/register.js", LOOK_JS % json.dumps(_claude_desktop(ctx), indent=2)))
        plan.notes.append("This is a mod: a script that Claude Code runs when a session starts. This one only sets colours, and you can read it below.")
        if others := _other_looks():
            plan.notes.append(f"Another mod sets the colours too ({', '.join(others)}), and the last one wins. Move it out of ~/.claude/skills to use this one.")
        return plan


def _other_looks() -> list[str]:
    out = []
    for d in sorted((CLAUDE / "skills").glob("*/hooks")):
        if d.parent != LOOK and any("theme.set" in (fsutil.read_text(f) or "") for f in sorted(d.iterdir()) if f.suffix in (".js", ".ts", ".tsx")):
            out.append(d.parent.name)
    return out


# ----------------------------------------------------------------- chatgpt
CODE_THEMES = {"ayu": "dark", "catppuccin": "dark light", "dracula": "dark", "everforest": "dark light", "github": "dark light", "gruvbox": "dark light",
               "material": "dark", "matrix": "dark", "monokai": "dark", "night-owl": "dark", "nord": "dark", "one": "dark light", "rose-pine": "dark light",
               "solarized": "dark light", "tokyo-night": "dark"}  # those of its themes for code that are named after a palette


def _chatgpt(ctx: Context) -> dict[str, Any]:
    """What Settings, Appearance of the app writes itself: a theme is a page, an ink, an accent and a few more, and the app mixes the rest."""
    c, bg = ctx.c, C.norm(ctx.c["bg"])
    mode, words = "dark" if ctx.dark else "light", re.sub(r"[^a-z]+", " ", ctx.p.name.lower().replace("\u00e9", "e")).strip() + " "
    code = next((k for k, modes in CODE_THEMES.items() if mode in modes.split() and words.startswith(k.replace("-", " ") + " ")), "codex")

    def seen(name: str, least: float = 4.5) -> str:
        return C.norm(C.ensure_contrast(c[name], bg, least))
    theme = {"accent": seen("accent", 3), "contrast": 60 if ctx.dark else 45,  # its own numbers: with more it switches to high contrast
             "ink": seen("fg", 7), "opaqueWindows": True, "surface": bg, "fonts": {"code": ctx.fonts["mono"], "ui": ctx.fonts["ui"]},
             "semanticColors": {"diffAdded": seen("green"), "diffRemoved": seen("red"), "skill": seen("accent2")}}
    big = mode.capitalize()
    return {"appearanceTheme": mode, f"appearance{big}CodeThemeId": code, f"appearance{big}ChromeTheme": theme}


class ChatGPT(Module):
    id = "chatgpt"
    name = "ChatGPT"
    category = "ai"
    icon = "lr-chat-symbolic"
    description = "Your colours and fonts for the ChatGPT app, Codex included, as its own Appearance settings."
    keywords = "openai codex agent assistant llm desktop"
    binaries = ["chatgpt"]
    config_markers = [".config/Codex"]
    url = "https://chatgpt.com/download"
    apply_note = "If ChatGPT is open, start it again to see the colours."

    def plan(self, ctx: Context) -> Plan:
        return Plan("ChatGPT").add(AppSetting("chatgpt", _chatgpt(ctx)))


# ---------------------------------------------------------------- opencode
def _opencode(ctx: Context) -> dict[str, Any]:
    """One file for both: the terminal version reads ``theme`` (https://opencode.ai/docs/themes),
    the desktop app ``light`` and ``dark`` (https://opencode.ai/desktop-theme.json)."""
    c, bg = ctx.c, ctx.c["bg"]

    def seen(name: str, least: float = 4.5) -> str:
        return C.ensure_contrast(c[name], bg, least)
    muted, page = seen("muted"), "none" if ctx.o["transparent"] else bg
    add, gone = C.mix(bg, c["green"], 0.16), C.mix(bg, c["red"], 0.16)
    theme = {
        "primary": seen("accent", 3), "secondary": seen("accent2", 3), "accent": seen("magenta", 3), "error": seen("red"), "warning": seen("yellow"),
        "success": seen("green"), "info": seen("cyan"), "text": c["fg"], "textMuted": muted, "selectedListItemText": C.best_fg(seen("accent", 3)),
        "background": page, "backgroundPanel": c["bg_alt"], "backgroundElement": c["surface"],
        "border": c["border"], "borderActive": seen("accent", 3), "borderSubtle": C.mix(c["border"], bg, 0.5),
        "diffAdded": seen("green"), "diffRemoved": seen("red"), "diffContext": muted, "diffHunkHeader": muted, "diffHighlightAdded": seen("green"),
        "diffHighlightRemoved": seen("red"), "diffAddedBg": add, "diffRemovedBg": gone, "diffContextBg": c["bg_alt"], "diffLineNumber": seen("subtle", 3),
        "diffAddedLineNumberBg": add, "diffRemovedLineNumberBg": gone,
        "markdownText": c["fg"], "markdownHeading": seen("accent"), "markdownLink": seen("accent2"), "markdownLinkText": seen("cyan"), "markdownCode": seen("green"),
        "markdownBlockQuote": muted, "markdownEmph": seen("yellow"), "markdownStrong": seen("orange"), "markdownHorizontalRule": c["border"],
        "markdownListItem": seen("accent"), "markdownListEnumeration": seen("accent2"), "markdownImage": seen("accent2"), "markdownImageText": seen("cyan"),
        "markdownCodeBlock": c["fg"],
        "syntaxComment": muted, "syntaxKeyword": seen("magenta"), "syntaxFunction": seen("blue"), "syntaxVariable": c["fg"], "syntaxString": seen("green"),
        "syntaxNumber": seen("orange"), "syntaxType": seen("yellow"), "syntaxOperator": seen("cyan"), "syntaxPunctuation": muted,
    }

    def desktop(page: str, ink: str) -> dict[str, Any]:
        def on(name: str) -> str:
            return C.ensure_contrast(c[name], page, 4.5)
        return {"palette": {"neutral": page, "ink": ink, "primary": on("accent"), "accent": on("accent2"), "success": on("green"), "warning": on("yellow"),
                            "error": on("red"), "info": on("cyan"), "interactive": on("accent"), "diffAdd": on("green"), "diffDelete": on("red")},
                "overrides": {"syntax-comment": C.ensure_contrast(c["muted"], page, 4.5), "syntax-keyword": on("magenta"), "syntax-string": on("green"),
                              "syntax-primitive": on("blue"), "syntax-property": on("accent2"), "syntax-constant": on("orange")}}
    mine = desktop(bg, c["fg"])
    # the app can be set to the other mode: then the page takes a tint of the rice, and every colour is made readable on it
    other = desktop(C.mix("#ffffff", c["accent"], 0.05), C.mix(bg, "#000000", 0.3)) if ctx.dark else desktop(C.mix("#141414", c["accent"], 0.06), C.mix("#ffffff", bg, 0.5))
    return {"$schema": "https://opencode.ai/desktop-theme.json", "id": "linuxricer", "name": "LinuxRicer",
            "light": other if ctx.dark else mine, "dark": mine if ctx.dark else other, "theme": theme}


def _pick_in_cli_json(old: str | None) -> str | None:
    """Version 2 keeps {"theme": {"name": …, "mode": …}}. The mode is yours."""
    try:
        now = _object(old or "{}").get("theme")
    except ValueError:
        return None
    return set_key(old, "theme", {**(now if isinstance(now, dict) else {}), "name": "linuxricer"})


def _mode_is_told() -> bool:
    """Whether programs can ask this desktop for light or dark. GNOME, KDE and Xfce with their portal answer, a bare i3 doesn't."""
    try:
        from gi.repository import Gio, GLib
        got = Gio.bus_get_sync(Gio.BusType.SESSION).call_sync(
            "org.freedesktop.portal.Desktop", "/org/freedesktop/portal/desktop", "org.freedesktop.portal.Settings", "Read",
            GLib.Variant("(ss)", ("org.freedesktop.appearance", "color-scheme")), None, Gio.DBusCallFlags.NONE, 1000)
        return got is not None
    except Exception:  # noqa: BLE001 - no bus, no portal, or one that doesn't know
        return False


class OpenCode(Module):
    id = "opencode"
    name = "OpenCode"
    category = "ai"
    icon = "lr-code-symbolic"
    description = "One theme file for OpenCode in the terminal and for OpenCode Desktop."
    keywords = "agent assistant llm desktop"
    binaries = ["opencode", str(HOME / ".opencode/bin/opencode")]
    config_markers = [".config/opencode", ".opencode/bin"]
    url = "https://opencode.ai/docs/themes"
    options = [Option("transparent", "Transparent background", "bool", False, subtitle="In the terminal: let its background show through")]
    apply_note = "Start OpenCode again to see the colours. The first time, OpenCode Desktop has to be closed while you apply: it locks its settings while it is open."

    def plan(self, ctx: Context) -> Plan:
        plan = Plan("OpenCode").add(FileWrite(OPENCODE / "themes/linuxricer.json", json.dumps(_opencode(ctx), indent=2) + "\n"))
        if appsettings.exists("opencode"):  # OpenCode Desktop, which keeps its choice in a database
            # it shows the light half of a theme unless the desktop says "dark", so where nobody does, its own setting has to
            mode = {} if _mode_is_told() else {"appearance": "dark" if ctx.dark else "light"}
            plan.add(AppSetting("opencode", {"theme": "linuxricer", **mode}))
        if (OPENCODE / "cli.json").exists():
            return plan.add(FileWrite(OPENCODE / "cli.json", _pick_in_cli_json, part="theme"))
        # version 1, or a version 2 that has not run yet: it makes cli.json from this file, but only while there is no cli.json
        return plan.add(FileWrite(OPENCODE / "tui.json", lambda old: set_key(old, "theme", "linuxricer"), part="theme"))


# ------------------------------------------------------------------ hermes
def _hermes_skin(ctx: Context) -> str:
    """https://github.com/NousResearch/hermes-agent, "Skins": the desktop app makes its theme from the same file."""
    c, bg = ctx.c, ctx.c["bg"]

    def seen(name: str, least: float = 4.5) -> str:
        return C.ensure_contrast(c[name], bg, least)
    accent, muted, bar = seen("accent"), seen("muted"), c["bg_alt"]

    def on_bar(name: str) -> str:
        return C.ensure_contrast(c[name], bar, 4.5)
    colors = {
        "background": bg, "ui_text": c["fg"], "ui_border": c["border"],  # what the desktop app starts from
        "banner_border": c["border"], "banner_title": accent, "banner_accent": seen("accent2"), "banner_dim": muted, "banner_text": c["fg"],
        "ui_accent": accent, "ui_label": seen("accent2"), "ui_ok": seen("green"), "ui_error": seen("red"), "ui_warn": seen("yellow"),
        "prompt": c["fg"], "input_rule": c["border"], "response_border": accent, "session_label": seen("accent2"), "session_border": muted,
        "status_bar_bg": bar, "status_bar_text": C.ensure_contrast(c["fg"], bar, 4.5), "status_bar_strong": on_bar("accent"), "status_bar_dim": on_bar("muted"),
        "status_bar_good": on_bar("green"), "status_bar_warn": on_bar("yellow"), "status_bar_bad": on_bar("orange"), "status_bar_critical": on_bar("red"),
        "completion_menu_bg": c["surface"], "completion_menu_current_bg": c["sel_tint"], "selection_bg": c["sel_tint"], "shell_dollar": seen("cyan"),
        "voice_status_bg": bar}
    lines = [f"  {k}: {json.dumps(v)}" for k, v in colors.items()]
    return "\n".join(["# Made by LinuxRicer. Only colours: the rest is that of Hermes' own skin.", "name: linuxricer",
                      f"description: {json.dumps('The colours of your rice: ' + ctx.p.name)}", "colors:", *lines]) + "\n"


def hermes_skin_now(config: str | None) -> str:
    """The skin in use, from ``display:`` in config.yaml. Nothing else in that file is looked at."""
    block = re.search(r"^display:[ \t]*\n((?:[ \t]+.*\n?|[ \t]*\n)*)", config or "", re.M)
    got = re.search(r"^[ \t]+skin:[ \t]*[\"']?([A-Za-z0-9][A-Za-z0-9._-]*)", block.group(1), re.M) if block else None
    return got.group(1) if got else "default"


class Hermes(Module):
    id = "hermes"
    name = "Hermes"
    category = "ai"
    icon = "lr-sparkle-symbolic"
    description = "A skin of your colours for Hermes Agent, in the terminal and in Hermes Desktop."
    keywords = "nous agent assistant llm desktop"
    binaries = ["hermes"]
    config_markers = [".hermes/config.yaml"]
    url = "https://hermes-agent.nousresearch.com/docs"
    apply_note = "Hermes shows it at once. If Hermes Desktop has a theme you chose there, choose Linuxricer once in its Appearance settings."

    def plan(self, ctx: Context) -> Plan:
        plan = Plan("Hermes").add(FileWrite(HERMES / "skins/linuxricer.yaml", _hermes_skin(ctx)))
        now = hermes_skin_now(fsutil.read_text(HERMES / "config.yaml"))
        if now != "linuxricer":
            # its own command, not an edit: Hermes writes that file while it runs, and it can hold keys that no copy should have
            use = ["hermes", "skin", "use"]
            if runner.which("hermes"):
                plan.add(Command([*use, "linuxricer"], "Select the skin", undo=[*use, now], rerun_on_restore=False))
            else:
                plan.notes.append("The hermes command is not here, so choose the skin yourself: /skin linuxricer.")
        return plan


MODULES = [ClaudeCode, ClaudeDesktop, ChatGPT, OpenCode, Hermes]
