"""Editors and note apps: Vim, Neovim, VS Code/VSCodium, GtkSourceView editors, Obsidian, Zed."""

from __future__ import annotations

import json
import os
import re
import unicodedata
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

from ..core import color as C
from ..core import fsutil, ports, refresh, runner
from ..core.actions import FileWrite, GSet, Plan
from ..core import env as E
from ..core.desktop import font_str, gv
from ..core.palette import Palette
from ..core.paths import CONFIG, DATA, HOME
from ..core.state import DRAWN
from .base import Context, Detection, Module, Option, official_option
from .cli import letters
from .drawn import css as drawn_css

# group: (fg, bg, attrs)
HL: dict[str, tuple[str | None, str | None, str]] = {
    "Normal": ("fg", "bg", ""), "NormalFloat": ("fg", "bg_alt", ""), "FloatBorder": ("border", "bg_alt", ""),
    "Comment": ("muted", None, "italic"), "Constant": ("orange", None, ""), "String": ("green", None, ""),
    "Character": ("green", None, ""), "Number": ("orange", None, ""), "Boolean": ("orange", None, ""),
    "Float": ("orange", None, ""), "Identifier": ("fg", None, ""), "Function": ("blue", None, ""),
    "Statement": ("magenta", None, ""), "Conditional": ("magenta", None, ""), "Repeat": ("magenta", None, ""),
    "Label": ("accent2", None, ""), "Operator": ("cyan", None, ""), "Keyword": ("magenta", None, ""),
    "Exception": ("red", None, ""), "PreProc": ("accent2", None, ""), "Include": ("magenta", None, ""),
    "Define": ("magenta", None, ""), "Macro": ("accent2", None, ""), "Type": ("yellow", None, ""),
    "StorageClass": ("yellow", None, ""), "Structure": ("yellow", None, ""), "Typedef": ("yellow", None, ""),
    "Special": ("accent", None, ""), "SpecialChar": ("accent", None, ""), "Tag": ("accent", None, ""),
    "Delimiter": ("muted", None, ""), "Underlined": ("accent2", None, "underline"), "Error": ("red", None, "bold"),
    "Todo": ("bg", "yellow", "bold"), "LineNr": ("subtle", None, ""), "CursorLineNr": ("accent", None, "bold"),
    "CursorLine": (None, "surface", ""), "CursorColumn": (None, "surface", ""), "ColorColumn": (None, "bg_alt", ""),
    "SignColumn": ("muted", None, ""), "Folded": ("muted", "bg_alt", ""), "FoldColumn": ("muted", None, ""),
    "Visual": ("sel_fg", "selection", ""), "Search": ("bg", "yellow", ""), "IncSearch": ("bg", "accent", ""),
    "CurSearch": ("bg", "accent", "bold"), "MatchParen": ("accent", "surface", "bold"),
    "Pmenu": ("fg", "bg_alt", ""), "PmenuSel": ("accent_fg", "accent", "bold"), "PmenuSbar": (None, "surface", ""),
    "PmenuThumb": (None, "border", ""), "StatusLine": ("fg", "surface", ""), "StatusLineNC": ("muted", "bg_alt", ""),
    "TabLine": ("muted", "bg_alt", ""), "TabLineSel": ("accent_fg", "accent", "bold"), "TabLineFill": (None, "bg_alt", ""),
    "VertSplit": ("border", None, ""), "WinSeparator": ("border", None, ""), "NonText": ("subtle", None, ""),
    "SpecialKey": ("subtle", None, ""), "Whitespace": ("subtle", None, ""), "EndOfBuffer": ("bg", None, ""),
    "Title": ("accent", None, "bold"), "Directory": ("accent", None, ""), "Question": ("accent2", None, ""),
    "MoreMsg": ("accent2", None, ""), "ModeMsg": ("fg", None, "bold"), "WarningMsg": ("yellow", None, ""),
    "ErrorMsg": ("red", None, "bold"), "WildMenu": ("accent_fg", "accent", ""), "Cursor": ("bg", "cursor", ""),
    "DiffAdd": ("green", None, ""), "DiffChange": ("yellow", None, ""), "DiffDelete": ("red", None, ""),
    "DiffText": ("bg", "yellow", ""), "SpellBad": ("red", None, "undercurl"), "SpellCap": ("yellow", None, "undercurl"),
    "QuickFixLine": (None, "surface", "bold"),
}

NVIM_EXTRA: dict[str, tuple[str | None, str | None, str]] = {
    "@comment": ("muted", None, "italic"), "@string": ("green", None, ""), "@number": ("orange", None, ""),
    "@boolean": ("orange", None, ""), "@constant": ("orange", None, ""), "@constant.builtin": ("orange", None, ""),
    "@function": ("blue", None, ""), "@function.builtin": ("cyan", None, ""), "@function.call": ("blue", None, ""),
    "@function.method": ("blue", None, ""), "@keyword": ("magenta", None, ""), "@keyword.function": ("magenta", None, ""),
    "@keyword.return": ("magenta", None, "bold"), "@type": ("yellow", None, ""), "@type.builtin": ("yellow", None, "italic"),
    "@variable": ("fg", None, ""), "@variable.builtin": ("red", None, "italic"), "@variable.parameter": ("red", None, "italic"),
    "@variable.member": ("accent2", None, ""), "@property": ("accent2", None, ""), "@operator": ("cyan", None, ""),
    "@punctuation": ("muted", None, ""), "@tag": ("accent", None, ""), "@tag.attribute": ("yellow", None, ""),
    "@markup.heading": ("accent", None, "bold"), "@markup.link": ("accent2", None, "underline"),
    "@markup.raw": ("green", None, ""), "@module": ("yellow", None, ""),
    "DiagnosticError": ("red", None, ""), "DiagnosticWarn": ("yellow", None, ""), "DiagnosticInfo": ("blue", None, ""),
    "DiagnosticHint": ("cyan", None, ""), "DiagnosticUnderlineError": ("red", None, "undercurl"),
    "DiagnosticUnderlineWarn": ("yellow", None, "undercurl"), "LspReferenceText": (None, "surface", ""),
    "GitSignsAdd": ("green", None, ""), "GitSignsChange": ("yellow", None, ""), "GitSignsDelete": ("red", None, ""),
    "TelescopeBorder": ("border", "bg_alt", ""), "TelescopeNormal": ("fg", "bg_alt", ""),
    "TelescopeSelection": ("fg", "sel_tint", "bold"), "TelescopePromptPrefix": ("accent", None, ""),
    "TelescopeMatching": ("accent", None, "bold"), "NvimTreeNormal": ("fg", "bg_alt", ""),
    "NvimTreeFolderName": ("accent", None, ""), "NvimTreeOpenedFolderName": ("accent", None, "bold"),
    "NeoTreeNormal": ("fg", "bg_alt", ""), "NeoTreeDirectoryName": ("accent", None, ""),
    "WhichKey": ("accent", None, ""), "WhichKeyDesc": ("fg", None, ""), "WhichKeyGroup": ("accent2", None, ""),
    "IndentBlanklineChar": ("border", None, ""), "IblIndent": ("border", None, ""), "IblScope": ("accent", None, ""),
    "CmpItemAbbrMatch": ("accent", None, "bold"), "CmpItemKind": ("accent2", None, ""),
    "MiniStatuslineModeNormal": ("accent_fg", "accent", "bold"), "SnacksDashboardHeader": ("accent", None, ""),
}

TRANSPARENT = Option("transparent", "Transparent background", "bool", False,
                     subtitle="Let the terminal background show through")


