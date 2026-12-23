#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c r21c/SHA256SUMS
for app in commit get check recover snapshot; do
  bash r21c/build.sh "$app" | cmp - "r21c/$app"
done
python3 r21c/test.py
python3 r21c/bench.py r21c/run summary | diff -u r21c/run/summary.csv -
python3 r21c/powercut.py --help >/dev/null
