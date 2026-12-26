#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d "$PWD/.r28n-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28n/SOURCE-SHA256SUMS
(cd r28n && sha256sum -c SHA256SUMS)
(cd r28n/dist && sha256sum -c SHA256SUMS)
python3 -B r28n/pack.py --out "$tmp/dist"
for n in project-zero-dbes-host-overlay-1.1.0-lab.1-linux-x86_64.tar.gz MANIFEST.json release.json SHA256SUMS; do
 cmp "r28n/dist/$n" "$tmp/dist/$n"
done
python3 -B r28n/layout.py "$tmp"
for n in dbes-host-overlay-deploy dbes-host-overlay-deploy.hex dbes-host-overlay-recovery dbes-host-overlay-recovery.hex; do
 cmp "r28n/$n" "$tmp/$n"
done
python3 -B r28n/bootstrap_metadata.py --source "$tmp" --out "$tmp/dist/BOOTSTRAP.json"
cmp r28n/dist/BOOTSTRAP.json "$tmp/dist/BOOTSTRAP.json"
python3 -B r28n/test_package.py "$tmp/package-cases.csv"
cmp r28n/package-cases.csv "$tmp/package-cases.csv"
python3 -B r28n/test_native.py "$tmp/native-cases.csv"
cmp r28n/native-cases.csv "$tmp/native-cases.csv"
python3 -B r28n/test_extra.py "$tmp/extra-cases.csv"
cmp r28n/extra-cases.csv "$tmp/extra-cases.csv"
python3 -B r28n/test_integration.py "$tmp/integration-cases.csv"
for n in integration-cases.csv installed-host-cases.csv installed-security-cases.csv; do
 cmp "r28n/$n" "$tmp/$n"
done
./r28l/verify.sh > "$tmp/r28l-replay.txt"
cmp r28n/r28l-replay.txt "$tmp/r28l-replay.txt"
echo 'R28-N detached host overlay, native bootstrap and installed host/native regression reproduced; public lab only.'
