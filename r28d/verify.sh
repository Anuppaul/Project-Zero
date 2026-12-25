#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
(cd ../r28c && sha256sum -c SHA256SUMS) > "$tmp/r28c-replay.txt"
cmp run/r28c-hash-replay.txt "$tmp/r28c-replay.txt"
sh ../r28c/verify.sh > "$tmp/r28c-verify.txt"
cmp run/r28c-verify-replay.txt "$tmp/r28c-verify.txt"
python3 layout.py "$tmp/dbes-host-gate"
cmp dbes-host-gate "$tmp/dbes-host-gate"
python3 - "$tmp" <<'PY'
import pathlib,sys
assert bytes.fromhex(pathlib.Path('dbes-host-gate.hex').read_text())==(pathlib.Path(sys.argv[1])/'dbes-host-gate').read_bytes()
PY
python3 test.py "$tmp/cases.csv"
cmp run/cases.csv "$tmp/cases.csv"
set +e
python3 inventory.py "$tmp/inventory" --require-clean
status=$?
set -e
test "$status" -eq 2
cmp run/inventory.json "$tmp/inventory/inventory.json"
cmp run/optional-mcp-observed-versions.txt "$tmp/inventory/optional-mcp-observed-versions.txt"
echo 'Inventory replay matched; optional production clean-RECORD gate correctly refused (certifi CA bundle discrepancy).'
