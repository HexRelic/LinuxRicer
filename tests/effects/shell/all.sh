#!/bin/bash
# Both effects in throwaway headless GNOME sessions, about a minute. Three at a time, 2 CPUs each.
#
#   hang    the shell hangs while the fireworks are starting and the machine is reset; the next
#           login must stay dark, and they must come back once the user asks for it
#   break   a runtime error stops the fireworks and not the shell
#   toggle  switching off and on every two seconds is clean
#   night   the last seconds of the year
#   snow    Christmas Snow still runs next to all this
set -u
here=$(cd "$(dirname "$0")" && pwd)
export LAB=${LAB:-/tmp/lr-effects}
mkdir -p "$LAB"
fail=$LAB/failures
: > "$fail"

run() { bash "$here/run.sh" "$@" || echo "$1: shell did not survive" >> "$fail"; }
expect() {  # expect NAME PATTERN [N]: one of the last N heartbeats matches
  grep -o 'beat t=.*' "$LAB/$1.log" | tail -${3:-1} | grep -qE "$2" || echo "$1: expected $2" >> "$fail"
}
clean() {   # clean NAME: nothing of ours in the log that looks like an error
  grep -E 'JS ERROR|isnan|already disposed' -A8 "$LAB/$1.log" | grep -qE 'new-year-fireworks@|christmas-snow@' && echo "$1: errors in the log" >> "$fail"
}

hang() {
  PROBE_HANG=1 KILL=1 bash "$here/run.sh" hang1 20 && echo "hang1: should have hung" >> "$fail"
  expect hang1 'on=1 .* pending=true'
  home=$(ls -dt "$LAB"/hang1-*/ | head -1)
  HOME_DIR=$home run hang2 16
  expect hang2 'on=0 .* safe=true pending=false'
  HOME_DIR=$home PROBE_RESUME=1 run hang3 15
  expect hang3 'on=1 .* safe=false' 8
  clean hang2
  clean hang3
}
broken() {
  PROBE_BREAK=1 run break 38  # without a graphics card a step can be 12 seconds away
  expect break 'on=0 .* safe=true'
  grep -q 'stopped: injected failure' "$LAB/break.log" || echo "break: not reported" >> "$fail"
  PROBE_WINDOWS="Notes,500,300" run snow 24 christmas-snow@localhost
  expect snow 'on=1' 8
  clean snow
}
night() {
  PROBE_MIDNIGHT=9 PROBE_SHOTS="14 22" run night 32
  expect night 'on=1 burning=[1-9][0-9]' 20
  clean night
  PROBE_TOGGLE=1 run toggle 24
  clean toggle
}

hang & broken & night &
wait
if [ -s "$fail" ]; then
  echo "FAILED:"
  cat "$fail"
  exit 1
fi
echo "ok: effects in GNOME Shell"
