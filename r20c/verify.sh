#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c r20c/SHA256SUMS
python3 r20c/test.py
for mode in process component memory; do
 case "$mode" in
 process) summary=summary;;
 *) summary="$mode-summary";;
 esac
 python3 r20c/summarize.py r20c/run "$mode" | diff -u "r20c/run/$summary.csv" -
done