def _vim_colors(ctx: Context) -> str:
    c = ctx.c
    out = [f'" LinuxRicer colorscheme ({ctx.p.name})', "hi clear", 'if exists("syntax_on") | syntax reset | endif',
           f"set background={'dark' if ctx.dark else 'light'}", "let g:colors_name = 'linuxricer'", ""]
    for g, (fg, bg, attr) in HL.items():
        if ctx.o.get("transparent") and g in ("Normal", "SignColumn", "EndOfBuffer", "LineNr"):
            bg = None
        parts = [f"hi {g}"]
        parts.append(f"guifg={c[fg]}" if fg else "guifg=NONE")
        parts.append(f"guibg={c[bg]}" if bg else "guibg=NONE")
        parts.append(f"gui={attr or 'NONE'}")
        parts.append(f"cterm={attr or 'NONE'}")
        out.append(" ".join(parts))
    ansi = ctx.p.ansi
    out.append("let g:terminal_ansi_colors = [" + ", ".join(f"'{x}'" for x in ansi) + "]")
    return "\n".join(out) + "\n"


def _nvim_colors(ctx: Context) -> str:
    c = ctx.c
    lines = [f"-- LinuxRicer colorscheme ({ctx.p.name})", "vim.cmd('hi clear')",
             "if vim.fn.exists('syntax_on') == 1 then vim.cmd('syntax reset') end",
             f"vim.o.background = '{'dark' if ctx.dark else 'light'}'", "vim.o.termguicolors = true",
             "vim.g.colors_name = 'linuxricer'", "local hl = function(n, o) vim.api.nvim_set_hl(0, n, o) end"]
    for g, (fg, bg, attr) in {**HL, **NVIM_EXTRA}.items():
        if ctx.o.get("transparent") and g in ("Normal", "NormalFloat", "SignColumn", "EndOfBuffer", "LineNr",
                                              "NvimTreeNormal", "NeoTreeNormal", "TelescopeNormal"):
            bg = None
        o = []
        if fg:
            o.append(f"fg = '{c[fg]}'")
        if bg:
            o.append(f"bg = '{c[bg]}'")
        for a in filter(None, attr.split(",")):
            o.append(f"{a} = true")
            if a == "undercurl" and fg:
                o.append(f"sp = '{c[fg]}'")
        lines.append(f"hl('{g}', {{ {', '.join(o)} }})")
    for i, x in enumerate(ctx.p.ansi):
        lines.append(f"vim.g.terminal_color_{i} = '{x}'")
    return "\n".join(lines) + "\n"


def _cterm(c: dict[str, str], hex_: str) -> int:
    """Nearest of the 16 ANSI slots, for airline/lightline's cterm fallbacks."""
    return C.nearest_index(hex_, [c[f"color{i}"] for i in range(16)])


def _statusline_modes(c: dict[str, str]) -> dict[str, str]:
    return {"normal": c["accent"], "insert": c["green"], "visual": c["magenta"], "replace": c["red"],
            "command": c["yellow"], "terminal": c["cyan"]}


def _airline_theme(ctx: Context, name: str) -> str:
    """vim-airline theme from the palette: each mode lights section A in its colour."""
    c = ctx.c
    ink = c["bg_deep"] if ctx.dark else c["bg"]

    def tri(fg: str, bg: str) -> str:
        return f"['{fg}', '{bg}', {_cterm(c, fg)}, {_cterm(c, bg)}]"
    lines = [f"\" LinuxRicer vim-airline theme ({ctx.p.name}). Generated locally.",
             f"let g:airline#themes#{name}#palette = {{}}"]
    s2 = tri(c["fg"], c["surface"])
    s3 = tri(c["muted"], c["bg_alt"])
    for mode, col in _statusline_modes(c).items():
        if mode == "command":
            continue
        lines += [f"let s:{mode}_a = {tri(ink, col)}",
                  f"let g:airline#themes#{name}#palette.{mode} = airline#themes#generate_color_map(s:{mode}_a, {s2}, {s3})",
                  f"let g:airline#themes#{name}#palette.{mode}_modified = {{ 'airline_c': ['{c['yellow']}', '{c['bg_alt']}', "
                  f"{_cterm(c, c['yellow'])}, {_cterm(c, c['bg_alt'])}, ''] }}"]
    off = tri(c["muted"], c["bg_alt"])
    lines += [f"let g:airline#themes#{name}#palette.inactive = airline#themes#generate_color_map({off}, {off}, {off})",
              f"let g:airline#themes#{name}#palette.accents = {{ 'red': ['{c['red']}', '', {_cterm(c, c['red'])}, ''] }}"]
    return "\n".join(lines) + "\n"


def _lightline_theme(ctx: Context, name: str) -> str:
    c = ctx.c
    ink = c["bg_deep"] if ctx.dark else c["bg"]

    def pair(fg: str, bg: str) -> str:
        return f"['{fg}', '{bg}', {_cterm(c, fg)}, {_cterm(c, bg)}]"
    m = _statusline_modes(c)
    lines = [f"\" LinuxRicer lightline colorscheme ({ctx.p.name}). Generated locally.", "let s:p = {}"]
    for mode in ("normal", "insert", "visual", "replace", "command", "terminal"):
        lines.append(f"let s:p.{mode} = {{ 'left': [{pair(ink, m[mode])}, {pair(c['fg'], c['surface'])}], "
                     f"'middle': [{pair(c['muted'], c['bg_alt'])}], 'right': [{pair(ink, m[mode])}, {pair(c['fg'], c['surface'])}] }}")
    lines += [f"let s:p.inactive = {{ 'left': [{pair(c['muted'], c['bg_alt'])}], 'middle': [{pair(c['muted'], c['bg_alt'])}], "
              f"'right': [{pair(c['muted'], c['bg_alt'])}] }}",
              f"let s:p.tabline = {{ 'left': [{pair(c['muted'], c['surface'])}], 'tabsel': [{pair(ink, c['accent'])}], "
              f"'middle': [{pair(c['muted'], c['bg_alt'])}], 'right': [{pair(c['fg'], c['surface'])}] }}",
              f"let s:p.normal.error = [{pair(ink, c['red'])}]", f"let s:p.normal.warning = [{pair(ink, c['yellow'])}]",
              f"let g:lightline#colorscheme#{name}#palette = lightline#colorscheme#flatten(s:p)"]
    return "\n".join(lines) + "\n"


def _statusline_files(ctx: Context, base: Path) -> tuple[list[FileWrite], str]:
    """airline + lightline themes for the colorscheme in use, and the lines that select them.
    The settings sit at the end of your vimrc/init, so they win over earlier ones; the
    VimEnter hook covers setups that pick a theme from a plugin manager's config."""
    official = ctx.o.get("official")
    files: list[FileWrite] = []
    air_name = official and ports.airline_name(ctx.p)  # shipped in the family's runtime tree
    if not air_name:
        air_name = "linuxricer"
        files.append(FileWrite(base / "autoload/airline/themes/linuxricer.vim", _airline_theme(ctx, "linuxricer")))
    ll_name = official and ports.lightline_name(ctx.p)
    if not ll_name:
        ll_name = "linuxricer"
        files.append(FileWrite(base / "autoload/lightline/colorscheme/linuxricer.vim", _lightline_theme(ctx, "linuxricer")))
    vim = (f"let g:airline_theme = '{air_name}'\n"
           "augroup linuxricer_statusline\n  autocmd!\n"
           f"  autocmd VimEnter * if exists(':AirlineTheme') | silent! AirlineTheme {air_name} | endif\naugroup END\n"
           f"if !exists('g:lightline') | let g:lightline = {{}} | endif\nlet g:lightline.colorscheme = '{ll_name}'")
    return files, vim


