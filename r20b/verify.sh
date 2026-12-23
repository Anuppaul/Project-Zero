#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c r20b/SHA256SUMS
python3 r20b/materialize.py | cmp - r20b/zero-cli
python3 r20b/test.py
python3 r20b/summarize.py r20b/run/samples.csv | diff -u r20b/run/summary.csv -
