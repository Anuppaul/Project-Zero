#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
for v in 1 2; do
 flags=""
 if [ "$v" = 2 ]; then flags=--v2; fi
 python3 app_layout.py "$tmp/notevault-v$v.json" $flags
 cmp "app/notevault-v$v.json" "$tmp/notevault-v$v.json"
 python3 ../r24a/transport.py "$tmp/notevault-v$v.json" > "$tmp/notevault-v$v.pzb"
 cmp "app/notevault-v$v.pzb" "$tmp/notevault-v$v.pzb"
 ../r24a/pz-decode "$tmp/notevault-v$v" < "$tmp/notevault-v$v.pzb"
 cmp "app/notevault-v$v" "$tmp/notevault-v$v"
done
python3 maintenance.py "$tmp/maintenance.json"
cmp app/maintenance.json "$tmp/maintenance.json"
python3 test.py "$tmp/cases.csv"
cmp run/cases.csv "$tmp/cases.csv"