def _vim_runtime_files(ctx: Context, base: Path) -> list[FileWrite]:
    """The official family's whole Vim runtime tree (colors/, autoload/ incl. airline and lightline)."""
    rt = ctx.o.get("official") and ports.vim_runtime(ctx.p)
    if not rt:
        return []
    return [FileWrite(base / f.relative_to(rt), f.read_text(encoding="utf-8")) for f in sorted(rt.rglob("*.vim"))]


def _vim_head(ctx: Context, name: str) -> str:
    # 'background' first: themes such as gruvbox pick their dark or light half from it
    # Syntax highlighting must be on or strings, keywords and comments stay uncoloured: Vim only turns it
    # on by itself (defaults.vim) when there is no vimrc at all, e.g. on a fresh Arch install.
    return ("if !exists('g:syntax_on') | syntax enable | endif\nfiletype plugin indent on\n"
            f"set background={'dark' if ctx.dark else 'light'}\n"
            f"if has('termguicolors') | set termguicolors | endif\nsilent! colorscheme {name}")


def _vim_picked(ctx: Context) -> str:
    """The official themes keep their colours, but most of them mark selected lines with a grey next to the background."""
    if ports.family(ctx.p)[0] == "gruvbox":  # turns the colours of the words around, which can't be missed
        return ""
    return f"hi Visual guifg={ctx.c['sel_fg']} guibg={ctx.c['selection']} gui=NONE"


STATUSLINE = Option("statusline", "Theme vim-airline and lightline", "bool", True,
                    subtitle="Installs a matching airline/lightline theme and selects it")


class Vim(Module):
    id = "vim"
    name = "Vim"
    category = "editors"
    icon = "lr-code-symbolic"
    description = "Generates a true-colour 'linuxricer' colorscheme and enables it in ~/.vimrc."
    binaries = ["vim", "gvim"]
    packages = {"debian": ["vim"], "arch": ["vim"], "fedora": ["vim-enhanced"]}
    options = [TRANSPARENT, STATUSLINE, official_option()]

    def plan(self, ctx: Context) -> Plan:
        rt = _vim_runtime_files(ctx, HOME / ".vim")
        name = (rt and ports.vim_name(ctx.p)) or "linuxricer"
        body = _vim_head(ctx, name)
        if name != "linuxricer":
            body = "\n".join(filter(None, (body, _vim_picked(ctx))))
        if ctx.o["transparent"] and name != "linuxricer":
            body += "\nhi Normal guibg=NONE ctermbg=NONE"
        plan = Plan("Vim").add(*rt) if name != "linuxricer" else \
            Plan("Vim").add(FileWrite(HOME / ".vim/colors/linuxricer.vim", _vim_colors(ctx)))
        if ctx.o["statusline"]:
            files, lines = _statusline_files(ctx, HOME / ".vim")
            plan.add(*files)
            body += "\n" + lines
        return plan.add(FileWrite(HOME / ".vimrc", lambda old: fsutil.upsert_block(old, "theme", body, fsutil.VIM, last=True)))


class Neovim(Module):
    id = "neovim"
    name = "Neovim"
    category = "editors"
    icon = "lr-code-symbolic"
    description = "Lua colorscheme with Treesitter, LSP and common plugin groups. Works with LazyVim/NvChad."
    binaries = ["nvim"]
    flatpaks = ["io.neovim.nvim"]
    packages = {"debian": ["neovim"], "arch": ["neovim"], "fedora": ["neovim"]}
    options = [TRANSPARENT, STATUSLINE,
               Option("activate", "Activate in init file", "bool", True,
                      subtitle="Adds a guarded 'colorscheme …' line at the end of init.lua / init.vim"),
               official_option()]

    def plan(self, ctx: Context) -> Plan:
        base = CONFIG / "nvim"
        rt = _vim_runtime_files(ctx, base)
        name = rt and ports.vim_name(ctx.p)
        if name:
            plan = Plan("Neovim").add(*rt)
        else:
            name = "linuxricer"
            plan = Plan("Neovim").add(FileWrite(base / "colors/linuxricer.lua", _nvim_colors(ctx)))
        clear = ctx.o["transparent"] and name != "linuxricer"
        picked = _vim_picked(ctx) if name != "linuxricer" else ""
        sl = ""
        if ctx.o["statusline"]:
            files, sl = _statusline_files(ctx, base)
            plan.add(*files)
        if ctx.o["activate"]:
            if (base / "init.vim").exists() and not (base / "init.lua").exists():
                body = _vim_head(ctx, name) + (f"\n{picked}" if picked else "") + ("\nhi Normal guibg=NONE ctermbg=NONE" if clear else "") + \
                    ("\n" + sl if sl else "")
                plan.add(FileWrite(base / "init.vim", lambda old: fsutil.upsert_block(old, "theme", body, fsutil.VIM, last=True)))
            else:
                body = f"vim.o.background = '{'dark' if ctx.dark else 'light'}'\npcall(vim.cmd.colorscheme, '{name}')" + (
                    f"\nvim.cmd('{picked}')" if picked else "") + (
                    "\nvim.api.nvim_set_hl(0, 'Normal', { bg = 'NONE' })" if clear else "") + (
                    "\nvim.cmd([[\n" + sl + "\n]])" if sl else "")
                plan.add(FileWrite(base / "init.lua", lambda old: fsutil.upsert_block(old, "theme", body, fsutil.DASH, last=True)))
        return plan


# ---------------------------------------------------------------- VS Code
VSCODE_TARGETS = [
    # (label, detect bin / flatpak, extensions dir, settings.json)
    ("VS Code", "code", None, HOME / ".vscode/extensions", CONFIG / "Code/User/settings.json"),
    ("VSCodium", "codium", None, HOME / ".vscode-oss/extensions", CONFIG / "VSCodium/User/settings.json"),
    ("Code - OSS", "code-oss", None, HOME / ".vscode-oss/extensions", CONFIG / "Code - OSS/User/settings.json"),
    ("VS Code (Flatpak)", None, "com.visualstudio.code", HOME / ".vscode/extensions",
     HOME / ".var/app/com.visualstudio.code/config/Code/User/settings.json"),
    ("VSCodium (Flatpak)", None, "com.vscodium.codium", HOME / ".var/app/com.vscodium.codium/data/codium/extensions",
     HOME / ".var/app/com.vscodium.codium/config/VSCodium/User/settings.json"),
]


