# Contributing to LinuxRicer

Thanks for wanting to help. This page covers how to run, test and package LinuxRicer, and what makes a change easy to accept.
Small fixes are just as welcome as new targets, and so are bug reports with a clear way to reproduce them.

- 🐛 [Reporting bugs](#reporting-bugs)
- 🛠️ [Running from source](#running-from-source)
- 🧪 [Testing](#testing)
- 🧩 [Adding a target](#adding-a-target)
- 🧰 [Developer tools](#developer-tools)
- 📦 [Packaging](#packaging)
- 🧹 [Code style](#code-style)
- 📬 [Sending a change](#sending-a-change)
- ⚖️ [Licensing of contributions](#licensing-of-contributions)

## Reporting bugs

Open an issue with the version (`linuxricer --version`), your distribution, desktop and session (X11 or Wayland), what you did, what you expected and what happened. If a target wrote something wrong, the file from the backup folder helps a lot. Security problems go through private reporting instead, see [SECURITY.md](SECURITY.md).

## Running from source

You need Python 3.11 or newer, GTK 4.14+, libadwaita 1.5+, PyGObject, pycairo and librsvg, all from your distribution:

```bash
sudo apt install python3-gi python3-gi-cairo python3-cairo gir1.2-gtk-4.0 gir1.2-adw-1 librsvg2-common
```

```bash
sudo pacman -S python-gobject python-cairo gtk4 libadwaita librsvg
```

Then run it straight from the checkout:

```bash
./bin/linuxricer
```

To try changes without touching your desktop, start it with a throw-away home. The session guard then refuses every settings write and command, and only files in the temporary folder change:

```bash
HOME=$(mktemp -d) ./bin/linuxricer
```

## Testing

```bash
GSETTINGS_BACKEND=memory python3 -m unittest discover -s tests
```

The tests run in a throw-away HOME with GSettings in memory and the session bus disconnected, so they can't touch your desktop. They cover managed blocks, INI/TOML/JSONC edits, `$HOME` confinement, symlinks, archive attacks, hostile rice imports and palette names, the session guard, apply, re-apply and restore round trips, user-edit conflicts, every target with every preset, the Obsidian CSS parser, the Wildstyle recolouring, official-port selection, and that every official tmux config loads in a private tmux server.

`tests/test_engine.py` breaks things on purpose: an apply killed at every step, damaged files, a full disk, another program that interferes, two processes at once. `tests/test_ui.py` drives the real window on a virtual display and is skipped without `xvfb`:

```bash
sudo apt install xvfb
```

A new test file starts with `from _isolated import TMP_HOME`, before anything from `linuxricer`.

Before sending a change that touches a generator, also look at its output: open the app from a throw-away HOME, click your target under *Apps* and read *What will change*.

## Adding a target

1. Create a `Module` subclass in the matching file in `linuxricer/modules/` with metadata, `options` and `plan(ctx)`. `plan` only returns actions; it never writes anything itself.
2. Add it to that file's `MODULES` list.
3. Draw it in `ui/screens.py`: a small function that builds its window from the pieces in `ui/scene.py`, in the colours and options of the rice. A test fails while it is missing.
4. Use `fsutil.upsert_block()` for the user's own config file, and write the theme into a file of your own.
5. A `Command` is a reload that undo can simply run again, or has an `undo`, or says in `keeps` what undo leaves behind. A test checks it.
6. If the program reads its theme only when it starts, add its process name to `restart`. If it can say whether it took the theme, implement `check()`.
7. Anything from the rice that ends up in a config file must be a validated value: a palette role, a number, an option choice.

The controls for its options, the review, snapshots and undo come for free. [ARCHITECTURE.md](ARCHITECTURE.md) explains the pieces.

## Developer tools

| Command | What it does |
|---|---|
| `python3 tools/make_icons.py` | regenerate the symbolic icons and the app icon |
| `python3 tools/snapshot.py OUTDIR [RICE]` | pictures of every place in the window, in a throw-away HOME; `--docs` makes the ones in the README |
| `python3 tools/render_gtk3.py OUTDIR "Starfield Void"` | render GTK3 Mousepad and Thunar mock-ups with the generated GTK theme |
| `python3 tools/render_tmux.py OUT.png PRESET` | render the real tmux status line of a preset |
| `python3 tools/render_prompt.py OUT.png PRESET` | render the Oh My Zsh prompts of a preset |
| `python3 tools/import_ports.py` | re-import the official ports from upstream clones (see the script's header) |
| `python3 tools/import_obsidian_themes.py SOURCE_DIR` | re-import the bundled Obsidian themes |
| `python3 tools/bundle_themes.py` | pack the checked icon and GTK themes installed on your machine |
| `python3 tools/build_fonts.py` | pack your installed fonts into per-family zips for *Install font files…* |
| `python3 tools/third_party_licenses.py` | rebuild THIRD_PARTY_LICENSES.md after an import |

`bundle_themes.py` only packs themes listed in its `KNOWN` table, where the author and licence were checked by hand. Add a theme there, with its upstream and licence, before bundling it.

## Packaging

```bash
python3 tools/build_packages.py
```

It builds, in `dist/`, the Debian package (`linuxricer_<ver>_all.deb`), the Arch package (`linuxricer-<ver>-1-any.pkg.tar.zst`), a source zip and a git bundle, using only `dpkg-deb`, `fakeroot`, `tar`, `zstd` and `git`. Both packages install with `install.sh --system` and carry LICENSE, NOTICE, TRADEMARKS.md and THIRD_PARTY_LICENSES.md. On Arch, `packaging/PKGBUILD` builds with `makepkg` instead.

The packages are reproducible: every date in them is the date of the commit, so building the same commit again with the same tools gives the same `.deb`, Arch package and source zip. Compare them with the `SHA256SUMS` of a release to check that it was built from this source.

The version lives in `linuxricer/__init__.py`, `packaging/PKGBUILD` and the release list in `data/io.github.hexrelic.LinuxRicer.metainfo.xml`.

## Code style

- Python 3.11, standard library only, plus PyGObject and pycairo. No pip dependencies.
- Lines up to 120 characters; `ruff` with its defaults is fine if you use it.
- Read [ARCHITECTURE.md](ARCHITECTURE.md) first, especially the design rules.
- Commands are argv lists, never shell strings.
- Imports go one way: `ui`, `engine`, `modules`, `core`. No GTK below `ui`.
- No network access. The two exceptions are `core/fonts.py` and `core/fetch.py`, both with pinned files; a new one needs a very good reason. Tests can't reach the internet.
- Anything from an imported file is untrusted until `Rice.load_dict()` has checked it.

## Sending a change

1. Open an issue first for anything bigger than a small fix, so we can agree on the approach.
2. Keep a pull request to one topic.
3. Add or update tests.
4. Update the docs if behaviour changes.
5. Say in the description how you tested it, and on which desktop.

## Licensing of contributions

LinuxRicer is published under the [GNU General Public License v3.0 or later](LICENSE). By sending a contribution you confirm that you wrote it (or have the right to submit it), and you agree that it is distributed under that license and that the maintainer may also license it under other terms. You keep the copyright of your contribution, and you'll be credited in the release notes.

Themes and ports by other people need their author, upstream and licence recorded (see [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md)), and the licence must allow redistribution.
