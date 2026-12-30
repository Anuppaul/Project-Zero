#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
unset PYTHONOPTIMIZE
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python3 -B - "$work" <<'PY'
from pathlib import Path
import sys
sys.path[:0]=['r30w','r30q']
from extend import body
from build import records
d=Path(sys.argv[1]);d.joinpath('301.bin').write_bytes(body(records(Path('r30v/expanded.pzc').read_bytes())[167][2]))
PY
python3 -B r30w/layout.py "$work/302.bin"
python3 -B r30w/render.py "$work/303.bin"
for id in 301 302 303; do cmp "$work/$id.bin" "r30w/$id.bin"; done
python3 -B r30w/pack.py r30v/expanded.pzc "$work/301.bin" "$work/302.bin" "$work/303.bin" "$work/expanded.pzc"
cmp "$work/expanded.pzc" r30w/expanded.pzc
python3 -B r30w/window.py "$work/expanded.pzc" "$work/ime-native-x11" r30w
cmp "$work/ime-native-x11" r30w/ime-native-x11
python3 -B r30w/package.py "$work" "$work/dist"
name=project-zero-expanded-r30w-lab-linux-x86_64
cmp "$work/dist/$name.tar.gz" "r30w/dist/$name.tar.gz"
tar -xzf "$work/dist/$name.tar.gz" -C "$work"
tar -xzf r30v/dist/project-zero-expanded-r30v-lab-linux-x86_64.tar.gz -C "$work"
base="$work/project-zero-expanded-r30v-lab-linux-x86_64"; kit="$work/$name"
(cd "$base" && sha256sum -c SHA256SUMS >/dev/null)
(cd "$kit" && sha256sum -c SHA256SUMS >/dev/null)
for f in "$base"/bin/* "$base"/examples/*; do
 case "${f##*/}" in ime-window|ime-native-pane|ime-native-edit) test ! -e "$kit/${f#"$base"/}";; *) cmp "$f" "$kit/${f#"$base"/}";; esac
done
echo 'PASS deterministic archive, 17 prior active apps preserved, 3 historical GTK editors excluded'
python3 -B r30w/test_host.py "$kit/examples/ime-native-x11"
python3 -B r30w/test_dependencies.py "$kit"
python3 -B r30w/test_clipboard.py
/usr/bin/python3 -B r30w/test_break.py
/usr/bin/python3 -B r30w/test_live.py "$kit/examples/ime-native-x11"
/usr/bin/python3 -B r30w/test_xim.py "$kit/examples/ime-native-x11"
/usr/bin/python3 -B r30w/test_compose.py "$kit/examples/ime-native-x11"
/usr/bin/python3 -B r30w/test_lifecycle.py "$kit/examples/ime-native-x11"
python3 -B r30w/catalog_replay.py "$kit"