def _vscode_theme(ctx: Context) -> dict:
    c = ctx.c
    a = lambda h, al: C.hex_alpha(h, al)  # noqa: E731
    colors = {
        "editor.background": c["bg"], "editor.foreground": c["fg"], "editorCursor.foreground": c["cursor"],
        "editor.selectionBackground": c["sel_tint"], "editor.inactiveSelectionBackground": a(c["sel_tint"], 0.7), "editor.lineHighlightBackground": a(c["surface"], 0.6),
        "editorLineNumber.foreground": c["subtle"], "editorLineNumber.activeForeground": c["accent"],
        "editorIndentGuide.background1": c["border"], "editorIndentGuide.activeBackground1": c["accent"],
        "editorWhitespace.foreground": c["border"], "editorBracketMatch.border": c["accent"],
        "editorGroupHeader.tabsBackground": c["bg_alt"], "editorWidget.background": c["bg_alt"],
        "editorWidget.border": c["border"], "editorSuggestWidget.selectedBackground": c["sel_tint"],
        "editorError.foreground": c["red"], "editorWarning.foreground": c["yellow"], "editorInfo.foreground": c["blue"],
        "activityBar.background": c["bg_alt"], "activityBar.foreground": c["accent"],
        "activityBar.inactiveForeground": c["muted"], "activityBarBadge.background": c["accent"],
        "activityBarBadge.foreground": c["accent_fg"], "activityBar.activeBorder": c["accent"],
        "sideBar.background": c["bg_alt"], "sideBar.foreground": c["fg"], "sideBar.border": c["border"],
        "sideBarSectionHeader.background": c["bg_alt"], "sideBarTitle.foreground": c["muted"],
        "list.activeSelectionBackground": c["sel_tint"], "list.activeSelectionForeground": c["fg"],
        "list.hoverBackground": a(c["surface"], 0.6), "list.inactiveSelectionBackground": a(c["sel_tint"], 0.7),
        "list.highlightForeground": c["accent"], "list.focusOutline": c["accent"],
        "tab.activeBackground": c["bg"], "tab.inactiveBackground": c["bg_alt"], "tab.activeForeground": c["fg"],
        "tab.inactiveForeground": c["muted"], "tab.activeBorderTop": c["accent"], "tab.border": c["bg_alt"],
        "titleBar.activeBackground": c["bg_alt"], "titleBar.activeForeground": c["fg"],
        "titleBar.inactiveBackground": c["bg_alt"], "titleBar.inactiveForeground": c["muted"],
        "statusBar.background": c["bg_alt"], "statusBar.foreground": c["muted"], "statusBar.border": c["border"],
        "statusBarItem.remoteBackground": c["accent"], "statusBarItem.remoteForeground": c["accent_fg"],
        "statusBar.debuggingBackground": c["orange"], "statusBar.noFolderBackground": c["bg_alt"],
        "panel.background": c["bg_alt"], "panel.border": c["border"], "panelTitle.activeBorder": c["accent"],
        "panelTitle.activeForeground": c["fg"], "terminal.background": c["bg"], "terminal.foreground": c["fg"],
        "terminalCursor.foreground": c["cursor"], "terminal.selectionBackground": c["selection"], "terminal.selectionForeground": c["sel_fg"], "focusBorder": a(c["accent"], 0.6), "foreground": c["fg"],
        "descriptionForeground": c["muted"], "widget.shadow": a("#000000", 0.35), "selection.background": c["sel_tint"],
        "input.background": c["surface"], "input.border": c["border"], "input.foreground": c["fg"],
        "input.placeholderForeground": c["muted"], "inputOption.activeBorder": c["accent"],
        "dropdown.background": c["surface"], "dropdown.border": c["border"],
        "button.background": c["accent"], "button.foreground": c["accent_fg"], "button.hoverBackground": c["accent_hover"],
        "button.secondaryBackground": c["surface"], "button.secondaryForeground": c["fg"],
        "badge.background": c["accent"], "badge.foreground": c["accent_fg"],
        "scrollbarSlider.background": a(c["border"], 0.5), "scrollbarSlider.hoverBackground": a(c["border"], 0.8),
        "scrollbarSlider.activeBackground": c["accent"], "progressBar.background": c["accent"],
        "textLink.foreground": c["accent2"], "textLink.activeForeground": c["accent"],
        "gitDecoration.modifiedResourceForeground": c["yellow"], "gitDecoration.untrackedResourceForeground": c["green"],
        "gitDecoration.deletedResourceForeground": c["red"], "gitDecoration.ignoredResourceForeground": c["subtle"],
        "editorGutter.addedBackground": c["green"], "editorGutter.modifiedBackground": c["yellow"],
        "editorGutter.deletedBackground": c["red"], "minimap.background": c["bg"],
        "breadcrumb.foreground": c["muted"], "breadcrumb.focusForeground": c["fg"],
        "menu.background": c["bg_alt"], "menu.foreground": c["fg"], "menu.selectionBackground": c["sel_tint"],
        "quickInput.background": c["bg_alt"], "notifications.background": c["bg_alt"],
    }
    names = ["Black", "Red", "Green", "Yellow", "Blue", "Magenta", "Cyan", "White"]
    for i, n in enumerate(names):
        colors[f"terminal.ansi{n}"] = ctx.p.ansi[i]
        colors[f"terminal.ansiBright{n}"] = ctx.p.ansi[i + 8]

    def tok(scope, fg, style=None):
        s = {"foreground": c[fg]}
        if style:
            s["fontStyle"] = style
        return {"scope": scope, "settings": s}

    tokens = [
        tok(["comment", "punctuation.definition.comment"], "muted", "italic"),
        tok(["string", "string.quoted"], "green"), tok(["constant.numeric", "constant.language"], "orange"),
        tok(["keyword", "storage.modifier", "keyword.control"], "magenta"), tok(["storage.type"], "magenta"),
        tok(["entity.name.function", "support.function", "meta.function-call"], "blue"),
        tok(["entity.name.type", "entity.name.class", "support.type", "support.class"], "yellow"),
        tok(["variable", "meta.definition.variable"], "fg"), tok(["variable.parameter"], "red", "italic"),
        tok(["variable.other.property", "variable.other.object.property", "support.variable.property"], "accent2"),
        tok(["keyword.operator", "punctuation.accessor"], "cyan"), tok(["entity.name.tag"], "accent"),
        tok(["entity.other.attribute-name"], "yellow"), tok(["markup.heading", "entity.name.section"], "accent", "bold"),
        tok(["markup.bold"], "orange", "bold"), tok(["markup.italic"], "magenta", "italic"),
        tok(["markup.inline.raw", "markup.fenced_code"], "green"), tok(["markup.underline.link"], "accent2", "underline"),
        tok(["markup.inserted"], "green"), tok(["markup.deleted"], "red"), tok(["invalid"], "red"),
    ]
    return {"name": "LinuxRicer", "type": "dark" if ctx.dark else "light", "colors": colors, "tokenColors": tokens,
            "semanticHighlighting": True}


def _vscode_picked(official: str, own: dict[str, str], c: dict[str, str]) -> str:
    """An official theme with our colours behind selected text and chosen rows: a hint of colour is lost on a dark page."""
    theme = json.loads(official)
    said = theme["colors"]
    for k, v in said.items():
        if re.search(r"election\.?[Bb]ackground$|selected(Cell)?Background$", k):
            said[k] = own.get(k) or C.firmer(C.mix(c["bg"], v[:7], int(v[7:9] or "ff", 16) / 255), c["sel_tint"], c["bg"])
    said["terminal.selectionForeground"] = own["terminal.selectionForeground"]
    return json.dumps(theme, indent=2, ensure_ascii=False)


