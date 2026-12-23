#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 layout.py "$tmp/launch-static"
python3 layout.py "$tmp/launch-probe" --probe
cmp launch-static "$tmp/launch-static"
cmp launch-probe "$tmp/launch-probe"
python3 -c 'from pathlib import Path; assert all(bytes.fromhex(Path(n+".hex").read_text())==Path(n).read_bytes() for n in ("launch-static","launch-probe"))'
python3 test.py
