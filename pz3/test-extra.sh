#!/usr/bin/env bash
# Run only inside a disposable 1200x850 Xvfb display without a window manager.
set -euo pipefail
cd "$(dirname "$0")"
export HOME=$(mktemp -d)
export XDG_CACHE_HOME="$HOME/cache" XDG_CONFIG_HOME="$HOME/config" XDG_DATA_HOME="$HOME/data"
export NO_AT_BRIDGE=1 GSETTINGS_BACKEND=memory LC_ALL=C.UTF-8 G_DEBUG=fatal-warnings
mkdir -p "$XDG_CACHE_HOME"
pid=
cleanup() {
 if [[ -n "$pid" ]]; then kill "$pid" 2>/dev/null || true; fi
 cat "$HOME/log" >&2
 rm -rf "$HOME"
}
trap cleanup EXIT
touch "$HOME/log"
key(){ xdotool key --clearmodifiers "$@"; sleep .18; }
type_text(){ xdotool type --delay 3 -- "$1"; sleep .12; }
click(){ xdotool mousemove --window "$w" "$1" "$2" click 1; sleep .2; }
focus(){ xdotool windowfocus "$w"; }
start(){
 ./pz3 "$@" 2>>"$HOME/log" & pid=$!
 sleep 1
 w=$(xdotool search --onlyvisible --name 'PZ3 ' | head -1)
 focus
}
dialog(){
 key "$1"
 sleep .2
 local d
 d=$(xdotool search --onlyvisible --name "$2" | head -1)
 xdotool windowfocus "$d"
 if [[ "$3" = cancel ]]; then key Escape; else type_text "$3"; key Return; fi
 sleep .3
 focus
}
save_as(){ dialog ctrl+shift+s 'Save as' "$1"; }
open_file(){ dialog ctrl+o 'Open text' "$1"; }
title(){ xdotool getwindowname "$w"; }
pass(){ kill -0 "$pid"; test ! -s "$HOME/log"; echo "PASS  $*"; }
stop_dirty(){ kill -KILL "$pid"; wait "$pid" 2>/dev/null || true; pid=; sleep .25; }
dismiss(){
 local msg
 msg=$(xdotool search --onlyvisible --name '^$'|while read -r id; do xdotool getwindowgeometry "$id" |grep -q 'Geometry: [2-6][0-9][0-9]x[0-9]' && echo "$id" || true; done|tail -1)
 xdotool windowfocus "$msg"
 key Escape
 focus
}
start example.txt
printf '\377bad' >"$HOME/bad"
printf 'a\000b' >"$HOME/nul"
for path in bad nul missing;do
 open_file "$HOME/$path"
 dismiss
 [[ $(title) == *example.txt ]]
done
pass 'Invalid UTF-8, NUL and missing input keep original path'
save_as "$HOME/not-here/missing"
dismiss
[[ $(title) == *example.txt ]]
save_as "$HOME/check"
cmp example.txt "$HOME/check"
pass 'Failed Save As preserves current text and path'
click 460 26
sleep .5
xdotool mousemove 535 325 click 1
xdotool mousemove 760 642 click 1
sleep .6
focus
key ctrl+equal
click 856 70
click 711 26
sleep .4
import -window "$w" "$HOME/custom.png"
click 711 26
click 856 70
key ctrl+minus
pass 'Font selection, zoom, themes and line toggles exercised'
click 251 117
type_text 'unsaved'
click 77 117
key ctrl+q
sleep .4
xdotool mousemove 528 447 click 1
sleep .4
focus
click 251 117
save_as "$HOME/protected"
printf unsaved|cmp - "$HOME/protected"
pass 'Cancel closing with unsaved background tab'
key ctrl+q
wait "$pid"
pid=
test ! -s "$HOME/log"