class VSCode(Module):
    id = "vscode"
    name = "VS Code / VSCodium"
    category = "editors"
    icon = "lr-code-symbolic"
    description = "Installs a local 'LinuxRicer' colour theme extension (no Marketplace) and selects it."
    binaries = ["code", "codium", "code-oss"]
    flatpaks = ["com.visualstudio.code", "com.vscodium.codium"]
    snaps = ["code", "codium"]
    packages = {"arch": ["code"]}
    flatpak_install = "com.vscodium.codium"
    options = [Option("set_font", "Use your monospace font", "bool", True),
               Option("select", "Select the theme in settings.json", "bool", True),
               official_option()]
    apply_note = "Reload the VS Code window (Developer: Reload Window) to see the theme."

    def _targets(self, env: E.Environment) -> list[tuple[str, Path, Path]]:
        out = []
        for label, b, fp, ext, settings in VSCODE_TARGETS:
            if (b and (runner.which(b) or E.snap_installed(b))) or (fp and fp in env.flatpaks):
                out.append((label, ext, settings))
        return out

    def detect(self, env: E.Environment) -> Detection:
        t = self._targets(env)
        return Detection(bool(t), ["native" if "Flatpak" not in x[0] else "flatpak" for x in t][:2],
                         ", ".join(x[0] for x in t))

    def plan(self, ctx: Context) -> Plan:
        pkg = {"name": "linuxricer-theme", "displayName": "LinuxRicer", "description": "Generated locally by LinuxRicer",
               "version": "1.0.0", "publisher": "linuxricer", "engines": {"vscode": "^1.60.0"},
               "categories": ["Themes"], "contributes": {"themes": [{
                   "label": "LinuxRicer", "uiTheme": "vs-dark" if ctx.dark else "vs",
                   "path": "./themes/linuxricer-color-theme.json"}]}}
        theme = json.dumps(_vscode_theme(ctx), indent=2)
        official = ctx.o.get("official") and ports.text(ctx.p, "vscode")
        if official:
            theme = _vscode_picked(official, json.loads(theme)["colors"], ctx.c)
        plan = Plan("VS Code")
        seen_ext: set[Path] = set()
        targets = self._targets(ctx.env) or [VSCODE_TARGETS[0][2:]]  # type: ignore[list-item]
        for t in targets:
            ext, settings = t[-2], t[-1]
            if ext not in seen_ext:
                d = ext / "linuxricer.linuxricer-theme-1.0.0"
                plan.add(FileWrite(d / "package.json", json.dumps(pkg, indent=2)),
                         FileWrite(d / "themes/linuxricer-color-theme.json", theme))
                seen_ext.add(ext)

            def edit(old, o=ctx.o, f=ctx.fonts):
                t = old
                if o["select"]:
                    t = fsutil.jsonc_set_top(t, "workbench.colorTheme", "LinuxRicer")
                if o["set_font"]:
                    t = fsutil.jsonc_set_top(t, "editor.fontFamily", f"'{f['mono']}', monospace")
                    t = fsutil.jsonc_set_top(t, "terminal.integrated.fontFamily", f["mono"])
                return t
            plan.add(FileWrite(settings, edit))
        return plan


# ------------------------------------------------------ GtkSourceView editors
def _sourceview(ctx: Context) -> str:
    c = ctx.c
    styles = [
        ("text", "fg", "bg", ""), ("selection", "sel_fg", "selection", ""), ("selection-unfocused", "fg", "sel_tint", ""),
        ("cursor", "cursor", None, ""), ("secondary-cursor", "accent2", None, ""), ("current-line", None, "surface", ""),
        ("line-numbers", "subtle", "bg", ""), ("current-line-number", "accent", "surface", "bold"),
        ("right-margin", "border", "bg_alt", ""), ("bracket-match", "accent", "surface", "bold"),
        ("bracket-mismatch", "red", None, "bold"), ("search-match", "bg", "yellow", ""),
        ("draw-spaces", "border", None, ""), ("background-pattern", None, "bg_alt", ""),
        ("def:comment", "muted", None, "italic"), ("def:shebang", "muted", None, "bold"),
        ("def:doc-comment-element", "muted", None, "bold"), ("def:constant", "orange", None, ""),
        ("def:string", "green", None, ""), ("def:special-char", "accent", None, ""), ("def:number", "orange", None, ""),
        ("def:boolean", "orange", None, ""), ("def:identifier", "fg", None, ""), ("def:function", "blue", None, ""),
        ("def:statement", "magenta", None, ""), ("def:keyword", "magenta", None, ""), ("def:operator", "cyan", None, ""),
        ("def:type", "yellow", None, ""), ("def:preprocessor", "accent2", None, ""), ("def:builtin", "cyan", None, ""),
        ("def:special-constant", "orange", None, ""), ("def:note", "bg", "yellow", "bold"),
        ("def:error", "red", None, "bold"), ("def:warning", "yellow", None, ""), ("def:net-address", "accent2", None, "underline"),
        ("def:heading", "accent", None, "bold"), ("def:emphasis", None, None, "italic"), ("def:strong-emphasis", None, None, "bold"),
        ("def:inline-code", "green", None, ""), ("def:link-text", "accent2", None, ""), ("def:insertion", "green", None, ""),
        ("def:deletion", "red", None, ""), ("diff:added-line", "green", None, ""), ("diff:removed-line", "red", None, ""),
        ("diff:location", "accent2", None, ""),
    ]
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           f'<style-scheme id="linuxricer" name={quoteattr("LinuxRicer")} version="1.0" kind="{"dark" if ctx.dark else "light"}">',
           "  <author>LinuxRicer</author>", f"  <description>{escape(ctx.p.name)} - generated locally</description>",
           f'  <metadata><property name="variant">{"dark" if ctx.dark else "light"}</property></metadata>']
    for name, fg, bg, attr in styles:
        a = [f'name="{name}"']
        if fg:
            a.append(f'foreground="{c[fg]}"')
        if bg:
            a.append(f'background="{c[bg]}"')
        if attr:
            a.append(f'{"underline" if attr == "underline" else attr}="true"')
        out.append(f"  <style {' '.join(a)}/>")
    out.append("</style-scheme>")
    return "\n".join(out) + "\n"


def _for_gedit(xml: str, dark: bool) -> str:
    """gedit has a GtkSourceView of its own by now. It wants to know what kind of scheme it is, and refuses one with a version or an author."""
    xml = re.sub(r"\s*<author>.*?</author>", "", xml, flags=re.S)
    head = re.search(r"<style-scheme\b[^>]*>", xml)[0]
    new = re.sub(r"\s(?:version|kind|parent-scheme)=(?:\"[^\"]*\"|'[^']*')", "", head)
    return xml.replace(head, new[:-1] + f' kind="{"dark" if dark else "light"}">', 1)


