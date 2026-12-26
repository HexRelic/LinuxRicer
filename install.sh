#!/usr/bin/env bash
# LinuxRicer installer.
#
#   ./install.sh               install for your user (~/.local), no root needed
#   ./install.sh --uninstall   remove that user install (your rices/backups stay)
#   ./install.sh --check       only check dependencies
#   PREFIX=/usr DESTDIR=pkg ./install.sh --system   for packagers
#
# This script only copies files from this folder. It never downloads anything
# and never installs packages; it prints the command for you instead.
set -euo pipefail
umask 022

APP_ID="io.github.hexrelic.LinuxRicer"
OLD_ID="io.github.linuxricer.LinuxRicer"
SRC="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
MODE="user"
ACTION="install"
for arg in "$@"; do
  case "$arg" in
    --uninstall) ACTION="uninstall" ;;
    --check) ACTION="check" ;;
    --system) MODE="system" ;;
    -h|--help) sed -n '2,11p' "$0"; exit 0 ;;
    *) echo "unknown option: $arg" >&2; exit 2 ;;
  esac
done

if [[ "$MODE" == "user" ]]; then
  if [[ ${EUID:-$(id -u)} -eq 0 ]]; then echo "Run the user install as your normal user, not root." >&2; exit 1; fi
  mkdir -p -- "${XDG_DATA_HOME:-$HOME/.local/share}"
  PREFIX="${XDG_DATA_HOME:-$HOME/.local/share}/.."
  PREFIX="$(cd -- "$PREFIX" && pwd)"
  BIN="$HOME/.local/bin"
else
  PREFIX="${PREFIX:-/usr}"
  BIN="${DESTDIR:-}$PREFIX/bin"
fi
ROOT="${DESTDIR:-}$PREFIX"
SHARE="$ROOT/share"

check() {
  local missing=0
  python3 - <<'PY' || missing=1
import sys
try:
    import gi, cairo
    gi.require_version("Gtk", "4.0"); gi.require_version("Adw", "1")
    from gi.repository import Adw, Gtk
    ok = (Adw.get_major_version(), Adw.get_minor_version()) >= (1, 5)
    print(f"GTK {Gtk.get_major_version()}.{Gtk.get_minor_version()}, libadwaita {Adw.get_major_version()}.{Adw.get_minor_version()}"
          + ("" if ok else "  (1.5+ required)"))
    sys.exit(0 if ok and sys.version_info >= (3, 11) else 1)
except Exception as e:
    print("missing:", e); sys.exit(1)
PY
  if [[ $missing -ne 0 ]]; then
    echo
    echo "Install the dependencies with your package manager, for example:"
    echo "  Debian/Ubuntu/Mint:  sudo apt install python3-gi python3-gi-cairo python3-cairo gir1.2-gtk-4.0 gir1.2-adw-1 librsvg2-common"
    echo "  Arch:                sudo pacman -S python-gobject python-cairo gtk4 libadwaita librsvg"
    echo "  Fedora:              sudo dnf install python3-gobject python3-cairo gtk4 libadwaita librsvg2"
    return 1
  fi
  echo "Dependencies OK."
}

case "$ACTION" in
  check) check; exit $? ;;
  uninstall)
    for id in "$APP_ID" "$OLD_ID"; do
      rm -f -- "$SHARE/applications/$id.desktop" "$SHARE/icons/hicolor/scalable/apps/$id.svg" \
               "$SHARE/metainfo/$id.metainfo.xml"
    done
    rm -f -- "$BIN/linuxricer"
    if [[ -d "$SHARE/linuxricer/linuxricer" ]]; then
      rm -r -- "$SHARE/linuxricer/linuxricer"
      rmdir -- "$SHARE/linuxricer" 2>/dev/null || true
    fi
    echo "Removed LinuxRicer. Your rices, wallpapers and backups in ~/.local/share/linuxricer and ~/.local/state/linuxricer were kept, and so were the bundled icon/GTK themes and fonts (they may be in use)."
    exit 0 ;;
esac

check || exit 1
install -d "$SHARE/linuxricer" "$BIN" "$SHARE/applications" "$SHARE/icons/hicolor/scalable/apps" "$SHARE/metainfo"
# a menu entry under the other app id would show LinuxRicer twice
rm -f -- "$SHARE/applications/$OLD_ID.desktop" "$SHARE/icons/hicolor/scalable/apps/$OLD_ID.svg" \
         "$SHARE/metainfo/$OLD_ID.metainfo.xml"
if [[ -d "$SHARE/linuxricer/linuxricer" ]]; then rm -r -- "$SHARE/linuxricer/linuxricer"; fi
cp -r -- "$SRC/linuxricer" "$SHARE/linuxricer/"
find "$SHARE/linuxricer/linuxricer" -name '__pycache__' -prune -exec rm -r {} +
find "$SHARE/linuxricer/linuxricer" -type f -exec chmod 644 {} +
# Bundled icon and GTK themes (linuxricer/data/bundled, see tools/bundle_themes.py) stay compressed: the
# app unpacks them into each user's ~/.local/share on first start (core/bundled.py). Unpacked they are
# ~34,000 files, and a package manager syncs every one of them on each install and upgrade.
# JetBrains Mono Nerd Font: the icon glyphs used by bars, prompts and tmux (fallback for any UI font).
# The fonts are installed once, below; the app keeps only their licence text for the credits.
install -d "$SHARE/fonts/linuxricer"
install -m 644 "$SRC/linuxricer/data/bundled/fonts/"* "$SHARE/fonts/linuxricer/"
rm -f -- "$SHARE/linuxricer/linuxricer/data/bundled/fonts/"*.ttf
if [[ "$MODE" == "user" ]]; then command -v fc-cache >/dev/null && fc-cache -f "$SHARE/fonts/linuxricer" || true; fi
cat > "$BIN/linuxricer" <<EOF
#!/usr/bin/env python3
import sys
sys.path.insert(0, "$PREFIX/share/linuxricer")
from linuxricer.__main__ import main
sys.exit(main())
EOF
chmod 755 "$BIN/linuxricer"
install -m 644 "$SRC/data/$APP_ID.desktop" "$SHARE/applications/$APP_ID.desktop"
install -m 644 "$SRC/linuxricer/data/icons/$APP_ID.svg" "$SHARE/icons/hicolor/scalable/apps/$APP_ID.svg"
install -m 644 "$SRC/data/$APP_ID.metainfo.xml" "$SHARE/metainfo/$APP_ID.metainfo.xml"
if [[ "$MODE" == "user" ]]; then
  sed -i "s|^Exec=linuxricer|Exec=$BIN/linuxricer|" "$SHARE/applications/$APP_ID.desktop"
  command -v update-desktop-database >/dev/null && update-desktop-database -q "$SHARE/applications" || true
  command -v gtk4-update-icon-cache >/dev/null && gtk4-update-icon-cache -q -t "$SHARE/icons/hicolor" 2>/dev/null || true
fi
echo "Installed LinuxRicer to $SHARE/linuxricer"
echo "Start it from your app menu or run: $BIN/linuxricer"
