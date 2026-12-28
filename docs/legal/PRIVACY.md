# Privacy policy

How LinuxRicer handles personal data, written to meet the EU General Data Protection Regulation (GDPR, Regulation (EU) 2016/679) and the Italian Personal Data Protection Code (Legislative Decree 196/2003).
Short version: the app sends nothing about you anywhere, and the author receives no data from it. [Versione italiana](PRIVACY.it.md).

- 🟢 [In short](#in-short)
- 🧑 [Who is responsible](#who-is-responsible)
- 💻 [What the app does on your computer](#what-the-app-does-on-your-computer)
- 🌐 [The few things that go online](#the-few-things-that-go-online)
- 💬 [When you contact the author](#when-you-contact-the-author)
- 📦 [Downloads and package repositories](#downloads-and-package-repositories)
- ⚖️ [Your rights](#your-rights)
- 🧒 [Children](#children)
- 🔄 [Changes to this policy](#changes-to-this-policy)

Last updated: 28 December 2026, for LinuxRicer 1.12.2.

## In short

- LinuxRicer contains no analytics, advertising, tracking, crash reporting service or update check. It never sends anything about you or your computer to the author or to anyone else.
- There are no accounts and no cookies.
- Everything LinuxRicer reads (your desktop, your config files, your wallpapers) is processed on your computer, under your control, and stays there.
- The app only goes online for things you pick: the free fonts of a rice you choose (on by default; you can switch it off, or have it ask first), two tmux plugins, and software from your own package manager (both off by default).
- The author only gets personal data if you choose to contact them, for example by opening an issue on GitHub.

## Who is responsible

LinuxRicer is free software written and maintained by **HexRelic**, a private individual who publishes the project under that name. For the personal data described in [When you contact the author](#when-you-contact-the-author), HexRelic is the data controller.

Contact for privacy requests and anything private: [roundish-old-comic@duck.com](mailto:roundish-old-comic@duck.com). You can also use the project's GitHub page, https://github.com/HexRelic/LinuxRicer, where the private form under **Security**, **Report a vulnerability** is read only by the maintainer.

There is no data protection officer: one isn't required for a project that processes no personal data on a large scale (Article 37 GDPR).

## What the app does on your computer

When you use LinuxRicer, the data stays on your computer and is handled by the app for you. The author has no access to it, and none of it is transmitted.

- **Detecting your system.** LinuxRicer reads which distribution, desktop, session and package manager you use, and which supported programs, fonts, themes, Flatpak apps and GNOME extensions are installed. This is shown on screen and used to decide what it can theme.
- **Your config files.** It reads the config files of the programs you choose to theme, to show you what would change, and writes its own files and settings for them inside your home folder. Writing outside your home folder (for example the login screen) only happens if you allow it in Settings, and each time your system asks for your password.
- **Wallpapers and palettes.** Pictures you pick are read to show them and to extract colours from them. Wallpapers LinuxRicer generates are saved in its data folder. If you theme the login screen, the boot menu or the splash, a copy of your wallpaper goes outside your home folder, where every account on this computer can see it; you can choose a plain colour for the login screen instead, and Undo removes the copy.
- **Backups and snapshots.** Before changing a file, LinuxRicer copies its old contents into a backup, so Undo can put it back. When it opens, it can also save a snapshot of every file and setting it manages. These copies can contain whatever was in your config files, such as folder names, your user name or a key you keep in a settings file. They stay in your home folder, readable only by you. LinuxRicer keeps the most recent 40 backups and 10 session snapshots by default (you can change both in Settings), plus the snapshot of your original setup, and deletes older ones. You can delete any of them yourself in History.
- **Checking what was applied.** LinuxRicer keeps a list of the files and settings it applied, with a checksum of each file and the rice it came from, in `~/.local/state/linuxricer`. A few seconds after you apply something, and each time it opens, it compares that list with your desktop, to tell you what other programs changed. You can turn off the check at opening in Settings. The list stays on your computer, readable only by you.
- **Flatpak apps.** If *All other Flatpak apps* is switched on, as it is at first, an apply lets every Flatpak app on your computer read three places it could not see before: `~/.config/gtk-4.0`, your theme folders and `~/.config/kdeglobals`. They hold colours, fonts and theme files. The apps can't change them, and `~/.config/gtk-3.0`, where your file manager keeps its bookmarks, is not opened. You see this before you apply, and Undo takes it back.
- **Location for light and dark.** If you turn on the automatic switch at sunrise and sunset, you type a latitude and longitude. They are saved in LinuxRicer's settings and used only to compute sunrise and sunset on your computer. No location service is used. A systemd user timer, which you can turn off at any time, runs the switch.
- **Previews.** Previews of your prompt, tmux bar and GTK windows are drawn by short-lived helper processes that use a throw-away home folder and can't change your real desktop.
- **Settings, rices and the log.** Preferences, your rices and exported files are saved under `~/.config/linuxricer` and `~/.local/share/linuxricer`. A local log in `~/.local/state/linuxricer` records what the app did, including file paths; it's limited to about 1 MB, and you can view it, clear it or turn it off in Settings. It's never sent anywhere.
- **Exported rices.** A rice you export contains its name, palette, fonts and options, without the path of your wallpaper. If you share it, you decide who gets it.

Uninstalling LinuxRicer leaves its folders in your home, so you can still undo; delete `~/.config/linuxricer`, `~/.local/share/linuxricer`, `~/.local/state/linuxricer` and `~/.cache/linuxricer` to remove everything. The author never has a copy of any of it.

## The few things that go online

LinuxRicer only connects to the internet in these cases, each one following from something you choose:

- **The fonts of a rice.** When you pick a rice that uses a font you don't have, LinuxRicer downloads it from GitHub (`raw.githubusercontent.com`) if it is free, or a free one that looks like it if it isn't. It can only ask for the files on a fixed list that comes with the app, and checks each one before using it. This is on by default, because the rice would not look as shown without its fonts, and the app tells you the first time. In **Settings**, **Software and fonts**, you can have it ask first, or keep your own fonts and never download any. As with any download, GitHub sees your IP address and which file is requested, and handles them under its own [privacy statement](https://docs.github.com/site-policy/privacy-policies/github-general-privacy-statement). The request carries the name of the app, and nothing about you or your computer: no cookies, no identifier, no version of the app or of your system.
- **tmux plugins.** If you turn on *Install TPM and tmux-autoreload* on the tmux page and apply, LinuxRicer downloads those two projects from GitHub (`github.com` or `codeload.github.com`) at fixed, checked versions. As with any download, GitHub sees your IP address and the request, and handles them under its own [privacy statement](https://docs.github.com/site-policy/privacy-policies/github-general-privacy-statement). Nothing about you is sent with the request. Once TPM is installed, it also installs any other plugins your own `tmux.conf` lists, from wherever those plugins are published; that comes from your configuration, not from LinuxRicer.
- **Installing software.** By default LinuxRicer only shows the install command for you to copy. If you choose *Install it, with my password* in Settings and confirm, it runs your distribution's own package manager or Flatpak, which download from your distribution's repositories or from Flathub under those services' own policies.
- **Links.** Project pages and other links open in your web browser only when you click them.

## When you contact the author

If you write to the author by email, or open an issue, comment, send a pull request or file a private report on GitHub, the author receives what you choose to send: your email address or GitHub username and profile, the text, and any attachment (for example a log or a screenshot).

- **Purpose:** answering you, fixing bugs and security problems, and keeping a record of the project's development.
- **Legal basis:** the author's legitimate interest in maintaining the project and replying to the people who use it (Article 6(1)(f) GDPR). You don't have to provide anything; without it, the author just can't answer.
- **Who else sees it:** issues, comments and pull requests are public on GitHub. Private reports are visible only to the maintainer. GitHub, Inc. hosts the project and processes this data as an independent controller under its own [privacy statement](https://docs.github.com/site-policy/privacy-policies/github-general-privacy-statement), including transfers outside the European Economic Area with the safeguards described there. Emails pass through DuckDuckGo's Email Protection forwarding service, which doesn't keep them, to the author's private mailbox; the email providers involved handle messages only to deliver and store them. The author does not sell or share your data with anyone else.
- **How long:** public issues and pull requests stay as part of the project's history for as long as the project exists. Emails and private reports are deleted when they're no longer needed to handle the problem, at the latest two years after it's closed. You can ask for your data to be removed at any time (see [Your rights](#your-rights)); you can also edit or delete your own comments on GitHub yourself.

Logs and screenshots can show file paths, your user name or the programs you use. Check them before you attach them to a public issue.

No automated decisions or profiling are made about you.

## Downloads and package repositories

LinuxRicer is downloaded from GitHub: from the project's Releases page, or from HexRelic's apt and pacman repository, which serves all of HexRelic's Linux apps.

If you add that repository, your package manager gets the package list from hexrelic.github.io every time it looks for updates, and new versions of LinuxRicer too. That address is GitHub Pages, and GitHub [logs the IP addresses of its visitors](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages#data-collection) for security. GitHub sees your IP address, the time and what was downloaded, and decides on its own how to handle that, under its own [privacy statement](https://docs.github.com/site-policy/privacy-policies/github-general-privacy-statement). If you remove the repository from your system, these connections stop.

The author gets none of these logs, and only sees aggregate download counts of the Releases page: never who downloaded the app or who checks for updates.

## Your rights

Under Articles 15 to 22 GDPR you can ask the author for access to your personal data, its rectification or erasure, restriction of processing, data portability, and you can object to processing based on legitimate interest. Write to [roundish-old-comic@duck.com](mailto:roundish-old-comic@duck.com) (or use the channels in [Who is responsible](#who-is-responsible)). The author may ask for information to confirm your identity when that's needed to know which data is yours. You'll get an answer within one month, extendable by two further months for complex requests (Article 12 GDPR). Requests are free of charge.

Since the app itself sends nothing, the author holds no data about how you use LinuxRicer and can't answer questions about it: that data is only on your computer.

You also have the right to lodge a complaint with a supervisory authority (Article 77 GDPR): in Italy the Garante per la protezione dei dati personali, https://www.garanteprivacy.it, or the authority of the EU country where you live or work.

## Children

LinuxRicer collects no personal data from anyone, children included. Contacting the author happens on GitHub, which has its own minimum age.

## Changes to this policy

If the way LinuxRicer handles data changes, this policy is updated before the change is released, with a new date at the top and a note in the release notes. The complete history of the text is in the project's git repository.

This policy is also available in Italian. If the two versions differ, the Italian one prevails.
