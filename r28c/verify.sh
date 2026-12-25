#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
(cd ../r28b && sha256sum -c SHA256SUMS) > "$tmp/r28b-replay.txt"
cmp run/r28b-hash-replay.txt "$tmp/r28b-replay.txt"
sh ../r28b/verify.sh > "$tmp/r28b-verify.txt"
cmp run/r28b-verify-replay.txt "$tmp/r28b-verify.txt"
python3 layout.py "$tmp/dbes-activate"
cmp dbes-activate "$tmp/dbes-activate"
python3 - "$tmp" <<'PY'
import pathlib,sys
assert bytes.fromhex(pathlib.Path('dbes-activate.hex').read_text())==(pathlib.Path(sys.argv[1])/'dbes-activate').read_bytes()
PY
python3 test.py "$tmp/cases.csv"
cmp run/cases.csv "$tmp/cases.csv"
