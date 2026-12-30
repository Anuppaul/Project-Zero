#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
unset PYTHONOPTIMIZE
umask 077
tmp=$(mktemp -d "$PWD/.r30s.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
base=project-zero-expanded-r30r-lab-linux-x86_64
kit=project-zero-expanded-r30s-lab-linux-x86_64
sha256sum --quiet -c r30s/SHA256SUMS
sha256sum --quiet -c r30r/SHA256SUMS
tar -xzf "r30r/dist/$base.tar.gz" -C "$tmp"
/usr/bin/python3 -B r30s/pack.py "$tmp/$base" "$tmp"
for f in text-shape text-ink expanded.pzc; do cmp "r30s/$f" "$tmp/$f"; done
/usr/bin/python3 -B r30s/package.py "$tmp" "$tmp"
cmp "r30s/dist/$kit.tar.gz" "$tmp/$kit.tar.gz"
tar -xzf "$tmp/$kit.tar.gz" -C "$tmp"
path="$tmp/$kit"
catfile="$path/catalogs/expanded.pzc"
apps="$path/examples"
/usr/bin/python3 -B r30s/test_kit.py "$tmp/$base" "$path"
/usr/bin/python3 -B r30s/coverage.py > "$tmp/coverage.tsv"
cmp r30s/audit/coverage.tsv "$tmp/coverage.tsv"
/usr/bin/python3 -B r30s/catalog_replay.py "$path" > "$tmp/observed.json"
/usr/bin/python3 -B - "$tmp/observed.json" <<'PY'
import sys,json
a,b=[json.load(open(p)) for p in (sys.argv[1],'r30s/audit/catalog.json')]
for d in (a,b):
    del d['wall_seconds']
    for r in d['results']:del r['ms']
assert a==b and a['components']==a['wrong_digest_refusals']==173
print('PASS 173 selections, Core inspections and wrong digest refusals, 158 RX, 15 R')
PY
timeout 120 /usr/bin/python3 -B r30s/test_text.py "$catfile" "$apps" "$tmp/preview.png"
cmp "$tmp/preview.png" r30s/preview.png
timeout 60 /usr/bin/python3 -B r30s/test_independent.py
timeout 30 /usr/bin/python3 -B r30s/test_clipboard.py "$apps"
sh r30s/replay.sh "$tmp/replay"
/usr/bin/python3 -B r30s/benchmark.py "$catfile" "$apps" > "$tmp/benchmark.json"
grep median_ns "$tmp/benchmark.json"
/usr/bin/python3 -B r30s/desktop_probe.py
STRICT_PIXELS=1 sh r30r/verify.sh
echo 'PASS R30-S native lab suite. XWayland and wider input interoperability remain open.'
