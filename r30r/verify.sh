#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
unset PYTHONOPTIMIZE
umask 077
tmp=$(mktemp -d "$PWD/.r30r.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
base=project-zero-expanded-r30q-lab-linux-x86_64
name=project-zero-expanded-r30r-lab-linux-x86_64
pin=91206a80e095ed5470e00e6614a7751cf58aa7bb8b9d2d546f16aae1ae199898
sha256sum --quiet -c r30r/SHA256SUMS
sha256sum --quiet -c r30q/SHA256SUMS
python3 -B r30r/visual.py r30q/expanded.pzc "$tmp/expanded.pzc"
cmp "$tmp/expanded.pzc" r30r/expanded.pzc
python3 -B r30r/window.py "$tmp/expanded.pzc" "$tmp/ime-visual"
cmp "$tmp/ime-visual" r30r/ime-visual
python3 -B r30r/package.py "$tmp" "$tmp"
cmp "$tmp/$name.tar.gz" "r30r/dist/$name.tar.gz"
tar -xzf "r30q/dist/$base.tar.gz" -C "$tmp"
tar -xzf "$tmp/$name.tar.gz" -C "$tmp"
kit="$tmp/$name"
apps="$kit/examples"
exe="$apps/ime-window"
python3 -B r30r/test_kit.py "$tmp/$base" "$kit"
python3 -B r30r/audit/audit_inventory.py "$tmp/$base" "$PWD" "$tmp/provenance.tsv"
for tab in consumers provenance; do cmp "$tmp/$tab.tsv" "r30r/audit/$tab.tsv"; done
python3 -B r30r/audit/catalog_replay.py "$kit" "$pin" > "$tmp/catalog.json"
python3 -B - "$tmp/catalog.json" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]))
ref=json.load(open('r30r/audit/catalog-r-observed.json'))
for p in [d,ref]:
    del p['wall_seconds']
    for row in p['results']: del row['ms']
assert d==ref
print('PASS fresh native selection, inspection and digest refusal for every record',d['components'],d['RX'],'RX',d['R'],'R')
PY
python3 -B r30q/test_host.py "$exe"
timeout 60 /usr/bin/python3 -B r30r/test_move.py "$kit/catalogs/expanded.pzc" "$exe"
# The unchanged surrounding validator is pinned to Q's exact 288 bytes.
timeout 45 /usr/bin/python3 -B r30q/test_surrounding.py r30q/expanded.pzc "$exe"
timeout 50 /usr/bin/python3 -B r30q/test_desktop.py "$exe" "$tmp/preview.png"
if cmp -s r30r/preview.png "$tmp/preview.png"; then
    echo 'PASS desktop capture identical'
else
    echo 'Capture differs from the recorded host' >&2
    [ "${STRICT_PIXELS:-0}" = 0 ] || exit 1
fi
timeout 30 /usr/bin/python3 -B r30r/test_visual.py --baseline "$tmp/$base/examples/ime-window"
timeout 50 /usr/bin/python3 -B r30r/test_visual.py "$exe"
timeout 35 /usr/bin/python3 -B r30r/test_xim.py "$exe"
timeout 75 /usr/bin/python3 -B r30r/benchmark.py "$tmp/$base/examples/ime-window" "$exe" "$tmp/timings.json"
timeout 45 python3 -B r30b/gui_test.py "$tmp/xorg.json"
timeout 45 python3 -B r30next/test_display.py "$apps"
# Replay the original archive and all its tests. The 14 static applications
# have already been checked byte-for-byte against the new extraction.
sh r30q/verify.sh
echo 'PASS R30-R integrated lab checks. Real XWayland and broader native text acceptance remain open.'
