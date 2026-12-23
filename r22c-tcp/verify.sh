#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c r22c-tcp/SHA256SUMS
t=$(mktemp -d);trap 'rm -rf "$t"' EXIT
python3 r22c-tcp/layout.py "$t"
for f in client server client.hex server.hex client.map server.map; do cmp "r22c-tcp/$f" "$t/$f";done
printf '%s\n' 'ea3f74721382eded66854dfafd365b03560f45fe432cc284e508d7adab21609f  r22b/client' 'ae2fa46a24ea3ae91620c0aa31cf02a181ef2090a50c115cbdee1c4ab137a40f  r22b/server' | sha256sum -c -
for m in client server; do
    flag=()
    if [ "$m" = server ]; then flag=(-DSERVER); fi
    cc -O3 -march=native -s "${flag[@]}" r22c-tcp/baseline.c -o "$t/dynamic-$m"
    cc -O3 -march=native -s -static "${flag[@]}" r22c-tcp/baseline.c -o "$t/static-$m"
done
mkdir "$t/test"
python3 r22c-tcp/test.py "$t/test" "$t"
diff -u r22c-tcp/run/wire.csv "$t/test/wire.csv"
python3 r22c-tcp/bench.py r22c-tcp/run summary | diff -u r22c-tcp/run/summary.csv -
python3 r22c-tcp/bench.py r22c-tcp/repeat summary | diff -u r22c-tcp/repeat/summary.csv -
