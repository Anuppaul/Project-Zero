#!/usr/bin/env bash
set -euo pipefail
# Use only in a private Xvfb session, no window manager, GTK Adwaita, 1x.
cd "$(dirname "$0")"
export HOME=$(mktemp -d) GTK_THEME=Adwaita GSETTINGS_BACKEND=memory NO_AT_BRIDGE=1 G_DEBUG=fatal-warnings
unset GTK_THEME
export XDG_DATA_HOME="$HOME/data" XDG_CONFIG_HOME="$HOME/config" XDG_CACHE_HOME="$HOME/cache"
pid=
trap 'if test -n "$pid"; then kill "$pid" 2>/dev/null || true; fi; rm -rf "$HOME"' EXIT
app=$1
db=$XDG_DATA_HOME/pz004/tasks.bin
start_app(){
 "./$app" & pid=$!
 sleep 1
 w=$(xdotool search --onlyvisible --name 'PZ-004' | head -1)
 xdotool windowfocus "$w"
}
press(){ xdotool key --clearmodifiers "$@"; sleep .13; }
type_text(){ xdotool type --delay 4 "$1"; }
click(){ xdotool mousemove --window "$w" "$1" "$2" click 1; sleep .13; }
stop_app(){ press ctrl+q; wait "$pid"; pid=; }
field(){ dd if="$db" bs=1 skip="$1" count="$2" status=none|tr -d '\000'; }
flag(){ od -An -tu1 -j "$1" -N1 "$db"|tr -d ' '; }
pass(){ echo "$app PASS $*"; }
start_app
press Return
type_text 'Review the release notes'; press Return
type_text 'Check the Ubuntu build'; click 803 94
type_text 'Prepare the project demo'; press Return ctrl+s
test "$(field 0 448)" = 'Review the release notes'
test "$(field 512 448)" = 'Check the Ubuntu build'
test "$(field 1024 448)" = 'Prepare the project demo'
pass 'add via Enter and button, save'
click 113 204; press ctrl+a; type_text 'Review the release'
click 594 204; type_text 2026-12-28
click 720 205; press Home Down Return
click 39 259; press ctrl+s
test "$(field 0 448)" = 'Review the release'
test "$(field 448 48)" = '2026-12-28'
test "$(flag 496)" = 1
test "$(flag 1009)" = 1
pass 'edit, deadline, priority and completion'
stop_app
start_app
press ctrl+s
test "$(flag 1009)" = 1
test "$(field 448 48)" = '2026-12-28'
pass 'close and reload'
if [[ "$app" = todo ]]; then
 import -window "$w" light.png
 press ctrl+d; sleep .4; import -window "$w" dark.png
 press ctrl+m; sleep .4; import -window "$w" compact.png
 press ctrl+m ctrl+d
fi
press ctrl+f; type_text ubuntu; sleep .3
click 105 204; press ctrl+a; type_text 'Filtered'; press ctrl+s
test "$(field 512 448)" = Filtered
pass 'case-insensitive search targets second record'
click 120 145; press ctrl+a BackSpace
click 807 146; press Home Down Down Return
click 820 205; press ctrl+s
test -z "$(field 512 448)"
test "$(flag 1009)" = 0
test "$(field 1024 448)" = 'Prepare the project demo'
pass 'completed filter and delete'
click 807 146; press End Return
click 820 205; press ctrl+s
test -z "$(field 0 448)"
test "$(field 1024 448)" = 'Prepare the project demo'
pass 'high priority filter'
press ctrl+n; type_text 'Auto save'; press Return
stop_app
test "$(field 0 448)" = 'Auto save'
pass 'new shortcut and save on close'
printf bad > "$db"
result=0
"./$app" || result=$?
test "$result" = 2
test "$(cat "$db")" = bad
pass 'reject truncated file without overwriting'
