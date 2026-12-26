#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d "$PWD/.r28k-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28k/SOURCE-SHA256SUMS
(cd r28k && sha256sum -c SHA256SUMS)
(cd r28k/dist && sha256sum -c SHA256SUMS)
python3 -B r28k/pack.py --out "$tmp/dist"
for n in project-zero-dbes-control-1.1.0-lab.1-linux-x86_64.tar.gz MANIFEST.json release.json SHA256SUMS; do
 cmp "r28k/dist/$n" "$tmp/dist/$n"
done
python3 -B r28k/deploy_layout.py "$tmp/dbes-control-deploy"
python3 -B r28k/recovery_layout.py "$tmp/dbes-control-recovery"
python3 -B - "$tmp" <<'PY'
from pathlib import Path
import sys
for n in ('dbes-control-deploy','dbes-control-recovery'):
 p=Path(sys.argv[1])/n;(p.parent/(n+'.hex')).write_text(p.read_bytes().hex(' ')+'\n')
PY
for n in dbes-control-deploy dbes-control-deploy.hex dbes-control-recovery dbes-control-recovery.hex; do
 cmp "r28k/$n" "$tmp/$n"
done
python3 -B r28k/bootstrap_metadata.py --source "$tmp" --out "$tmp/dist/BOOTSTRAP.json"
cmp r28k/dist/BOOTSTRAP.json "$tmp/dist/BOOTSTRAP.json"
python3 -B r28k/test_package.py "$tmp/package-cases.csv"
cmp r28k/package-cases.csv "$tmp/package-cases.csv"
python3 -B r28k/test.py "$tmp/cases.csv"
cmp r28k/cases.csv "$tmp/cases.csv"
python3 -B r28k/test_extra.py "$tmp/extra-cases.csv"
cmp r28k/extra-cases.csv "$tmp/extra-cases.csv"
python3 -B r28k/test_integration.py "$tmp/integration-cases.csv"
cmp r28k/integration-cases.csv "$tmp/integration-cases.csv"
echo 'R28-K detached native control-plane distribution reproduced; public lab only.'
