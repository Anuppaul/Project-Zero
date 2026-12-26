#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d "$PWD/.r28q-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28q/SOURCE-SHA256SUMS
(cd r28q && sha256sum -c SHA256SUMS)
python3 -B r28q/delivery.py manifest "$tmp/DELIVERY.json"
cmp r28q/dist/DELIVERY.json "$tmp/DELIVERY.json"
python3 -B r28q/delivery.py assemble "$tmp/release"
python3 -B r28q/delivery.py verify "$tmp/release"
python3 -B r28q/layout.py "$tmp"
cmp r28q/dbes-release-run "$tmp/dbes-release-run"
cmp r28q/dbes-release-run.hex "$tmp/dbes-release-run.hex"
python3 -B r28q/bootstrap_metadata.py --source "$tmp" --manifest "$tmp/DELIVERY.json" --out "$tmp/BOOTSTRAP.json"
cmp r28q/dist/BOOTSTRAP.json "$tmp/BOOTSTRAP.json"
for n in delivery native integration; do
 python3 -B "r28q/test_$n.py" "$tmp/$n-cases.csv"
 cmp "r28q/$n-cases.csv" "$tmp/$n-cases.csv"
done
for n in host loader; do
 cmp "r28q/installed-$n-cases.csv" "$tmp/installed-$n-cases.csv"
done
if [ "$#" -eq 0 ]; then
 ./r28p/verify.sh > "$tmp/r28p-replay.txt"
 cmp r28q/r28p-replay.txt "$tmp/r28p-replay.txt"
else
 [ "$#" -eq 1 ] && [ "$1" = '--new-only' ]
fi
echo 'R28-Q flat DBES delivery, native release dispatch and installed acceptance reproduced; public lab only.'