class SourceView(Module):
    id = "sourceview"
    name = "Mousepad / gedit / Text Editor"
    category = "editors"
    icon = "lr-text-symbolic"
    description = "GtkSourceView style scheme used by Mousepad, gedit, GNOME Text Editor, Pluma and xed."
    binaries = ["mousepad", "gedit", "gnome-text-editor", "pluma", "xed"]
    flatpaks = ["org.xfce.mousepad", "org.gnome.gedit", "org.gnome.TextEditor"]
    packages = {"debian": ["mousepad"], "arch": ["mousepad"]}
    options = [Option("set_font", "Use your monospace font", "bool", True), official_option()]

    def plan(self, ctx: Context) -> Plan:
        xml = _sourceview(ctx)
        official = ctx.o["official"] and ports.text(ctx.p, "sourceview")
        if official:  # installed under our id so every editor selects it the same way
            own = {n: line for line, n in re.findall(r'(<style name="(selection[\w-]*)"[^>]*/>)', xml)}
            xml = re.sub(r'(<style-scheme\b[^>]*?\bid=")[^"]+"', r'\1linuxricer"', official, count=1)
            xml = re.sub(r'<style name="(selection[\w-]*)"[^>]*/>', lambda m: own.get(m[1], m[0]), xml)  # to be seen
        plan = Plan("Text editors")
        # GtkSourceView 3/4 reject a whole scheme file over the 5-only <metadata> node (Mousepad then
        # falls back to plain black/white text), so the older versions get a file without it.
        xml4 = re.sub(r"\s*<metadata>.*?</metadata>", "", xml, flags=re.S)
        xml4 = re.sub(r'(<style-scheme\b[^>]*?)\s+kind="[^"]*"', r"\1", xml4, count=1)
        for d, text in (("gtksourceview-3.0", xml4), ("gtksourceview-4", xml4), ("gtksourceview-5", xml), ("libgedit-gtksourceview-300", _for_gedit(xml4, ctx.dark))):
            plan.add(FileWrite(DATA / d / "styles/linuxricer.xml", text))
        for app in ("org.xfce.mousepad", "org.gnome.TextEditor", "org.gnome.gedit"):
            if app in ctx.env.flatpaks:
                plan.add(FileWrite(HOME / f".var/app/{app}/data/gtksourceview-5/styles/linuxricer.xml", xml),
                         FileWrite(HOME / f".var/app/{app}/data/gtksourceview-4/styles/linuxricer.xml", xml4))
        font = gv(font_str(ctx.fonts["mono"], ctx.fonts["mono_size"]))
        for schema, key, fkey, sysfont in (
                ("org.xfce.mousepad.preferences.view", "color-scheme", "font-name", "use-default-monospace-font"),
                ("org.gnome.TextEditor", "style-scheme", "custom-font", "use-system-font"),
                ("org.gnome.gedit.preferences.editor", "scheme", "editor-font", "use-default-font"),
                ("org.gnome.gedit.preferences.editor", "style-scheme-for-dark-theme-variant", "editor-font", "use-default-font"),  # newer versions
                ("org.gnome.gedit.preferences.editor", "style-scheme-for-light-theme-variant", "", ""),
                ("org.mate.pluma", "color-scheme", "editor-font", "use-default-font"),
                ("org.x.editor.preferences.editor", "scheme", "editor-font", "use-default-font")):
            if E.has_key(schema, key):
                plan.add(GSet(schema, key, gv("linuxricer")))
                if ctx.o["set_font"] and fkey and E.has_key(schema, fkey):
                    plan.add(GSet(schema, fkey, font))
                    if E.has_key(schema, sysfont):
                        plan.add(GSet(schema, sysfont, "false"))
        return plan


# ---------------------------------------------------------------- obsidian
def paths_inside_home(p: Path) -> bool:
    try:
        Path(os.path.realpath(p)).relative_to(os.path.realpath(HOME))
        return True
    except ValueError:
        return False


WILDSTYLE_PALETTES = {"Wildstyle Night Yard", "Wildstyle Chrome Wall"}


def _rgb(h: str) -> str:
    return ", ".join(str(x) for x in C.to_rgb(h))


def wildstyle_obsidian_css(ctx: Context) -> str:
    """The Wildstyle Obsidian theme, unchanged in every rule, with its colour
    tokens rewritten from the rice palette. Both the dark and the light token
    blocks get the palette, so the theme looks right whichever mode Obsidian
    is in; every other line of the original is kept as is. One rule in front
    of it colours the letters of table headers."""
    from ..core import obsidian_themes as OT
    c, dark = ctx.c, ctx.dark
    css = OT.theme_files("Wildstyle")["theme.css"]
    css = css[css.index("/* ==="):]  # without the line that says it is shipped unchanged
    bg, fg, ink = c["bg"], c["fg"], c["ink"]
    # Wildstyle's crew is semantic: lime is the brand, magenta doubles as red/"hot", mint is success...
    hues = {"lime": c["accent"], "magenta": c["red"], "cyan": c["cyan"], "mint": c["green"],
            "sun": c["yellow"], "coral": c["orange"], "blue": c["blue"], "purple": c["magenta"]}
    v: dict[str, str] = {
        "--gf-void": bg, "--gf-night": c["bg_alt"], "--gf-panel": c["surface"], "--gf-panel-alt": c["surface_hi"],
        "--gf-elevated": C.shift(c["surface"], 0.08, dark) if dark else C.mix(bg, "#ffffff", 0.6),
        "--gf-line": c["border"], "--gf-line-hot": c["line_hot"], "--gf-ink": ink,
        "--gf-shadow": ink if dark else C.mix(ink, bg, 0.12),
        "--gf-text": fg, "--gf-text-dim": C.mix(fg, c["muted"], 0.5), "--gf-text-faint": c["muted"],
        "--color-base-25": C.mix(c["surface_hi"], c["border"], 0.5),
        "--color-base-40": C.mix(c["border"], c["muted"], 0.5),
        "--color-base-60": C.mix(c["muted"], fg, 0.5),
        "--mono-rgb-0": "0, 0, 0" if dark else "255, 255, 255",
        "--mono-rgb-100": "255, 255, 255" if dark else "0, 0, 0",
        "color-scheme": "dark" if dark else "light",
        "--gf-dot": C.rgba(fg if dark else ink, 0.055), "--gf-grain": C.rgba(fg if dark else ink, 0.022),
        "--gf-spray-1": C.rgba(c["accent2"], 0.17 if dark else 0.11), "--gf-spray-2": C.rgba(c["cyan"], 0.15 if dark else 0.12),
        "--gf-spray-3": C.rgba(c["accent"], 0.13), "--gf-spray-4": C.rgba(c["magenta"], 0.16 if dark else 0.10),
        "--gf-wash": C.rgba(fg if dark else ink, 0.04 if dark else 0.045),
        "--gf-wash-strong": C.rgba(fg if dark else ink, 0.08 if dark else 0.09),
        "--background-modifier-box-shadow": C.rgba("#000000", 0.55) if dark else C.rgba(ink, 0.2),
        "--background-modifier-cover": C.rgba(ink, 0.72 if dark else 0.42),
        "--gf-scroll-thumb": C.mix(c["border"], c["line_hot"], 0.3),
    }
    h, l, s = C.to_hls(c["accent"])
    v.update({"--accent-h": f"{round(h * 360)}", "--accent-s": f"{round(s * 100)}%", "--accent-l": f"{round(l * 100)}%"})
    for name, col in hues.items():
        deep = C.ensure_contrast(col, bg, 5.0)
        rule = C.ensure_contrast(col, bg, 2.2)
        v.update({f"--gf-{name}": col, f"--gf-{name}-rgb": _rgb(col), f"--gf-{name}-deep": deep,
                  f"--gf-{name}-rule": rule})
    # the light block spells the -rgb of its "deep" colours out literally
    for role, hue in (("red", "magenta"), ("orange", "coral"), ("yellow", "sun"), ("green", "mint"),
                      ("cyan", "cyan"), ("blue", "blue"), ("purple", "purple"), ("pink", "magenta")):
        v[f"--color-{role}-rgb"] = _rgb(v[f"--gf-{hue}-deep"] if not dark else hues[hue])

    def rewrite(block: str) -> str:
        def rep(m: re.Match) -> str:  # rewritten lines lose their (now wrong) contrast comments
            name = m.group(2)
            return f"{m.group(1)}{name}: {v[name]};" if name in v else m.group(0)
        return re.sub(r"(^|\s)((?:--)?[\w-]+)\s*:\s*[^;{}]+;(?:[ \t]*/\*[^\n]*?\*/)?", rep, block)

    css = css.replace("True HSL of #C6FF3D", f"True HSL of {c['accent'].upper()}")
    for sel, deep in ((".theme-dark {", ""), (".theme-light {", "-deep")):
        # Wildstyle's green *is* its lime brand colour; for other palettes green stays green
        v["--color-green"] = f"var(--gf-mint{deep})"
        a = css.index(sel)
        b = css.index("\n}\n", a)
        css = css[:a] + rewrite(css[a:b]) + css[b:]
    letters = next((x for x in (c["accent_fg"], ink) if C.contrast(x, c["accent"]) >= 4.5), C.best_fg(c["accent"]))
    head = (f"/* LinuxRicer: the Wildstyle theme recoloured with the '{ctx.p.name}' palette.\n"
            "   Generated locally from the bundled Wildstyle theme.css; only colour tokens and the letters of table headers differ. */\n"
            # Ink on the accent is made for lime. Other accents, above all in light palettes, need their own letters on
            # the table header. `body` makes these stronger than the theme's rules further down.
            "body .markdown-rendered th, body .markdown-rendered thead tr > th:nth-child(2n+2) "
            f"{{ color: {letters}; }}\n")
    look = ctx.style.get("flavor")
    return head + css + (drawn_css.obsidian(look, c, dark, ctx.fonts["title"]) if look in DRAWN else "")


