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
start example.txt
[[ $(title) == *example.txt ]]
pass 'CLI UTF-8 load'
save_as "$HOME/a file.txt"
cmp example.txt "$HOME/a file.txt"
pass 'Save As, direct entry with spaces, multilingual byte match'
save_as cancel
[[ $(title) == *'a file.txt' ]]
pass 'Save As cancellation'
key ctrl+End
type_text 'added'
key ctrl+s
cat example.txt > "$HOME/expected"; printf added >>"$HOME/expected"
cmp "$HOME/expected" "$HOME/a file.txt"
pass 'Save targets new path'
key ctrl+n
type_text 'alpha alpha'
key ctrl+a ctrl+c End ctrl+v
key ctrl+a ctrl+x ctrl+v
save_as "$HOME/edit"
printf 'alpha alphaalpha alpha' | cmp - "$HOME/edit"
pass 'New, select, copy, paste, cut'
key ctrl+f
type_text 'alpha'
key Return
click 480 72
type_text 'B'
click 694 71
key ctrl+s
grep -qx 'B alphaalpha alpha' "$HOME/edit"
pass 'Find and Replace'
click 798 71
key ctrl+s
grep -qx 'B BB B' "$HOME/edit"
pass 'Replace all'
click 223 28
key ctrl+s
grep -qx 'B alphaalpha alpha' "$HOME/edit"
click 309 28
key ctrl+s
grep -qx 'B BB B' "$HOME/edit"
pass 'Undo and redo'
open_file "$HOME/a file.txt"
[[ $(title) == *'a file.txt' ]]
key ctrl+z ctrl+s
cmp "$HOME/expected" "$HOME/a file.txt"
pass 'Open resets history'
open_file cancel
[[ $(title) == *'a file.txt' ]]
pass 'Open cancellation'
for i in 1 2 3; do
 save_as "$HOME/copy$i"
 cmp "$HOME/expected" "$HOME/copy$i"
 open_file "$HOME/a file.txt"
 [[ $(title) == *'a file.txt' ]]
done
pass 'Repeated direct Open and Save As, fatal GTK warnings enabled'
printf keep > "$HOME/exists"
save_as "$HOME/exists"
xdotool mousemove 528 447 click 1; sleep .35; focus
grep -qx keep "$HOME/exists"
[[ $(title) == *'a file.txt' ]]
pass 'Overwrite declined'
save_as "$HOME/exists"
xdotool mousemove 670 447 click 1; sleep .35; focus
cmp "$HOME/expected" "$HOME/exists"
pass 'Overwrite accepted'
key ctrl+n
type_text 'draft1'
click 244 119
type_text 'draft2'
click 423 119
type_text 'draft3'
click 77 119
sleep 4
for i in 1 2 3;do printf "draft$i"|cmp - "$HOME/cache/pz3/draft-$i.txt";done
pass 'Three independent autosaved drafts'
stop_dirty
start
[[ $(title) == *●* ]]
stop_dirty
start
[[ $(title) == *●* ]]
for i in 1 2 3; do
 click $((80+(i-1)*168)) 118
 click 170 163
 key ctrl+End
 type_text '+'
 dialog ctrl+s 'Save as' "$HOME/recovered$i"
 printf "draft$i+" | cmp - "$HOME/recovered$i"
 test ! -e "$HOME/cache/pz3/draft-$i.txt"
done
pass 'Two forced exits, restored all drafts untitled, edits saved and drafts cleared'
key ctrl+q
sleep .5
! kill -0 "$pid" 2>/dev/null || exit 1
wait "$pid"
pid=
test ! -s "$HOME/log"
echo 'PASS  Clean exit with empty GTK stderr'
