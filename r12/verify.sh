#!/bin/bash
# Run on a disposable X11 display.
set -euo pipefail
cd "$(dirname "$0")"
d=$(mktemp -d ./check.XXXXXX)
trap 'rm -rf "$d"' EXIT
r=../r11
bash build.sh | cmp - resources
echo 'R12 ELF reconstruction PASS'
cat >"$d/api" <<'END'
+.Fngtk_tree_model_iter_n_children; +.Fogtk_tree_model_get_iter_first;
END
sed '1s/^:E /:.Fv /' resources.z >"$d/body"
cat "$r"/lib/*.api "$r"/app/{resources,report}.api delta.api "$d/api" "$r"/app/objects.z \
  "$r"/lib/{base,cpu,gpu}.z groups.z "$r"/lib/{io,plot}.z process.z sensors.z \
  "$r"/lib/{store,system}.z rows.z metrics.z "$d/body" fixture.z "$r"/app/{style.z,ui.xml} | "$r/zero" >"$d/test"
chmod +x "$d/test"
G_DEBUG=fatal-warnings timeout 20 "$d/test" >"$d/result"
diff -u - "$d/result" <<'END'
1 42 7 7
1 7 7 7
1 42 7 7
1 7 7 7
1 42 13 13
1 13 13 13
empty
empty
1 42 13 13
1 13 13 13
END
echo 'GTK process and group insert, repeat, numeric update, removal and reappearance PASS'
