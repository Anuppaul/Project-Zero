#!/bin/bash
# Deliberately instrument a separate test ELF, never the measured production binary.
set -euo pipefail
cd "$(dirname "$0")"
r=../r11
p=../r12
q=../r13
d=$(mktemp -d ./trace.XXXXXX)
trap 'rm -rf "$d"' EXIT
export G_DEBUG=fatal-warnings GSETTINGS_BACKEND=memory XDG_DATA_HOME="$PWD/$d/data" NO_AT_BRIDGE=1
echo '+.Zngtk_tree_model_iter_n_children;' >"$d/api"
sed 's/^:.Ts /:.Ts \/.Zs /;s@/.EP BB@/.EP /.Zt BB@;s@:.Ep /.ES @:.Ep /.ES /.Zu @' resources.z > "$d/ui"
sed 's/\$.Vo >.eR/$.Vo >.eR \/.Zf/' events.z >"$d/events"
cat "$r"/lib/*.api "$r"/app/{resources,report}.api "$p"/delta.api "$q"/lazy.api events.api "$d/api" objects.z \
 "$r"/lib/base.z cpu.z "$r"/lib/gpu.z "$p"/groups.z "$r"/lib/{io,plot}.z process.z "$p"/sensors.z \
 "$r"/lib/{store,system}.z "$p"/{rows,metrics}.z lazy.z "$q"/pages.z read.z "$d/events" probe.z "$d/ui" "$r"/app/style.z ui.xml | "$r/zero" > "$d/resources"
chmod +x "$d/resources"
python3 trace_events.py "$d/resources"
