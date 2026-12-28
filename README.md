<p align="center"><img src="docs/assets/banner.png" alt="LinuxRicer" width="720"></p>
<p align="center">Still in Beta</p>

# LinuxRicer

Rice your whole Linux desktop from one app: pick a palette, fonts, a wallpaper and a style, and LinuxRicer writes matching configs for your desktop, terminals, shells, editors, bars, launchers and browsers.
You see every change before it happens, and every change can be undone.

🌐 **Website: [hexrelic.github.io/linuxricer](https://hexrelic.github.io/linuxricer/)** ([italiano](https://hexrelic.github.io/it/linuxricer/))

- 🖼️ [What it does](#what-it-does)
- 📦 [Install](#install)
- 🚀 [First run](#first-run)
- 📚 [Documentation](#documentation)
- 🔐 [Security and privacy](#security-and-privacy)
- 🚧 [Status and limits](#status-and-limits)
- 🤖 [AI disclosure](#ai-disclosure)
- 🤝 [Contributing](#contributing)
- ⚖️ [License and legal](#license-and-legal)

<p align="center"><img src="docs/assets/screenshot-look.png" alt="LinuxRicer: a live desktop on a monitor, rices in boxes on the counter below it" width="860"></p>

## What it does

- **You see it first.** A live desktop shows your colours, fonts, wallpaper and themes while you change them, and every app has a drawing of itself in your rice. A line across the screen compares it with the desktop you have now.
- **One palette for everything.** 36 built-in palettes plus one for each bundled Obsidian theme, an editor for every colour role and all 16 ANSI colours, contrast checks, and a palette from your wallpaper.
- **Snow and fireworks.** The Christmas rice can let it snow over your windows, the New Year rice lights fireworks and counts down at midnight. On GNOME, Xfce, KDE Plasma, Cinnamon, Hyprland and Sway; off until you switch it on.
- **The login screen too.** GDM, LightDM, SDDM and others can wear your rice, without replacing a file of your system.
- **87 targets.** GTK and libadwaita, GNOME Shell, Xfce, Hyprland, i3 and Sway (with SwayFX corners), COSMIC, KDE colours, Waybar, Rofi, ten terminals, Zsh, Oh My Zsh, Starship, Fish, tmux, Vim and Neovim, VS Code, Obsidian, Joplin, Firefox and Chromium browsers, Thunderbird, LibreOffice, Claude, OpenCode and Hermes, every other Flatpak app, and more. The [user guide](docs/USER-GUIDE.md#supported-targets) has the full list.
- **Official ports.** Catppuccin, Nord, Dracula, Gruvbox, Tokyo Night, Rosé Pine and Starfield palettes use those themes' own files for tmux, Vim, kitty, Alacritty, btop and others.
- **Rices.** 114 of them, sorted by colour: 24 presets and 90 made from Obsidian themes. Save your own, take only parts of another, share one as a single `.lrpack` file.
- **Generated themes.** A full GTK 2/3/4 theme with window frames for Xfce and MATE and a panel for Cinnamon, folder icons in your accent, a cursor theme, 45 wallpaper styles, and opt-in GRUB and Plymouth themes.
- **26 drawn looks, each by day and by night.** An Italian pocket comic, an anime dusk, a shadow theatre, a train yard, a Christmas village, an opera house in a lake, a castle, a volcano, a koi pond, a Greek vase, a film noir, a library, an emergency room, a glass tunnel under a reef, a valley full of balloons, and eleven more. Each draws its own windows, menus, dock, folders, prompts and wallpaper, and the icons of all your apps.
- **Day and night.** One button turns any rice around, light or dark. Or let it happen on a schedule, or at sunset.
- **A safety net.** A snapshot of your setup every time the app opens, a pinned *Original setup*, and undo for every apply. An apply that is cut short is taken back at the next start.
- **It checks its own work.** LinuxRicer looks again after applying, tells you when another program changed something, and can put it back.

<p align="center"><img src="docs/assets/drawn-rices.png" alt="The 26 drawn looks, from Fumetti to Cappadocia, each cut in two: by day on the left, by night on the right" width="860"></p>

| Every app in your rice | Rices by colour | Now and new |
|---|---|---|
| <img src="docs/assets/screenshot-apps.png" alt="The Apps page: a drawing of every app" width="280"> | <img src="docs/assets/screenshot-rices.png" alt="The Rices page" width="280"> | <img src="docs/assets/screenshot-compare.png" alt="The line that compares the desktop now with the new one" width="280"> |

Want to see it on your desktop? The [screenshots](docs/screenshots/README.md) show four rices on Xfce, GNOME, KDE Plasma, Cinnamon, MATE, i3 and Sway.

## Install

You need Python 3.11+, GTK 4.14+, libadwaita 1.5+, PyGObject, pycairo and librsvg. That covers Debian 13, Ubuntu 24.04+, Linux Mint 22+, Fedora 40+ and Arch. Packages are on the releases page. To get updates with the rest of your system, add HexRelic's signed apt or pacman repository instead, as described in the [user guide](docs/USER-GUIDE.md#package-repositories).

Debian, Ubuntu and Mint:

```bash
sudo apt install ./linuxricer_1.12.2_all.deb
```

Arch:

```bash
sudo pacman -U linuxricer-1.12.2-1-any.pkg.tar.zst
```

Any distribution, just for your user (into `~/.local`, no root):

```bash
./install.sh
```

`./install.sh --uninstall` removes a user install and keeps your rices and backups. To run from the source tree without installing, use `./bin/linuxricer`.

If god forbid (lmao) you use Windows, there is [a version for it](https://github.com/HexRelic/WindowsRicer) too.

## First run

LinuxRicer starts from the GTK theme you already use, and changes nothing until you apply something.

1. Pick a rice from the counter, or change the colours, wallpaper and fonts of your own.
2. Press **Compare** and drag the line to see now and new side by side.
3. Under **Apps**, open one and read *What will change*, or switch it off.
4. Press **Apply** (`Ctrl+Enter`). You see every file, setting and command first.
5. Don't like it? Press **Undo**, or go back to your original setup from the menu.

## Documentation

- [User guide](docs/USER-GUIDE.md): every page and feature, where files live, troubleshooting
- [Screenshots](docs/screenshots/README.md): Xfce, GNOME, KDE Plasma, Cinnamon, MATE, i3 and Sway, with four rices each
- [Architecture](ARCHITECTURE.md): how plans, the executor, snapshots and imports work
- [Security](SECURITY.md): the security model and how to report a problem
- [Contributing](CONTRIBUTING.md): running from source, tests, adding a target, packaging

## Security and privacy

- No telemetry, no update checks, no crash reports. LinuxRicer only goes online for what you pick: a rice whose fonts you don't have brings free ones from GitHub (you can switch that off, or have it ask first), the tmux page can install TPM and tmux-autoreload, and, if you allow it, software is installed through your own package manager. Fonts and plugins are pinned to versions and checksums that come with the app. The [privacy policy](docs/legal/PRIVACY.md) has the details.
- Commands run as argv lists, never through a shell. The one step that needs root is a fixed script that gets the files as arguments and checks each one against a checksum. Writes stay inside your home folder, are atomic and never executable.
- Rice files, packs, palettes and theme archives are checked as untrusted data, so they can't add a path, a command or a new line to a config.
- System files (the login screen, GRUB, Plymouth) are off by default and need your password through `pkexec`.
- LinuxRicer refuses to run as root.

Details are in [SECURITY.md](SECURITY.md).

## Status and limits

I have tested LinuxRicer on these systems so far:

| System | Desktop | Window manager | Login screen |
|---|---|---|---|
| Arch Linux, X11 | Xfce 4 | Xfwm4 | LightDM |
| Debian 13 | Xfce 4 | Xfwm4 | LightDM |
| Ubuntu 26.04 | GNOME 50 | | |

- KDE Plasma 6.3, Cinnamon 6.4, MATE 1.26, i3, Sway and Hyprland 0.57 have been run with real programs in containers, not on a computer in daily use. [docs/screenshots](docs/screenshots/README.md) shows what came out.
- COSMIC and the login screens other than LightDM are covered by the automatic tests only. If a target writes something wrong on yours, please open an issue with the file it wrote.
- Rounded corners on Sway need SwayFX; plain Sway can't round windows.
- Undo covers what LinuxRicer changed. Changes made by the programs themselves after a reload (for example a plugin install) aren't tracked.
- Only GRUB is supported as a boot loader theme.

## AI disclosure

I designed and developed LinuxRicer myself. To get there faster, I worked with frontier large language models (LLMs) as assistants. I tested the app myself.

## Contributing

Bug reports and pull requests are welcome; [CONTRIBUTING.md](CONTRIBUTING.md) explains how to run the tests and add a target. Please report security problems privately, as described in [SECURITY.md](SECURITY.md).

## License and legal

LinuxRicer is free software under the [GNU General Public License v3.0 or later](LICENSE). The name and logo are reserved, see [TRADEMARKS.md](TRADEMARKS.md).

It ships work by other people under their own licences: the BeautyDream, BeautySolar and candy-icons icon themes, the Dracula and Catppuccin GTK themes, the AnuPpuccin, Catppuccin, Obsidian Nord and Primary Obsidian themes, official ports from Catppuccin, Nord, Dracula, Gruvbox, Tokyo Night, Rosé Pine and btop, and JetBrains Mono Nerd Font. All of them are listed with their authors in [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md). LinuxRicer is an independent project and isn't affiliated with any of them.

The code and the app are provided **as is, without warranty of any kind**, to the extent permitted by law (GPL sections 15 and 16). LinuxRicer changes other programs' config files, so read the review before you apply. Rights you have under mandatory consumer law are not affected; the [terms of use](docs/legal/TERMS.md#warranty-and-liability) explain the details.

- [Privacy policy](docs/legal/PRIVACY.md) ([italiano](docs/legal/PRIVACY.it.md)): nothing about you leaves your computer; GDPR information and your rights.
- [Terms of use](docs/legal/TERMS.md) ([italiano](docs/legal/TERMS.it.md)): your responsibilities, warranty and liability.
- [Legal notice](docs/legal/LEGAL-NOTICE.md) ([italiano](docs/legal/LEGAL-NOTICE.it.md)): owner, copyright and contact.

The same documents, the license and the open source credits are in the app under **Settings, Legal**.
