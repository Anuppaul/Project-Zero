#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c r21/SHA256SUMS
python3 r21/test.py
python3 r21/abi-test.py
python3 r21/bench.py r21/run summary | diff -u r21/run/summary.csv -
