# Terms of use

The conditions for using LinuxRicer, a free desktop theming app for Linux, and what the author is and isn't responsible for.
LinuxRicer changes the config files of other programs, so please read the part about your responsibilities. [Versione italiana](TERMS.it.md).

- 📜 [The license comes first](#the-license-comes-first)
- 🆓 [Free of charge](#free-of-charge)
- 🎨 [What LinuxRicer does](#what-linuxricer-does)
- ✋ [Your responsibilities](#your-responsibilities)
- 🛡️ [Warranty and liability](#warranty-and-liability)
- 🏷️ [Name and logo](#name-and-logo)
- 🧩 [Third-party components](#third-party-components)
- 🔄 [Changes](#changes)
- 🏛️ [Applicable law and courts](#applicable-law-and-courts)
- 📮 [Contact](#contact)

Last updated: 26 December 2026, for LinuxRicer 1.11.2.

## The license comes first

LinuxRicer is free software by HexRelic, released under the [GNU General Public License, version 3 or any later version](../../LICENSE) (GPL). The GPL decides what you may do with the program and its source code: run it for any purpose, study it, change it, and share it, with or without changes, under the same license.

These terms don't take away or limit any of those rights. They explain how the app works, what you're responsible for, and what the author is liable for. If anything here appears to conflict with the GPL, the GPL prevails. You don't need to accept these terms to run LinuxRicer; they describe the conditions under which the author provides it.

## Free of charge

LinuxRicer costs nothing, has no paid features, shows no advertising, needs no account and collects no personal data (see the [privacy policy](PRIVACY.md)). It isn't provided as part of a commercial activity. There's no contract for payment and no obligation of the author to provide updates, support or availability, although they try to fix reported problems.

## What LinuxRicer does

LinuxRicer writes config files, theme files and desktop settings for the programs you choose, so they share one look. It shows every change in a review before applying it, backs up the old contents of each file it changes, and can undo its changes from those backups.

Undo can only restore what was backed up. If you turn off backups in Settings, delete them, or change a file yourself after LinuxRicer wrote it, Undo may not be able to put everything back exactly. Some changes depend on other programs: a program may read its config differently in a later version, or ignore a setting LinuxRicer wrote.

Two features are off by default and do more than write files in your home folder:

- **Changes outside your home folder,** such as the login screen, which your system confirms with your password each time;
- **Installing software** through your distribution's package manager or Flatpak, again with your system's own confirmation.

## Your responsibilities

By using LinuxRicer you agree that:

- you read the review before you apply, and keep your own backups of anything you can't afford to lose, especially before allowing changes outside your home folder;
- you only change computers and accounts that you're allowed to change; on a computer that belongs to someone else, such as your employer or school, you follow their rules;
- if you share a rice, a theme or a wallpaper made with LinuxRicer, you respect the licenses of the themes and fonts it includes (see [Third-party components](#third-party-components));
- you comply with the law that applies to you.

## Warranty and liability

As the GPL states in sections 15 and 16, LinuxRicer is provided **"as is", without warranty of any kind**, to the extent permitted by applicable law. The author does not guarantee that it is free of errors, that it suits a particular purpose, or that it works with every distribution, desktop or program version.

To the extent permitted by law, the author is not liable for any damage resulting from the use of LinuxRicer or the impossibility to use it, including lost or changed settings, a desktop that doesn't start as expected, or problems caused by software installed through your package manager.

Nothing in these terms excludes or limits liability that can't be excluded or limited by law. In particular, under Italian law the author remains liable for wilful misconduct and gross negligence (article 1229 of the Italian Civil Code). If you are a consumer, the rights that mandatory consumer protection law gives you, including those concerning death or personal injury (article 33 of the Italian Consumer Code), are not affected.

## Name and logo

The GPL covers the code. The name "LinuxRicer" and the LinuxRicer logo are distinctive signs of the project and aren't licensed with it; [TRADEMARKS.md](../../TRADEMARKS.md) explains what you can do with them. This doesn't restrict any right the GPL gives you over the code.

## Third-party components

LinuxRicer ships themes, colour-scheme ports and a font made by others, each under its own license. They are listed, with their license texts, in the app under **Settings, Legal, Open source credits** and in [THIRD_PARTY_LICENSES.md](../../THIRD_PARTY_LICENSES.md). The fonts and tmux plugins it can download, and the software your package manager installs, come under their own licenses.

## Changes

These terms may be updated, for example when LinuxRicer gains a feature. The current version is always in the app and in the project's repository, with its date at the top; the complete history is in the git repository. A new version applies to the releases published after it.

## Applicable law and courts

These terms are governed by Italian law. If you are a consumer living in another country, you keep the protection of the mandatory rules of the country where you live (Article 6 of Regulation (EU) 593/2008).

If you are a consumer, disputes go to the court of the place where you live or are domiciled (article 66-bis of the Italian Consumer Code, Legislative Decree 206/2005, and Regulation (EU) 1215/2012). Otherwise, the courts of Italy have jurisdiction.

These terms are also available in Italian. If the two versions differ, the Italian one prevails.

## Contact

Questions about these terms: [roundish-old-comic@duck.com](mailto:roundish-old-comic@duck.com), or the project's GitHub page, https://github.com/HexRelic/LinuxRicer. See the [legal notice](LEGAL-NOTICE.md).
