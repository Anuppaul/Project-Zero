#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c r20c3/SHA256SUMS
for mode in '' --fallback --portable; do python3 r20c3/test.py $mode; done
for attempt in attempt1 attempt2 attempt3; do
  for app in stats audit abi; do
    if test -e "r20c3/$attempt/$app"; then
      bash r20c3/reproduce-attempt.sh "$attempt" "$app" | cmp - "r20c3/$attempt/$app"
    fi
  done
done
python3 r20c3/bench.py r20c3/run summary | diff -u r20c3/run/summary.csv -
