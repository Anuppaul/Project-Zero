#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 layout.py "$tmp/launch-active"
python3 layout.py "$tmp/launch-probe" --probe
cmp launch-active "$tmp/launch-active"
cmp launch-probe "$tmp/launch-probe"
python3 test.py
