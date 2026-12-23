#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c r20c2/SHA256SUMS
python3 r20c2/test.py
python3 r20c2/test.py --fallback
for app in stats audit abi; do bash r20c2/attempt1/build.sh "$app" | cmp - r20c2/attempt1/"$app"; done
python3 r20c2/bench.py r20c2/run summary | diff -u r20c2/run/summary.csv -
for app in stats audit abi; do
    test "$(readelf -d "r20c2/$app" | sed -n 's/.*(NEEDED).*\[\(.*\)\]/\1/p')" = libc.so.6
done
