#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 layout.py "$tmp/lifecycle-native"
cmp lifecycle-native "$tmp/lifecycle-native"
python3 - <<'PY'
from pathlib import Path
assert Path('lifecycle-native').read_bytes()==bytes.fromhex(Path('lifecycle-native.hex').read_text())
PY
python3 build_baseline.py "$tmp/c"
for suite in ka kb kc; do python3 replay.py "$suite" "$tmp/$suite.csv"; done
python3 parity.py "$tmp/parity.csv"
python3 compare.py "$tmp/compare.csv" "$tmp/c"
python3 - "$tmp" <<'PY'
import csv,sys
from pathlib import Path
# Existing replay suites use random signed-stage basenames; mutations can
# occasionally stay canonical, changing conditional assertion counts. Their
# actual assertions and measured timeout bounds run before this evidence check.
required={
 'ka':('bounded admission','ack uncertain','CAS winner'),
 'kb':('status timeout','recovery SIGKILL exact state','reader observes full committed state'),
 'kc':('full 10s lock timeout','actual SIGKILL','failed stdout but committed rollback')}
for label,keys in required.items():
 a=list(csv.reader(open(Path('run')/(label+'.csv'))));b=list(csv.reader(open(Path(sys.argv[1])/(label+'.csv'))))
 assert a[0]==b[0] and abs(len(a)-len(b))<=100,label
 for k in keys:assert any(x[0]==k for x in b), (label,k)
for label in ('parity','compare'):
 assert (Path('run')/(label+'.csv')).read_bytes()==(Path(sys.argv[1])/(label+'.csv')).read_bytes(),label
PY
cd ../r23kv
./verify.sh