def _obsidian_picked(css: str, palettes: list[Palette]) -> str:
    """Selected text, at the end of every Obsidian theme: a breath of the accent is what most of them put behind it."""
    if re.search(r"::selection[^{}]*\{[^}]*color:[^}]*!important", css):  # says both colours itself, and means it
        return ""
    out = ["\n\n/* Added by LinuxRicer: a selection you can see. Everything above is the theme as it was. */"]
    for p in palettes:
        half, tint = "theme-dark" if p.dark else "theme-light", p.roles()["sel_tint"]
        out += [f"body.{half} {{ --text-selection: {tint}; }}",
                f"body.{half} ::selection, body.{half} .cm-editor .cm-selectionLayer .cm-selectionBackground {{ background-color: {tint} !important; }}"]
    return "\n".join(out) + "\n"


def _known_vaults() -> list[tuple[Path, bool]]:
    """Every vault Obsidian knows on this computer, and whether it lies in your home folder."""
    out: list[tuple[Path, bool]] = []
    for cfg in (CONFIG / "obsidian/obsidian.json", HOME / ".var/app/md.obsidian.Obsidian/config/obsidian/obsidian.json",
                HOME / "snap/obsidian/current/.config/obsidian/obsidian.json"):
        text = fsutil.read_text(cfg)
        if not text:
            continue
        try:
            data = json.loads(text)
        except ValueError:
            continue
        for v in (data.get("vaults") or {}).values():
            p = Path(str(v.get("path", "")))
            if p.is_dir() and (p / ".obsidian").is_dir() and all(p != q for q, _in in out):
                out.append((p, paths_inside_home(p)))
    return out


def obsidian_vaults() -> list[Path]:
    return [p for p, inside in _known_vaults() if inside]


OWN_THEME = "LinuxRicer (based on Wildstyle)"  # the author in the manifest: how a theme made here is told from yours


def _own_theme_name(ctx: Context, vault: Path) -> str:
    """The recoloured theme is called what the rice is called. Obsidian lists a theme only when its folder has the name
    in its manifest, and the folder of a theme that somebody else made is never taken."""
    from ..core import obsidian_themes as OT
    name = re.sub(r'[\x00-\x1f/\\:*?"<>|#^\[\]]+', " ", unicodedata.normalize("NFC", ctx.rice.name))
    name = " ".join(name.replace("..", ".").split()).strip(". ")[:60].strip(". ") or "LinuxRicer"
    if re.match(r"(con|prn|aux|nul|com[1-9]|lpt[1-9])(\.|$)", name, re.I):
        name = f"{name} rice" if "." not in name else "LinuxRicer"
    there = vault / ".obsidian/themes" / name
    made_here = f'"author": {json.dumps(OWN_THEME)}' in (fsutil.read_text(there / "manifest.json") or "")
    if name in OT.index() or name == "CyberNetrunner" or (there / "theme.css").exists() and not made_here:
        name += " (LinuxRicer)"
    return name


def _obsidian_choices() -> list[tuple[str, str]]:
    from ..core import obsidian_themes as OT
    out = [("wildstyle", "Wildstyle, recoloured to your palette")]
    out += [(f"collection:{n}", f"{n} (original theme)") for n in sorted(OT.index(), key=str.lower)]
    return out


class Obsidian(Module):
    id = "obsidian"
    name = "Obsidian"
    category = "editors"
    icon = "lr-note-symbolic"
    description = ("Installs a theme into every known vault and activates it: the Wildstyle theme recoloured to "
                   "your palette, or one of the bundled original Obsidian themes.")
    binaries = ["obsidian"]
    flatpaks = ["md.obsidian.Obsidian"]
    snaps = ["obsidian"]
    flatpak_install = "md.obsidian.Obsidian"
    options = [Option("theme", "Theme", "choice", "wildstyle", choices=_obsidian_choices(),
                      subtitle="Original themes keep their own look; Wildstyle takes your palette's colours"),
               Option("activate", "Activate in each vault", "bool", True)]
    apply_note = "Obsidian picks up the theme immediately; otherwise reopen the vault."

    def detect(self, env: E.Environment) -> Detection:
        d = super().detect(env)
        vaults = obsidian_vaults()
        d.detail = f"{len(vaults)} vault(s)"
        if vaults and not d.installed:
            d.installed, d.sources = True, ["config"]
        return d

    def plan(self, ctx: Context) -> Plan:
        from ..core import obsidian_themes as OT
        choice = ctx.o["theme"]
        plan = Plan("Obsidian")
        vaults = obsidian_vaults()
        away = [str(p) for p, inside in _known_vaults() if not inside]
        if away:
            plan.notes.append(f"Obsidian: left alone, because LinuxRicer only writes in your home folder: {', '.join(away)}")
        elif not vaults:
            plan.notes.append("No Obsidian vaults found. Open a vault in Obsidian first.")
        files: dict[str, str] = {}
        palettes = [ctx.p]
        if choice.startswith("collection:"):
            theme_name = choice.split(":", 1)[1]
            files = OT.theme_files(theme_name)
            if files:  # an original theme has its own background, whatever the rice is
                palettes = [Palette.from_dict(d) for d in OT.index()[OT.RENAMED.get(theme_name, theme_name)]["palettes"].values()]
        if not files and ports.path(ctx.p, "obsidian"):
            d = ports.path(ctx.p, "obsidian").parent
            theme_name = json.loads((d / "manifest.json").read_text(encoding="utf-8"))["name"]
            files = {n: (d / n).read_text(encoding="utf-8") for n in ("theme.css", "manifest.json")}
        own = False
        if not files:
            files, theme_name = OT.theme_files("Wildstyle"), "Wildstyle"  # must match manifest.json "name"
            own = ctx.p.name not in WILDSTYLE_PALETTES
            if own:
                files = {"theme.css": wildstyle_obsidian_css(ctx), "LICENSE": files["LICENSE"]}
        files["theme.css"] += _obsidian_picked(files["theme.css"], palettes)
        for v in vaults:
            if own:
                theme_name = _own_theme_name(ctx, v)
                files["manifest.json"] = json.dumps({"name": theme_name, "version": "2.0.0", "minAppVersion": "1.0.0",
                                                     "author": OWN_THEME}, indent=2, ensure_ascii=False) + "\n"
            tdir = v / ".obsidian/themes" / theme_name
            for n, text in files.items():
                plan.add(FileWrite(tdir / n, text))
            if ctx.o["activate"]:
                def edit(old, theme_name=theme_name):
                    try:
                        data = json.loads(old) if old and old.strip() else {}
                    except ValueError:
                        return old
                    data["cssTheme"] = theme_name
                    # a snippet with the same rules would win over the theme
                    data["enabledCssSnippets"] = [x for x in data.get("enabledCssSnippets", [])
                                                  if x != "linuxricer-wildstyle"]
                    data["theme"] = "obsidian" if ctx.dark else "moonstone"
                    return json.dumps(data, indent=2, ensure_ascii=False)  # the way Obsidian writes it
                plan.add(FileWrite(v / ".obsidian/appearance.json", edit))
        if vaults:
            plan.add(refresh.command("obsidian", args=[str(v) for v in vaults]))
        return plan


