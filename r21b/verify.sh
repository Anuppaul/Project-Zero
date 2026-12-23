#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c r21b/SHA256SUMS
python3 r21b/test.py
python3 r21b/abi-test.py
for app in commit get check recover; do
  bash r21b/reproduce-attempt.sh "$app" | cmp - "r21b/attempt1/$app"
done
python3 r21b/bench.py r21b/run summary | diff -u r21b/run/summary.csv -
