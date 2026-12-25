#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
for v in 1 2; do
 flags=""
 if [ "$v" = 2 ]; then flags=--v2; fi
 python3 app_layout.py "$tmp/byteaudit-v$v.json" $flags
 cmp "app/byteaudit-v$v.json" "$tmp/byteaudit-v$v.json"
 python3 ../r24a/transport.py "$tmp/byteaudit-v$v.json" > "$tmp/byteaudit-v$v.pzb"
 cmp "app/byteaudit-v$v.pzb" "$tmp/byteaudit-v$v.pzb"
 ../r24a/pz-decode "$tmp/byteaudit-v$v" < "$tmp/byteaudit-v$v.pzb"
 cmp "app/byteaudit-v$v" "$tmp/byteaudit-v$v"
done
python3 maintenance.py "$tmp/maintenance.json"
cmp app/maintenance.json "$tmp/maintenance.json"
python3 test.py "$tmp/cases.csv"
cmp run/cases.csv "$tmp/cases.csv"
