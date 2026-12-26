#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d "$PWD/.r28p-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28p/SOURCE-SHA256SUMS
(cd r28p && sha256sum -c SHA256SUMS)
(cd r28p/dist && sha256sum -c SHA256SUMS)
python3 -B r28p/pack.py --out "$tmp/dist"
for n in project-zero-dbes-host-launch-kit-1.1.0-lab.1-linux-x86_64.tar.gz MANIFEST.json release.json SHA256SUMS; do
 cmp "r28p/dist/$n" "$tmp/dist/$n"
done
python3 -B r28p/layout.py "$tmp"
for n in dbes-host-launch-kit-deploy dbes-host-launch-kit-deploy.hex dbes-host-launch-kit-recovery dbes-host-launch-kit-recovery.hex; do
 cmp "r28p/$n" "$tmp/$n"
done
python3 -B r28p/bootstrap_metadata.py --source "$tmp" --out "$tmp/dist/BOOTSTRAP.json"
cmp r28p/dist/BOOTSTRAP.json "$tmp/dist/BOOTSTRAP.json"
python3 -B r28p/test_package.py "$tmp/package-cases.csv"
cmp r28p/package-cases.csv "$tmp/package-cases.csv"
python3 -B r28p/test_native.py "$tmp/native-cases.csv"
cmp r28p/native-cases.csv "$tmp/native-cases.csv"
python3 -B r28p/test_extra.py "$tmp/extra-cases.csv"
cmp r28p/extra-cases.csv "$tmp/extra-cases.csv"
python3 -B r28p/test_integration.py "$tmp/integration-cases.csv"
for n in integration-cases.csv installed-host-cases.csv installed-loader-cases.csv; do
 cmp "r28p/$n" "$tmp/$n"
done
./r28o/verify.sh > "$tmp/r28o-replay.txt"
cmp r28p/r28o-replay.txt "$tmp/r28o-replay.txt"
echo 'R28-P detached host-launch kit, native bootstrap and installed CLI/MCP replay reproduced; public lab only.'
