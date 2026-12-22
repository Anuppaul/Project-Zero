#!/bin/bash
# Use only in an isolated X11 test session, with no other running Resources.
set -euo pipefail
cd "$(dirname "$0")"
bash build.sh | cmp - resources
echo 'R13 byte reconstruction PASS'
python3 check_layout.py
d=$(mktemp -d)
pid=
cleanup(){
    if [[ -n $pid ]]; then kill "$pid" 2>/dev/null || true; wait "$pid" || true; fi
    rm -rf "$d"
}
trap cleanup EXIT
export XDG_DATA_HOME="$d" G_DEBUG=fatal-warnings NO_AT_BRIDGE=1 GSETTINGS_BACKEND=memory LC_ALL=C.UTF-8
start(){
    ./resources 2>>"$d/errors" & pid=$!
    w=$(timeout 15 xdotool search --sync --all --onlyvisible --pid "$pid" --name '^Resources$' |head -1)
    xdotool windowfocus "$w"
    sleep .7
}
stop(){
    kill -0 "$pid"
    kill "$pid"
    wait "$pid" || true
    pid=
    if [[ -s $d/errors ]]; then cat "$d/errors"; exit 1; fi
}
start
xdotool key F10
sleep 1
file="$d/project-zero/latest.csv"
test "$(wc -l <"$file")" -eq 1
stop
echo "Direct F10 from Apps with no snapshot PASS"
start
xdotool key F6
sleep .6
xdotool mousemove --window "$w" 70 188 click 1
sleep 1
mkdir -p evidence
import -window "$w" -strip evidence/paused.png
xdotool key F6
sleep .5
for y in 85 130 188 85 130; do
    xdotool mousemove --window "$w" 70 "$y" click 1
    sleep .3
done
xdotool key F9
sleep 1
xdotool key F10
sleep 1
test "$(wc -l <"$file")" -eq 2
stop
echo "Pause, deferred Processor, resume, repeated switches, save and export PASS"
