#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
unset PYTHONOPTIMIZE
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
tar -xzf r30s/dist/project-zero-expanded-r30s-lab-linux-x86_64.tar.gz -C "$work"
base="$work/project-zero-expanded-r30s-lab-linux-x86_64"
(cd "$base" && sha256sum -c SHA256SUMS >/dev/null)
python3 -B r30t/display.py "$work/293.bin"
cmp "$work/293.bin" r30t/293.bin
python3 -B r30t/pack.py "$base" "$work/293.bin" "$work/new"
cmp "$work/new/expanded.pzc" r30t/expanded.pzc
cmp "$work/new/ime-display" r30t/ime-display
python3 -B r30t/package.py "$work/new" "$work/dist"
cmp "$work/dist/project-zero-expanded-r30t-lab-linux-x86_64.tar.gz" r30t/dist/project-zero-expanded-r30t-lab-linux-x86_64.tar.gz
tar -xzf "$work/dist/project-zero-expanded-r30t-lab-linux-x86_64.tar.gz" -C "$work"
kit="$work/project-zero-expanded-r30t-lab-linux-x86_64"
(cd "$kit" && sha256sum -c SHA256SUMS >/dev/null)
for f in "$base"/examples/* "$base"/bin/*; do
    cmp "$f" "$kit/${f#"$base"/}"
done
echo 'PASS reproducible archive, all prior examples and tools preserved'
/usr/bin/python3 -B r30t/test_display.py
/usr/bin/python3 -B r30t/test_stream.py "$kit/examples/ime-scalar" "$kit/examples/ime-display"
python3 -B r30t/catalog_replay.py "$kit"
