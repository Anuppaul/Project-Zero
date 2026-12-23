#!/bin/sh
set -eu
cd "$(dirname "$0")"
for d in ../r22s5 ../r22s4 ../r22s3 ../r22s2 ../r22s1 ../r22r2 ../r22r ../r22q ../r22p; do (cd "$d" && sha256sum -c SHA256SUMS); done
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 layout.py "$tmp"
for f in authority-service authority-handoff; do
 cmp "$tmp/$f" "$f"; cmp "$tmp/$f.hex" "$f.hex"
done
python3 -u test.py handoff
python3 -u roles.py
python3 -u lifecycle.py
python3 -u broker.py
python3 -u broker_lifetime.py
python3 -u recovery.py
