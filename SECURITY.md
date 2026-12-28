# Security

How to report a vulnerability in LinuxRicer, and what LinuxRicer does to keep your machine safe.
It edits your personal configuration and runs the programs you theme, so a mistake here can mean lost settings or a command you never asked for.

- 📮 [Reporting a vulnerability](#reporting-a-vulnerability)
- ✅ [Supported versions](#supported-versions)
- 🛡️ [Security model](#security-model)
- 💾 [Data LinuxRicer keeps](#data-linuxricer-keeps)
- ⚠️ [Known limits](#known-limits)
- 🎯 [What counts as a vulnerability](#what-counts-as-a-vulnerability)

## Reporting a vulnerability

Please don't open a public issue for a security problem. Use GitHub's private reporting instead: open the repository's **Security** tab and click **Report a vulnerability**. Only the maintainer can see what you send there.

It helps a lot if you include:

- the LinuxRicer version (`linuxricer --version`), your distribution and desktop,
- what an attacker needs to start with (a rice file you import, a theme archive, a local account),
- steps to reproduce it, or a short description of what goes wrong.

You'll get a first answer within 30 days. Once a fix is released, the advisory is published with credit to you, unless you'd rather stay anonymous.

## Supported versions

Only the latest release gets security fixes.

## Security model

| Area | What LinuxRicer does | Where |
|---|---|---|
| Network | No telemetry, update checks or crash reports. Links open in your browser only when you click them. Two things are downloaded, both from GitHub over HTTPS. *Fonts*: a rice names a font, and only a family on the app's own list is fetched, each file pinned by commit, size and SHA-256, redirects refused; what doesn't match is never written. A rice can't add to the list or give an address, and Settings can make LinuxRicer ask first or never do it. *tmux plugins*, opt-in: *Install TPM and tmux-autoreload* clones both at pinned commits (or downloads a tarball checked against a pinned SHA-256) and runs TPM's `install_plugins`. | `core/fonts.py`, `core/fetch.py` |
| Packages | Only from your distribution's repositories or Flathub, with the native tool and a fixed list of package names. By default the command is only shown; running it needs an opt-in in Settings and `pkexec` approval. | `core/packages.py` |
| Processes | argv lists only (`shell=False`), resolved executables, timeouts. The only shell script is the fixed one for root, see *System files*. Reload signals go only to your own processes, by exact name. | `core/runner.py` |
| Files | Writes stay inside `$HOME`, after symlinks are resolved. Writes are atomic and new files are never executable. App folders are created 0700. | `core/fsutil.py`, `core/paths.py` |
| System files | The login screens, GRUB and Plymouth only, only when *Allow changes outside my own folder* is on, always through `pkexec`, and backed up first. One fixed script does all of a target's changes; paths are its arguments and never part of it, and every file is compared with a SHA-256 sum after it was copied out of reach of your account. Files and commands must be on a fixed list, which is checked again on undo, so an edited backup manifest can't install anything else as root. Programs run as root come from the system folders, never from `$PATH`. Boot menu and splash are never ticked automatically, and go back at once if generating them fails. | `core/privileged.py`, `core/executor.py` |
| Snow and fireworks | Off until you switch them on. Two GNOME Shell extensions or a small overlay program, all part of LinuxRicer: they open no network connection and read no files of yours, clicks go through them, and a test checks their code for both. On Sway and Hyprland the overlay asks the compositor for window positions over its local socket. | `data/effects/`, `core/sky.py` |
| Undo | Every apply is a transaction with the previous bytes and setting values. Restore keeps your later edits in a `conflicts/` folder. Backup copies have a checksum, and a damaged one is never restored. | `core/executor.py`, `core/history.py` |
| Snapshots | Every launch snapshots every managed file and setting before anything can change; the first is pinned as *Original setup*. | `engine/snapshot.py` |
| Session guard | If `$HOME` isn't the account's real home (tests, sandboxes, previews), every settings write, system file and command is refused, so settings can't be read from one profile and written into another. | `core/actions.py`, `core/executor.py` |
| Rice and palette imports | Size-limited JSON, validated key by key. Unknown keys are dropped. Strings from imported files may not contain `/` or line breaks. A rice can't choose what gets themed on your machine. Palette names are reduced to one line of plain characters, because they appear in comments of generated configs. | `core/state.py`, `core/palette.py` |
| Rice packs | Only `rice.json`, `wallpaper.*` and `fonts.txt` are read. The wallpaper must decode as an image, is size-limited and goes only into LinuxRicer's wallpaper folder. | `core/pack.py` |
| Archives | Theme and font archives: no absolute paths, `..`, hard links or devices. Symlinks only when relative and inside the theme, created after the files and never through another link. Size and count limits. Nothing becomes executable and bundled scripts are ignored. An existing theme is moved aside, not deleted. The themes that come with LinuxRicer are unpacked by the same code, and never over a theme of yours. | `core/archive.py`, `core/bundled.py` |
| Helper processes | The previews and the timer for day and night start Python with `-P`. It never loads a module from the folder LinuxRicer was started from, so a file called `json.py` among your downloads is not run. | `preview/__init__.py`, `engine/daynight.py` |
| Bundled themes | Data files only (colour files, tmux `.conf`, Vim colour schemes, CSS, JSON, XML), with upstream, commit and licence recorded. Remote `@import` and `url(http...)` are removed from Obsidian CSS at import. Upstream theme scripts are turned into static options at build time and never shipped. | `tools/import_ports.py`, `tools/import_obsidian_themes.py` |
| CSS parsing | Obsidian CSS is parsed without `eval`; `calc()` goes through an AST walker for numbers only, and `var()` resolution is bounded. | `core/obsidian_themes.py` |
| App themes | Custom app themes are CSS only, at most 512 KB. GTK CSS can't run code. | `ui/style.py` |
| Flatpak apps | The target *All other Flatpak apps* adds read-only access to the theme folders, `~/.config/gtk-4.0` and `~/.config/kdeglobals` for all of them, in the file `flatpak override --user` writes. Nothing is opened for writing, what you refused stays refused, and `~/.config/gtk-3.0` stays closed because file managers keep bookmarks there. | `core/flatpak.py` |
| AI assistants | Their settings files can hold keys. Only the key that selects the theme is changed, the result is parsed and compared, and the file stays as it was if anything else would differ. Hermes' `config.yaml` is never written or copied. ChatGPT's `config.toml` and the database of OpenCode Desktop are never copied either: a backup has only the old value of the theme. The theme for Claude Desktop is a mod, a script that Claude Code runs: it is a fixed text with a table of `#rrggbb` values, off by default, and shown in the review. | `modules/ai.py`, `core/appsettings.py` |
| Background switching | Automatic light and dark uses a systemd user timer that runs the app without a window; it refuses to run as root and never writes system files. Its service can't open network sockets and can't gain privileges. | `engine/daynight.py` |
| Root | LinuxRicer refuses to run as root. | `__main__.py` |
| Interrupted or simultaneous changes | One lock for every process that changes something. A change that was cut short is taken back at the next start. LinuxRicer's own files keep a last good copy. | `core/lock.py`, `core/history.py`, `core/store.py` |
| Logs | A local rotating log in `~/.local/state/linuxricer/`, which you can turn off or clear in Settings. | `core/log.py` |

## Data LinuxRicer keeps

- `~/.config/linuxricer/`: settings, your current rice, what *Apply Rice* includes, custom app themes, generated prompt configs
- `~/.local/share/linuxricer/`: saved rices, generated wallpapers, exported themes, themes that were replaced
- `~/.local/state/linuxricer/`: backups and undo history, the record of what is applied, the log

Backups contain copies of the config files LinuxRicer changed. If those files hold secrets (a token in `~/.zshrc` or in the settings of an AI assistant, say), so do the backups. They stay in a 0700 folder on your machine.

## Known limits

- LinuxRicer changes files that other programs execute: shell rc files, tmux.conf, Vim and Lua configs, and the mod for Claude Desktop if you switch it on. What it writes there is generated from validated data, but a bug in a generator would land in those files.
- Applying a target runs the reload command of the program it themes (for example `swaymsg reload`, `pkill -USR1 -x kitty`).
- The opt-in tmux plugin install runs TPM's own installer, which then installs the plugins listed in your tmux.conf. LinuxRicer pins TPM and tmux-autoreload, not the other plugins you list.
- Backups are not encrypted.
- Getting a font tells GitHub your IP address and which font you asked for. Choose *Keep my own font* in Settings if you don't want that.

## What counts as a vulnerability

Yes, please report:

- a rice, palette, rice pack, theme archive or font archive that makes LinuxRicer write outside `$HOME`, add a command to a config, or run anything,
- a way to make LinuxRicer download anything but the fonts on its list and, if you switched them on, the tmux plugins,
- an undo or restore that loses data it said it kept,
- anything that gets root without the `pkexec` prompt.

Probably not a LinuxRicer problem:

- bugs in the programs LinuxRicer themes (report those upstream),
- things that need your own account or root to begin with,
- risks you turned on yourself in the settings, such as running package installs or system changes.