# ------------------------------------------------------------------- micro
class Micro(Module):
    id = "micro"
    name = "micro"
    category = "editors"
    icon = "lr-code-symbolic"
    description = "Terminal editor with the keys you know. Installs a colour scheme and selects it."
    binaries = ["micro"]
    packages = {"debian": ["micro"], "arch": ["micro"], "fedora": ["micro"]}
    options = [Option("lines", "Dividers and scroll bar in the look of the rice", "bool", True)]
    apply_note = "Files that are open keep their colours until you start micro again."

    def plan(self, ctx: Context) -> Plan:
        c, own = ctx.c, letters(ctx.style)
        bar, faint = c["bg_alt"], C.mix(c["bg"], c["fg"], 0.08)
        groups = {
            "default": c["fg"], "comment": f"italic {c['muted']}", "identifier": c["blue"], "identifier.class": c["yellow"], "identifier.var": c["fg"], "constant": c["orange"],
            "constant.string": c["green"], "constant.string.char": c["green"], "constant.specialChar": c["cyan"], "constant.number": c["orange"], "constant.bool": c["orange"],
            "statement": c["magenta"], "symbol": c["cyan"], "symbol.brackets": c["fg"], "symbol.tag": c["accent"], "symbol.operator": c["cyan"], "preproc": c["accent2"],
            "type": c["yellow"], "type.keyword": c["magenta"], "special": c["accent"], "underlined": f"underline {c['accent2']}", "error": f"bold {c['red']}",
            "todo": f"bold {c['yellow']}", "selection": f"{c['sel_fg']},{c['selection']}", "hlsearch": f"{c['bg']},{c['yellow']}", "match-brace": f"bold {c['accent_fg']},{c['accent']}",
            "statusline": f"{C.ensure_contrast(c['fg'], bar, 4.5)},{bar}", "statusline.inactive": f"{C.ensure_contrast(c['muted'], bar, 3)},{bar}",
            "statusline.suggestions": f"{c['fg']},{c['surface']}", "tabbar": f"{C.ensure_contrast(c['muted'], bar, 4.5)},{bar}", "tabbar.active": f"bold {c['accent_fg']},{c['accent']}",
            "line-number": c["muted"], "current-line-number": f"bold {c['accent']}", "cursor-line": faint, "color-column": faint, "indent-char": c["border"],
            "divider": c["border"], "scrollbar": c["accent"], "gutter-info": c["blue"], "gutter-warning": c["yellow"], "gutter-error": c["red"], "diff-added": c["green"],
            "diff-modified": c["yellow"], "diff-deleted": c["red"], "message": c["fg"], "error-message": f"{C.best_fg(c['red'])},{c['red']}", "tab-error": f",{c['red']}",
            "trailingws": f",{c['red']}"}
        text = f"# LinuxRicer ({ctx.p.name})\n" + "".join(f'color-link {k} "{v}"\n' for k, v in groups.items())
        want = {"colorscheme": "linuxricer"}
        if ctx.o["lines"]:
            want |= {"divchars": own.frame[3] + own.frame[1], "divreverse": False, "scrollbarchar": own.scroll[0]}

        def settings(old):
            for k, v in want.items():
                old = fsutil.jsonc_set_top(old, k, v)
            return old
        return Plan("micro").add(FileWrite(CONFIG / "micro/colorschemes/linuxricer.micro", text), FileWrite(CONFIG / "micro/settings.json", settings))


# --------------------------------------------------------------------- zed
class Zed(Module):
    id = "zed"
    name = "Zed"
    category = "editors"
    icon = "lr-code-symbolic"
    description = "Installs a 'LinuxRicer' theme family and selects it."
    binaries = ["zed", "zeditor"]
    flatpaks = ["dev.zed.Zed"]
    packages = {"arch": ["zed"]}
    flatpak_install = "dev.zed.Zed"

    def plan(self, ctx: Context) -> Plan:
        c = ctx.c
        a = lambda h, al=1.0: C.hex_alpha(h, al)  # noqa: E731
        style = {
            "background": a(c["bg_alt"]), "surface.background": a(c["bg_alt"]), "elevated_surface.background": a(c["surface"]),
            "border": a(c["border"]), "border.variant": a(c["border"]), "border.focused": a(c["accent"]),
            "text": a(c["fg"]), "text.muted": a(c["muted"]), "text.placeholder": a(c["subtle"]), "text.accent": a(c["accent"]),
            "icon": a(c["fg"]), "icon.muted": a(c["muted"]), "icon.accent": a(c["accent"]),
            "element.background": a(c["surface"]), "element.hover": a(c["surface_hi"]), "element.selected": a(c["sel_tint"]),
            "ghost_element.hover": a(c["surface"], 0.6), "ghost_element.selected": a(c["sel_tint"]),
            "status_bar.background": a(c["bg_alt"]), "title_bar.background": a(c["bg_alt"]),
            "toolbar.background": a(c["bg"]), "tab_bar.background": a(c["bg_alt"]), "tab.active_background": a(c["bg"]),
            "tab.inactive_background": a(c["bg_alt"]), "panel.background": a(c["bg_alt"]),
            "editor.background": a(c["bg"]), "editor.foreground": a(c["fg"]), "editor.gutter.background": a(c["bg"]),
            "editor.active_line.background": a(c["surface"], 0.6), "editor.line_number": a(c["subtle"]),
            "editor.active_line_number": a(c["accent"]), "scrollbar.thumb.background": a(c["border"], 0.6),
            "terminal.background": a(c["bg"]), "terminal.foreground": a(c["fg"]),
            "error": a(c["red"]), "warning": a(c["yellow"]), "info": a(c["blue"]), "hint": a(c["cyan"]),
            "created": a(c["green"]), "modified": a(c["yellow"]), "deleted": a(c["red"]),
            "players": [{"cursor": a(c["cursor"]), "selection": a(c["sel_tint"]), "background": a(c["accent"])}],
            "syntax": {k: {"color": a(c[v])} for k, v in {
                "comment": "muted", "string": "green", "number": "orange", "boolean": "orange", "constant": "orange",
                "keyword": "magenta", "function": "blue", "type": "yellow", "variable": "fg", "property": "accent2",
                "operator": "cyan", "punctuation": "muted", "tag": "accent", "attribute": "yellow", "title": "accent",
                "link_uri": "accent2", "emphasis": "magenta", "constructor": "yellow"}.items()},
        }
        names = ["black", "red", "green", "yellow", "blue", "magenta", "cyan", "white"]
        for i, n in enumerate(names):
            style[f"terminal.ansi.{n}"] = a(ctx.p.ansi[i])
            style[f"terminal.ansi.bright_{n}"] = a(ctx.p.ansi[i + 8])
        fam = {"name": "LinuxRicer", "author": "LinuxRicer",
               "themes": [{"name": "LinuxRicer", "appearance": "dark" if ctx.dark else "light", "style": style}]}

        def settings(old):
            try:
                t = fsutil.jsonc_set_top(old, "theme", "LinuxRicer")
            except ValueError:
                return old
            return fsutil.jsonc_set_top(t, "buffer_font_family", ctx.fonts["mono"])
        return Plan("Zed").add(FileWrite(CONFIG / "zed/themes/linuxricer.json", json.dumps(fam, indent=2)),
                               FileWrite(CONFIG / "zed/settings.json", settings))


MODULES = [Neovim, Vim, Micro, VSCode, SourceView, Obsidian, Zed]
