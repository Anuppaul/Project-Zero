#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT HUP INT TERM
python layout.py "$work/activate-native"
cmp activate-native "$work/activate-native"
for phase in created written file-synced renamed directory-synced; do
    python layout.py "$work/probe-$phase" "$phase"
    cmp "probe-$phase" "$work/probe-$phase"
done
python - <<'PY'
from pathlib import Path
for p in [Path('activate-native'),*Path('.').glob('probe-*')]:
    if p.suffix=='.hex':continue
    assert bytes.fromhex(Path(str(p)+'.hex').read_text())==p.read_bytes(),p
print('all binary/hex identities passed')
PY
python test.py "$work/cases.csv"
python consumer.py
