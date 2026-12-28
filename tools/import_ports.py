#!/usr/bin/env python3
"""Developer tool: vendor the *official* theme ports LinuxRicer uses when the
rice palette is one of the families below, into linuxricer/data/ports/.

Usage:
  git clone --depth 1 https://github.com/catppuccin/<app> /tmp/lr-ports/catppuccin-<app>   (and nordtheme/…)
  python3 tools/import_ports.py [CLONES_DIR=/tmp/lr-ports] [STARFIELD_DIR=./Starfield Rice]

Only configuration/data files are copied (colour files, tmux .conf, Vim
colorschemes, TOML/JSON/XML). Install scripts, plugin runners and build tools
are never copied. Two upstream themes ship a shell script that only sets
tmux options (nord.tmux, starfield.tmux); those are turned into static tmux
config here, at build time, so nothing is ever executed on the user's machine.
Every family directory gets a SOURCES.md with upstream URLs, commits and licences.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLONES = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/tmp/lr-ports")
STARFIELD = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "Starfield Rice"
DEST = ROOT / "linuxricer/data/ports"
sys.path.insert(0, str(ROOT))
from tools.level_obsidian_bars import PORT_BARS, level  # noqa: E402

CTP = ["mocha", "macchiato", "frappe", "latte"]


def commit(repo: Path) -> str:
    try:
        return subprocess.run(["git", "-C", str(repo), "log", "-1", "--format=%H %cs"], capture_output=True,
                              text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


class Family:
    def __init__(self, name: str):
        self.dir = DEST / name
        self.dir.mkdir(parents=True)
        self.sources: list[str] = []

    def copy(self, src: Path, rel: str, text: str | None = None) -> None:
        out = self.dir / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        if text is not None:
            out.write_text(text, encoding="utf-8")
        else:
            shutil.copyfile(src, out)

    def source(self, app: str, url: str, repo: Path | None, licence: str, note: str = "") -> None:
        if repo is not None:
            lic = next((p for p in repo.iterdir() if p.name.lower() in ("license", "license.md", "licence")), None)
            if lic:
                self.copy(lic, "licenses/" + re.sub(r"[^a-z0-9]+", "-", app.lower()).strip("-") + ".LICENSE")
        self.sources.append(f"| {app} | {url} | {commit(repo) if repo else 'local'} | {licence} | {note} |")

    def finish(self, title: str, own: bool = False) -> None:
        what = "LinuxRicer's own files for single apps" if own else "official ports bundled with LinuxRicer"
        (self.dir / "SOURCES.md").write_text(
            f"# {title}: {what}\n\n"
            "| App | Upstream | Commit | Licence | Notes |\n|---|---|---|---|---|\n" + "\n".join(self.sources) + "\n",
            encoding="utf-8")


# ------------------------------------------------------------- catppuccin
def catppuccin() -> None:
    f = Family("catppuccin")
    r = CLONES / "catppuccin-tmux"
    for p in [r / "catppuccin_options_tmux.conf", r / "catppuccin_tmux.conf", *sorted((r / "themes").glob("*.conf")),
              *sorted((r / "status").glob("*.conf")), *sorted((r / "utils").glob("*.conf"))]:
        f.copy(p, f"tmux/{p.relative_to(r)}")
    f.source("tmux", "https://github.com/catppuccin/tmux", r, "MIT",
             "tmux .conf files only; catppuccin.tmux (a 2-line runner) is replaced by two source-file lines")
    r = CLONES / "catppuccin-vim"
    for v in CTP:
        for rel in (f"colors/catppuccin_{v}.vim", f"autoload/airline/themes/catppuccin_{v}.vim",
                    f"autoload/lightline/colorscheme/catppuccin_{v}.vim"):
            f.copy(r / rel, f"vimrt/{rel}")
    f.source("vim / neovim", "https://github.com/catppuccin/vim", r, "MIT")
    r = CLONES / "catppuccin-kitty"
    for v in CTP:
        f.copy(r / f"themes/{v}.conf", f"kitty/{v}.conf")
    f.source("kitty", "https://github.com/catppuccin/kitty", r, "MIT")
    r = CLONES / "catppuccin-alacritty"
    for v in CTP:
        f.copy(r / f"catppuccin-{v}.toml", f"alacritty/catppuccin-{v}.toml")
    f.source("alacritty", "https://github.com/catppuccin/alacritty", r, "MIT")
    r = CLONES / "catppuccin-btop"
    for v in CTP:
        f.copy(r / f"themes/catppuccin_{v}.theme", f"btop/catppuccin_{v}.theme")
    f.source("btop", "https://github.com/catppuccin/btop", r, "MIT")
    r = CLONES / "catppuccin-bat"
    for v in CTP:
        f.copy(r / f"themes/Catppuccin {v.capitalize()}.tmTheme", f"bat/catppuccin-{v}.tmTheme")
    f.source("bat", "https://github.com/catppuccin/bat", r, "MIT")
    r = CLONES / "catppuccin-yazi"
    for v in CTP:
        f.copy(r / f"themes/{v}/catppuccin-{v}-mauve.toml", f"yazi/catppuccin-{v}.toml")
    f.source("yazi", "https://github.com/catppuccin/yazi", r, "MIT", "mauve accent variant")
    r = CLONES / "catppuccin-zsh-syntax-highlighting"
    for v in CTP:
        f.copy(r / f"themes/catppuccin_{v}-zsh-syntax-highlighting.zsh", f"zsh/catppuccin_{v}-zsh-syntax-highlighting.zsh")
    f.source("zsh-syntax-highlighting", "https://github.com/catppuccin/zsh-syntax-highlighting", r, "MIT",
             "variable assignments only")
    for app, repo, pat, ext in (("xfce4-terminal", "catppuccin-xfce4-terminal", "themes/catppuccin-{v}.theme", "theme"),
                                ("konsole", "catppuccin-konsole", "themes/catppuccin-{v}.colorscheme", "colorscheme"),
                                ("tilix", "catppuccin-tilix", "themes/catppuccin-{v}.json", "json")):
        r = CLONES / repo
        for v in CTP:
            f.copy(r / pat.format(v=v), f"{app}/catppuccin-{v}.{ext}")
        f.source(app, f"https://github.com/catppuccin/{app}", r, "MIT")
    mp = ROOT / "catpuccin-macchiato-mdpad.css"
    if mp.is_file():
        f.copy(mp, "mdpad/catppuccin-macchiato.css")
        f.sources.append("| mdpad | mdpad's own Catppuccin Macchiato stylesheet | local | MIT | |")
    f.finish("Catppuccin")


# ------------------------------------------------------------------- nord
def _tmux_compile(script: Path, env: dict[str, str] | None = None) -> str:
    """Run a theme script against a private, throw-away tmux server and
    return the options it changed as plain `set` lines."""
    with tempfile.TemporaryDirectory(prefix="lr-tmux-") as tmp:
        e = dict(os.environ, TMUX_TMPDIR=tmp, **(env or {}))
        e.pop("TMUX", None)
        run = lambda *a: subprocess.run(["tmux", "-f", "/dev/null", *a], env=e, capture_output=True,  # noqa: E731
                                        text=True, check=True).stdout
        run("new-session", "-d", "-x", "200", "-y", "50")
        before_g, before_w = run("show-options", "-g"), run("show-options", "-gw")
        e["TMUX"] = f"{tmp}/tmux-{os.getuid()}/default,0,0"
        subprocess.run(["bash", str(script)], env=e, capture_output=True, text=True, check=True, cwd=script.parent)
        after_g, after_w = run("show-options", "-g"), run("show-options", "-gw")
        run("kill-server")
    out = []
    for flag, before, after in (("-g", before_g, after_g), ("-gw", before_w, after_w)):
        old = set(before.splitlines())
        for line in after.splitlines():
            if line not in old:
                name, _, value = line.partition(" ")
                if value.startswith("#"):  # an unquoted '#' would start a comment
                    value = f'"{value}"'
                out.append(f"set {flag} {name} {value}")
    return "\n".join(out) + "\n"


def nord() -> None:
    f = Family("nord")
    r = CLONES / "nordtheme-tmux"
    conf = (r / "src/nord.conf").read_text()
    status = (r / "src/nord-status-content.conf").read_text()
    status = status.replace("${NORD_TMUX_STATUS_DATE_FORMAT}", "%Y-%m-%d").replace("${NORD_TMUX_STATUS_TIME_FORMAT}", "%H:%M")
    f.copy(None, "tmux/nord.conf", conf)
    f.copy(None, "tmux/nord-status-content.conf", status)
    f.source("tmux", "https://github.com/nordtheme/tmux", r, "MIT",
             "nord.tmux only sources these two files; its date/time variables are filled in statically")
    r = CLONES / "nordtheme-vim"
    for rel in ("colors/nord.vim", "autoload/airline/themes/nord.vim", "autoload/lightline/colorscheme/nord.vim"):
        f.copy(r / rel, f"vimrt/{rel}")
    f.source("vim / neovim", "https://github.com/nordtheme/vim", r, "MIT")
    r = CLONES / "nord-kitty"
    f.copy(r / "nord.conf", "kitty/nord.conf")
    f.source("kitty", "https://github.com/connorholyday/nord-kitty", r, "MIT", "the Nord kitty port listed by nordtheme")
    r = CLONES / "nordtheme-alacritty"
    f.copy(None, "alacritty/nord.toml", _yaml_colors_to_toml((r / "src/nord.yaml").read_text()))
    f.source("alacritty", "https://github.com/nordtheme/alacritty", r, "MIT",
             "upstream ships YAML (Alacritty < 0.13); converted 1:1 to TOML")
    f.copy(CLONES / "btop-nord.theme", "btop/nord.theme")
    f.copy(Path("/usr/share/common-licenses/Apache-2.0"), "licenses/btop.LICENSE")  # btop is Apache-2.0
    f.sources.append("| btop | https://github.com/aristocratos/btop/blob/main/themes/nord.theme | main | Apache-2.0 | "
                     "theme file shipped with btop itself |")
    for app, repo, src, out in (("xfce4-terminal", "nordtheme-xfce-terminal", "src/nord.theme", "xfce4-terminal/nord.theme"),
                                ("konsole", "nordtheme-konsole", "src/nord.colorscheme", "konsole/nord.colorscheme"),
                                ("tilix", "nordtheme-tilix", "src/json/nord.json", "tilix/nord.json")):
        r = CLONES / repo
        f.copy(r / src, out)
        f.source(app, f"https://github.com/nordtheme/{repo.split('-', 1)[1]}", r, "MIT")
    f.finish("Nord")


def _yaml_colors_to_toml(yaml: str) -> str:
    """The Nord Alacritty YAML is a plain two/three-level colour mapping."""
    out, section = ["# Nord for Alacritty, converted from the upstream YAML by LinuxRicer", ""], []
    for line in yaml.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        indent = (len(line) - len(line.lstrip())) // 2
        key, _, value = line.strip().partition(":")
        value = value.strip()
        section = section[:indent]
        if not value:
            section.append(key)
            continue
        if len(section) and (not out or out[-1] != f"[{'.'.join(section)}]"):
            if f"[{'.'.join(section)}]" not in out:
                out += ["", f"[{'.'.join(section)}]"]
        out.append(f'{key} = "{value.strip(chr(34))}"')
    return "\n".join(out).strip() + "\n"


# -------------------------------------------------------------- starfield
def _md_block(md: Path, lang: str, start_heading: str = "", index: int = 0) -> str:
    text = md.read_text(encoding="utf-8")
    if start_heading:
        text = text[text.index(start_heading):]
    blocks = re.findall(r"```" + re.escape(lang) + r"\n(.*?)```", text, re.S)
    return blocks[index]


def starfield() -> None:
    f = Family("starfield")
    s = STARFIELD
    f.copy(s / "for kitty starfield.conf", "kitty/starfield-void.conf")
    f.copy(None, "kitty/starfield-bone.conf", _md_block(s / "Starfield GTK Theme.md", "text", "### 2. Light Mode"))
    vim = _md_block(s / "Starfield Vim Theme.md", "vim")
    # the fix the upstream installer applies with sed: a list literal reusing a string variable's name
    vim = re.sub(r"(?m)^(\s*)let s:starfield3_gui_bright\s*=\s*\[\s*$", r"\1let s:starfield3_gui_brightened = [", vim)
    f.copy(None, "vimrt/colors/starfield.vim", vim)
    f.copy(None, "vimrt/autoload/airline/themes/starfield_void.vim",
           _md_block(s / "Vim AirLine Plugin Starfield Theme.md", "lua"))
    f.copy(None, "tmux/starfield-void.conf", "# Starfield for tmux, compiled from starfield.tmux (defaults) by LinuxRicer\n"
           + _tmux_compile(s / "Starfield Tmux/starfield.tmux"))
    f.copy(None, "tmux/starfield-bone.conf", "# Starfield (light) for tmux, compiled from starfield.tmux by LinuxRicer\n"
           + _tmux_compile(_with_flavor(s / "Starfield Tmux/starfield.tmux", "light")))
    f.copy(s / "starfield-starship.toml", "starship/starfield.toml")
    f.copy(s / "starfield.zsh-theme", "ohmyzsh/starfield.zsh-theme")
    f.copy(s / "starfield-void-mousepad.xml", "sourceview/starfield-void.xml")
    vs = s / "Starfield Brave & VsCodium - All Files/VsCodium themes"
    f.copy(vs / "starfield-dark-color-theme.json", "vscode/starfield-void.json")
    f.copy(vs / "starfield-light-color-theme.json", "vscode/starfield-bone.json")
    f.copy(s / "starfield-brave-dark-unpacked/manifest.json", "chromium/starfield-void.json")
    f.copy(s / "Starfield Brave & VsCodium - All Files/light/manifest.json", "chromium/starfield-bone.json")
    gtk = _md_block(s / "Starfield GTK Theme.md", "css", "### 3. Core GTK3 CSS Engine")
    f.copy(None, "gtk/gtk-3.0/gtk.css", gtk)
    f.sources.append("| kitty, vim, tmux, starship, oh-my-zsh, sourceview, vscode, brave/chromium, gtk3 | Starfield rice (same author as LinuxRicer) "
                     "| local | MIT (per file headers) | tmux compiled from starfield.tmux; "
                     "vim list-name fix from the bundled installer applied |")
    f.finish("Starfield", own=True)


def _with_flavor(script: Path, flavor: str) -> Path:
    tmp = Path(tempfile.mkdtemp(prefix="lr-sf-")) / script.name
    tmp.write_text(f"tmux set -gq @sf_flavor {flavor}\n" + script.read_text().replace("#!/usr/bin/env sh\n", "", 1))
    return tmp


def _copy_tree(f: Family, repo: Path, rels: list[str], prefix: str) -> None:
    for rel in rels:
        f.copy(repo / rel, f"{prefix}/{rel}")


def dracula() -> None:
    f = Family("dracula")
    r = CLONES / "dracula-vim"
    _copy_tree(f, r, ["colors/dracula.vim", "colors/dracula_base.vim", "autoload/dracula.vim",
                      "autoload/airline/themes/dracula.vim", "autoload/lightline/colorscheme/dracula.vim"], "vimrt")
    f.source("vim / neovim", "https://github.com/dracula/vim", r, "MIT")
    f.copy(CLONES / "dracula-kitty/dracula.conf", "kitty/dracula.conf")
    f.source("kitty", "https://github.com/dracula/kitty", CLONES / "dracula-kitty", "MIT")
    f.copy(CLONES / "dracula-alacritty/dracula.toml", "alacritty/dracula.toml")
    f.source("alacritty", "https://github.com/dracula/alacritty", CLONES / "dracula-alacritty", "MIT")
    f.sources.append("| tmux | (generated) | - | - | dracula/tmux is a set of shell scripts with live widgets; "
                     "the palette-generated bar is used instead |")
    f.finish("Dracula")


def gruvbox() -> None:
    f = Family("gruvbox")
    r = CLONES / "morhetz-gruvbox"
    _copy_tree(f, r, ["colors/gruvbox.vim", "autoload/gruvbox.vim", "autoload/airline/themes/gruvbox.vim",
                      "autoload/lightline/colorscheme/gruvbox.vim"], "vimrt")
    f.source("vim / neovim", "https://github.com/morhetz/gruvbox", r, "MIT/X11 (README)")
    at = CLONES / "alacritty-alacritty-theme"
    for v in ("dark", "light"):
        f.copy(at / f"themes/gruvbox_{v}.toml", f"alacritty/gruvbox-{v}.toml")
    f.source("alacritty", "https://github.com/alacritty/alacritty-theme", at, "Apache-2.0")
    f.sources.append("| tmux | (generated) | - | - | egel/tmux-gruvbox is GPL and script-based; the palette-generated bar is used |")
    f.finish("Gruvbox")


def tokyonight() -> None:
    f = Family("tokyonight")
    r = CLONES / "folke-tokyonight.nvim"
    ex = r / "extras"
    for v in ("night", "day"):
        f.copy(ex / f"vim/colors/tokyonight-{v}.vim", f"vimrt/colors/tokyonight-{v}.vim")
        f.copy(ex / f"kitty/tokyonight_{v}.conf", f"kitty/tokyonight-{v}.conf")
        f.copy(ex / f"alacritty/tokyonight_{v}.toml", f"alacritty/tokyonight-{v}.toml")
        f.copy(ex / f"tmux/tokyonight_{v}.tmux", f"tmux/tokyonight-{v}.conf")
        f.copy(ex / f"btop/tokyonight_{v}.theme", f"btop/tokyonight-{v}.theme")
        f.copy(ex / f"xfceterm/tokyonight_{v}.theme", f"xfce4-terminal/tokyonight-{v}.theme")
        f.copy(ex / f"konsole/tokyonight_{v}.colorscheme", f"konsole/tokyonight-{v}.colorscheme")
        f.copy(ex / f"tilix/tokyonight_{v}.json", f"tilix/tokyonight-{v}.json")
        f.copy(ex / f"yazi/tokyonight_{v}.toml", f"yazi/tokyonight-{v}.toml")
    f.source("vim, kitty, alacritty, tmux, btop, xfce4-terminal, konsole, tilix, yazi",
             "https://github.com/folke/tokyonight.nvim (extras/)", r, "Apache-2.0",
             "the tmux extra is plain tmux config despite its .tmux name")
    f.finish("Tokyo Night")


def rosepine() -> None:
    f = Family("rosepine")
    r = CLONES / "rose-pine-vim"
    for v, name in (("main", "rosepine"), ("dawn", "rosepine_dawn")):
        _copy_tree(f, r, [f"colors/{name}.vim", f"autoload/lightline/colorscheme/{name}.vim"], "vimrt")
        f.copy(CLONES / f"rose-pine-kitty/dist/{'rose-pine' if v == 'main' else 'rose-pine-dawn'}.conf", f"kitty/rose-pine-{v}.conf")
        f.copy(CLONES / f"rose-pine-alacritty/dist/{'rose-pine' if v == 'main' else 'rose-pine-dawn'}.toml",
               f"alacritty/rose-pine-{v}.toml")
        f.copy(CLONES / f"rose-pine-btop/{'rose-pine' if v == 'main' else 'rose-pine-dawn'}.theme", f"btop/rose-pine-{v}.theme")
        script = Path(tempfile.mkdtemp(prefix="lr-rp-")) / "rose-pine.tmux"
        script.write_text(f"tmux set -gq @rose_pine_variant {v}\n" +
                          (CLONES / "rose-pine-tmux/rose-pine.tmux").read_text().replace("#!/usr/bin/env bash\n", "", 1))
        f.copy(None, f"tmux/rose-pine-{v}.conf",
               f"# Rose Pine ({v}) for tmux, compiled from rose-pine.tmux (defaults) by LinuxRicer\n" + _tmux_compile(script))
    f.source("vim / neovim", "https://github.com/rose-pine/vim", r, "MIT")
    for app in ("kitty", "alacritty", "btop", "tmux"):
        f.source(app, f"https://github.com/rose-pine/{app}", CLONES / f"rose-pine-{app}", "MIT",
                 "compiled from the theme script against a private tmux server" if app == "tmux" else "")
    f.finish("Rose Pine")


def cybernetrunner() -> None:
    """The original CyberNetrunner-XFCE v3.2.0 extras: static configs only. Its HUD,
    launcher and conky controllers are Python/shell programs and are not shipped."""
    import zipfile
    f = Family("cybernetrunner")
    zpath = ROOT / "CyberNetrunner-XFCE-v3.2.0.zip"
    pre = "CyberNetrunner-XFCE-v3.2.0/"
    with zipfile.ZipFile(zpath) as z:
        def get(rel: str) -> str:
            return z.read(pre + rel).decode("utf-8")
        for rel, out in (("extras/kitty/cybernetrunner.conf", "kitty/cybernetrunner.conf"),
                         ("extras/tmux/cybernetrunner.conf", "tmux/cybernetrunner.conf"),
                         ("extras/ohmyzsh/cybernetrunner.zsh-theme", "ohmyzsh/cybernetrunner.zsh-theme"),
                         ("extras/rofi/cybernetrunner.rasi", "rofi/cybernetrunner.rasi"),
                         ("extras/conky/cybernetrunner.conf", "conky/cybernetrunner.conf"),
                         ("extras/mousepad/cybernetrunner.xml", "sourceview/cybernetrunner.xml"),
                         ("extras/xfce4-terminal/CyberNetrunner.theme", "xfce4-terminal/cybernetrunner.theme"),
                         ("extras/picom/picom.conf", "picom/picom.conf"),
                         ("extras/obsidian/CyberNetrunner/theme.css", "obsidian/theme.css"),
                         ("extras/obsidian/CyberNetrunner/manifest.json", "obsidian/manifest.json"),
                         ("extras/wallpapers/cyber-city.svg", "wallpapers/cyber-city.svg"),
                         ("extras/wallpapers/cyber-grid.svg", "wallpapers/cyber-grid.svg"),
                         ("LICENSE", "licenses/cybernetrunner.LICENSE")):
            text = get(rel)
            f.copy(None, out, level(text, PORT_BARS) if out == "obsidian/theme.css" else text)
    f.sources.append("| kitty, tmux, oh-my-zsh, rofi, conky, mousepad, xfce4-terminal, picom, obsidian, wallpapers | "
                     "CyberNetrunner XFCE theme v3.2.0 (same author as LinuxRicer; its look is inspired by [CyberArch-Shell](https://github.com/ARCANGEL0/CyberArch-Shell) by ARCANGEL0) | v3.2.0 | MIT | static files only; "
                     "cyberhud.py, cyberctl.py, conkyctl.py, rofi-launch.py and install scripts are not shipped |")
    f.finish("CyberNetrunner", own=True)


def main() -> int:
    if DEST.exists():
        shutil.rmtree(DEST)
    DEST.mkdir(parents=True)
    catppuccin()
    nord()
    starfield()
    cybernetrunner()
    dracula()
    gruvbox()
    tokyonight()
    rosepine()
    for p in sorted(DEST.rglob("*")):
        if p.is_file():
            p.chmod(0o644)
    n = sum(1 for p in DEST.rglob("*") if p.is_file())
    print(f"{n} files -> {DEST.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
