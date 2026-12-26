#!/usr/bin/env python3
"""Write linuxricer/data/fonts.json: the free fonts LinuxRicer can get by itself.

    python3 tools/pin_fonts.py [--cache DIR] [--all]

Every file is pinned: repository, commit, path, size and SHA-256. The app only
ever downloads what is in this list (core/fonts.py). This tool fetches the
files once to measure them, and checks with fontconfig that a family is really
called what the rices call it. Nothing it downloads ends up in the repository.
A family that is in the list with the same files and the same commit keeps its
entry and is not fetched again, unless --all is given.

To take a newer version, change the commit in REPOS and run it again.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "linuxricer" / "data" / "fonts.json"

REPOS = {
    "google": {"page": "https://github.com/google/fonts", "raw": "https://raw.githubusercontent.com/google/fonts/",
               "commit": "ba5b6e57f9ba58c967fbe54dafb5eaa12fcc77c9"},
    "urw": {"page": "https://github.com/ArtifexSoftware/urw-base35-fonts", "raw": "https://raw.githubusercontent.com/ArtifexSoftware/urw-base35-fonts/",
            "commit": "3c0ba3b5687632dfc66526544a4e811fe0ec0cd9"},
    "nerd": {"page": "https://github.com/ryanoasis/nerd-fonts", "raw": "https://raw.githubusercontent.com/ryanoasis/nerd-fonts/",
             "commit": "fa7b859994228a9c8759f99c55a8d31ee92a1b5e"},  # v3.4.0
}
FOUR = ("Regular", "Italic", "Bold", "BoldItalic")


def var(folder: str, name: str, axes: str = "wght", italic: bool = True) -> list[str]:
    """A variable font: one file has every weight."""
    return [f"ofl/{folder}/{name}[{axes}].ttf"] + ([f"ofl/{folder}/{name}-Italic[{axes}].ttf"] if italic else []) + [f"ofl/{folder}/OFL.txt"]


def four(folder: str, name: str, faces=FOUR) -> list[str]:
    return [f"ofl/{folder}/{name}-{f}.ttf" for f in faces] + [f"ofl/{folder}/OFL.txt"]


def urw(name: str, regular: str = "Regular") -> list[str]:
    return [f"fonts/{name}-{f}.ttf" for f in (regular, "Italic", "Bold", "BoldItalic")] + ["fonts/LICENSE", "fonts/COPYING"]


OFL, AGPL, MIT, APACHE = "OFL-1.1", "AGPL-3.0 with font exception", "MIT", "Apache-2.0"
# family: (kind, repository, licence, files)
FONTS = {
    "Alegreya Sans": ("sans", "google", OFL, four("alegreyasans", "AlegreyaSans")),
    "Anton": ("display", "google", OFL, four("anton", "Anton", ("Regular",))),
    "B612": ("sans", "google", OFL, four("b612", "B612")),
    "B612 Mono": ("mono", "google", OFL, four("b612mono", "B612Mono")),
    "Balsamiq Sans": ("sans", "google", OFL, four("balsamiqsans", "BalsamiqSans")),
    "Barlow Semi Condensed": ("sans", "google", OFL, four("barlowsemicondensed", "BarlowSemiCondensed")),
    "Cabin": ("sans", "google", OFL, var("cabin", "Cabin", "wdth,wght")),
    "Caesar Dressing": ("display", "google", OFL, four("caesardressing", "CaesarDressing", ("Regular",))),
    "Cantarell": ("sans", "google", OFL, four("cantarell", "Cantarell")),
    "Cascadia Code": ("mono", "google", OFL, var("cascadiacode", "CascadiaCode")),
    "Cascadia Mono": ("mono", "google", OFL, var("cascadiamono", "CascadiaMono")),
    "Chakra Petch": ("sans", "google", OFL, four("chakrapetch", "ChakraPetch")),
    "Chango": ("display", "google", OFL, four("chango", "Chango", ("Regular",))),
    "Charis SIL": ("serif", "google", OFL, four("charissil", "CharisSIL")),
    "Cherry Bomb One": ("display", "google", OFL, four("cherrybombone", "CherryBombOne", ("Regular",))),
    "Cinzel": ("display", "google", OFL, var("cinzel", "Cinzel", italic=False)),
    "ComicShannsMono Nerd Font Mono": ("mono", "nerd", MIT, [
        *(f"patched-fonts/ComicShannsMono/ComicShannsMonoNerdFontMono-{f}.otf" for f in ("Regular", "Bold")), "patched-fonts/ComicShannsMono/LICENSE.md"]),
    "Courier Prime": ("mono", "google", OFL, four("courierprime", "CourierPrime")),
    "Creepster": ("display", "google", OFL, four("creepster", "Creepster", ("Regular",))),
    "EB Garamond": ("serif", "google", OFL, var("ebgaramond", "EBGaramond")),
    "Elsie Swash Caps": ("display", "google", OFL, four("elsieswashcaps", "ElsieSwashCaps", ("Regular", "Black"))),
    "FantasqueSansM Nerd Font Mono": ("mono", "nerd", OFL, [
        *(f"patched-fonts/FantasqueSansMono/{f}/FantasqueSansMNerdFontMono-{f}.ttf" for f in ("Regular", "Bold")),
        "patched-fonts/FantasqueSansMono/Regular/OFL.txt"]),
    "Federo": ("display", "google", OFL, four("federo", "Federo", ("Regular",))),
    "Fira Code": ("mono", "google", OFL, var("firacode", "FiraCode", italic=False)),
    "Fredoka": ("sans", "google", OFL, var("fredoka", "Fredoka", "wdth,wght", italic=False)),
    "Fugaz One": ("display", "google", OFL, four("fugazone", "FugazOne", ("Regular",))),
    "Gelasio": ("serif", "google", OFL, var("gelasio", "Gelasio")),
    "Gloock": ("display", "google", OFL, four("gloock", "Gloock", ("Regular",))),
    "Grenze Gotisch": ("display", "google", OFL, var("grenzegotisch", "GrenzeGotisch", italic=False)),
    "IBM Plex Mono": ("mono", "google", OFL, four("ibmplexmono", "IBMPlexMono")),
    "IM FELL English SC": ("display", "google", OFL, ["ofl/imfellenglishsc/IMFeENsc28P.ttf", "ofl/imfellenglishsc/OFL.txt"]),
    "Inter": ("sans", "google", OFL, var("inter", "Inter", "opsz,wght")),
    "Iosevka Charon Mono": ("mono", "google", OFL, four("iosevkacharonmono", "IosevkaCharonMono")),
    "JetBrains Mono": ("mono", "google", OFL, var("jetbrainsmono", "JetBrainsMono")),
    "Jost": ("sans", "google", OFL, var("jost", "Jost")),
    "Kaisei Decol": ("display", "google", OFL, four("kaiseidecol", "KaiseiDecol", ("Bold",))),
    "League Gothic": ("display", "google", OFL, var("leaguegothic", "LeagueGothic", "wdth", italic=False)),
    "Lilita One": ("display", "google", OFL, four("lilitaone", "LilitaOne", ("Regular",))),
    "Limelight": ("display", "google", OFL, four("limelight", "Limelight", ("Regular",))),
    "Londrina Solid": ("display", "google", OFL, four("londrinasolid", "LondrinaSolid", ("Regular", "Black"))),
    "M PLUS 1 Code": ("mono", "google", OFL, var("mplus1code", "MPLUS1Code", italic=False)),
    "Macondo": ("display", "google", OFL, four("macondo", "Macondo", ("Regular",))),
    "Michroma": ("display", "google", OFL, four("michroma", "Michroma", ("Regular",))),
    "Mountains of Christmas": ("display", "google", APACHE + " (its folder in the repository); OFL-1.1 (the font file itself)", [
        *(f"apache/mountainsofchristmas/MountainsofChristmas-{f}.ttf" for f in ("Regular", "Bold")), "apache/mountainsofchristmas/LICENSE.txt"]),
    "Nimbus Sans": ("sans", "urw", AGPL, urw("NimbusSans")),
    "Noto Sans": ("sans", "google", OFL, var("notosans", "NotoSans", "wdth,wght")),
    "Nunito": ("sans", "google", OFL, var("nunito", "Nunito")),
    "Nunito Sans": ("sans", "google", OFL, var("nunitosans", "NunitoSans", "YTLC,opsz,wdth,wght")),
    "Open Sans": ("sans", "google", OFL, var("opensans", "OpenSans", "wdth,wght")),
    "Overpass": ("sans", "google", OFL, var("overpass", "Overpass")),
    "P052": ("serif", "urw", AGPL, urw("P052", "Roman")),
    "Poppins": ("sans", "google", OFL, four("poppins", "Poppins")),
    "Protest Riot": ("display", "google", OFL, four("protestriot", "ProtestRiot", ("Regular",))),
    "Quattrocento Sans": ("sans", "google", OFL, four("quattrocentosans", "QuattrocentoSans")),
    "Quicksand": ("sans", "google", OFL, var("quicksand", "Quicksand", italic=False)),
    "Rakkas": ("display", "google", OFL, four("rakkas", "Rakkas", ("Regular",))),
    "Reggae One": ("display", "google", OFL, four("reggaeone", "ReggaeOne", ("Regular",))),
    "Rowdies": ("display", "google", OFL, four("rowdies", "Rowdies", ("Regular", "Bold"))),
    "Sedgwick Ave Display": ("display", "google", OFL, four("sedgwickavedisplay", "SedgwickAveDisplay", ("Regular",))),
    "Share Tech Mono": ("mono", "google", OFL, four("sharetechmono", "ShareTechMono", ("Regular",))),
    "Sometype Mono": ("mono", "google", OFL, var("sometypemono", "SometypeMono")),
    "Source Sans 3": ("sans", "google", OFL, var("sourcesans3", "SourceSans3")),
    "Special Elite": ("display", "google", APACHE, ["apache/specialelite/SpecialElite-Regular.ttf", "apache/specialelite/LICENSE.txt"]),
    "Tektur": ("display", "google", OFL, var("tektur", "Tektur", "wdth,wght", italic=False)),
    "Victor Mono": ("mono", "google", OFL, var("victormono", "VictorMono")),
    "Vollkorn": ("serif", "google", OFL, var("vollkorn", "Vollkorn")),
    "VT323": ("display", "google", OFL, four("vt323", "VT323", ("Regular",))),
    "Xanh Mono": ("mono", "google", OFL, four("xanhmono", "XanhMono", ("Regular", "Italic"))),
    "Zen Maru Gothic": ("sans", "google", OFL, four("zenmarugothic", "ZenMaruGothic", ("Medium", "Bold"))),
}
# Fonts that may not be passed on (they belong to Apple, Microsoft and others), or that are not in the list above, and
# what is used instead: the first one on this computer, else the first one LinuxRicer can get. The same design or the
# same measurements where there is one: Georgia, Helvetica and Palatino as in fontconfig's 30-metric-aliases.conf.
LIKE = {
    "Avenir": ["Avenir Next", "Nunito Sans"],
    "Avenir Next": ["Avenir", "Nunito Sans"],
    "BlinkMacSystemFont": ["Segoe UI", "Selawik", "Open Sans"],
    "Book Antiqua": ["P052"],
    "Charter": ["Charis SIL"],
    "Comic Shanns Mono": ["ComicShannsMono Nerd Font Mono"],
    "ComicShannsMono Nerd Font Mono": ["ComicShannsMono Nerd Font", "Comic Shanns Mono"],
    "Fantasque Sans Mono": ["FantasqueSansM Nerd Font Mono"],
    "FantasqueSansM Nerd Font Mono": ["FantasqueSansM Nerd Font", "Fantasque Sans Mono"],
    "Georgia": ["Gelasio"],
    "Gill Sans": ["Gill Sans MT", "Cabin"],
    "Helvetica": ["Nimbus Sans", "TeX Gyre Heros"],
    "Helvetica Neue": ["Nimbus Sans", "TeX Gyre Heros"],
    "Iosevka": ["Iosevka Nerd Font", "Iosevka Term", "Iosevka Charon Mono"],
    "Iowan Old Style": ["P052", "TeX Gyre Pagella"],
    "JetBrains Mono": ["JetBrainsMono Nerd Font"],
    "JetBrainsMono Nerd Font": ["JetBrains Mono"],
    "Palatino": ["Palatino Linotype", "P052", "TeX Gyre Pagella"],
    "Palatino Linotype": ["Palatino", "P052", "TeX Gyre Pagella"],
    "Segoe UI": ["Selawik", "Open Sans"],
    "Segoe UI Variable": ["Segoe UI", "Selawik", "Open Sans"],
    "Segoe UI Variable Text": ["Segoe UI Variable", "Segoe UI", "Selawik", "Open Sans"],
    "Seravek": ["Source Sans 3", "Source Sans Pro"],
    "SF Mono": ["Cascadia Code"],
    "SF Pro Display": ["Inter"],
    "SF Pro Text": ["Inter"],
    "SFMono-Regular": ["SF Mono", "Cascadia Code"],
    "Source Sans Pro": ["Source Sans 3"],
}


def fetch(repo: str, path: str, cache: Path) -> bytes:
    kept = cache / repo / path
    if not kept.is_file():
        r = REPOS[repo]
        with urllib.request.urlopen(f"{r['raw']}{r['commit']}/{urllib.parse.quote(path)}", timeout=60) as got:  # noqa: S310 - fixed https URL
            data = got.read()
        kept.parent.mkdir(parents=True, exist_ok=True)
        kept.write_bytes(data)
    return kept.read_bytes()


def says(font: Path) -> str:
    """The copyright line inside a font. For licences that come with a form to fill in, as Apache's does."""
    from fontTools.ttLib import TTFont  # python3-fonttools; only needed here
    line = TTFont(font, lazy=True)["name"].getDebugName(0) or ""
    return " ".join(line.split())


