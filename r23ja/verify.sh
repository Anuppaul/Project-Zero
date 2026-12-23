#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 layout.py "$tmp/launch-active"
python3 layout.py "$tmp/launch-probe" --probe
python3 layout.py "$tmp/lifecycle-probe" --lifecycle-probe
cmp launch-active "$tmp/launch-active"
cmp launch-probe "$tmp/launch-probe"
cmp lifecycle-probe "$tmp/lifecycle-probe"
cmp test.py ../r23i/test.py
python3 test.py
python3 lifecycle.py "$@"
