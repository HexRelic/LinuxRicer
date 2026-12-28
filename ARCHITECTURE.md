# Architecture

How LinuxRicer is put together, and why some of its code looks the way it does.
Read this before changing the executor, a target, or anything that writes files.

- 📐 [Design rules](#design-rules)
- 🗺️ [The whole app](#the-whole-app)
- 🔁 [From a rice to files on disk](#from-a-rice-to-files-on-disk)
- 📁 [Code layout](#code-layout)
- 🧩 [Targets and plans](#targets-and-plans)
- 👤 [One owner per setting](#one-owner-per-setting)
- 🔄 [Showing it on a running desktop](#showing-it-on-a-running-desktop)
- 💾 [Executor, backups and undo](#executor-backups-and-undo)
- 🔍 [Is it still as applied?](#is-it-still-as-applied)
- 🩹 [When something goes wrong](#when-something-goes-wrong)
- 🔐 [Root](#root)
- 🚪 [Login screens](#login-screens)
- ❄️ [Snow and fireworks](#snow-and-fireworks)
- 🧷 [Managed blocks](#managed-blocks)
- 🎨 [Palettes, rices and imports](#palettes-rices-and-imports)
- 📦 [Bundled data](#bundled-data)
- 🔤 [Fonts](#fonts)
- 🖥️ [The window](#the-window)
- 👀 [Previews by the real program](#previews-by-the-real-program)
- 🌗 [Automatic light and dark](#automatic-light-and-dark)
- 🧪 [Tests](#tests)
- 🧱 [Things that are easy to get wrong](#things-that-are-easy-to-get-wrong)

## Design rules

1. **Plans are data.** A target never touches the system. It returns a list of actions, and one executor applies them. The review, undo, the startup snapshot and the check afterwards all read the same plan.
2. **Imports go one way.** `ui` uses `engine`, `engine` uses `modules`, `modules` use `core`. Nothing below `ui` knows GTK exists, so everything that changes your desktop can run and be tested without a window. A test enforces it.
3. **Your file stays yours.** LinuxRicer writes its own file and adds a small marked block to yours. Everything outside the block is left alone.
4. **Nothing without a way back.** Every apply is a transaction with the old bytes and old setting values. A command that isn't a plain reload has an undo command, or says in the review what undo leaves behind. The first snapshot of your setup is pinned forever.
5. **"Done" means checked.** A moment after an apply the engine looks again, because another program may have changed things back.
6. **One change at a time.** Every process that changes something holds the same lock.
7. **Imported files are data.** Rices, palettes, rice packs and theme archives are validated field by field. Nothing in them can become a path, a command or a new line in a config, or decide what gets themed on your machine.
8. **No network, with two exceptions.** `core/fonts.py` gets the free fonts of a rice from a pinned list, and `core/fetch.py` the opt-in tmux plugins at pinned commits.
9. **No shell.** Every command is an argv list run with `shell=False`.
10. **The UI thread only draws.** Detection, plans, previews, applies and wallpaper rendering run in worker threads or separate processes, on a copy of the rice. What stands still is drawn once and kept.

## The whole app

```mermaid
flowchart TB
  user["You"] --> ui
  user --> cli["linuxricer --check, --repair, --mode"]
  timer["systemd user timer"] -->|"linuxricer --daynight"| cli
  subgraph app["LinuxRicer (runs as you, never as root)"]
    ui["ui/<br/>the window: monitor, counter,<br/>panels, drawings"]
    subgraph eng["engine/ (no GTK)"]
      session["session.py<br/>Engine: apply, settle, repair,<br/>undo, roll back, recover"]
      planner["planner.py<br/>rice + targets to plans,<br/>one owner per setting"]
      drift["drift.py<br/>what was applied,<br/>what changed since"]
      snap["snapshot.py, daynight.py,<br/>targets.py, look.py"]
    end
    mods["modules/<br/>87 targets: plan(), check()"]
    subgraph core["core/"]
      state["state.py: the Rice<br/>store.py: files that repair themselves"]
      acts["actions.py: Plan and actions"]
      exec["executor.py<br/>backup, write, set, run"]
      hist["history.py<br/>undo, recovery"]
      priv["privileged.py<br/>the only door to root"]
      lock["lock.py<br/>one change at a time"]
    end
    prev["preview/<br/>tmux, prompt, GTK3 in a throw-away HOME"]
  end
  ui --> session
  cli --> session
  session --> planner
  session --> drift
  session --> snap
  planner --> mods
  mods --> acts
  state --> planner
  acts --> prev
  session --> lock
  session --> exec
  session --> hist
  exec --> home["~/.config, ~/.local/share, ..."]
  exec --> desk["your desktop session:<br/>gsettings, dconf, xfconf"]
  exec --> backups["~/.local/state/linuxricer/backups"]
  backups --> hist
  exec --> priv
  hist --> priv
  priv -.->|"pkexec, opt-in"| sys["/etc, /boot/grub, /usr/share"]
  drift -.->|"compares"| home
  drift -.->|"compares"| desk
```

## From a rice to files on disk

```mermaid
flowchart LR
  r["Rice"] --> ctx["Context<br/>palette roles, fonts, style,<br/>validated options"]
  ctx --> p["Module.plan(ctx)<br/>for each ticked target"]
  p --> own["one_owner()<br/>every setting decided once"]
  own --> pv["preview(): diff per file and key"]
  own --> f1["1. files<br/>stage all, one wait for the disk,<br/>manifest, then replace"]
  f1 --> f2["2. settings<br/>old values into the manifest,<br/>write all, one dconf save"]
  f2 --> f3["3. system files<br/>only if enabled, through pkexec"]
  f3 --> f4["4. commands<br/>reloads, cache rebuilds"]
  f4 --> rec["record what was applied"]
  rec --> look["settle(): look again<br/>for a few seconds"]
  look -->|"something changed it back"| fix["put it back,<br/>in the same transaction"]
  fix --> look
  look -->|"calm twice"| ok["done, plus which apps<br/>need a restart"]
```

## Code layout

| Path | What lives there |
|---|---|
| `linuxricer/__main__.py` | entry point, `--check`, `--repair`, `--mode`, `--daynight`, `--version`, refuses root |
| `linuxricer/ui/` | `app.py` (state, background work, applying), `window.py` (the desk and its pages), `panels/` (the side panel), `pages/` (Apps, Rices, Settings), the drawings, widgets, dialogs and the window's stylesheet. It asks the engine and shows the answer. Containers that place their children themselves are a `widgets.Holder`, and garbage is collected on the main thread only (`rubbish.py`). See [The window](#the-window) |
| `linuxricer/engine/` | everything that turns a rice into a changed desktop, and back: `session.py` (the `Engine`), `planner.py`, `drift.py`, `targets.py` (which apps get the whole rice), `look.py` (which look is on the desktop, and before and after each change), `snapshot.py`, `daynight.py` |
| `linuxricer/modules/` | one class per target, grouped by area (`terminals.py`, `shells.py`, `cli.py`, `editors.py`, `ai.py`, `gtk.py`, `wayland.py`, `x11.py`, ...) |
| `linuxricer/core/` | building blocks without opinions: palette and colour maths, rice model, `actions.py`, `executor.py`, `history.py`, batched GSettings and dconf access, `store.py`, `lock.py`, `privileged.py`, file helpers, detection, archives, wallpapers, ports, Obsidian parser |
| `linuxricer/preview/` | previews that run the real program in a throw-away HOME |
| `linuxricer/data/` | icons, GTK theme templates, official ports, Obsidian themes, bundled icon/GTK themes and the Nerd Font |
| `tests/` | `test_core.py`, `test_engine.py` (what happens when things go wrong), `test_ui.py` (the real window on a virtual display), `test_legal.py` |
| `tools/` | developer tools: icon generator, importers for ports and Obsidian themes, theme and font bundlers, the list of fonts (`pin_fonts.py`), renderers, package builder |
| `install.sh` | user install into `~/.local`, and the system layout the packages use |

## Targets and plans

A target is a `Module` subclass (`modules/base.py`) with:

- metadata: binaries, Flatpak and Snap IDs, config markers, packages per distro, desktops and sessions it belongs to,
- a list of `Option`s (bool, choice, int, float, text, font),
- `plan(ctx) -> Plan`,
- optionally `check(env)`, for problems that only the running program can show, and `restart`, the programs that read their theme only when they start.

Two flags mark targets that need care. `needs_admin` targets write outside your home folder and are never touched by the light/dark timer. `boot` targets (GRUB and Plymouth) change how the computer starts. They are off until you tick them, every single time: the tick isn't remembered, *All* skips them, no rice file can set it, and their changes are always shown for review first.

Which targets get the whole rice is a choice about your machine, not about a look. It lives in `~/.config/linuxricer/targets.json` (`engine/targets.py`), so loading or importing a rice never changes it.

Option defaults can point into the rice (`@style.radius`, `@font.mono`, `@pal.accent`) or follow the style flavour (`by_flavor("pills", graffiti="graffiti")`). The option widgets of a target are generated from this list, so a new target gets its controls, review, snapshot coverage and undo without extra code. What it needs by hand is a drawing in `ui/screens.py`; a test fails without one.

`rice_default = False` keeps a target out of *Apply* until you switch it on. Claude Desktop has it: its colours can only come from a mod, a script that Claude Code runs with your permissions, and that should be your choice. The script is a fixed text with a table of colours in it. The palette is made of checked `#rrggbb` values, so nothing from a rice can become code.

The actions:

| Action | Meaning |
|---|---|
| `FileWrite(path, content, part)` | `content` is bytes, text, or a function of the current text (managed blocks, INI/TOML/JSONC edits); `part` names a block that two targets could both want |
| `GSet(schema, key, value)` | gsettings, including extension schemas through `GSETTINGS_SCHEMA_DIR` |
| `DconfWrite(key, value)` | a dconf path (terminal profiles, Plank, Ptyxis) |
| `Xfconf(channel, prop, values)` | xfconf, typed values and arrays |
| `AppSetting(app, values)` | single settings of ChatGPT and OpenCode Desktop, which keep them next to keys and conversations (`core/appsettings.py`). A backup holds the old values, never a copy of the store, and undo sets only those |
| `Command(argv)` | argv only, run after everything else, optionally only when given files changed. A reload that undo runs again, a change with an `undo` command, or something undo leaves in place (`keeps`, shown in the review). A test checks that every command is one of the three |
| `SystemFile(path, bytes)` | a file outside `$HOME`, installed through `core/privileged.py`, only when system changes are enabled |

## One owner per setting

Several targets can want the same thing: *Desktop appearance* sets the GTK theme you picked, and the *LinuxRicer GTK theme* target wants its own. `planner.one_owner()` gives every setting, whole file and named block to the last plan that wants it. The planner puts the desktop-wide choices first, so the more specific target wins, and the winner says so in the review ("sets gtk-theme to LinuxRicer, not the ... from Desktop appearance"). Edits to different parts of one file don't clash: `.zshrc` gets blocks from four targets, each working on the result of the one before.

If a conflict ever reaches the executor anyway, the last one still wins, and the apply reports it.

Some conflicts can't be seen in a plan. Open Bar writes `gtk.css` by itself, long after an apply, and the recoloured folders and the drawn ones are two themes with different names. So every target is told which others dress this desktop (`Context.also`), and one of the two steps back: Open Bar's `apply-gtk` goes off when a GTK target is on, its menus are off when the shell theme draws them, and folders are not recoloured in a rice that draws its own. The set is stored with the record of an apply, so a later check plans with the same one.

## Showing it on a running desktop

A desktop reloads a theme when its *name* changes. LinuxRicer's themes keep their names, so writing new files into them changes nothing on the screen. `core/refresh.py` does, as one of the last commands of an apply and of an undo, once for each kind of theme whose files changed:

| Step | What it does |
|---|---|
| `gtk`, `icons`, `shell` | sets the theme name to another theme for 0.15 seconds, and back |
| `files` | GTK 4 programs read `gtk.css` only when they start. GNOME's Files is always open, so it is ended and started again with the same folders and tabs. Never while it copies: it holds an inhibitor in the session manager then |
| `frames` | GNOME draws the title bars of X11 programs with a GTK 4 program of its own, `mutter-x11-frames`. It gets a SIGHUP, and the shell starts it again. After a SIGTERM it would not, and those windows would have no title bar at all. If nothing comes back, LinuxRicer starts it. The restart moves windows by the height of their title bar, so they are put back through Xlib |
| `openbar` | turns `trigger-reload`: Open Bar writes a new style sheet when that changes, and not when a colour does |

## Executor, backups and undo

`Executor.apply()` creates a transaction folder in `~/.local/state/linuxricer/backups/<time>-<title>/` (mode 0700) and works through the actions in a fixed order: files, settings, system files, commands. For each file it resolves symlinks first (dotfile managers) and refuses anything outside `$HOME`. Files whose bytes are already right are skipped. New files are never executable. When the disk doesn't have room for the new files and the backups, it stops before changing anything.

Files are written in three steps, so that they share one wait for the disk instead of paying one each (an fsync costs about 35 ms on a VM disk, and a theme switch writes 200 files or more):

1. Every new content goes to a temp file next to its target, and every old content into the transaction folder.
2. All of them are fsynced together from a pool of threads, then the manifest is saved.
3. The temp files replace their targets with `os.replace`.

Settings go through `core/dsettings.py`. GSettings is used in-process: every write is queued and dconf saves them all at once, instead of one `gsettings` process and one database save (about 70 ms) per key. Values are checked against the schema's type and range as `gsettings set` checks them. Keys that already have the wanted value are not written and not recorded. Raw dconf keys, which have no schema, go through a single `dconf load`; xfconf keys are set one by one. Without PyGObject, or when GSettings isn't backed by dconf, the command-line tools are used one key at a time. The old values are in the manifest, on disk, before the first key changes. A key that only had its default is unset again by undo, not pinned to what the default was that day.

A command can name the files it depends on (`Command.only_if_changed`). bat's cache rebuild, for example, runs only when its theme file changed or the cache is older than it. An apply that changed nothing leaves no transaction behind.

`history.restore()` takes the steps backwards: undo commands, files, settings, system files, reloads. It uses the same staging and single fsync round. If you edited a file after the apply, your version goes to `conflicts/` in the transaction folder before the old one is put back. Each backup copy has a checksum: a damaged copy is reported and never replaces a working file. Reloads that fail are reported too.

On every launch `engine/snapshot.py` builds every plan any target could produce, collects all paths and keys from them, and stores their current state as a snapshot. The first one is pinned as *Original setup*. Applies wait for the snapshot to finish.

The **isolation guard** (`settings_isolated()`) exists because gsettings, dconf and xfconf belong to the session, not to `$HOME`. When `$HOME` isn't the account's real home (tests, previews, sandboxes), every settings write, system file and command is skipped, so a test can never read one profile and write another.

## Is it still as applied?

Writing a file is not the same as the desktop looking right. A GNOME extension can regenerate `gtk.css` a second later, a new accent colour can make the distribution switch the GTK theme, another program can edit the same file next week. Two kinds of bugs taught us this, and both looked perfect in the previews.

So every apply records what it covered in `~/.local/state/linuxricer/applied.json` (`engine/drift.py`): the value of every setting, and for every file a checksum plus the rice and targets it was made from. `Record.check()` compares that with the system. It takes milliseconds, because plans are rebuilt only for files whose checksum changed. A changed file is fine as long as making our edit again would change nothing, so your own edits in the rest of a shared file never count.

**Right after an apply** `Engine.settle()` looks up to four times within a few seconds. Whatever was undone is written again as part of the same transaction, so one undo still takes back everything. If it changes again after that, you're told what, and by whom when that can be recognised (Open Bar's header, a Yaru theme). It also runs each target's `check()`. The tmux one, for example, asks every running server for a marker that the theme sets in its last line. Undo gets a second look as well, because putting the accent colour back can trigger the same side effect. Things that already differed before the apply, and aren't part of it, are left alone.

**When the app opens** it checks once and shows a banner on the overview: *Put back* repairs, as a change of its own that you can undo, and *Keep* stops watching those things. The default is to ask, because you may have picked that other wallpaper on purpose. Settings can make it automatic or switch it off. An automatic repair gives up on something after three times, since then another program wants it differently. A repair uses the rice that was applied, not the one you are editing.

`linuxricer --check` and `linuxricer --repair` do the same without the window.

## When something goes wrong

| What | What happens |
|---|---|
| The process dies during an apply (crash, `kill -9`, power cut) | The manifest says which step it was in. At the next start `history.recover()` takes the change back, or, if only reload commands were left, runs them. Temp files are cleared. A test kills real applies at different points and checks that every file is all old or all new |
| The process dies between the apply and its record | The covered entries are dropped from the record first and written last, so the new look is never mistaken for a problem |
| One of LinuxRicer's own files is damaged (settings, rice, ticks, schedule, records) | `core/store.py` keeps the previous good version as `.bak`, puts it back, keeps the broken file as `.damaged-<time>` and tells you. A damaged rice is never mistaken for a first start |
| Two LinuxRicer processes want to change something | `core/lock.py`: one `flock`, held for the whole change. The other waits, then says who is busy. The timer tries again ten minutes later. The kernel frees the lock when a process dies |
| The timer switches the palette while the window is open | The window watches the rice file and takes over what changed. Both sides merge part by part before saving, so neither writes an old palette back |
| The light/dark timer points to a path that no longer exists, after an upgrade moved the app | The app rewrites the units when it opens |
| `update-grub` fails | The GRUB files of that change are put back at once, see [Root](#root) |

Recovery without a window never asks for a password. A change that involves system files waits until you open the app.

## Root

LinuxRicer runs as you. Only the login screens, GRUB and Plymouth need files outside your home folder, only when *Allow changes outside my own folder* is on, and only through `core/privileged.py`:

- Files and commands are on a short fixed list. It is checked when applying and again when undoing, because a backup manifest is an ordinary file in your home folder, and editing one must not be a way to install another file as root.
- Programs are looked up in the system folders, never through your `$PATH`.
- polkit asks for the password on every `pkexec`, so everything one target needs is one call: `sh -c` with a fixed script (`privileged.SCRIPT`) that gets the steps as arguments. No path or name ever becomes part of the script.
- The script first copies all new files to a folder that only root can write to and compares them with the SHA-256 sums in its arguments. What is installed is therefore what LinuxRicer meant when you typed the password, even if another program changed the staged files in between. Nothing is touched unless all of them are right.
- The file that switches a theme on is installed last and taken back first.
- `update-grub`, the initramfs rebuild and handing GDM its settings are *critical* commands. If one fails, the files of that change go back at once and the menu is generated again.
- A file that exists but can't be read, and so can't be backed up, is never overwritten.

## Login screens

A mistake on a login screen can lock you out, so `modules/login.py` never replaces a file that came with a package, and uses for each program a way it can fall back from by itself.

| Program | What it gets | When something is wrong |
|---|---|---|
| GDM | dconf settings (`95-linuxricer`), and a GNOME Shell extension for the session mode `gdm` that is nothing but a stylesheet | GNOME skips an extension it can't load or that wasn't made for its version, and shows its own login screen |
| LightDM | a GTK 3 theme `LinuxRicer-Login` and the settings of its GTK and Slick greeters | GTK ignores rules it doesn't understand |
| SDDM | a theme of its own (`data/templates/sddm/Main.qml`, only QtQuick), switched on in `/etc/sddm.conf.d/zz-linuxricer.conf` | SDDM shows its built-in theme |
| Plasma Login Manager, ReGreet | the wallpaper, and for ReGreet a style sheet | they use their defaults |

- GDM on Debian and Ubuntu compiles its settings each time it starts, and does not start with a file it can't read. So the settings are compiled once as a test before the plan is made; if that fails there is no plan.
- Many guides replace GNOME's `gdm-theme.gresource`. LinuxRicer doesn't: that file has to fit the installed GNOME exactly, and an update can leave you without a login screen.
- The greeter runs as another user. It gets a copy of the wallpaper in `/usr/share`, and a font, icon or pointer theme only if it is installed for everybody.
- `manager()` says which program really shows the login screen here, so the window offers only that one.

## Snow and fireworks

`modules/sky.py` shows what `style.sky` of a rice names, if the target is ticked. That is the only switch. As long as you have not decided, it counts as ticked when one of the two extensions is already running (`Module.by_itself()`), so snow you had before follows the rice from then on. There are two ways to show it, and both use the same code for what falls, burns and piles up.

```mermaid
flowchart TB
  rice["rice: style.sky"] --> mod["modules/sky.py"]
  mod -->|"GNOME 50"| ext["Shell extension<br/>christmas-snow, new-year-fireworks"]
  mod -->|"everything else"| over["overlay/main.js<br/>transparent window, clicks go through"]
  pure["pile.js, decor.js, show.js, art.js, pace.js<br/>no desktop code"] --> ext
  pure --> over
  mod --> json["~/.config/linuxricer/sky.json"]
  json --> runner["core/sky.py: do what it says"]
  runner --> ext
  runner --> over
```

- `core/sky.py` is the last step of an apply, and runs again after an undo. It only does what `sky.json` says, so an undo that puts the older file back needs nothing special. On GNOME it adds and removes our two extensions and no others.
- GNOME finds a new extension only at login. Both are installed together, so that the second one can start without another login.
- Without a render device (`/dev/dri/renderD*`) every frame of the whole screen is painted by the processor, whatever moves on it, so painting faster doesn't help and only fewer frames do. `flurry.js` lets it snow for 24 seconds and then rest, longer the more processor time the flurry took. What lies stays as a still picture, and only a window that moves makes it settle again.
- An extension runs inside the desktop, so a bug could freeze it at every login. Both have the guard of Christmas Snow: a mark is set before anything starts and cleared after a minute without trouble. A login that finds it still set stays dark and asks.
- The overlay is a program of its own (GJS, GTK 3): over X11 a normal window above the others, over Wayland a layer surface. It stops by itself if painting is too slow, hides behind fullscreen windows and without a compositor, and has no promises in it, because they don't run while GJS is in a main loop inside of a module.
- Where the windows are comes from libwnck on X11 and from the local socket of Sway or Hyprland. KDE's compositor doesn't tell, so there the snow lies only on the ground.
- `tests/effects/` has the fireworks without a screen, and `shell/all.sh`, which runs both extensions in throwaway headless GNOME sessions, hangs one on purpose and checks the next login.

## Managed blocks

`core/fsutil.py` wraps everything LinuxRicer adds to your files in markers:

```
# >>> linuxricer:theme >>> managed by LinuxRicer, edits inside are replaced
include linuxricer.conf
# <<< linuxricer:theme <<<
```

The comment style follows the file (`#`, `//`, `--`, `"`, `/* */`, `;`, `!`). With `last=True` the block is moved to the end of the file, for configs where later lines win (kitty, tmux, Vim, Sway). The INI, TOML and JSONC helpers change one key and keep comments and formatting.

## Palettes, rices and imports

A `Palette` has ten roles (background, alt background, surface, border, text, muted, accent, second accent, cursor, selection) and 16 ANSI colours. `roles()` adds derived ones that generators use, such as `accent_fg` (readable text on the accent) and `ink`. What you select gets three of them: `selection` with `sel_fg` behind and on selected words, at least 3:1 against the page, and `sel_tint` for chosen rows whose words keep their own colours. The colour of the palette itself is `pick`; many themes have one that can hardly be seen on their own background.

A `Rice` is palette, fonts, style, desktop themes and per-target options. `Rice.load_dict(data, trusted=False)` is the only way in for outside data:

- colours must parse as hex,
- font names match a short character class,
- numbers are clamped,
- option keys must look like identifiers, and string values from untrusted files may not contain `/` or a line break,
- the palette name is reduced to one line of letters, digits and a few punctuation marks whenever it is set, because it is written into comments of tmux, Vim, Lua and CSS files.

Rice packs (`core/pack.py`) are zips with fixed member names. The wallpaper must decode as an image and is written only into LinuxRicer's wallpaper folder.

## The drawn looks

26 characters draw their own windows, and they have to look the same in seven toolkits. So a look is one class and not a set of style sheets: it says how each *part* is drawn (a button, a menu, the selected row), as CSS declarations with colour names in them, and what its folders, prompts and frames are. The modules around it know the toolkits and ask the look. A new look is a new file in `looks/` and a new scene, and nothing else has to know its name.

| File | What it does |
|---|---|
| `modules/drawn/look.py` | the class `Look`: everything a look can say, with an answer that works for each |
| `modules/drawn/looks/` | the looks, one file each |
| `modules/drawn/kit.py` | what most looks do the same way, so that a new one only says what is its own: the parts of a window with one outline, a logo in its size, the lock screen |
| `modules/drawn/__init__.py` | the way in: `tones()` works out the colours of a look from the palette, `by_trait()` asks every look the same question |
| `modules/drawn/css.py` | one table of selectors per toolkit: GTK 4, GTK 3, Firefox, Thunderbird, Obsidian, Waybar, Wofi, Ulauncher. GNOME Shell's CSS knows less, so it gets a shorter sheet |
| `modules/drawn/art.py` | the few pictures (a pen line, lace, a fuse), drawn with Cairo and put into the sheets as data addresses, so that there are no extra files |
| `modules/drawn/keys.py` | the buttons of a title bar: a closed line for each shape, what makes it that thing (icing, rivets, a vein), and the pictures of it waiting, under the pointer and pressed. Something wide, like the path bar, is the same shape cut in the middle. GTK 3 gets the nearest radius |
| `modules/drawn/symbols.py` | the one-coloured symbols of title bars and side bars: one set of lines on 16 x 16, and a way of writing for each look. They become fills, because only those are sure to get the colour of a program |
| `modules/drawn/plates.py` | the frames of GNOME's bar, dock and menus: SVG pictures whose corners stay and whose sides stretch (`border-image`), the only way past one plain outline there |
| `modules/drawn/lines.py` | prompts as lists of pieces, written down once and turned into zsh, bash, Starship and Oh My Posh. The tmux bars are pieces with shaped ends, and the preview draws the same pieces |
| `Letters` in `modules/drawn/look.py` | what a look draws with in programs that only have letters (TUIOS, Yazi, micro): the line around a pane, the signs of what works, waits or went wrong, a folder. Each is one column wide and none is an emoji. `lines.ends()` adds the shaped ends of its tmux bar |
| `modules/drawn/icons.py` | folders, places and files as SVG. For Plasma, `for_qt()` turns drawings that are cut out along a line into PNG, because Qt ignores `clip-path`, and writes small icons in KDE's way, or they stay dark on dark |
| `modules/drawn/emblems.py` | two drawings for each look that are not folders: the menu button and *Show Desktop* of a panel |
| `modules/panels.py` | Cinnamon's panel and menus, and Marco's window frames: two more folders of the generated theme. Cinnamon's sheet is read where it is installed and recoloured rule by rule, so new versions keep their new classes |
| `modules/drawn/apps.py` | the icons of your apps: each logo printed again the way the look draws. Decoded logos are kept in `~/.cache/linuxricer/logos`. A launcher that names a picture by its path can't be themed, so `Launcher` gives it a name, `linuxricer-app-…`, and puts the original picture under that name in `~/.local/share/icons/hicolor`: without a drawn rice you see it as before. kitty sets the icon of its window itself, so it gets its own two PNG files, and never in place of yours |
| `modules/drawn/screens.py`, `borders.py` | launchers and lock screens; Xfwm4 buttons |
| `core/scenes/` | the wallpapers, one file per scene, with `ink.py` as the pen |
| `ui/face.py`, `ui/drawn.py` | the same looks for the monitor and the app screens. `face.py` reads the look's own CSS declarations into things GTK's scene graph can draw, and `DrawnKit` puts them in the place of the pieces of `scene.Kit`, so a new look needs no code for the preview. The first five have drawings made by hand (`HandKit`) |

Each look has a rice for the day and one for the night (`daynight.PAIRS`). A recoloured night is not a day, so a scene has a second set of colours, `OTHER`, for the other hour, and draws what else is there then: rain, a moon, no stars.

The rices of the looks are made in `core/state.py`: `_WEAR` says which fonts, shapes, wallpaper and weather belong to a look, and `shipped_rices()` has both halves of each. Where a palette of the look has an official port too, the look wins for the parts it draws (`Context.__init__` in `modules/base.py`), unless the user chose the port.

Scenes and icons have their colours written down as they were painted. `Tint` moves them to another palette: a colour keeps its lightness and takes the hue of the roles it is close to. Several roles share a colour by distance, so that a gradient stays a gradient. A scene can name colours that never move (`KEEP`): brass is brass, whatever the accent is.

A prompt never contains what a repository is called. Bash runs what it finds in `PS1`, and a branch may be named `$(anything)`, so `PS1` gets the name of the variable. A test uses such a branch.

The random numbers of a scene come from a small generator of our own (`ink.dice`), because the ones of a language may change between versions, and a wallpaper that moves is a wallpaper that changed.

## Bundled data

| Folder | Content | Made by |
|---|---|---|
| `data/ports/<family>/` | official Catppuccin, Nord, Dracula, Gruvbox, Tokyo Night, Rosé Pine, Starfield and CyberNetrunner files, with `SOURCES.md` and licences | `tools/import_ports.py` |
| `data/obsidian-themes/` | 73 Obsidian themes and `index.json` (palettes, radius, fonts the parser found) | `tools/import_obsidian_themes.py`; `tools/official_themes.py` for the four community themes and Wildstyle, each pinned to a commit and a checksum; `tools/level_obsidian_bars.py` for the tab bar |
| `data/templates/` | GTK theme bases (CyberNetrunner, Wildstyle), the flat GTK3 layer, the Joplin source | by hand |
| `data/bundled/` | icon and GTK themes as reproducible `.tar.xz`, unpacked into each user's `~/.local/share` on first start (`core/bundled.py`); JetBrains Mono Nerd Font | `tools/bundle_themes.py` |
| `data/fonts.json` | the free fonts LinuxRicer can get: repository, commit, path, size and SHA-256 of every file, and which of them stands in for a font that isn't free | `tools/pin_fonts.py` |

The importers copy data files only. Two upstream tmux themes are shell scripts that only set options (`nord.tmux`, `starfield.tmux`); the importer runs them once against a private tmux server and stores the result as plain config, so no upstream script ships. Remote `@import` and `url(http...)` in Obsidian CSS are removed at import time.

`core/obsidian_themes.py` parses theme CSS without `eval`: nested blocks, `var()` with cycle and size limits, `calc()` through an AST walker for `+ - * /`, `hsl()`, `rgb()` and `color-mix()`.

## Fonts

Many rices name fonts that few Linux computers have, and some of those belong to Apple or Microsoft and may not be passed on. `core/fonts.py` answers what to use for a name:

1. the font itself, if it is installed;
2. an installed one that looks like it (P052 for Palatino, Gelasio for Georgia), from the `like` table in `data/fonts.json`;
3. a free one from the list, which has to be downloaded.

`ui/getfonts.py` does the downloads one family after the other, in a worker. Your own fonts stand in until a family is here; then the rice gets it, unless you picked another rice or font meanwhile. Fonts of a rice you left again are dropped from the queue. An apply waits up to 25 seconds for fonts that are on their way, so the desktop gets the look you saw.

`fonts.get()` keeps a family in memory until every file matches its size and checksum, writes it to a hidden folder and renames that into `~/.local/share/fonts/LinuxRicer`. A running GTK program doesn't notice a new font folder, so `widgets.fonts_changed()` tells fontconfig and Pango to look again.

## The window

The window shows the desktop you are making instead of describing it. Everything on the monitor, on the Apps page and in the rice boxes is drawn from the rice with GTK's scene graph, at any size, without starting a program or reading a config.

```mermaid
flowchart LR
  rice["Rice"] --> skin["skin.py<br/>colours, fonts, options<br/>through the same Context<br/>the targets use"]
  skin --> scene["scene.py<br/>the desktop: windows,<br/>bar, dock, terminal"]
  skin --> screens["screens.py<br/>one drawing for each<br/>of the 87 targets"]
  walls["walls.py<br/>wallpapers, in a worker"] --> stage
  pen["pen.py<br/>rows, columns, text, shadows"] --> scene
  pen --> screens
  scene --> stage["stage.py<br/>the monitor,<br/>now and new"]
  screens --> apps["pages/apps.py"]
  skin --> counter["counter.py, bowl.py<br/>boxes, colour rail, bowl"]
  live["live.py<br/>caret, bars, clock"] --> stage
  live --> apps
```

- **A drawing is a tree of boxes** (`pen.py`), laid out once like a small flexbox and turned into one render node. It also knows where its live places and its hot spots are, such as the dock you can click.
- **Options come from the targets.** A drawing asks `skin.opt("tmux", "preset")` and gets the validated value the config generator would get, so a choice that changes the config changes the drawing.
- **Still parts are pictures.** `pen.Flat` keeps a finished texture of whatever hasn't changed for a moment. With the plain renderer that texture is cut into upright strips of 64 pixels, so that a moving line repaints the strip it is in and not the whole monitor. Only what moves (the caret, the audio bars, the clock) is drawn on top, by one shared timer (`live.HEART`) that stops when nothing is on screen or animations are off.
- **Handles are measured on something that stands still.** `widgets.slide()` is the only way to drag a handle sideways, used by the line on the monitor and the sun and moon in Settings.
- **The window wears the rice.** `style.py` mixes all colours of the window from four of the rice and moves text until it can be read. A custom theme gives those four instead.
- **A wall around the window.** GTK gives every program `~/.config/gtk-4.0/gtk.css`, the file LinuxRicer writes for the others. The first rules in `style.py` say everything it could say about a widget once more, with a higher priority, so none of it reaches this window. `tests/_ui_wall.py` puts the files of several rices on the open window and compares colours and sizes. A widget of a new kind needs a line there.
- **The panel is a function of where you are** (`panels/build()`): page, open app, review. After a change it is made again, which is cheaper to reason about than keeping widgets in step.
- **Trying a rice touches nothing.** `app.rice` is what you are working on, `app.now` (from `engine/look.py`) is what the desktop has. The line across the monitor compares the two, and *Apply* is the only way from one to the other.

## Previews by the real program

For tmux, the shell prompt and GTK apps the drawing can be checked against the real thing: *Drawn by the real program* starts tmux on a private server, lets zsh expand the prompt, or has GTK3 draw windows like Mousepad and Thunar with the generated theme. Each runs in its own process with a temporary HOME, `GSETTINGS_BACKEND=memory` and no session bus (`preview/_env.py`).

## Automatic light and dark

`engine/daynight.py` keeps a light and a dark palette and installs a systemd **user** timer that runs `linuxricer --daynight` every ten minutes and at login. It applies the rice only when day turned into night or back, through the same engine as the window: same lock, same ticks, same second look. Targets that need a password are left out. Sunrise and sunset come from the coordinates you enter, with the NOAA formula, offline. Each switch is a normal transaction marked *auto*; only the last six are kept.

The service can't open network sockets (`RestrictAddressFamilies=AF_UNIX`) and can't gain privileges (`NoNewPrivileges`). Switching the timer on or off is a transaction like any other, schedule included, so undo takes it back.

Two things about services are easy to miss. Only some desktops tell systemd who they are, so `env.join_session()` takes the missing variables from your other programs; if no desktop is running, nothing is switched. And systemd ends whatever a finished service has started, unless `KillMode=process` says otherwise: Conky or the snow would disappear at sunset.

## Tests

Every test process gets a throw-away HOME, GSettings in memory and no session bus (`tests/_isolated.py`).

- `test_core.py`: file edits, imports and hostile files, every target with every preset, official ports in real tmux servers, packaging.
- `test_engine.py`: an apply interrupted at every step, damaged state files and backups, a full disk, two processes at once, another program that changes things back, cancelled passwords, a failing `update-grub`, edited manifests. It also holds the rules above: the import direction, and an undo for every command.
- `test_desktop.py`: one owner for each thing, the refresh steps (what is sent to which program, and what happens if it doesn't come back), app icons, frames, tmux bars in a real tmux, a shell that follows the next rice, the GTK 3 theme in each of its styles, and a preview that isn't fooled by the rice applied before.
- `test_drawn.py`: all 54 drawn rices. Real GTK 3 and GTK 4 read every sheet and may not complain, zsh and bash expand every prompt, words have to be readable on every part, the preview has to understand every declaration, and your own icon theme has to come back.
- `test_programs.py`: programs that are open, or read their files in a new way: Obsidian, the Xfce panel, Hyprland's two languages, hyprpaper, Polybar, Ptyxis. The panel and Obsidian are pretend ones, so a failure can be played at every moment.
- `test_picking.py`: whatever you select has to be seen. Every palette in every target that names a colour for selected text, and the rectangle of the file manager drawn by the real GTK 3 in every rice.
- `test_steady.py`: no state of a widget may change its size, in every style and drawn look. It reads all sheets, and measures GTK 3 widgets.
- `test_ui.py`: starts the real window on Xvfb. One test goes from the first start to an undo: tries a rice, applies, lets "another program" interfere, repairs, reviews and undoes. Another puts the GTK files of several rices on the window, which must not change it. Another opens every page, panel, app, question and dialog, and compares the controls it finds there with a list, so no control gets lost. A third gets the fonts of a rice from a pretend GitHub. A fourth drags the handles with a real pointer (XTest) and checks that they stay under it. The last one scrolls the row of rices with a real wheel while fonts arrive and apps are found, and checks that nothing else moves it.

## Things that are easy to get wrong

- **Windows that moved when they lost the focus.** `toolbar, toolbar:backdrop { padding: 2px }` in one layer and `.thunar toolbar { padding: 6px }` in another: the second one wins, except in the background, where the first is more specific. Nobody wrote that, and with three styles and 26 looks nobody can see it coming. So the finished sheets for GTK 3 and 4 go through `core/steady.py`, which takes sizes only from rules about a widget at rest. `test_steady.py` asks the real GTK 3 about 53 widgets in ten states.
- **A forced theme breaks newer apps.** `GTK_THEME` looks like the way to theme Flatpak apps, but libadwaita then loads none of its own style sheet, and spacing and shapes are gone. The desktop tells apps in the box the names of your themes anyway. They only have to be able to read them, so `core/flatpak.py` lets them in, read-only, and takes a forced theme back.
- **Window buttons that stay behind.** Obsidian draws its three window buttons on their own, in the middle of its default tab bar, and no theme moves them. 42 of the 73 bundled themes moved the tab bar: a gap above the notes, a few pixels of padding, a bar of another height. Their icons sat up to 20 pixels off the line, and in one theme the title bar covered the tabs. Every sheet was measured in the real Obsidian, and `tools/level_obsidian_bars.py` writes the same section into each theme that needs it, with two numbers: how far below the edge its sidebars and its notes begin. A theme that isn't measured yet fails a test.
- **A theme Obsidian doesn't see.** Obsidian lists a theme only if its folder has the name in `manifest.json`, and it reads the list again only when it hears of a style sheet that came or went. Of a new folder it hears first, and then begins to watch it. If it is busy at that moment, the files are already there, nobody tells it, and you get the default look. So after every apply `refresh.py obsidian` lets an empty file, `.obsidian/themes-linuxricer.css`, come and go: that is enough for Obsidian to read the list again.
- **A setting under a name nobody reads.** dconf takes any key. A program that calls it something else never says so, it just keeps its own look. `test_every_setting_is_one_the_program_knows` asks the schemas of the programs that are installed where the tests run.
- **A wallpaper behind a solid desktop.** Cinnamon's desktop icons are a window of Nemo with a notebook inside, so a theme that gives notebooks a ground covers the wallpaper. `FOR_CINNAMON` in `modules/gtk.py` comes last in every style and keeps that window clear.
- **Ubuntu's `!important`.** Ubuntu's shell theme says it for the top bar, the row under the pointer and more, so the shell sheet has to say it too.
- **A Plasma that keeps the old icons.** Plasma reads new icons and fonts when it gets the signals its own settings send. `refresh.plasma()` sends the same ones.
- **An Xfce panel that doesn't come back.** `xfce4-panel -r` tells the old panel to start the new one as it ends. If the old one still has its name on the bus by then, the new one finds "a running instance" and ends too. `refresh.Panel` asks the old one to quit, waits until its process and its name are gone, starts the new one with the environment of the old one, and looks whether it stays.
- **Thunar's side panel.** It is one `GtkTreeView` with the class `.sidebar`. Its rows are painted, so rules for `row` never reach them, and themes name the panel (`.thunar .sidebar`), which wins from a plain `.sidebar`. `drawn/css.py` has selectors for both. Rows have a ground of their own and no `transition`.
- **Signs from the wrong font.** Inter and Adwaita Sans have small numbers in the private places where Nerd Fonts keep the slanted ends of a bar. A terminal that leaves the choice to the system took those. `terminals.signs()` puts the Nerd Fonts last in every list, which is still before all fonts nobody asked for.
- **Two style sheets with the same priority.** `~/.config/gtk-3.0/gtk.css` wins from the sheet Wofi loads itself, however exact Wofi's selectors are. What is meant for chosen things leaves out `#entry`.
- **Hyprland has two languages.** Since 0.55 a `hyprland.lua` hides `hyprland.conf`, and since 0.57 only the Lua file is read. `desktop.hypr_main()` picks the file this Hyprland reads, and never puts a new Lua file in front of settings of yours. The look is written once, in the old way, and `wayland.hypr_lua()` translates it. A new file begins as a copy of the one Hyprland ships, or there would be no shortcuts.
- **No graphics card.** In a virtual machine GTK runs Vulkan or OpenGL on the processor. Blurred shadows and a wallpaper scaled in every frame cost most of the time there, so shadows are a few soft layers and the wallpaper is kept at the size of the monitor. If there is no render device at all, the app asks GTK for its plain renderer, which is half again as fast in that case (`_without_gpu()` in `__main__.py`).

- **Handles that ran away from the pointer.** `Gtk.GestureDrag` measures on the widget it belongs to. When that widget is the handle being moved, every step changes the thing it is measured against: the line on the monitor jumps back and forth and ends about half way. `widgets.slide()` converts the pointer to a widget that doesn't move.
- **A small change repainted everything.** GTK compares the children of a frame with those of the last one, in order. One child more on the left of the line, and nothing after it matches any more. So `Flat.beside()` gives every strip a place of its own, whichever of the two desktops it shows. The part painted for each step went from about 375,000 to 84,000 pixels in a window of 1900 by 1060.
- **Settings files with keys in them.** The settings of AI assistants can hold keys to online services. `set_key()` in `modules/ai.py` changes one key, reads the result again and compares it with what it should be; if anything else differs, the file stays as it was. ChatGPT's `config.toml` is edited in the same way, without a copy in the backups. Hermes writes its own `config.yaml` while it runs, so LinuxRicer uses `hermes skin use` there and never makes a copy of that file.
- **OpenCode Desktop keeps its choice in a database**, and locks it for as long as it is open. So the theme can only be chosen while OpenCode is closed; if it is open, LinuxRicer says so. After that first time only the theme file changes. ChatGPT reads its colours when it starts, and a contrast above its own default would switch its high contrast mode on, so LinuxRicer uses exactly that default.
- **Claude Desktop drops a palette without a word** if some text on it can't be read. The greys are therefore built from the lightness of the page, pages of middling lightness are moved towards black or white, and every role is checked against the surface it is used on. A test does that for every bundled rice.
- **Later lines win.** kitty, tmux, Vim and Alacritty let a later line or import override ours, and other tools append their own blocks. Blocks for those files are always moved to the end, and Alacritty's import is kept last in its `import` list.
- **A pattern with `\s` crosses lines.** Replacing one setting with a regular expression like `^\s*theme ...\s*$` also swallows the empty lines around it. Assignments are replaced line by line.
- **tmux never starts clean.** Options set by a theme plugin earlier in `tmux.conf`, or by the previous rice in a running server, stay until something changes them, and `status-bg` wins over `status-style`. The generated config first resets every colour option (`_TMUX_RESET` in `modules/cli.py`). A test loads each layout after other themes and compares it with the same layout on a clean server.
- **Browsers don't follow a theme folder by themselves.** Flathub's launcher for Brave and Chromium (cobalt) reads a flags file, so the theme is passed with `--load-extension` at every start. Only the last such flag counts, so the block repeats the folders you load yourself. Browsers without that launcher keep the manual step.
- **Sway reload keeps old gaps.** `swaymsg reload` doesn't change gaps on workspaces that are already open, so the plan also sends `gaps inner all set` and `gaps outer all set`.
- **A Sway config with only our include.** Where there is no `~/.config/sway/config`, a new one with just the theme would mean a desktop without key bindings. So the distribution's `/etc/sway/config` is copied first.
- **Rounded corners on Sway.** Plain Sway can't round windows. SwayFX can, so the plan adds `corner_radius`, shadows and blur only when `sway --version` says SwayFX.
- **GtkSourceView 3 and 4** reject the `<metadata>` node that version 5 needs, so each gets its own scheme file.
- **Icon themes are mostly symlinks.** Dropping the links would break them, and following them would be dangerous. The archive installer keeps relative links that stay inside the theme and creates them after the files, never through another link.
- **Compressed tars can't seek backwards.** Listing members first and extracting later rereads a `.tar.xz` file from the start for each member. Extraction walks the archive once, in order.
- **Arch package file names.** `.MTREE` needs octal escapes for spaces, `#` and non-ASCII, which icon themes have plenty of (`_mtree_name()` in `tools/build_packages.py`).
- **A palette name with a line break** would end the comment it is written into, and the rest of it would be a line of its own in tmux.conf. Names are cleaned whenever they are set (`core/palette.py`), and a test checks tmux, Vim, Neovim and Firefox output.
