#!/bin/bash
# Run an effect in a throwaway headless GNOME Shell and report whether the shell survived.
#
#   tests/effects/shell/run.sh NAME SECONDS [UUID]
#
# Your own session is not touched: home, settings and runtime dir are temporary, and memory
# and CPU are capped, so even a hung shell cannot freeze the machine. Environment:
#   LAB=dir        where results go (default /tmp/lr-effects)
#   HOME_DIR=dir   reuse the home of an earlier run (to test the login after a hang)
#   KILL=1         end with SIGKILL, like a power cut, instead of an orderly logout
#   MONITOR=WxH    screen size (default 1600x900)
#   KEYS="k=v\n.." extra settings for the extension
#   PROBE_*        see probe@effects.test/extension.js
set -u
here=$(cd "$(dirname "$0")" && pwd)
effects=$(cd "$here/../../../linuxricer/data/effects" && pwd)
name=$1
secs=$2
uuid=${3:-new-year-fireworks@localhost}
schema=${uuid%@*}
lab=${LAB:-/tmp/lr-effects}
mkdir -p "$lab"
box=${HOME_DIR:-$(mktemp -d "$lab/$name-XXXX")}
log=$lab/$name.log
ext=$box/.local/share/gnome-shell/extensions
load=true
if [ -z "${HOME_DIR:-}" ]; then
  mkdir -p "$ext" "$box/.config"
  cp -r "$here/probe@effects.test" "$effects/$uuid" "$ext/"
  glib-compile-schemas "$ext/$uuid/schemas"
  printf "%b" "[org/gnome/shell]\nenabled-extensions=['probe@effects.test', 'ubuntu-dock@ubuntu.com', '$uuid']\nwelcome-dialog-last-shown-version='999'\n\n" \
    "[org/gnome/shell/extensions/dash-to-dock]\ndock-position='BOTTOM'\nextend-height=false\ndock-fixed=${DOCK_FIXED:-false}\n\n" \
    "[org/gnome/shell/extensions/$schema]\n${KEYS:-}\n" > "$box/keys"
  load="dconf load / < '$box/keys'"
fi
run=$(mktemp -d "$box/run-XXXX")
chmod 700 "$run"
sig=TERM
[ "${KILL:-0}" = 1 ] && sig=KILL
systemd-run --user --scope -q -p MemoryMax=2500M -p MemorySwapMax=0 -p CPUQuota=$((${CPUS:-2} * 100))% \
  env -u DISPLAY -u WAYLAND_DISPLAY HOME="$box" XDG_CONFIG_HOME="$box/.config" XDG_DATA_HOME="$box/.local/share" \
  XDG_CACHE_HOME="$box/.cache" XDG_RUNTIME_DIR="$run" GSETTINGS_BACKEND=dconf PROBE_DIR="$box" PROBE_UUID="$uuid" \
  dbus-run-session bash -c "$load; exec timeout -s $sig -k 5 $secs gnome-shell --headless \
  --wayland --no-x11 --virtual-monitor ${MONITOR:-1600x900}" > "$log" 2>&1

last=$(grep -o 'beat t=.*' "$log" | tail -1)
t=$(sed -n 's/^beat t=\([0-9.]*\).*/\1/p' <<< "$last")
# Shell start-up takes a few seconds, so beats must reach at least SECONDS - 7.
verdict=$(awk -v t="${t:-0}" -v s="$secs" 'BEGIN{print (t >= s - 7) ? "alive" : "HUNG"}')
errors=$(grep -cE "JS ERROR|already disposed|\[$schema\] stopped" "$log")
echo "$name: $verdict $last errors=$errors home=$box"
[ "$verdict" = alive ]
