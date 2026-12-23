#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
archive=dist/project-zero-sdk-lab-1.0.0-linux-x86_64.tar.gz
python3 pack.py verify "$archive"
python3 test_package.py
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 pack.py build "$tmp/rebuilt.tar.gz"
cmp "$archive" "$tmp/rebuilt.tar.gz"
for repeat in 1 2; do
 python3 pack.py extract "$archive" "$tmp/sdk-$repeat"
 (cd "$tmp" && python3 -I "$tmp/sdk-$repeat/tools/smoke.py")
done
