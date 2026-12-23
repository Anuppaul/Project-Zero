#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c r21c2/SHA256SUMS
python3 r21c2/test.py
python3 r21c2/bench.py r21c2/run summary | diff -u r21c2/run/summary.csv -
python3 r21c2/bench.py r21c2/repeat summary | diff -u r21c2/repeat/summary.csv -
python3 r21c2/powercut.py --help >/dev/null
bash -n r21c2/setup-vm.sh
