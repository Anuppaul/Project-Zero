#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export HOME=$(mktemp -d) GSETTINGS_BACKEND=memory NO_AT_BRIDGE=1 G_DEBUG=fatal-warnings
export XDG_DATA_HOME="$HOME/data" XDG_CONFIG_HOME="$HOME/config" XDG_CACHE_HOME="$HOME/cache"
./books.export & pid=$!
trap 'kill "$pid" 2>/dev/null || true; rm -rf "$HOME"' EXIT
sleep 1.1
w=$(xdotool search --onlyvisible --name 'Reading list' |head -1)
xdotool windowfocus "$w"
xdotool type 'The Guide'; xdotool key Return
xdotool type 'The Home and the World'; xdotool key Return
xdotool mousemove --window "$w" 722 255 click 1; sleep .2; xdotool key End Return; sleep .2
xdotool mousemove --window "$w" 807 146 click 1; sleep .2; xdotool key End Return; sleep .5
import -window "$w" books.png
xdotool mousemove --window "$w" 39 204 click 1; sleep .2; xdotool key ctrl+q; wait "$pid"
test "$(od -An -tu1 -j1008 -N2 "$XDG_DATA_HOME/books/tasks.bin"|xargs)" = "2 1"
test ! -e "$XDG_DATA_HOME/pz004/tasks.bin"
echo "books PASS low priority branch, mark filtered book, isolated namespace"
