#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c r22c/SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 r22c/layout.py "$tmp"
for mode in client server; do
  for suffix in '' .hex .map; do
    cmp "r22c/$mode$suffix" "$tmp/$mode$suffix"
  done
done
for run in run repeat; do
  python3 r22c/bench.py "r22c/$run" summary >"$tmp/summary"
  cmp "$tmp/summary" "r22c/$run/summary.csv"
done
python3 r22c/test.py
if python3 r22c/abstract_test.py; then
  echo 'Abstract socket acceptance PASS'
else
  status=$?
  if [ "$status" -eq 77 ]; then
    echo 'Abstract socket acceptance SKIPPED (not verified)'
  else
    exit "$status"
  fi
fi
