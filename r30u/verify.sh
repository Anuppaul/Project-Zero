#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
unset PYTHONOPTIMIZE
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python3 -B r30u/render.py "$work/294.bin"
cmp "$work/294.bin" r30u/294.bin
python3 -B r30u/pack.py r30t/expanded.pzc "$work/294.bin" "$work/expanded.pzc"
cmp "$work/expanded.pzc" r30u/expanded.pzc
python3 -B r30u/window.py r30t/expanded.pzc "$work/ime-native-pane" "$work/294.bin"
cmp "$work/ime-native-pane" r30u/ime-native-pane
python3 -B r30u/package.py "$work" "$work/dist"
cmp "$work/dist/project-zero-expanded-r30u-lab-linux-x86_64.tar.gz" r30u/dist/project-zero-expanded-r30u-lab-linux-x86_64.tar.gz
tar -xzf r30t/dist/project-zero-expanded-r30t-lab-linux-x86_64.tar.gz -C "$work"
tar -xzf "$work/dist/project-zero-expanded-r30u-lab-linux-x86_64.tar.gz" -C "$work"
base="$work/project-zero-expanded-r30t-lab-linux-x86_64"
kit="$work/project-zero-expanded-r30u-lab-linux-x86_64"
(cd "$base" && sha256sum -c SHA256SUMS >/dev/null)
(cd "$kit" && sha256sum -c SHA256SUMS >/dev/null)
for f in "$base"/bin/* "$base"/examples/*; do cmp "$f" "$kit/${f#"$base"/}"; done
echo 'PASS deterministic archive, all prior examples and tools preserved'
python3 -B r30u/test_host.py "$kit/examples/ime-native-pane"
/usr/bin/python3 -B r30u/test_render.py
/usr/bin/python3 -B r30u/test_window.py "$kit/examples/ime-native-pane"
/usr/bin/python3 -B r30q/test_desktop.py "$kit/examples/ime-native-pane"
python3 -B r30u/catalog_replay.py "$kit"