def unchanged() -> dict:
    """The entries of the list that are still right: same repository, commit, licence and files."""
    old = json.loads(OUT.read_text(encoding="utf-8"))
    return {n: f for n, f in old["fonts"].items() if n in FONTS and old["repos"].get(f["repo"]) == REPOS[f["repo"]]
            and (f["kind"], f["repo"], f["license"], [x["path"] for x in f["files"]]) == FONTS[n] and "[name of" not in f["copyright"]}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cache", type=Path, help="keep the downloads here")
    ap.add_argument("--all", action="store_true", help="fetch and measure every file again")
    a = ap.parse_args()
    cache = a.cache or Path(tempfile.mkdtemp(prefix="lr-pin-fonts-"))
    kept = {} if a.all else unchanged()
    jobs = sorted({(repo, p) for family, (_k, repo, _l, files) in FONTS.items() if family not in kept for p in files})
    with ThreadPoolExecutor(8) as pool:
        got = dict(zip(jobs, pool.map(lambda j: fetch(*j, cache), jobs)))
    fonts, wrong = {}, []
    for family, (kind, repo, licence, files) in sorted(FONTS.items()):
        if family in kept:
            fonts[family] = kept[family]
            continue
        entries = []
        for p in files:
            data = got[(repo, p)]
            entries.append({"path": p, "size": len(data), "sha256": hashlib.sha256(data).hexdigest()})
            if p.endswith((".ttf", ".otf")):
                names = subprocess.run(["fc-scan", "-f", "%{family}\n", str(cache / repo / p)], capture_output=True, text=True, check=True).stdout
                if family not in {n for ln in names.splitlines() for n in ln.split(",")}:
                    wrong.append(f"{p} is called {sorted(set(names.splitlines()))}, not {family}")
        text = next(got[(repo, p)] for p in files if p.endswith((".txt", ".md", "LICENSE"))).decode("utf-8", "replace")
        text = text.replace("Beltr\ufffdn", "Beltrán").replace("Copyright \ufffd", "Copyright ©")  # Macondo's own file lost these letters
        who = re.search(r"^\s*(Copyright .*?)\s*$", text, re.M)
        owner = who.group(1) if who and licence != AGPL else "(URW)++ Design & Development"
        if "[name of" in owner:
            owner = says(cache / repo / next(p for p in files if p.endswith((".ttf", ".otf"))))
        fonts[family] = {"kind": kind, "repo": repo, "license": licence, "copyright": owner, "files": entries}
        print(f"{family:24} {sum(e['size'] for e in entries) / 1e6:5.2f} MB  {fonts[family]['copyright'][:90]}")
    lost = [f"{k} has nothing to use instead" for k, v in LIKE.items() if k not in fonts and not any(x in fonts for x in v)]
    if wrong or lost:
        print(*wrong, *lost, sep="\n", file=sys.stderr)
        return 1
    data = {"format": "linuxricer-fonts", "repos": REPOS, "fonts": fonts, "like": LIKE}
    OUT.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(fonts)} families, {sum(len(f['files']) for f in fonts.values())} files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
