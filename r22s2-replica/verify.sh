#!/bin/sh
set -eu
cd "$(dirname "$0")"
(cd ../r22s1 && sha256sum -c SHA256SUMS)
# Validate exactly the frozen prior runtime ELFs exercised by this test.
for spec in 'r22q authority client' 'r22r cache' 'r22r2 exchange ping'; do
 set -- $spec
 d=$1; shift
 for f do (cd "../$d" && grep "  $f\$" SHA256SUMS | sha256sum -c -); done
done
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 ../r22s1/layout.py "$tmp/s1"
python3 layout.py "$tmp/s2"
for f in authority-service authority-handoff; do
 cmp "$tmp/s1/$f" "../r22s1/$f"
 cmp "$tmp/s1/$f.hex" "../r22s1/$f.hex"
 cmp "$tmp/s2/$f" "$f"
 cmp "$tmp/s2/$f.hex" "$f.hex"
done
python3 -u test.py handoff
python3 -u regression.py handoff
