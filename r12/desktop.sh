#!/usr/bin/env bash
# Run only inside a disposable 1200x850 Xvfb desktop. Replaces evidence captures.
set -euo pipefail
cd "$(dirname "$0")"
tmp=$(mktemp -d)
export XDG_DATA_HOME="$tmp/data" G_DEBUG=fatal-warnings GSETTINGS_BACKEND=memory NO_AT_BRIDGE=1 LC_ALL=C.UTF-8
mkdir -p evidence
pid=
stop(){ if [[ -n $pid ]]; then kill "$pid"; wait "$pid" || :; pid=; fi; }
trap 'stop; rm -rf "$tmp"' EXIT
start(){
  ./resources 2>>"$tmp/gui.log" & pid=$!
  w=$(timeout 20 xdotool search --sync --onlyvisible --pid "$pid" --name 'Resources'|head -1)
  xdotool windowfocus "$w"
}
shot(){
  sleep 1.8
  kill -0 "$pid"
  import -window "$w" -strip "evidence/$1.png"
  echo "Captured $1"
}
tab(){ xdotool mousemove --window "$w" 70 "$1" click 1 mousemove --window "$w" 998 61; }
start
sleep 4
shot groups
tab 130
xdotool mousemove --window "$w" 704 72 click 1
shot processes
xdotool key ctrl+f
sleep .6
xdotool type resources
shot search
xdotool key ctrl+f
sleep 1
tab 254; shot memory
tab 328; shot hardware
tab 397; shot storage
tab 462; shot network
tab 532; shot battery
tab 188; shot overview
xdotool mousemove --window "$w" 1026 456 click 1
shot cores
xdotool mousemove --window "$w" 1026 456 click 1
xdotool key F7
sleep 4
tab 85; shot dark
xdotool key F6
sleep 1
xdotool key F9
sleep 1
xdotool key F10
shot snapshots
db="$XDG_DATA_HOME/project-zero"
test -s "$db/resources.db"
test "$(wc -l <"$db/latest.csv")" = 2
cp "$db/latest.csv" "$tmp/first"
stop
start
xdotool key F9; sleep 1; xdotool key F10; sleep 1
test "$(wc -l <"$db/latest.csv")" = 3
tail -1 "$tmp/first"|cmp - <(tail -1 "$db/latest.csv")
awk -F, 'NR>1 && (NF!=6 || $2>100 || $3>100 || $4>100){exit 1}' "$db/latest.csv"
echo 'Save, restart, second save, CSV order and column bounds PASS'
xdotool key F8
sleep 1
test "$(xdotool search --onlyvisible --pid "$pid" --class '.*'|wc -l)" -ge 2
echo 'Secondary dialog visible'
stop
if [[ -s "$tmp/gui.log" ]]; then cat "$tmp/gui.log"; exit 1; fi
echo 'GTK fatal-warnings run PASS'
