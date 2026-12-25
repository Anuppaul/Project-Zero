#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 layout.py "$tmp/rollback-native"
cmp rollback-native "$tmp/rollback-native"
for phase in created written file-synced renamed directory-synced; do
 python3 layout.py "$tmp/probe-$phase" "$phase"
 cmp "probe-$phase" "$tmp/probe-$phase"
done
python3 - <<'PY2'
from pathlib import Path
for n in ('rollback-native',*('probe-'+x for x in ('created','written','file-synced','renamed','directory-synced'))):
 p=Path(n);assert p.read_bytes()==bytes.fromhex(Path(n+'.hex').read_text())
PY2
python3 integration.py "$tmp/integration.csv"
python3 compatibility.py
