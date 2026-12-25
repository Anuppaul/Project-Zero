#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 layout.py "$tmp/lifecycle-native"
cmp lifecycle-native "$tmp/lifecycle-native"
for phase in created written file-synced renamed directory-synced before-unlink after-unlink after-sync; do
 python3 layout.py "$tmp/probe-$phase" "$phase"
 cmp "probe-$phase" "$tmp/probe-$phase"
done
python3 - <<'PY2'
from pathlib import Path
for n in ('lifecycle-native',*('probe-'+x for x in ('created','written','file-synced','renamed','directory-synced','before-unlink','after-unlink','after-sync'))):
 p=Path(n);assert p.read_bytes()==bytes.fromhex(Path(n+'.hex').read_text())
PY2
for suite in ka kb kc; do python3 replay.py "$suite" "$tmp/$suite.csv"; done
python3 parity.py "$tmp/parity.csv"
