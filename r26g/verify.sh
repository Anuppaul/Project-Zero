#!/bin/sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
root=$(CDPATH= cd -- "${1:-$(dirname "$here")}" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$here"
sha256sum -c SHA256SUMS
for gate in a b c d e f; do
    sh "$root/r26$gate/verify.sh" > "$tmp/replay-$gate.log" 2>&1 || {
        cat "$tmp/replay-$gate.log"; exit 1;
    }
    cmp "replay-$gate.log" "$tmp/replay-$gate.log"
    printf 'R26-%s complete replay: ' "$gate"
    grep 'case groups' "$tmp/replay-$gate.log"
done
python3 fingerprint.py --root "$root" --out "$tmp/fixtures"
for f in fixtures/*; do cmp "$f" "$tmp/fixtures/${f##*/}"; done
python3 pack.py --root "$root" --fixtures "$tmp/fixtures" --out "$tmp/dist"
for f in dist/*; do cmp "$f" "$tmp/dist/${f##*/}"; done
python3 test.py --root "$root" --dist "$tmp/dist" --report "$tmp/cases.csv" --gui-report "$tmp/live.txt"
cmp cases.csv "$tmp/cases.csv"
cmp live.txt "$tmp/live.txt"
test -s "$tmp/live.png"
