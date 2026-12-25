#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
(cd ../r28a && sha256sum -c SHA256SUMS) > "$tmp/r28a-replay.txt"
cmp run/r28a-hash-replay.txt "$tmp/r28a-replay.txt"
python3 deploy_layout.py "$tmp/dbes-deploy"
python3 recovery_layout.py "$tmp/dbes-recovery"
cmp dbes-deploy "$tmp/dbes-deploy"
cmp dbes-recovery "$tmp/dbes-recovery"
python3 - "$tmp" <<'PY'
import pathlib,sys
for n in ('dbes-deploy','dbes-recovery'):
 assert bytes.fromhex(pathlib.Path(n+'.hex').read_text())==(pathlib.Path(sys.argv[1])/n).read_bytes()
PY
python3 test.py "$tmp/cases.csv"
cmp run/cases.csv "$tmp/cases.csv"
