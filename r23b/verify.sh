#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 layout.py "$tmp/verify-profile"
cmp verify-profile "$tmp/verify-profile"
python3 -c 'from pathlib import Path; assert bytes.fromhex(Path("verify-profile.hex").read_text())==Path("verify-profile").read_bytes()'
python3 test.py
