# User guide

Everything LinuxRicer can do, page by page, with the details the README leaves out.
Read it once you have the app installed, or when something doesn't look the way you expected.

- 📥 [Package repositories](#package-repositories)
- 🚀 [A first session](#a-first-session)
- ⌨️ [Keyboard shortcuts](#keyboard-shortcuts)
- 🛟 [Snapshots, backups and undo](#snapshots-backups-and-undo)
- 🔍 [Is it still as applied?](#is-it-still-as-applied)
- 🎨 [Rices, palettes and flavours](#rices-palettes-and-flavours)
- 🌗 [Automatic light and dark](#automatic-light-and-dark)
- 📦 [Saving, sharing and mixing rices](#saving-sharing-and-mixing-rices)
- 🔤 [Fonts and font packs](#fonts-and-font-packs)
- 🖼️ [Themes and icons](#themes-and-icons)
- 🧬 [Generated icon, cursor and boot themes](#generated-icon-cursor-and-boot-themes)
- 🏷️ [Official theme ports](#official-theme-ports)
- 📝 [Obsidian themes as whole-desktop rices](#obsidian-themes-as-whole-desktop-rices)
- 🎭 [The Wildstyle graffiti look](#the-wildstyle-graffiti-look)
- 🎬 [The drawn rices](#the-drawn-rices)
- ❄️ [Snow and fireworks](#snow-and-fireworks)
- 🚀 [The Starfield rice](#the-starfield-rice)
- 🥾 [Boot menu, splash and login screen](#boot-menu-splash-and-login-screen)
- 🎯 [Supported targets](#supported-targets)
- 🌐 [Browser themes](#browser-themes)
- 🧊 [Flatpak apps](#flatpak-apps)
- ✉️ [Mail and documents](#mail-and-documents)
- 🤖 [AI assistants](#ai-assistants)
- 🪟 [Customising LinuxRicer itself](#customising-linuxricer-itself)
- 🔌 [tmux plugins](#tmux-plugins)
- 💻 [Command line](#command-line)
- 💾 [Where files live](#where-files-live)
- 🧰 [Troubleshooting](#troubleshooting)

## Package repositories

HexRelic has one signed apt and pacman repository for all its Linux apps, at <https://hexrelic.github.io/packages/>. Add it once, and LinuxRicer updates together with the rest of your system.

HexRelic signs the packages and the package lists with this key. Check the fingerprint before you trust it:

```text
663E B9D6 9838 0871 35FE F46C 646C 7AC1 78EA 6CC4
```

### Debian, Ubuntu and Mint

```bash
sudo curl -fsSLo /usr/share/keyrings/hexrelic-archive-keyring.gpg https://hexrelic.github.io/packages/apt/hexrelic-archive-keyring.gpg
gpg --show-keys /usr/share/keyrings/hexrelic-archive-keyring.gpg
```

If `gpg` prints the fingerprint above, add the repository and install LinuxRicer. If it doesn't, stop and open an issue.

```bash
sudo curl -fsSLo /etc/apt/sources.list.d/hexrelic.sources https://hexrelic.github.io/packages/apt/hexrelic.sources
sudo apt update
sudo apt install linuxricer
```

The `.sources` file names the key in `Signed-By`, so apt trusts the key for this repository only, not for your other sources.

### Arch

```bash
curl -fsSLO https://hexrelic.github.io/packages/hexrelic.asc
gpg --show-keys hexrelic.asc
```

If `gpg` prints the fingerprint above, let pacman trust the key. If it doesn't, stop and open an issue.

```bash
sudo pacman-key --add hexrelic.asc
sudo pacman-key --lsign-key 663EB9D69838087135FEF46C646C7AC178EA6CC4
```

Add this to the end of `/etc/pacman.conf`:

```ini
[hexrelic]
SigLevel = Required DatabaseRequired
Server = https://hexrelic.github.io/packages/arch
```

Then run `sudo pacman -Syu linuxricer`. Both the packages and the package list are signed, and pacman refuses anything that isn't.

### Removing the repository

LinuxRicer and any other HexRelic app stay installed, but they don't get updates any more.

- **Debian, Ubuntu and Mint:** delete `/etc/apt/sources.list.d/hexrelic.sources` and `/usr/share/keyrings/hexrelic-archive-keyring.gpg`.
- **Arch:** delete the `[hexrelic]` section from `/etc/pacman.conf` and run `sudo pacman-key --delete 663EB9D69838087135FEF46C646C7AC178EA6CC4`.

## A first session

The window has four pages, and Settings behind the gear.

| Page | What you do there |
|---|---|
| **Look** | The desktop you are making, live on the monitor. The panel beside it has Colours, Wallpaper, Fonts, Windows and Themes. Click something on the monitor, such as the dock, to change exactly that |
| **Apps** | Every app on your computer, drawn in your rice. Click one for its options, or use its switch to leave it out |
| **Rices** | All rices by colour, with a search. Save, share and mix them here |
| **History** | Every copy of your setup and every change, shown as the look it had |

The boxes on the counter are the rices, sorted by colour. Click one to try it: the monitor, the apps and the window itself change, your desktop doesn't. The strip under the boxes jumps to a colour.

On first run your rice starts as *My current setup*, built from your active GTK theme, read-only. Nothing changes until you apply something.

1. Pick a box from the counter, or stay with your own colours and change them under **Colours**.
2. **Compare** puts a line across the monitor: your desktop as it is now on the left, the new one on the right. Drag it.
3. Under **Apps**, open one, for example Kitty. *What will change* shows every file it would write, with a diff against your current one.
4. Press **Apply only this** there, or **Apply** on the counter for everything with a switch turned on. You see every file, setting and command first, and nothing happens until **Apply now**.
5. Don't like it? Press **Undo** in the message or on the counter, or go to **History**.

*Show me around* in the menu goes through this again.

## Keyboard shortcuts

| Keys | Action |
|---|---|
| `Ctrl+K` or `Ctrl+F` | find any page, app, rice or setting |
| `Ctrl+Enter` | apply the rice; in the review, *Apply now* |
| `Ctrl+Z` | undo the last apply |
| `Ctrl+,` | Settings |
| `F5` | detect installed apps again |
| `Ctrl+Q` | quit |

## Snapshots, backups and undo

Recovery works at three levels.

**Startup snapshots.** Each time the app opens, before you can change anything, it records the current content of every config file any target might write, and the current value of every gsettings, dconf and xfconf key and every single setting of ChatGPT or OpenCode Desktop that a target might set. The very first snapshot is pinned as **Original setup**. Later ones are kept only when something changed; how many is set in Settings. *Go back to the original* in History, or *Go back to the original setup…* in the menu, puts everything back. A rollback snapshots the present first, so you can undo it too.

**Per-apply transactions.** Every apply backs up the previous file contents and setting values. Files and settings that already have the right content are left alone, so applying a rice twice says *Already up to date* the second time. Undo restores files byte for byte, removes files that were created, and resets settings. Changes made through a command (a wallpaper tool, Spicetify, a Plasma colour scheme) are undone with that command; where that isn't possible, the review says what undo leaves behind. If you edited a file after applying, your version is kept in the backup's `conflicts/` folder instead of being overwritten.

**Keeping one for good.** *Keep this one for good* protects a copy or a change from being cleaned up or deleted. *Use as my original* makes any copy your *Original setup*; the previous one is kept for good.

**Managed blocks, not rewrites.** A target writes its own file, for example `~/.config/kitty/linuxricer.conf`, and adds a small marked block to yours:

```
# >>> linuxricer:theme >>> managed by LinuxRicer, edits inside are replaced
include linuxricer.conf
# <<< linuxricer:theme <<<
```

Everything outside the block is left alone. Symlinked dotfiles (stow, chezmoi) are followed and stay symlinks. Where later settings win (kitty, tmux, Vim, Sway), the block is kept at the end of the file.

Backups are plain files plus a `manifest.json` in `~/.local/state/linuxricer/backups/`, so you can look inside by hand.

**If an apply is cut short** by a crash or a power cut, LinuxRicer puts your previous setup back the next time it opens, and says so. If one of its own files is damaged, the last good copy takes its place and the broken one is kept next to it.

## Is it still as applied?

Other programs can change what you applied: an extension that rewrites `gtk.css`, a system setting that switches the GTK theme, an update. LinuxRicer checks at two moments.

- **A few seconds after an apply.** Anything that was changed back right away is set once more, as part of the same change, so one *Undo* still takes back everything. If it keeps changing, you're told what it is. You're also told which open apps need a restart to show the new look.
- **When LinuxRicer opens.** If something is different, a bar at the top of Look and History says so. *Which?* lists it. *Put back* sets it again as you applied it, and you can undo that. *Keep it* leaves it as it is and stops watching it. Your own edits in the rest of a shared file, such as `.zshrc`, don't count.

*Settings → Safety → When something else changes my rice* chooses between *Ask me*, *Put it back* and *Leave it*. *Put it back* gives up on something after three times, because then another program wants it differently.

Without the window: `linuxricer --check` lists the differences, `linuxricer --repair` puts them back.

## Rices, palettes and flavours

- **Palette**: ten roles (background, alt background, surface, border, text, muted, accent, second accent, cursor, selection) plus 16 ANSI colours. *Can you read it?* checks the WCAG contrast of five pairs and can fix them. *Take colours from* makes a palette from your wallpaper or any picture, and *Work out the rest* fills in the quieter roles from background, text and accent.
- **Built-in palettes**: Fumetti, Saturday Morning, Tasogare, Shadow Theatre and New Year with their other halves, Wildstyle Night Yard and Chrome Wall, Starfield Void and Bone, CyberNetrunner and its day, Catppuccin Mocha, Macchiato, Frappé and Latte, Tokyo Night and Tokyo Night Day, Nord, Gruvbox Dark and Light, Dracula, Rosé Pine and Rosé Pine Dawn, Everforest, Kanagawa, One Dark, Solarized Dark and Light, Adwaita Dark and Light, Graphite. Plus one per bundled Obsidian theme.
- **Style** (*Look → Windows*): corners, gaps, border, room inside, opacity, blur, shadows and symbols in bars and prompts, shared by every target unless a target overrides them.
- **Icon sizes** (*Look → Themes → Sizes*): dock, panel, launcher and desktop icons and the file-manager icon view, for Dash to Dock and Ubuntu Dock, Plank, Xfce panels, Rofi and Wofi, Xfce and GNOME desktop icons, Thunar, Files and Nemo. On Xfce the size is the dock's; a bar across the top of the screen gets smaller icons and stays thin (*Apps → Xfce panel → Top bar size*).
- **Character** (*Look → Windows*): *clean*, *soft*, *HUD*, *retro*, *graffiti*, or one of the 26 [drawn ones](#the-drawn-rices). Layout options follow it. *graffiti*, for example, switches tmux to sticker segments, Rofi to the paste-up launcher, Starship to stickers and the GTK theme to Wildstyle. You can still change any option per target.
- **Which apps get the rice** is your choice for this computer: the switch under each app, or the ticks in *What will change*. Loading or importing a rice doesn't change it.
- **Presets**: Fumetti, Saturday Morning, Tasogare, Shadow Theatre, New Year, Wildstyle, CyberNetrunner and Starfield, each by day and by night, then Mocha Pastel, Tokyo Neon, Nordic Calm, Gruvbox Retro, Rosé Dawn, Dracula Night, Everforest Grove and Graphite Mono, plus the 90 [Obsidian theme rices](#obsidian-themes-as-whole-desktop-rices). Loading one never switches to fonts you don't have (you're told which were kept), keeps your GTK, icon and cursor themes, and paints its wallpaper.
- **Wallpapers**: 45 generated styles (aurora, blobs, waves, mountains, bokeh, dot grid, synthwave grid, retro stripes, low-poly, graffiti wall, starfield, honeycomb, circuit board, brutalist blocks, art deco, stained glass, topographic, isometric city, CyberNetrunner skyline, and the scenes of the drawn looks), rendered locally at your screen size. They follow the colours: change the accent and the picture changes with it, also when day turns into night. *Paint another* keeps the style and draws it differently. Or use your own pictures.

## Automatic light and dark

*Settings → Day and night* keeps two palettes: yours and its other half (Catppuccin Latte and Mocha, Gruvbox, Solarized, Rosé Pine and Dawn, Tokyo Night and Day, Adwaita, the two halves of every [drawn rice](#the-drawn-rices), the light and dark modes of Obsidian themes, or a derived counterpart).

A systemd user timer runs `linuxricer --daynight` every ten minutes and at login, and re-applies the rice only when day turned into night or back. Switch at fixed times (drag the sun to the start of the day and the moon to its end), or at sunrise and sunset for coordinates you type in (computed offline). It goes to the same apps as *Apply*, and skips targets that need a password. If the window is open, it follows the switch. Each switch is an undoable transaction marked *auto*; only the last six are kept, so they never push your own changes out of the history.

## Saving, sharing and mixing rices

*Rices → Save this look…* puts the current look on the counter, under *Yours*. *Save as a file…* writes a `.lrpack`: `rice.json` (no local paths), the wallpaper and `fonts.txt`; or only the plain JSON. *Open a file…* takes both. Imports are treated as untrusted: only those three members are read, the wallpaper must be a PNG, JPEG or WebP under 30 MB that really decodes, it goes only into LinuxRicer's wallpaper folder, and fonts are handled as for any rice (see [Fonts and font packs](#fonts-and-font-packs)).

*Rices → Take only parts…* shows your look beside any other rice (colours, wallpaper, fonts, shapes and sizes, themes and icons, app options) and takes only the parts you tick.

## Fonts and font packs

*Look → Fonts* sets the fonts of menus, documents, the terminal and titles, plus how letters are drawn (smooth edges, hinting, text size). Every font in the list is shown in itself. *Install font files…* takes `.ttf`, `.otf`, `.ttc` and `.otc` files or zip and tar archives of them, and copies only the font files into `~/.local/share/fonts/LinuxRicer`.

**Fonts you don't have come by themselves.** When you pick a rice, LinuxRicer gets its missing fonts from GitHub in the background, usually in a few seconds. Your own fonts stand in until then, and *Apply* waits for them. They are free fonts, almost all from the [Google Fonts collection](https://github.com/google/fonts), and every file has to match a checksum that comes with the app. They go into your own folder, with their licences, without a password.

Some rices were designed with fonts that may not be passed on, such as Avenir Next or Segoe UI. If you have them they are used. Otherwise a free one that looks similar takes their place:

| The rice asks for | You get |
|---|---|
| Avenir Next | Nunito Sans |
| Segoe UI, Segoe UI Variable | Open Sans |
| Iowan Old Style, Palatino Linotype | P052 |
| Georgia | Gelasio |
| Charter | Charis SIL |
| Helvetica Neue | Nimbus Sans |
| Gill Sans | Cabin |
| Seravek | Source Sans 3 |
| SF Mono | Cascadia Code |
| Iosevka | Iosevka Charon Mono |

*Settings → Software and fonts* can make LinuxRicer ask first, or keep your own fonts. You can also get one yourself: type its name in *Look → Fonts*, or open *Get more fonts*. To remove a font, delete its folder in `~/.local/share/fonts/LinuxRicer`.

LinuxRicer installs **JetBrains Mono Nerd Font** (Regular and Bold) with itself, so the icons in bars, prompts and tmux have a font to come from.

Bigger font collections are kept out of the app on purpose. `python3 tools/build_fonts.py` packs the fonts installed on one machine into one zip per family (`dist/linuxricer-fonts-<Family>-<date>.zip`). On another machine, pick one or several of them in *Look → Fonts → Get more fonts → Install font files…*.

## Themes and icons

*Look → Themes* sets icon, pointer, app (GTK), GNOME Shell and window border themes. Icons and pointers are shown with the theme's own files, on the monitor too. The bin moves a theme of yours to the trash. *Install a theme from a file…* takes zip and tar archives and puts GTK themes in `~/.local/share/themes` and icon and cursor themes in `~/.local/share/icons`. A theme with the same name is moved aside to `~/.local/share/linuxricer/replaced-themes/`, never deleted.

LinuxRicer comes with a few icon and GTK themes: BeautyDream, BeautySolar and candy-icons icons, and the Dracula and Catppuccin Macchiato GTK themes. They ship compressed, and the first time you open the app it unpacks them into `~/.local/share/icons` and `~/.local/share/themes` in the background, which takes a few seconds. A theme you already have is never replaced, and one you remove isn't unpacked again. Their authors and licences are in [THIRD_PARTY_LICENSES.md](../THIRD_PARTY_LICENSES.md).

## Generated icon, cursor and boot themes

| Target | What it does |
|---|---|
| Icons of the rice | Folders, places, files, the symbols of title bars and side bars, and all your apps as a [drawn rice](#the-drawn-rices) draws them, as an icon theme such as `LinuxRicer-Fumetti` that inherits everything else from yours. Each app is drawn from its own logo. Programs that point to their icon by a fixed path instead of a name, as snaps do, keep their own picture: no icon theme can reach those. *App icons too* keeps yours when it is off. With any other rice your own icons come back. |
| Folder icons in your accent | Recolours the folder, home and desktop icons of your icon theme into `LinuxRicer-Icons`, which inherits everything else from your theme. |
| Cursor theme from your palette | 15 shapes with about 60 X11 and CSS aliases, drawn at 24, 32 and 48 px, with animated busy cursors, as real Xcursor files. |
| GRUB boot menu | `theme.txt`, background and selection images in `/boot/grub/themes/LinuxRicer`, `GRUB_THEME` in `/etc/default/grub`, then `update-grub` or `grub-mkconfig`. Off by default. |
| Boot splash (Plymouth) | A script theme with your wallpaper, an accent spinner and the disk password prompt. Off by default. |

The boot targets need *Settings → Safety → Allow changes outside my own folder*, which LinuxRicer asks for when you tick one, and your password, through `pkexec`. Undo restores the old files.

## Official theme ports

Some palettes are the colours of a theme family with hand-made ports for many apps. Starfield and CyberNetrunner are LinuxRicer's own; the look of CyberNetrunner is inspired by [CyberArch-Shell](https://github.com/ARCANGEL0/CyberArch-Shell) by ARCANGEL0. When your palette is one of them (background and text match exactly), targets install the official file instead of generating one. Where its colour for selected text or the chosen row can hardly be seen on its own background, LinuxRicer puts a stronger one of the same hue after it:

| Family | Apps with an official port |
|---|---|
| Catppuccin (Mocha, Macchiato, Frappé, Latte) | tmux, Vim and Neovim (+ airline, lightline), kitty, Alacritty, btop, bat, yazi, zsh-syntax-highlighting, Xfce Terminal, Konsole, Tilix |
| Nord | tmux, Vim and Neovim (+ airline, lightline), kitty, Alacritty, btop, Xfce Terminal, Konsole, Tilix |
| Starfield (Void, Bone) | tmux, Vim and Neovim (+ airline), kitty, Starship, Oh My Zsh, Mousepad and GtkSourceView, VS Code and VSCodium, Brave and Chromium, GTK3 |
| Dracula | Vim and Neovim (+ airline, lightline), kitty, Alacritty |
| Gruvbox (dark, light) | Vim and Neovim (+ airline, lightline), Alacritty |
| Tokyo Night | Vim and Neovim, kitty, Alacritty, tmux, btop, Xfce Terminal, Konsole, Tilix, yazi |
| Rosé Pine (main, Dawn) | Vim and Neovim (+ lightline), kitty, Alacritty, btop, tmux |
| CyberNetrunner | tmux, kitty, Oh My Zsh, Rofi, Conky, Mousepad, Xfce Terminal, picom, Obsidian, wallpaper |

Everything else gets generated configs that borrow the ports' ideas. The default tmux bar is Catppuccin-style for every palette. Vim and Neovim also get matching vim-airline and lightline themes. Oh My Zsh has powerline, icon-bubble, bracket-block and Pure prompts, picked by flavour. The Nord rices use *agnoster*, the theme that comes with Oh My Zsh, in Nord's colours; any other rice can have it too.

Each of those targets has a *Use the official theme* switch (on by default), and the plan says which port it used. Edit the palette and the target goes back to generating.

In a [drawn rice](#the-drawn-rices) the switch starts off for the targets that the look draws itself, such as the tmux bar, the prompts and Rofi: CyberNetrunner and Starfield have their own there. Switch it on and you get the port instead. A choice you made yourself stays.

## Obsidian themes as whole-desktop rices

73 Obsidian themes ship with the app, and 71 of them are on the counter as rices (Wildstyle and Starfield have their own presets). Five of those are [drawn](#the-drawn-rices) and have a second half for the other end of the day, which makes 76. Loading one:

- derives a full palette from the theme's CSS, dark and light, over Obsidian's own defaults. AnuPpuccin and Catppuccin let you choose an accent; the rice uses the one their authors made the default;
- keeps the theme's corner style, so square themes like *Carbon Brutalist* stay square everywhere;
- picks a matching character and wallpaper, and the theme's fonts, or free ones that look like them;
- sets the Obsidian target to install the original theme into every vault. Only a few lines at its end are LinuxRicer's: a colour for selected text that can be seen.

Any other palette gets the Wildstyle Obsidian theme with only its colour tokens rewritten, as a theme with the name of the rice: `Tasogare` lands in `.obsidian/themes/Tasogare`. A theme of somebody else with the same name is never overwritten; LinuxRicer's then gets its name behind it. An open Obsidian shows the new theme after a few seconds. Vaults outside your home folder are left alone, and the review names them.

The Wildstyle rices get [Wildstyle for Obsidian](https://github.com/HexRelic/obsidian-wildstyle) 1.0.1 as it was published.

Four of the themes are community themes (AnuPpuccin, Catppuccin, Obsidian Nord, Primary). They are their authors' own files, only without the fonts embedded in them, and keep their licences. Wildstyle is published on its own too, under the MIT licence. The rest were made for LinuxRicer.

## The Wildstyle graffiti look

Wildstyle comes in two forms. The rices *Wildstyle Graffiti* and *Wildstyle Chrome Wall* are [drawn](#the-drawn-rices), down to the icons and a train with a finished piece on it. The character *Graffiti* is the plainer one that any palette can wear, and the rest of this section is about it.

It is a paste-up look: every surface is a sticker with a 2 px ink keyline and a hard offset shadow, cut corners, a halftone night wall, neon colours (lime accent, magenta hot) and condensed display caps (Anton, then Bebas Neue, Oswald, Impact).

| Where | What you get |
|---|---|
| Palettes | *Wildstyle Night Yard* (dark) and *Wildstyle Chrome Wall* (light). Both pass every contrast check. |
| GTK theme | the *paste-up graffiti* style, recoloured from your palette, with Xfwm4 paint-chip buttons |
| libadwaita apps | keylines and offset shadows on cards, lists, buttons and menus |
| GNOME Shell, Firefox | paste-up menus, quick settings, dash, tabs and URL bar |
| Terminal tools | tmux sticker bar, graffiti Starship, Zsh, Oh My Zsh and Bash prompts, kitty slanted tabs |
| Launchers and bars | Rofi paste-up launcher, Waybar sticker modules |
| Obsidian | the Wildstyle theme in every vault, in both forms |
| Wallpaper | *Graffiti wall*: halftone, spray clouds, drips, an arrow throw and sticker slaps |
| LinuxRicer itself | *Settings → This window → Colours of LinuxRicer itself → Wildstyle (graffiti)* |

*Look → Fonts* gets Anton for the full headings. Everything falls back cleanly without it.

## The drawn rices

26 looks are drawn from the wallpaper down to the prompt, each by day and by night, which makes 54 rices (*Arcane* comes in two palettes). Even the buttons of a title bar have a shape that only one look has, a cherry blossom, a wax seal, the key of a typewriter, and the symbols on them are written to match. They are characters too: pick *Anime* in *Look → Windows* with the Nord palette, and you get the anime windows in Nord's colours.

<p align="center"><img src="assets/drawn-wallpapers.jpg" alt="The wallpapers of the 26 drawn looks, by day on the left and by night on the right of each" width="860"></p>

| Rice | The idea | In the terminal | At the other end of the day |
|---|---|---|---|
| **Fumetti** (light) | An Italian pocket comic at night: ink, paper and one yellow. Windows are panels with a white gutter, menus are speech balloons | The narrator tells where you are, and a command that fails goes *SBAM!* tmux counts the issues: No. 356 is 22 December | **Fumetti Night**: white ink on black, and it rains |
| **Saturday Morning** (light) | A cartoon in flat paint with one thick outline. Buttons go down when you press them, and every folder has a face | The prompt has a face too, and takes failed commands personally | **Saturday Night**: the moon is asleep, with a nightcap |
| **Tasogare** (dark) | Dusk in an anime: everything has a warm edge on the side of the low sun, and each folder is the sky at another hour | Every command is an episode. A failed one ends with つづく, to be continued | **Tasogare Dawn**: the first train of the day |
| **Shadow Theatre** (dark) | Black paper in front of a lamp. Windows have a lace edge, their buttons are the phases of the moon, and folders are glass slides | A moon waits for your command. When one fails, the lamp is out | **Shadow Matinee**: brown card and a brighter lamp |
| **New Year** (dark) | Fireworks over a bay, seen from a pier, where somebody writes the new year in the air with a sparkler. A fuse burns along every title bar, and folders are fireworks that draw a shape | The fuse burns up to your command, or fizzles. In tmux the fuse gets shorter every month, next to the days that are left | **New Year's Day**: the first morning, with coloured smoke in a bright sky |
| **Wildstyle Graffiti** (dark) | A train yard at night, and somebody has just finished a piece along a whole car. Everything is a sticker, cut by hand and slapped on, and the paint still runs from the title bars | Where you are is a tag. A command that fails gets *buffed*, painted over. While tmux waits for a key it says *shake it* | **Wildstyle Chrome Wall**: the morning after, and everybody can see it |
| **Christmas Night** (dark) | Velvet, pine and gingerbread. Windows are framed in candy cane with snow on top, lights hang from every title bar, folders are presents and apps are biscuits with icing | Santa waits for your command, `*<|:-)`. If it fails you get a lump of coal. tmux counts how many sleeps are left | **Christmas Morning**: the twenty-fifth, and the snowman has company |
| **CyberNetrunner** (dark) | The inside of a cyberdeck: cut corners, tick marks, hazard tape, and pictures that never quite hold still | tmux is a row of the code matrix. A failed command is a *BREACH FAILED*, with its trace | **CyberNetrunner Day**: the same place as a clean room, white and just as guarded |
| **Starfield Void** (dark) | A ship built by engineers who like switches: panels with screws, lamps for buttons, four stripes on everything. Folders are mission patches | *GO* or *NO GO*, and Houston hears about it. T+357 in tmux is the day of the year | **Starfield Bone**: the pad is empty, and the four stripes lead up to where the ship is now |
| **Arcane Rift**, **Arcane Circuit** (dark) | Two cities in one window. Brass, facets and right angles from the one above, chalk scribbles from the one below. The same drawing in two palettes | tmux is cut like stones and set in brass. What fails goes *boom!* | **Arcane Rift Day**, **Arcane Circuit Day**: noon up there, and somebody has company on the pipe |
| **Solarpunk Canopy** (dark) | A glasshouse somebody lives in: lead lines, coloured glass, solar cells, and vines that have found the edge of every window. Folders are planters of stained glass, each with its own plant | A flower for each command, *wilted* if it failed. The sun next to the clock in tmux sets at seven | **Solarpunk Canopy Day**: market day, and somebody small has the watering can |
| **Fontaine** (dark) | An opera house that stands in a lake, seen from the best box. Gilt mouldings, velvet swags under the title bars, and every app in a drop of water | Morning, afternoon and evening are three acts. When a command fails, the court finds you guilty | **Fontaine Day**: the matinee, and a gull has found the cake |
| **Sanguis** (dark) | The post of somebody who never opens the curtains. Folders are letters with a wax seal, apps are the seals, and it drips from the title bars | tmux knows where the count is: *asleep* by day, *at large* by night. What fails *clots* | **Sanguis Day**: the shutters are closed, and he stands on the balcony all the same, under a parasol |
| **Volcanic** (dark) | Slabs of rock that split, and what shines out of the cracks. Apps are set in black glass, title bars stand on columns of basalt | A failed command is an *ERUPTION*. tmux counts the vents that are open | **Volcanic Day**: the mountain sleeps, the lake in the crater is turquoise, and it is time for lunch |
| **Neon Koi Pond** (dark) | Black water, twelve kinds of koi, and neon that only exists as a reflection. Every app floats on a lily pad | A fish waits for your command. When one fails, the heron came | **Neon Koi Pond Day**: mist, and the heron itself |
| **Halloween** (dark) | Every folder has dressed up, every app is a carved pumpkin, and something hangs from the title bar on a thread | *treat* if it worked, *trick* if it didn't | **Halloween Day**: it is only an old house, and the ghosts are on the washing line |
| **Erebus** (dark) | A Greek vase: black glaze and clay. Folders are painted panels, apps lie at the bottom of a cup, and the river runs under every title | *No coin, no crossing.* tmux counts the souls aboard | **Erebus Day**: a white vase of the same workshop, on the day Persephone goes home |
| **Orange Cats** (dark) | Every folder is a cardboard box, and every box is taken. Tails hang from the title bars, and the window has fur | `=^.^=`, and what fails has been *knocked off the table* | **Orange Cats Day**: the sun is on the sill, and the flower pot is on the floor |
| **Rain Noir** (dark) | Folders are matchbooks from bars that do not exist, apps shine twice on wet asphalt, and the light comes through a blind | The day of the year is your case number. *Case closed, badly* | **Rain Noir Day**: it has stopped raining, the paper has the story, and an umbrella is left |
| **Redacted** (dark) | A file they say does not exist: stamps, stains, red string, photographs of the suspect, and most of the words blacked out | It can *neither confirm nor deny* that your command failed, and tells you the code | **Redacted Day**: the doors are open, the tarpaulin is on the floor, and there is a dot in the sky |
| **Ex Libris** (dark) | An old library. Folders are drawers of the card catalogue, apps are bound volumes, and ribbons hang out of the title bars | Your windows are volumes, and a failed command is *overdue* | **Ex Libris Day**: the librarian is on the ladder, and one book will not close properly |
| **Phosphor-Grid** (dark) | A machine room in 1979. Every folder is a terminal that is switched on, logos glow in phosphor, and title bars are punched tape | Lines 10 and 20 of a small program, and `?ERROR` if it stops | **Phosphor-Grid Day**: the printer has explained itself all night, on all the paper there was |
| **ER Shift** (dark) | An emergency room at three in the morning. Folders are X-rays of what people have swallowed, apps are pills in their blisters, and title bars have a pulse | The pulse goes flat when a command fails: *code blue*. tmux knows which shift is on | **ER Shift Day**: the shift changes, and the bear goes home with a bandage |
| **Neon Riot** (dark) | A sound system in the middle of the street. Folders are speakers, apps are neon signs, and the title bar shows how loud it is | The prompts and the tmux bar it always had. Where it had none: *somebody pulled the plug* | **Neon Riot Day**: the broom has arrived, and one person has not noticed yet |
| **Sea Aquarium** (dark) | Twelve animals carry the folders, every app is a pearl in its shell, and each window is a tank with sand on the floor | A fish swims in front of the folder you are in. A crab tells you what failed: *it pinched* | **Sea Aquarium Day**: the doors are open, and one of the visitors is a penguin in a coat |
| **Cappadocia Dawn** (dark) | Every folder is a kilim with a pattern of its own, every app goes up in a balloon, and blue glass keeps an eye on the buttons | What fails has *landed in a vineyard*. tmux says *LIFT-OFF* while it waits for a key | **Cappadocia Morning**: all the balloons are up, tea is poured, and the cat has seen the cheese |

The *Light* or *Dark* button at the bottom of the window takes you from one half to the other. Your own changes to fonts, corners and apps stay. It works for every rice: one without a second half gets one made from its colours. To let it happen by itself, see [Automatic light and dark](#automatic-light-and-dark).

| Where | What follows the character |
|---|---|
| GTK 4 and libadwaita, GTK 3 | frames, title bars, buttons, menus, lists, switches, tabs. The option *Drawn look* of each target sets it apart from the rest |
| Xfwm4, MATE | borders and title bar buttons, with the LinuxRicer GTK theme |
| Cinnamon | panel, menus and window frames, with the LinuxRicer GTK theme. The panel's style is Cinnamon's own, read on your computer and painted in the colours of the rice |
| Xfce panel | the menu button and *Show Desktop* have a drawing of their own in each look: a snowman and a snow globe, a spray can and a painted wall. *Apps → Xfce panel → Menu and desktop buttons of the rice* switches them off |
| KDE Plasma | the menu button, folders, files and apps, the editor of Kate and KWrite, fonts. Window frames stay Plasma's own, in the colours of the rice |
| GNOME Shell | top bar, dock, menus, quick settings, calendar, notifications and app grid. The frame around the top bar needs Open Bar with a floating bar |
| Firefox, Obsidian | tabs, address bar and menus; sidebar, tabs and menus |
| Shells | Starship, Oh My Zsh, Oh My Posh, Bash-it, Zsh and Bash prompts |
| tmux, Rofi, Wofi, Fuzzel, Waybar, Hyprlock | their own layouts |
| Dunst, Mako | the frame |
| Icons | the target *Icons of the rice*: folders, files and all your apps. It is on by default; switch it off to keep your own |

- **Fonts.** Each has its own letters, free ones that LinuxRicer [gets for you](#fonts-and-font-packs). Tasogare's have Japanese in them and take 14 MB, the others less than 7 MB, most of them less than 3.
- **The overview** of GNOME has the colours of the look as well. With Open Bar, LinuxRicer switches on *Apply in overview* for it, or the date would be white on a light bar.
- **Language.** The Fumetti prompt says *Intanto, in* on an Italian system and *Meanwhile, in* on any other.
- **The year** in the New Year wallpaper is the next one from 1 December on. Apply the rice again when the time comes. The days in the tmux bars count by themselves.
- **App icons.** A new app gets its icon the next time you apply. Some launchers name a picture file instead of an icon (AppImages often do), and no icon theme can change those. If such a launcher is in your own `~/.local/share/applications`, LinuxRicer gives its picture a name, so the rice can draw it; undo puts the launcher back as it was. Launchers of the system stay as they are. Kitty shows its own logo on its window in X11, so it gets a picture in `~/.config/kitty` (`kitty.app.png`), unless you have put one there yourself. The icons are made on your computer from the logos that are installed there; LinuxRicer ships none of them and sends none anywhere.
- A frame around a window needs a program that draws its own title bar. Others get the border of your window manager.

## Snow and fireworks

*Christmas Night* can let it snow over your desktop, and *New Year* can light fireworks. If you already use the Christmas Snow extension, LinuxRicer takes care of it from now on: it runs with the Christmas rice and stops with the others. Pick the rice, switch on *Let it snow* or *Light the fireworks* on the Rices page, and apply. Under *Look, Wallpaper, Over the desktop* any other rice can have them too.

- **Snow** falls in front of your windows and drifts on them, on the dock and along the bottom of the screen. Candy canes fall along, and in about three minutes a snowman gets built in the corner.
- **Fireworks** go up a few times a minute: peonies, willows, rings, hearts. Sparks bounce on the tops of windows. In the corner stands a box whose fuse burns for three minutes, then it fires. On New Year's Eve the last ten seconds are counted in the sky, and midnight writes the new year.

Clicks go through all of it, and it hides while a window is fullscreen. *How much* is on the target's page, *Snow and fireworks*. Other rices stop it, and so does switching it off and applying.

| Desktop | How | Snow lies on |
|---|---|---|
| GNOME 50 | an extension. The first time, log out and back in once | windows, dock and its icons, top bar, ground |
| Xfce, Cinnamon, MATE and others on X11 | a small program that starts with your session | windows, panels, ground |
| Sway, Hyprland | the same | windows, ground |
| KDE Plasma on Wayland | the same | the ground: Plasma doesn't say where windows are |

Outside of GNOME it needs `gjs`, on Wayland also `gtk-layer-shell`, and on X11 a compositor. On Debian and Ubuntu LinuxRicer's package brings them; elsewhere the target's page shows how to install them. With a graphics card it costs next to nothing. Without one, as in many virtual machines, the processor paints every frame of the whole screen as long as something moves. There it snows in flurries of about half a minute with breaks in between, what lies stays, and fireworks go up less often. *Spare the processor* on the target's page switches that off.

If the desktop ever stops within a minute after the snow or the fireworks started, GNOME keeps them off at the next login and asks you.

## The Starfield rice

Starfield is a "NASA-punk flight manual": a dark void, a lit panel, an orange fill, a gold rail and a navy selection. Its two rices are [drawn](#the-drawn-rices).

- Palettes *Starfield Void* (dark) and *Starfield Bone* (light), and rices with the same names.
- Its own ports for the apps the look doesn't draw: kitty, VS Code and VSCodium, Brave and Chromium, Vim and Neovim, Mousepad (see [Official theme ports](#official-theme-ports)). With another character, for example *clean*, tmux, the prompts and GTK 3 use the ports too.
- Everything else is generated from the palette with Starfield's geometry: 10 px item radius, 6 px gaps, 1 px hairlines.
- Two wallpapers: *Landing site*, which the rices use, and the older *Starfield* with nebula washes, three depths of stars and a lit planet limb.

## Boot menu, splash and login screen

Themes for the login screen, GRUB and Plymouth need files outside your home folder, so LinuxRicer asks you once whether it may do that (*Settings → Safety → Allow changes outside my own folder* is the same switch), and your system asks for your password, once for each of them.

The boot menu (GRUB) and the boot splash (Plymouth) get extra care, because a mistake there can get in the way of starting the computer:

- They are never ticked for you. A rice can't tick them, *All* skips them, and the tick isn't remembered: you choose them each time.
- You always see the review first, even if you turned reviews off.
- If generating the boot menu or the splash fails, your previous files go back at once. If you cancel the password, nothing is changed.
- The light/dark timer never touches them, nor the login screen.

If you'd rather not risk it, leave them alone: nothing else depends on them.

### The login screen

Switch on *The login screen too* on the Rices page or under *Look, Wallpaper*. LinuxRicer finds out which program shows your login screen and themes that one:

| Program | Used by | What changes |
|---|---|---|
| GDM | GNOME, Ubuntu | Wallpaper, top bar, names, password field, menus |
| LightDM | Xfce, Cinnamon, MATE, Linux Mint | Wallpaper, colours, font, for its GTK and its Slick greeter |
| SDDM | KDE Plasma, many Hyprland and Sway setups | A theme of LinuxRicer's own |
| Plasma Login Manager | KDE Plasma 6.6 and later | Wallpaper. Its colours are those of the Plasma theme you choose in System Settings, *Login Screen* |
| ReGreet | greetd, often with Hyprland or Sway | Wallpaper, colours, font |

- Log out to see it. Nothing that came with your system is replaced, and *Undo* takes it away.
- Everybody who uses the computer can see your wallpaper there. Switch off *Use my wallpaper* on the target's page for a plain colour.
- The login screen belongs to no user, so it can only use fonts, icons and pointers that are installed for the whole system. Fonts that LinuxRicer downloaded are only yours.
- After an upgrade to a new version of GNOME the colours of names and menus can be gone. Apply again to bring them back.
- *tuigreet* and other greeters in text mode get their colours from their own command line, which LinuxRicer doesn't edit.
- Plasma Login Manager and ReGreet are made from their documentation and have not been seen running yet.

## Supported targets

| Category | Targets |
|---|---|
| Desktop | GTK and libadwaita colours, generated GTK theme (HUD, Wildstyle, Starfield), GNOME Shell theme, Xfwm4, Hyprland, Hyprlock, i3 and Sway (+ SwayFX corners, shadows, blur), Picom, COSMIC, KDE Plasma colours (+ the editor of Kate and KWrite), Cinnamon's panel and menus and MATE's window frames (with the GTK theme), snow and fireworks |
| Login screens | GDM, LightDM (GTK and Slick greeter), SDDM, Plasma Login Manager, ReGreet |
| Appearance | GTK, icon, cursor and shell themes, fonts and rendering, light or dark preference, GNOME accent, title-bar buttons, wallpaper for GNOME, Xfce, Cinnamon, MATE, KDE, COSMIC, Hyprland (swww, hyprpaper), Sway and feh or nitrogen |
| Bars and launchers | Waybar, Xfce panel (+ Whisker Menu, Docklike, Show Desktop), Plank, Dash to Dock and Ubuntu Dock, Open Bar, Polybar, Rofi, Wofi, Fuzzel, Ulauncher, Conky, Dunst, Mako |
| Terminals | Kitty, Alacritty, Ptyxis, GNOME Terminal and MATE Terminal, Xfce Terminal, Foot, Ghostty, WezTerm, Konsole, Tilix |
| Shell and prompt | Zsh (+ syntax highlighting, autosuggestions), Oh My Zsh, Starship, Oh My Posh, Bash, Bash-it, Fish |
| Terminal apps | tmux, Zellij, Fastfetch, Neofetch, btop, bashtop and bpytop, Yazi, TUIOS, herdr, bat, eza (+ ls, tree, fd), lazygit, fzf, cava, fcmgr |
| Editors and notes | Neovim, Vim (+ airline, lightline), micro, VS Code and VSCodium (native and Flatpak), Mousepad, gedit, GNOME Text Editor, Pluma and xed, Obsidian, Joplin (native and Flatpak), mdpad, Zed |
| AI assistants | Claude Code, Claude Desktop (Code tab), ChatGPT, OpenCode and OpenCode Desktop, Hermes and Hermes Desktop |
| Browsers and apps | Firefox, LibreWolf, Zen, Floorp and Waterfox (native, Snap, Flatpak), Chrome, Brave, Chromium, Vivaldi and Edge, Thunderbird and Betterbird, LibreOffice, Vesktop and Vencord, Spicetify, Qt (qt5ct, qt6ct) and KDE programs such as Dolphin and Kate outside Plasma, [all other Flatpak apps](#flatpak-apps) |
| System | Flatpak theme access (read-only overrides), GNOME extension manager |

Detection covers native packages, Flatpak and Snap. Apps you don't have are listed by name beside the page, and those for other desktops under *For other desktops*. You can set them up before you install them. Nothing is downloaded to draw them.

## Browser themes

**Brave, Chromium and Ungoogled Chromium from Flathub** follow the rice: apply it, then restart the browser. LinuxRicer writes a local theme and adds one line (`--load-extension=...`) to the browser's own flags file, `~/.var/app/<app id>/config/brave-flags.conf` or `chromium-flags.conf`. Flags and extensions you already have there are kept. The theme replaces a colour or theme picked inside the browser. After an undo the browser goes back to its default look, so pick your own colour again in its settings. Turn off *Load the theme when the browser starts* under the browser's options if you don't want this.

**Other Chromium browsers** need it loaded by hand: open `chrome://extensions`, turn on *Developer mode*, choose *Load unpacked* and pick `~/.local/share/linuxricer/exports/chromium-theme`. Google Chrome ignores the flag used above since version 137.

**Firefox and its forks** read the theme from your profile. Restart them after applying.

## Flatpak apps

*All other Flatpak apps* is for every app that has no target of its own. A Flatpak app runs in a box: your desktop tells it the names of your themes, but it can't read them, so it stays grey. The target lets all of them read your theme folders, `~/.config/gtk-4.0` and, for KDE apps, `~/.config/kdeglobals`. They can't write there, and nothing else is opened: `~/.config/gtk-3.0` stays closed, because file managers keep your bookmarks in it. Restart an app to see the rice in it.

- **GTK 3 apps** wear the generated GTK theme. On GNOME and KDE, switch *LinuxRicer GTK theme* on for that. On Xfce, Cinnamon, MATE and window managers it is on as long as you don't switch it off, because Thunar and the settings there are GTK 3 programs, and Adwaita ignores the colours of a rice.
- **Newer GNOME apps** (libadwaita) take the colours of the rice and keep their own shapes.
- **KDE and Qt apps** take the colours from `~/.config/kdeglobals`. An app that brings its own style, or lets you pick one in its settings, may ignore them.
- **A theme that was forced on all of them** is taken back. `GTK_THEME` in a global override keeps every app on that one theme, whatever rice you apply, and newer GNOME apps lose their spacing with it. If an old app stays grey without it, switch on *Force the theme with GTK_THEME* in the options.
- What you set for one app, with Flatseal for example, wins from all of this.

The page *Flatpak apps* under **Apps** shows what is set now, and can reset one app.

## Mail and documents

**Thunderbird and Betterbird** read the theme from your profile, like Firefox. Restart them after applying. The window, the folders and the list of mails change. A mail keeps the colours it was written in.

**LibreOffice** gets a colour scheme named *LinuxRicer*, and it is selected. Close LibreOffice before you apply: it writes its settings when it closes, over anything that changed meanwhile. LinuxRicer leaves the file alone while LibreOffice is open and tells you so. The page stays white, as it will be printed. If you want it in your colours too, switch on *Colour the page too*. Your documents never change.

LibreOffice keeps all its settings in one file, `registrymodifications.xcu`. LinuxRicer adds its own lines and takes only those out again. As with every file it changes, a copy goes into the backups, which only you can read.

## AI assistants

| Program | What LinuxRicer writes | What you do |
|---|---|---|
| Claude Code | a theme in `~/.claude/themes/linuxricer.json`, and `"theme": "custom:linuxricer"` in `~/.claude/settings.json` | The first time, start it again. After that it follows each new rice while it runs |
| Claude Desktop, Code tab | a small mod in `~/.claude/skills/linuxricer-look/` | Switch the target on, apply, and start a new session in the Code tab |
| ChatGPT | colours, fonts and light or dark in the `[desktop]` part of `~/.codex/config.toml`, as its own *Appearance* settings do | Start it again |
| OpenCode | a theme in `~/.config/opencode/themes/linuxricer.json`, selected in `cli.json` or `tui.json` | Start it again |
| OpenCode Desktop, 2.6.7 or later | the same file, and the name of the theme in the app's own settings | Close it before you apply for the first time: it locks its settings while it is open. After that, start it again |
| Hermes and Hermes Desktop | a skin in `~/.hermes/skins/linuxricer.yaml`, selected with `hermes skin use` | Nothing. If you chose a theme in Hermes Desktop itself, choose *Linuxricer* there once |

**Claude Desktop is off until you switch it on.** The app has no theme file. Its Code tab can get colours from a [mod](https://code.claude.com/docs/en/plugins/mods/interface), and a mod is code: Claude Code runs it with your permissions when a session starts. The one LinuxRicer writes sets the colours and does nothing else, and you can read it under *What will change*. It needs Claude Code 2.1.324 or later in the app. The chat has no way to take a theme.

If the colours stay after an undo, search the settings of Claude Desktop for "code appearance" and choose *Remove colors*.

**Your keys.** The settings files of these programs can hold keys to online services. LinuxRicer changes only the line that selects the theme and sends nothing anywhere. If it can't change that line safely, it leaves the file alone. As with every file it changes, a copy goes into the backups, which only you can read. Of Hermes' `config.yaml` it uses only the name of the skin in use, and never makes a copy. ChatGPT and OpenCode Desktop keep their theme next to keys or conversations, so there the backup has only the old theme, not the file.

## Customising LinuxRicer itself

*Settings → This window*:

- **Colours of LinuxRicer itself**: *Wear the rice* (the default: the window has the colours and the font of the rice on the monitor), *LinuxRicer's own*, *Like my system theme* (reads your GTK theme's colours, read-only), *Wildstyle (graffiti)*, or one of *Yours*: any CSS file in `~/.config/linuxricer/app-themes/`. *New* starts one from a template; four colours are enough.
- Light or dark, accent colour, corners, spacing, movement, and the bowl on the counter.

The app's stylesheet is loaded above `~/.config/gtk-4.0/gtk.css`, so tools that write that file can't override the theme you picked.

Other settings: the page it opens on, seeing what will change first and with which lines, refreshing open apps, how many copies and changes to keep, how software is installed (show the command, or run it with `pkexec`), whether missing fonts are downloaded, changes outside your own folder, Flatpak scope, the local log, and resets.

## tmux plugins

The tmux options can install [TPM](https://github.com/tmux-plugins/tpm) and [tmux-autoreload](https://github.com/b0o/tmux-autoreload) for you. Nothing is downloaded until you switch it on.

It creates `~/.tmux/plugins`, then clones both at fixed commits (TPM v3.1.0). Without `git` it downloads the same commits from GitHub and checks them against a stored SHA-256. Then it runs TPM's `install_plugins`. Any failure shows up as a warning after the apply. tmux-autoreload also needs `entr` (`sudo apt install entr` or `sudo pacman -S entr`).

## Command line

```
linuxricer                    open the app
linuxricer --check            list what is no longer as you applied it (exit status 1 if anything)
linuxricer --repair           put those things back
linuxricer --mode light|dark  switch the rice to its light or dark palette, without the window
linuxricer --daynight         what the light/dark timer runs
linuxricer --version          print the version
```

To run from a source checkout, use `./bin/linuxricer`.

## Where files live

| Path | What |
|---|---|
| `~/.config/linuxricer/` | settings, your current rice, which apps get it, your own window themes, generated prompt configs. `.bak` files are the last good copies |
| `~/.local/share/linuxricer/` | saved rices, generated wallpapers, exported themes, replaced themes |
| `~/.local/state/linuxricer/` | copies and undo history, the record of what is applied and how it looks, the log |
| `~/.local/share/fonts/LinuxRicer/` | fonts you installed through the app, and the ones it got for a rice, one folder each |

## Troubleshooting

**Sway windows have square corners.** Plain Sway can't round windows. Install SwayFX (on Arch it's the AUR package `swayfx`), log in to it, and apply the i3/Sway target again. LinuxRicer adds corner radius, shadows and blur when it sees SwayFX.

**i3 and Sway without Waybar or Polybar.** Their own bar gets the colours and the font of the rice too. The option *Colours and font of their own bar* of the target switches that off.

**Dunst and your own settings.** Dunst reads the look of a rice only if you have a `~/.config/dunst/dunstrc`. If you have none, you get a copy of the one of your system. One that is there stays as it is.

**Waybar shows "?" instead of icons.** No installed font has the icon glyphs. Reinstall the LinuxRicer package, or install a Nerd Font or Font Awesome (`sudo pacman -S ttf-nerd-fonts-symbols`, or `sudo apt install fonts-font-awesome`). Waybar's panel warns you when none is found.

**A rice shows my own font instead of its own.** LinuxRicer couldn't reach GitHub, or *Settings → Software and fonts* is set to *Keep my own font*. Pick the rice again once you are online. For a font it can't get, install the files yourself in *Look → Fonts → Get more fonts*.

**tmux plugins aren't there.** Check the warning after applying. Without `git` and without a network connection the install can't run. tmux-autoreload needs `entr`.

**A rice changed a file you care about.** Open *History*, pick the change, and press *Undo only this*. If you edited the file after applying, your edit is in that backup's `conflicts/` folder.

**One Flatpak app doesn't follow the rice.** It may have a setting of its own that wins. Open *Apps → Flatpak apps* and press *Reset* next to it: that also takes back other permissions you changed for it.

**A colour or theme doesn't stay.** Open LinuxRicer: if another program changed it, a bar at the top says what, and often who. Open Bar's *Apply to GTK apps* option, for example, rewrites `~/.config/gtk-4.0/gtk.css` at every login. Turn off one of the two.

**"LinuxRicer is still busy".** Another LinuxRicer process, usually the light/dark timer, is changing something. Try again in a moment.

**Claude Desktop shows no colours, or the wrong ones.** Start a new session in the Code tab. If another mod in `~/.claude/skills` sets colours too, the last one wins; LinuxRicer names it under *What will change*.

**The window moves in jerks.** Without a graphics card, as in many virtual machines, everything is drawn by the processor. *Settings → This window → Movement → Off* stops everything that moves by itself.

**Title bars or Files still show the rice before.** Apply again. Files isn't restarted while it copies something, and programs you have open may need a restart: LinuxRicer names them after an apply.

**The computer is slow and the fan runs.** Without a graphics card, anything that moves on the screen all the time costs a lot: a video, a spinner in an app, falling snow. Close it, or in VirtualBox try *Display → Enable 3D Acceleration*.

**Everything is off.** *Go back to the original setup…* in the menu puts back the state from the very first time you opened LinuxRicer.
