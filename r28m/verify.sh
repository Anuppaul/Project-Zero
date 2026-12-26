#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d "$PWD/.r28m-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28m/SOURCE-SHA256SUMS
(cd r28m && sha256sum -c SHA256SUMS)
python3 -B - <<'PY'
import pathlib,tarfile
r=pathlib.Path('.')
with tarfile.open(r/'r28k/dist/project-zero-dbes-control-1.1.0-lab.1-linux-x86_64.tar.gz','r:gz') as t:
 for n in ('transport.py','requirements.txt'):
  assert (r/'r28m'/n).read_bytes()==t.extractfile('author/'+n).read()
PY
python3 -B r28m/test_host.py "$tmp/host-cases.csv"
cmp r28m/host-cases.csv "$tmp/host-cases.csv"
python3 -B r28m/test_security.py "$tmp/security-cases.csv"
cmp r28m/security-cases.csv "$tmp/security-cases.csv"
./r28l/verify.sh > "$tmp/r28l-replay.txt"
cmp r28m/r28l-replay.txt "$tmp/r28l-replay.txt"
echo 'R28-M optional host verified native dispatch and R28-L regression reproduced; public lab only.'
